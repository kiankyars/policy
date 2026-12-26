"""Write docs/extra_sources.md from the tables in data/results/extra. The words for the numbers that decide were fixed before any result was seen.
The two parts on how firm a number is ("How firm is that?") were added after it, when two numbers had come out against what we expected.

    python -m closecalls.extra.report             from data/results/extra/real
    python -m closecalls.extra.report --blind     from the scrambled results, printed only, to test it
"""
from __future__ import annotations

import argparse
import re

import pandas as pd

from ..analysis import RESULTS
from ..geo import ROOT, load_govs
from ..power_note import table
from ..report import clear, credible, interval, num
from .fresh import GAP, OLD_TOO
from .later import ALCOHOL, PUBLISHED
from .police import STATES
from .side import BEFORE
from .sources import NAMES

PLACES = {"school_district": "school districts", "municipality": "cities, towns and villages", "county": "counties", "township": "townships"}
NEAR_ENOUGH = 0.012                                 # what the study can see: its own bar for "agrees" (docs/deviations.md)
COUNT = ["none", "one", "two", "three", "four", "five", "six", "seven", "eight"]
STATE = {code: name.title() for name, code in reversed(STATES.items())}   # the first name of each code wins; two later ones are misprints of the FBI
CUTS = {"source": "List", "state": "State", "gov_type": "Kind of place", "kind": "Kind of measure", "label": "New or renewed"}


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
    return (f"{head} On their own, {fresh.eff_left + fresh.eff_right:,.0f} close votes that played no part in the study say that a narrow yes to a new tax or bond changes home values "
            f"after three years by {percent(fresh)}. The study says {percent(study)}. The gap between the two is {percent(gap)}, and its interval {end}")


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


def verdicts(t, by: str = "headline") -> list[str]:
    return [f"- {name}: {credible(g)}" for name, g in judged(t).groupby(by, sort=False)]


def left_out(records) -> list[str]:
    """Lists and counties that hold too few defeats."""
    r = records[records["verdict"].str.startswith("set aside")]
    if r.empty:
        return ["Every list and every county in them shows its defeats.", ""]
    say = lambda x: f"{NAMES.get(x.source, x.source)}{'' if x.record == 'whole list' else f', {county(x.record)}'}: {x.lost:.0f} defeats in {x.measures:,.0f} questions, {x.close_passed:.0f} of {x.close_days:.0f} close votes won"
    return ["Left out because the record seems to lack defeats: " + "; ".join(say(x) for x in r.itertuples()) + f". With {len(records)} lists and counties to look at, a few would look like this by chance.", ""]


