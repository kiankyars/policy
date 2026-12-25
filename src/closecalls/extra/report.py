"""Write docs/extra_sources.md from the tables in data/results/extra, in words that were fixed before any result was seen.

    python -m closecalls.extra.report             from data/results/extra/real
    python -m closecalls.extra.report --blind     from the scrambled results, printed only, to test it
"""
from __future__ import annotations

import argparse

import pandas as pd

from ..analysis import RESULTS
from ..geo import ROOT
from ..power_note import table
from ..report import clear, credible, interval, num
from .fresh import GAP
from .later import ALCOHOL, PUBLISHED
from .sources import NAMES

PLACES = {"school_district": "school districts", "municipality": "cities, towns and villages", "county": "counties", "township": "townships"}
CUTS = {"source": "List", "state": "State", "gov_type": "Kind of place", "kind": "Kind of measure", "label": "New or renewed"}


def percent(r, y="hv") -> str:
    return f"{num(r.est, y)} ({interval(r, y)})"


def agree_words(fresh, study, gap) -> str:
    """The sentence that the plan's deciding number earns."""
    head = "**The fresh votes agree with the study.**" if not clear(gap) else "**The fresh votes disagree with the study.**"
    end = (f" The gap between the two is {percent(gap)}. Its interval holds zero. A true gap of less than about {num(gap.smallest_detectable, 'hv').lstrip('+')} would probably have gone unnoticed."
           if not clear(gap) else f" The gap between the two is {percent(gap)}, and its interval leaves out zero.")
    return (f"{head} On their own, {fresh.eff_left + fresh.eff_right:,.0f} close votes that played no part in the study say that a narrow yes to a new tax or bond changes home values "
            f"after three years by {percent(fresh)}. The study says {percent(study)}.{end}")


def change_words(what: str, r, unit: str, y: str = "") -> str:
    said = f"{num(r.est, y, 2 if not y else None)}{unit} (95% interval {interval(r, y, 2 if not y else None)})"
    return f"{what}: {'higher' if clear(r) > 0 else 'lower' if clear(r) < 0 else 'no clear change'}, {said}."


def verdicts(t, by: str = "headline") -> list[str]:
    t = t[t["verdict"].ne("not judged") & t["verdict"].notna() & t["verdict"].ne("")]
    return [f"- {name}: {credible(g)}" for name, g in t.groupby(by, sort=False)]


def fresh_part(read) -> list[str]:
    n, count, tests, bonds, parts, loss = (read(f"fresh_{x}") for x in ("numbers", "count", "tests", "school_tests", "parts", "after_a_loss"))
    row = lambda what, sample, spec="home values, 3 years": next(n[n["what"].eq(what) & n["sample"].eq(sample) & n["spec"].eq(spec)].itertuples())
    every, school = "all new taxes and bonds", "school bonds"
    c = count.set_index("source")
    last = c.columns[-2:]
    c = c[c[last[0]] > 0].sort_values(last[1], ascending=False)
    lines = [[NAMES.get(s, s), *[f"{x:,}" for x in r]] for s, r in zip(c.index, c.to_numpy())]
    lines.append(["**All**", *[f"**{x:,}**" for x in c.sum()]])
    specs = n.loc[n["sample"].ne(GAP), "spec"].unique()
    cell = lambda what, sample, spec: next((percent(r, r.y) for r in n[n["what"].eq(what) & n["sample"].eq(sample) & n["spec"].eq(spec)].itertuples()), "")
    kinds = [(w, s) for w in (every, school) for s in specs if cell(w, "study", s)]
    t = loss.set_index("places")
    return ["## 1. Votes the study has never seen", "", agree_words(row(every, "fresh"), row(every, "study"), row(every, GAP)), "",
            f"Old and fresh votes together say {percent(row(every, 'together'))}. For school bonds alone the fresh votes say {percent(row(school, 'fresh'))}, the study {percent(row(school, 'study'))}, "
            f"both together {percent(row(school, 'together'))}. Spending on building in the first year after a narrowly passed school bond, in percent of a year's budget: "
            f"{num(row(school, 'fresh', 'building, year 1').est, '', 0)} on the fresh votes ({interval(row(school, 'fresh', 'building, year 1'), '', 0)}), {num(row(school, 'study', 'building, year 1').est, '', 0)} on the study's "
            f"({interval(row(school, 'study', 'building, year 1'), '', 0)}).", "",
            "Where the fresh votes come from, and how many each step leaves:", "", table(lines, ["List", *[x[0].upper() + x[1:] for x in c.columns]]), "",
            table([[w, s, *[cell(w, k, s) for k in ("fresh", "study", "together", GAP)]] for w, s in kinds], ["Votes", "What", "Fresh", "Study", "Together", "Gap"]), "",
            "Home values in percent, building in percent of a year's budget.", "",
            "The five tests of the study on the fresh votes:", "", *verdicts(tests), *[x.replace("- ", "- school bonds, ", 1) for x in verdicts(bonds[~bonds["check"].str.startswith("the figure itself") & ~bonds["check"].str.contains(", votes of ")], "figure")], "",
            f"**After a narrow loss.** Of {t.loc['all', 'lost']:,.0f} fresh taxes and bonds that lost by less than five points, {t.loc['all', 'won_within_3_years']:.0%} were followed by a win for the same purpose within "
            f"three years ({t.loc['school districts', 'won_within_3_years']:.0%} in school districts, {t.loc['cities, towns and counties', 'won_within_3_years']:.0%} elsewhere).", "",
            "By list, state, kind and label. Questions that do not say whether they are new count as new, as in the study. These are small samples that decide nothing; one in twenty leaves out zero by chance alone.", "",
            table([[CUTS[r.by], NAMES.get(r.group, PLACES.get(r.group, r.group)), percent(r), f"{r.eff_left + r.eff_right:,.0f}"] for r in parts[parts["est"].notna()].itertuples()], ["Cut", "Votes", "Home values, 3 years", "Votes used"]), ""]


