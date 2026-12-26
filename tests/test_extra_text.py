"""Every number about the extra sources that the README and the page quote must be the one in data/results/extra/real."""
import json

import pandas as pd
import pytest
from test_text import PAGE, README, rng, says, signed                      # noqa: F401  (says is the fixture)

from closecalls import site_data
from closecalls.analysis import RESULTS
from closecalls.geo import ROOT

FOLDER = RESULTS / "extra" / "real"
X = lambda name: pd.read_csv(FOLDER / f"{name}.csv")
ALL, SCHOOL, HV = "all new taxes and bonds", "school bonds", "home values, 3 years"
WORDS = "zero one two three four five six seven eight nine ten eleven twelve".split()
row = lambda t: next(t.itertuples())
both_sides = lambda r: r.lo < 0 < r.hi


def number(what, sample, spec=HV):
    n = X("fresh_numbers")
    return row(n[n["what"].eq(what) & n["sample"].eq(sample) & n["spec"].eq(spec)])


def around(name, what, **more):
    t = X(name)
    for column, value in {"what": what, **more}.items():
        t = t[t[column].str.startswith(value)]
    return row(t)


def test_the_later_votes(says):
    c = X("fresh_count").set_index("source").drop(index="total", errors="ignore")
    votes, close = int(c.iloc[:, -2].sum()), int(c.iloc[:, -1].sum())
    fresh, study, together, gap = (number(ALL, x) for x in ("fresh", "study", "together", "gap: fresh less study"))
    assert fresh.hi < 0 and gap.hi < 0 and both_sides(study) and both_sides(together)                    # "the two sets of votes disagree"
    lower = f"{abs(100 * fresh.est):.1f}% lower"
    says(f"collected {votes:,} more such votes, which the study had never used", README)
    says(f"{len(c)} new lists hold {votes:,} votes on new taxes and bonds that are not in the study, {close:,} of them within five points of the line", README)
    says(f"They gave us {votes:,} more votes on new taxes and bonds, {close:,} of them within five points of the line", PAGE)
    says(f"In {close:,} close votes collected later, home values are {lower} after a narrow yes", PAGE)
    says(f"no clear difference to home values three years later: {signed(100 * study.est)}% (95% interval {rng(study, 100)})", README)
    says(f"In the votes collected afterwards they are {lower} ({rng(fresh, 100)})", README)
    says(f"home values three years after a narrow yes are {lower} ({rng(fresh, 100)}). The gap to the study's own number is {signed(100 * gap.est)} points ({rng(gap, 100, 1, '')})", README)
    says(f"home values three years after a narrow yes are {lower} than after a narrow no (95% interval {rng(fresh, 100)}). "
         f"The number rests on {fresh.eff_left + fresh.eff_right:,.0f} close votes with known home values", PAGE)
    says(f"With all votes together the difference is {signed(100 * together.est)}% ({rng(together, 100)})")
    says(f"{signed(100 * study.est)}% home values three years after a narrow yes, compared with a narrow no, in the study's votes. Anything from {rng(study, 100)} fits", PAGE)
    says(f"{signed(100 * fresh.est)}% the same in votes that we collected afterwards ({rng(fresh, 100)})", PAGE)
    says(f"They give {signed(100 * fresh.est)}% where the study has {signed(100 * study.est)}%", README)
    built = number(SCHOOL, "fresh", "building, year 1")
    says(f"collected afterwards it is {built.est:.0f}% in the first year ({built.lo:.0f}% to {built.hi:.0f}%)", README)
    says(f"In the votes that we collected later it is {built.est:.0f}% ({built.lo:.0f}% to {built.hi:.0f}%)", PAGE)


def test_where_the_fall_sits_and_what_does_not_explain_it(says):
    t = X("closer_line").query("sample == 'fresh votes' and check == 'plain difference'").set_index("detail")
    one, rest = (t.loc[k] for k in ("within one point", "from one to five points"))
    assert one.hi < 0 and both_sides(rest)
    used = lambda r: f"{r.eff_left + r.eff_right:,.0f}"
    says(f"Among the {used(one)} votes within one point, winners did {abs(100 * one.est):.1f}% worse than losers. "
         f"Among the {used(rest)} votes from one to five points the difference is {signed(100 * rest.est)}% ({rng(rest, 100)})", README)
    homes = lambda what, index: around("around_homes", what, index=index, sample="fresh votes", when="three years after", window="chosen for each row")
    less, near = ({k: homes(what, k) for k in ("FHFA", "Zillow")} for what in ("the place less", "homes in the rest"))
    assert near["Zillow"].hi < 0 and both_sides(near["FHFA"]) and all(both_sides(r) for r in less.values())          # "by one of two indexes … measured against them no clear change"
    says("shows no clear change in either index (" + ", and ".join(f"{signed(100 * r.est)}%, {rng(r, 100)}" for r in less.values()) + ")", README)
    flawed = around("closer_errors", "", detail="also without") if "what" in X("closer_errors") else row(X("closer_errors").query("detail.str.startswith('also without')"))
    read = pd.read_csv(ROOT / "data" / "extra" / "readers_votes.csv")
    sixty = read["one_of_the_60"].astype(bool)
    bad = read[read["verdict"].ne("right")]
    assert sixty.sum() == 60 and not read["winner"].eq("wrong").any()
    says(f"In {WORDS[(bad['one_of_the_60'] & bad['verdict'].eq('wrong')).sum()]} something was wrong, though never the winner, and in {(bad['one_of_the_60'] & bad['verdict'].eq('open')).sum()} something could not be settled. "
         f"{WORDS[(~bad['one_of_the_60']).sum()].capitalize()} more such votes turned up beside them. Without all of these the number is still {signed(100 * flawed.est)}% ({rng(flawed, 100)})", README)
    says(f"Without those in which they found a mistake or an open question it is still {signed(100 * flawed.est)}%", PAGE)
    lot = X("why_lot").iloc[0]
    assert round(lot["as_far_from_zero"] * (lot["draws"] + 1) - 1) == 1                                  # one draw of 2,000
    says(f"Chance alone gives a number this far from zero about once in {lot['draws']:,.0f} tries")
    assert "about 1,100" in (ROOT / "docs" / "extra_sources_plan.md").read_text() + (ROOT / "docs" / "extra_sources.md").read_text()