def county(code: str) -> str:
    g = load_govs()
    g = g[g["kind"].eq("county") & g["county_fips"].eq(str(code).zfill(5))]
    return re.sub(r"^County Of (.*)$", r"\1 County", g["name"].iloc[0].title()) if len(g) else f"county {code}"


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
    return ["## 1. Votes the study has never seen", "", agree_words(row(every, "fresh"), row(every, "study"), row(every, GAP), judged(tests).query("verdict == 'fails'")["check"].tolist()), "",
            f"Old and fresh votes together: {say(every, 'together')}.", "",
            f"Whether a question renews an old tax is not always printed. In all lists narrow losses are called renewals a little more often than narrow wins, and we found no cause. So the number is also shown with all renewals kept in, where no label matters. "
            f"Fresh votes: {say(OLD_TOO, 'fresh')}. The study: {say(OLD_TOO, 'study')}.", "",
            f"School bonds alone. Fresh votes: {say(school, 'fresh')}. The study: {say(school, 'study')}. Both together: {say(school, 'together')}.", "",
            f"Spending on building in the first year after a narrowly passed school bond, in percent of a year's budget. Fresh votes: {say(school, 'fresh', built)}. The study: {say(school, 'study', built)}. "
            f"Both together: {say(school, 'together', built)}.", "",
            "Where the fresh votes come from, and how many each step leaves:", "", table(lines, ["List", *[x[0].upper() + x[1:] for x in c.columns]]), "", *left_out(records),
            table([[w, s, *[cell(w, k, s) for k in ("fresh", "study", "together", GAP)]] for w, s in kinds], ["Votes", "What", "Fresh", "Study", "Together", "Gap"]), "",
            "Home values in percent, building in percent of a year's budget. In trials with winners drawn by lot, the interval of the fresh votes left out zero in 7 of 100 instead of 5. So it is a little too narrow.", "",
            "The five tests of the study on the fresh votes. The one that looks at some fifteen facts about the places at once raises too many false alarms in small samples. "
            "So wherever it raised one, the winners were drawn by lot 500 times to see how often chance does as much. With this few votes the tests notice only gross faults:", "", *verdicts(tests), *[x.replace("- ", "- school bonds, ", 1) for x in verdicts(bonds[~bonds["check"].str.startswith("the figure itself") & ~bonds["check"].str.contains(", votes of ")], "figure")], "",
            f"**After a narrow loss.** Of {t.loc['all', 'lost']:,.0f} fresh taxes and bonds that lost by less than five points, {t.loc['all', 'won_within_3_years']:.0%} were followed by a win for the same purpose within "
            f"three years ({t.loc['school districts', 'won_within_3_years']:.0%} in school districts, {t.loc['cities, towns and counties', 'won_within_3_years']:.0%} elsewhere). Some lists have gaps, so a few wins may have been missed.", "",
            "By list, state, kind and label. Questions that do not say whether they are new count as new, as in the study. These are small samples that decide nothing; one in twenty leaves out zero by chance alone.", "",
            table([[CUTS[r.by], NAMES.get(r.group, PLACES.get(r.group, r.group)), percent(r), f"{r.eff_left + r.eff_right:,.0f}"] for r in parts[parts["est"].notna()].assign(group=lambda d: d["group"].where(d["by"].ne("state"), d["group"].map(STATE))).itertuples()], ["Cut", "Votes", "Home values, 3 years", "Votes used"]), "",
            *(homes_part(read) if clear(row(every, GAP)) else [])]


WINDOWS = {"0.5 x chosen": "half the window", "0.75 x chosen": "three quarters of the window", "1 x chosen": "the window that the program chooses", "1.5 x chosen": "one and a half times the window", "2 x chosen": "twice the window"}
SAMPLES = {"no new-money vote in the three years before": "Only places without such a vote in the three years before", "with every list and year on file, whether or not it passed the fairness screen": "With the lists that the fairness screen sets aside"}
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
    chance = f"When winners are drawn by lot, {hits if hits else 'none'} of {lot['draws']:,.0f} draws {'gives' if hits == 1 else 'give'} a number this far from zero."
    bar = f"The bar: {word} zero with an interval that leaves out zero in every row, and less than once in 100 draws by lot. "
    if not rest and lot["as_far_from_zero"] < 0.01:
        return bar + f"**It clears the bar.** {chance}"
    if not rest:
        return bar + f"**It clears the bar in every row, but not by lot.** {chance}"
    return bar + (f"**It does not clear the bar in every row.** In {len(clears)} of {len(runs)} rows the interval leaves out zero. It holds zero here: " + "; ".join(f"{name[0].lower() + name[1:] if not name.startswith('Zillow') else name}, {say(r)}" for name, r in rest) + ". "
                  + (f"The number itself lies {word} zero in every row. " if not turned else f"The number itself changes its sign here: {'; '.join(turned)}. ") + chance)


def run_table(heads, runs, say) -> str:
    return table([[name, say(r), "yes" if clear(pd.Series(r)) else "no", f"{r['eff_left'] + r['eff_right']:,.0f}"] for name, r in runs], [heads[0], heads[1], "Leaves out zero", "Votes used"])


def by_year(t, say) -> str:
    return table([[("the year of the vote" if r["at"] == 0 else f"{abs(int(r['at']))} years {'before' if r['at'] < 0 else 'after'}".replace("1 years", "1 year")), say(r), f"{r['eff_left'] + r['eff_right']:,.0f}"] for r in t.to_dict("records") if r["est"] == r["est"]],
                 ["When", "Effect and 95% interval", "Votes used"])


