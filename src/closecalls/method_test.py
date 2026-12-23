"""Question 5: could an analyst without the vote counts have found the answer by comparing look-alike towns?

    python -m closecalls.method_test [--unblind]

Three ways to do it without margins, each on home values three years later, held against the close-vote estimate:
  naive                 towns that said yes against towns that said no, same state and year
  twins who voted no    each yes-town against its three most similar no-towns, same state, kind and year
  twins who never voted each yes-town against its three most similar towns with nothing on the ballot for three years
                        either side, same state, kind and month. This is what most policy comparisons have to rely on.

And one test of the method alone, where the right answer is known. Towns that narrowly said no did not get the tax. Next to
their never-voting twins they should therefore show nothing, apart from the few that win a later vote. Whatever they show is
bias: the difference between towns that ask such questions and towns that do not.
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from .analysis import RESULTS, ready, sample_new_money
from .geo import ROOT, load_govs
from .outcomes_wide import growth, home_values, traits
from .rd import government_day_weights, rd
from .twins import match_att, naive_gap

NEAR, WINDOW_DAYS = 5, 1096
# Where our lists of tax and bond votes are complete enough to say that a town had none. (state, kind) -> first and last year
# Texas and Michigan list bonds only, so there "nothing on the ballot" means no bond question.
COMPLETE = {("CA", "county"): (1998, 2026), ("CA", "municipality"): (1998, 2026), ("CA", "school_district"): (1996, 2026),
            ("LA", "county"): (1986, 2026), ("LA", "municipality"): (1986, 2026), ("LA", "school_district"): (1986, 2026),
            ("WI", "school_district"): (1994, 2026), ("MI", "school_district"): (1996, 2026), ("OR", "school_district"): (1997, 2026),
            ("TX", "school_district"): (1997, 2026), ("TX", "municipality"): (2003, 2026), ("TX", "county"): (2003, 2026),
            ("OH", "school_district"): (2004, 2026), ("WA", "school_district"): (2008, 2026), ("WA", "municipality"): (2008, 2026)}
BASIC = ["t_log_pop", "t_median_home_value", "hv_trend"]
RICH = [*BASIC, "t_median_household_income", "t_share_bachelors", "t_share_owner_occupied", "t_share_65plus", "t_share_white_nonhispanic", "t_density"]
OUTCOMES = {"hv_3": "Home values, 3 years", "pop_y5": "Population, 5 years"}
KEEP = ["gov_id", "state", "gov_type", "date", "hv_3", "hv_early", "hv_trend", "pop_y5", *[c for c in RICH if c != "hv_trend"]]


def add_early(d: pd.DataFrame) -> pd.DataFrame:
    """The change in the two years before the matching window opens: the check a real analyst could run."""
    return d.assign(hv_early=d["hv_-3"] - d["hv_-5"])


def never_voted(v: pd.DataFrame, asked: pd.DataFrame) -> pd.DataFrame:
    """Every government of the same state and kind without a new tax or bond question near each date, with its outcomes."""
    g = load_govs().drop_duplicates("gov_id")
    pools = {k: x["gov_id"].to_numpy() for k, x in g.groupby(["state", "kind"])}
    votes = {k: x["date"].to_numpy() for k, x in asked.groupby("gov_id")}
    parts = []
    for (st, kind), d in v.groupby(["state", "gov_type"]):
        ids = pools.get((st, kind))
        if ids is None:
            continue
        dates = np.sort(d["date"].unique())
        clear = np.ones((len(ids), len(dates)), bool)
        for i, one in enumerate(ids):
            if one in votes:
                clear[i] = np.abs(votes[one][:, None] - dates[None, :]).min(axis=0) > np.timedelta64(WINDOW_DAYS, "D")
        r, c = np.nonzero(clear)
        p = pd.DataFrame({"gov_id": ids[r], "date": pd.to_datetime(dates[c]), "state": st, "gov_type": kind})
        for lo in range(0, len(p), 400_000):
            q = p.iloc[lo:lo + 400_000].reset_index(drop=True)
            cols = {**home_values(q), **growth(q), **traits(q)}
            q = add_early(pd.concat([q, pd.DataFrame(cols, index=q.index)], axis=1))
            parts.append(q[[c for c in KEEP if c in q]].dropna(subset=["hv_3", "hv_trend"], how="any"))
    return pd.concat(parts, ignore_index=True)


def covered(v: pd.DataFrame) -> pd.Series:
    span = [COMPLETE.get(k, (1, 0)) for k in zip(v["state"], v["gov_type"])]
    first, last = np.array([a for a, _ in span]), np.array([b for _, b in span])
    y = v["date"].dt.year
    return pd.Series((y - 3 >= first) & (y + 3 <= last + 1), index=v.index)


def compare(v: pd.DataFrame, pool: pd.DataFrame, y: str) -> pd.DataFrame:
    s = add_early(sample_new_money(v))
    s = s.assign(year=s["date"].dt.year)
    s["w"] = government_day_weights(s)
    inside = covered(s)
    s["near"] = s["margin"].abs() < NEAR
    same_year, same_month = ["state", "gov_type", "year"], ["state", "gov_type", "date"]
    rows = []

    def add(what, towns, r):
        rows.append(dict(what=what, towns=towns, **r))
    for towns, d in [("every place", s), ("places where the list of votes is complete", s[inside])]:
        add("close votes (the benchmark)", towns, rd(ready(d, y, ["hv_trend"]), y, covs=["hv_trend"]))
        add("naive: yes against no", towns, naive_gap(d.dropna(subset=[y]), y, ["state", "gov_type", "year"]))
        for name, covs in (("basic", BASIC), ("rich", RICH)):
            add(f"twins who voted no, {name} matching", towns, match_att(d[d["passed"]], d[~d["passed"]], y, covs, same_year, extra=("hv_early",)))
            add(f"twins who voted no, {name} matching, close votes only", towns,
                match_att(d[d["passed"] & d["near"]], d[~d["passed"] & d["near"]], y, covs, same_year, extra=("hv_early",)))
    c = s[inside]
    for name, covs in (("basic", BASIC), ("rich", RICH)):
        for what, d in [("yes-towns", c[c["passed"]]), ("narrow yes-towns", c[c["passed"] & c["near"]]),
                        ("narrow no-towns (right answer: about zero)", c[~c["passed"] & c["near"]]), ("all no-towns (right answer: about zero)", c[~c["passed"]])]:
            add(f"twins who never voted, {name} matching: {what}", "places where the list of votes is complete",
                match_att(d, pool, y, covs, same_month, extra=("hv_early",)))
    return pd.DataFrame(rows).assign(outcome=OUTCOMES[y])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--unblind", action="store_true")
    a = ap.parse_args(argv)
    v = pd.read_parquet(ROOT / "data" / "interim" / ("wide.parquet" if a.unblind else "wide_scrambled.parquet"))
    s = sample_new_money(v)
    s = s[covered(s) & s["hv_3"].notna()]
    asked = v[v["is_money"] & (v["mechanism"] != "budget") & (v["new_or_renewal"] != "renewal")]
    pool = never_voted(s, asked)
    print(f"{len(s):,} votes where lists are complete; {len(pool):,} comparison rows from {pool['gov_id'].nunique():,} governments", flush=True)
    t = pd.concat([compare(v, pool, y) for y in OUTCOMES if y in v], ignore_index=True)
    folder = RESULTS / ("real" if a.unblind else "blind")
    t.to_csv(folder / "method_test.csv", index=False)
    print(t[["outcome", "what", "towns", "est", "lo", "hi", "est_hv_early", "lo_hv_early", "hi_hv_early", "n_treated", "n_matched"]].round(4).to_string())


if __name__ == "__main__":
    main()
