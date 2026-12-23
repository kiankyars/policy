"""The questions the plan calls exploratory. They had no power calculation in advance: whatever they show is a lead, not a finding.

    python -m closecalls.explore [--unblind]

  alcohol        a place narrowly allows alcohol sales, or more of them: do more people die on its roads?
  land use       a place narrowly lets homes be built, or stops them: are more homes built, and what happens to home values?
  open space     the measures on LandVote's list
  school budget  New York and New Jersey vote on the whole school budget each year. After a no the district must try again or cut.

Every line stands beside the same thing measured before the vote, which should show nothing, and the smallest effect it could have seen.
Questions in which yes forbids something are turned around, so that a positive margin always means the freer choice.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from .analysis import ADJ, POWER, RESULTS, ready, run_jobs
from .geo import ROOT
from .outcomes_wide import read
from .panel import Series, winsor
from .rd import rd

LABELS = Path(__file__).with_name("land_use_labels.csv")       # what a yes does, read from the title by a labeler who saw no counts


def flip(v: pd.DataFrame, yes_forbids) -> pd.DataFrame:
    return v.assign(margin=np.where(yes_forbids, -v["margin"], v["margin"]))


def road_deaths(v: pd.DataFrame) -> pd.DataFrame:
    """Deaths per 100,000 residents and year: the five years after the vote less the five before, net of the state's average change."""
    d = read("road_deaths", ["gov_id", "year", "deaths", "alcohol_related_deaths"])
    pop = read("population", ["gov_id", "year", "population", "source"]).sort_values("source").drop_duplicates(["gov_id", "year"])
    d = d.merge(pop[pop["population"] >= 100], on=["gov_id", "year"])
    v = v.reset_index(drop=True)
    for c, name in (("alcohol_related_deaths", "drink"), ("deaths", "all")):
        s = Series(d.assign(rate=1e5 * d[c].astype(float) / d["population"]), "rate", "year", monthly=False, log=False)
        v[f"{name}_after"] = winsor(s.window_change(v["gov_id"], v["date"], (-5, -1), (1, 5), need=4))
        v[f"{name}_before"] = winsor(s.window_change(v["gov_id"], v["date"], (-3, -1), (-6, -4), need=2))
        v[f"{name}_level"] = s.window_mean(v["gov_id"], v["date"], -5, -1, need=4)
    return v.assign(people=np.exp(v["log_pop"]).clip(upper=100_000) / 1000)


def alcohol(v: pd.DataFrame) -> list[dict]:
    """One death moves the rate of a village by 100 and that of a city by 1, so places count by their residents (100,000 at most)."""
    a = v[v["usable"] & v["mechanism"].eq("alcohol")]
    a = road_deaths(flip(a, a["title"].fillna("").str.contains("yes=prohibits", regex=False)))
    rows = []
    for y, what, when in (("drink_after", "Deaths in crashes with a drinker, per 100,000 people a year", "years 1 to 5"), ("all_after", "All road deaths, per 100,000 people a year", "years 1 to 5"),
                          ("drink_before", "Deaths in crashes with a drinker, per 100,000 people a year", "before the vote"), ("all_before", "All road deaths, per 100,000 people a year", "before the vote")):
        d = ready(a, y, ["people"])
        r = rd(d.assign(w=d["w"] * d["people"]), y)
        level = a[y.split("_")[0] + "_level"]
        rows.append(dict(question="alcohol", outcome=what, when=when, usual=float(np.average(level[level.notna()], weights=a.loc[level.notna(), "people"].fillna(0))), **r,
                         smallest_detectable=POWER * r["se"]))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--unblind", action="store_true")
    a = ap.parse_args(argv)
    v = pd.read_parquet(ROOT / "data" / "interim" / ("wide.parquet" if a.unblind else "wide_scrambled.parquet"))
    use = v[v["usable"]]
    homes = ("Homes permitted per 1,000 people a year", [("permits_1to3", [], "years 1 to 3"), ("permits_4to6", [], "years 4 to 6"), ("permits_before", [], "before the vote")])
    value = ("Home values, percent", [("hv_3", ADJ, "year 3"), ("hv_5", ADJ, "year 5"), ("hv_-3", [], "before the vote")])
    people = ("Population, percent", [("pop_y5", [], "year 5"), ("pop_y-3", [], "before the vote")])
    school = [("School spending, percent of the budget", [("sch_spend_after", [], "years 1 to 3"), ("sch_spend_y-3", [], "before the vote")]),
              ("School taxes, percent of the budget", [("sch_tax_after", [], "years 1 to 3"), ("sch_tax_y-3", [], "before the vote")]),
              ("Pupils per teacher", [("pupils_per_teacher_after", [], "years 1 to 3")]), ("Pupils, percent", [("pupils_y3", [], "year 3"), ("pupils_y-3", [], "before the vote")])]
    groups = [("open space", use[use["source"].eq("landvote")], [value, homes, people]),
              ("school budget", use[use["mechanism"].eq("budget") & use["gov_type"].eq("school_district")], [value, *school])]
    if LABELS.exists():
        lab = use.merge(pd.read_csv(LABELS), on="vote_id")
        lab = lab[lab["effect_of_yes"].isin(["more", "less"])]
        lab = flip(lab, lab["effect_of_yes"].eq("less"))
        groups += [("land use", lab, [homes, value, people]), ("land use, rules for the whole place", lab[lab["subject"].eq("whole place")], [homes, value, people])]
    jobs = [(g, dict(question=q, outcome=o, when=when, **(dict(usual=g["permits_level"].mean()) if o == homes[0] else {})), dict(y=y, covs=covs))
            for q, g, outcomes in groups for o, columns in outcomes for y, covs, when in columns]
    t = pd.concat([run_jobs(jobs), pd.DataFrame(alcohol(v))], ignore_index=True)
    percent = t["outcome"].isin([value[0], people[0], "Pupils, percent"])
    for c in ("est", "se", "lo", "hi", "smallest_detectable"):
        t.loc[percent, c] *= 100
    (RESULTS / ("real" if a.unblind else "blind")).mkdir(parents=True, exist_ok=True)
    t.to_csv(RESULTS / ("real" if a.unblind else "blind") / "explore.csv", index=False)
    print(t[["question", "outcome", "when", "usual", "est", "lo", "hi", "p", "smallest_detectable", "n", "eff_left", "eff_right"]].round(3).to_string())


if __name__ == "__main__":
    main()
