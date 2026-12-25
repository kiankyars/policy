"""Numbers that reviewers asked for after the results were visible. They explain the results; they decide nothing.

    python -m closecalls.added [--unblind]

Same votes, outcomes and estimator as everywhere else, in smaller samples or other units.
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd
from scipy.stats import norm

from .analysis import ADJ, HEADLINES, RESULTS, government_day_weights, ready, run_jobs, sample_new_money
from .geo import ROOT
from .outcomes_wide import item_missing, part_year, read
from .panel import Budget, winsor
from .rd import rd

BONDS = ["bond", "debt_exclusion"]
SCHOOL_TAXES = ["rev_property_tax", "rev_local_or_state", "rev_parent_government", "rev_sales_tax", "rev_utility_tax", "rev_income_tax", "rev_other_tax"]
PERIODS = ((1980, 2002), (2003, 2009), (2010, 2016), (2017, 2023))
# Vote lists whose websites let programs in but turn away AI training crawlers by name, Anthropic's among them: see docs/conduct.md.
NAME_AI_TRAINING_CRAWLERS = {"results pages of Virginia, South Carolina and Connecticut": ["va_elect", "sc_elect", "ct_local"],
                       "nor the lists of LandVote and the Ohio School Boards Association": ["va_elect", "sc_elect", "ct_local", "landvote", "oh_osba"]}


def tax_of_its_own(s: pd.DataFrame) -> pd.DataFrame:
    """The change in a district's local taxes in percent of those taxes, not of the whole budget."""
    d = read("school_finance")
    d = d[~d["charter"].fillna(False).astype(bool) & ~part_year(d, "exp_current")].copy()
    d["tax"] = d[SCHOOL_TAXES].sum(axis=1, min_count=1)
    d["tax"] = d["tax"].mask(item_missing(d, SCHOOL_TAXES))
    b, event = Budget(d, "year", "tax", "cpi_u"), s["date"].dt.year - (s["date"].dt.month <= 6)
    return s.assign(**{f"own_tax_{k}": winsor(b.effect("tax", s["gov_id"], event, (k, k), 1)) for k in range(4)})


def estimates(s: pd.DataFrame) -> pd.DataFrame:
    school, bond = s["gov_type"].eq("school_district"), s["mechanism"].isin(BONDS)
    hv = dict(y="hv_3", covs=ADJ)
    topic = "Home values, 3 years"
    jobs = [(s[school & bond], dict(topic=topic, sample="school bonds alone", unit="%"), hv),
            (s[~(school & bond)], dict(topic=topic, sample="everything but school bonds", unit="%"), hv)]
    jobs += [(s[~s["source"].isin(lists)], dict(topic=topic, sample=f"without the {name}" if i == 0 else name, unit="%"), hv) for i, (name, lists) in enumerate(NAME_AI_TRAINING_CRAWLERS.items())]
    near = dict(y="hv_3", covs=[*ADJ, "near_3", "alone_3"])
    jobs += [(g, dict(topic="Home values, 3 years, neighboring places held constant", sample=name, unit="%"), near) for name, g in (("taxes alone", s[~bond]), ("bonds alone", s[bond]), ("Louisiana alone", s[s["state"].eq("LA")]))]
    for y, name in (("any_tax_after", "local tax revenue"), ("any_spend_after", "total spending"), ("any_capital_after", "building and equipment")):
        jobs.append((s[~(school & bond)], dict(topic="Budgets after a yes, without school bonds", sample=name, unit="% of the budget"), dict(y=y)))
    town = s[~school & bond]
    for y, name in (("town_tax_after", "local tax revenue"), ("town_capital_after", "building and equipment")):
        tag = lambda cut: dict(topic=f"Bonds of cities, towns and counties: {name}", sample=cut, unit="% of the budget")
        base = rd(ready(town, y), y)
        jobs += [(town, tag("all"), dict(y=y)), (town, tag("half the window"), dict(y=y, h=base["h"] / 2, b=base["b"] / 2))]
        jobs += [(town[~town["year"].between(*p)], tag(f"without the votes of {p[0]} to {p[1]}"), dict(y=y)) for p in PERIODS]
        big = town.loc[town[y].notna() & (town["margin"].abs() < 5), "state"].value_counts().index[:5]
        jobs += [(town[town["state"].ne(st)], tag(f"without {st}"), dict(y=y)) for st in big]
    own = tax_of_its_own(s[school])
    for kind, g in (("bonds", own[own["mechanism"].isin(BONDS)]), ("taxes", own[~own["mechanism"].isin(BONDS)])):
        jobs += [(g, dict(topic=f"School {kind}: local taxes, in percent of the district's own local taxes", sample=f"year {k}", unit="%"), dict(y=f"own_tax_{k}")) for k in range(4)]
    years = [f"sch_capital_y{k}" for k in range(7)]
    jobs.append((s[school & bond].assign(built=s[years].sum(axis=1, min_count=7)), dict(topic="School bonds: building and equipment", sample="years 0 to 6 added up", unit="% of a year's budget"), dict(y="built")))
    t = run_jobs(jobs)
    logs = t["unit"].eq("%") & t["y"].eq("hv_3")
    t.loc[logs, ["est", "se", "lo", "hi"]] *= 100
    return t.assign(votes=t["eff_left"] + t["eff_right"])[["topic", "sample", "unit", "est", "lo", "hi", "p", "se", "votes"]]