def homes_part(read) -> list[str]:
    """How firm is the number of the fresh votes, and where does it come from?"""
    c, more, marks, years, mix = (read(f"why_{x}") for x in ("checks", "more", "yardsticks", "years", "same_mix"))
    lot = read("why_lot").iloc[0]
    say = lambda r: f"{num(r['est'], 'hv')} ({num(r['lo'], 'hv')} to {num(r['hi'], 'hv')})"
    pick = lambda check: more[more["check"].eq(check)]
    window = pick("window").set_index("detail")
    runs = study_runs(c) + [(f"Votes within {window.loc[x, 'h']:.1f} points of the line, as in the study", window.loc[x]) for x in window.index if x.startswith("fresh votes")]
    runs += weakest(pick("without one list"), lambda r, n: f"Without one list: the weakest of {n} runs, without {NAMES.get(r['detail'], r['detail'])}")
    runs += [("Without the ten places that move it most", r) for _, r in pick("without the places that move it most").iterrows()]
    runs += [(YARDSTICKS[r["index"]], r) for _, r in marks.iterrows() if r["index"] in YARDSTICKS]
    runs += [("The change in the county's other places taken into account", r) for _, r in pick("other yardstick").iterrows()]
    study = window.loc[next(x for x in window.index if x.startswith("the study"))]
    wide, narrow = (next(r for name, r in runs if w in name) for w in ("(twice", "(half"))
    m = mix.set_index("detail")
    whole = m.loc["states, kinds, years and sizes"]
    alike = whole["lo"] <= lot["number"] <= whole["hi"]
    return ["### How firm is that?", "",
            "Nobody expected this number. So after it had been seen, and before anything else was computed, a list of checks was written down, with a bar for calling the number firm ([plan](extra_sources_plan.md), \"After the new votes had disagreed\"). " + firm(runs, lot, say), "",
            f"How large it is depends on how close a vote must be to count: {num(narrow['est'], 'hv')} with the votes within {narrow['h']:.1f} points of the line, {num(wide['est'], 'hv')} with those within {wide['h']:.1f}.", "",
            run_table(["Fresh votes", "Home values, 3 years"], runs, say), "",
            "Parts of the votes. They do not count for the bar, because each part is small:", "",
            run_table(["Fresh votes", "Home values, 3 years"], [(f"Votes of {r['detail'].replace('-', ' to ')}", r) for _, r in c[c["check"].eq("period")].iterrows()] + [(PARTS[r["index"]], r) for _, r in marks.iterrows() if r["index"] in PARTS], say), "",
            "**When the gap opens.** Year by year, without taking the trend before the vote into account:", "", by_year(years, say), "",
            f"**Is it the kind of vote?** The fresh votes come from other states, kinds of places and years than the study's. So the study's votes were weighted until they had the same mix of states, bonds and taxes, kinds of places, years and sizes. They then say {say(whole)}. "
            + ("That interval also holds the number of the fresh votes, so the mix may explain the gap. " if alike else "So the mix does not explain the gap. ")
            + f"But after the weighting they are worth only some {whole['worth']:,.0f} votes, because the study has few votes in some of these states. With the states alone matched it is {say(m.loc['states alone'])}, with kinds, years and sizes alone {say(m.loc['kinds, years and sizes'])}. "
            f"The study's votes with the window of the fresh ones ({study['h']:.1f} points): {say(study)}.", ""]


def scores_part(read) -> list[str]:
    """The same for the test scores in the first four years after a school bond."""
    c, more, years, lot = read("why_scores_checks"), read("why_scores_more"), read("why_scores_years"), read("why_scores_lot").iloc[0]
    say = lambda r: f"{num(r['est'], digits=2)} ({num(r['lo'], digits=2)} to {num(r['hi'], digits=2)})"
    d = more.set_index("detail")
    runs = study_runs(c) + [("Reading alone", d.loc["reading"]), ("Math alone", d.loc["math"]), ("Scores before the vote held constant", d.loc["years 3 to 2 before the vote"])]
    pupils = d.loc["number of pupils tested, percent, years 1 to 4"]
    return ["### How firm is that?", "",
            "This was not expected either, so it went through the same kind of list, written down before the checks were run ([plan](extra_sources_plan.md), \"The test scores after school bonds\"). " + firm(runs, lot, say), "",
            run_table(["Old and fresh votes together", "Test scores, years 1 to 4"], runs, say), "",
            f"The study's votes alone: {say(d.loc[chr(39).join(['the study', 's votes'])])}. The fresh votes alone: {say(d.loc['the fresh votes'])}; they are few. "
            f"The number of pupils tested changes by {num(pupils['est'], digits=1)} percent ({num(pupils['lo'], digits=1)} to {num(pupils['hi'], digits=1)}).", "",
            "**Year by year:**", "", by_year(years, say), ""]


