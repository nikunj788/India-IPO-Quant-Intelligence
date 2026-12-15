"""Join archive vintages conservatively. All dates are Indian calendar days."""

from pathlib import Path
import re, json, hashlib
import duckdb
import pandas as pd
import numpy as np
from .sources import RAW

OUT = Path("results")
PRIVATE = Path("data/private")
END = "2026-12-14"


def clean(s):
    return re.sub(
        r"[^a-z0-9]",
        "",
        re.sub(r"\b(limited|ltd|private|pvt)\b", "", str(s).lower()).replace(
            "&", "and"
        ),
    )


def csv(name):
    return pd.read_csv(RAW / (name + ".csv"), low_memory=False)


def read(file):
    return json.loads(file.read_bytes()) if file.is_file() else {}


def manifest():
    records = []
    for path in RAW.rglob("*.meta"):
        data = read(path)
        f = path.with_suffix("")
        if hashlib.sha256(f.read_bytes()).hexdigest() != data["sha256"]:
            raise ValueError("Source changed: " + str(f))
        records.append(dict(file=f.as_posix(), **data))
    return pd.DataFrame(records)


def band(s):
    values = [float(v) for v in re.findall(r"\d+(?:\.\d+)?", str(s).replace(",", ""))]
    if len(values) in (1, 2) and 0 < values[0] <= values[-1]:
        return values[0], values[-1]
    return np.nan, np.nan


def archive():
    base = csv("listings")
    detail = csv("detail").drop_duplicates("issue_id", keep=False).set_index("issue_id")
    size = csv("size").set_index("issue_id")
    base["isin"] = base.issue_id.map(detail.nse_isin).where(
        base.price_exchange == "NSE", base.issue_id.map(detail.bse_isin)
    )
    base["end"] = base.issue_id.map(
        size.offer_close_date.where(size.close_date_basis == "published")
    )
    base["board"] = base.board_type.map({"SME Board": "SME", "Main Board": "Mainboard"})
    base["symbol"] = base.nse_symbol.fillna(base.bse_symbol)
    base["source"] = "verification"
    base = base.rename(
        columns=dict(
            issue_id="id",
            company_name="company",
            listing_date="listed",
            issue_price_inr="price",
            listing_open_inr="first",
            listing_close_inr="last",
            price_exchange="exchange",
        )
    )
    keep = "id company board listed price first last exchange symbol isin end source".split()
    return base[keep].to_dict("records")