def records_part(read) -> list[str]:
    a, m = read("second_records"), read("second_records_main").set_index("votes_used")
    a = a.sort_values("votes", ascending=False)
    total, wrong = int(a["votes"].sum()), int(a["other_winner"].sum())
    bad = a[(a["of_them_wrong_winner"] > 0.01 * a["votes"]) & (a["votes"] >= 30)]
    moved = m[m["worth_saying"].astype(bool)]
    out = ["## 2. Are the study's vote lists right?", "",
           f"**{total:,} votes of the study were found in a second record.** The winner is the same in {'every one' if not wrong else f'{1 - wrong / total:.1%}'} of them. "
           + (f"Lists with more than one wrong winner in a hundred: {', '.join(NAMES.get(s, s) for s in bad['source'])}." if len(bad) else "No list has more than one wrong winner in a hundred."), "",
           table([[NAMES.get(r.source, r.source), f"{r.votes:,.0f}", f"{r.other_winner:.0f}", f"{r.of_them_wrong_winner:.0f}", f"{r.within_a_tenth:.0%}", f"{r.within_a_point:.0%}", f"{r.close:,.0f}", f"{r.close_other_winner:.0f}"]
                  for r in a.itertuples()],
                 ["List", "Votes with a second record", "Other winner", "Of these, our list is wrong", "Yes share within 0.1 point", "Within 1 point", "Votes within 5 points of the line", "Other winner there"]), "",
           "What this does to the main number, in percent:", "",
           table([[name[0].upper() + name[1:], percent(r, "raw"), "" if i == 0 else num(r.moves_by, "raw", 2)] for i, (name, r) in enumerate(m.iterrows())], ["Votes used", "Home values, 3 years", "Moves by"]), "",
           f"{int(m['votes_that_differ'].iloc[0]):,} votes differ by more than 0.1 point between the two records. "
           + ("**That moves the main number by more than half of its error bar.**" if len(moved) else "That does not move the main number by more than half of its error bar (0.4 points), the mark set in the plan."), ""]
    return out


def later_part(read) -> list[str]:
    t, tests, crashes = read("later"), read("later_tests"), read("side_crashes")
    row = lambda who, what: next(t[t["sample"].eq(who) & t["what"].str.startswith(what)].itertuples())
    good = lambda who, head: credible(tests[tests["sample"].eq(who) & tests["headline"].eq(head) & tests["verdict"].ne("not judged")])
    out = ["## 3. Test scores", ""]
    for years, y in (("years 1 to 4", "score_1to4"), ("years 5 to 8", "score_5to8")):
        r = row("school bonds", f"test scores, {years}")
        out += [f"- {change_words(f'After a narrowly passed school bond, {years}', r, '')} The published study finds +{PUBLISHED[y]:.2f}; our interval {'holds' if r.holds_published in (True, 'True') else 'leaves out'} that. "
                f"The five tests: {good('school bonds', 'Test scores, ' + years)}."]
    cells = lambda d, digits: [[r.sample, r.what, f"{num(r.est, digits=digits)} ({interval(r, digits=digits)})", f"{r.smallest_detectable:.{digits}f}", f"{r.eff_left + r.eff_right:,.0f}"] for r in d.itertuples() if r.est == r.est]
    scores, police, alcohol = t["what"].str.startswith("test scores"), t["sample"].str.endswith("police"), t["sample"].eq(ALCOHOL)
    heads = ["Votes", "What", "Effect and 95% interval", "Smallest effect it could see", "Votes used"]
    r = row("new money for police", "full-time officers, years 1")
    crime = row(ALCOHOL, "violent crimes per 1,000 residents, years 1")
    return out + ["", "In the spread between the districts of a state. 0.1 would lift a middle district past about 4 in 100 others.", "", table(cells(t[scores], 2), heads), "",
                  "## 4. Police", "", f"{change_words('Full-time officers in years 1 to 3 after a narrowly passed tax or bond for police', r, ' percent')} The five tests: {good('new money for police', 'Full-time officers, years 1 to 3')}.", "",
                  table(cells(t[police], 1), heads), "", "In percent of the average of before and after, less the state's average change.", "",
                  "## 5. Alcohol sales", "", f"{change_words('Violent crimes per 1,000 residents and year in years 1 to 3 after a place narrowly allowed the sale of alcohol, or more kinds of it', crime, '')} The usual number is "
                  f"{crime.usual:.1f}. Added late and meant as a hint: nothing is decided here.", "",
                  table([[c[1], f"{r.usual:.1f}", *c[2:]] for c, r in zip(cells(t[alcohol], 2), t[alcohol & t["est"].notna()].itertuples())], ["What", "Usual number", *heads[2:]]), "",
                  "Texas counts all crashes by city, not only the deadly ones. So there the question can be asked with more crashes, though with fewer votes. Years in which a city's police "
                  "clearly sent in too few reports are left out; the rows that count every year stand beside them.", "",
                  table([[c[1], f"{r.usual:.1f}", *c[2:]] for c, r in zip(cells(crashes, 2), crashes.itertuples())], ["What", "Usual number", *heads[2:]]), ""]