def second_table(a) -> str:
    part = lambda x: "" if x != x else f"{x:.0%}"
    return table([[NAMES.get(r.source, r.source), f"{r.votes:,.0f}", f"{r.other_winner:.0f}", f"{r.of_them_wrong_winner:.0f}", f"{r.other_winner_not_traced:.0f}", part(r.within_a_tenth), part(r.within_a_point), f"{r.close:,.0f}", f"{r.close_other_winner:.0f}"]
                  for r in a.itertuples()],
                 ["List", "Votes with a second record", "Other winner", "Of these, our list is wrong", "Not traced", "Yes share within 0.1 point", "Within 1 point", "Votes within 5 points of the line", "Other winner there"])


def looked_up_words(t) -> list[str]:
    """The votes whose official count was looked for one by one: the nearest ones, and close ones in places of several counties."""
    def found(t):
        asked, found, other, wrong = (int(t[c].sum()) for c in ("asked", "found", "other_winner", "wrong_winner"))
        each = "; ".join(f"{NAMES.get(r.source, r.source)}: found for {r.found} of {r.asked}, {r.wrong_winner} wrong" for r in t.itertuples())
        return asked, (f"We found it for {found}, and the study has the wrong winner in {wrong} of these ({each})." + (f" In {other - wrong} more the winner differs too, and it could not be settled who is right." if other > wrong else ""))
    near, several = (found(t[t["picked"].eq(x)]) for x in ("nearest", "several"))
    return [f"**The nearest votes.** Right at the line a small slip can name the wrong winner. {near[0]} votes of the study within half a point of the line were counted only by an association or by LandVote. We looked for the official count of each. {near[1]}", "",
            f"**Places in several counties.** A list can lack the votes of one county. That can turn a winner farther from the line, too. So we also looked up {several[0]} votes up to three points from the line, in places that reach into a second county. {several[1]}", "",
            "All of these were picked because they are close, so they are not in the numbers above.", ""]


def records_part(read) -> list[str]:
    a, m = read("second_records"), read("second_records_main").set_index("votes_used")
    a = a.sort_values("votes", ascending=False)
    extra, a = a[~a["in_study"].astype(bool)], a[a["in_study"].astype(bool)]
    total, other, wrong, right, unsettled = (int(x) for x in read("second_records_total")[["votes", "other_winner", "wrong_winner", "right_winner", "not_settled"]].iloc[0])
    enough = a[a["votes"] >= 30]
    bad = enough[enough["of_them_wrong_winner"] > 0.01 * enough["votes"]]
    open_ = enough[(enough["of_them_wrong_winner"] + enough["other_winner_not_traced"] > 0.01 * enough["votes"]) & ~enough.index.isin(bad.index)]
    differ, alone, lacking = m.iloc[1:3], m.iloc[3], m.iloc[4]
    moves = lambda r: "moves by more than that mark" if r.worth_saying else f"moves by {num(r.moves_by, 'raw', 2)} points"
    out = ["## 2. Are the study's vote lists right?", "",
           f"**{total:,} votes of the study were found in a second record.** The winner is the same in {'every one' if not other else f'all but {other:,}'} of them. "
           + (f"For these we looked at the originals: the study is wrong in {wrong:,} and right in {right:,}" + (f", and {unsettled:,} could not be settled" if unsettled else "") + ". " if other else "")
           + (f"Lists with more than one wrong winner in a hundred: {', '.join(NAMES.get(s, s) for s in bad['source'])}." if len(bad) else "" if len(open_) else "No list has more than one wrong winner in a hundred.")
           + (f" Not settled, because the differences could not all be traced: {', '.join(NAMES.get(s, s) for s in open_['source'])}." if len(open_) else "")
           + " (Lists with fewer than 30 such votes are not judged.) Some votes stand in two or three lists of the study, so the rows below add up to more.", "",
           second_table(a), "",
           *(["The extra lists, held against other records in the same way:", "", second_table(extra), ""] if len(extra) else []),
           "What this does to the main number, in percent:", "",
           table([[name[0].upper() + name[1:], percent(r, "raw"), "" if i == 0 else num(r.moves_by, "raw", 2)] for i, (name, r) in enumerate(m.iterrows())], ["Votes used", "Home values, 3 years", "Moves by"]), "",
           f"{int(differ['votes_changed'].iloc[0]):,} votes differ by more than 0.1 point between the two records. "
           + ("**That moves the main number by more than half of its error bar.**" if differ["worth_saying"].astype(bool).any() else "That does not move the main number by more than half of its error bar (0.4 points), the mark set in the plan."), "",
           *looked_up_words(read("second_records_looked_up")),
           f"The school boards associations of Ohio and Oregon often print the count of election night. {int(alone.votes_changed):,} of their votes came within half a point of the line, and nobody else confirms them. Without them the main number {moves(alone)}. "
           f"{int(lacking.votes_changed):,} close votes lie in places of several counties, come from lists that can lack a county, and have no second record either. Without them it {moves(lacking)}.", ""]
    return out