def universe():
    rows = archive()
    indexed = {}
    for r in rows:
        for alias in [r["symbol"], r["isin"], clean(r["company"])]:
            if pd.notna(alias) and alias:
                indexed.setdefault((r["listed"], str(alias).lower()), set()).add(
                    r["id"]
                )
    ids = {r["id"]: r for r in rows}
    audit = []
    for x in read(RAW / "index.json")["issues"]:
        date = x.get("listing") or ""
        if (
            x["offer_type"] != "ipo"
            or x.get("partly_paid")
            or x.get("board") not in ("mainboard", "sme")
            or not "2018" <= date <= END
        ):
            continue
        t = read(RAW / "issues" / (x["slug"] + ".json"))
        if t and t.get("listing_date") != date:
            t = {}
        aliases = [x["symbol"], clean(x["name"]), t.get("isin")]
        match = set().union(
            *(indexed.get((date, str(a).lower()), set()) for a in aliases if a)
        )
        code = x["slug"]
        price = x["price"]
        if "2020" <= date <= "2026-10-06":
            if len(match) != 1:
                audit.append((code, "unmatched overlap", date))
                continue
            r = ids[next(iter(match))]
            if r.get("slug") or (price and abs(r["price"] - price) > 0.01):
                audit.append((code, "conflicting price or alias", date))
                continue
            r["source"] = "verification + ipos.markets"
        else:
            if not price or price <= 0 or not x.get("open") or not x.get("close"):
                audit.append((code, "invalid terms", date))
                continue
            l = t.get("listing") or {}
            r = dict(
                id="i-" + code,
                company=x["name"],
                board="SME" if x["board"] == "sme" else "Mainboard",
                listed=date,
                price=price,
                first=l.get("open"),
                last=l.get("close"),
                symbol=x.get("symbol"),
                isin=t.get("isin"),
                exchange="NSE"
                if t.get("seen_nse")
                else "BSE"
                if t.get("on_bse")
                else None,
                source="ipos.markets",
            )
            rows.append(r)
        lo, hi = band(x["band"])
        terms = t.get("price_band") or {}
        if isinstance(terms, dict):
            lo, hi = terms.get("min") or lo, terms.get("max") or hi
        if not (0 < (lo or 0) <= r["price"] <= (hi or 0)):
            lo = hi = None
        if t.get("isin") and pd.isna(r.get("isin")):
            r["isin"] = t["isin"]
        if x.get("symbol"):
            r["symbol"] = x["symbol"]
        listing = t.get("listing") or {}
        r.update(
            slug=code,
            start=x.get("open"),
            end=x.get("close") or r.get("end"),
            sector=x["sector"],
            band_low=lo,
            band_high=hi,
            size=x["size"],
            total=x["sub"],
            anchor_pct=x.get("anchor_pct"),
            anchor_cr=t.get("anchor_cr"),
            anchor_shares=t.get("anchor_shares"),
            lot=t.get("lot_size"),
            fresh=t.get("fresh_issue_cr"),
            ofs=t.get("ofs_cr"),
            face=t.get("face_value"),
            high=listing.get("high"),
            low=listing.get("low"),
            announcement=t.get("drhp_date"),
            rhp=(t.get("documents") or {}).get("rhp"),
            demand_source="ipos.markets",
        )
        sub = (t.get("subscription") or {}).get("latest") or {}
        if sub.get("final"):
            for label, a in (sub.get("categories") or {}).items():
                for term, field in [
                    ("qualified institutional", "qib"),
                    ("non institutional", "nii"),
                    ("retail individual", "retail"),
                    ("employee", "employee"),
                ]:
                    if term in label.lower().replace("-", " ") and isinstance(a, dict):
                        r[field] = a.get("times")
    df = pd.DataFrame(rows).sort_values(["listed", "id"]).reset_index(drop=True)
    for field in [
        "first",
        "last",
        "price",
        "high",
        "low",
        "size",
        "lot",
        "band_high",
        "band_low",
    ]:
        df[field] = pd.to_numeric(df[field], errors="coerce").where(lambda s: s > 0)
    for field in ["start", "end", "listed", "announcement"]:
        df[field] = pd.to_datetime(df[field], format="mixed", errors="coerce")
    df.loc[df.end >= df.listed, "end"] = pd.NaT
    df.loc[df.start > df.end, "start"] = pd.NaT
    df.loc[df.announcement >= df.start, "announcement"] = pd.NaT
    df["open_return"] = 100 * (df["first"] / df.price - 1)
    df["close_return"] = 100 * (df["last"] / df.price - 1)
    collision = df["isin"].notna() & df.duplicated("isin", keep=False)
    for rec in df[collision].itertuples():
        audit.append((rec.id, "ambiguous ISIN withheld", str(rec.listed.date())))
    df.loc[collision, "isin"] = None
    if df.id.duplicated().any() or df.board.isna().any():
        raise ValueError("unresolved identifiers or board")
    return df, pd.DataFrame(audit, columns=["slug", "reason", "listed"])


FUND = {
    "revenue": "revenue_fy_latest_cr",
    "prior_sales": "revenue_fy_prior_cr",
    "pat": "pat_fy_latest_cr",
    "prior_pat": "pat_fy_prior_cr",
    "assets": "assets_fy_latest_cr",
    "equity": "networth_fy_latest_cr",
    "debt": "borrowing_fy_latest_cr",
    "reserves": "reserves_fy_latest_cr",
    "roe": "kpi_roe",
    "roce": "kpi_roce",
    "de": "kpi_debt_equity",
    "ebitda_margin": "kpi_ebitda_margin",
    "nav": "kpi_nav",
    "eps": "eps_pre",
    "promoter_pre": "promoter_pre_pct",
    "promoter_post": "promoter_post_pct",
    "shares": "shares_post_issue",
    "fresh": "fresh_issue_cr",
    "ofs": "ofs_cr",
    "anchor_cr": "anchor_amount_cr",
    "anchor_shares": "anchor_shares",
    "lot": "lot_size",
    "face": "face_value",
    "size": "total_issue_size_cr",
    "expenses": "issue_expenses_cr",
    "high": "list_high",
    "low": "list_low",
    "prior_equity": "networth_fy_prior_cr",
    "prior_debt": "borrowing_fy_prior_cr",
    "prior_assets": "assets_fy_prior_cr",
}
CATS = "qib nii retail employee total qib_fii qib_mf nii_big nii_small".split()


