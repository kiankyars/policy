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
    says(f"collected {votes:,} more votes on new taxes and bonds, {close:,} of them within five points of the line. The study had never used them", README)
    says(f"{len(c)} new lists hold {votes:,} votes on new taxes and bonds that are not in the study, {close:,} of them within five points of the line", README)
    says(f"They gave us {votes:,} more votes on new taxes and bonds, {close:,} of them within five points of the line", PAGE)
    says(f"In {fresh.eff_left + fresh.eff_right:,.0f} close votes found later, home values are {lower} after a narrow yes", PAGE)
    says(f"The number rests on {fresh.eff_left + fresh.eff_right:,.0f} close votes with known home values", README)
    says(f"no clear difference to home values three years later: {signed(100 * study.est)}% (95% interval {rng(study, 100)})", README)
    says(f"In the votes collected afterwards they are {lower} ({rng(fresh, 100)})", README)
    says(f"home values three years after a narrow yes are {lower} ({rng(fresh, 100)}). The gap to the study's own number is {signed(100 * gap.est)} points ({rng(gap, 100, 1, '')})", README)
    says(f"home values three years after a narrow yes are {lower} than after a narrow no (95% interval {rng(fresh, 100)}). "
         f"The number rests on {fresh.eff_left + fresh.eff_right:,.0f} close votes with known home values", PAGE)
    says(f"With both sets together the difference is {signed(100 * together.est)}% ({rng(together, 100)})")
    says(f"{signed(100 * study.est)}% home values three years after a narrow yes, compared with a narrow no, in the study's votes. Anything from {rng(study, 100)} fits", PAGE)
    says(f"{signed(100 * fresh.est)}% the same in votes that we collected afterwards ({rng(fresh, 100)})", PAGE)
    says(f"They give {signed(100 * fresh.est)}% where the study has {signed(100 * study.est)}%", README)
    bonds = {k: number(SCHOOL, k) for k in ("fresh", "study", "gap: fresh less study")}
    assert both_sides(bonds["gap: fresh less study"])                                                    # "for school bonds alone the two sets do not disagree"
    says(f"For school bonds alone the two sets do not disagree: {signed(100 * bonds['fresh'].est)}% ({rng(bonds['fresh'], 100)}) in the later votes and {signed(100 * bonds['study'].est)}% ({rng(bonds['study'], 100)}) in the study's", README)
    says("For school bonds alone the two sets do not disagree", PAGE)
    assert set(X("fresh_tests")["verdict"].dropna()) <= {"passes", "not judged"}                         # "pass the five tests"
    built = number(SCHOOL, "fresh", "building, year 1")
    says(f"collected afterwards it is {built.est:.0f}% in the first year ({built.lo:.0f}% to {built.hi:.0f}%)", README)
    says(f"In the votes that we collected later it is {built.est:.0f}% ({built.lo:.0f}% to {built.hi:.0f}%), less than in the study's own", PAGE)
    assert number(SCHOOL, "gap: fresh less study", "building, year 1").hi < 0 and both_sides(number(SCHOOL, "fresh", "building, year 2"))       # "less than …", "for the second year they are too few to say"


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
    assert sixty.sum() == 60 and list(read.loc[read["winner"].eq("wrong"), "one_of_the_60"]) == [False]
    says(f"In {WORDS[(bad['one_of_the_60'] & bad['verdict'].eq('wrong')).sum()]} something was wrong, and in {(bad['one_of_the_60'] & bad['verdict'].eq('open')).sum()} something could not be settled. "
         f"No winner among the 60 is known to be wrong, but for {WORDS[(sixty & read['winner'].eq('open')).sum()]} it is open who won. {WORDS[(~bad['one_of_the_60']).sum()].capitalize()} more votes with such flaws turned up beside them, one of them with a wrong winner. Without all of these the number is still {signed(100 * flawed.est)}% ({rng(flawed, 100)})", README)
    says(f"Without those in which they found a mistake or an open question it is still {signed(100 * flawed.est)}%", PAGE)
    lot = X("why_lot").iloc[0]
    assert round(lot["as_far_from_zero"] * (lot["draws"] + 1) - 1) == 1                                  # one draw of 2,000
    says(f"If the votes did nothing at all, one this far from zero would come up about once in {lot['draws']:,.0f} tries", README)
    says(f"If the votes did nothing at all, a number this far from zero would come up about once in {lot['draws']:,.0f} tries", PAGE)


