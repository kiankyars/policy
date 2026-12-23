"""Question 5: could an analyst without the vote counts have found the answer by comparing look-alike towns?

    python -m closecalls.method_test [--unblind]

Three ways to do it without margins, each on home values three years later, held against the close-vote estimate:
  naive                    towns that said yes against towns that said no, same state and year
  twins who voted no       each yes-town against its three most similar no-towns, same state, kind and year
  twins who had not asked  each yes-town against its three most similar towns without a question about new money for three years
                           either side, same state, kind and month. This is what most policy comparisons have to rely on.
                           (Three in ten of these twins did vote on renewing an old tax.)

And one test of the method alone, where the right answer is known. Towns that narrowly said no did not get this tax. Next to twins
who had not asked they should show only what their other wins bring (`expected`). Whatever they show beyond that is bias: the
difference between towns that ask such questions and towns that do not.

Two rows decide what we say, both on home values with basic matching: twins who voted no (every place) and twins who had not asked.
The rest is support. `verdict` puts the words fixed in docs/deviations.md beside every row that has a gap.

Added after the results were visible: the comparison without any matching, on the very votes that the matching can use, for both
groups of twins, and the gap for every comparison without matching. They show whether matching earned its answer.
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from .analysis import RESULTS, ready, sample_new_money
from .geo import ROOT, load_govs
from .outcomes_wide import growth, home_values, traits
from .rd import government_day_weights, influence, rd
from .twins import match_att, naive_gap

NEAR, WINDOW_DAYS = 5, 1096
# Where our lists of tax and bond votes are complete enough to say that a town had none. (state, kind) -> first and last year
# Texas and Michigan list bonds only, so there "nothing on the ballot" means no bond question.
COMPLETE = {("CA", "county"): (1998, 2026), ("CA", "municipality"): (1998, 2026), ("CA", "school_district"): (1996, 2026),
            ("LA", "county"): (1986, 2026), ("LA", "municipality"): (1986, 2026), ("LA", "school_district"): (1986, 2026),
            ("WI", "school_district"): (1994, 2026), ("MI", "school_district"): (1996, 2026), ("OR", "school_district"): (1997, 2026),
            ("TX", "school_district"): (1997, 2026), ("TX", "municipality"): (2003, 2026), ("TX", "county"): (2003, 2026),
            ("OH", "school_district"): (2004, 2026), ("WA", "school_district"): (2008, 2026), ("WA", "municipality"): (2008, 2026)}
BASIC = ["t_log_pop", "t_median_home_value"]
RICH = [*BASIC, "t_median_household_income", "t_share_bachelors", "t_share_owner_occupied", "t_share_65plus", "t_share_white_nonhispanic", "t_density"]
# outcome: its name, its own trend before the vote (matched on, and held constant in the close-vote estimate), the two years before that
OUTCOMES = {"hv_3": ("Home values, 3 years", "hv_trend", "hv_early"), "pop_y5": ("Population, 5 years", "pop_trend", "pop_early")}
HORIZON = {"hv_3": 1096, "pop_y5": 1827}                    # days from the vote to the end of the outcome's window
KEEP = ["gov_id", "state", "gov_type", "date", *RICH, *(c for y, (_, trend, early) in OUTCOMES.items() for c in (y, trend, early))]


def got_money(d: pd.DataFrame, wins: pd.DataFrame, days: int) -> np.ndarray:
    """1 where voters of the same government approve any new money from the day in `d` (this ballot included) until `days` later."""
    when = {g: np.sort(x.to_numpy()) for g, x in wins.groupby("gov_id")["date"]}
    out, last = np.zeros(len(d)), np.timedelta64(days, "D")
    for g, i in d.groupby("gov_id").indices.items():
        if g in when:
            day = d["date"].to_numpy()[i]
            out[i] = np.searchsorted(when[g], day + last, "right") > np.searchsorted(when[g], day, "left")
    return out


def never_voted(v: pd.DataFrame, asked: pd.DataFrame, limits: dict | None = None) -> pd.DataFrame:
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
            cols = {**home_values(q, neighbors=False), **growth(q, limits), **traits(q)}
            q = pd.concat([q, pd.DataFrame(cols, index=q.index)], axis=1)
            some = q["hv_3"].notna() & q["hv_trend"].notna()
            if "pop_y5" in q:
                some |= q["pop_y5"].notna() & q["pop_trend"].notna()                     # a place without a home-value index still has people
            parts.append(q.loc[some, [c for c in KEEP if c in q]])
    return pd.concat(parts, ignore_index=True)


def covered(v: pd.DataFrame) -> pd.Series:
    span = [COMPLETE.get(k, (1, 0)) for k in zip(v["state"], v["gov_type"])]
    first, last = np.array([a for a, _ in span]), np.array([b for _, b in span])
    y = v["date"].dt.year
    return pd.Series((y - 3 >= first) & (y + 3 <= last + 1), index=v.index)


def close_votes(d, y, trend):
    """The jump at zero, with each town's share in its error, so that its noise can be compared with that of the twins."""
    r = rd(ready(d, y, [trend]), y, covs=[trend])
    if not np.isfinite(r["h"]):
        return r, None
    r["dose"] = influence(ready(d, "got", [y, trend]), "got", r["h"], covs=[trend], degree=1)[0]
    return r, influence(ready(d, y, [trend]), y, r["h"], covs=[trend], degree=1)[1]


