"""Write docs/results.md: the main tables, in the words that were fixed before the results were seen. Later additions are marked.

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

STATES = {"OH": "Ohio", "CA": "California", "WI": "Wisconsin", "MI": "Michigan", "TX": "Texas", "WA": "Washington", "OR": "Oregon", "CO": "Colorado", "MA": "Massachusetts",
          "LA": "Louisiana", "MN": "Minnesota", "NJ": "New Jersey", "NY": "New York", "IL": "Illinois", "MO": "Missouri", "PA": "Pennsylvania"}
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


def later_words() -> list[str]:
    """What the votes say that were collected after the study (extra/fresh.py), right under its main number. Nothing if they have not been run."""
    f = RESULTS / "extra" / "real" / "fresh_numbers.csv"
    if not f.exists():
        return []
    n = pd.read_csv(f)
    n = n[n["what"].eq("all new taxes and bonds") & n["spec"].eq("home values, 3 years")].set_index("sample")
    fresh, both, gap = n.loc["fresh"], n.loc["together"], n.loc["gap: fresh less study"]
    say = lambda r: f"{num(r.est, 'hv')} ({interval(r, 'hv')})"
    return [f"**Votes collected afterwards {'disagree' if clear(gap) else 'do not clearly disagree'}.** In votes that the study had never used, the same number is {say(fresh)}. Old and new votes together: "
            f"{say(both)}. [What the extra sources show](extra_sources.md) says why we do not read the later number as an effect, and why this one deserves less trust than its interval suggests.", ""]


def credible(g) -> str:
    """The overall verdict on one headline number, from its five tests."""
    bad, warn, missing = (g[g["verdict"].eq(v)]["check"].tolist() for v in ("fails", "warning", "not tested"))
    out = f"**not credible** ({', '.join(bad)})" if bad else f"passes, with a warning ({', '.join(warn)})" if warn else "passes" if missing else "passes all five"
    return out + (f"; could not be tested: {', '.join(missing)}" if missing else "")


def show(r) -> str:
    if r.check == "density":
        return "p = under 0.001" if r.p < 0.001 else f"p = {r.p:.3f}"
    y, digits = ("hv", None) if r.check == "linking" else (r.y, None)
    return "" if r.est != r.est else f"{num(r.est, y, digits)} ({interval(r, y, digits)})"


def every_check(checks) -> list[str]:
    """One row per check, one column per headline number; the states come as a range, with the states on which a clear effect depends."""
    names, rows = checks["headline"].drop_duplicates().tolist(), []
    pick = {(r.headline, r.check, r.detail): r for r in checks.itertuples()}
    for (check, detail), _ in checks.groupby(["check", "detail"], sort=False):
        if "state" in check:
            continue
        got = [pick.get((h, check, detail)) for h in names]
        rows.append([check, detail, *["" if r is None else show(r) for r in got]])
    out = checks[checks["check"].eq("leave one state out")]
    span = {h: f"{num(g['est'].min(), g['y'].iloc[0])} to {num(g['est'].max(), g['y'].iloc[0])}" for h, g in out.groupby("headline")}
    rows.append(["leave one state out", "lowest and highest estimate", *[span[h] for h in names]])
    notes = []
    for h in names:
        whole = pick[(h, "bandwidth", "1 x chosen")]
        notes += [f"**{h} depends on {STATES[r.detail]}.** Without it the estimate is {num(r.est, r.y)} ({interval(r, r.y)}), and zero is no longer ruled out."
                  for r in out[out["headline"].eq(h)].itertuples() if clear(whole) and not clear(r)]
        windows = [r for (a, b, _), r in pick.items() if a == h and b == "bandwidth" and clear(r) != clear(whole)]
        if windows:
            notes.append(f"**{h} depends on the window.** At the chosen window it is {show(whole)}. " + " ".join(
                f"At {r.detail.split(' x')[0]} times that window it is {show(r)}." for r in windows))
        cuts = checks[checks["headline"].eq(h) & ~checks["check"].isin(["fake threshold", "linking", "density"]) & checks["detail"].ne("1 x chosen")]
        if not clear(whole):
            odd = [f"{CUTS.get(r.detail) or STATES.get(r.detail, r.detail)}{' alone' if r.check == 'one state alone' else ''} {show(r)}" for r in cuts.itertuples()
                   if clear(r) and r.check != "bandwidth"]
            notes.append(f"**{h}: cuts that stand out.** Of {len(cuts)} other windows, periods, states and kinds, the interval leaves out zero in "
                         f"{sum(bool(clear(r)) for r in cuts.itertuples())}" + (": " + ", ".join(odd) if odd else "") + f". Chance alone gives about {0.05 * len(cuts):.0f}, often in bunches, because the cuts overlap.")
    return [table(rows, ["Check", "Detail", *names]), "", *[x for n in notes for x in (n, "")]]


CUTS = {"taxes": "taxes alone", "bonds": "bonds alone", "school_district": "school districts alone", "municipality": "cities alone", "county": "counties alone", "township": "townships alone",
        "no new-money vote in the three years before": "first asks", "with every list and year on file, whether or not it passed the fairness screen": "every list and year on file"}
GROUPS = {"state": "State", "gov_type": "Government", "hv_source": "Home value index", "purpose": "Purpose", "mechanism": "Kind of measure", "threshold": "Percent needed", "how often": "How often",
          "fhfa tract": "federal index by census tract", "zillow city": "Zillow by city"}
LATER = "*Added after the results were visible.*"


def plain(r, digits: int = 1) -> str:
    return f"{num(r.est, digits=digits)} ({interval(r, digits=digits)})"


def added_table(t, head: str) -> str:
    return table([[r.sample, plain(r), f"{r.p:.3f}" if r.p >= 0.001 else "under 0.001", f"{r.votes:,.0f}" if r.votes == r.votes else ""] for r in t.itertuples()], [head, "Effect and 95% interval", "p", "Votes used"])


def school_test(t) -> list[str]:
    """The harder look-alike test: every way of comparing beside the close-vote answer, one row per outcome."""
    out = []
    for votes, g in t.groupby("votes", sort=False):
        ways = [w for w in g["what"].unique()]
        cell = {(r.outcome, r.what): plain(r) for r in g.itertuples()}
        out += [f"{votes[0].upper() + votes[1:]}:", "", table([[o, *[cell[o, w] for w in ways]] for o in g["outcome"].unique()], ["Outcome", *[w[0].upper() + w[1:] for w in ways]]), ""]
    d = t[t["votes"].eq("every state") & t["what"].eq("twins that voted no, votes within 5 points")]
    gap = lambda r, tag: f"{num(getattr(r, tag), digits=1)} ({num(getattr(r, tag + '_lo'), digits=1)} to {num(getattr(r, tag + '_hi'), digits=1)})"
    return out + ["The rows that decide, twins against close votes. The fair gap allows for losers that get money from another vote; the truth lies between the two.", "",
                  table([[r.outcome, gap(r, "gap"), gap(r, "fair_gap"), num(r.could_see, digits=1).strip("+"), r.words] for r in d.itertuples()],
                        ["Outcome", "Gap", "Fair gap", "Gap it could see", "In words: the look-alike answer is"]), ""]


def bond_tests(t) -> list[str]:
    """The five tests for the school bond figures, and what the votes without accounts do to them."""
    figure, some = t["check"].str.startswith("the figure itself"), t["check"].str.contains(", votes of ")
    on = lambda name, check: next(t[t["figure"].eq(name) & check].itertuples())
    years = t.loc[some, "check"].iloc[0].split(", ")[1]
    names = t["figure"].unique()
    first = on(names[0], some & ~figure)
    return [LATER + " The plan's list of main numbers left these figures out, so they faced the five tests only now.", "",
            *[f"- {n[0].upper() + n[1:]}: {credible(t[t['figure'].eq(n) & ~figure & ~some])}" for n in names], "",
            table([[r.figure[0].upper() + r.figure[1:], r.check, f"{r.p:.3f}", r.verdict] for r in t[~figure & ~some].itertuples()], ["School bonds", "Test", "p", "Verdict"]), "",
            f"By our rule a failed test makes a number \"not credible\". We keep the building figure, because the test on missing data fails for a plain reason: there are no accounts for the "
            f"oldest votes and none yet for the newest, and winners and losers are not spread evenly over those years. Of the {years}, {first.share_with_data:.1%} have the accounts of year 1, "
            f"and there the test passes (p = {first.p:.2f}). The figures hardly change:", "",
            table([[n[0].upper() + n[1:], plain(on(n, figure & ~some)), plain(on(n, figure & some))] for n in names], ["In percent of the budget", "All votes", years[0].upper() + years[1:]]), ""]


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
    more, amounts, checks, shares, same = read("per_lasting_yes"), read("after_a_loss_adjusted"), read("checks"), read("share_needed"), read("same_places")
    schools, added, bonds = read("look_alike_schools"), read("added"), read("school_tests")
    extra = lambda topic: added[added["topic"].str.startswith(topic)]
    fact = lambda sample: added.loc[added["sample"].str.startswith(sample), "est"].iloc[0]
    prim = p[p["what"].str.startswith("PRIMARY")].set_index("spec")
    main_row, near_row = prim.loc["adjusted for prior trend"], prim[prim.index.str.contains("neighb")].iloc[0]
    inside = lambda r: f"{r.eff_left + r.eff_right:,.0f}" if r.eff_left == r.eff_left else ""
    out = ["# Results", "", "*Written by `python -m closecalls.report` from the tables in `data/results/" + folder.name + "`. The rules and the words were fixed "
           "in [`deviations.md`](deviations.md) before any result was seen. What was added later says so. An effect is the jump at the line between places that "
           "narrowly said yes and places that narrowly said no; intervals are 95%. The intervals allow for a bend in the trend near the line, so an estimate is not always in the "
           "middle of its interval. All tables, also those not shown here, are in `data/results/" + folder.name + "`.*", "", "## The one primary number", "", primary_words(main_row, near_row), "", *([] if a.blind else later_words()),
           f"The sample is {f['new_money']:,} votes on new or increased taxes and bonds in {f['governments']:,} governments of {f['states']} states; "
           f"{f['within_5']:,} of them ended within 5 points of the line. The primary number uses the {fact('votes'):,.0f} votes with home values that lie within {fact('points'):.0f} points of the "
           f"line, {fact('of them within 5'):,.0f} of them within 5. They come from {fact('states'):.0f} states, and closer votes count more. In the middle one, {fact('ballots'):.0f} people voting the other way would have changed the result.", "",
           table([[r.what.replace("PRIMARY: home", "**Home"), r.spec, num(r.est, r.y), interval(r, r.y), f"{r.p:.3f}", inside(r)] for r in p.itertuples()],
                 ["Outcome", "Version", "Effect", "95% interval", "p", "Votes used"]).replace("**Home values, 3 years", "**Home values, 3 years**"), "",
           f"These are effects of winning this vote. Many losers win a later one, so a win adds only {more['divided_by'].iloc[1]:.2f} measures won within three years. Per extra measure won, the effect on "
           f"home values after three years is {num(more['est'].iloc[1], 'hv')} ({interval(more.iloc[1], 'hv')}). With the divisor that the plan names it is {num(more['est'].iloc[2], 'hv')} ({interval(more.iloc[2], 'hv')}).", "",
           f"Permits are homes per 1,000 people and year. The usual level is about {fact('usual level'):.0f}. The Census Bureau spreads what a census finds over the ten years before it. In a reviewer's "
           "simulations this hid 17 to 39% of a real effect on population, so the true range is wider than the interval.", "", "On other home-value data and samples:", "",
           table([[r.index_, num(r.est, r.y), interval(r, r.y), inside(r)] for r in value.rename(columns={"index": "index_"}).itertuples()], ["Home values, 3 years", "Effect", "95% interval", "Votes used"]), "",
           LATER + " Smaller samples, and the vote lists whose websites turn away AI training crawlers (see [`conduct.md`](conduct.md)). In percent.", "",
           added_table(added[added["topic"].eq("Home values, 3 years")], "Home values, 3 years"), "",
           "With what other places of the same kind in the county did held constant:", "",
           added_table(extra("Home values, 3 years, neigh"), "Home values, 3 years, neighbors held constant"), ""]
    out += ["## Can the headline numbers be believed?", "", "Five tests each. A p-value under 0.01 makes a number \"not credible\"; 0.01 to 0.05 is a warning.", "",
            *[f"- {name}: {credible(g)}" for name, g in cred.groupby("headline", sort=False)], "",
            table([[r.headline, r.check, "" if r.p != r.p else f"{r.p:.3f}", r.verdict] for r in cred.itertuples()], ["Number", "Test", "p", "Verdict"]), "",
            "**A sixth test, from the plan.** \"If a yes does not visibly change the budget, no later effect can be attributed to it\", and an estimate without such a first stage is not credible. New homes "
            "and population come only from cities, towns and counties. Their accounts show no clear change after a yes (next section). So by the plan **the numbers on new homes and "
            "population are not credible as effects of a yes**, whatever the five tests say. We had left this rule out of the five tests and noticed it only after the results were visible.", "",
            "All checks for the five numbers. Fake thresholds: the same comparison at a line that decides nothing. Density: is there a jump in the number of votes at the line?", "",
            *every_check(checks)]
    out += ["Two more comparisons. By the share of yes votes that a measure needs:", "",
            table([[r.sample, r.rule, num(r.est, r.y), interval(r, r.y)] for r in shares[shares["y"].eq("hv_3")].itertuples()], ["Votes", "Share needed", "Home values, 3 years", "95% interval"]), "",
            "And the three outcomes on the same votes, those that have all of them:", "",
            table([[r.what, num(r.est, r.y), interval(r, r.y), inside(r)] for r in same.itertuples()], ["Outcome", "Effect", "95% interval", "Votes used"]), ""]
    out += ["## What a yes did to the budget", "", "In percent of the government's yearly spending before the vote.", "",
            table([[r.who, r.measure, r.outcome.replace(" (log)", ""), num(r.est, r.y), interval(r, r.y), inside(r)] for r in first[first["est"].notna()].itertuples()], ["Governments", "Votes", "Outcome", "Effect", "95% interval", "Votes used"]), "",
            "After narrowly passed bonds of cities, towns and counties, local taxes and building go *down*. That makes no sense as an effect of a yes. We do not trust these accounts and draw "
            "no conclusion about these budgets.", "",
            LATER + " Leaving out any one state or period leaves most of the figure for taxes. The votes of 2003 to 2009 are behind the one for building: without them nothing is left. In percent of the "
            "budget.", "",
            *[x for topic in extra("Bonds of cities")["topic"].unique() for x in (added_table(extra(topic), topic.split(": ")[1].capitalize() + ", bonds of cities, towns and counties"), "")],
            "And without school bonds, which hold 39% of the weight in the primary number, the accounts show no clear change:", "", added_table(extra("Budgets"), "Everything but school bonds"), ""]
    years = by_year[by_year["who"].eq("School districts") & by_year["measure"].eq("bonds")]
    pick = lambda o, k: next(f"{num(r.est, r.y)} ({interval(r, r.y)})" for r in years[years["outcome"].eq(o) & years["at"].eq(k)].itertuples())
    out += ["School bonds year by year. Year 0 is the budget year of the vote; the years before it should show nothing.", "",
            table([[o, *[pick(o, k) for k in sorted(years["at"].unique())]] for o in years["outcome"].unique()], ["Outcome", *[f"Year {k}".replace("-", "−") for k in sorted(years["at"].unique())]]), "",
            LATER + f" All figures above are in percent of the whole budget. Local taxes pay for a third of it, so for a taxpayer the change is larger. Added up over years 0 to 6, the winners "
            f"spend {plain(next(extra('School bonds: building').itertuples()), 0).replace('+', '')} percent of a year's budget more on buildings.", "",
            table([[y, *[plain(next(extra(f"School {k}: local taxes").query("sample == @y").itertuples())) for k in ("bonds", "taxes")]] for y in extra("School bonds: local taxes")["sample"]],
                  ["Local taxes, in percent of the district's own local taxes", "After a bond", "After a tax"]), "", *bond_tests(bonds)]
    d = dollars[dollars["what"].str.startswith("dollars")]
    out += ["## Dollars of home value per dollar of bonds", "", "Zero: buyers think the projects are worth their taxes and no more. Money that was burned would show as −0.4 to −0.6. "
            "The row for all bonds that uses the size of each decides; it speaks mostly for large bonds. \"Cannot tell\" is no sign of waste.", "",
            table([[r.bonds, r.what.replace("dollars per dollar, ", ""), num(r.est, digits=2), interval(r, digits=2), r.reading] for r in d.itertuples()], ["Bonds", "Version", "Dollars", "95% interval", "In words"]), ""]
    e = atlas[atlas["role"].eq("effect")]
    second = atlas[atlas["role"].eq("second version")].set_index(["purpose", "outcome"])["est"]
    out += ["## By purpose", "", "The secondary family. q is the false-discovery rate over all lines.", "",
            table([[PURPOSE[r.purpose].strip("*"), r.outcome, num(r.est, r.y), interval(r, r.y), num(second.get((r.purpose, r.outcome), np.nan), r.y), "" if r.q != r.q else f"{r.q:.2f}", r.reading]
                   for r in e.itertuples()], ["Purpose", "Outcome", "Effect", "95% interval", "Second version", "q", "In words"]), ""]
    lost, wins = tries[~tries["passed"]].set_index("places"), jump[jump["outcome"].eq("wins_3y")].set_index("sample")["est"]
    pc = lambda x: f"{np.floor(100 * x + 0.5):.0f}%"            # a half rounds up, as on the page
    out += ["## After a narrow no", "", f"Of the {lost.loc['all', 'n']:,} votes lost by less than 2 points, {pc(lost.loc['all', 'asked_again'])} were followed within three years by another question "
            f"about new money for the same purpose, and {pc(lost.loc['all', 'won_later'])} by a win: {pc(lost.loc['school districts', 'won_later'])} in school districts, "
            f"{pc(lost.loc['cities, towns and counties', 'won_later'])} in cities, towns and counties. For a school district, every new school tax or bond counts as the same purpose. Some later "
            "votes are missing from our lists or are filed as renewals, which makes these shares too low. Some that we count as new may be renewals, which makes the shares too high.", "",
            f"Winning a vote rather than losing it adds {wins['all']:.2f} measures won within three years. The table below describes what places do after they lose by less than 5 points. "
            "One case is one day on which a place lost. The next try is the next question about new money for the same purpose. "
            "Of the same kind means a bond after a bond or a tax after a tax.", ""]
    names = loss["places"].drop_duplicates().tolist()
    cell = loss.assign(text=[pc(r.value) if r.unit == "share" else f"{r.value:.1f} {r.unit}" for r in loss.itertuples()]).pivot(index="what", columns="places", values=["text", "n"])
    count = "share that ask again within 3 years"
    out += [table([["cases", *[f"{cell['n'].loc[count, k]:,.0f}" for k in names]],
                   *[[what, *["" if cell["text"].loc[what, k] != cell["text"].loc[what, k] else cell["text"].loc[what, k] + (f" ({cell['n'].loc[what, k]:,.0f})" if "that win" in what and "3 years" not in what else "") for k in names]]
                     for what in loss["what"].drop_duplicates()]], ["", *[k[0].upper() + k[1:] for k in names]]), "", "In brackets: the number of next tries behind a share.", "",
            "Added after the results were visible: does another amount go with a better chance? Difference in the share of next tries that win, in points, against asking for the same amount again. "
            "\"Similar\" holds constant how close the first vote was, the months in between, the state, the kind of place and tax, and the period.", "",
            table([[r.kind, r.request, r.comparison, num(100 * r.difference, digits=0), interval(pd.Series(dict(lo=100 * r.lo, hi=100 * r.hi)), digits=0), f"{r.n:,}"] for r in amounts.itertuples()],
                  ["Votes on", "New request", "Comparison", "Difference", "95% interval", "Next tries"]), ""]
    out += ["## Against two published studies", "", "In percent of home values. The first study compares narrow winners with all narrow losers, as we do. The second leaves out "
            "every loser that passes a bond in the next ten years, so its figures are not like for like. With a method that keeps those losers its authors find a smaller gain, and every "
            "yearly interval holds zero (their Figure A16). These notes were added after the results were visible.", "",
            table([[r.study, r.when, num(r.published, digits=1), num(r.est, digits=1), interval(r, digits=1), "not like for like" if r.study.startswith("Biasi") else f"{r.p_gap:.2f}"] for r in bench.itertuples()],
                  ["Study", "When", "Published", "Here", "95% interval", "p of the gap"]), "",
            "The figure for years 1 to 6 is our average of the first study's six yearly figures. The second study gives 2.4 and 7.1 points of an index that is 100 in 1989 and averages 169. We turn "
            "them into percent of current value; the authors write 7%. Our California votes start in 1995, the first study's in 1987. Our votes come from 13 of the second study's 29 states. 63 of them lie outside its states or years; without them the figure for years 5 to 8 is the same.", ""]
    if (folder / "published_recipe.csv").exists():
        t = read("published_recipe")
        cell = lambda name, when: next((f"{num(r.est, digits=1)}" + (f" ({interval(r, digits=1)})" if r.lo == r.lo else "") for r in t[t["recipe"].eq(name) & t["when"].eq(when)].itertuples()), "")
        out += ["Added after the results were visible: the second study's method on our votes. First parts of it, changed one step at a time, then its full equation, which also has terms for every other "
                "bond vote of the same district. Percent, unless index points are named.", "",
                "The full equation finds the published gain on our votes too, but all of it hangs on Los Angeles. The method counts pupils, so this one district holds a tenth of the weight. It passed four bonds from "
                "2002 to 2008, none of them close, and its home prices rose 40% from 2002 to 2010, against about 14% in the other districts of California. Without it the gain is gone. The intervals with Los Angeles in are "
                "too narrow: when a reviewer swapped the price histories of similar districts, so that there was nothing to find, 44 of 54 results looked significant with Los Angeles in and 3 of 60 without. "
                "The authors write that their own estimates also hold without weights; on our votes the gain does not. "
                "We have not tested this on the study's own data.", "",
                table([[name, *[cell(name, when) for when in t["when"].unique()]] for name in t["recipe"].unique()], ["Recipe", *[w.capitalize() for w in t["when"].unique()]]), ""]
    gap = lambda r, tag: "" if getattr(r, tag) != getattr(r, tag) else f"{num(getattr(r, tag), 'hv')} ({num(getattr(r, tag + '_lo'), 'hv')} to {num(getattr(r, tag + '_hi'), 'hv')})"
    out += ["## Can look-alike towns replace close votes?", "",
            "The same question answered without vote counts. The gap is the method's answer less the close-vote answer on the same votes. The fair gap allows for the "
            "money that losing towns get from other votes. Two rows decide: on home values with basic matching, the twins who voted no (every place) and the twins who "
            "had not asked (yes-towns).", "",
            table([[r.outcome, r.what, r.towns, num(r.est, "hv"), interval(r, "hv") if r.lo == r.lo else "", interval(r_early(r), "hv") if r.lo_early == r.lo_early else "",
                    gap(r, "gap"), gap(r, "fair_gap"), "" if r.verdict != r.verdict else r.verdict, "" if r.n_matched != r.n_matched else f"{r.n_matched:,.0f}"] for r in method.itertuples()],
                  ["Outcome", "Method", "Votes", "Answer", "95% interval", "Its own test before the vote", "Gap", "Fair gap", "In words", "Votes used"]), "",
            "The rows without matching on the votes that matching can use, and all gaps of rows without matching, were added after the results were visible. For home values the comparison without any "
            "matching comes as close as the one with matching, so this test cannot tell a careful method from a careless one.", "",
            "### A harder test: what a school bond does", "",
            LATER + " Exploratory. Home values were an easy test, because the right answer is near zero. Here the right answer is large for some outcomes and near zero for others. "
            "The rules stand in `src/closecalls/look_alike_schools.py` and were committed before the first run on real votes, but after a reviewer had looked at similar outcomes. "
            "In percent of the budget; pupils in percent.", "", *school_test(schools)]
    after = explore[~explore["when"].eq("before the vote") & explore["p"].notna()]
    out += ["## Exploratory", "", f"Leads at most, never findings. Of the {len(after)} lines about the years after the vote, {(after['p'] < 0.05).sum()} have p < 0.05; "
            f"luck alone would give about {0.05 * len(after):.0f}.", "",
            table([[r.question, r.outcome, r.when, num(r.est, digits=2), interval(r, digits=2), f"{r.p:.3f}" if r.p == r.p else "", num(r.smallest_detectable, digits=1).strip("+"),
                    num(r.usual, digits=1).strip("+")] for r in explore[explore["est"].notna()].itertuples()],
                  ["Question", "Outcome", "When", "Effect", "95% interval", "p", "Smallest effect it could see", "Usual level"]), ""]
    out += ["## Whose votes these are", "", "Share of the weight inside the primary estimate.", "",
            table([[GROUPS[r.by], STATES.get(r.group) or GROUPS.get(r.group) or r.group.replace("_", " "), f"{100 * r.share:.0f}%", f"{r.votes:,.0f}"] for r in places[places["share"] >= 0.01].itertuples()], ["By", "Group", "Share", "Votes"]), ""]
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
