"""Write down, before the real results are switched on, the smallest effects this study could have seen.

    python -m closecalls.power_note      reads data/results/blind and the calibration files, writes docs/power.md
"""
from __future__ import annotations

import json

import pandas as pd

from .analysis import RESULTS
from .geo import ROOT

UNITS = {"hv": (100, "%"), "zc": (100, "%"), "za": (100, "%"), "fh": (100, "%"), "pop": (100, "%"), "permits": (1, " homes per 1,000 people"),
         "pupils": (100, "%")}
NAMES = {"hv_3": "Home values, 3 years", "permits_1to3": "New homes permitted per 1,000 people, years 1-3", "pop_y5": "Population, 5 years",
         "any_spend_after": "Total spending, years 1-3", "any_tax_after": "Local tax revenue, years 1-3"}


def size(y: str, x: float) -> str:
    k, unit = UNITS.get(y.split("_")[0], (1, "% of the budget"))
    if y.startswith("pupils_per"):
        k, unit = 1, " pupils"
    return f"{k * x:.2g}{unit}" if k * x < 10 else f"{k * x:.0f}{unit}"


def table(rows: list[list], head: list[str]) -> str:
    line = lambda r: "| " + " | ".join(str(c) for c in r) + " |"
    return "\n".join([line(head), line(["---"] * len(head)), *map(line, rows)])


def main() -> None:
    read = lambda n: pd.read_csv(RESULTS / "blind" / f"{n}.csv")
    f = json.loads((RESULTS / "blind" / "facts.json").read_text())
    p, a, m, b = read("primary"), read("atlas"), read("first_stage"), read("balance")
    prim = [[r.what.replace("PRIMARY: home", "**Primary:** home"), r.spec, size(r.y, r.smallest_detectable), f"{r.eff_left + r.eff_right:,}"]
            for r in p.itertuples()]
    eff = a[a["role"] == "effect"]
    names = {"schools": "Schools", "roads": "Roads", "public_safety": "Police, fire, courts", "parks_culture": "Parks, libraries, culture",
             "water_sewer": "Water and sewers", "general": "General budget", "health": "Health"}
    byp = [[names[k], f"{g['close_votes'].iloc[0]:,}", *[size(r.y, r.smallest_detectable) if r.smallest_detectable == r.smallest_detectable else "too few"
                                                         for r in g.itertuples()]] for k, g in eff.groupby("purpose", sort=False)]
    mon = [[r.who, r.measure, r.outcome, size(r.y, r.smallest_detectable), f"{r.eff_left + r.eff_right:,}"]
           for r in m[m["smallest_detectable"].notna() & m["who"].str.startswith("All")].itertuples()]
    out = f"""# What this study could have seen

*Written by `python -m closecalls.power_note` from the scrambled data, before the real margins were switched on. In the scrambled
data the sign of every government's margin on every day was flipped by a coin, so there is no true effect in it. The distances from
the line, the sample sizes and the noise are the real ones.*

**The sample.** {f['new_money']:,} votes on new or increased taxes and bonds, in {f['governments']:,} governments of {f['states']} states,
from {f['first'][:4]} to {f['last'][:4]}. {f['within_5']:,} ended within 5 points of the line, {f['within_2']:,} within 2 points and
{f['within_1']:,} within 1 point. Home values are known for {f['with_home_values_within_5']:,} of the votes within 5 points, budgets for
{f['with_budgets_within_5']:,}, population for {f['with_population_within_5']:,} and permits for {f['with_permits_within_5']:,}.

**How to read the tables.** "Smallest effect" is the true effect that this study would find (at the 5% level) in four of five tries.
A finding of "no effect" rules out effects larger than about this; it says nothing about smaller ones.

## Main results

{table(prim, ["Outcome", "Version", "Smallest effect", "Votes in the bandwidth"])}

## By purpose

{table(byp, ["Purpose", "Votes within 5 points", *[r.outcome for r in eff.groupby("purpose", sort=False).get_group(eff["purpose"].iloc[0]).itertuples()]])}

Purposes with fewer than 200 votes within 5 points are not tested.

## Budgets

{table(mon, ["Governments", "Votes", "Outcome", "Smallest effect", "Votes in the bandwidth"])}
"""
    cal = RESULTS / "calibration.csv"
    if cal.exists():
        c = pd.read_csv(cal)
        rows = [[NAMES[r.outcome], int(r.runs), f"{100 * r.false_alarms:.0f}%", f"{r.stated_over_true:.2f}"] for r in c.itertuples() if r.outcome in NAMES]
        out += f"""
## Are the error bars honest?

The whole estimate was repeated on many different scramblings, where the truth is zero. Honest 95% intervals miss zero in about 5% of
them. The last column compares the error the method states with the spread it really has: above 1 is cautious.

{table(rows, ["Outcome", "Scramblings", "False alarms", "Stated error / true spread"])}
"""
    cal = RESULTS / "calibration_neighbours.csv"
    if cal.exists():
        c = pd.read_csv(cal)
        rows = [[NAMES[r.outcome], {"gov_id": "government", "county": "county"}[r.clustered_by], int(r.runs), f"{100 * r.false_alarms:.0f}%",
                 f"{r.stated_over_true:.2f}"] for r in c.itertuples() if r.outcome in NAMES]
        out += f"""
A harder test: every vote in a county on one day gets the same coin, as if neighbours, who share a housing market, always chose alike.

{table(rows, ["Outcome", "Error bars clustered by", "Scramblings", "False alarms", "Stated error / true spread"])}
"""
    (ROOT / "docs" / "power.md").write_text(out)
    print(out)


if __name__ == "__main__":
    main()
