"""Deterministic, explicitly synthetic CI fixtures. No network or licensed records."""

from pathlib import Path
import numpy as np
import pandas as pd
import pytest
import duckdb
import torch
from fastapi.testclient import TestClient
from src.collect import band, clean
from src import features as ft, study as st, regimes as regime
from src.deep import fit_sequence, windows
from src.math_finance import acceleration, dcf, tone, historical_premium, simulate_paths, scenario
from api import main


@pytest.mark.parametrize("x,y", [("Rs. 850 to Rs. 900", (850, 900)), ("₹1,000", (1000, 1000))])
def test_prices(x, y):
    assert band(x) == y


def test_malformed():
    assert np.isnan(band("100-50")[0])
    assert clean("A & B Limited") == clean("A and B Ltd")
    assert ft.sector_index("Pharmaceuticals") == "pharma"
    assert ft.sector_index("Unknown") is None


def test_values():
    assert dcf([10], 0.10, 0, 5, 1, 2) == pytest.approx(48)
    assert dcf([10, 12], 0.10, 0.01, 0, 0, 1) > dcf([10, 12], 0.13, 0.01, 0, 0, 1)
    assert acceleration(3, 1, 2) == pytest.approx(np.log(2) / 2)
    with pytest.raises(ValueError):
        dcf([10], 0.05, 0.05, 1, 2, 3)
    with pytest.raises(ValueError):
        acceleration(2, 1, 0)
    assert tone("not strong") == -1 and tone("oversubscribed") == 1
    assert tone("new issue") == 0
    np.testing.assert_array_equal(scenario([1, 2]), scenario([1, 2]))
    assert simulate_paths()[0].shape == (80, 7)
    with pytest.raises(ValueError):
        scenario([1])


def test_late_backfill():
    dates = pd.date_range("2023-06-01", periods=6)
    a = pd.DataFrame(
        dict(observed=dates[:4], available=dates[[0, 1, 2, 5]], premium=[2.0, 5.0, 9.0, 900.0])
    )
    s = historical_premium(a, dates[3], dates[5], 100)
    assert s["gir"] == 9 and s["GMF"] == 1 and s["gmp_age"] == 1
    assert not historical_premium(a, dates[5], dates[5], 100)
    assert not historical_premium(a, dates[0] - pd.Timedelta("1D"), dates[5], 100)


def test_vintages(monkeypatch, tmp_path):
    monkeypatch.setattr(ft, "PRIVATE", tmp_path)
    cols = ["id", "observed", "available", "premium", "source"]
    assert ft.licensed("gmp", cols).empty
    pd.DataFrame([["X", "2020-01-04", "2020-01-03", 2, "x"]], columns=cols).to_csv(
        tmp_path / "gmp.csv", index=False
    )
    with pytest.raises(ValueError):
        ft.licensed("gmp", cols)
    assert not set(
        "listed price last first close_return open_return abnormal d30 due30 gpe".split()
    ) & set(ft.FEATURES)


def fixture(n=205):
    rng = np.random.default_rng(2)
    end = pd.date_range("2018-01-07", "2026-05-31", periods=n).normalize()
    r = pd.DataFrame({k: rng.uniform(1, 50, n) for k in ft.FEATURES + ft.CATS})
    r["id"] = ["TEST" + str(i) for i in range(n)]
    r["symbol"] = r.id
    r["listed"] = end + pd.Timedelta("4D")
    r["end"] = end
    r["start"] = end - pd.Timedelta("2D")
    r["announcement"] = end - pd.Timedelta("10D")
    r["board"] = np.where(r.index % 2, "SME", "Mainboard")
    r["sector"] = "banks"
    r["open_return"] = rng.normal(10, 20, n)
    r["first"] = 100 + r.open_return
    r["close_return"] = r.open_return + 1
    r["d30"] = r.open_return + 5
    r["due30"] = end + pd.Timedelta("45D")
    r["band_high"] = 100
    r["band_low"] = 90
    r["shares"] = 1e7
    r["anchor_hhi"] = 0.25
    r["size"] = 200
    r["pat"] = 10
    r["revenue"] = 200
    r["ebitda_margin"] = 20
    r["ebitda"] = np.nan
    r["cfo"] = 20
    r["investor"] = np.nan
    r["sector_pe"] = np.nan
    r["debt"] = 2
    r["equity"] = 10
    r["de"] = np.nan
    r["anchor_pct"] = 30
    r["state"] = "Expansion"
    for k in regime.PROBS:
        r[k] = rng.random(n)
    r["stage"] = "close"
    return r