def test_the_test_scores(says):
    t = X("later").set_index(["sample", "what"])
    first, then = (row(t.loc[[(SCHOOL, f"test scores, years {y}")]]) for y in ("1 to 4", "5 to 8"))
    pupils = next(x for x in X("around_scores").itertuples() if "counted by pupils" in x.what and x.when.startswith("years 1 to 4"))
    small, large = around("around_scores", "districts below"), around("around_scores", "districts above")
    marks = X("around_marks")
    assert first.hi < 0 and both_sides(then) and both_sides(pupils) and small.hi < 0 and both_sides(large)
    assert (marks.loc[marks["when"].str.startswith("years 1 to 4"), "hi"] < 0).all()                      # "new passing marks do not explain it"
    span = lambda r: rng(r, 1, 2, "")
    says(f"test scores are lower, by {abs(first.est):.2f} of the usual spread between the districts of a state ({span(first)})", README)
    says(f"counted by pupils, as in their study, it is {signed(pupils.est, 2)} ({span(pupils)})", README)
    says(f"no clear change ({signed(then.est, 2)}, {span(then)})")
    says(f"test scores are lower by {abs(first.est):.2f} of the usual spread between the districts of a state ({span(first)})", PAGE)
    says(f"Counted by pupils it is {signed(pupils.est, 2)} ({span(pupils)})", PAGE)


def test_second_records_police_and_rules(says):
    r, moves = X("second_records_total").iloc[0], X("second_records_main")["moves_by"]
    for start in ("For {:,.0f} of its votes we found a second record, made by someone else.", ):
        says(start.format(r.votes), README), says(start.format(r.votes).replace("record, made", "record made"), PAGE)
    says(f"The winner is the same in all but {r.other_winner:.0f}, and of these the study was wrong in {r.wrong_winner:.0f}")
    says(f"We also looked up {r.looked_up:.0f} close votes one by one. {r.wrong_winner_with_looked_up:.0f} votes in all are now known to name the wrong winner", README)
    says(f"With {r.looked_up:.0f} close votes that we looked up one by one, {r.wrong_winner_with_looked_up:.0f} wrong winners are known", PAGE)
    assert moves.abs().max() < 0.1                                                                       # "moves by less than 0.1 points"
    t = X("later").set_index(["sample", "what"])
    p = row(t.loc[[("new money for police", "full-time officers, years 1 to 3")]])
    says(f"number of officers ({signed(p.est, 0)}%, {rng(p, 1, 0)})", README), says(f"no clear change ({signed(p.est, 0)}%, {rng(p, 1, 0)})", PAGE)
    rules = X("rules")
    assert all(both_sides(x) for x in rules[rules["decides"].astype(bool) & rules["est"].notna()].itertuples())          # "none shows a clear difference"


def test_the_count_of_all_sources(says):
    n = pd.read_csv(ROOT / "data" / "extra" / "all_sources.csv")["fate"].value_counts()
    says(f"found {n.sum()} sources of local votes and other public data, and used {n['S']} of them", README)
    says(f"{n['X']} more are used below, and {n['H']} helped to check votes or labels. {n['N']} are open but not used, nearly all because they hold nothing that this study needs. "
         f"{n['C']} are closed to programs, {n['P']} need a person who signs up, pays or asks for permission, and {n['G']} are gone", README)
    says(f"found {n.sum()} sources of local votes and other public data. Afterwards we went through all of them. {n['S']} were already in the study, {n['X']} more are used in the later checks, and {n['H']} helped to check votes. "
         f"{n['N']} are open but not used, nearly all because they hold nothing that this study needs. The rest are closed to programs ({n['C']}), need a person who signs up, pays or asks ({n['P']}), or are gone ({n['G']})", PAGE)


def test_the_charts_of_the_later_votes_draw_the_tables():
    shown = json.loads((ROOT / "site" / "results.json").read_text())
    for r in shown["fresh"]:
        n = number(r["what"], r["sample"])
        assert [r[k] for k in ("est", "lo", "hi")] == pytest.approx([n.est, n.lo, n.hi], abs=1e-5)
    assert shown["closer"] == json.loads(json.dumps(site_data.closer())) and len(shown["closer"]) == 7
