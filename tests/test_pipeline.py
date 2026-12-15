"""End-to-end test, including withheld licensed and late data, on an isolated synthetic store."""

from pathlib import Path
import numpy as np
import pandas as pd
import duckdb
import pytest
from threadpoolctl import threadpool_limits
from src import features as ft, study as st
from test_research import fixture


def test_pipeline(tmp_path, monkeypatch):
    db = str(tmp_path / "test.duckdb")
    for mod in (ft, st):
        monkeypatch.setattr(mod, "DB", db)
    monkeypatch.setattr(st, "OUT", tmp_path)
    monkeypatch.setattr(ft, "PRIVATE", tmp_path)
    monkeypatch.chdir(tmp_path)
    Path("results").mkdir()
    Path("data").mkdir()
    Path("data/news.csv").write_text("symbol,available,text,source\nTEST0,2018-01-07,weak,x\n")
    d = fixture(158).drop(
        columns=[
            "stage",
            "state",
            "news",
            "investor",
            "anchor_hhi",
            "sector_pe",
            "gir",
            "ebitda",
            "cfo",
            "cash",
            "liabilities",
            "sector_flow",
            "mf_flow",
            "repo",
            "gdp",
            "inflation",
            "index_name",
            *ft.GREY,
            *ft.FACTORS,
            *st.PROBS,
            "prior_n",
            "prior_d30",
            "prior_gain",
            "sector_gain",
            *[
                k
                for k in ft.FEATURES
                if k.split("_")[0] in ["vix", "nifty", "sector", "sensex", "fii", "dii"]
            ],
        ],
        errors="ignore",
    )
    d["price"] = 100.0
    d["total"] = np.arange(len(d)) % 25
    for n in [5, 90, 180]:
        d[f"d{n}"] = d.d30
        d[f"due{n}"] = d.listed + pd.to_timedelta(2 * n, unit="D")
    m = pd.DataFrame(dict(date=pd.date_range("2017-01-01", "2026-12-14")))
    # Include the market flow fields even when no cash series has been supplied.
    for field in ("fii", "dii", "fii_5", "dii_5"):
        m[field] = np.nan
    for col in [*ft.SECTOR, "nifty", "vix", "sensex"]:
        m[col] = np.arange(len(m)) + 5.0
        for n in [1, 5, 20, 60]:
            m[f"{col}_{n}"] = m[col].pct_change(n) * 100
    daily = d[["id", "start", "qib", "nii", "retail", "total"]].rename(columns={"start": "date"})
    with duckdb.connect(db) as con:
        con.execute("create table issues as select * from d")
        con.execute("create table market as select * from m")
        con.execute("create table daily as select * from daily")
    prem = pd.DataFrame(
        dict(id=d.id, observed=d.end, available=d.end, premium=d.pat, source="simulation")
    )
    prem.to_csv("gmp.csv", index=False)
    z = ft.build()
    assert z.query("stage=='close'").gir.notna().all()
    assert z.query("stage=='opening'").gir.isna().all()
    assert z.query("stage=='announcement'").revenue.isna().all()
    with threadpool_limits(limits=1):
        st.analyse(False)
    out = pd.read_csv("predictions.csv")
    assert "With GMP" in set(out.model)
    assert set(out.period) >= {"holdout", "rolling 2025", "expanding 2026"}
    assert (out.cut > out.trained_through).all()
    prem.loc[0, "observed"] = prem.loc[0, "available"] = d.listed.iloc[0]
    prem.to_csv("gmp.csv", index=False)
    with pytest.raises(ValueError):
        ft.build()
