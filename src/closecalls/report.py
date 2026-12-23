"""Write docs/results.md: every headline number with its interval, in the words that were fixed before the results were seen.

    python -m closecalls.report             from data/results/real
    python -m closecalls.report --blind     from the scrambled results, printed only, to test it
"""
from __future__ import annotations

import argparse
import json

import numpy as np
import pandas as pd

from .analysis import RESULTS
from .geo import ROOT
from .power_note import PURPOSE, table

PERCENT = ("hv", "zc", "za", "fh", "pop")                      # outcomes kept as logs; everything else is in the unit its name says


def num(x: float, y: str = "", digits: int | None = None) -> str:
    if x is None or not np.isfinite(x):
        return ""
    k = 100 if str(y).split("_")[0] in PERCENT or str(y).startswith("pupils_y") else 1
    x = x * k
    digits = digits if digits is not None else (1 if k == 100 or abs(x) >= 1 else 2)
    r = round(x, digits)
    return f"{'+' if r > 0 else '−' if r < 0 else ''}{abs(r):.{digits}f}{'%' if k == 100 else ''}"


def interval(r, y: str = "", digits: int | None = None) -> str:
    return f"{num(r.lo, y, digits)} to {num(r.hi, y, digits)}"


def clear(r) -> int:
    """1 if the interval lies above zero, -1 if below, 0 if it holds zero."""
    return int(r.lo > 0) - int(r.hi < 0)


def primary_words(main, near) -> str:
    say = lambda r: f"{num(r.est, 'hv')} (95% interval {interval(r, 'hv')})"
    if clear(main):
        out = f"Narrowly passing a new tax or bond changed home values three years later by {say(main)}"
    else:
        out = f"There is no clear effect of narrowly passing a new tax or bond on home values three years later: {say(main)}"
    if clear(main) != clear(near):
        out += f"; the version that also holds the neighbors constant {'finds an effect of' if clear(near) else 'finds no clear effect,'} {say(near)}"
    return out + "."


def credible(g) -> str:
    """The overall verdict on one headline number, from its five tests."""
    bad, warn, missing = (g[g["verdict"].eq(v)]["check"].tolist() for v in ("fails", "warning", "not tested"))
    out = f"**not credible** ({', '.join(bad)})" if bad else f"passes, with a warning ({', '.join(warn)})" if warn else "passes" if missing else "passes all five"
    return out + (f"; could not be tested: {', '.join(missing)}" if missing else "")


