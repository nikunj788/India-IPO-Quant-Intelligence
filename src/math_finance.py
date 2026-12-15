import numpy as np
import pandas as pd
import re


def dcf(cashflows, rate, growth, debt, cash, shares_cr):
    """Enterprise cash flows and balances in crore, shares in crore, rates decimal."""
    if not len(cashflows) or rate <= growth or growth <= -1 or shares_cr <= 0:
        raise ValueError("Require cash flows, WACC > g > -1 and positive shares")
    discount = (1 + rate) ** np.arange(1, len(cashflows) + 1)
    tv = cashflows[-1] * (1 + growth) / (rate - growth)
    return (
        sum(np.array(cashflows) / discount) + tv / discount[-1] - debt + cash
    ) / shares_cr


def acceleration(now, previous, days):
    if min(now, previous) < 0 or days <= 0:
        raise ValueError("invalid demand or elapsed days")
    return (np.log1p(now) - np.log1p(previous)) / days


def tone(text):
    words = re.findall("[a-z]+", text.lower())
    signs = {
        "oversubscribed": 1,
        "strong": 1,
        "growth": 1,
        "robust": 1,
        "profit": 1,
        "gains": 1,
        "subdued": -1,
        "undersubscribed": -1,
        "weak": -1,
        "risk": -1,
        "loss": -1,
        "slow": -1,
        "decline": -1,
        "fraud": -1,
    }
    scores = [
        signs[w] * (-1 if i and words[i - 1] in ("not", "no") else 1)
        for i, w in enumerate(words)
        if w in signs
    ]
    return float(np.mean(scores)) if scores else 0.0


def finbert(texts, local_model):
    """Explicit, offline alternative for an authorised model directory."""
    from transformers import pipeline

    pipe = pipeline(
        "text-classification",
        model=str(local_model),
        tokenizer=str(local_model),
        model_kwargs={"local_files_only": True},
    )
    return [
        sum(
            {"positive": 1, "negative": -1, "neutral": 0}[x["label"].lower()]
            * x["score"]
            for x in dist
        )
        for dist in pipe(list(texts), top_k=None, truncation=True, max_length=512)
    ]


def historical_premium(data, cut, listed, reference):
    """No extrapolation, late backfills or live issues. Daily last known quote."""
    if pd.isna(cut) or listed <= cut or not reference > 0:
        return {}
    a = data[
        (data.observed <= cut)
        & (data.available <= cut)
        & (data.observed < data.listed if "listed" in data else data.observed < listed)
    ]
    a = a.sort_values(["observed", "available"]).drop_duplicates(
        "observed", keep="last"
    )
    if a.empty:
        return {}
    p = a.premium
    delta = p.diff()
    v = 100 * delta / reference / a.observed.diff().dt.days
    return dict(
        gir=100 * p.iloc[-1] / reference,
        gmp_move=delta.iloc[-1],
        gmp_speed=v.iloc[-1],
        gmp_vol=v.tail(5).std(),
        GMF=v.diff().iloc[-1],
        gmp_age=(cut - a.observed.iloc[-1]).days,
    )


def scenario(samples, draws=10000, seed=42):
    x = np.asarray(samples, float)
    x = x[np.isfinite(x)]
    if x.size < 2:
        raise ValueError("insufficient history")
    return np.random.default_rng(seed).choice(x, draws)


def simulate_paths(seed=41):
    """Unitless invented paths, solely for diagnostic charts."""
    rng = np.random.default_rng(seed)
    q = np.cumsum(rng.normal(size=(80, 7)), axis=1) * 2 + 8
    return q, q[:, -1] + rng.normal(0, 6, len(q))