# The smallest effect that the close votes themselves could see, from the scrambled data; and the length of the check before the vote
# in terms of the outcome's own window: two years against 39 months, two years against six.
CLOSE_ENOUGH, CHECK_LENGTH = {"hv_3": 0.012, "pop_y5": 0.017}, {"hv_3": 24 / 39, "pop_y5": 2 / 6}


def verdict(r: dict) -> str:
    """The words fixed in advance. Twins who had not asked are called biased only if the plain and the scaled gap both leave out zero."""
    gaps = [g for g in ("gap", "fair_gap") if np.isfinite(r.get(g, np.nan)) and (g == "gap" or "not asked" in r["what"])]
    if not gaps:
        return ""
    if any(r[f"{g}_lo"] <= 0 <= r[f"{g}_hi"] for g in gaps):
        near = all(max(-r[f"{g}_lo"], r[f"{g}_hi"]) <= CLOSE_ENOUGH[r["y"]] for g in gaps)
        return "agrees with the close votes" if near else "too imprecise to tell"
    if not r["lo_early"] <= 0 <= r["hi_early"]:
        return "biased, and its own check gave it away"
    could_see = 2.8 * (r["hi_early"] - r["lo_early"]) / (2 * 1.96)
    drift = max(abs(r[g]) for g in gaps) * CHECK_LENGTH[r["y"]]
    return "biased, and its own check did not notice" if drift > could_see else "biased, and its own check was too weak to tell"