def test_the_fall_does_not_go_away(says):
    """The fall is not firm, but it is a fall in every way of computing it, and the texts say both."""
    from closecalls.extra.report import bar_rows
    ways, fresh, more = bar_rows(X), number(ALL, "fresh"), X("why_more")
    weak = [x for _, x in ways if abs(x["est"]) < abs(fresh.est) / 2]
    assert all(x["est"] < 0 for _, x in ways) and [name for name, x in ways if x["lo"] < 0 < x["hi"]] == ["Zillow's city index alone"]
    says(f"We listed {len(ways)} ways to compute the number, and all of them give a fall")
    says(f"{WORDS[len(weak)].capitalize()} of them give less than half as much", README), says(f"though {WORDS[len(weak)]} give less than half as much", PAGE)
    study_window, county = row(more[more["detail"].eq("fresh votes, the study's window")]), row(more[more["check"].eq("other yardstick")])
    assert round(study_window.h) == 9
    says(f"{signed(100 * study_window.est)}% ({rng(study_window, 100)}) with the votes within nine points, as in the study, and {signed(100 * county.est)}% ({rng(county, 100)}) against places of the same kind in the same county", README)
    alike = X("closer_alike").set_index(["sample", "check"])
    new, old = (alike.loc[(k, "counties with votes of both sets near the line")] for k in ("fresh votes", "the study's votes"))
    says(f"in the {int(new.cells)} counties with close votes of both sets the later ones give {signed(100 * new.est)}% ({rng(new, 100)}) and the study's {signed(100 * old.est)}% ({rng(old, 100)})", README)
    assert X("closer_alike_lot")["as_far_from_zero"].iloc[0] > 0.05                                      # "votes of the same state and year … no clear difference"


def test_what_would_settle_it(says):
    votes, strength = X("settle_votes"), X("settle_strength").set_index(["last", "true_fall"])
    first, last = votes.iloc[0], votes.iloc[-1]
    tries = lambda v, fall, what: int(100 * strength.loc[(v["last"], fall), what] + 0.5)
    assert first["over_at_the_end_of"] == 2027 and last["over_at_the_end_of"] == 2029 and votes["known_already"].eq(0).all()
    says(f"{first.close_votes:,.0f} close votes up to the end of 2024, to be tried at the end of 2027, and {last.close_votes:,.0f} up to November 2026, at the end of 2029", README)
    says(f"A true fall of 3% would be confirmed in {tries(first, 0.03, 'confirmed')} of 100 tries the first time and in {tries(last, 0.03, 'confirmed')} the second. If home values do not fall at all, "
         f"the test will speak against such a fall in {tries(first, 0.0, 'speaks_against_3')} and {tries(last, 0.0, 'speaks_against_3')} of 100", README)
    says(f"for {first.close_votes:,.0f} close votes whose three years are over at the end of 2027 and {last.close_votes:,.0f} at the end of 2029. "
         f"It is a small test: a true fall of 3% would be confirmed the second time in {tries(last, 0.03, 'confirmed')} of 100 tries", PAGE)


def test_the_last_votes(says):
    """The plan fixed what may be said in each case before any of these votes had been read."""
    n, c = X("last_numbers").query("spec == @HV").set_index("sample"), X("last_count").set_index("source")
    alone, together, gap, every = (n.loc[k] for k in ("last", "fresh and last", "gap: fresh and last less study", "all three"))
    votes, close = int(c.iloc[:, -2].sum()), int(c.iloc[:, -1].sum())
    few = both_sides(alone) or X("last_lot")["as_far_from_zero"].iloc[0] > 0.05                         # the plan: the interval alone is not enough with so few votes
    says(f"They gave {votes:,} more such votes, {close:,} of them within five points of the line")
    says(f"Alone they are too few to say anything ({signed(100 * alone.est)}%, {rng(alone, 100)}, from {alone.eff_left + alone.eff_right:,.0f} close votes with known home values)" if few else
         f"Alone they say {signed(100 * alone.est)}% ({rng(alone, 100)}), {'below' if alone.hi < 0 else 'above'} zero, but they are few")
    other, flawed = n.loc["gap: last less fresh"], X("last_few_votes").set_index(["sample", "detail"]).loc[("fresh and last", "without the votes in which something is wrong")]
    if not both_sides(other):                                                                           # nobody had planned these two: readers computed them when the numbers were known
        says(f"they do not agree with the other later votes: they lie {abs(100 * other.est):.1f} points {'higher' if other.est > 0 else 'lower'} ({rng(other, 100, 1, '')})")
    if not both_sides(gap) and flawed["gap_lo"] < 0 < flawed["gap_hi"]:
        says(f"But that hangs on a few votes. Without the {flawed['left_out']:.0f} in which a reader found a mistake it is {signed(100 * flawed['est'])}% ({rng(flawed, 100)}), and the gap to the study holds zero")
    says(f"With them the later votes together say {signed(100 * together.est)}% ({rng(together, 100)})")
    says("the two sets no longer clearly disagree" if both_sides(gap) else "they still disagree with the study")
    says(f"All votes of the three sets together say {signed(100 * every.est)}% ({rng(every, 100)})")


