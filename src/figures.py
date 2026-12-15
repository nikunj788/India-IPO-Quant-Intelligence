"""Build a local gallery. No input archive is redistributed."""

import duckdb, json
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import roc_curve
from sklearn.calibration import calibration_curve
from .features import DB, FACTORS
from .math_finance import simulate_paths, scenario
from .collect import OUT
from .regimes import PROBS, STATES

NAVY = "#162e48"
TEAL = "#07897b"
RUST = "#c66535"
plt.rcParams.update(
    {
        "font.size": 9,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#cedae2",
        "axes.labelcolor": NAVY,
        "xtick.color": NAVY,
        "ytick.color": NAVY,
        "axes.prop_cycle": plt.cycler(color=[TEAL, NAVY, RUST, "#9774c1", "#d8ae35"]),
    }
)


def gallery():
    target = OUT / "figures"
    target.mkdir(exist_ok=True)
    with duckdb.connect(DB, read_only=True) as db:
        u = db.table("issues").df()
        daily = db.table("daily").df()
        quotes = db.table("premiums").df()
    u["year"] = u.listed.dt.year
    f = pd.read_csv(OUT / "factor_analysis.csv", parse_dates=["cut"]).sort_values("cut")
    pred = pd.read_csv(OUT / "predictions.csv").query(
        "period=='holdout' and stage=='close' and target=='open_return'"
    )
    p = pred[pred.model == "Ensemble"]
    models = (
        pd.read_csv(OUT / "model_metrics.csv")
        .query(
            "period=='holdout' and stage=='close' and target=='open_return' and board=='Combined'"
        )
        .dropna(subset=["rmse"])
    )
    r = pd.read_csv(OUT / "regimes.csv", parse_dates=["cut"]).set_index("cut")
    shap = pd.read_csv(OUT / "shap.csv").set_index("id").drop(columns="intercept")
    catalog = []

    def draw(title, unit="", tag="Observed", n=None):
        fig, ax = plt.subplots(figsize=(7.9, 3.65), layout="constrained")
        fig.suptitle(
            title, fontsize=14, fontweight="bold", color=NAVY, x=0.04, ha="left"
        )
        ax.set_title(
            f"{tag}    /    {unit}" + (f"    /    n = {n:,}" if n is not None else ""),
            loc="left",
            fontsize=9,
            color=RUST if "Simulat" in tag else TEAL,
            pad=10,
        )
        ax.grid(axis="y", alpha=0.14)
        ax.set_axisbelow(True)
        catalog.append(
            dict(title=title, unit=unit, tag=tag, file=f"{len(catalog) + 1:02}.png")
        )
        return ax

    def save():
        plt.savefig(target / catalog[-1]["file"], dpi=145, facecolor="white")
        plt.close()

    for col, title, unit in [
        ("id", "Listings in the archive", "Issues per listing year"),
        ("size", "Reported offer value", "INR crore, sum where available"),
        ("open_return", "Opening returns by board", "Annual median, %"),
    ]:
        g = u.groupby(["year", "board"])[col]
        a = (
            g.count()
            if col == "id"
            else g.sum(min_count=1)
            if col == "size"
            else g.median()
        )
        ax = draw(title, unit + " · 2026 through 14 Dec", n=u[col].count())
        a.unstack().plot.bar(ax=ax, rot=0, width=0.8)
        ax.set_xlabel("")
        save()

    def scatter(df, x, y, title, xlabel, ylabel="Opening return (%)", tag="Observed"):
        v = df.dropna(subset=[x, y])
        ax = draw(title, "Complete pairs", tag, len(v))
        ax.scatter(v[x], v[y], s=12, alpha=0.52, edgecolors="none")
        ax.axhline(0, lw=0.6, c=NAVY)
        ax.set(xlabel=xlabel, ylabel=ylabel)
        save()

    if f.gir.notna().sum() > 2:
        scatter(
            f,
            "gir",
            "open_return",
            "Historical premium and opening return",
            "Implied return (%)",
        )
        ax = draw("Archived daily changes", "INR per share", "Retrospective")
        for _, g in quotes.groupby("id"):
            ax.plot(g.sort_values("observed").premium.diff().values, alpha=0.28)
    else:
        sim, y = simulate_paths()
        scatter(
            pd.DataFrame({"x": sim[:, -1], "y": y}),
            "x",
            "y",
            "Premium comparison · simulation",
            "Artificial premium (%)",
            "Artificial return (%)",
            "Simulation only · no archive",
        )
        ax = draw(
            "Premium paths · simulation",
            "Artificial units per observation",
            "Simulation only · no archive",
        )
        ax.plot(sim[:12].T, alpha=0.65)
    save()
    daily = daily.sort_values(["id", "date"])
    daily["rate"] = (
        np.log1p(daily.total).groupby(daily.id).diff()
        / daily.groupby("id").date.diff().dt.days
    )
    ax = draw(
        "Subscription acceleration",
        "Change in log(1 + demand) per calendar day",
        n=daily.rate.count(),
    )
    for _, g in daily.groupby("id"):
        if g.rate.count():
            ax.plot(np.arange(1, len(g) + 1), g.rate, marker=".", alpha=0.4)
    ax.set_xlabel("Bidding observation")
    save()
    scatter(
        f,
        "qib",
        "retail",
        "Institutional and retail participation",
        "QIB (×)",
        "Retail (×)",
    )

    def heat(frame, title, unit, div=False):
        ax = draw(title, unit, "Historical estimates")
        ax.grid(False)
        im = ax.imshow(
            frame.values,
            cmap="RdBu_r" if div else "YlGnBu",
            aspect="auto",
            **({"vmin": -1, "vmax": 1} if div else {}),
        )
        ax.set_xticks(
            range(len(frame.columns)),
            frame.columns,
            rotation=28,
            ha="right",
            fontsize=7,
        )
        ax.set_yticks(range(len(frame)), frame.index, fontsize=7)
        ax.figure.colorbar(im, ax=ax)
        save()

    top = f.sector.value_counts().head(10).index
    heat(
        f[f.sector.isin(top)].pivot_table(
            index="sector", columns="year", values="open_return", aggfunc="median"
        ),
        "Opening performance by sector",
        "Median %, largest samples · blank cells lack data",
    )
    scatter(
        f, "pe", "open_return", "Valuation and opening returns", "Band-high P/E (×)"
    )
    scatter(
        p,
        "pred",
        "actual",
        "Historical ensemble test",
        "Predicted return (%)",
        "Actual (%)",
        "Frozen holdout",
    )
    ax = draw(
        "Forecast errors",
        "Actual less predicted, percentage points",
        "Frozen holdout",
        len(p),
    )
    ax.hist(p.actual - p.pred, bins=40)
    save()
    ax = draw(
        "Primary market heat",
        "Board-level activity, prior returns and demand",
        "Historical estimates",
    )
    for name, g in f.groupby("board"):
        ax.plot(g.cut, g.IMHI, ".", alpha=0.5, label=name)
    ax.legend()
    save()
    heat(
        pd.read_csv(OUT / "transition.csv", index_col=0),
        "Transitions between closing dates",
        "Row = current state, column = next state",
    )
    ax = draw(
        "Filtered regime probabilities",
        "Monthly mean by close date",
        "Training through 2022 · filtered subsequently",
    )
    g = r[PROBS].resample("MS").mean().dropna()
    ax.stackplot(g.index, *g.to_numpy().T, labels=STATES)
    ax.legend(ncol=3, fontsize=7, loc="lower left")
    save()
    for k, title, label in [
        ("nifty_20", "Nifty 50 momentum", "20-session change (%)"),
        ("vix", "Risk appetite at issue close", "India VIX"),
        ("roe", "Profitability and price discovery", "ROE (%)"),
    ]:
        scatter(f, k, "open_return", title, label)
    ax = draw(
        "XGBoost driver importance",
        "Mean absolute TreeSHAP impact in percentage points",
        "Frozen holdout",
        len(shap),
    )
    shap.abs().mean().nlargest(10).sort_values().plot.barh(ax=ax)
    save()
    loss = OUT / "loss.csv"
    if loss.exists():
        ax = draw(
            "Sequence model training",
            "Standardised quantile loss by epoch",
            "Training history",
        )
        pd.read_csv(loss).plot(ax=ax)
        save()
    ax = draw(
        "Forecast comparison",
        "Root mean squared error in percentage points",
        "Frozen holdout",
    )
    models[~models.model.str.startswith(("No ", "With "))].set_index(
        "model"
    ).rmse.sort_values().plot.barh(ax=ax)
    save()
    for i in range(2):
        y = p.actual > 0
        ax = draw(
            ["Direction discrimination", "Reliability of gain probabilities"][i],
            [
                "False positive vs true positive rate",
                "Predicted probability vs observed fraction",
            ][i],
            "Calibrated logistic · frozen holdout",
            len(y),
        )
        for label, g in p.groupby("board"):
            a, b = (
                calibration_curve(
                    g.actual > 0, g.probability, n_bins=8, strategy="quantile"
                )
                if i
                else roc_curve(g.actual > 0, g.probability)[:2]
            )
            ax.plot(
                b if i else a, a if i else b, label=label, marker="." if i else None
            )
        ax.plot([0, 1], [0, 1], "--", c="#90a3ae")
        ax.legend()
        save()
    ax = draw(
        "Bootstrap distribution of opening returns",
        "Draws from observed issues through 2022 (%)",
        "Simulation · 10,000 draws",
    )
    ax.hist(scenario(u.loc[u.year <= 2022, "open_return"]), bins=45)
    save()

    def post(n):
        ax = draw(
            f"After {n} trading sessions",
            "Adjusted close relative to listing close (%) · matched observations",
            n=u[f"d{n}"].count(),
        )
        for name, g in u.groupby("board"):
            if g[f"d{n}"].count():
                ax.hist(g[f"d{n}"].dropna(), bins=34, alpha=0.72, label=name)
        ax.legend()
        save()

    for n in (5, 30, 90):
        post(n)
    heat(
        f[FACTORS].corr(min_periods=10),
        "Factor correlations",
        "Pearson · pairwise n ≥ 10 · white = unavailable",
        True,
    )
    k = shap.abs().sum(axis=1).sort_values().index[len(shap) // 2]
    v = shap.loc[k]
    bars = v.loc[v.abs().nlargest(8).index].copy()
    bars.loc["Other"] = v.sum() - bars.sum()
    ax = draw(
        "Contributions relative to the model intercept",
        "Cumulative TreeSHAP, percentage points",
        "Historical example · " + k,
    )
    ax.bar(
        bars.index,
        bars,
        bottom=bars.cumsum() - bars,
        color=np.where(bars > 0, TEAL, RUST),
    )
    ax.tick_params(axis="x", rotation=25)
    save()
    scatter(f, "qib", "pe", "Demand and pricing", "QIB (×)", "P/E (×)")
    ax = draw(
        "Model error by regime",
        "Mean absolute error, percentage points",
        "Frozen holdout",
    )
    p.assign(error=abs(p.pred - p.actual)).groupby("state").error.mean().plot.barh(
        ax=ax
    )
    save()
    post(180)
    scatter(f, "sensex_20", "open_return", "Sensex momentum", "20-session change (%)")
    scatter(
        f, "SRF", "open_return", "Sector rotation", "20-session excess over Nifty (pp)"
    )
    scatter(
        f,
        "fii",
        "dii",
        "Foreign and domestic institutional flows",
        "FII net (INR crore)",
        "DII net (INR crore)",
    )
    scatter(f, "anchor_pct", "open_return", "Anchor allocations", "Share of issue (%)")
    (OUT / "gallery.json").write_text(
        json.dumps(catalog, ensure_ascii=False), encoding="utf8"
    )
    print(len(catalog), "figures")


if __name__ == "__main__":
    gallery()