def test_signal_alignment():
    d = fixture().iloc[:2].copy()
    t = d.start.iloc[0]
    e = pd.DataFrame(
        {
            "id": ["TEST0"] * 3,
            "date": pd.date_range(t, periods=3),
            "total": [1, 3, 499],
            "qib": [0.5, 2, 20],
            "retail": [1, 2, 3],
            "nii": [1, 2, 3],
        }
    )
    news = pd.DataFrame(dict(id=["TEST0"] * 2, available=[t, t + pd.Timedelta("2D")], score=[-1, 1]))
    extra = pd.DataFrame(dict(id=["TEST0"], available=[t], source=["x"], cash=[18]))
    p = pd.DataFrame(dict(id=["TEST0"], observed=[t], available=[t], premium=[12]))
    mid = ft.signals(d, e, news, p, extra, "mid")
    assert mid.iloc[0].total == 3 and mid.iloc[0].news == -1
    assert mid.iloc[0].SAF == pytest.approx(np.log(2))
    assert mid.iloc[0].gir == 12
    assert mid.iloc[0].cash == 18
    early = ft.signals(d, e, news, p, extra, "announcement")
    assert early.qib.isna().all() and early.pat.isna().all()
    assert early.gir.isna().all() and early.news.isna().all()
    v = ft.values(mid)
    assert v.iloc[0].EQF == 2 and v.iloc[0].pe == 10 and v.iloc[0].ebitda == 40
    assert v.iloc[0].AIQF == pytest.approx(0.225)
    assert v.iloc[0].de == 0.2
    d["pat"] = -1
    v = ft.values(d)
    assert v.EQF.isna().all() and v.pe.isna().all()


def test_history_excludes_same_day_and_unrealised():
    d = ft.values(fixture().drop(columns=["prior_n", "prior_gain", "prior_d30", "sector_gain"]))
    d["sector_pe"] = np.nan
    d["cut"] = d.end
    d["gpe"] = d.open_return
    d.loc[0, "listed"] = d.cut.iloc[2]
    h = ft.history(d, d)
    assert h.iloc[2].prior_n == 0
    assert np.isnan(h.iloc[2].prior_d30)
    assert np.isfinite(h.iloc[12].peer)
    assert h.iloc[12].peer == 10


def test_fit_boundary():
    d = fixture()
    d["cut"] = d.end
    a, b = st.split(d, "d30", "2025", "2027", True)
    assert a.due30.max() < pd.Timestamp("2025-01-01") <= b.cut.min()
    assert a.cut.min() >= pd.Timestamp("2022-01-01")
    x, y, cols = st.matrices(a, b, ["qib", "nii", "nifty_20"])
    b = b.copy()
    b["qib"] = 1e12
    z, _, _ = st.matrices(a, b, cols)
    np.testing.assert_allclose(x, z)
    assert np.isfinite(y).all()


def test_regimes_no_future():
    d = fixture()
    d["cut"] = d.end
    s, t = regime.regimes(d)
    np.testing.assert_allclose(s[regime.PROBS].sum(axis=1), 1)
    np.testing.assert_allclose(t.sum(axis=1), 1)
    d.loc[d.index[-1], "prior_gain"] = 1e10
    assert regime.regimes(d)[0].iloc[:-1].equals(s.iloc[:-1])


