"""Write down, before the real results are switched on, the smallest effects this study could have seen.

    python -m closecalls.power_note      reads data/results/blind and the calibration files, writes docs/power.md
"""
from __future__ import annotations

import json

import pandas as pd

from .analysis import POWER, RESULTS
from .calibrate import SPECS
from .geo import ROOT

UNITS = {"hv": (100, "%"), "zc": (100, "%"), "za": (100, "%"), "fh": (100, "%"), "pop": (100, "%"), "permits": (1, " homes"), "pupils": (100, "%")}
PURPOSE = {"all": "**All purposes**", "schools": "Schools", "roads": "Roads", "public_safety": "Police, fire, courts", "parks_culture": "Parks, libraries, culture",
           "water_sewer": "Water and sewers", "general": "General budget", "health": "Health"}


def size(y: str, x: float) -> str:
    if not x == x:
        return "too few votes"
    k, unit = UNITS.get(y.split("_")[0], (1, "% of the budget"))
    if y.startswith("pupils_per"):
        k, unit = 1, " pupils"
    return f"{k * x:#.2g}{unit}" if k * x < 9.95 else f"{k * x:.0f}{unit}"


def table(rows: list[list], head: list[str]) -> str:
    line = lambda r: "| " + " | ".join(str(c) for c in r) + " |"
    return "\n".join([line(head), line(["---"] * len(head)), *map(line, rows)])


def read(name: str) -> pd.DataFrame | None:
    f = RESULTS / name
    return pd.read_csv(f) if f.exists() else None


def main() -> None:
    f = json.loads((RESULTS / "blind" / "facts.json").read_text())
    p, a, m, d = (read(f"blind/{n}.csv") for n in ("primary", "atlas", "first_stage", "value_per_dollar"))
    inside = lambda r: f"{r.eff_left + r.eff_right:,.0f}"
    prim = [[r.what.replace("PRIMARY: home", "**Primary:** home"), r.spec, size(r.y, r.smallest_detectable), inside(r)] for r in p.itertuples()]
    eff = a[a["role"] == "effect"]
    outcomes = list(dict.fromkeys(eff["outcome"]))
    cell = lambda g, o: next((size(r.y, r.smallest_detectable) for r in g[g["outcome"] == o].itertuples()), "not tested")
    by_purpose = [[PURPOSE[k], f"{int(g['close_votes'].max()):,}", *[cell(g, o) for o in outcomes]] for k, g in eff.groupby("purpose", sort=False)]
    money = [[r.measure, r.outcome, size(r.y, r.smallest_detectable), inside(r)] for r in m[m["smallest_detectable"].notna() & m["who"].str.startswith("All")].itertuples()]
    dollars = [[r.bonds, r.what.replace("dollars per dollar, ", ""), f"${r.smallest_detectable:.2f}", inside(r)] for r in d[d["what"].str.startswith("dollars per dollar")].itertuples()]
    out = f"""# What this study could have seen

*Written by `python -m closecalls.power_note` from the scrambled data, before the real margins were switched on. In the scrambled
data the sign of every government's margin on every day was flipped by a coin, so there is no true effect in it. The distances from
the line, the sample sizes and the noise are the real ones.*

*Added after the unblinding: the figures for dollars per dollar are about three times too good for all bonds, school bonds and larger
bonds, and up to 1.4 times too good for the rest. Scrambling also cut the link between losing and trying again. See the end of
[`deviations.md`](deviations.md). We also took out one sentence. It said that a finding of "no effect" rules out effects larger than the
smallest effect given here. That was wrong: the interval printed with each result shows what is ruled out.*

**The sample.** {f['new_money']:,} votes on new or increased taxes and bonds, in {f['governments']:,} governments of {f['states']} states,
from {f['first'][:4]} to {f['last'][:4]}. {f['within_5']:,} ended within 5 points of the line, {f['within_2']:,} within 2 points and
{f['within_1']:,} within 1 point. Home values are known for {f['with_home_values_within_5']:,} of the votes within 5 points, budgets for
{f['with_budgets_within_5']:,}, population for {f['with_population_within_5']:,} and permits for {f['with_permits_within_5']:,}.

**How to read the tables.** "Smallest effect" is the true effect that this study would find (at the 5% level) in four of five tries.
Permits are homes per 1,000 people and year.

## Main results

{table(prim, ["Outcome", "Version", "Smallest effect", "Votes in the bandwidth"])}

## Dollars of home value per dollar of bonds

{table(dollars, ["Bonds", "Version", "Smallest effect", "Votes in the bandwidth"])}

## By purpose

{table(by_purpose, ["Purpose", "Votes within 5 points", *outcomes])}

"Not tested": fewer than 200 votes within 5 points have this outcome. Home values over all purposes are the primary estimate above.

## Budgets

All governments with yearly or five-yearly accounts.

{table(money, ["Votes", "Outcome", "Smallest effect", "Votes in the bandwidth"])}
"""
    c = read("calibration.csv")
    if c is not None:
        rows = [[r.outcome, int(r.runs), f"{100 * r.false_alarms:.0f}%", size(SPECS[r.outcome][0], POWER * r.stated_error) if not r.outcome.startswith("people") else "",
                 f"{r.stated_over_true:.2f}"] for r in c.itertuples()]
        out += f"""
## Are the error bars honest?

The whole estimate was repeated on many different scramblings, where the truth is zero. Honest 95% intervals miss zero in about 5% of
them. The last column compares the error the method states with the spread it really has: above 1 is cautious. The smallest effect here
is the typical one over all scramblings; the tables above show a single one.

{table(rows, ["Outcome", "Scramblings", "False alarms", "Smallest effect", "Stated error / true spread"])}
"""
    c = read("calibration_neighbors.csv")
    if c is not None:
        rows = [[r.outcome, {"gov_id": "government", "county": "county"}[r.clustered_by], int(r.runs), f"{100 * r.false_alarms:.0f}%", f"{r.stated_over_true:.2f}"] for r in c.itertuples()]
        out += f"""
A harder test: every vote in a county on one day gets the same coin, as if neighbors, who share a housing market, always chose alike.

{table(rows, ["Outcome", "Error bars clustered by", "Scramblings", "False alarms", "Stated error / true spread"])}
"""
    c = read("calibration_joint.csv")
    if c is not None:
        rows = [[r.outcome, int(r.runs), f"{100 * r.false_alarms:.0f}%", f"{100 * r.at_1_percent:.1f}%"] for r in c.itertuples()]
        out += f"""
The tests that look at many facts at once, and the dollars per dollar. A headline number is called "not credible" at the 1% level.

{table(rows, ["Test", "Scramblings", "Alarms at the 5% level", "Alarms at the 1% level"])}
"""
    (ROOT / "docs" / "power.md").write_text(out)
    print(out)


if __name__ == "__main__":
    main()