def later_part(read) -> list[str]:
    t, tests, crashes = read("later"), read("later_tests"), read("side_crashes")
    row = lambda who, what: next(t[t["sample"].eq(who) & t["what"].str.startswith(what)].itertuples())
    good = lambda who, head: credible(judged(tests[tests["sample"].eq(who) & tests["headline"].eq(head)]))
    out = ["## 3. Test scores", ""]
    for years, y in (("years 1 to 4", "score_1to4"), ("years 5 to 8", "score_5to8")):
        r = row("school bonds", f"test scores, {years}")
        held = "" if missing(r) else f" The published study finds +{PUBLISHED[y]:.2f}; our interval {'holds' if r.holds_published in (True, 'True') else 'leaves out'} that. The five tests: {good('school bonds', 'Test scores, ' + years)}."
        out += [f"- {change_words(f'After a narrowly passed school bond, {years}', r, '')}{held}"]
    cells = lambda d, digits: [[r.sample, r.what, f"{num(r.est, digits=digits)} ({interval(r, digits=digits)})", f"{r.smallest_detectable:.{digits}f}", f"{r.eff_left + r.eff_right:,.0f}"] for r in d.itertuples() if r.est == r.est]
    scores, police, alcohol = t["what"].str.startswith("test scores"), t["sample"].str.endswith("police"), t["sample"].eq(ALCOHOL)
    heads = ["Votes", "What", "Effect and 95% interval", "Smallest effect it could see", "Votes used"]
    r = row("new money for police", "full-time officers, years 1")
    crime, crime_before = (row(ALCOHOL, f"violent crimes per 1,000 residents, years {y}") for y in ("1", "6"))
    return out + ["", "In the spread between the districts of a state. 0.1 would lift a middle district past about 4 in 100 others.", "", table(cells(t[scores], 2), heads), "",
                  *(scores_part(read) if clear(row("school bonds", "test scores, years 1 to 4")) else []),
                  "## 4. Police", "", f"{change_words('Full-time officers in years 1 to 3 after a narrowly passed tax or bond for police', r, ' percent')}" + ("" if missing(r) else f" The five tests: {good('new money for police', 'Full-time officers, years 1 to 3')}."), "",
                  table(cells(t[police], 1), heads), "", "In percent of the average of before and after, less the state's average change. A force that closes leaves the FBI's tables, and so does one that only stops reporting. "
                  "The row with closed forces counts a force of fewer than ten officers as closed if it leaves officers and crimes for good while the rest of its state's list stays. Some of these may only have stopped reporting, so it is a rough check. "
                  "The FBI's books of 2004 to 2009 are closed to programs. So outside California officers can be followed only after votes of 1997 to 2001 and 2012 to 2017. The rows on the years before a vote also hold votes of other years.", "",
                  "## 5. Alcohol sales", "", f"{change_words('Violent crimes per 1,000 residents and year in years 1 to 3 after a place narrowly allowed the sale of alcohol, or more kinds of it', crime, '')} The usual number is "
                  f"{crime.usual:.1f}.{also_before(crime, crime_before)} Added late and meant as a hint: nothing is decided here.", "",
                  table([[c[1], f"{r.usual:.1f}", *c[2:]] for c, r in zip(cells(t[alcohol], 2), t[alcohol & t["est"].notna()].itertuples())], ["What", "Usual number", *heads[2:]]), "",
                  "For crimes, places count by their residents, 3,000 at most. The rows on road deaths repeat the study's own numbers with the fresh votes added, so there places count up to 100,000 residents as in the study. "
                  "In trials with winners drawn by lot those intervals left out zero in 10 to 12 of 100, not 5, so they are too narrow.", "",
                  "Texas counts all crashes by city, not only the deadly ones. So there the question can be asked with more crashes, though with fewer votes. Years in which a city's police "
                  "clearly sent in too few reports are left out; the rows that count every year stand beside them.", "",
                  table([[c[1], f"{r.usual:.1f}", *c[2:]] for c, r in zip(cells(crashes, 2), crashes[crashes["est"].notna()].itertuples())], ["What", "Usual number", *heads[2:]]), ""]