def compare(v: pd.DataFrame, pool: pd.DataFrame, y: str) -> pd.DataFrame:
    """Every way of finding the answer without vote counts, beside the close-vote estimate on the same votes.

    Losing a vote does not mean getting no money: some losers win another question on the same ballot or a later vote, while a
    twin who had not asked got none. `dose` says how much more often the first group got new money than the group it is held against.
    `gap` is a method's answer less the close-vote answer; `fair_gap` is its answer less `expected`, the close-vote answer times the
    ratio of the two doses, which is what an unbiased method shows if any new money within the window does the same. If effects build up
    slowly the truth lies between the two, so a method is called biased only where both intervals leave out zero. Their error bars
    allow for the towns the two estimates have in common.
    """
    label, trend, early = OUTCOMES[y]
    s = sample_new_money(v)
    s = s.assign(year=s["date"].dt.year, w=government_day_weights(s), near=s["margin"].abs() < NEAR, got=got_money(s, s[s["passed"]], HORIZON[y]))
    pool = pool.assign(got=got_money(pool, s[s["passed"]], HORIZON[y]))
    inside = covered(s)
    same_year, same_day = ["state", "gov_type", "year"], ["state", "gov_type", "date"]
    rows = []

    def add(what, towns, r, score=None, bench=None):
        if bench and score is not None and bench[1] is not None:
            both = pd.concat([score, bench[1]], axis=1).fillna(0).to_numpy()
            ratio = r["dose"] / bench[0]["dose"]
            r["expected"] = ratio * bench[0]["est"]
            for tag, k in (("gap", 1.0), ("fair_gap", ratio)):
                if tag == "gap" and "no-towns" in what:                                     # a no-town is not expected to show the whole jump
                    continue
                se = float(np.sqrt(max(r["se"] ** 2 + (k * bench[0]["se"]) ** 2 - 2 * k * (both[:, 0] * both[:, 1]).sum(), 0)))
                middle = r["est"] - k * (bench[0]["lo"] + bench[0]["hi"]) / 2             # the robust interval is centred on the bias-corrected jump
                r.update({tag: r["est"] - k * bench[0]["est"], f"{tag}_se": se, f"{tag}_lo": middle - 1.96 * se, f"{tag}_hi": middle + 1.96 * se})
        r = dict(what=what, towns=towns, **{k.replace(f"_{early}", "_early"): x for k, x in r.items()})
        rows.append(r | dict(verdict=verdict(r)))
    some, listed = "every place", "places where the list of votes is complete"

    def unmatched(d, cell):
        """Everybody who said yes against everybody who did not, in the same state, kind of place and period."""
        r, score = naive_gap(d.dropna(subset=[y]), y, cell, share=True)
        before = naive_gap(d.dropna(subset=[y, early]), early, cell)
        r.update(dose=naive_gap(d.dropna(subset=[y]), "got", cell)["est"], **{f"{k}_early": before[k] for k in ("est", "se", "lo", "hi")})
        return r, score

    for towns, d in [(some, s), (listed, s[inside])]:
        bench = close_votes(d, y, trend)
        add("close votes (the benchmark)", towns, bench[0])
        add("naive: yes against no", towns, *unmatched(d, same_year), bench)
        for name, covs in (("basic", [*BASIC, trend]), ("rich", [*RICH, trend])):
            u = d.dropna(subset=[y, early, *covs])
            bench = close_votes(u, y, trend)
            add(f"close votes, on the votes that {name} matching can use", towns, bench[0])
            if name == "basic":
                add("naive, on the votes that basic matching can use", towns, *unmatched(u, same_year), bench)
            for tag, z in (("", u), (", close votes only", u[u["near"]])):
                add(f"twins who voted no, {name} matching{tag}", towns, *match_att(z[z["passed"]], z[~z["passed"]], y, covs, same_year, extra=(early,), dose="got"), bench)
    c = s[inside]
    for name, covs in (("basic", [*BASIC, trend]), ("rich", [*RICH, trend])):
        u = c.dropna(subset=[y, early, *covs])
        bench = close_votes(u, y, trend)
        if name == "basic":
            everybody = pd.concat([u[u["passed"]], pool.dropna(subset=[y, early, *covs]).assign(passed=False, w=1.0)], ignore_index=True)
            add("everybody who had not asked, no matching: yes-towns", listed, *unmatched(everybody, same_day), bench)
        for what, d in [("yes-towns", c[c["passed"]]), ("narrow yes-towns", c[c["passed"] & c["near"]]),
                        ("narrow no-towns (right answer: what their other wins bring)", c[~c["passed"] & c["near"]]),
                        ("all no-towns (right answer: what their other wins bring)", c[~c["passed"]])]:
            add(f"twins who had not asked, {name} matching: {what}", listed, *match_att(d, pool, y, covs, same_day, extra=(early,), dose="got"), bench)
    return pd.DataFrame(rows).assign(outcome=label)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--unblind", action="store_true")
    a = ap.parse_args(argv)
    v = pd.read_parquet(ROOT / "data" / "interim" / ("wide.parquet" if a.unblind else "wide_scrambled.parquet"),
                        columns=list(dict.fromkeys([*KEEP, "margin", "passed", "usable", "set_aside", "is_money", "mechanism", "new_or_renewal", "lowers"])))
    s = sample_new_money(v)
    s = s[covered(s) & (s["hv_3"].notna() | s["pop_y5"].notna())]
    asked = v[v["is_money"] & (v["mechanism"] != "budget") & (v["new_or_renewal"] != "renewal")]
    limits = {c: (v[c].min(), v[c].max()) for c in ("pop_y5", "pop_trend", "pop_early") if c in v}         # the votes are pulled in already
    pool = never_voted(s, asked, limits)
    print(f"{len(s):,} votes where lists are complete; {len(pool):,} comparison rows from {pool['gov_id'].nunique():,} governments", flush=True)
    t = pd.concat([compare(v, pool, y) for y in OUTCOMES if y in v], ignore_index=True)
    folder = RESULTS / ("real" if a.unblind else "blind")
    t.to_csv(folder / "method_test.csv", index=False)
    print(t[["outcome", "what", "towns", "est", "lo", "hi", "est_early", "lo_early", "hi_early", "dose", "expected", "gap", "gap_lo", "gap_hi", "fair_gap", "fair_gap_lo", "fair_gap_hi", "verdict", "n_treated", "n_matched", "n_twins"]].round(4).to_string())


if __name__ == "__main__":
    main()