def main(argv=None) -> str:
    ap = argparse.ArgumentParser()
    ap.add_argument("--blind", action="store_true")
    a = ap.parse_args(argv)
    folder = RESULTS / ("blind" if a.blind else "real")
    read = lambda n: pd.read_csv(folder / f"{n}.csv")
    f = json.loads((folder / "facts.json").read_text())
    p, atlas, first, by_year, dollars, cred, tries, jump, method, explore, bench, places, value, loss = (read(n) for n in (
        "primary", "atlas", "first_stage", "first_stage_by_year", "value_per_dollar", "credibility", "second_tries", "second_tries_jump", "method_test", "explore",
        "benchmarks", "composition", "measures_of_value", "after_a_loss"))
    prim = p[p["what"].str.startswith("PRIMARY")].set_index("spec")
    main_row, near_row = prim.loc["adjusted for prior trend"], prim[prim.index.str.contains("neighb")].iloc[0]
    inside = lambda r: f"{r.eff_left + r.eff_right:,.0f}" if r.eff_left == r.eff_left else ""
    out = ["# Results", "", "*Written by `python -m closecalls.report` from the tables in `data/results/" + folder.name + "`. The rules and the words were fixed "
           "in [`deviations.md`](deviations.md) before any result was seen. An effect is the jump at the line between places that narrowly said yes and "
           "places that narrowly said no; intervals are 95%.*", "", "## The one primary number", "", primary_words(main_row, near_row), "",
           f"The sample is {f['new_money']:,} votes on new or increased taxes and bonds in {f['governments']:,} governments of {f['states']} states; "
           f"{f['within_5']:,} of them ended within 5 points of the line.", "",
           table([[r.what.replace("PRIMARY: home", "**Home"), r.spec, num(r.est, r.y), interval(r, r.y), f"{r.p:.3f}", inside(r)] for r in p.itertuples()],
                 ["Outcome", "Version", "Effect", "95% interval", "p", "Votes used"]).replace("**Home values, 3 years", "**Home values, 3 years**"), "",
           "Permits are homes per 1,000 people and year.", "", "On other home-value data and samples:", "",
           table([[r.index_, num(r.est, r.y), interval(r, r.y), inside(r)] for r in value.rename(columns={"index": "index_"}).itertuples()], ["Home values, 3 years", "Effect", "95% interval", "Votes used"]), ""]
    out += ["## Can the headline numbers be believed?", "", "Five tests each. A p-value under 0.01 makes a number \"not credible\"; 0.01 to 0.05 is a warning.", "",
            *[f"- {name}: {credible(g)}" for name, g in cred.groupby("headline", sort=False)], "",
            table([[r.headline, r.check, "" if r.p != r.p else f"{r.p:.3f}", r.verdict] for r in cred.itertuples()], ["Number", "Test", "p", "Verdict"]), ""]
    out += ["## What a yes did to the budget", "", "In percent of the government's yearly spending before the vote.", "",
            table([[r.who, r.measure, r.outcome.replace(" (log)", ""), num(r.est, r.y), interval(r, r.y), inside(r)] for r in first[first["est"].notna()].itertuples()], ["Governments", "Votes", "Outcome", "Effect", "95% interval", "Votes used"]), ""]
    years = by_year[by_year["who"].eq("School districts") & by_year["measure"].eq("bonds")]
    pick = lambda o, k: next(f"{num(r.est, r.y)} ({interval(r, r.y)})" for r in years[years["outcome"].eq(o) & years["at"].eq(k)].itertuples())
    out += ["School bonds year by year. Year 0 is the budget year of the vote; the years before it should show nothing.", "",
            table([[o, *[pick(o, k) for k in sorted(years["at"].unique())]] for o in years["outcome"].unique()], ["Outcome", *[f"Year {k}".replace("-", "−") for k in sorted(years["at"].unique())]]), ""]
    d = dollars[dollars["what"].str.startswith("dollars")]
    out += ["## Dollars of home value per dollar of bonds", "", "Zero: buyers think the projects are worth their taxes and no more. Money that was burned would show as −0.4 to −0.6. "
            "The row for all bonds that uses the size of each decides; it speaks mostly for large bonds. \"Cannot tell\" is no sign of waste.", "",
            table([[r.bonds, r.what.replace("dollars per dollar, ", ""), num(r.est, digits=2), interval(r, digits=2), r.reading] for r in d.itertuples()], ["Bonds", "Version", "Dollars", "95% interval", "In words"]), ""]
    e = atlas[atlas["role"].eq("effect")]
    second = atlas[atlas["role"].eq("second version")].set_index(["purpose", "outcome"])["est"]
    out += ["## By purpose", "", "The secondary family. q is the false-discovery rate over all lines.", "",
            table([[PURPOSE[r.purpose].strip("*"), r.outcome, num(r.est, r.y), interval(r, r.y), num(second.get((r.purpose, r.outcome), np.nan), r.y), "" if r.q != r.q else f"{r.q:.2f}", r.reading]
                   for r in e.itertuples()], ["Purpose", "Outcome", "Effect", "95% interval", "Second version", "q", "In words"]), ""]
    t = tries.set_index("passed")
    out += ["## Second tries", "", f"Of places that lost by less than 2 points, {100 * t.loc[False, 'asked_again']:.0f}% asked for new money again within three years and "
            f"{100 * t.loc[False, 'won_later']:.0f}% won. Winning this vote rather than losing it adds "
            f"{jump[jump['outcome'].eq('wins_3y') & jump['sample'].eq('all')]['est'].iloc[0]:.2f} measures won within three years.", "",
            "What places do after losing by less than 5 points (a description, not an experiment):", "",
            table([[r.places, r.what, f"{100 * r.value:.0f}%" if r.unit == "share" else f"{r.value:.1f} {r.unit}", f"{r.n:,}"] for r in loss.itertuples()],
                  ["Places", "What", "Value", "Cases"]), ""]
    out += ["## Against two published studies", "", "In percent of home values. The first study compares narrow winners with all narrow losers, as we do. The second leaves out "
            "every loser that passes a bond in the next ten years, so its figures are not like for like.", "",
            table([[r.study, r.when, num(r.published, digits=1), num(r.est, digits=1), interval(r, digits=1), "under 0.01" if r.p_gap < 0.01 else f"{r.p_gap:.2f}"] for r in bench.itertuples()],
                  ["Study", "When", "Published", "Here", "95% interval", "p of the gap"]), ""]
    if (folder / "published_recipe.csv").exists():
        t = read("published_recipe")
        cell = lambda name, when: next(f"{num(r.est, digits=1)} ({interval(r, digits=1)})" for r in t[t["recipe"].eq(name) & t["when"].eq(when)].itertuples())
        out += ["Added after the results were visible: the second study's recipe on our votes, changed one step at a time. Percent, unless index points are named.", "",
                table([[name, *[cell(name, when) for when in t["when"].unique()]] for name in t["recipe"].unique()], ["Recipe", *[w.capitalize() for w in t["when"].unique()]]), ""]
    gap = lambda r, tag: "" if getattr(r, tag) != getattr(r, tag) else f"{num(getattr(r, tag), 'hv')} ({num(getattr(r, tag + '_lo'), 'hv')} to {num(getattr(r, tag + '_hi'), 'hv')})"
    out += ["## Can look-alike towns replace close votes?", "",
            "The same question answered without vote counts. The gap is the method's answer less the close-vote answer on the same votes. The fair gap allows for the "
            "money that losing towns get from other votes. Two rows decide: on home values with basic matching, the twins who voted no (every place) and the twins who "
            "had not asked (yes-towns).", "",
            table([[r.outcome, r.what, r.towns, num(r.est, "hv"), interval(r, "hv") if r.lo == r.lo else "", interval(r_early(r), "hv") if r.lo_early == r.lo_early else "",
                    gap(r, "gap"), gap(r, "fair_gap"), "" if r.verdict != r.verdict else r.verdict, "" if r.n_matched != r.n_matched else f"{r.n_matched:,.0f}"] for r in method.itertuples()],
                  ["Outcome", "Method", "Votes", "Answer", "95% interval", "Its own test before the vote", "Gap", "Fair gap", "In words", "Towns used"]), ""]
    after = explore[~explore["when"].eq("before the vote") & explore["p"].notna()]
    out += ["## Exploratory", "", f"Leads at most, never findings. Of the {len(after)} lines about the years after the vote, {(after['p'] < 0.05).sum()} have p < 0.05; "
            f"luck alone would give about {0.05 * len(after):.0f}.", "",
            table([[r.question, r.outcome, r.when, num(r.est, digits=2), interval(r, digits=2), f"{r.p:.3f}" if r.p == r.p else "", num(r.smallest_detectable, digits=1).strip("+"),
                    num(r.usual, digits=1).strip("+")] for r in explore[explore["est"].notna()].itertuples()],
                  ["Question", "Outcome", "When", "Effect", "95% interval", "p", "Smallest effect it could see", "Usual level"]), ""]
    out += ["## Whose votes these are", "", "Share of the weight inside the primary estimate.", "",
            table([[r.by, r.group, f"{100 * r.share:.0f}%", f"{r.votes:,.0f}"] for r in places[places["share"] >= 0.01].itertuples()], ["By", "Group", "Share", "Votes"]), ""]
    text = "\n".join(out)
    if a.blind:
        print(text)
    else:
        (ROOT / "docs" / "results.md").write_text(text)
        print(primary_words(main_row, near_row))
    return text


def r_early(r):
    return pd.Series({"lo": r.lo_early, "hi": r.hi_early})


if __name__ == "__main__":
    main()
