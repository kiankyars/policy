"""The number that disagrees, with and without the errors that readers found in its votes, and where it sits.

    python -m closecalls.extra.closer             winners drawn by lot, to test the code (files closer_*.csv in data/results/extra/blind)
    python -m closecalls.extra.closer --unblind   the real ones (data/results/extra/real)

The list stands at the end of docs/extra_sources_plan.md ("With and without the errors, and where the number sits"). It was written after the readers had
reported and before any of this was run. The votes they read are in data/extra/readers_votes.csv. No list, label or rule is changed here.
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from ..analysis import ADJ, ready, run_jobs, sample_new_money
from ..geo import ROOT
from ..panel import county_of
from ..rd import _wls, rd, scramble
from .common import PRIVATE
from .fresh import OUT, by_part, gap

Y, READ, FINANCE = "hv_3", ROOT / "data" / "extra" / "readers_votes.csv", ROOT / "data" / "interim" / "outcomes" / "local_finance.parquet"
HOLES, NEAR, FAR = (0.5, 0.75, 1.0), 1.0, 5.0             # points from the line


def carried_on(s: pd.DataFrame) -> pd.Series:
    """Votes on a local sales tax in Iowa, not known to be new, in a place that took in such a tax in an earlier year. Iowa allows only one, so they cannot bring a new one."""
    m = pd.read_parquet(FINANCE, columns=["gov_id", "fiscal_year", "sales_tax"])
    first = m[m["sales_tax"] > 0].groupby("gov_id")["fiscal_year"].min()
    return s["state"].eq("IA") & s["mechanism"].eq("sales_tax") & s["new_or_renewal"].ne("new") & (s["gov_id"].map(first) < s["date"].dt.year)


def without_errors(s: pd.DataFrame, study: pd.DataFrame) -> pd.DataFrame:
    """The fresh number, and its gap to the study, without the votes in which a reader found something wrong or could not settle it."""
    read = pd.read_csv(READ)
    flawed, unsettled = (s["vote_id"].isin(read.loc[read["verdict"].eq(x), "vote_id"]) for x in ("wrong", "open"))
    again = carried_on(s)
    rows = []
    for detail, out in (("as planned", flawed & ~flawed), ("without the votes in which something is wrong", flawed), ("also without those in which something is open", flawed | unsettled),
                        ("without every Iowan sales tax that was there before", again), ("without all of these", flawed | unsettled | again)):
        d, inside = s[~out], out & s["margin"].abs().lt(FAR) & s[[Y, *ADJ]].notna().all(axis=1)
        rows.append(dict(detail=detail, left_out=int(out.sum()), left_out_near_the_line=int(inside.sum()), **rd(ready(d, Y, ADJ), Y, covs=ADJ),
                         **{f"gap_{k}": x for k, x in gap(d, study, Y, ADJ).items() if k in ("est", "lo", "hi", "p")}))
    return pd.DataFrame(rows)


def plain_difference(d: pd.DataFrame, y: str = Y, covs=ADJ) -> dict:
    """Winners less losers, no slopes, with the trend before the vote held constant. All votes of a place move together."""
    x = np.column_stack([d["margin"].ge(0).astype(float), np.ones(len(d)), *(d[c] - d[c].mean() for c in covs)])
    est, shares = _wls(d[y].to_numpy(float), x, x, d["w"].to_numpy(float), d["gov_id"])
    se = float(np.sqrt((shares ** 2).sum() * len(shares) / (len(shares) - 1)))
    return dict(y=y, est=est, se=se, lo=est - 1.96 * se, hi=est + 1.96 * se, eff_left=int(d["margin"].lt(0).sum()), eff_right=int(d["margin"].ge(0).sum()))


def at_the_line(samples: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Without the votes nearest to the line, and the plain difference among them and among the others."""
    jobs = [(s[s["margin"].abs() >= x], dict(sample=who, check="without the nearest votes", detail=x), dict(y=Y, covs=ADJ)) for who, s in samples.items() for x in HOLES]
    rows = []
    for who, s in samples.items():
        d = ready(s, Y, ADJ)
        for detail, lo, hi in (("within one point", 0, NEAR), ("from one to five points", NEAR, FAR)):
            rows.append(dict(sample=who, check="plain difference", detail=detail, **plain_difference(d[d["margin"].abs().ge(lo) & d["margin"].abs().lt(hi)])))
    return pd.concat([run_jobs(jobs), pd.DataFrame(rows)], ignore_index=True)


def same_state_and_year(s: pd.DataFrame, h: float, b: float) -> dict:
    """Votes compared only with votes of the same state and year: one more constant for each state and year with two votes or more."""
    d = ready(s.assign(cell=s["state"] + s["date"].dt.year.astype(str)), Y, [*ADJ, "cell"])
    d = d[d["margin"].abs() <= max(h, b)]
    d = d[d.groupby("cell")["cell"].transform("size") > 1].reset_index(drop=True)
    cells = pd.get_dummies(d["cell"], prefix="in", drop_first=True, dtype=float)
    return dict(cells=cells.shape[1] + 1, **rd(pd.concat([d, cells], axis=1), Y, covs=[*ADJ, *cells.columns], h=h, b=b))


def alike(samples: dict[str, pd.DataFrame], h: float, b: float) -> pd.DataFrame:
    """The fresh votes and the study's, both in the window of the fresh number: within one state and year, and in the counties that have votes of both near the line."""
    use = {who: s[s[[Y, *ADJ]].notna().all(axis=1)] for who, s in samples.items()}
    home = {who: county_of(s["gov_id"]) for who, s in use.items()}
    near = [set(home[who][use[who]["margin"].abs() <= h].dropna()) for who in use]
    both = set.intersection(*near)
    rows = []
    for who, s in use.items():
        rows.append(dict(sample=who, check="compared with votes of the same state and year", **same_state_and_year(s, h, b)))
        d = ready(s[home[who].isin(both)], Y, ADJ)
        rows.append(dict(sample=who, check="counties with votes of both sets near the line", cells=len(both), **rd(d, Y, covs=ADJ, h=h, b=b)))
    return pd.DataFrame(rows)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--unblind", action="store_true")
    a = ap.parse_args(argv)
    folder = OUT / ("real" if a.unblind else "blind")
    fresh, study = pd.read_parquet(PRIVATE / f"fresh_{folder.name}.parquet"), pd.read_parquet(ROOT / "data" / "interim" / "wide.parquet")
    if not a.unblind:
        study = scramble(study)

    def out(name, t):
        t.to_csv(folder / f"closer_{name}.csv", index=False)
        print(f"\n== {name}\n{t.round(4).to_string(max_colwidth=60)}", flush=True)

    s, old = sample_new_money(fresh).reset_index(drop=True), sample_new_money(study).reset_index(drop=True)
    main_ = rd(ready(s, Y, ADJ), Y, covs=ADJ)
    h, b = main_["h"], main_["b"]
    samples = {"fresh votes": s, "the study's votes": old}
    out("errors", without_errors(s, old))
    out("line", at_the_line(samples))
    out("parts", by_part(fresh, h=h, b=b))
    out("alike", alike(samples, h, b))


if __name__ == "__main__":
    main()
