"""Event-time financial features. Units are percentage points except where noted."""

import re
import duckdb
import numpy as np
import pandas as pd
from .math_finance import historical_premium, tone
from .collect import PRIVATE, CATS, END

FACTORS = "GMF SAF ICF VDF MMF EQF BSF IMHI GMRI SPD PDF SRF AIQF LDF LRF".split()
GREY = "GMF GMRI SPD LDF gir gmp_speed gmp_move gmp_vol gmp_age".split()
BASE = "sme band_low band_high width lot ticket face size anchor_pct anchor_cr anchor_shares fresh ofs promoter_pre promoter_post shares revenue prior_sales pat prior_pat equity prior_equity assets prior_assets debt prior_debt reserves nav eps ebitda ebitda_margin margin roe roce de sales_growth pat_growth cap pe pb ps ev_ebitda sector_pe cfo cash liabilities news investor total qib nii retail employee qib_fii qib_mf nii_big nii_small nifty sensex vix yield10 fpi_lag fii dii fii_5 dii_5 prior_gain prior_n sector_gain prior_d30 mf_flow sector_flow repo inflation gdp".split()
FEATURES = (
    BASE
    + [
        f"{key}_{n}"
        for key in ["nifty", "sensex", "vix", "sector"]
        for n in [1, 5, 20, 60]
    ]
    + FACTORS
    + GREY[4:]
)
SECTOR = {
    "bank": "bank",
    "auto": "auto",
    "pharma": "pharma",
    "it": "software|it enabled|computers",
    "realty": "real estate|residential commercial",
    "energy": "oil|gas distribution|power generation|refiner",
    "metal": "metal|iron & steel|aluminium",
    "infra": "construction|infrastructure",
    "fmcg": "food|personal care|dairy|beverage",
}
DB = "data/processed/ipo.duckdb"


def safe(a, b):
    return a / b.where(b > 1.0e-6)


def sector_index(name):
    return next(
        (key for key, pattern in SECTOR.items() if re.search(pattern, str(name), re.I)),
        None,
    )


def licensed(name, columns):
    file = PRIVATE / (name + ".csv")
    if not file.exists():
        return pd.DataFrame(columns=columns)
    a = pd.read_csv(file)[columns]
    if a.source.isna().any() or a.id.isna().any():
        raise ValueError("missing provenance")
    for field in set(columns) & {"observed", "available"}:
        a[field] = pd.to_datetime(a[field], format="%Y-%m-%d", errors="raise")
        if a[field].isna().any():
            raise ValueError("missing timestamp")
    if "observed" in a:
        if (a.observed > a.available).any() or a.duplicated(
            ["id", "observed", "available"]
        ).any():
            raise ValueError("invalid quote vintage")
    return a


