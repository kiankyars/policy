"""The high number on violent crimes after new money for police, looked at in other ways (around_crimes.csv in data/results/extra/real).

    python -m closecalls.extra.crimes

Everything here was asked for after the number was known, and it decides nothing (docs/extra_sources_plan.md, "After readers had held the report against this plan").
"""
from __future__ import annotations

import pandas as pd

from ..analysis import ready
from ..geo import ROOT
from ..panel import winsor
from ..rd import rd
from .fresh import OUT
from .later import AFTER, BEFORE, Table, agencies, all_votes, groups, police

Y, MANY, FIVE = "violent_after", 30, 5
LINES = (-10, -8, -7, -6, -5, -4, -3, 3, 4, 5, 6, 7, 8)       # made-up lines, in points from the real one


def pull(d: pd.DataFrame, r: dict) -> pd.Series:
    """How much each place moves the number: the number with all places less the number without this one."""
    near = d[d["margin"].abs().le(r["h"]) & d[Y].notna()]
    return pd.Series({g: r["est"] - rd(ready(d[d["gov_id"].ne(g)], Y), Y, h=r["h"], b=r["b"])["est"] for g in near["gov_id"].unique()}).sort_values()


def main():
    d = police(groups(all_votes(True))["new money for police"])
    t = agencies()
    t = t[t["months_reported"].eq(12)]
    year = d["date"].dt.year
    x = Table(t, "violent", d["gov_id"], year)
    d["level"] = x.at(x.mean(BEFORE, 2))
    people = pd.read_parquet(ROOT / "data" / "interim" / "outcomes" / "population.parquet", columns=["gov_id", "year", "population_linked"]).drop_duplicates(["gov_id", "year"])
    towns = t[t["gov_id"].str.startswith("M")].merge(people, on=["gov_id", "year"], how="left")                      # a sheriff's crimes are those outside the cities, so counties have no rate
    per = Table(towns[towns["population_linked"] >= 100].assign(rate=lambda f: 1000 * f["violent"] / f["population_linked"]), "rate", d["gov_id"], year)
    before = per.mean(BEFORE, 2)
    d["rate_after"], d["rate_before"] = winsor(per.at(per.less_peers(per.mean(AFTER, 2) - before))), per.at(before)
    main_ = rd(ready(d, Y), Y)
    moves = pull(d, main_)
    rows = [dict(what="all places", **main_),
            dict(what=f"places with at least {MANY} violent crimes a year before the vote", **rd(ready(d[d["level"] >= MANY], Y), Y)),
            dict(what="per 1,000 residents, cities and townships", **rd(ready(d, "rate_after"), "rate_after"), usual=float(d.loc[d["rate_after"].notna(), "rate_before"].mean())),
            dict(what=f"without the {FIVE} places that push it up most", **rd(ready(d[~d["gov_id"].isin(moves.index[-FIVE:])], Y), Y)),
            dict(what=f"without the {FIVE} places that pull it down most", **rd(ready(d[~d["gov_id"].isin(moves.index[:FIVE])], Y), Y))]
    for c in LINES:
        side = d[d["margin"] >= 0] if c > 0 else d[d["margin"] < 0]
        rows.append(dict(what=f"made-up line at {c:+d} points", **rd(ready(side.assign(margin=side["margin"] - c), Y), Y, h=main_["h"], b=main_["b"])))
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "real" / "around_crimes.csv", index=False)
    print(out[["what", "n", "est", "lo", "hi", "h", "eff_left", "eff_right", "usual"]].round(2).to_string())


if __name__ == "__main__":
    main()
