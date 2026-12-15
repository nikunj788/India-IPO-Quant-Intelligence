"""Frozen holdout and purged calendar backtests. All prices in INR, returns in pp."""

import warnings
import duckdb
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.linear_model import (
    Ridge,
    LinearRegression,
    Lasso,
    BayesianRidge,
    LogisticRegression,
)
from sklearn.metrics import r2_score, roc_auc_score, mean_pinball_loss
from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor, DMatrix
from lightgbm import LGBMRegressor
from .features import DB, FEATURES, GREY
from .regimes import regimes, PROBS
from .collect import OUT
from threadpoolctl import threadpool_limits


def split(d, target, start, end, rolling=False):
    due = {"total": "end", "gir": "end"}.get(
        target, "due" + target[1:] if target.startswith("d") else "listed"
    )
    a = d.dropna(subset=[target, due]).sort_values(["cut", "id"])
    t = pd.Timestamp(start)
    train = a[(a[due] < t) & (a.cut < t)]
    if rolling:
        train = train[train.cut >= t - pd.DateOffset(years=3)]
    test = a[(a.cut >= t) & (a.cut < pd.Timestamp(end))]
    if set(train.id) & set(test.id):
        raise ValueError("issue in both partitions")
    return train, test


def matrices(train, test, fields):
    columns = [k for k in fields if train[k].count() >= 10 and train[k].nunique() > 1]
    a = train[columns].astype(float)
    b = test[columns].astype(float)
    for k in set(columns) & set(
        "qib retail nii total employee qib_mf qib_fii size lot ticket shares".split()
    ):
        a[k] = np.log1p(a[k])
        b[k] = np.log1p(b[k])
    lo, hi = a.quantile(0.01), a.quantile(0.99)
    med = a.median()
    a = a.fillna(med).clip(lo, hi, axis=1)
    b = b.fillna(med).clip(lo, hi, axis=1)
    sd = a.std().replace(0, 1)
    return ((a - a.mean()) / sd).to_numpy(), ((b - a.mean()) / sd).to_numpy(), columns


def logistic(X, y, Z):
    labels = (y > 0).astype(int)
    if len(set(labels)) == 1:
        return np.full(len(Z), labels.mean())
    return (
        LogisticRegression(C=0.08, max_iter=500).fit(X, labels).predict_proba(Z)[:, 1]
    )


def metrics(y, p, lo, hi, prob):
    y, p, prob = map(np.asarray, (y, p, prob))
    err = p - y
    result = dict(
        n=len(y),
        mae=np.abs(err).mean(),
        rmse=np.mean(err**2) ** 0.5,
        r2=r2_score(y, p) if len(y) > 1 else np.nan,
        bias=err.mean(),
        spearman=spearmanr(y, p).statistic
        if np.std(p) > 1e-9 and np.std(y) > 1e-9
        else np.nan,
        coverage=((y >= lo) & (y <= hi)).mean(),
        pinball=(
            mean_pinball_loss(y, lo, alpha=0.1) + mean_pinball_loss(y, hi, alpha=0.9)
        )
        / 2,
    )
    if np.isfinite(prob).all():
        result.update(classification(y, prob))
    return result


def classification(y, prob):
    result = {"n": len(y)}
    sign = y > 0
    pos = prob >= 0.5
    bins = np.minimum((prob * 10).astype(int), 9)
    ece = sum(abs((prob - sign)[bins == k].sum()) for k in range(10)) / len(y)
    result.update(
        auc=roc_auc_score(sign, prob) if len(set(sign)) > 1 else np.nan,
        brier=np.mean((prob - sign) ** 2),
        direction=(pos == sign).mean(),
        precision=(pos & sign).sum() / max(pos.sum(), 1),
        recall=(pos & sign).sum() / max(sign.sum(), 1),
        ece=ece,
    )
    return result


def block_delta(df, base, other, seed=38):
    """Paired mean absolute error reduction, resampling whole listing months."""
    wide = (
        df.pivot(index=["id", "listed", "actual"], columns="model", values="pred")[
            [base, other]
        ]
        .dropna()
        .reset_index()
    )
    wide["gain"] = (wide[base] - wide.actual).abs() - (wide[other] - wide.actual).abs()
    agg = wide.groupby(wide.listed.dt.to_period("M")).gain.agg(["sum", "size"])
    if len(agg) < 3:
        return {}
    pick = np.random.default_rng(seed).integers(0, len(agg), (4000, len(agg)))
    dist = agg["sum"].values[pick].sum(1) / agg["size"].values[pick].sum(1)
    avg = wide.gain.mean()
    return dict(
        baseline=base,
        challenger=other,
        n=len(wide),
        months=len(agg),
        mae_saved=avg,
        lower=np.quantile(dist, 0.025),
        upper=np.quantile(dist, 0.975),
        p=(1 + np.sum(abs(dist - avg) >= abs(avg))) / (len(dist) + 1),
    )