def side_part(read) -> list[str]:
    t = read("side_who_lives_there")
    main = t[t["q"].notna()]
    found = main[main["q"] < 0.05]
    before = t[t["what"].str.endswith(BEFORE)].assign(what=lambda d: d["what"].str.replace(f"three {BEFORE}", "year 3")).set_index(["sample", "what"])
    cells = [[r.sample, r.what, f"{num(r.est, digits=1)} ({interval(r, digits=1)})", f"{r.smallest_detectable:.1f}", "" if r.q != r.q else f"{r.q:.2f}", f"{r.eff_left + r.eff_right:,.0f}"] for r in t[t["est"].notna()].itertuples()]
    return ["## 6. Who lives and works there", "",
            ("None of these numbers stands out" if found.empty else "What stands out: " + "; ".join(f"{r.what} after {r.sample}, {num(r.est, digits=1)} percent ({interval(r, digits=1)})" + (" (it had moved before the vote too, so this says little)" if also_before(r, before.loc[(r.sample, r.what)]) else "") for r in found.itertuples()))
            + f" (smallest q-value {main['q'].min():.2f} among {len(main)} comparisons). Added late and meant as a hint.", "",
            table(cells, ["Votes", "What", "Change in percent and 95% interval", "Smallest effect it could see", "q-value", "Votes used"]), "",
            "In percent, from the year before the vote to three years after it, less the state's average change. The numbers come by ZIP area, which is often wider than the place that voted. So an effect inside a small place would show up weaker here. "
            "The tax files of some years do not exist. For votes of 2000, 2001, 2004 and 2008 the incomes and returns of the year before were filled in from the years around it, which can hide up to a tenth of an effect. "
            "About one job in twenty belongs to a firm whose ZIP code is not known and is missing here.", ""]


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


def casino_words(r, said: str) -> str:
    out = "The casinos test the method. Over a thousand places in Pennsylvania refused them, and hardly any were built, so refusing should make no difference. "
    if r["est"] != r["est"]:
        return out + "But too few places could be compared to say so."
    if r["lo"] <= 0 <= r["hi"]:
        return out + f"None shows: {said}. One of {r['smallest_detectable']:.1f} percent would have been noticed four times in five, a smaller one less often."
    return out + f"But one shows: {said}. **So the method does not work well here, and the other rows deserve little trust.** (By chance alone this would happen in about 8 of 100 tries.)"


