"""Write docs/extra_sources.md from the tables in data/results/extra. The words for the numbers that decide were fixed before any result was seen.
What was added after it, when two numbers had come out against what we expected, was fixed in docs/extra_sources_plan.md before it was computed.

    python -m closecalls.extra.report             from data/results/extra/real
    python -m closecalls.extra.report --blind     from the scrambled results, printed only, to test it (tables that no scrambling touches come from the real folder)
"""
from __future__ import annotations

import argparse
import re

import numpy as np
import pandas as pd
from scipy.stats import binom, binomtest

from ..analysis import RESULTS
from ..geo import ROOT, load_govs
from ..power_note import table
from ..report import clear, credible, interval, num
from .around import NAMES as AROUND, ONE_WINDOW, OWN_WINDOW
from .fair import TRAITS
from .fresh import GAP, OLD_TOO, RARE, UNLIKELY
from .later import ALCOHOL, PUBLISHED
from .police import STATES
from .side import BEFORE
from .sources import NAMES

PLACES = {"school_district": "school districts", "municipality": "cities, towns and villages", "county": "counties", "township": "townships"}
NEAR_ENOUGH = 0.012                                 # what the study can see: its own bar for "agrees" (docs/deviations.md)
COUNT = ["none", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"]
STATE = {code: name.title() for name, code in reversed(STATES.items())}   # the first name of each code wins; two later ones are misprints of the FBI
REGIONS = {"East North Central": "Illinois and Indiana", "West North Central": "Iowa, Missouri, Nebraska, Kansas and South Dakota"}   # the states of these regions that hold fresh votes
FRESH, OLD = "fresh votes", "the study's votes"
TESTS = {"no pile-up at the line": "near the line there are a few more wins than losses", "fake thresholds": "it also jumps at made-up lines, where nothing was decided",
         "chance of having data": "wins and losses differ in whether the number is known", "nothing before the vote": "the same number moved before the vote", "same kind of places on both sides": "winners and losers were different kinds of places before the vote"}
HEADS = {"new taxes and bonds, large enough, that pass the fairness screen": "New taxes and bonds, large enough, from lists that do not seem to lack defeats"}
LONG: list[tuple[str, str]] = []                    # long tables, printed at the end of the report
CUTS = {"source": "List", "state": "State", "gov_type": "Kind of place", "kind": "Kind of measure", "label": "New or renewed"}


def aside(title: str, long_table: str) -> str:
    """Puts a long table at the end of the report and gives back a link to it."""
    if title not in [name for name, _ in LONG]:
        LONG.append((title, long_table))
    return f"[{title}](#{re.sub(r'[^a-z0-9 -]', '', title.lower()).replace(' ', '-')})"


def percent(r, y="hv") -> str:
    return f"{num(r.est, y)} ({interval(r, y)})"


def missing(r) -> bool:
    return any(x != x for x in (r.est, r.lo, r.hi))


def agree_words(fresh, study, gap, failed: list[str] = ()) -> str:
    """The sentence that the plan's deciding number earns. "Agree" needs a gap known well enough; a failed test takes the weight off either word."""
    if missing(fresh) or missing(study) or missing(gap):
        raise ValueError("no number for the fresh votes, the study or the gap: nothing can be said")
    words = "disagree with the study" if clear(gap) else "agree with the study" if max(-gap.lo, gap.hi) <= NEAR_ENOUGH else "do not contradict the study, but they are too few to confirm it"
    head = f"**The fresh votes fail {COUNT[len(failed)]} of the study's own tests ({', '.join(failed)}), so they decide nothing.** Taken as they are, they {words}." if failed else f"**The fresh votes {words}.**"
    end = "leaves out zero." if clear(gap) else f"holds zero. A true gap of {num(gap.smallest_detectable, 'hv').lstrip('+')} would have been noticed four times in five, a smaller one less often."
    return (f"{head} In {fresh.eff_left + fresh.eff_right:,.0f} close votes that played no part in the study, home values three years later were {num(abs(fresh.est), 'hv').lstrip('+')} {'lower' if fresh.est < 0 else 'higher'} where a new tax or bond had "
            f"narrowly won than where it had narrowly lost ({interval(fresh, 'hv')}). In the study's own votes the difference is {percent(study)}. The gap between the two is {percent(gap)}, and its interval {end}")


def change_words(what: str, r, unit: str, y: str = "") -> str:
    if missing(r):
        return f"{what}: too few votes to say."
    said = f"{num(r.est, y, 2 if not y else None)}{unit} (95% interval {interval(r, y, 2 if not y else None)})"
    return f"{what}: {'higher' if clear(r) > 0 else 'lower' if clear(r) < 0 else 'no clear change'}, {said}."


def also_before(r, before) -> str:
    """A change after the vote says little if the same number had moved before it."""
    return " But the same number before the vote is not zero either, so this says little." if not missing(r) and clear(r) and not missing(before) and clear(before) else ""


def judged(t):
    t = t[t["verdict"].ne("not judged") & t["verdict"].notna() & t["verdict"].ne("")]
    if t.empty:
        raise ValueError("the five tests are missing")
    return t


def said(g) -> str:
    """The verdict of the five tests, with what a test that warns or fails has found."""
    return re.sub(r"(\*\*not credible\*\*|with a warning) \(([^)]*)\)", lambda m: f"{m[1]} ({'; '.join(TESTS[x] for x in m[2].split(', '))})", credible(g))


def verdicts(t, by: str = "headline") -> list[str]:
    return [f"- {name}: {said(g)}" for name, g in judged(t).groupby(by, sort=False)]


def county(code: str) -> str:
    g = load_govs()
    g = g[g["kind"].eq("county") & g["county_fips"].eq(str(code).zfill(5))]
    return re.sub(r"^County Of (.*)$", r"\1 County", g["name"].iloc[0].title()) if len(g) else f"county {code}"


def what_we_make_of_it(read) -> list[str]:
    """Said right after the disagreement. What comes here was fixed in the plan ("With and without the errors, and where the number sits"), before our own code had computed it."""
    line, errors, lot, more = read("closer_line").set_index(["sample", "check", "detail"]), read("closer_errors").set_index("detail"), read("why_lot").iloc[0], read("why_more")
    near, far = (line.loc[("fresh votes", "plain difference", x)] for x in ("within one point", "from one to five points"))
    without, homes = line.loc[("fresh votes", "without the nearest votes", "1.0")], read("around_homes")
    less = homes[homes["index"].eq(AROUND["main"]) & homes["sample"].eq(FRESH) & homes["what"].eq(LESS) & homes["when"].eq(AFTER) & homes["window"].eq(ONE_WINDOW)].iloc[0]
    nine, other = more[more["detail"].eq("fresh votes, the study's window")].iloc[0], more[more["check"].eq("other yardstick")].iloc[0]
    if not (without["lo"] < -0.01 and less["lo"] < -0.02 and max(clear(without), clear(less)) == 0 and clear(nine) == clear(other) == clear(near) == -1 and max(abs(nine["est"]), abs(other["est"])) < abs(lot["number"]) / 2):
        raise ValueError("the words on a small fall do not fit these numbers any more")
    votes = lambda r: f"{r['eff_left'] + r['eff_right']:,.0f}"
    flawed, unsettled = errors.loc["without the votes in which something is wrong"], errors.loc["also without those in which something is open"]
    gaps = errors[["gap_lo", "gap_hi"]].prod(axis=1).gt(0)
    return ["But we do not read this as an effect of the votes, for two reasons. We looked for both only after the number was known:", "",
            f"- *The difference sits in the very closest votes.* Within one point of the line ({votes(near)} votes) winners did {num(abs(near['est']), 'hv').lstrip('+')} {'worse' if near['est'] < 0 else 'better'} than losers ({interval(near, 'hv')}). "
            f"From one to five points ({votes(far)} votes) the difference is {percent(far)}. A tax that lowers prices should lower them however close the vote was. [More](#where-does-the-gap-sit).",
            f"- *Homes next door.* {next_door(read('around_homes'))[0]} [More](#did-homes-next-door-fall-too).", "",
            f"By these checks a fall of 3 percent hardly fits. A small one, of 1 or 2 percent, is not ruled out. Without the votes within one point the number lies between {num(without['lo'], 'hv')} and {num(without['hi'], 'hv')}, and against the rest of its county between {num(less['lo'], 'hv')} and {num(less['hi'], 'hv')}. "
            f"And two other fair ways to compute it still give a fall, though less than half as large: {percent(nine)} with the {nine['h']:.0f} points that the study uses, and {percent(other)} measured against the county's other places of the same kind. "
            "So trust the study's \"no clear effect\" on home values less than its own interval suggests, until new votes are in.", "",
            f"What it is instead we cannot say. The errors found in the votes explain at most a part of it: without the {flawed['left_out']:.0f} votes in which something is wrong the number is {percent(flawed)}, and without {unsettled['left_out'] - flawed['left_out']:.0f} more that could not be settled {percent(unsettled)}. "
            + ("The gap to the study leaves out zero each time" if gaps.all() else "The gap to the study then holds zero") + " ([more](#with-and-without-the-errors)). "
            + ("A part may come from where and when winners and losers happened to vote: among votes of the same state and year there is no clear difference ([more](#is-it-the-kind-of-vote)). " if read("closer_alike_lot")["as_far_from_zero"].iloc[0] > 0.05 else "") +
            f"And plain chance seldom gives such a number: if the votes did nothing at all, one this far from zero would come up about {often(lot)}. (That is not the chance that the votes did nothing.) [What would settle it](#what-would-settle-it).", ""]


def often(lot) -> str:
    """How often winners drawn by lot give a number as far from zero as the real one, in words."""
    hits = drawn(lot)
    return f"less than once in {lot['draws']:,.0f} tries" if not hits else f"once in {lot['draws'] / hits:,.0f} tries"


def drawn(lot) -> int:
    return round(lot["as_far_from_zero"] * (lot["draws"] + 1)) - 1                      # the real number itself was counted as one more draw


def last_words(read) -> tuple[str, list[str]]:
    """(what the last votes add to the sentence at the top, their own part). The words were fixed in the plan ("The last votes") before any of them was read."""
    n, count, tests, lot, few = (read(f"last_{x}") for x in ("numbers", "count", "tests", "lot", "few_votes"))
    by_chance = lot["as_far_from_zero"].iloc[0]
    row = lambda sample, spec="home values, 3 years": next(n[n["sample"].eq(sample) & n["spec"].eq(spec)].itertuples())
    alone, gap, both, both_gap, every = (row(x) for x in ("last", "gap: last less study", "fresh and last", "gap: fresh and last less study", "all three"))
    c = count.set_index("source")
    c = c.sort_values([c.columns[-1], c.columns[-2]], ascending=False)
    lines = [[NAMES[s], *[f"{x:,}" for x in r]] for s, r in zip(c.index, c.to_numpy())] + [["**All**", *[f"**{x:,}**" for x in c.sum()]]]
    ours = c.sum()
    rare = by_chance <= 0.05
    say = lambda r: "too few votes to say" if missing(r) else percent(r)
    lone = (f"Alone these votes say {percent(alone)}, {'below' if alone.hi < 0 else 'above'} zero. They are few, so this decides nothing." if clear(alone) and rare else
            f"Alone these votes are too few to say: {percent(alone)}. They could only have seen a change of about {num(alone.smallest_detectable, 'hv').lstrip('+')}.")
    lone += (f" When a coin picks the winners, {100 * by_chance:.1f} of 100 draws give a number this far from zero" + (", so the interval says too much here." if clear(alone) and not rare else
             f", and {100 * lot['interval_as_far_from_zero'].iloc[0]:.1f} of 100 one this far when its interval counts too."))
    if missing(alone):
        lone = "Alone these votes are too few to say: on one side of the line too few of them lie close to it, so our program gives no number."
    top = "" if clear(both_gap) else f" With [the last votes](#the-last-votes), which were read after this result was known, the two sets no longer clearly disagree: the gap is then {percent(both_gap)}."
    text = ["### The last votes", "",
            f"After these results were known, we found open archives, most of them of counties, that nobody had read ([plan](extra_sources_plan.md), \"The last votes\"). They gave {ours.iloc[0]:,} questions. {ours.iloc[-2]:,} are new taxes and bonds that no other list has, and {ours.iloc[-1]:,} of these came within five points. "
            "As in the study, a question that does not say whether the tax is new counts as new. "
            "They are kept apart from the fresh votes, and the numbers above stay as they are.", "",
            table([["The last votes alone", say(alone), say(row("last", "home values, 3 years before (should be zero)")), say(gap)],
                   ["The fresh votes alone, as above", percent(row("fresh")), percent(row("fresh", "home values, 3 years before (should be zero)")), percent(next(read("fresh_numbers").query("what == 'all new taxes and bonds' and sample == @GAP and spec == 'home values, 3 years'").itertuples()))],
                   ["The fresh and the last votes together", percent(both), percent(row("fresh and last", "home values, 3 years before (should be zero)")), percent(both_gap)],
                   ["The study, the fresh and the last votes together", percent(every), percent(row("all three", "home values, 3 years before (should be zero)")), ""]],
                  ["Votes", "Home values, 3 years", "3 years before (should be zero)", "Less the study"]), "",
            f"{lone} " + ("With them the fresh votes still disagree with the study." if clear(both_gap) else "With them the gap between the fresh votes and the study's holds zero, so the two sets no longer clearly disagree.")
            + f" The five tests of the study, on the last votes: {'; '.join(said(g) for _, g in judged(tests).groupby('headline', sort=False))}. With so few votes such a test can fail by chance, so they decide nothing here.", "",
            *on_few_votes(row("gap: last less fresh"), few), "",
            table(lines, ["List", *[HEADS.get(x, x[0].upper() + x[1:]) for x in c.columns]]), "", *left_out(read("last_records"))]
    return top, text


def on_few_votes(gap, few) -> list[str]:
    """What readers computed when the numbers of the last votes were known: how much these hang on a few votes."""
    r = {(x.sample, x.detail): x for x in few.itertuples()}
    flawed, open_too = (r["fresh and last", k] for k in ("without the votes in which something is wrong", "also without those in which something is open"))
    one, wide = r["last", "without the vote that moves the number most"], r["fresh and last", "with the window of the study"]
    to_study = lambda x: f"{num(x.gap_est, 'hv')} ({num(x.gap_lo, 'hv')} to {num(x.gap_hi, 'hv')})"
    holds = lambda x: x.gap_lo < 0 < x.gap_hi
    points = lambda x: num(x, "hv").rstrip("%")
    return ["**How much hangs on a few votes.** Nobody had planned these checks. Readers computed them when the numbers were known ([plan](extra_sources_plan.md), \"Four checks that nobody had planned\").", "",
            f"- *The later votes among themselves.* The last votes lie {points(abs(gap.est)).lstrip('+')} points {'above' if gap.est > 0 else 'below'} the fresh ones ({points(gap.lo)} to {points(gap.hi)}). "
            + ("So the two sets of later votes do not agree with each other." if clear(gap) else "The interval holds zero, so the two may agree."),
            f"- *Without the known mistakes.* Without the {flawed.left_out:.0f} votes in which a reader found something wrong, the fresh and the last votes together say {percent(flawed)}, and their gap to the study is {to_study(flawed)}. "
            f"Also without the {open_too.left_out - flawed.left_out:.0f} open ones it is {percent(open_too)}, with a gap of {to_study(open_too)}. "
            + ("Both gaps hold zero. So that the later votes still disagree with the study hangs on a few votes." if holds(flawed) and holds(open_too) else "" if not holds(flawed) and not holds(open_too) else
               "One of the two gaps holds zero. So that the later votes still disagree with the study hangs on a few votes.")
            + " The mistakes were looked for among the votes that pull most, so leaving them out brings the number nearer to zero almost by itself.",
            f"- *The study's window.* With the votes within {wide.h:.1f} points of the line, as in the study, the fresh and the last votes together say {percent(wide)}.",
            f"- *One vote.* Without {one.place}, {STATE[one.state]}, {pd.Timestamp(one.date):%B %Y}, the last votes alone say {percent(one)}. No other vote moves their number as much. Nobody has checked for these votes whether the home values fit the place, as was done for 60 of the fresh ones."]


def left_out(records) -> list[str]:
    """Lists and counties that the first rule of the plan set aside."""
    r = records[records["verdict"].str.startswith("set aside")]
    if r.empty:
        none = records[records["lost"].eq(0) & records["record"].ne("whole list")]
        without = (f"{len(none)} of the {records['record'].ne('whole list').sum()} counties in them show no defeat, but with {none['measures'].min():.0f} to {none['measures'].max():.0f} questions each that is too few to tell. " if len(none) else "")
        return [f"By our rule no list and no county had to be left out for lack of defeats. {without}The short list from Minnesota is known to lack some ([card](data/extra_last_minnesota.md)).", ""]
    name = lambda x: f"{NAMES.get(x.source, x.source)}{'' if x.record == 'whole list' else f', {county(x.record)}'}"
    few, uneven = (list(r[r["verdict"].str.contains(w)].itertuples()) for w in ("hardly any defeats", "too unevenly"))
    out = "Left out because the record seems to lack defeats: " + "; ".join(f"{name(x)} ({x.lost:.0f} defeat{'' if x.lost == 1 else 's'} in {x.measures:,.0f} questions)" for x in few) + ". " if few else ""
    out += "Left out because close votes went one way too often: " + "; ".join(f"{name(x)} ({x.close_passed:.0f} of {x.close_days:.0f} won)" for x in uneven) + ". " if uneven else ""
    return [out + f"By chance alone the rule would set aside about {COUNT[round(set_aside_by_chance(records))]} of the {len(records)} lists and counties.", ""]


def set_aside_by_chance(records) -> float:
    """How many of them the rule would set aside if all were complete."""
    total = 0.0
    for x in records.itertuples():
        lost, won = np.arange(x.measures + 1), np.arange(x.close_days + 1)
        few = binom.pmf(lost, x.measures, x.usual)[(lost < RARE * x.usual * x.measures) & (binom.cdf(lost, x.measures, x.usual) < UNLIKELY)].sum()
        uneven = sum(binom.pmf(k, x.close_days, x.expected) for k in won if x.close_days and binomtest(int(k), int(x.close_days), x.expected).pvalue < UNLIKELY)
        total += 1 - (1 - few) * (1 - uneven)
    return total


def building_words(fresh, gap) -> str:
    """What the fresh votes add on building after a narrowly passed school bond."""
    out = "" if missing(fresh) else " So the fresh votes too say that a yes builds" if clear(fresh) > 0 else " The fresh votes alone show no clear sign of it"
    if missing(gap) or not out:
        return out + ("." if out else "")
    return out + (f", but {'less' if gap.est < 0 else 'more'} than the study. This gap leaves out zero as well: {percent(gap, gap.y)}." if clear(gap) else f". The gap to the study holds zero: {percent(gap, gap.y)}.")


def renewal_words(fresh, gap, fresh_all, gap_all) -> str:
    """Do the numbers with and without the renewals say different things? The plan asks for it."""
    if clear(fresh) != clear(fresh_all) or clear(gap) != clear(gap_all):
        return "They do: with the renewals " + ("the fresh votes hold zero." if not clear(fresh_all) else f"the gap to the study holds zero ({percent(gap_all)})." if not clear(gap_all) else "the fresh votes leave out zero.")
    return f"They do not: here too the fresh votes lie {'below' if fresh_all.est < 0 else 'above'} zero, and the gap to the study leaves out zero, {percent(gap_all)}." + (" But the difference is smaller." if abs(fresh_all.est) < abs(fresh.est) else "")


def gap_words(gap) -> str:
    """A gap that holds zero says little if only a large one would have been found."""
    return "" if missing(gap) else f"The gap between the two sets {'leaves out' if clear(gap) else 'holds'} zero, {percent(gap, gap.y)}" + ("." if clear(gap) else f", but only one of about {100 * gap.smallest_detectable:.1f} points would have been found in 4 of 5 tries.")


def firmer(bonds) -> str:
    """Building once more for the years with nearly all accounts, and the new borrowing, which is clear."""
    f = bonds[bonds["check"].str.startswith("the figure itself")].set_index(["figure", "check"])
    late, debt = f.loc[("building and equipment, year 1", "the figure itself, votes of 1995 to 2021")], f.loc[("new borrowing, year of the vote", "the figure itself")]
    say = lambda x: f"{num(x['est'], digits=1)} percent of a year's budget ({num(x['lo'], digits=1)} to {num(x['hi'], digits=1)})"
    return (f" This rests on few votes. For the votes of 1995 to 2021 alone, the years with nearly all accounts, it is {say(late)}, which {'leaves out' if late['lo'] * late['hi'] > 0 else 'holds'} zero."
            + (f" New borrowing in the year of the vote is clear: {say(debt)}." if debt["lo"] > 0 else ""))


def cuts(parts, one) -> str:
    """The number by list, state, kind and label: each row with its own window, and all rows with the window of the main number. A state with one list only is not shown twice."""
    twice = parts.duplicated(["est", "lo", "hi", "n"]) & parts["by"].eq("state")
    parts = parts[~twice]
    named = lambda d: d[d["est"].notna()].assign(name=lambda d: [STATE[g] if by == "state" else NAMES.get(g, PLACES.get(g, g)) for by, g in zip(d["by"], d["group"])]).set_index(["by", "name"])
    a, b = named(parts), named(one)
    return table([[CUTS[by], name, percent(r), percent(b.loc[(by, name)]) if (by, name) in b.index else "", f"{r.eff_left + r.eff_right:,.0f}"] for (by, name), r in a.iterrows()],
                 ["Cut", "Votes", "Own window", f"Window of the main number, {b['h'].iloc[0]:.1f} points", "Votes used (own window)"])


def fresh_part(read) -> list[str]:
    n, count, tests, bonds, parts, loss, records = (read(f"fresh_{x}") for x in ("numbers", "count", "tests", "school_tests", "parts", "after_a_loss", "records"))
    row = lambda what, sample, spec="home values, 3 years": next(n[n["what"].eq(what) & n["sample"].eq(sample) & n["spec"].eq(spec)].itertuples())
    every, school = "all new taxes and bonds", "school bonds"
    c = count.set_index("source")
    last = c.columns[-2:]
    c = c.sort_values([last[1], last[0]], ascending=False)
    lines = [[NAMES.get(s, s), *[f"{x:,}" for x in r]] for s, r in zip(c.index, c.to_numpy())]
    lines.append(["**All**", *[f"**{x:,}**" for x in c.sum()]])
    specs = n.loc[n["sample"].ne(GAP), "spec"].unique()
    cell = lambda what, sample, spec: next((percent(r, r.y) for r in n[n["what"].eq(what) & n["sample"].eq(sample) & n["spec"].eq(spec)].itertuples()), "")
    kinds = [(w, s) for w in (every, school, OLD_TOO) for s in specs if cell(w, "study", s)]
    t = loss.set_index("places")
    say = lambda what, sample, spec="home values, 3 years": "too few votes to say" if missing(r := row(what, sample, spec)) else percent(r, r.y)
    built = "building, year 1"
    differ, built_gap = clear(row(every, GAP)), row(school, GAP, built)
    facts = [int(d.loc[d["check"].eq(TRAITS), "df"].iloc[0]) for d in (tests, bonds)]
    top, last_part = last_words(read)
    return ["## 1. Votes the study has never seen", "", agree_words(row(every, "fresh"), row(every, "study"), row(every, GAP), judged(tests).query("verdict == 'fails'")["check"].tolist()) + top, "",
            f"Old and fresh votes together: {say(every, 'together')}.", "",
            *(what_we_make_of_it(read) if differ else []),
            f"**Renewals.** Whether a question renews an old tax is not always printed. Right at the line, lost questions are called renewals more often than won ones, in the fresh lists and in the study's. We found no cause, and it may be chance. So the number is also shown with the renewals kept in, where no label matters. "
            f"Fresh votes: {say(OLD_TOO, 'fresh')}. The study: {say(OLD_TOO, 'study')}. By the plan this number deserves more trust than the main one if the two say different things. {renewal_words(*(row(w, s) for w in (every, OLD_TOO) for s in ('fresh', GAP)))} "
            "(Left out are 566 renewals from Michigan since 2020. So few of them were lost that the study's rule for lists with missing defeats sets them aside. With them a reader found −1.7%, −3.6% to −0.3%.)", "",
            f"**School bonds alone.** Fresh votes: {say(school, 'fresh')}. The study: {say(school, 'study')}. Both together: {say(school, 'together')}. {gap_words(row(school, GAP))}", "",
            f"**Building.** Spending on building in the first year after a narrowly passed school bond, in percent of a year's budget. Fresh votes: {say(school, 'fresh', built)}. The study: {say(school, 'study', built)}. "
            f"Both together: {say(school, 'together', built)}." + building_words(row(school, "fresh", built), built_gap) + firmer(bonds), "",
            f"**Where the fresh votes come from.** {len(c)} lists hold {c.iloc[:, 0].sum():,} questions. {c.iloc[:, -2].sum():,} of them are new taxes and bonds that the study does not have, and {c.iloc[:, -1].sum():,} of these ended within five points of the line. "
            + aside("The fresh votes by list", table(lines, ["List", *[HEADS.get(x, x[0].upper() + x[1:]) for x in c.columns]])) + " shows what each step leaves. Five states that the plan named have no list here: Kentucky, Mississippi, Georgia, Oklahoma and Vermont. [The table of all sources](all_sources.md) says why.", "", *left_out(records),
            table([[w, s, *[cell(w, k, s) for k in ("fresh", "study", "together", GAP)]] for w, s in kinds], ["Votes", "What", "Fresh", "Study", "Together", "Gap"]), "",
            "Home values in percent, building in percent of a year's budget." + (f" When the winners of the fresh votes were drawn by lot, their interval left out zero in {100 * read('why_lot')['interval_leaves_out_zero'].iloc[0]:.1f} of 100 draws. It should be 5." if differ else ""), "",
            "**The five tests of the study, on the fresh votes.** They ask: are there as many wins as losses right at the line? Is the number known as often for winners as for losers? Was anything different before the vote? Were winners and losers alike in many other facts? Does the number jump at made-up lines, where nothing was decided? They cannot tell an effect from chance, and with this few votes they notice only gross faults. "
            f"The one that looks at many facts about the places at once ({facts[0]} for home values, {facts[1]} for school bonds) raises too many false alarms in small samples. So wherever it raised one, the winners were drawn by lot 500 times to see how often chance does as much:", "",
            *verdicts(tests), *[x.replace("- ", "- school bonds, ", 1) for x in verdicts(bonds[~bonds["check"].str.startswith("the figure itself") & ~bonds["check"].str.contains(", votes of ")], "figure")], "",
            f"**After a narrow loss.** {t.loc['all', 'all_lost']:,.0f} fresh taxes and bonds lost by less than five points. For {t.loc['all', 'lost']:,.0f} of them the record shows the next three years (one per place and day, and only if nothing for the same purpose won that day). "
            f"{t.loc['all', 'won_within_3_years']:.0%} of these were followed by a win for the same purpose within three years ({t.loc['school districts', 'won_within_3_years']:.0%} in school districts, {t.loc['cities, towns and counties', 'won_within_3_years']:.0%} elsewhere). "
            "Some lists have gaps, so a few wins may have been missed.", "",
            "**By list, state, kind and label.** Questions that do not say whether they are new count as new, as in the study. In the first column of numbers each row chose its own window around the line. Small groups get wide windows"
            + (", and wide windows give smaller numbers here, so that column does not add up to the main number" if differ else "") + ". In the second, added after the results were known, all rows have the window of the main number. An empty cell means fewer than 30 votes on one side of the line, too few for a number. These are small samples that decide nothing; one in twenty leaves out zero by chance alone.", "",
            cuts(parts, read("closer_parts")), "",
            *(homes_part(read) if differ else []), *last_part]


WINDOWS = {"0.5 x chosen": "half the window", "0.75 x chosen": "three quarters of the window", "1 x chosen": "the window that the program chooses", "1.5 x chosen": "one and a half times the window", "2 x chosen": "twice the window"}
SAMPLES = {"no new-money vote in the three years before": "Only places without such a vote in the three years before", "with every list and year on file, whether or not it passed the fairness screen": "With the lists that seem to lack defeats"}
PARTS = {"As planned, where 80%+ of the homes measured are the government's own": "At least 80% of the homes in the index are the place's own", "As planned, where the index covers a wider area": "The index covers a wider area",
         "As planned, without votes whose window crosses Zillow's spring 2012 seam": "Without votes whose years cross a break in Zillow's index (spring 2012)", "As planned, measures known to be new": "Questions known to be new", "As planned, official results only": "Lists that name the official winner"}
YARDSTICKS = {"Zillow city only": "Zillow's city index alone", "FHFA tracts only": "The federal index (FHFA) alone", "Zillow by ZIP": "Zillow's index by ZIP code alone"}


def weakest(rows, name) -> list[tuple[str, pd.Series]]:
    """Of many runs that each leave something out, the one whose interval comes closest to zero or holds the most of the other side."""
    rows = rows[rows["est"].notna()]
    if rows.empty:
        return []
    down = rows["est"].median() < 0
    r = rows.loc[(rows["hi"] if down else -rows["lo"]).idxmax()]
    return [(name(r, len(rows)), r)]


def study_runs(c) -> list[tuple[str, pd.Series]]:
    """The study's own checks, as far as they count for the bar of the plan: no false lines, no single states, kinds or periods."""
    pick = lambda check: c[c["check"].eq(check)]
    out = [(f"Votes within {r['h']:.1f} points of the line ({WINDOWS[r['detail']]})", r) for _, r in pick("bandwidth").iterrows()]
    out += [("All votes of a county move together", r) for _, r in pick("error bars").iterrows()] + [("Without votes within 0.25 points of the line", r) for _, r in pick("doughnut").iterrows()]
    out += weakest(pick("leave one state out"), lambda r, n: f"Without one state: the weakest of {n} runs, without {STATE[r['detail']]}")
    return out + [(SAMPLES[r["detail"]], r) for _, r in pick("sample").iterrows() if r["n"] != c["n"].iloc[2] or r["detail"].startswith("no ")]


def firm(runs, lot, say) -> str:
    """Does a number clear the bar that was fixed before the checks were run?"""
    est = lot["number"]
    side = 1 if est > 0 else -1
    clears = [name for name, r in runs if clear(pd.Series(r)) == side]
    rest = [(name, r) for name, r in runs if clear(pd.Series(r)) != side]
    turned = [name for name, r in runs if r["est"] * side <= 0]
    word = "above" if side > 0 else "below"
    hits = round(lot["as_far_from_zero"] * (lot["draws"] + 1)) - 1                      # the real number itself was counted as one more draw
    far = round(lot["interval_as_far_from_zero"] * (lot["draws"] + 1)) - 1
    chance = f"When winners are drawn by lot, {hits if hits else 'none'} of {lot['draws']:,.0f} draws {'gives' if hits == 1 else 'give'} a number this far from zero, and {far if far else 'none'} {'gives' if far < 2 else 'give'} an interval this far from it."
    bar = f"The bar: {word} zero with an interval that leaves out zero in every row, and less than once in 100 draws by lot. "
    if not rest and lot["as_far_from_zero"] < 0.01:
        return bar + f"**It clears the bar.** {chance}"
    if not rest:
        return bar + f"**It clears the bar in every row, but not by lot.** {chance}"
    return bar + (f"**It does not clear the bar in every row.** In {len(clears)} of {len(runs)} rows the interval leaves out zero. It holds zero here: " + "; ".join(f"{name[0].lower() + name[1:] if not name.startswith('Zillow') else name}, {say(r)}" for name, r in rest) + ". "
                  + (f"The number itself lies {word} zero in every row. " if not turned else f"The number itself changes its sign here: {'; '.join(turned)}. ") + chance)


def run_table(heads, runs, say) -> str:
    """One row per run. Where an interval leaves out zero by so little that the printed bound would read zero, it says so."""
    just = lambda r: " (just)" if any(float(x) == 0 for x in re.findall(r"\d+\.\d+", say(r).split("(")[1])) else ""
    return table([[name, say(r), f"yes{just(r)}" if clear(pd.Series(r)) else "no", f"{r['eff_left'] + r['eff_right']:,.0f}"] for name, r in runs], [heads[0], heads[1], "Leaves out zero", "Votes used"])


def by_year(t, say, base=()) -> str:
    """One row per year; `base` are the years from which all others are measured."""
    name = lambda k: "the year of the vote" if k == 0 else f"{abs(k)} year{'s' if abs(k) > 1 else ''} {'before' if k < 0 else 'after'}"
    return table([[name(int(r["at"])), "measured from here" if r["at"] in base else say(r), "" if r["at"] in base else f"{r['eff_left'] + r['eff_right']:,.0f}"] for r in t.to_dict("records") if r["est"] == r["est"]],
                 ["When", "Effect and 95% interval", "Votes used"])


def bar_rows(read) -> list[tuple[str, pd.Series]]:
    """The ways to compute the main number of the fresh votes that count for the bar of the plan."""
    more, marks = read("why_more"), read("why_yardsticks")
    pick = lambda check: more[more["check"].eq(check)]
    window = pick("window").set_index("detail")
    runs = study_runs(read("why_checks")) + [(f"Votes within {window.loc[x, 'h']:.1f} points of the line, as in the study", window.loc[x]) for x in window.index if x.startswith("fresh votes")]
    runs += weakest(pick("without one list"), lambda r, n: f"Without one list: the weakest of {n} runs, without {NAMES.get(r['detail'], r['detail'])}")
    runs += [("Without the ten places that move it most", r) for _, r in pick("without the places that move it most").iterrows()]
    runs += [(YARDSTICKS[r["index"]], r) for _, r in marks.iterrows() if r["index"] in YARDSTICKS]
    return runs + [("The change in the county's other places taken into account", r) for _, r in pick("other yardstick").iterrows()]


def homes_part(read) -> list[str]:
    """How firm is the number of the fresh votes, and where does it come from?"""
    c, more, marks, years, mix = (read(f"why_{x}") for x in ("checks", "more", "yardsticks", "years", "same_mix"))
    lot, line, alike = read("why_lot").iloc[0], read("closer_line").set_index(["sample", "check", "detail"]), read("closer_alike").set_index(["check", "sample"])
    say = lambda r: f"{num(r['est'], 'hv')} ({num(r['lo'], 'hv')} to {num(r['hi'], 'hv')})"
    pick = lambda check: more[more["check"].eq(check)]
    window, runs = pick("window").set_index("detail"), bar_rows(read)
    study = window.loc[next(x for x in window.index if x.startswith("the study"))]
    wide, narrow = (next(r for name, r in runs if w in name) for w in ("(twice", "(half"))
    without = line.loc[("fresh votes", "without the nearest votes", "1.0")]
    m = mix.set_index("detail")
    whole = m.loc["states, kinds, years and sizes"]
    holds = whole["lo"] <= lot["number"] <= whole["hi"]
    share = read("why_mix").query("trait == 'where'").set_index("group")
    short_of = share[(share["study_weighted"] < share["fresh"] / 2) & (share["fresh"] >= 0.05)].sort_values("fresh", ascending=False)
    both, cells = (alike.loc[x] for x in ("counties with votes of both sets near the line", "compared with votes of the same state and year"))
    return ["### How firm is that?", "",
            "Nobody expected this number. So after it had been seen, and before any of these checks was run, a list of them was written down, with a bar for calling the number firm ([plan](extra_sources_plan.md), \"After the new votes had disagreed\"). The numbers by list, state and kind had been seen by then, too. " + firm(runs, lot, say), "",
            "The rows below use mostly the same votes, so they are not separate proofs. A reader who drew the winners by lot found that when chance alone makes the first number this large, about 8 in 10 of these rows leave out zero too (that reader's draws are not in this repository). "
            f"And all of them hold votes within one point of the line. Without those the number is {say(without)}.", "",
            f"How large it is depends on how close a vote must be to count: {num(narrow['est'], 'hv')} with the votes within {narrow['h']:.1f} points of the line, {num(wide['est'], 'hv')} with those within {wide['h']:.1f}.", "",
            run_table(["Fresh votes", "Home values, 3 years"], runs, say), "",
            f"{made_up_lines(c)}", "",
            "Parts of the votes. They do not count for the bar: the plan left single periods out of it and had not named the other five rows.", "",
            run_table(["Fresh votes", "Home values, 3 years"], [(f"Votes of {r['detail'].replace('-', ' to ')}", r) for _, r in c[c["check"].eq("period")].iterrows()] + [(PARTS[r["index"]], r) for _, r in marks.iterrows() if r["index"] in PARTS], say), "",
            f"**When the gap opens.** {opens(years)} Year by year, without taking the trend before the vote into account:", "", by_year(years, say), "",
            *by_distance(read("around_bins"), pd.read_csv(RESULTS / "real" / "bins.csv"), line), *errors_part(read("closer_errors")), *next_door(read("around_homes"))[1],
            "### Is it the kind of vote?", "",
            "The fresh votes come from other states, kinds of places and years than the study's. So the study's votes were weighted toward the same mix of states, bonds and taxes, kinds of places, years and sizes, as far as they allow. "
            f"They then say {say(whole)}. " + ("That interval also holds the number of the fresh votes, so the mix may explain the gap. " if holds else "So the mix, as far as it can be matched, does not explain the gap. ")
            + f"With the states alone matched it is {say(m.loc['states alone'])}, with kinds, years and sizes alone {say(m.loc['kinds, years and sizes'])}. But after the weighting the study's votes tell no more than about {whole['worth']:,.0f} votes would without it. "
            + (f"And some states cannot be matched, because the study has next to no votes there: {'; '.join(f'{REGIONS.get(g, STATE.get(g, g))} hold {x.fresh:.0%} of the fresh votes, and {x.study_weighted:.0%} of the study after the weighting' for g, x in short_of.iterrows())}. What happened there the study cannot say. " if len(short_of) else "")
            + f"The study's votes with the window of the fresh ones ({study['h']:.1f} points): {say(study)}.", "",
            f"Two more comparisons were added after readers had asked for them, both with the window of the main number. In the {both['cells'].iloc[0]:,.0f} counties where both sets have votes near the line, the fresh votes say {say(both.loc['fresh votes'])} and the study's {say(both.loc[OLD])}. So it is not that the fresh votes lie in other counties. "
            + same_state_words(cells, read("closer_alike_lot").iloc[0], say), "",
            "### What would settle it", "",
            settle_words(read("settle_votes"), read("settle_strength")), ""]


def made_up_lines(c) -> str:
    """The same number at lines where nothing was decided."""
    d = c[c["check"].eq("fake threshold") & c["est"].notna()]
    off = [x for x in d.itertuples() if clear(x)]
    return f"At {COUNT[len(d)]} made-up lines, where nothing was decided, " + ("nothing shows." if not off else f"{COUNT[len(off)]} of the numbers leave{'s' if len(off) == 1 else ''} out zero.")


def opens(years) -> str:
    """The rows by year in one sentence."""
    y = years[years["est"].notna()].set_index("at")
    early, late = y[y.index < 0], y[y.index >= 4]
    if any(clear(x) for x in early.itertuples()) or not y.loc[3, "est"] < y.loc[2, "est"] < y.loc[1, "est"] < 0:
        return ""
    return (f"Nothing shows before the vote. After it the gap opens step by step: {num(y.loc[1, 'est'], 'hv')} after one year, {num(y.loc[2, 'est'], 'hv')} after two, {num(y.loc[3, 'est'], 'hv')} after three. "
            f"From year 4 to year {int(late.index.max())} it stays between {num(late['est'].max(), 'hv')} and {num(late['est'].min(), 'hv')}.")


def same_state_words(cells, lot, say) -> str:
    """Votes of the same state and year only. When the usual interval is too narrow, and what is then said, was fixed in the plan before our own draws ("After readers had held the report against this plan")."""
    r, study = cells.loc["fresh votes"], cells.loc[OLD]
    out = f"Compared only with votes of the same state and year, the fresh votes say {say(r)} and the study's {say(study)}. "
    if lot["interval_leaves_out_zero"] > 0.08:
        out += (f"For the fresh votes that interval is too narrow, because {r['cells']:,.0f} averages are taken off only {r['eff_left'] + r['eff_right']:,.0f} votes: when winners are drawn by lot, it leaves out zero in {100 * lot['interval_leaves_out_zero']:.0f} of 100 draws, not in 5. ")
    out += f"A number this far from zero comes up in {100 * lot['as_far_from_zero']:.0f} of 100 draws. "
    return out + ("So among votes of the same state and year there is no clear difference, and a part of the number seems to come from the states and years in which winners and losers happened to vote."
                  if lot["as_far_from_zero"] > 0.05 else "So the number is smaller among votes of the same state and year, but chance alone seldom gives one like it.")


def settle_words(votes, strength) -> str:
    """The test that the plan fixes for votes whose third year is not over, and what it can tell."""
    first, last = votes.iloc[0], votes.iloc[-1]
    s = strength.set_index(["last", "true_fall"])
    at = lambda v, fall, what: f"{int(100 * s.loc[(v['last'], fall), what] + 0.5)}"
    if votes["known_already"].any():
        raise ValueError("a vote of the test has its third year on file already")
    return (f"The votes at hand cannot settle this. The [plan](extra_sources_plan.md) (\"What would settle it\") fixes a test on votes whose third year is not over, so nobody can know yet what follows: new taxes and bonds since 1 December 2023 that ended within five points of the line. We have {first['close_votes']:,} up to the end of {first['last'][:4]}, "
            f"and {last['close_votes']:,} up to November {last['last'][:4]}. Each place is measured against the rest of its county. The first try is at the end of {first['over_at_the_end_of']} with the votes up to the end of {first['last'][:4]}. If it gives no answer, the second and last one is at the end of {last['over_at_the_end_of']} with all of them.\n\n"
            f"The test is small: only {first['with_both_indexes']:,} of the {first['close_votes']:,} votes, and {last['with_both_indexes']:,} of the {last['close_votes']:,}, have home values for the place and for the rest of its county. In trials a true fall of 3 percent met all its conditions in {at(first, 0.03, 'confirmed')} of 100 tries with the first votes and in {at(last, 0.03, 'confirmed')} with all, "
            f"and one of 5 percent in {at(first, 0.05, 'confirmed')} and {at(last, 0.05, 'confirmed')}. It is better at the other answer: if home values do not fall, it speaks against a fall of 3 percent in {at(first, 0.0, 'speaks_against_3')} and {at(last, 0.0, 'speaks_against_3')} of 100 tries. "
            "(An earlier form of this test had counted votes whose third year was already known, and had promised to find smaller falls. The plan says what was wrong with it.)")


def errors_part(t) -> list[str]:
    """The number with and without the votes in which readers found something wrong or could not settle it."""
    read_ = pd.read_csv(ROOT / "data" / "extra" / "readers_votes.csv")
    sixty = read_["one_of_the_60"].astype(bool)
    of = lambda verdict, picked: int((read_["verdict"].eq(verdict) & (sixty if picked else ~sixty)).sum())
    of_winner = lambda found: COUNT[int((read_["winner"].eq(found) & sixty).sum())]
    assert read_.loc[sixty, "winner"].isin(["right", "open"]).all() and sixty.sum() == 60
    names = {"as planned": "All", "without the votes in which something is wrong": "Without those in which something is wrong", "also without those in which something is open": "Also without those in which something is open",
             "without every Iowan sales tax that was there before": "Without every sales tax in Iowa that carried on an older one", "without all of these": "Without all of these"}
    rows = [[names[r["detail"]], f"{r['left_out']:,.0f}", f"{r['left_out_near_the_line']:,.0f}", f"{num(r['est'], 'hv')} ({num(r['lo'], 'hv')} to {num(r['hi'], 'hv')})", f"{num(r['gap_est'], 'hv')} ({num(r['gap_lo'], 'hv')} to {num(r['gap_hi'], 'hv')})"] for r in t.to_dict("records")]
    return ["### With and without the errors", "",
            f"When the number was known, two readers held the 60 fresh votes that move it most against their originals. In all 60 the place and the needed share are right. No winner is shown to be wrong, though for {of_winner('open')} of them it stayed open who won. "
            f"In {of('wrong', True)} something else is wrong: a tax that was not new, or home values that cannot be those of the place. In {of('open', True)} more something could not be settled, mostly whether a tax was new or whether the home values fit. The vote that pulls most, Oak Park in Michigan in 2012, is one of those. "
            f"Beside the 60, {of('wrong', False)} more votes with something wrong and {of('open', False)} open ones turned up, one of them in Missouri's register of bonds: a special law had lowered the share that the schools of Independence needed in November 2009. Another is the only one of these votes whose winner is known to be wrong. It is a pay agreement of the schools of Hampton Falls, New Hampshire. The town voted yes in March 2001, 446 to 340, but every school district around had to agree, and Seabrook said no. All of them are in [`readers_votes.csv`](../data/extra/readers_votes.csv). No list was changed. This is the number with and without them:", "",
            table(rows, ["Fresh votes", "Votes left out", "Of these within 5 points, with home values", "Home values, 3 years", "Gap to the study"]), "",
            "How to read it: the 60 were picked because they move the number most, and more of them pull it down (35) than up (25). So leaving some of them out brings it nearer to zero almost by itself. And nobody knows how many such flaws the votes hold that were not read. "
            "The row on Iowa treats all votes alike. There a town can have only one local sales tax, so a vote on one that it already had cannot bring a new one.", "",
            "Twelve fresh votes within half a point of the line rest on counts that call themselves unofficial. A later source confirmed five of them, what the place asked next fits three more, and four are open.", ""]


def by_distance(fresh, study, line, near: int = 5) -> list[str]:
    """Where the gap sits: the average change by distance from the line."""
    fresh, study = (t.assign(step=(t["margin"] - 0.5).round().astype(int)).set_index("step") for t in (fresh, study[study["outcome"].eq("hv_3")]))
    band = lambda r: f"{num(r['mean'], 'hv')} ({num(r['mean'] - 1.96 * r['se'], 'hv')} to {num(r['mean'] + 1.96 * r['se'], 'hv')})"
    say = lambda who, check, detail: percent(line.loc[(who, check, detail)])
    name = lambda k: f"Lost by {-k - 1} to {-k} points" if k < 0 else f"Won by {k} to {k + 1} points"
    plain = [["Winners less losers, " + detail, *[say(who, "plain difference", detail) for who in ("fresh votes", OLD)]] for detail in ("within one point", "from one to five points")]
    holes = [[f"Main number, without votes within {x} point{'' if x == '0.5' else 's'}".replace("1.0 points", "1 point").replace("0.5 point", "half a point").replace("0.75 points", "three quarters of a point"),
              *[say(who, "without the nearest votes", x) for who in ("fresh votes", OLD)]] for x in ("0.5", "0.75", "1.0")]
    return ["### Where does the gap sit?", "", "This part was added after the result was known, because readers had noticed that the gap sits close to the line ([plan](extra_sources_plan.md), \"The rest of the county\"). The average change in home values by distance from the line, once the trend before the vote is taken into account:", "",
            table([[name(k), band(fresh.loc[k]), f"{fresh.loc[k, 'n']:,.0f}", band(study.loc[k]), f"{study.loc[k, 'n']:,.0f}"] for k in range(-near, near)],
                  ["Distance from the line", "Fresh votes", "Votes", "The study's votes", "Votes"]), "",
            "(One fresh vote was lost by exactly one point. This table counts it among the closest, the next one does not.)", "",
            "The same in single numbers:", "", table(plain + holes, ["", "Fresh votes", "The study's votes"]), "",
            "So the whole difference comes from the votes within one point of the line. A tax that lowers prices should lower them however close the vote was, so this does not look like an effect. Plain chance rarely gives such a number either. We have no sure explanation.", ""]


HERE, REST, LESS = "the place that voted", "homes in the rest of its county", "the place less the rest of its county"
AFTER, NOTHING_YET = "three years after", "three years before (should be zero)"


def next_door(t) -> tuple[str, list[str]]:
    """Homes in the rest of the county, which had no such vote. (Sentence for the top, section.) What is said follows the two indexes and the windows that
    were fixed in the plan before the numbers were known. The main number's own index and window were added after that and are described beside it."""
    r = t.set_index(["index", "sample", "what", "when", "window"])
    at = lambda i, s, w, h=OWN_WINDOW: r.loc[(i, s, w, AFTER, h)]
    say = lambda *a: percent(at(*a))
    below = lambda i, h: at(i, FRESH, REST, h)["hi"] < 0
    every, main = list(t["index"].unique()), AROUND["main"]
    indexes = [i for i in every if i != main]
    short = lambda i: i.split(",")[0]
    lower, rest = [i for i in indexes if below(i, OWN_WINDOW)], [i for i in indexes if not below(i, OWN_WINDOW)]
    gone = [i for i in indexes if not clear(at(i, "fresh votes", LESS))]
    whose = lambda names: " and ".join(f"{short(i)}'s index" for i in names)
    just = lambda i: ", though the interval only just leaves out zero" if at(i, "fresh votes", REST)["hi"] > -0.0025 else ""
    verdict = (f"By {whose(lower)}, homes in the rest of the county are lower too: {' and '.join(say(i, 'fresh votes', REST) + just(i) for i in lower)}. So a part of the fall was not made by the votes. " if lower else "") + (f"By {whose(rest)} there is no clear sign of that: {' and '.join(say(i, 'fresh votes', REST) for i in rest)}. " if rest else "")
    shows = "Measured against the rest of its county, the place that voted shows " + ("no clear change in either index" if len(gone) == len(indexes) else "a clear change in " + ("both indexes" if not gone else "one of the two indexes"))
    before = t[t["when"].eq(NOTHING_YET)]
    off = [f"{b.what}, {b.sample}, {short(b.index_)}: {percent(b)}" for b in before.rename(columns={"index": "index_"}).itertuples() if clear(b)]
    one = {n: say(main, "fresh votes", n, ONE_WINDOW) for n in (HERE, REST, LESS)}
    points = at(main, "fresh votes", HERE, ONE_WINDOW)["h"]
    top = f"{verdict}{shows}. With the index and the window of the main number it is {one[LESS]}."
    rows = lambda h: [[i if w == HERE else "", w, *[say(i, s, w, h) for s in ("fresh votes", OLD, "all votes together")]] for i in every for w in (HERE, REST, LESS)]
    heads = ["Index", "Homes", "Fresh votes", "The study's votes", "Both together"]
    also = [i for i in every if below(i, ONE_WINDOW)]
    still = [i for i in every if clear(at(i, "fresh votes", LESS, ONE_WINDOW))]
    return top, ["### Did homes next door fall too?", "",
                 "A tax in one place can hardly lower the prices of homes next door. A reader who had been asked to break the number looked at the county's other places, and prices had fallen there as well. So this check was written down ([plan](extra_sources_plan.md), \"The rest of the county\") and then run "
                 "with our own code. It takes the homes of the same county that lie outside the place that voted.", "",
                 f"{verdict}{shows}.", "", table(rows(OWN_WINDOW), heads), "",
                 f"Each of these rows chose its own window around the line, and the fresh number depends on the window. So the same reader asked for one window in all rows, that of the main number, and for its index ([plan](extra_sources_plan.md), \"The same window in every row\"). For the fresh votes that is {points:.1f} points. "
                 f"The place itself is then at {one[HERE]}, the rest of its county at {one[REST]}, and the place less the rest at {one[LESS]}. Homes in the rest of the county are lower, with an interval that leaves out zero, by {COUNT[len(also)]} of the {COUNT[len(every)]} indexes, "
                 + ("and the place less the rest of its county holds zero by all of them." if not still else f"and the place less the rest of its county leaves out zero by {COUNT[len(still)]}."), "",
                 aside("Homes next door with one window in all rows", table(rows(ONE_WINDOW), heads)) + " has all the rows.", "",
                 (f"In the three years before the vote all {len(before)} rows of this kind hold zero." if not off else f"But in the three years before the vote {len(off)} of {len(before)} rows leave out zero: {'; '.join(off)}.")
                 + " Votes of whole counties are left out here, and so are places without homes in the index on both sides. So the rows for the place itself differ a little from the tables above.", ""]


def scores_next_door(t) -> list[str]:
    """The county's other districts, and small and large districts."""
    say = lambda r: f"{num(r['est'], digits=2)} ({num(r['lo'], digits=2)} to {num(r['hi'], digits=2)})"
    after = t[t["when"].eq("years 1 to 4 after")].set_index("what")
    here, others, less = (after.loc[next(x for x in after.index if x.startswith(w))] for w in ("the district that voted", "the county's other", "the district less"))
    small, large = (next((n, r) for n, r in after.iterrows() if w in n) for w in ("below the middle", "above the middle"))
    middle = re.search(r"\(([\d,]+) pupils", small[0]).group(1)
    return ["**The county's other districts.** Did scores fall in the whole county, for reasons that have nothing to do with the bond? "
            + (f"There is no clear sign of that. In the other districts of the county the number is {say(others)}. " if not clear(others) else f"The other districts of the county moved too: {say(others)}. ")
            + f"In the same votes it is {say(here)} for the district itself, and {say(less)} for the district less the others.", "",
            f"**Small and large districts.** This check and the one before it were added after the result was known ([plan](extra_sources_plan.md), \"The rest of the county\"). With fewer than {middle} pupils tested, the middle size, the number is {say(small[1])}. With more it is {say(large[1])}."
            + (" So the lower scores come from districts below the middle size. A reader found this among about 15 ways of splitting the votes, so it is a hint and not a finding." if clear(small[1]) and not clear(large[1]) else ""), ""]


def new_marks(t) -> list[str]:
    """The scores less the average change of the state's districts. The two sentences were fixed in the plan before the rows were computed."""
    say = lambda r: f"{num(r['est'], digits=2)} ({num(r['lo'], digits=2)} to {num(r['hi'], digits=2)})"
    after = t[t["when"].eq("years 1 to 4 after")].set_index("what")
    before = t[t["when"].str.contains("before")].iloc[0]
    state, alike = (after.loc[f"less the average change of the state's districts{x}"] for x in ("", " of about the same size"))
    large, calm = (next(r for n, r in after.iterrows() if w in n) for w in ("200 or fewer", "enrollment jumped"))
    verdict = (f"New passing marks do not explain it: less the average change of the state's districts the number is {say(state)}." if clear(state) else
               f"Less the average change of the state's districts the number is {say(state)}, which holds zero. So a part of the fall may come from new passing marks.")
    rest = {"compared only with districts of about the same size": alike, "without districts that had 200 or fewer pupils tested": large, "without districts whose enrollment jumped by more than a quarter in one year": calm}
    return ["**New passing marks.** When a state sets a new passing mark, the typical district moves even if nothing happened in its schools. A reader pointed this out after the result was known ([plan](extra_sources_plan.md), \"The test scores and new passing marks\"). "
            + verdict + f" In the years before the vote it is {say(before)}. " + "; ".join(f"{w}: {say(r)}" for w, r in rest.items()).capitalize() + ".", ""]


def by_pupils(t) -> str:
    """The same numbers with districts counted by the pupils tested, as the published study counts them."""
    d = t[t["what"].str.contains("counted by pupils")].set_index("when")
    a, b = (d.loc[f"years {x} after"] for x in ("1 to 4", "5 to 8"))
    say = lambda r: f"{num(r['est'], digits=2)} ({num(r['lo'], digits=2)} to {num(r['hi'], digits=2)})"
    holds = [w for w, x in (("zero", 0.0), ("the published figure", PUBLISHED["score_1to4"])) if a["lo"] <= x <= a["hi"]]
    return (f"**Counted by pupils.** Above, every vote counts alike, so the numbers speak for the average district. The published study counts districts by the number of pupils tested. (It also measures in the spread between the districts of the whole country, not of one state. So its figures and ours are in nearly the same unit, but not quite.) Counted that way, years 1 to 4 say {say(a)}, "
            + (f"which holds {' and '.join(holds)}" if holds else "which holds neither zero nor the published figure") + f", and years 5 to 8 say {say(b)}. A reader found this after the result was known ([plan](extra_sources_plan.md), \"Counted by pupils\"). The first number is the one that was planned.")


def scores_part(read) -> list[str]:
    """The same for the test scores in the first four years after a school bond."""
    c, more, years, lot = read("why_scores_checks"), read("why_scores_more"), read("why_scores_years"), read("why_scores_lot").iloc[0]
    say, fine = (lambda r, k=k: f"{num(r['est'], digits=k)} ({num(r['lo'], digits=k)} to {num(r['hi'], digits=k)})" for k in (2, 3))
    d = more.set_index("detail")
    runs = study_runs(c) + [("Reading alone", d.loc["reading"]), ("Math alone", d.loc["math"]), ("Scores before the vote held constant", d.loc["years 3 to 2 before the vote"])]
    pupils, old, new = d.loc["number of pupils tested, percent, years 1 to 4"], d.loc["the study's votes"], d.loc["the fresh votes"]
    period, state = (c[c["check"].eq(x) & c["est"].notna()] for x in ("period", "one state alone"))
    alone = [x for x in state.itertuples() if clear(x)]
    return ["### How firm is that?", "",
            "This was not expected either, so it went through the same kind of list, written down before the checks were run ([plan](extra_sources_plan.md), \"The test scores after school bonds\"). " + firm(runs, lot, fine), "",
            run_table(["Old and fresh votes together", "Test scores, years 1 to 4"], runs, fine), "",
            f"Both sets point {'the same way' if old['est'] * new['est'] > 0 else 'different ways'}. The study's votes alone: {say(old)}. The fresh votes alone: {say(new)}. The fresh ones are too few to say more. "
            f"The number of pupils tested changes by {num(pupils['est'], digits=1)} percent ({num(pupils['lo'], digits=1)} to {num(pupils['hi'], digits=1)}).", "",
            "Beside the bar: " + ", ".join(f"votes of {x.detail.replace('-', ' to ')} say {say(x._asdict())}" for x in period.itertuples())
            + f". Of the {COUNT[len(state)]} states with enough votes " + (f"only {STATE[alone[0].detail]} alone leaves out zero, {say(alone[0]._asdict())}. " if len(alone) == 1 else f"{COUNT[len(alone)]} leave out zero alone. ") + made_up_lines(c), "",
            *scores_next_door(read("around_scores")),
            *new_marks(read("around_marks")),
            "**Year by year:**", "", by_year(years, say, base=(-1, 0)), "",
            "Every row is measured from the average of the year of the vote and the year before it. Each row holds other votes: the later the year, the fewer and the older they are. So the table cannot tell a fall that passes from one that stays.", ""]


def second_table(a) -> str:
    part = lambda x: "" if x != x else f"{x:.0%}"
    return table([[NAMES.get(r.source, r.source), f"{r.votes:,.0f}", f"{r.other_winner:.0f}", f"{r.of_them_wrong_winner:.0f}", f"{r.other_winner_not_traced:.0f}", f"{r.with_share:,.0f}", part(r.within_a_tenth), part(r.within_a_point),
                   f"{r.close:,.0f}", f"{r.close_other_winner:.0f}"] for r in a.itertuples()],
                 ["List", "Votes with a second record", "Other winner", "Of these, our list is wrong", "Not settled", "Yes share in both records", "Of these within 0.1 point", "Within 1 point", "Votes within 5 points of the line", "Other winner there"])


def looked_up_words(t, also: int) -> list[str]:
    """The votes that were looked up one by one: the nearest ones, and close ones in places of several counties."""
    def found(t):
        asked, found, counted, other, wrong = (int(t[c].sum()) for c in ("asked", "found", "counted", "other_winner", "wrong_winner"))
        each = "; ".join(f"{NAMES.get(r.source, r.source)}: {r.found} of {r.asked}, {r.wrong_winner} wrong" for r in t.itertuples())
        return asked, (f"We found out who won for {found} of them, for {counted} from the final count and for the others from later signs, such as a tax that was charged or not. The study has the wrong winner in {wrong} of these ({each})."
                       + (f" In {other - wrong} more the winner differs too, and it could not be settled who is right." if other > wrong else ""))
    near, several = (found(t[t["picked"].eq(x)]) for x in ("nearest", "several"))
    return [f"**The nearest votes.** Right at the line a small slip can name the wrong winner. {near[0]} votes of the study within half a point of the line were counted by an association or by LandVote (the list of the Trust for Public Land), and by no official source that we had. We looked up each of them. {near[1]}", "",
            f"**Places in several counties.** A list can lack the votes of one county. That can turn a winner farther from the line, too. So we also looked up {several[0]} votes up to three points from the line, in places that reach into a second county. {several[1]}", "",
            f"All of these were picked because they are close, so they do not say how often a list is wrong. {also} of them also stand in the table above, because a book on taxes or debts or a county's own report says who won.", ""]


def alcohol_lists() -> str:
    """Votes on alcohol beside the lists of places with alcohol sales (tx_alcohol_status.py, ar_alcohol_status.py)."""
    from .tx_alcohol_status import OUT
    n, notes, dealt = {}, [], {}
    for name in ("tx_tabc", "ar_sos"):
        d = pd.read_csv(OUT / f"{name}.csv", keep_default_na=False).merge(pd.read_csv(ROOT / "data" / "votes" / f"{name}.csv.gz", usecols=["vote_id", "margin"]), on="vote_id", validate="one_to_one")
        told = d[d["fits"].ne("cannot tell")]
        near = told[told["margin"].abs() < 5]
        n[name] = (len(d), len(told), int(told["fits"].eq("yes").sum()), len(near), int(near["fits"].eq("yes").sum()))
        has, won = ~told["why"].str.contains("not legal by the list|not allowed by the list"), told["why"].str.endswith("the side for the sale")
        assert (told["fits"].eq("yes") == (has == won)).all()
        dealt[name] = len(told) * (has.mean() * won.mean() + (1 - has.mean()) * (1 - won.mean()))                # how many would fit if the same winners were dealt out at random
        notes.append(pd.read_csv(OUT / f"{name}_traced.csv"))
        assert set(notes[-1]["vote_id"]) == set(d.loc[d["fits"].eq("no"), "vote_id"])
    found = pd.concat(notes)["finding"].value_counts()
    assert "second right" not in found
    (_, told, fit, near, near_fit), (_, told2, fit2, near2, near_fit2) = n["tx_tabc"], n["ar_sos"]
    return (f"*Votes on alcohol.* Texas and Arkansas keep lists of the places in which alcohol may be sold. They name no vote, but they show whether a place has what the winner of a vote would have brought. Where no later vote is in the way, a vote can be judged by them. "
            f"In Texas {fit} of {told} such votes fit the study's winner, {near_fit} of {near} within five points of the line. In Arkansas it is {fit2} of {told2}, and {near_fit2} of {near2}. (With the same winners dealt out at random about {dealt['tx_tabc']:.0f} and {dealt['ar_sos']:.0f} would fit.) For the {told - fit + told2 - fit2} that do not fit, the state's own report has the study's winner too. "
            f"In {found['study right']} of them the list is behind or shows more than the vote could have brought, in {found['both right']} something later explains it, and {found['cannot tell']} stay open. These votes are not in the counts above. [The card](data/extra_second_records.md) has the rules and the limits.")


def records_part(read) -> list[str]:
    a, m, t = read("second_records"), read("second_records_main").set_index("votes_used"), read("second_records_total").iloc[0].astype(int)
    a = a.sort_values("votes", ascending=False)
    extra, a = a[~a["in_study"].astype(bool)], a[a["in_study"].astype(bool)]
    enough = a[a["votes"] >= 30]
    bad = enough[enough["of_them_wrong_winner"] > 0.01 * enough["votes"]]
    open_ = enough[(enough["of_them_wrong_winner"] + enough["other_winner_not_traced"] > 0.01 * enough["votes"]) & ~enough.index.isin(bad.index)]
    study, second, without, alone, lacking, winners, _ = (r for _, r in m.iterrows())
    moves = lambda r: "moves by more than that mark" if r.worth_saying else f"moves by {num(r.moves_by, 'raw', 2)} points"
    return ["## 2. Are the study's vote lists right?", "",
            f"**{t.votes:,} votes of the study were found in a second record.** The winner is the same in {'every one' if not t.other_winner else f'all but {t.other_winner:,}'} of them. "
            + (f"For these we looked for a better source, such as the official report, a later vote on the same tax or the tax itself. The study is wrong in {t.wrong_winner:,} and right in {t.right_winner:,}" + (f", and {t.not_settled:,} could not be settled" if t.not_settled else "") + ". " if t.other_winner else "")
            + f"With the votes that we looked up one by one (below), {t.wrong_winner_with_looked_up} votes of the study are known to name the wrong winner. They are listed in [`deviations.md`](deviations.md). The study's lists stay as they are, and the table on the main number shows what the errors do.", "",
            f"For {t.books:,} of these votes the second record is a book that a state or a commission keeps on taxes and debts (in Minnesota, Ohio, Oregon and Texas). Such a book names no vote. But a tax that voters allow soon shows up in it, and so does a bond that is sold. "
            f"A rule says from that who won. The books do not fit {t.books_other_winner} votes, and in {t.books_wrong} of these the study is wrong. Most of the others are bonds in Texas that won, but were sold late, under another name or not at all.", "",
            f"For {t.used_before:,} of the votes the second record comes from a source that had already helped to mend the study's list (California's Treasurer, the comptroller of Texas, Washington's school office). So it could hardly show a mistake: {t.used_before_wrong} wrong winner{'' if t.used_before_wrong == 1 else 's'}. "
            f"Among the other {t.votes - t.used_before:,} there were {t.wrong_winner - t.used_before_wrong}.", "",
            (f"Lists with more than one wrong winner in a hundred: {', '.join(NAMES.get(s, s) for s in bad['source'])}. " if len(bad) else "" if len(open_) else "No list has more than one wrong winner in a hundred. ")
            + ("All seven lie in two towns, Mansfield and East Hartford, whose charters ask for more than a majority. We looked for such rules only where a vote had passed, so this is no fair rate. In 51 of the list's votes drawn by lot none was wrong. " if list(bad["source"]) == ["ct_local"] else "")
            + (f"Not settled, because the differences could not all be traced: {', '.join(NAMES.get(s, s) for s in open_['source'])}. " if len(open_) else "")
            + "Lists with fewer than 30 such votes are not judged.", "",
            f"*How many votes, not only who won.* Both records have a yes share for {t.with_share:,} of these votes. They differ by more than 0.1 point in {t.apart_a_tenth:,} and by more than one point in {t.apart_a_point:,}. Of these {t.apart_a_point:,} we traced {t.far_study_wrong + t.far_study_right + t.far_open}, not drawn by lot: the study was wrong in {t.far_study_wrong} "
            f"and right in {t.far_study_right}, and {t.far_open} could not be settled. The rest, most of them from California's Treasurer and Washington's school office, were not traced.", "",
            aside("Second records by list", "Some votes stand in two or three lists of the study, so the rows add up to more than the total above.\n\n" + second_table(a) + ("\n\nThe extra lists, held against other records in the same way:\n\n" + second_table(extra) if len(extra) else "")) + " shows the counts for each list, the extra ones too.", "",
            "What this does to the study's main number, in percent:", "",
            table([[name[0].upper() + name[1:], percent(r, "raw"), "" if i == 0 else f"{r['votes_changed']:,.0f}", "" if i == 0 else num(r.moves_by, "raw", 2)] for i, (name, r) in enumerate(m.iterrows())], ["Votes used", "Home values, 3 years", "Votes changed or left out", "Moves by"]), "",
            ("**One of these rows moves the main number by more than half of its error bar, the mark set in the plan.**" if m["worth_saying"].astype(bool).any() else "No row moves the main number by more than half of its error bar (0.4 points), the mark set in the plan.")
            + f" Of the wrong winners {int(winners.votes_changed)} are new taxes or bonds: {COUNT[int(winners.put_right)]} are put right with their count, {COUNT[int(winners.failed_by_a_rule)]} in Connecticut are left out because they failed by a rule and not by the count, "
            f"{COUNT[int(winners.no_count)]} more are left out because no final count is known, and {COUNT[int(winners.no_home_values)]} have no home values three years later. "
            "The last two rows, and the rule for two votes whose second record contradicts itself, were added after the results had been seen. So were the lists of places with alcohol sales and the second records that were read last: Texas's table of debts, Minnesota's sales taxes and the last lists. "
            "Before them it was 15,625 votes, 87 with another winner, 19 of them wrong in the study. In the table a vote is counted whether or not its home values are known. Without them it plays no part in the number.", "",
            *looked_up_words(read("second_records_looked_up"), int(t.looked_up_also_above)), alcohol_lists(), "",
            f"The school boards associations of Ohio and Oregon often print the count of election night. {int(alone.votes_changed):,} of their votes came within half a point of the line, and nobody else confirms them. Without them the main number {moves(alone)}. "
            f"{int(lacking.votes_changed):,} close votes lie in places of several counties, come from lists that can lack a county, and have no second record either. Without them it {moves(lacking)}.", ""]


def crime_words(violent, c) -> str:
    """The high number on violent crimes, looked at in the ways that the plan lists in its last block."""
    say = lambda r, digits=1, unit="": f"{num(r['est'], digits=digits)}{unit} ({num(r['lo'], digits=digits)} to {num(r['hi'], digits=digits)})"
    lines, c = c[c["what"].str.startswith("made-up")], c.set_index("what")
    many, per, push, pull = (c.loc[next(x for x in c.index if x.startswith(w))] for w in ("places with at least", "per 1,000", "without the 5 places that push", "without the 5 places that pull"))
    jumps = lines[lines["est"].abs() >= 18]
    sure = sum(clear(x) != 0 for x in jumps.itertuples())
    if round(violent.est, 1) != round(c.loc["all places", "est"], 1) or clear(pd.Series(many)) or clear(pd.Series(per)):
        raise ValueError("the words on violent crimes do not fit these numbers any more")
    return (f"*Violent crimes.* The number is high ({num(violent.est, digits=1)}, {interval(violent, digits=1)}), and chance alone seldom does that: one of three such numbers looks this clear in 4 of 100 tries. Still we do not read it as an effect. The plan had not made it a deciding number, and it hangs on small places and on how one measures. "
            f"In places with at least 30 violent crimes a year before the vote it is {say(many, unit=' percent')}. Per 1,000 residents, in cities and townships, it is {say(per, 2)}, where {per['usual']:.1f} is usual. Without the five places that push it up most it is {say(push, unit=' percent')}, without the five that pull it down most {say(pull, unit=' percent')}. "
            f"Jumps of 18 percent or more, up or down, also come up at {COUNT[len(jumps)]} of {len(lines)} made-up lines, {COUNT[sure]} of them clear. All of this was computed after the number was known. Officers and property crimes show no clear change.")


def police_part(t, tests_said, crimes) -> list[str]:
    """Officers and crimes after votes on money for police. The numbers of a reader who computed all of this again are marked as theirs."""
    who = "new money for police"
    r, violent = (next(t[t["sample"].eq(who) & t["what"].str.startswith(x)].itertuples()) for x in ("full-time officers, years 1", "violent crimes, years 1"))
    before = t[t["sample"].str.endswith("police") & t["what"].str.startswith("full-time officers") & t["what"].str.contains("should be zero")]
    off = sum(clear(x) != 0 for x in before.itertuples())
    cells = [[x.sample, x.what, f"{num(x.est, digits=1)} ({interval(x, digits=1)})", f"{x.smallest_detectable:.1f}", f"{x.eff_left + x.eff_right:,.0f}"] for x in t[t["sample"].str.endswith("police") & t["est"].notna()].itertuples()]
    out = ["## 4. Police", "", change_words("Full-time officers in years 1 to 3 after a narrowly passed tax or bond for police", r, " percent") + ("" if missing(r) else f" The five tests: {tests_said}."), ""]
    if not missing(r):
        out += [f"This does not show that money for police buys no officers. The votes are those whose text names the police. By our own labels more than half of the {r.eff_left + r.eff_right:,.0f} votes used are taxes for general purposes, and three in four are Californian. "
                f"And {COUNT[off]} of the {COUNT[len(before)]} rows on officers before the vote leave out zero.", ""]
    out += [table(cells, ["Votes", "What", "Effect and 95% interval", "Effect it would find in 4 of 5 tries", "Votes used"]), "", "+10 means that the number rose by about 10 percent more than in the state's other places. The percent is of the average of the years before and after the vote.", ""]
    if clear(violent):
        out += [crime_words(violent, crimes), ""]
    return out + ["*Forces that closed.* A force that closes leaves the FBI's tables, and so does one that only stops reporting. The rows with closed forces count a force of fewer than ten officers as closed if it leaves officers and crimes for good while the rest of its state's list stays. "
                  "Some of these may only have stopped reporting. In California the rule finds none, because a city's crimes stay in the list when the sheriff takes over. Four city forces there ended within three years after a vote lost by less than ten points: Holtville, Maywood, San Carlos and Half Moon Bay. "
                  "None did after a vote won by as little. (Maywood's ended because the city [lost its insurance](https://www.nbcnews.com/id/wbna38320264).) With them counted a reader finds +3.6 percent (−7.5 to +12.1), still no clear change.", "",
                  "The FBI's books of 2004 to 2009 are closed to programs. So outside California officers can be followed only after votes of 1997 to 2001 and 2012 to 2017. The rows on the years before a vote also hold votes of other years.", ""]


def alcohol_part(t, crashes) -> list[str]:
    row = lambda what: next(t[t["sample"].eq(ALCOHOL) & t["what"].str.startswith(what)].itertuples())
    crime, crime_before, theft, theft_before = (row(f"{w} crimes per 1,000 residents, years {y}") for w in ("violent", "property") for y in ("1", "6"))
    how = "per 1,000 residents and year in years 1 to 3 after a place narrowly allowed the sale of alcohol, or more kinds of it"
    crimes = (f"Violent crimes and property crimes {how}: too few votes to say. The usual numbers are {crime.usual:.1f} and {theft.usual:.1f}." if missing(crime) and missing(theft) else
              " ".join(f"{change_words(f'{w} crimes {how}', x, '')} The usual number is {x.usual:.1f}.{also_before(x, y)}" for w, x, y in (("Violent", crime, crime_before), ("Property", theft, theft_before))))
    lines = lambda d: table([[r.what, f"{r.usual:.1f}", f"{num(r.est, digits=2)} ({interval(r, digits=2)})", f"{r.smallest_detectable:.2f}", f"{r.eff_left + r.eff_right:,.0f}"] for r in d[d["est"].notna()].itertuples()],
                            ["What", "Usual number", "Effect and 95% interval", "Effect it would find in 4 of 5 tries", "Votes used"])
    texas = crashes[crashes["what"].str.endswith("years 1 to 3")]
    calm = not any(clear(r) for r in texas.itertuples())
    drunk, hurt = (texas["smallest_detectable"] / texas["usual"]).iloc[:2]
    return ["## 5. Alcohol sales", "", f"{crimes} Added late and meant as a hint: nothing is decided here.", "", lines(t[t["sample"].eq(ALCOHOL)]), "",
            "For crimes, places count by their residents, 3,000 at most. The rows on road deaths repeat the study's own numbers with the fresh votes added, so there places count up to 100,000 residents as in the study. "
            "In trials with winners drawn by lot the intervals of the two rows on years 1 to 5 left out zero in 8 to 10 of 100, not 5, so they are a little too narrow.", "",
            "Texas counts all crashes by city, not only the deadly ones. So there the question can be asked with more crashes, though with fewer votes. "
            + ("No clear change there either. But only " if calm else "Only ") + f"a change by {drunk:.0%} of the usual number in crashes with a drinking driver, or by {hurt:.0%} in crashes with someone hurt or killed, would have been found in 4 of 5 tries. "
            "Years in which a city's police clearly sent in too few reports are left out; the rows that count every year stand beside them.", "", lines(crashes), ""]


def later_part(read) -> list[str]:
    t, tests = read("later"), read("later_tests")
    row = lambda who, what: next(t[t["sample"].eq(who) & t["what"].str.startswith(what)].itertuples())
    good = lambda who, head: said(judged(tests[tests["sample"].eq(who) & tests["headline"].eq(head)]))
    out = ["## 3. Test scores", ""]
    for years, y in (("years 1 to 4", "score_1to4"), ("years 5 to 8", "score_5to8")):
        r = row("school bonds", f"test scores, {years}")
        held = "" if missing(r) else f" The published study finds +{PUBLISHED[y]:.2f}; our interval {'holds' if r.holds_published in (True, 'True') else 'leaves out'} that. The five tests: {good('school bonds', 'Test scores, ' + years)}."
        out += [f"- {change_words(f'After a narrowly passed school bond, {years}', r, '')}{held}"]
    first, second = row("school bonds", "test scores, years 1 to 4"), row("school bonds", "test scores, years 5 to 8")
    if clear(first) and not clear(second) and second.lo <= first.est <= second.hi:
        out[-1] += " The interval also holds a change as large as in years 1 to 4, so this does not show that scores came back."
    if clear(first):
        out += ["", by_pupils(read("around_scores"))]
        out += ["", "The best fresh test cannot be made here. Texas has more close school bonds than any other state, and the federal files hold its scores for ten school years only. The state's own files go back to the 1990s, but its "
                    "education agency [asks for written permission](https://tea.texas.gov/about-tea/welcome-and-overview/site-policies) before any use. The [plan](extra_sources_plan.md) says what to compute once somebody has it."]
    scores = t[t["what"].str.startswith("test scores") & t["est"].notna()]
    return out + ["", "All numbers in this section are in units of the usual spread between the districts of a state. A gain of 0.1 would lift a middle district past about 4 in 100 others.", "",
                  table([[r.sample, r.what, f"{num(r.est, digits=2)} ({interval(r, digits=2)})", f"{r.smallest_detectable:.2f}", f"{r.eff_left + r.eff_right:,.0f}"] for r in scores.itertuples()],
                        ["Votes", "What", "Effect and 95% interval", "Effect it would find in 4 of 5 tries", "Votes used"]), "",
                  *(scores_part(read) if clear(first) else []), *police_part(t, good("new money for police", "Full-time officers, years 1 to 3"), read("around_crimes")), *alcohol_part(t, read("side_crashes"))]


def side_part(read) -> list[str]:
    t = read("side_who_lives_there")
    main = t[t["q"].notna()]
    found = main[main["q"] < 0.05]
    before = t[t["what"].str.endswith(BEFORE)].assign(what=lambda d: d["what"].str.replace(f"three {BEFORE}", "year 3")).set_index(["sample", "what"])
    earlier = lambda r: before.loc[(r.sample, r.what)]
    off = [r for r in main.itertuples() if not missing(r) and clear(earlier(r))]
    names = sorted({r.what.split(",")[0] for r in off})
    cells = [[r.sample, r.what, f"{num(r.est, digits=1)} ({interval(r, digits=1)})", f"{r.smallest_detectable:.1f}", "" if r.q != r.q else f"{r.q:.2f}", f"{r.eff_left + r.eff_right:,.0f}"] for r in t[t["est"].notna()].itertuples()]
    return ["## 6. Who lives and works there", "",
            (f"None of the {len(main)} numbers three years after the vote stands out: even the clearest would be a false alarm in about {100 * main['q'].min():.0f} of 100 such findings. " if found.empty else "What stands out: " + "; ".join(f"{r.what} after {r.sample}, {num(r.est, digits=1)} percent ({interval(r, digits=1)})" for r in found.itertuples()) + ". ")
            + "Added late and meant as a hint.", "",
            *([f"The rows on {' and '.join(names)} fail their own check, because the number before the vote is not zero ({'; '.join(f'{r.sample}: {num(earlier(r).est, digits=1)}, {interval(earlier(r), digits=1)}' for r in off)}). So they say nothing, whatever they show after the vote.", ""] if off else []),
            table(cells, ["Votes", "What", "Change in percent and 95% interval", "Effect it would find in 4 of 5 tries", "Share of false alarms to expect", "Votes used"]), "",
            "In percent, from the year before the vote to three years after it, less the state's average change, and adjusted for how the place had moved in the three years before. The rows on the years before show how much higher the number was three years earlier. "
            "So a plus there means that it had grown less where the vote was narrowly won.", "",
            "The numbers come by ZIP area, which is often wider than the place that voted. So an effect inside a small place would show up weaker here. Incomes and tax returns rest on votes of 2002 to 2020, jobs and businesses on votes of 1998 to 2020, "
            "and rents only on votes of 2019 to 2022, most of them in Texas and California. The tax files of some years do not exist. For votes of 2004 and 2008 the incomes and returns of the year before were filled in from the years around it, which can hide a small part of an effect. "
            "Jobs in firms whose ZIP code is not known are missing: one in forty in 2012, one in twenty in the last years.", ""]


def rules_words(t, say) -> str:
    """What the deciding rows of the rules say: hints, differences that were there before, and rules with too few places."""
    named = lambda word: t[t["decides"] & t["reading"].str.startswith(word, na=False)]
    hints, spoiled, few = named("a hint"), named("a difference"), named("too few")
    rules = int(t["decides"].sum()) - len(few)
    out = ("**Hints:** " + "; ".join(f"{r['name'].lower()}, {r['outcome']}: {say(r)}" for r in hints.to_dict("records")) + "." if len(hints)
           else "No rule could be judged." if not rules else "The one rule that could be judged gives no hint." if rules == 1 else f"None of the {COUNT[rules]} rules that could be judged gives a hint.")
    for r in spoiled.to_dict("records"):
        out += f" {r['name']}, {r['outcome']}: a difference shows ({say(r)}), but it was there before the rule too, so it says nothing about the rule."
    return out + (f" Too few places with a look-alike to say anything: {'; '.join(few['name'].str.lower())}." if len(few) else "")


def casino_words(r, said: str, plain: str) -> str:
    out = "The casinos are a mild test of the method. Over a thousand places in Pennsylvania refused them, and hardly any were built, so refusing should make no difference. "
    if r["est"] != r["est"]:
        return out + "But too few places could be compared to say so."
    if r["lo"] <= 0 <= r["hi"]:
        return out + (f"None shows: {said}. One of {r['smallest_detectable']:.1f} percent would have been noticed four times in five, a smaller one less often. "
                      + (f"But the plain comparison with all other places shows none either ({plain}). So this does not prove that look-alikes make the other rows fair." if r["unmatched_lo"] <= 0 <= r["unmatched_hi"] else f"The plain comparison with all other places does show one ({plain})."))
    return out + f"But one shows: {said}. **So the method does not work well here, and the other rows deserve little trust.** (By chance alone this would happen in about 8 of 100 tries.)"


def places_compared(r) -> str:
    """How many places with the rule are in a row, and why the others are not."""
    if r["est"] != r["est"]:
        return f"{r['n_matched']} of {r['chose']:,}, too few"
    return f"{r['n_matched']:,} of {r['chose']:,} ({r['chose'] - r['with_numbers']:,} without numbers, {r['with_numbers'] - r['n_matched']:,} without a look-alike)"


def rules_part(read) -> list[str]:
    t = read("rules")
    fine = lambda r: 2 if r["scale"] else 1
    say = lambda r, a="": f"{num(r[f'est{a}'], digits=fine(r))} ({num(r[f'lo{a}'], digits=fine(r))} to {num(r[f'hi{a}'], digits=fine(r))})"
    plain = lambda r: f"{num(r['unmatched_est'], digits=fine(r))} ({num(r['unmatched_lo'], digits=fine(r))} to {num(r['unmatched_hi'], digits=fine(r))})"
    t["scale"] = ~t["outcome"].str.contains("percent")                                   # new homes and test scores come in small units
    t["who"] = t["who"].fillna("")
    # no place in New York has had the rule for five years, so that row speaks for the other two states
    five = t["rule"].eq("cannabis_shops") & t["who"].eq("") & t["outcome"].str.contains("5 years")
    t.loc[five, "who"] = "Michigan and New Jersey only" if t.loc[t["rule"].eq("cannabis_shops") & t["who"].eq("NY") & t["outcome"].str.contains("5 years"), "n_matched"].eq(0).all() else ""
    full = t["who"].map(lambda w: STATE.get(w, w))
    main = [[r["name"], r["outcome"], *(["", "", ""] if r["est"] != r["est"] else [say(r), say(r, "_before"), num(r["smallest_detectable"], digits=fine(r)).lstrip("+")]), places_compared(r),
             "" if r["q"] != r["q"] else f"{r['q']:.2f}", r["reading"]] for r in t[t["decides"]].to_dict("records")]
    others = t.assign(who=full)[~t["decides"] & t["est"].notna()].to_dict("records")
    rest = [[r["name"] + (f", {r['who']}" if r["who"] else ""), r["outcome"], say(r), say(r, "_before"), f"{r['n_matched']:,}"] for r in others]
    called = lambda r: f"{r['name'][0].lower()}{r['name'][1:]}{', ' + r['who'] if r['who'] else ''}, {r['outcome'].split(', percent')[0]}"
    off = [called(r) for r in others if r["lo_before"] > 0 or r["hi_before"] < 0]
    few = [f"{called(r)} ({r['n_matched'] or 'none yet'})" for r in t.assign(who=full)[~t["decides"] & t["est"].isna()].to_dict("records")]
    next_to_all = [[r["name"], say(r), plain(r)] for r in t[t["decides"] & t["est"].notna()].to_dict("records")]
    casino = t[t["rule"].eq("casino_refused") & t["decides"]].iloc[0]
    return ["## 7. Rules that places chose without a vote we could use", "",
            "There is no coin flip here. Places that took up a rule are compared with up to three places of the same state and kind that did not, and that had a similar size, similar home values and a similar trend. "
            "In this study that method gave the same answer as close votes only on an easy test. So nothing here is a finding. The intervals let all places of a county move together, because neighbors share a housing market. "
            "In trials on made-up lists they left out zero in 7 or 8 of 100 cases instead of 5, and in 13 for New Jersey alone, which has only 21 counties.", "",
            "What a \"no\" means differs. For casinos, the school week, and cannabis shops in New Jersey and New York the state's list is complete. In Michigan a place counts as allowing shops if it did not tell the state that it refuses, so some of these may refuse too. "
            "For smoke-free bars, parking, zoning and public networks the lists name only places that have the rule. The others are places *not known* to have it, and some of them may. Both pull a difference toward zero. "
            "The list of public networks holds only those that still exist, so that row speaks of networks that lasted.", "",
            rules_words(t, say) + " The plan had an eighth rule: some new homes must be sold or rented below market price. The site that holds the map of that list does not let programs read its rules, so it was left out before any result was seen.", "",
            table(main, ["Rule", "What was measured", "Difference and 95% interval", "Change before the rule (should be zero)", "Difference it would find in 4 of 5 tries", "Places compared", "Share of false alarms to expect", "Reading"]), "",
            "The change before the rule is, for home values, that over the two years before the three-year trend on which the places were matched. For new homes and test scores it is that from some earlier years to the years just before the rule. A plus means that places with the rule were already gaining on the others.", "",
            "How to read the rows:", "",
            "- *Homes.* Home values often come for an area wider than the place. So a change only in the homes under the rule would have to be about one and a half times as large as the table says to be found.",
            f"- *Casinos.* {casino_words(casino, say(casino), plain(casino))}",
            "- *Cannabis shops.* This compares places that did not refuse shops with places that did. It does not show what an open shop does. The day is the deadline that the state's law set. At least 40 of Michigan's places and perhaps 50 of New Jersey's opened up only later, which makes any difference look smaller. "
            "In New York 15 shops were open in the whole state in June 2023, a year and a half after the deadline ([State Comptroller](https://www.osc.ny.gov/files/local-government/publications/pdf/cannabis-report-2023.pdf)).",
            "- *Four days of school.* All districts in this row are in Missouri.",
            "- *Zoning.* Only a large change would have been found: places like these usually build 4.7 new homes per 1,000 residents a year. Many of the largest cities (such as Minneapolis, Portland, Seattle, Austin, Chicago) have no look-alike and are not in the row.",
            "- *School week.* Too little to say much. All these districts changed by 2018, because most of those that changed later have no scores yet. A change as large as the one after school bonds would have been missed seven times in ten.", "",
            "How much the look-alikes matter: the same number when all places of the state and kind are compared.", "",
            table(next_to_all, ["Rule", "Next to look-alikes", "Next to all others"]), "",
            "**Also computed.** Rows on the same rule share many of their look-alikes, so they are not separate pieces of evidence. "
            + (f"In {COUNT[len(off)]} rows the places differed before the rule already, so these say nothing about it: {'; '.join(off)}. " if off else "")
            + "For more than half of the smaller parking reforms no text backs the day on the list. California in all its cities, and Oregon and Washington in their larger ones, opened zoning by laws of their own, so zoning is shown once more without them. "
            + (f"{COUNT[len(few)].capitalize()} more rows have fewer than 30 places to compare, too few to say: {'; '.join(few)}. " if few else "")
            + aside("Other numbers on the rules", table(rest, ["Rule", "What was measured", "Difference and 95% interval", "Change before the rule (should be zero)", "Places compared"])) + " has all of these rows.", ""]


def main(argv=None) -> str:
    ap = argparse.ArgumentParser()
    ap.add_argument("--blind", action="store_true")
    a = ap.parse_args(argv)
    folder = RESULTS / "extra" / ("blind" if a.blind else "real")
    read = lambda name: pd.read_csv(next(p for p in (folder / f"{name}.csv", RESULTS / "extra" / "real" / f"{name}.csv") if p.exists()))
    LONG.clear()
    out = ["# The extra sources: what they show", "",
           "*Written by `python -m closecalls.extra.report` from the tables in `data/results/extra/" + folder.name + "`. What is computed, and what decides, was written down in [`extra_sources_plan.md`](extra_sources_plan.md) before "
           "any of these votes was set beside what followed it. What was added after the first look at the results is named as such there and here. All of it came after the study's own results were known, and the study's votes and numbers are unchanged.*", "",
           "*How to read the numbers.* The line is the share of yes votes that a question needed to pass. A close vote is one near enough to the line to be used, for the main number of the fresh votes within five points. This reach is called the window. The range in brackets is the 95% interval: the true values that fit the data. If it holds zero, we cannot tell the number from none. FHFA is the Federal Housing Finance Agency, whose index of home values we use beside Zillow's.", "",
           *fresh_part(read), *records_part(read), *later_part(read), *side_part(read), *rules_part(read),
           "## 8. The data of the published study", "",
           "Not yet. The archive that holds them is closed for its winter break and expects to be back [in the week of 4 January 2027](https://support.dataverse.harvard.edu/status). "
           "What will be computed then is in the [plan](extra_sources_plan.md).", "",
           "## 9. Every source", "", "[`all_sources.md`](all_sources.md) lists every source that was ever tried and what became of it.", ""]
    out += ["## 10. Long tables", "", *[line for title, long_table in sorted(LONG, key=lambda x: "\n".join(out).index(f"[{x[0]}]")) for line in (f"### {title}", "", long_table, "")]]
    text = "\n".join(out)
    if not a.blind:
        (ROOT / "docs" / "extra_sources.md").write_text(text)
    print(text)
    return text


if __name__ == "__main__":
    main()