def run_fold(train, test, target, deep, aux, many=True):
    fields = [f for f in FEATURES if f not in GREY]
    if target == "total":
        fields = [
            k
            for k in fields
            if k not in ["total", "SAF", "ICF", "qib", "retail", "nii"]
        ]
    X, Z, cols = matrices(train, test, fields)
    y = train[target].values.astype(float)
    actual = test[target].values
    # Chronological, purged calibration tail within development history.
    split_date = train.cut.iloc[int(len(train) * 0.77)]
    due = (
        "due" + target[1:]
        if target.startswith("d")
        else ("end" if target in ("gir", "total") else "listed")
    )
    fit = train[train[due] < split_date]
    cal = train[train.cut >= split_date]
    if len(fit) < 20 or len(cal) < 8:
        return []
    U, V, _ = matrices(fit, cal, fields)
    a = fit[target].values.astype(float)
    b = cal[target].values.astype(float)
    residual = b - Ridge(alpha=150).fit(U, a).predict(V)
    low, high = np.quantile(residual, [0.1, 0.9])
    outputs = []

    def add(name, p, prob=None, limits=None):
        frame = test[["id", "board", "cut", "listed", "stage", "state"]].copy()
        frame["target"] = target
        frame["model"] = name
        frame["actual"] = actual
        frame["pred"] = p
        frame["lo"], frame["hi"] = (p + low, p + high) if limits is None else limits
        frame["probability"] = np.nan if prob is None else prob
        frame["trained_through"] = train[due].max()
        outputs.append(frame)

    median = float(np.median(y))
    add("Median", median, limits=np.quantile(y, [0.1, 0.9]))
    ridge = Ridge(alpha=150).fit(X, y).predict(Z)
    add("Ridge", ridge)
    if not many:
        return outputs
    for name, model in {
        "OLS": LinearRegression(),
        "Lasso": Lasso(alpha=0.7, max_iter=5000),
        "Bayesian": BayesianRidge(),
        "Forest": RandomForestRegressor(
            n_estimators=120, min_samples_leaf=8, n_jobs=2, random_state=42
        ),
        "LightGBM": LGBMRegressor(
            num_leaves=9,
            n_estimators=75,
            learning_rate=0.04,
            n_jobs=2,
            random_state=17,
            verbosity=-1,
        ),
    }.items():
        model.fit(X, y)
        with warnings.catch_warnings():
            warnings.filterwarnings(
                "ignore", message="X does not have valid feature names.*"
            )
            p = model.predict(Z)
        add(name, p)
    tree = XGBRegressor(
        max_depth=3,
        n_estimators=90,
        learning_rate=0.045,
        min_child_weight=8,
        n_jobs=2,
        random_state=17,
    )
    boost = tree.fit(X, y).predict(Z)
    add("XGBoost", boost)
    if aux is not None:
        vals = tree.get_booster().predict(DMatrix(Z), pred_contribs=True)
        shap = pd.DataFrame(vals, columns=cols + ["intercept"])
        shap.insert(0, "id", test.id.values)
        shap.to_csv(OUT / "shap.csv", index=False)
        assert np.allclose(vals.sum(1), boost, atol=0.001)
    p0 = logistic(U, a, V)
    raw = logistic(X, y, Z)
    probs = (
        LogisticRegression(C=10)
        .fit(p0[:, None], b > 0)
        .predict_proba(raw[:, None])[:, 1]
        if len(set(b > 0)) > 1
        else raw
    )
    # A classifier has no conditional return prediction. Store its scores separately.
    add("Logistic", np.full(len(Z), np.nan), probs)
    add("Ensemble", 0.5 * (ridge + boost), probs)
    for label, remove in {
        "No demand": "qib nii retail employee total qib_fii qib_mf nii_big nii_small SAF ICF",
        "No fundamentals": "assets pat prior_pat revenue prior_sales equity prior_equity prior_assets prior_debt debt ebitda ebitda_margin roe roce de cap ps pb pe eps nav margin pat_growth sales_growth VDF sector_pe cfo EQF ev_ebitda",
        "No sentiment": "news investor BSF",
        "No anchors": "AIQF anchor_pct anchor_shares anchor_cr",
    }.items():
        keep = [i for i, k in enumerate(cols) if k not in remove.split()]
        add(label, Ridge(alpha=150).fit(X[:, keep], y).predict(Z[:, keep]))
    for label, more in [("With regimes", PROBS), ("With GMP", GREY)]:
        if label == "With GMP" and (train.gir.count() < 30 or test.gir.count() < 10):
            continue
        u, v, _ = matrices(train, test, fields + more)
        add(label, Ridge(alpha=150).fit(u, y).predict(v))
    if deep:
        from .deep import windows, fit_sequence

        data = pd.concat([train, test], ignore_index=True)
        seq = windows(*aux, data)
        losses = {}
        for kind in ["CNN", "LSTM", "TFT", "CNN-LSTM"]:
            q, losses[kind] = fit_sequence(kind, seq, np.vstack([X, Z]), y, len(y))
            add(kind, q[:, 1], limits=(q[:, 0], q[:, 2]))
            if kind == "CNN-LSTM":
                add("Hybrid", 0.5 * (boost + q[:, 1]))
        pd.DataFrame(losses).to_csv(OUT / "loss.csv", index=False)
    return outputs