def rules_part(read) -> list[str]:
    t = read("rules")
    say = lambda r, a="": f"{num(r[f'est{a}'], digits=2 if r['scale'] else 1)} ({num(r[f'lo{a}'], digits=2 if r['scale'] else 1)} to {num(r[f'hi{a}'], digits=2 if r['scale'] else 1)})"
    t["scale"] = ~t["outcome"].str.contains("percent")                                   # new homes and test scores come in small units
    t["who"] = t["who"].fillna("")
    main = [[r["name"], r["outcome"], *(["", "", ""] if r["est"] != r["est"] else [say(r), say(r, "_before"), num(r["smallest_detectable"], digits=2 if r["scale"] else 1).lstrip("+")]), f"{'fewer than 30' if r['est'] != r['est'] else format(r['n_matched'], ',')} of {r['chose']:,}",
             "" if r["q"] != r["q"] else f"{r['q']:.2f}", r["reading"]] for r in t[t["decides"]].to_dict("records")]
    rest = [[r["name"] + (f", {r['who']}" if r["who"] else ""), r["outcome"], say(r), say(r, "_before"), f"{r['n_matched']:,}"] for r in t[~t["decides"] & t["est"].notna()].to_dict("records")]
    plain = [[r["name"], say(r), f"{num(r['unmatched_est'], digits=2 if r['scale'] else 1)} ({num(r['unmatched_lo'], digits=2 if r['scale'] else 1)} to {num(r['unmatched_hi'], digits=2 if r['scale'] else 1)})"] for r in t[t["decides"] & t["est"].notna()].to_dict("records")]
    casino = t[t["rule"].eq("casino_refused") & t["decides"]].iloc[0]
    return ["## 7. Rules that places chose without a vote we could use", "",
            "There is no coin flip here. Places that took up a rule are compared with up to three places of the same state and kind that did not, and that had a similar size, similar home values and a similar trend. "
            "In this study that method gave the same answer as close votes only on an easy test. So nothing here is a finding. The intervals let all places of a county move together, because neighbors share a housing market. "
            "In trials on made-up lists they left out zero in 7 or 8 of 100 cases instead of 5, and in 13 for New Jersey alone, which has only 21 counties.", "",
            "What a \"no\" means differs. For cannabis shops, casinos and the school week a state's list names every place. For smoke-free bars, parking, zoning and public networks "
            "the lists name only places that have the rule. The others are places *not known* to have it, and some of them may. That pulls a difference toward zero. "
            "The list of public networks holds only those that still exist, so that row speaks of networks that lasted.", "",
            rules_words(t, say), "",
            table(main, ["Rule", "What was measured", "Difference and 95% interval", "The same before the rule (should be zero)", "Smallest difference it could see", "Places with a look-alike", "q-value", "Reading"]), "",
            casino_words(casino, say(casino)), "",
            "How much the look-alikes matter: the same number when all places of the state and kind are compared.", "",
            table(plain, ["Rule", "Next to look-alikes", "Next to all others"]), "", "Also computed. Rows on the same rule share many of their look-alikes, so they are not separate pieces of evidence. The smaller parking reforms say little: for more than half of them no text backs "
            "the day on the list. For cannabis shops the day is the deadline that the law set, not the opening of a shop. California, Oregon and Washington opened zoning in all their cities by laws of their own, so zoning "
            "is shown once more without them:", "",
            table(rest, ["Rule", "What was measured", "Difference and 95% interval", "The same before the rule (should be zero)", "Places with a look-alike"]), ""]


def main(argv=None) -> str:
    ap = argparse.ArgumentParser()
    ap.add_argument("--blind", action="store_true")
    a = ap.parse_args(argv)
    folder = RESULTS / "extra" / ("blind" if a.blind else "real")
    read = lambda name: pd.read_csv(folder / f"{name}.csv")
    out = ["# The extra sources: what they show", "",
           "*Written by `python -m closecalls.extra.report` from the tables in `data/results/extra/" + folder.name + "`. What is computed, and what decides, was written down in [`extra_sources_plan.md`](extra_sources_plan.md) before "
           "the data were collected. All of it was added after the study's results were known. The study's own votes and numbers are unchanged. Intervals are 95%.*", "",
           *fresh_part(read), *records_part(read), *later_part(read), *side_part(read), *rules_part(read),
           "## 8. The data of the published study", "",
           "Not yet. The archive that holds them is closed for its winter break and expects to be back [in the week of 4 January 2027](https://support.dataverse.harvard.edu/status). "
           "What will be computed then is in the [plan](extra_sources_plan.md).", "",
           "## 9. Every source", "", "[`all_sources.md`](all_sources.md) lists every source that was ever tried and what became of it.", ""]
    text = "\n".join(out)
    if not a.blind:
        (ROOT / "docs" / "extra_sources.md").write_text(text)
    print(text)
    return text


if __name__ == "__main__":
    main()