def test_the_last_votes_stand_apart():
    """They change nothing in the numbers that were known before them, and none of them is in the study or in a fresh list."""
    old, new = X("fresh_numbers").query("what == @ALL and spec == @HV").set_index("sample"), X("last_numbers").query("spec == @HV").set_index("sample")
    for sample in ("fresh", "study"):
        assert old.loc[sample, ["n", "est", "lo", "hi"]].astype(float).tolist() == pytest.approx(new.loc[sample, ["n", "est", "lo", "hi"]].astype(float).tolist(), abs=1e-9)
    votes = ROOT / "data" / "interim" / "extra" / "last_real.parquet"
    if votes.exists():
        from closecalls.extra.fresh import load_extra, may_be_known
        from closecalls.panel import load_votes
        last = pd.read_parquet(votes)
        for known in (load_votes(), load_extra()):                                      # by place, day and counts: the ids of two lists never match
            assert not may_be_known(last, known).any()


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
    says(f"Counted by pupils, as in their study, it is {signed(pupils.est, 2)} ({span(pupils)})", README)
    says(f"no clear change ({signed(then.est, 2)}, {span(then)})")
    says(f"test scores are lower by {abs(first.est):.2f} of the usual spread between the districts of a state ({span(first)})", PAGE)
    says(f"Counted by pupils it is {signed(pupils.est, 2)} ({span(pupils)})", PAGE)


def test_second_records_police_and_rules(says):
    r, moves = X("second_records_total").iloc[0], X("second_records_main")["moves_by"]
    for start in ("For {:,.0f} of its votes we found a second record, made by someone else.", ):
        says(start.format(r.votes), README), says(start.format(r.votes).replace("record, made", "record made"), PAGE)
    says(f"The winner is the same in all but {r.other_winner:.0f}, and of these the study was wrong in {r.wrong_winner:.0f}")
    looked = X("second_records_looked_up")
    says(f"({r.used_before:,.0f} of the records had already helped to mend our lists, so they could hardly show a mistake. {r.books:,.0f} are books of a state on taxes and debts.", README)
    says(f"{r.used_before:,.0f} of the records had already helped to mend the lists, so they could hardly show a mistake", PAGE)
    says(f"We also looked up {r.looked_up:.0f} close votes one by one, found out who had won in {looked['found'].sum()} of them, and the study was wrong in {WORDS[looked['wrong_winner'].sum()]}. "
         f"Counting each once, {r.wrong_winner_with_looked_up:.0f} votes are now known to name the wrong winner", README)
    says(f"With {r.looked_up:.0f} close votes that we looked up one by one, {r.wrong_winner_with_looked_up:.0f} wrong winners are known", PAGE)
    assert moves.abs().max() < 0.1                                                                       # "moves by less than 0.1 points"
    t = X("later").set_index(["sample", "what"])
    p = row(t.loc[[("new money for police", "full-time officers, years 1 to 3")]])
    says(f"number of officers ({signed(p.est, 0)}%, {rng(p, 1, 0)})", README), says(f"no clear change ({signed(p.est, 0)}%, {rng(p, 1, 0)})", PAGE)
    crimes, many = row(t.loc[[("new money for police", "violent crimes, years 1 to 3")]]), row(X("around_crimes").query("what.str.startswith('places with at least 30')"))
    assert crimes.lo > 0 and both_sides(many)
    says(f"Violent crimes come out {crimes.est:.0f}% higher ({crimes.lo:.0f}% to {crimes.hi:.0f}%)")
    says(f"in places with at least 30 such crimes a year there is no clear change ({signed(many.est, 0)}%, {rng(many, 1, 0)})")
    rules = X("rules")
    assert all(both_sides(x) for x in rules[rules["decides"].astype(bool) & rules["est"].notna()].itertuples())          # "none shows a clear difference"


def test_the_count_of_all_sources(says):
    n = pd.read_csv(ROOT / "data" / "extra" / "all_sources.csv")["fate"].value_counts()
    says(f"So far we have found {n.sum()} sources of local votes and other public data. The study used {n['S']} of them", README)
    says(f"{n['X']} more are used below, and {n['H']} helped to check votes or labels. {n['N']} are open but not used, nearly all because they hold nothing that this study needs. "
         f"{n['C']} are closed to programs, {n['P']} need a person who signs up, pays or asks for permission, and {n['G']} are gone or were never found", README)
    says(f"So far we have found {n.sum()} sources of local votes and other public data, and we went through all of them. {n['S']} were already in the study, {n['X']} more are used in the later checks, and {n['H']} helped to check votes. "
         f"{n['N']} are open but not used, nearly all because they hold nothing that this study needs. The rest are closed to programs ({n['C']}), need a person who signs up, pays or asks ({n['P']}), or are gone or were never found ({n['G']})", PAGE)


def test_the_charts_of_the_later_votes_draw_the_tables():
    shown = json.loads((ROOT / "site" / "results.json").read_text())
    for r in shown["fresh"]:
        n = number(r["what"], r["sample"])
        assert [r[k] for k in ("est", "lo", "hi")] == pytest.approx([n.est, n.lo, n.hi], abs=1e-5)
    assert shown["closer"] == json.loads(json.dumps(site_data.closer())) and len(shown["closer"]) == 7
