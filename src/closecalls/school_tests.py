"""The five tests of credibility for the school bond figures, which the plan's list of main numbers left out.

    python -m closecalls.school_tests [--unblind]

Written after the results were visible. A reviewer noticed that the clearest figure of this study, what a school bond builds, had never
faced the tests that the five main numbers had to pass. Same tests and same bar as in `analysis.credibility` (but the three years before
the vote are tested together, there only one gap): p < 0.01 sinks a number, p < 0.05 is a warning. The last rows look at the one test that
fails, missing data: accounts exist only for some years, so they repeat the test and the figure on the votes of the years in which nearly
every district has its accounts.
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from .added import BONDS
from .analysis import FAKE_LINES, MIRRORED, RESULTS, ready, run_jobs, run_joint, same_towns_job, sample_new_money
from .geo import ROOT
from .rd import rd
from .screen import density_jump, one_per_day

FIGURES = [("building and equipment, year 1", "sch_capital_y1"), ("building and equipment, year 2", "sch_capital_y2"),
           ("new borrowing, year of the vote", "sch_borrowed_y0")]
NEARLY_ALL = 0.9                                               # a covered year: this share of its votes has the accounts for every figure
FIGURE = "the figure itself"


def covered(s: pd.DataFrame) -> tuple[int, int]:
    """The first and last year of the longest run of years whose votes nearly all have their accounts."""
    share = pd.concat([s[y].notna().groupby(s["year"]).mean() for _, y in FIGURES], axis=1).min(axis=1)
    ok = share[share >= NEARLY_ALL].index.to_numpy()
    runs = np.split(ok, np.flatnonzero(np.diff(ok) > 1) + 1)
    best = max(runs, key=len)
    return int(best[0]), int(best[-1])


def tests(s: pd.DataFrame) -> pd.DataFrame:
    s = s.assign(log_votes=np.log(s["votes_cast"].astype(float)))
    first, last = covered(s)
    some = s[s["year"].between(first, last)]
    votes = f"votes of {first} to {last}"
    single, several, rows = [], [], []
    for name, y in FIGURES:
        has, h, stem = s[s[y].notna()], rd(ready(s, y), y)["h"], y.rsplit("_", 1)[0]
        several.append((dict(figure=name, check="nothing before the vote"), [(ready(s, f"{stem}_y{k}"), f"{stem}_y{k}", [], None) for k in (-3, -2, -1)]))
        several.append(same_towns_job(has, dict(figure=name, check="same kind of places on both sides")))
        fake = [(ready((has[has["margin"] >= 0] if c > 0 else has[has["margin"] < 0]).eval(f"margin = margin - {c}"), y), y, [], h) for c in FAKE_LINES]
        several.append((dict(figure=name, check=MIRRORED), fake))
        rows.append(dict(figure=name, check="no pile-up at the line", **density_jump(one_per_day(has)["margin"])))
        for tag, d in (("", s), (f", {votes}", some)):
            single.append((d.assign(has=d[y].notna().astype(float)), dict(figure=name, check=f"chance of having data{tag}", share_with_data=float(d[y].notna().mean())), dict(y="has")))
            single.append((d, dict(figure=name, check=f"{FIGURE}{tag}"), dict(y=y)))
    t = pd.concat([run_joint(several), pd.DataFrame(rows), run_jobs(single)], ignore_index=True)
    judged = ~t["check"].str.startswith(FIGURE)
    t["verdict"] = np.select([~judged, t["p"].isna(), t["p"] < 0.01, t["p"] < 0.05], ["", "not tested", "fails", "warning"], "passes")
    order = {name: i for i, (name, _) in enumerate(FIGURES)}
    return t.assign(o=t["figure"].map(order)).sort_values("o", kind="stable").drop(columns="o").reset_index(drop=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--unblind", action="store_true")
    a = ap.parse_args(argv)
    s = sample_new_money(pd.read_parquet(ROOT / "data" / "interim" / ("wide.parquet" if a.unblind else "wide_scrambled.parquet")))
    t = tests(s[s["gov_type"].eq("school_district") & s["mechanism"].isin(BONDS)])
    t.to_csv(RESULTS / ("real" if a.unblind else "blind") / "school_tests.csv", index=False)
    print(t[["figure", "check", "est", "lo", "hi", "p", "share_with_data", "verdict"]].round(3).to_string())


if __name__ == "__main__":
    main()
