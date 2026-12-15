"""Fetch public research inputs, keeping all source rows out of version control."""

from pathlib import Path
import datetime as dt
import hashlib
import json
import requests

RAW = Path("data/raw")
BASE = "https://raw.githubusercontent.com/"
URLS = {
    "listings.csv": BASE
    + "bebhuvan/ipo-performance-verification/main/data/verified/ipo_cohort_verified.csv",
    "after.csv": BASE
    + "bebhuvan/ipo-performance-verification/main/data/verified/post_listing_returns.csv",
    "fund.csv": BASE + "gagandt/ipo-ai/main/data/out/ipos.csv",
    "list.csv": "https://theipolist.in/data/ipos.csv",
    "index.json": "https://ipos.markets/data/issues_index.json",
    "cash.csv": BASE
    + "aswinv90/indian-market-historical-data/main/data/FLOWS/fii_dii_cash.csv",
    "fpi.csv": BASE
    + "aswinv90/indian-market-historical-data/main/data/FLOWS/fpi_monthly_history.csv",
    "bond.csv": BASE
    + "aswinv90/indian-market-historical-data/main/data/MACRO/in10y_bond_yield.csv",
    "detail.csv": BASE
    + "bebhuvan/ipo-performance-verification/main/data/verified/verification_detail.csv",
    "size.csv": BASE
    + "bebhuvan/ipo-performance-verification/main/data/verified/size_and_benchmark.csv",
}
for symbol in [
    "^NSEI",
    "^BSESN",
    "^INDIAVIX",
    "^NSEBANK",
    "^CNXIT",
    "^CNXPHARMA",
    "^CNXAUTO",
    "^CNXMETAL",
    "^CNXFMCG",
    "^CNXREALTY",
    "^CNXENERGY",
    "^CNXINFRA",
    "^CNXMEDIA",
]:
    URLS[symbol[1:] + ".json"] = (
        f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?period1=1504224000&period2=1797292800&interval=1d"
    )


def get(name, url, session=requests):
    RAW.mkdir(exist_ok=True, parents=True)
    path = RAW / name
    if path.exists():
        return
    try:
        r = session.get(url, timeout=35, headers={"User-Agent": "IPO-Research/1.0"})
        if r.status_code in (429, 403):
            return False
        r.raise_for_status()
        if r.content.lstrip().startswith(b"<"):
            raise ValueError("unexpected markup")
        if name.endswith(".json"):
            r.json()
        path.write_bytes(r.content)
        meta = dict(
            url=url,
            received=dt.datetime.now(dt.timezone.utc).isoformat(),
            sha256=hashlib.sha256(r.content).hexdigest(),
        )
        (RAW / (name + ".meta")).write_text(json.dumps(meta, indent=2))
        print(name, len(r.content), flush=True)
        return True
    except Exception as e:
        print(name, str(e)[:200], flush=True)


def details(daily):
    import csv, time, re

    if daily:
        rows = list(csv.DictReader((RAW / "list.csv").open(encoding="utf8")))
        todo = [
            r["slug"]
            for r in rows
            if r["status"] == "listed"
            and r["subscription_times"]
            and r["listing_date"] <= "2026-12-14"
        ]
        prefix, url = "days", "https://theipolist.in/data/ipos/"
    else:
        rows = json.loads((RAW / "index.json").read_bytes())["issues"]
        if "prices" in __import__("sys").argv:
            (RAW / "prices").mkdir(exist_ok=True)
            with requests.Session() as session:
                for r in sorted(
                    rows, key=lambda x: (x["board"] != "mainboard", str(x["listing"]))
                ):
                    sym = r.get("symbol")
                    if (
                        not sym
                        or not re.fullmatch("[A-Za-z0-9&_-]+", sym)
                        or r["offer_type"] != "ipo"
                        or not "2018" <= str(r["listing"]) <= "2026-12-14"
                    ):
                        continue
                    file = RAW / "issues" / (r["slug"] + ".json")
                    ids = (
                        json.loads(file.read_bytes()).get("symbols", {})
                        if file.is_file()
                        else {}
                    )
                    board = "BSE" if "bse" in ids and "nse" not in ids else "NSE"
                    suffix = "BO" if board == "BSE" else "NS"
                    name = "prices/" + sym + "_" + suffix + ".parquet"
                    if not (RAW / name).exists():
                        if (
                            get(
                                name,
                                BASE
                                + f"aswinv90/indian-market-historical-data/main/data/{board}/{sym}_{suffix}.parquet",
                                session,
                            )
                            is False
                        ):
                            break
                        time.sleep(0.45)
            return
        todo = [
            r["slug"]
            for r in sorted(
                rows,
                key=lambda x: (
                    "2020" <= str(x["listing"]) <= "2026-10-06",
                    x["board"] != "mainboard",
                    str(x["listing"]),
                ),
            )
            if r["offer_type"] == "ipo" and "2018" <= str(r["listing"]) <= "2026-12-14"
        ]
        prefix, url = "issues", "https://ipos.markets/data/issue/"
    (RAW / prefix).mkdir(exist_ok=True)
    with requests.Session() as session:
        for slug in todo:
            if not re.fullmatch("[a-zA-Z0-9_-]+", slug):
                continue
            name = f"{prefix}/{slug}.json"
            if not (RAW / name).exists():
                if get(name, url + slug + ".json", session) is False:
                    break
                time.sleep(0.5)


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        details(sys.argv[1] == "days")
        sys.exit()
    for name, url in URLS.items():
        get(name, url)