def signals(d, e, news, premiums, extra, stage):
    # Each input is keyed by its first usable calendar date. One row per offering at each landmark.
    d = d.copy()
    d["cut"] = {
        "announcement": d.announcement,
        "opening": d.start,
        "mid": d.start + pd.to_timedelta(((d.end - d.start).dt.days // 2), unit="D"),
        "close": d.end,
    }[stage]
    d = d[d.cut.notna() & (d.cut < d.listed)].copy()
    if stage != "close":
        d = d[d.cut < d.end].copy()
        d[CATS] = np.nan
        d["demand_source"] = None
    if stage == "announcement":
        d["sector"] = None
        for key in BASE:
            if key in d and key != "sme":
                d[key] = np.nan
    d["SAF"] = np.nan
    if not e.empty:
        history = (
            e.merge(d[["id", "cut"]], on="id").query("date<=cut").sort_values("date")
        )
        group = history.groupby("id")
        history["SAF"] = (
            np.log1p(history.total).groupby(history.id).diff()
            / group.date.diff().dt.days
        )
        latest = history.drop_duplicates("id", keep="last").set_index("id")
        d["SAF"] = d.id.map(latest.SAF)
        if stage != "close":
            for k in ("total", "retail", "nii", "qib"):
                d[k] = d.id.map(latest[k])
    if not extra.empty:
        a = (
            extra.merge(d[["id", "cut"]])
            .query("available<=cut")
            .sort_values("available")
        )
        for k in extra.columns.difference(["id", "available", "source"]):
            values = d.id.map(
                a.dropna(subset=k).drop_duplicates("id", keep="last").set_index("id")[k]
            )
            d[k] = values.fillna(d[k]) if k in d else values
    for k in "cash cfo sector_flow mf_flow sector_pe investor repo inflation gdp anchor_hhi liabilities ebitda".split():
        if k not in d:
            d[k] = np.nan
    n = news.merge(d[["id", "cut"]], on="id")
    n = n[n.available.between(n.cut - pd.Timedelta("30D"), n.cut)]
    d["news"] = d.id.map(n.groupby("id").score.mean())
    for k in GREY:
        d[k] = np.nan
    if not premiums.empty:
        for i, row in d.iterrows():
            quotes = premiums[premiums.id == row.id]
            if quotes.empty:
                continue
            for k, v in historical_premium(
                quotes, row.cut, row.listed, row.band_high
            ).items():
                d.at[i, k] = v
    return d


def values(d):
    d["sme"] = d.board.eq("SME").astype(int)
    d["width"] = 100 * (safe(d.band_high, d.band_low) - 1)
    d["ticket"] = d.lot * d.band_high
    d["ebitda_estimate"] = d.revenue * d.ebitda_margin / 100
    d["ebitda"] = d.ebitda.fillna(d.ebitda_estimate)
    d["margin"] = 100 * safe(d.pat, d.revenue)
    d["roe"] = d.roe.fillna(100 * safe(d.pat, d.equity))
    d["de"] = d.de.fillna(safe(d.debt, d.equity))
    d["sales_growth"] = 100 * (safe(d.revenue, d.prior_sales) - 1)
    d["pat_growth"] = 100 * (safe(d.pat, d.prior_pat) - 1)
    d["cap"] = d.band_high * d.shares / 1e7
    d["pe"] = safe(d.cap, d.pat)
    d["pb"] = safe(d.cap, d.equity)
    d["ps"] = safe(d.cap, d.revenue)
    d["ev_ebitda"] = safe(d.cap + d.debt - d.cash, d.ebitda)
    d["anchor_pct"] = d.anchor_pct.fillna(100 * safe(d.anchor_cr, d["size"])).where(
        lambda s: s.between(0, 100)
    )
    d["AIQF"] = d.anchor_pct / 100 * (1 - d.anchor_hhi)
    d["PDF"] = (d.promoter_pre - d.promoter_post) / 100 + safe(d.ofs, d["size"])
    d["LRF"] = safe(d.ticket, d["size"] * 1e7) * 1e6
    d["EQF"] = safe(d.cfo, d.pat)
    d["ICF"] = np.log1p(d.qib) - 0.5 * (np.log1p(d.nii) + np.log1p(d.retail))
    d["BSF"] = d[["news", "investor"]].mean(axis=1)
    d["SPD"] = np.log1p(d.total) - np.arcsinh(d.gir / 10)
    d["gpe"] = d.open_return - d.gir
    return d


def history(d, listed):
    # Strict inequalities exclude all same-day outcomes, even for simultaneous issues.
    con = duckdb.connect()
    con.register("current_rows", d[["id", "cut", "board", "sector"]])
    con.register(
        "past",
        listed[
            [
                "id",
                "listed",
                "board",
                "sector",
                "open_return",
                "total",
                "pe",
                "gpe",
                "due30",
                "d30",
            ]
        ],
    )
    frame = con.execute("""
      SELECT c.id,
        count(p.id) FILTER (WHERE p.listed>=c.cut-INTERVAL 90 DAY) prior_n,
        median(p.open_return) FILTER (WHERE p.listed>=c.cut-INTERVAL 90 DAY) prior_gain,
        median(p.d30) FILTER (WHERE p.due30<c.cut AND p.due30>=c.cut-INTERVAL 180 DAY) prior_d30,
        median(p.open_return) FILTER (WHERE c.sector=p.sector) sector_gain,
        CASE WHEN count(p.pe) FILTER (WHERE c.sector=p.sector)>=3
          THEN median(p.pe) FILTER (WHERE c.sector=p.sector) END peer,
        avg(abs(p.gpe)) AS mae, avg(p.gpe) AS bias,
        median(ln(1+p.total)) FILTER (WHERE p.listed>=c.cut-INTERVAL 90 DAY) heat
      FROM current_rows c LEFT JOIN past p ON p.listed<c.cut AND p.board=c.board AND c.id<>p.id
      GROUP BY c.id""").df()
    con.close()
    d = d.merge(frame, on="id", validate="1:1")
    d["peer_basis"] = np.where(
        d.sector_pe.notna(), "supplied", np.where(d.peer.notna(), "prior IPOs", None)
    )
    d["sector_pe"] = d.sector_pe.fillna(d.peer)
    d["VDF"] = safe(d.pe, d.sector_pe) - 1
    d["peer_price"] = safe(d.pat * 1e7, d.shares) * d.sector_pe
    d["IMHI"] = np.log1p(d.prior_n) + d.prior_gain / 100 + d.heat
    d["GMRI"] = 1 / (1 + d.mae / 100)
    d["LDF"] = d.bias
    return d


def context(d, m):
    available = m.reindex(d.cut, method="ffill", tolerance=pd.Timedelta("5D")).set_axis(
        d.index
    )
    broad = [k for k in available.columns if k.split("_")[0] not in SECTOR]
    d = pd.concat([d, available[broad]], axis=1).copy()
    d["index_name"] = d.sector.map(sector_index)
    for n in (1, 5, 20, 60):
        d[f"sector_{n}"] = np.select(
            [d.index_name.eq(k).fillna(False).to_numpy(bool) for k in SECTOR],
            [available[f"{k}_{n}"] for k in SECTOR],
            default=np.nan,
        )
    d["MMF"] = (d.nifty_20 + d.sensex_20) / 2 - d.vix_5 * 0.1
    d["SRF"] = d.sector_20 - d.nifty_20
    d["benchmark"] = 100 * (d.listed.map(m.nifty) / d.end.map(m.nifty) - 1)
    d["abnormal"] = d.close_return - d.benchmark
    d["valuation_gap"] = 100 * (safe(d["first"], d.peer_price) - 1)
    return d


def build():
    with duckdb.connect(DB) as db:
        d = db.table("issues").df()
        m = db.table("market").df().set_index("date").sort_index()
        e = db.table("daily").df()
    news = (
        pd.read_csv("data/news.csv", parse_dates=["available"])
        .merge(d[["symbol", "id"]], on="symbol")
        .drop(columns="symbol")
    )
    add = licensed("news", ["id", "available", "text", "source"])
    if not add.empty:
        news = pd.concat([news, add])
    news = news.drop_duplicates(["id", "text", "available"]).copy()
    news["score"] = news.text.map(tone)
    premiums = licensed("gmp", ["id", "observed", "available", "premium", "source"])
    extra = licensed(
        "inputs",
        "id available source cfo cash ebitda liabilities sector_flow mf_flow investor repo inflation gdp sector_pe anchor_hhi".split(),
    )
    if not premiums.empty:
        listed = premiums.id.map(d.set_index("id").listed)
        if (
            listed.isna().any()
            or (listed > pd.Timestamp(END)).any()
            or (premiums.observed >= listed).any()
        ):
            raise ValueError("historical, listed sample only")
    datasets = []
    for stage in ("close", "opening", "mid", "announcement"):
        a = values(signals(d, e, news, premiums, extra, stage))
        if stage == "close":
            past = d[
                [
                    "id",
                    "listed",
                    "board",
                    "sector",
                    "open_return",
                    "total",
                    "due30",
                    "d30",
                ]
            ].merge(a[["id", "pe", "gpe"]], how="left")
        a = context(history(a, past), m)
        a["stage"] = stage
        datasets.append(a)
    df = pd.concat(datasets, ignore_index=True).replace([np.inf, -np.inf], np.nan)
    assert not df.duplicated(["id", "stage"]).any()
    df["year"] = df.listed.dt.year
    with duckdb.connect(DB) as db:
        db.execute("create or replace table snapshots as select * from df")
        db.execute("create or replace table news as select * from news")
        db.execute("create or replace table premiums as select * from premiums")
    df.query("stage=='close'").to_csv("results/factor_analysis.csv", index=False)
    print(df.groupby("stage")[["id", "qib", "SAF", "GMF", "VDF", "BSF", "SRF"]].count())
    return df


if __name__ == "__main__":
    build()
