from .collect import universe, enrich, market, post, OUT, manifest, csv
import pandas as pd
from pathlib import Path
import duckdb


def stage():
    OUT.mkdir(exist_ok=True)
    Path("data/processed").mkdir(exist_ok=True)
    u, a = universe()
    d, e = enrich(u)
    invalid = d.anchor_pct.notna() & ~d.anchor_pct.between(0, 100)
    a = pd.concat(
        [
            a,
            d.loc[invalid, ["slug", "listed"]].assign(
                reason="anchor percentage out of range"
            ),
        ],
        ignore_index=True,
    )
    d.loc[invalid, ["anchor_pct", "anchor_cr", "anchor_shares"]] = float("nan")
    m = market()
    post(d, m)
    # Preserve native 21/63/126-session archive returns as a separate event study.
    native = csv("after").query("horizon in ('1m','3m','6m')")[
        [
            "issue_id",
            "horizon",
            "horizon_date",
            "status",
            "ret_from_listing",
            "idx_listing",
        ]
    ]
    a.to_csv(OUT / "exceptions.csv", index=False)
    print(
        d.groupby("board")[
            ["first", "end", "total", "qib", "revenue", "d5", "d30", "d90", "d180"]
        ].count(),
        len(e),
        flush=True,
    )
    with duckdb.connect("data/processed/ipo.duckdb") as db:
        for name, frame in dict(
            issues=d,
            daily=e,
            market=m.rename_axis("date").reset_index(),
            events=native,
            exceptions=a,
        ).items():
            db.register("input_df", frame)
            db.execute("create or replace table " + name + " as select * from input_df")
            db.unregister("input_df")
    manifest().to_csv(OUT / "provenance.csv", index=False)


if __name__ == "__main__":
    stage()
