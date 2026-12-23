"""Do look-alikes find an effect that is there? Exploratory: written after the results were visible.

    python -m closecalls.look_alike_schools [--unblind]

The test in method_test.py was easy. The close votes see no clear effect on home values, so any method that answers "about zero" passes,
even one that compares all yes-towns with all no-towns. Here the same recipe faces questions with an answer: what a yes to a school bond
does to a district's borrowing, building, taxes and pupils.

Rules, written down before this file was first run:
  votes     new school bonds, with the outcome, the traits and the check before the vote all on file
  twins     up to three districts of the same state and budget year, nearest in number of pupils, growth in pupils over three years and
            spending per pupil, within the caliper of twins.py
  against   (a) districts that voted no, (b) districts without a question about new money within three budget years either side,
            where the list of votes is complete
  compared  with the close-vote estimate on the same votes. `gap` is the plain difference. `fair_gap` allows for losers that get money
            from another vote, as in method_test.py. A second try builds later, so the truth lies between the two.
  words     "too high" or "too low" if the intervals of both gaps lie on that side of zero, otherwise "no clear difference". The smallest
            gap that could have been seen stands beside it.
  decides   the rows on votes within 5 points: there the two methods look at the same kind of vote. The rows on all votes show what an
            analyst without the counts would report. Large bonds that pass easily may build more, and that is no fault of the twins.
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from .analysis import RESULTS, ready, sample_new_money
from .geo import ROOT, load_govs
from .method_test import COMPLETE, NEAR, got_money
from .outcomes_wide import budgets, read
from .panel import Series, winsor
from .rd import government_day_weights, influence, rd
from .twins import match_att, naive_gap

DAYS, YEARS = 1096, 3
TRAITS = ["size", "growth", "per_pupil"]
CELL = ["state", "gov_type", "event"]
# outcome: its name, and the same thing before the vote
OUTCOMES = {"sch_borrowed_after": ("New borrowing, years 0 to 3", "sch_borrowed_y-3"),
            "sch_capital_after": ("Building and equipment, years 1 to 3", "sch_capital_y-3"),
            "sch_debt_after": ("Debt outstanding, years 1 to 3", "sch_debt_y-3"),
            "sch_spend_after": ("Total spending, years 1 to 3", "sch_spend_y-3"),
            "sch_tax_after": ("Local tax revenue, years 1 to 3", "sch_tax_y-3"),
            "sch_state_aid_after": ("State aid, years 1 to 3", "sch_state_aid_y-3"),
            "sch_current_after": ("Running costs, years 1 to 3", "sch_current_y-3"),
            "pupils": ("Pupils, 3 years", "pupils_early")}


def event_year(date: pd.Series) -> pd.Series:
    """The autumn in which the school year of the vote began."""
    return date.dt.year - (date.dt.month <= 6)


def add_traits(d: pd.DataFrame) -> pd.DataFrame:
    e = read("school_enrollment")
    e = e[~e["charter"].fillna(False).astype(bool) & (e["enrollment"] > 0)]
    s = Series(e, "enrollment", "year", monthly=False, log=True)
    f = read("school_finance").drop_duplicates(["gov_id", "year"])
    f = f.assign(real=np.log((f["exp_total"] / f["cpi_u"] * 320).where(f["exp_total"] > 0)))
    spend = Series(f, "real", "year", monthly=False, log=False)
    size = s.at(s.row(d["gov_id"]), s.col(d["event"]) - 1)
    return d.assign(size=size, growth=winsor(s.change(d["gov_id"], d["event"], -4, -1)), pupils_early=100 * winsor(s.change(d["gov_id"], d["event"], -6, -4)),
                    per_pupil=winsor(spend.at(spend.row(d["gov_id"]), spend.col(d["event"]) - 1) - size),
                    pupils=100 * winsor(d["pupils_y3"].to_numpy(float)))


def not_asked(s: pd.DataFrame, asked: pd.DataFrame) -> pd.DataFrame:
    """District-years without a question about new money within three budget years either side, in states whose lists are complete."""
    g = load_govs().drop_duplicates("gov_id")
    g = g[g["kind"].eq("school_district")]
    busy = {k: np.unique(x) for k, x in event_year(asked["date"]).groupby(asked["gov_id"])}
    parts = []
    for (state, kind), (first, last) in COMPLETE.items():
        if kind != "school_district":
            continue
        years = np.sort(s.loc[s["state"].eq(state), "event"].unique())
        years = years[(years - YEARS >= first) & (years + YEARS <= last)]
        for one in g.loc[g["state"].eq(state), "gov_id"]:
            free = years if one not in busy else years[np.abs(busy[one][:, None] - years[None, :]).min(axis=0) > YEARS]
            parts.append(pd.DataFrame({"gov_id": one, "event": free}))
    p = pd.concat(parts, ignore_index=True)
    p["state"], p["gov_type"], p["title"], p["source"] = p["gov_id"].map(g.set_index("gov_id")["state"]), "school_district", "", ""
    p["date"] = pd.to_datetime(dict(year=p["event"], month=11, day=1))
    return pd.concat([p, pd.DataFrame(budgets(p), index=p.index)], axis=1)


def compare(s: pd.DataFrame, pool: pd.DataFrame, y: str) -> list[dict]:
    label, early = OUTCOMES[y]
    need = [y, early, *TRAITS]
    rows = []

    def one(what, votes, r, score, bench):
        """`bench`: the close-vote answer on the same votes, each district's share in its error, and its dose."""
        b, mine, dose = bench
        both = pd.concat([score, mine], axis=1).fillna(0).to_numpy()
        ratio = r["dose"] / dose
        mid = (b["lo"] + b["hi"]) / 2
        for tag, k in (("gap", 1.0), ("fair_gap", ratio)):
            se = float(np.sqrt(max(r["se"] ** 2 + (k * b["se"]) ** 2 - 2 * k * (both[:, 0] * both[:, 1]).sum(), 0)))
            r.update({tag: r["est"] - k * b["est"], f"{tag}_se": se, f"{tag}_lo": r["est"] - k * mid - 1.96 * se, f"{tag}_hi": r["est"] - k * mid + 1.96 * se})
        words = ("too high" if min(r["gap_lo"], r["fair_gap_lo"]) > 0 else "too low" if max(r["gap_hi"], r["fair_gap_hi"]) < 0 else "no clear difference")
        rows.append(dict(outcome=label, y=y, votes=votes, what=what, expected=ratio * b["est"], could_see=2.8 * max(r["gap_se"], r["fair_gap_se"]), words=words,
                         **{k.replace(f"_{early}", "_early"): v for k, v in r.items() if k != "y"}))

    def bench_for(d):
        b = rd(ready(d, y), y)
        rows.append(dict(outcome=label, y=y, votes=votes, what="close votes", est=b["est"], se=b["se"], lo=b["lo"], hi=b["hi"], n_matched=b["eff_left"] + b["eff_right"]))
        return b, influence(ready(d, y), y, b["h"], degree=1)[1], influence(ready(d, "got", [y]), "got", b["h"], degree=1)[0]

    for votes, d in (("every state", s.dropna(subset=need)), ("states with complete lists", s[s["complete"]].dropna(subset=need))):
        bench = bench_for(d)
        close = d[d["margin"].abs() < NEAR]
        r = naive_gap(d, y, CELL, share=True)
        r[0]["dose"] = naive_gap(d, "got", CELL)["est"]
        one("all districts that voted no", votes, *r, bench)
        for tag, z in (("", d), (", votes within 5 points", close)):
            one(f"twins that voted no{tag}", votes, *match_att(z[z["passed"]], z[~z["passed"]], y, TRAITS, CELL, extra=(early,), dose="got"), bench)
        if votes == "every state":
            continue
        both = pd.concat([d[d["passed"]], pool.dropna(subset=need).assign(passed=False, w=1.0)], ignore_index=True)
        r = naive_gap(both, y, CELL, share=True)
        r[0]["dose"] = naive_gap(both, "got", CELL)["est"]
        one("all districts that had not asked", votes, *r, bench)
        for tag, z in (("", d), (", votes within 5 points", close)):
            one(f"twins that had not asked{tag}", votes, *match_att(z[z["passed"]], pool, y, TRAITS, CELL, extra=(early,), dose="got"), bench)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--unblind", action="store_true")
    a = ap.parse_args(argv)
    v = pd.read_parquet(ROOT / "data" / "interim" / ("wide.parquet" if a.unblind else "wide_scrambled.parquet"))
    new = sample_new_money(v)
    new = new[new["gov_type"].eq("school_district")]
    s = new[new["mechanism"].isin(["bond", "debt_exclusion"])].copy()
    s["event"], s["w"] = event_year(s["date"]), government_day_weights(s)
    s["got"] = got_money(s, new[new["passed"]], DAYS)
    s = add_traits(s)
    span = [COMPLETE.get((st, "school_district"), (1, 0)) for st in s["state"]]
    s["complete"] = [e - YEARS >= first and e + YEARS <= last for e, (first, last) in zip(s["event"], span)]
    asked = v[v["is_money"] & v["gov_type"].eq("school_district") & (v["mechanism"] != "budget") & (v["new_or_renewal"] != "renewal")]
    pool = add_traits(not_asked(s, asked))
    pool["got"] = got_money(pool, new[new["passed"]], DAYS)
    print(f"{len(s):,} new school bond votes; {len(pool):,} district-years without a question, {pool['gov_id'].nunique():,} districts", flush=True)
    t = pd.DataFrame([r for y in OUTCOMES for r in compare(s, pool, y)])
    t.to_csv(RESULTS / ("real" if a.unblind else "blind") / "look_alike_schools.csv", index=False)
    with pd.option_context("display.width", 260, "display.max_colwidth", 60):
        print(t[["outcome", "votes", "what", "est", "lo", "hi", "est_early", "lo_early", "hi_early", "dose", "expected", "fair_gap", "fair_gap_lo", "fair_gap_hi", "could_see", "words", "n_matched"]].round(2).to_string())


if __name__ == "__main__":
    main()