def side_part(read) -> list[str]:
    t = read("side_who_lives_there")
    main = t[t["q"].notna()]
    found = main[main["q"] < 0.05]
    cells = [[r.sample, r.what, f"{num(r.est, digits=1)} ({interval(r, digits=1)})", f"{r.smallest_detectable:.1f}", "" if r.q != r.q else f"{r.q:.2f}", f"{r.eff_left + r.eff_right:,.0f}"] for r in t[t["est"].notna()].itertuples()]
    return ["## 6. Who lives and works there", "",
            ("None of these numbers stands out" if found.empty else "What stands out: " + "; ".join(f"{r.what} after {r.sample}, {num(r.est, digits=1)} percent ({interval(r, digits=1)})" for r in found.itertuples()))
            + f" (smallest q-value {main['q'].min():.2f} among {len(main)} comparisons). Added late and meant as a hint.", "",
            table(cells, ["Votes", "What", "Change in percent and 95% interval", "Smallest effect it could see", "q-value", "Votes used"]), "",
            "In percent, from the year before the vote to three years after it, less the state's average change. The numbers come by ZIP area, which is often wider than the place that voted. So an effect inside a small place would show up weaker here.", ""]


def rules_part(read) -> list[str]:
    t = read("rules")
    say = lambda r, a="": f"{num(r[f'est{a}'], digits=2 if r['scale'] else 1)} ({num(r[f'lo{a}'], digits=2 if r['scale'] else 1)} to {num(r[f'hi{a}'], digits=2 if r['scale'] else 1)})"
    t["scale"] = ~t["outcome"].str.contains("percent")                                   # new homes and test scores come in small units
    t["who"] = t["who"].fillna("")
    main = [[r["name"], r["outcome"], *(["", "", ""] if r["est"] != r["est"] else [say(r), say(r, "_before"), num(r["smallest_detectable"], digits=2 if r["scale"] else 1).lstrip("+")]), f"{r['n_matched']:,} of {r['chose']:,}",
             "" if r["q"] != r["q"] else f"{r['q']:.2f}", r["reading"]] for r in t[t["decides"]].to_dict("records")]
    rest = [[r["name"] + (f", {r['who']}" if r["who"] else ""), r["outcome"], say(r), say(r, "_before"), f"{r['n_matched']:,}"] for r in t[~t["decides"] & t["est"].notna()].to_dict("records")]
    plain = [[r["name"], say(r), f"{num(r['unmatched_est'], digits=2 if r['scale'] else 1)} ({num(r['unmatched_lo'], digits=2 if r['scale'] else 1)} to {num(r['unmatched_hi'], digits=2 if r['scale'] else 1)})"] for r in t[t["decides"] & t["est"].notna()].to_dict("records")]
    hints = t[t["reading"].eq("a hint")]
    casino = t[t["rule"].eq("casino_refused") & t["decides"]].iloc[0]
    return ["## 7. Rules that places chose without a vote we could use", "",
            "There is no coin flip here. Places that took up a rule are compared with up to three places of the same state and kind that did not, and that had a similar size, similar home values and a similar trend. "
            "In this study that method gave the same answer as close votes only on an easy test. So nothing here is a finding. The intervals let all places of a county move together, because neighbors share a housing market.", "",
            ("None of the eight rules shows a clear difference." if hints.empty else "**Hints:** " + "; ".join(f"{r.name.lower()}, {r.outcome}: {say(r._asdict())}" for r in hints.itertuples()) + "."), "",
            table(main, ["Rule", "What was measured", "Difference and 95% interval", "The same before the rule (should be zero)", "Smallest difference it could see", "Places with a look-alike", "q-value", "Reading"]), "",
            f"The casinos test the method. Over a thousand places in Pennsylvania refused them, and hardly any were built, so refusing should make no difference: {say(casino)}. "
            + ("It does not." if casino["lo"] <= 0 <= casino["hi"] else "**It seems to, so the method does not work well here, and the other rows deserve little trust.**"), "",
            "How much the look-alikes matter: the same number when all places of the state and kind are compared.", "",
            table(plain, ["Rule", "Next to look-alikes", "Next to all others"]), "", "Also computed:", "",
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