def summaries(p):
    out = []
    for board, g in [("Combined", p), *p.groupby("board")]:
        for key, r in g.groupby(["period", "stage", "target", "model"]):
            name = key[-1]
            if name == "Logistic":
                met = classification(r.actual.values, r.probability.values)
            else:
                met = metrics(r.actual, r.pred, r.lo, r.hi, r.probability)
            out.append(
                dict(
                    zip(["period", "stage", "target", "model"], key), board=board, **met
                )
            )
    return pd.DataFrame(out)


def analyse(deep=True):
    with duckdb.connect(DB, read_only=True) as db:
        d = db.table("snapshots").df()
        aux = (
            db.table("market").df().set_index("date").sort_index(),
            db.table("daily").df(),
            db.table("premiums").df(),
        )
    close = d[d.stage == "close"].copy()
    states, transition = regimes(close)
    states.to_csv(OUT / "regimes.csv")
    transition.to_csv(OUT / "transition.csv")
    d = d.merge(states, left_on="cut", right_index=True, how="left")
    preds = []

    def fold(
        sample,
        start,
        end,
        period,
        target="open_return",
        rolling=False,
        many=False,
        final=False,
    ):
        tr, te = split(sample, target, start, end, rolling)
        if len(tr) < 45 or not len(te):
            return
        for frame in run_fold(
            tr, te, target, deep and final, aux if final else None, many
        ):
            frame["period"] = period
            preds.append(frame)

    for stage, group in d.groupby("stage"):
        main = stage == "close"
        for year in (2023, 2024):
            fold(group, str(year), str(year + 1), f"validation {year}", many=main)
        fold(group, "2025", "2027", "holdout", many=main, final=main)
        if main:
            for year in (2023, 2024, 2025, 2026):
                for rolling in (False, True):
                    fold(
                        group,
                        str(year),
                        str(year + 1),
                        ("rolling " if rolling else "expanding ") + str(year),
                        rolling=rolling,
                    )
            for target in [
                "close_return",
                "abnormal",
                "d5",
                "d30",
                "d90",
                "d180",
                "valuation_gap",
            ]:
                fold(group, "2025", "2027", "holdout", target)
        else:
            # Predict issue-close multiple and final-day historical premium from earlier data.
            for target in ["total", "gir"]:
                earlier = group.copy()
                earlier[target] = earlier.id.map(close.set_index("id")[target])
                fold(earlier, "2025", "2027", "holdout", target)
    p = pd.concat(preds, ignore_index=True)
    if not (p.trained_through < p.cut).all():
        raise AssertionError("unpurged outcome")
    p.to_csv(OUT / "predictions.csv", index=False)
    scores = summaries(p)
    scores.to_csv(OUT / "model_metrics.csv", index=False)
    h = p.query("period=='holdout' and stage=='close' and target=='open_return'")
    comps = [
        ("Median", "Ridge"),
        ("Ridge", "Ensemble"),
        ("Ridge", "With regimes"),
        ("No demand", "Ridge"),
        ("No fundamentals", "Ridge"),
        ("No anchors", "Ridge"),
        ("No sentiment", "Ridge"),
        ("Ridge", "With GMP"),
    ]
    tests = [block_delta(h, a, b) for a, b in comps if b in set(h.model)]
    pd.DataFrame(tests).to_csv(OUT / "significance.csv", index=False)
    print(
        scores.query(
            "period=='holdout' and stage=='close' and target=='open_return' and board=='Combined'"
        )[["model", "n", "mae", "rmse", "auc"]].round(3)
    )


if __name__ == "__main__":
    import sys

    with threadpool_limits(limits=2):
        analyse("--no-deep" not in sys.argv)
