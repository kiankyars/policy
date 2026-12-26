"""Side questions, with sources that the first search had set aside: incomes, jobs, businesses and rents; road crashes in Texas.

    python -m closecalls.extra.side             winners picked by a coin: tries the code, shows how small an effect can be seen
    python -m closecalls.extra.side --unblind   the real votes

Section 4c of docs/extra_sources_plan.md. These numbers decide nothing. The study's votes and the fresh ones go in together. The tables come
from zip_outcomes.py and tx_crashes.py, which were written without sight of any vote. As in the study, the average change of the state's
places of the same kind is taken off every change, and the 1 percent most extreme changes on either side are pulled in.
"""
from __future__ import annotations

import argparse
from itertools import product

import numpy as np
import pandas as pd

from ..added import BONDS
from ..analysis import POWER, RESULTS, ready, run_jobs, sample_new_money
from ..outcomes_wide import read
from ..panel import Series, winsor
from ..rd import fdr, rd
from .later import ALCOHOL, CAP, TABLES, all_votes, freer

ZIP = {"income_per_return": "income per tax return", "returns": "tax returns", "jobs": "jobs", "businesses": "businesses", "rent": "asking rents"}
CRASHES = {"drinking_crashes": "crashes with a drinking driver", "injury_crashes": "crashes with someone hurt or killed"}
BEFORE, EVERY_YEAR = "years before (should be zero)", ", every year counted"


def zip_changes(v: pd.DataFrame) -> pd.DataFrame:
    """From the year before the vote to three years after it, in percent, and over the three years before that."""
    t, cols = pd.read_parquet(TABLES / "zip_outcomes.parquet"), {}
    for m in ZIP:
        s = Series(t[t["measure"].eq(m)], "value", "year", monthly=False, log=False)
        cols[f"{m}_after"], cols[f"{m}_trend"] = (100 * winsor(s.change(v["gov_id"], v["date"], a, b)) for a, b in ((-1, 3), (-4, -1)))
        cols[f"{m}_before"] = -cols[f"{m}_trend"]
    return v.assign(**cols)


def who_lives_there(v: pd.DataFrame) -> pd.DataFrame:
    new = sample_new_money(v)
    samples = {"all new taxes and bonds": new, "school bonds": new[new["gov_type"].eq("school_district") & new["mechanism"].isin(BONDS)]}
    jobs = []
    for who, s in samples.items():
        d = zip_changes(s)
        for m, name in ZIP.items():
            jobs += [(d, dict(sample=who, what=f"{name}, year 3"), dict(y=f"{m}_after", covs=[f"{m}_trend"])), (d, dict(sample=who, what=f"{name}, three {BEFORE}"), dict(y=f"{m}_before"))]
    t = run_jobs(jobs)
    main = ~t["what"].str.endswith(BEFORE)
    t.loc[main, "q"] = fdr(t.loc[main, "p"])
    return t


def crashes(v: pd.DataFrame) -> pd.DataFrame:
    """Per 1,000 residents and year, in Texas cities, turned so that a positive margin is the freer choice. Places count by their residents, 3,000 at most.
    Years in which a city's police sent in too few reports (`too_low`) are left out; the numbers with every year stand beside them."""
    a = v[v["usable"] & v["mechanism"].eq("alcohol") & v["state"].eq("TX")]
    a = freer(a).reset_index(drop=True)
    t = pd.read_parquet(TABLES / "tx_crashes.parquet")
    people = read("population", ["gov_id", "year", "population_linked"])                                   # without the jumps where a new census begins
    if people is not None:
        t = t.merge(people, on=["gov_id", "year"], how="left").assign(population=lambda d: d["population_linked"].fillna(d["population"]))
    t = t[t["population"] >= 100]
    a["people"] = a["gov_id"].map(t.groupby("gov_id")["population"].median()).clip(upper=CAP) / 1000
    rows = []
    for (c, name), (years, d) in product(CRASHES.items(), (("", t[~t["too_low"]]), (EVERY_YEAR, t))):
        s = Series(d.assign(rate=1000 * d[c].astype(float) / d["population"]), "rate", "year", monthly=False, log=False)
        level = s.window_mean(a["gov_id"], a["date"], -3, -1, need=2)
        for after, when in (((1, 3), "years 1 to 3"), ((-6, -4), "years 6 to 4 before (should be zero)")):
            d = ready(a.assign(y=winsor(s.window_change(a["gov_id"], a["date"], (-3, -1), after, need=2))), "y", ["people"])
            r = rd(d.assign(w=d["w"] * d["people"]), "y")
            ok = np.isfinite(level) & a["people"].notna()
            rows.append(dict(sample=f"{ALCOHOL}, Texas", what=f"{name} per 1,000 residents, {when}{years}", **r, smallest_detectable=POWER * r["se"], usual=float(np.average(level[ok], weights=a.loc[ok, "people"]))))
    return pd.DataFrame(rows)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--unblind", action="store_true")
    a = ap.parse_args(argv)
    v = all_votes(a.unblind)
    folder = RESULTS / "extra" / ("real" if a.unblind else "blind")
    for name, t in (("side_who_lives_there", who_lives_there(v)), ("side_crashes", crashes(v))):
        t.to_csv(folder / f"{name}.csv", index=False)
        print(f"\n== {name}\n{t.round(3).to_string(max_colwidth=60)}")


if __name__ == "__main__":
    main()
