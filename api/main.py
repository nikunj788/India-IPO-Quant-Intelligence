"""Local, read-only API. No live premium endpoint or unrestricted file serving."""

from pathlib import Path
import json
from functools import lru_cache
import duckdb
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel, Field
from src.collect import OUT
from src.features import DB, FACTORS
from src.math_finance import dcf
from src.regimes import PROBS

app = FastAPI(title="India IPO • Historical research", version="1.0")


def rows(df):
    return json.loads(
        df.to_json(orient="records", date_format="iso", double_precision=5)
    )


def table(name):
    return pd.read_csv(OUT / (name + ".csv"))


@lru_cache(maxsize=1)
def payload():
    with duckdb.connect(DB, read_only=True) as con:
        d = con.table("issues").df()
        daily = con.table("daily").df()
        news = con.table("news").df()
    f = table("factor_analysis")
    pred = table("predictions")
    h = pred.query(
        "stage=='close' and period=='holdout' and target=='open_return' and model=='Ensemble'"
    )
    r = table("regimes")
    fields = (
        "cut cap pe ps pb de roe roce ebitda ebitda_estimate margin ticket peer_price peer_basis sector_pe nifty_20 sensex_20 vix vix_5 sector_20 fii dii fpi_lag news abnormal prior_gain prior_d30".split()
        + FACTORS
    )
    joined = (
        d.drop(columns=[k for k in fields if k in d])
        .merge(f[["id"] + fields], on="id", how="left")
        .merge(r[["cut", "state"] + PROBS], on="cut", how="left")
        .merge(h[["id", "pred", "lo", "hi", "probability"]], on="id", how="left")
    )
    return dict(
        issues=rows(joined),
        daily=rows(daily),
        news=rows(news),
        scores=rows(table("model_metrics")),
        sensitivity=rows(table("significance")),
        gallery=json.loads((OUT / "gallery.json").read_text(encoding="utf8")),
        shap=rows(table("shap")),
        factors=FACTORS,
    )


def html():
    page = Path("dashboard/index.html").read_text(encoding="utf8")
    return page.replace(
        "/*DATA*/null", json.dumps(payload(), ensure_ascii=True).replace("<", r"\u003c")
    )


@app.get("/", response_class=HTMLResponse)
def home():
    return html()


@app.get("/api/issues")
def issues(
    board: str | None = None,
    year: int | None = None,
    q: str = "",
    limit: int = Query(100, ge=1, le=5000),
):
    return [
        r
        for r in payload()["issues"]
        if (not board or r["board"] == board)
        and (not year or r["listed"][:4] == str(year))
        and q.lower() in r["company"].lower()
    ][:limit]


@app.get("/api/issues/{issue_id}")
def issue(issue_id: str):
    matches = [r for r in payload()["issues"] if r["id"] == issue_id]
    if not matches:
        raise HTTPException(404, "Unknown historical issue")
    return {
        "issue": matches[0],
        "daily": [r for r in payload()["daily"] if r["id"] == issue_id],
    }


@app.get("/api/models")
def models():
    return payload()["scores"]


@app.get("/figures/{number}.png")
def figure(number: int):
    path = OUT / "figures" / f"{number:02}.png"
    if not path.is_file():
        raise HTTPException(404)
    return FileResponse(path)


class Inputs(BaseModel):
    flows: list[float] = Field(min_length=1, max_length=30)
    rate: float
    growth: float
    debt: float
    cash: float
    shares_cr: float


@app.post("/api/dcf")
def valuation(x: Inputs):
    try:
        return dict(
            inr_per_share=dcf(x.flows, x.rate, x.growth, x.debt, x.cash, x.shares_cr)
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


if __name__ == "__main__":
    (OUT / "Terminal.html").write_text(html(), encoding="utf8")