def difference(checks: pd.DataFrame) -> dict:
    """Taxes less bonds, from two samples without a vote in common."""
    c = checks[checks["headline"].eq(HEADLINES[0][0]) & checks["check"].eq("kind of measure")].set_index("detail")
    a, b = c.loc["taxes"], c.loc["bonds"]
    se, mid = 100 * float(np.hypot(a["se"], b["se"])), 50 * (a["lo"] + a["hi"] - b["lo"] - b["hi"])
    return dict(topic=HEADLINES[0][0], sample="taxes less bonds", unit="points", est=100 * (a["est"] - b["est"]), lo=mid - 1.96 * se, hi=mid + 1.96 * se,
                p=float(2 * norm.sf(abs(mid) / se)), se=se)


def counts(s: pd.DataFrame, used: float, permits: float) -> list[dict]:
    """Plain facts about the votes behind the primary estimate, and the usual pace of building behind the one on new homes."""
    u = s[s[["hv_3", *ADJ]].notna().all(axis=1) & (s["margin"].abs() < used)]
    ballots = u["margin"].abs() / 100 * u["votes_cast"].astype(float)
    weight = government_day_weights(u) * (1 - u["margin"].abs() / used)
    school_bond = u["gov_type"].eq("school_district") & u["mechanism"].isin(BONDS)
    p = s[s["permits_1to3"].notna() & (s["margin"].abs() < permits)]
    rows = [("votes", len(u)), ("of them within 5 points", int((u["margin"].abs() < 5).sum())), ("states", u["state"].nunique()), ("points from the line, at most", used),
            ("ballots from the line, middle vote", float(ballots.median())), ("percent within ten ballots of the line", 100 * float((ballots <= 10).mean())),
            ("percent of the weight on school bonds", 100 * float(weight[school_bond].sum() / weight.sum()))]
    out = [dict(topic="The votes behind the home value estimate", sample=a, est=b) for a, b in rows]
    return out + [dict(topic="New homes a year per 1,000 people", sample="usual level in the three years before, at the places behind the estimate", est=float(p["permits_level"].mean()))]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--unblind", action="store_true")
    a = ap.parse_args(argv)
    folder = RESULTS / ("real" if a.unblind else "blind")
    s = sample_new_money(pd.read_parquet(ROOT / "data" / "interim" / ("wide.parquet" if a.unblind else "wide_scrambled.parquet")))
    h = {y: rd(ready(s, y, c), y, covs=c)["h"] for y, c in (("hv_3", ADJ), ("permits_1to3", []))}
    t = pd.concat([estimates(s), pd.DataFrame([difference(pd.read_csv(folder / "checks.csv")), *counts(s, h["hv_3"], h["permits_1to3"])])], ignore_index=True)
    t.to_csv(folder / "added.csv", index=False)
    print(t.round(3).to_string())


if __name__ == "__main__":
    main()