def enrich(df):
    for k in [*FUND, *CATS]:
        if k not in df:
            df[k] = np.nan
    d = df.set_index("id").to_dict("index")
    bykey = {
        (r["symbol"], str(r["listed"].date())): i
        for i, r in d.items()
        if pd.notna(r["symbol"])
    }
    for f in csv("fund").to_dict("records"):
        key = bykey.get((f["symbol"], f["listing_date"]))
        if key is None:
            continue
        r = d[key]
        if r["price"] != f["issue_price"] or (
            pd.notna(r["isin"]) and f["isin"] != r["isin"]
        ):
            continue
        if f["ipo_end"] >= f["listing_date"]:
            continue
        r.update(
            start=pd.Timestamp(f["ipo_start"]),
            end=pd.Timestamp(f["ipo_end"]),
            sector=f["industry"] if pd.notna(f["industry"]) else r["sector"],
            fund_source=f["cg_url"],
        )
        if pd.isna(r.get("band_high")):
            r["band_low"], r["band_high"] = band(f["price_band"])
        fy = pd.to_datetime(f["fy_latest_label"], errors="coerce", dayfirst=True)
        if fy < r["start"] and f["fin_unit"] == "cr":
            r["fy"] = fy
            for k, c in FUND.items():
                if pd.notna(f[c]):
                    r[k] = f[c]
        if f["sub_is_final"] == True and f["sub_suspect"] != True:
            for cat in CATS:
                val = f[
                    "sub_total_x_allexch" if cat == "total" else "sub_" + cat + "_x"
                ]
                if pd.notna(val):
                    r[cat] = val
            r["demand_source"] = "NSE categories / all-exchange total"
    events = []
    for key, r in d.items():
        if not pd.notna(r.get("slug")):
            continue
        a = read(RAW / "issues" / (r["slug"] + ".json"))
        if a.get("listing_date") != str(r["listed"].date()):
            continue
        daily = {}
        for item in sorted(
            (a.get("subscription") or {}).get("snapshots", []),
            key=lambda s: s.get("as_of", ""),
        ):
            stamp = pd.to_datetime(item.get("as_of"), utc=True, errors="coerce")
            if pd.isna(stamp):
                continue
            day = stamp.tz_convert("Asia/Kolkata").tz_localize(None).normalize()
            total = item.get("total_times")
            if not r["start"] <= day <= r["end"] or not total or total <= 0:
                continue
            rec = dict(
                id=key,
                date=day,
                total=total,
                source="https://ipos.markets/data/issue/" + r["slug"] + ".json",
            )
            for label, entry in (item.get("categories") or {}).items():
                for term, k in [
                    ("qualified institutional", "qib"),
                    ("non institutional", "nii"),
                    ("retail individual", "retail"),
                ]:
                    if term in label.lower().replace("-", " "):
                        rec[k] = entry.get("times")
            daily[day] = rec
        events.extend(daily.values())
    for f in csv("list").to_dict("records"):
        key = bykey.get((f["symbol"], f["listing_date"]))
        if key is None or not f["symbol"] or pd.isna(f["symbol"]):
            continue
        r = d[key]
        if pd.notna(r["end"]) and f["close_date"] != str(r["end"].date()):
            continue
        if not f["price_band_min_inr"] <= r["price"] <= f["price_band_max_inr"]:
            continue
        if pd.isna(r["lot"]):
            r["lot"] = f["lot_size_shares"]
        if pd.isna(r["total"]) and pd.notna(f["subscription_times"]):
            r.update(total=f["subscription_times"], demand_source="The IPO List")
        data = read(RAW / "days" / (str(f["slug"]) + ".json"))
        for event in data.get("subscription_by_day", []):
            stamp = pd.Timestamp(event["date"])
            if r["start"] <= stamp <= r["end"]:
                rec = {
                    k: event.get(k + "_times")
                    for k in ("qib", "nii", "retail", "total")
                }
                events.append(dict(id=key, date=stamp, source=f["url"], **rec))
                if stamp == r["end"]:
                    for k, v in rec.items():
                        if v is not None:
                            r[k] = v
                    r["demand_source"] = "The IPO List"
    events = pd.DataFrame(
        events, columns="id date source qib nii retail total".split()
    ).sort_values(["id", "date"])
    events = events.drop_duplicates(["id", "date"], keep="last")
    return pd.DataFrame.from_dict(d, orient="index").rename_axis(
        "id"
    ).reset_index(), events