def test_metrics():
    m = st.metrics([-1, 1], [0, 2], np.array([-2, 0]), np.array([1, 3]), [0.2, 0.9])
    assert m["mae"] == 1 and m["brier"] == pytest.approx(0.025) and m["auc"] == m["coverage"] == 1
    assert st.logistic(np.ones((3, 1)), np.ones(3), np.ones((3, 1))).sum() == 3
    one = st.classification(np.ones(3), np.array([0.4, 0.5, 0.8]))
    assert np.isnan(one["auc"])


def test_models(tmp_path, monkeypatch):
    monkeypatch.setattr(st, "OUT", tmp_path)
    d = fixture()
    d["cut"] = d.end
    a, b = st.split(d, "open_return", "2025", "2027")
    out = pd.concat(st.run_fold(a, b, "open_return", False, ()))
    assert (tmp_path / "shap.csv").exists()
    out["period"] = "holdout"
    scores = st.summaries(out)
    assert set(scores.board) == {"Combined", "Mainboard", "SME"}
    assert st.block_delta(out, "Ridge", "Ensemble")["n"] == len(b)
    assert all(out.trained_through < out.cut)
    assert not st.run_fold(a.iloc[:10], b, "open_return", False, None)


@pytest.mark.parametrize("name", ["CNN", "LSTM", "TFT", "CNN-LSTM"])
def test_quantile_network(name):
    torch.set_num_threads(1)
    x = np.zeros((10, 14, 6))
    s = np.ones((10, 3))
    p, loss = fit_sequence(name, x, s, np.arange(8), 8, 1)
    assert p.shape == (2, 3) and (np.diff(p) >= 0).all() and np.isfinite(loss).all()


def test_windows():
    d = fixture().iloc[:1].copy()
    d["cut"] = d.end
    m = pd.DataFrame({"nifty_1": [1], "sensex_1": [2], "vix_1": [3]}, index=d.cut)
    ev = pd.DataFrame({"id": d.id, "date": d.end, "total": [2], "qib": [1], "retail": [3], "nii": [6]})
    q = pd.DataFrame({"id": d.id, "observed": d.end, "available": d.end, "premium": [10]})
    v = windows(m, ev, q, d)
    assert v[0, -1, 7] == pytest.approx(0.1)
    assert v[0, -1, 3] == pytest.approx(np.log(3))


def test_api(monkeypatch):
    c = TestClient(main.app)
    mock = dict(
        issues=[dict(id="x", company="Demo", listed="2024-04-01", board="SME")], daily=[], scores=[]
    )
    monkeypatch.setattr(main, "payload", lambda: mock)
    assert len(c.get("/api/issues?board=SME&year=2024&q=demo").json()) == 1
    assert c.get("/api/issues/x").status_code == 200
    assert c.get("/api/issues/fake").status_code == 404
    assert c.get("/api/models").json() == []
    assert c.get("/api/issues?limit=0").status_code == 422
    assert (
        c.post(
            "/api/dcf", json=dict(flows=[10], rate=0.1, growth=0.1, debt=2, cash=1, shares_cr=1)
        ).status_code
        == 422
    )
    assert (
        c.post(
            "/api/dcf", json=dict(flows=[10], rate=0.1, growth=0.02, debt=2, cash=1, shares_cr=1)
        ).json()["inr_per_share"]
        > 100
    )


@pytest.mark.skipif(not Path(ft.DB).exists(), reason="local archive run")
def test_actual_build():
    with duckdb.connect(ft.DB, read_only=True) as con:
        checks = con.execute("""select count(*)-count(distinct (id,stage)),count(*) filter(where cut>=listed),
                  count(*) filter(where stage='announcement' and qib is not null) from snapshots""").fetchone()
        assert checks == (0, 0, 0)
        assert con.execute("select count(distinct year(listed)) from issues").fetchone()[0] == 9
    p = pd.read_csv("results/predictions.csv")
    assert (p.trained_through < p.cut).all()
    assert p.query("model!='Logistic'").pred.notna().all()
    client = TestClient(main.app)
    assert client.get("/").status_code == 200
    assert client.get("/figures/01.png").status_code == 200
    assert client.get("/figures/99.png").status_code == 404
    assert client.get("/api/issues?year=2018").json()