def market():
    series = {}
    for symbol, name in dict(
        NSEI="nifty",
        BSESN="sensex",
        INDIAVIX="vix",
        NSEBANK="bank",
        CNXIT="it",
        CNXPHARMA="pharma",
        CNXAUTO="auto",
        CNXMETAL="metal",
        CNXFMCG="fmcg",
        CNXREALTY="realty",
        CNXENERGY="energy",
        CNXINFRA="infra",
    ).items():
        x = read(RAW / (symbol + ".json"))["chart"]["result"][0]
        dates = (
            pd.to_datetime(x["timestamp"], unit="s", utc=True)
            .tz_convert("Asia/Kolkata")
            .tz_localize(None)
            .normalize()
        )
        s = pd.Series(x["indicators"]["quote"][0]["close"], index=dates).dropna()
        s = s[~s.index.duplicated(keep="last")].sort_index()
        series[name] = s
        for n in [1, 5, 20, 60]:
            series[f"{name}_{n}"] = s.pct_change(n) * 100
    m = pd.DataFrame(series).sort_index().loc[:END].dropna(subset="nifty")
    for f, keys in [
        ("cash", {"FII_Net_Cr": "fii", "DII_Net_Cr": "dii"}),
        ("bond", {"Close": "yield10"}),
    ]:
        a = csv(f).rename(columns=keys)
        a.index = pd.to_datetime(a.Date)
        for col in keys.values():
            m[col] = a[col].reindex(m.index)
            if col != "yield10":
                m[col + "_5"] = m[col].rolling(5).sum()
    a = csv("fpi")
    a.index = pd.to_datetime(
        a.Year.astype(str) + a.Month, format="%Y%B"
    ) + pd.offsets.MonthBegin(2)
    m["fpi_lag"] = a.Equity_Net_Cr.sort_index().reindex(
        m.index, method="ffill", tolerance=pd.Timedelta("35D")
    )
    return m


def post(df, m):
    """Adjusted close to adjusted close on exact Nifty trading sessions."""
    paths = list((RAW / "prices").glob("*.parquet"))
    for n in [5, 30, 90, 180]:
        df[f"d{n}"] = np.nan
        df[f"due{n}"] = pd.NaT
    if not paths:
        return
    con = duckdb.connect()
    col = (
        con.execute("describe select * from read_parquet(?)", [str(paths[0])])
        .df()
        .column_name.to_list()
    )
    adj = next(
        c for c in col if c.lower().replace(" ", "").replace("_", "") == "adjclose"
    )
    px = con.execute(
        f"""select filename, Date, "Open" as op, "Close" as cl, "{adj}" as adj, Volume from read_parquet(?,filename=true,union_by_name=true) where Date >= '2018-01-01'""",
        [[str(p) for p in paths]],
    ).df()
    con.close()
    panels = {
        Path(file).stem: g.set_index("Date").sort_index()
        for file, g in px.groupby("filename")
    }
    for i, r in df.iterrows():
        stem = str(r.symbol) + ("_NS" if r.exchange == "NSE" else "_BO")
        g = panels.get(stem)
        if (
            g is None
            or r.listed not in g.index
            or r.listed not in m.index
            or not g.index.is_unique
        ):
            continue
        start = g.loc[r.listed]
        if not (
            start.adj > 0
            and start.cl > 0
            and r["last"] > 0
            and abs(start.op / start.cl - r["first"] / r["last"]) < 0.003
        ):
            continue
        for n in [5, 30, 90, 180]:
            pos = m.index.get_loc(r.listed) + n
            if pos >= len(m):
                continue
            day = m.index[pos]
            if day in g.index and g.at[day, "Volume"] > 0 and g.at[day, "adj"] > 0:
                df.at[i, f"d{n}"] = 100 * (g.at[day, "adj"] / start.adj - 1)
                df.at[i, f"due{n}"] = day
