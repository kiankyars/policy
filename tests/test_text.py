"""Every number that the README and the page quote must be the one in the result tables.

The page draws its charts and three of its figures from site/results.json. This file checks the sentences.
"""
import csv
import html
import json
import re

import pandas as pd
import pytest
from conftest import needs_outcomes

from closecalls.analysis import RESULTS
from closecalls.geo import ROOT

PAGE, README = "site/index.html", "README.md"
NONE_SHOWN = {"AK": "Alaska", "CO": "Colorado", "IN": "Indiana", "ME": "Maine", "MT": "Montana", "PA": "Pennsylvania", "WY": "Wyoming"}      # all their votes stand in lists that may not be passed on
T = lambda name: pd.read_csv(RESULTS / "real" / f"{name}.csv")
signed = lambda x, d=1: f"{round(x, d) + 0.0:+.{d}f}" if round(x, d) else f"{0:.{d}f}"
rng = lambda r, k=1, d=1, u="%": f"{signed(k * r.lo, d)}{u} to {signed(k * r.hi, d)}{u}"
pc = lambda x: f"{int(100 * x + 0.5 + 1e-9)}%"                             # 62.5 becomes 63, as on the page


@pytest.fixture(scope="module")
def says():
    def plain(path):
        text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", (ROOT / path).read_text(), flags=re.S)
        text = html.unescape(re.sub(r"</?(p|li|h\d|div|span|figure|figcaption|section|td|th|tr|ul|b|em)\b[^>]*>", " ", text))
        text = re.sub(r"\]\([^)]*\)|<[^>]+>|[*`\[]", "", text)
        return re.sub(r"\s+", " ", text).replace("−", "-").replace("’", "'").replace("\u2060", "")
    texts = {p: plain(p) for p in (PAGE, README)}

    def check(what, *where):
        for path in where or texts:
            assert what in texts[path], f"{path} does not say: {what}"
    return check


def primary(y, spec=None):
    p = T("primary")
    return p[p["y"].eq(y) & (p["spec"].eq(spec) if spec else True)].iloc[0]


def added(sample, topic="Home values, 3 years"):
    a = T("added")
    return a[a["topic"].eq(topic) & a["sample"].eq(sample)].iloc[0]


def test_the_main_result(says):
    r = primary("hv_3", "adjusted for prior trend")
    says(f"home values three years later: {signed(100 * r.est)}% (95% interval {rng(r, 100)})", PAGE)
    says(f"home values three years later: {signed(100 * r.est)}% ({rng(r, 100)})", README)
    money = [round(300_000 * x, -2) for x in (r.est, r.lo, r.hi)]
    says(f"about ${money[0]:,.0f}, with a range from -${-money[1]:,.0f} to +${money[2]:,.0f}", PAGE)
    expected = pd.read_csv(RESULTS / "blind" / "primary.csv").query("y == 'hv_3' and spec == 'adjusted for prior trend'").iloc[0]
    says(f"would have found a true effect of about {100 * r.smallest_detectable:.1f}% in four of five tries (we had expected {100 * expected.smallest_detectable:.1f}%), "
         f"with school bonds alone one of about {2.8 * added('school bonds alone').se:.0f}%", README)
    e = T("event_study").query("series == 'Home values' and at != 0")
    assert ((e["lo"] < 0) & (e["hi"] > 0)).all() and e["at"].min() == -5 and e["at"].max() == 8        # "no year shows a clear gap"
    says(f"year 3 reads {signed(100 * e.set_index('at')['est'][3])}% here and {signed(100 * r.est)}% in the text", PAGE)
    school = f"{signed(added('school bonds alone').est)}% ({rng(added('school bonds alone'))})"
    says(f"School bonds alone give {school}", README), says(f"school bonds {school}", PAGE)
    c = T("checks").query("y == 'hv_3' and check == 'kind of government'").set_index("detail").loc["municipality"]
    says(f"Votes in cities, towns and villages alone give {signed(100 * c.est)}% on home values ({rng(c, 100)})", PAGE)
    says(f"votes in cities, towns and villages alone {signed(100 * c.est)}% ({rng(c, 100)})", README)
    per = T("per_lasting_yes").iloc[1]
    says(f"the effect is {signed(100 * per.est)}% ({rng(per, 100)})", README)
    says(f"Per extra tax or bond won within three years, home values change by {signed(100 * per.est)}% ({rng(per, 100)})", PAGE)
    half = T("second_tries_jump").set_index(["outcome", "sample"]).loc[("wins_3y", "all"), "est"]
    assert 0.45 < half < 0.55                                            # "adds only about half a measure"


def test_the_votes_behind_it(says):
    a = lambda k: added(k, "The votes behind the home value estimate").est
    says(f"uses {a('votes'):,.0f} votes within nine points of the line")
    assert round(a("points from the line, at most")) == 9
    says(f"{a('ballots from the line, middle vote'):.0f} people voting the other way would have changed the result")


def test_new_homes_and_population(says):
    homes, people = primary("permits_1to3"), primary("pop_y5")
    assert homes.est < 0 and people.est < 0
    usual = T("added").query("topic == 'New homes a year per 1,000 people'").iloc[0].est
    says(f"{abs(homes.est):.1f} fewer new homes a year per 1,000 people ({rng(homes, u='')}, where {usual:.0f} is usual)")
    says(f"{abs(100 * people.est):.1f}% fewer people after five years ({rng(people, 100)})")


def test_school_bonds(says):
    f = T("first_stage_by_year").query("measure == 'bonds'").set_index(["outcome", "at"])
    borrowed, built = f.loc[("New borrowing", 0)], [f.loc[("Building and equipment", k), "est"] for k in (1, 2)]
    says(f"borrows {borrowed.est:.0f}% of a normal year's whole budget more than one that narrowly fails")
    says(f"({borrowed.lo:.0f} to {borrowed.hi:.0f}). Then it builds: {built[0]:.0f}% of a budget more in the first year, {built[1]:.0f}% in the second", README)
    says(f"spends {built[0]:.0f}% and {built[1]:.0f}% of a budget more on buildings", PAGE)
    says(f"spends {built[0]:.0f}% and {built[1]:.0f}% of a normal year's budget more on buildings", README)
    own = added("year 1", next(t for t in T("added")["topic"] if t.startswith("School bonds: local taxes")))
    says(f"higher by {f.loc[('Local tax revenue', 1), 'est']:.0f}% of the budget in the first year, which is about {own.est:.0f}% of the district's own taxes")
    seven = added("years 0 to 6 added up", "School bonds: building and equipment")
    says(f"Over seven school years winners still spend about {seven.est:.0f}% of a year's budget more on buildings ({seven.lo:.0f}% to {seven.hi:.0f}%)", PAGE)
    tax = added("year 1", next(t for t in T("added")["topic"] if t.startswith("School taxes: local taxes")))
    says(f"A new school tax raises the district's own taxes by about {tax.est:.0f}% in the year after the vote ({tax.lo:.0f}% to {tax.hi:.0f}%)")
    later = [added(f"year {k}", tax.topic) for k in (2, 3)]
    assert tax.est > later[0].est > later[1].est and all(r.lo < 0 < r.hi for r in later)                                # "then the gap fades"
    s = T("first_stage").query("who == 'School districts'")
    for what in ("Running costs", "Total spending", "Building and equipment"):                                           # "what the money paid for does not show clearly"
        r = s[s["measure"].eq("taxes") & s["outcome"].eq(what)].iloc[0]
        assert r.lo < 0 < r.hi
    for what in ("Running costs", "Pupils, 3 years (log)", "Pupils per teacher"):                       # "show no clear change"
        r = s[s["outcome"].eq(what)]
        assert len(r) and ((r["lo"] < 0) & (r["hi"] > 0)).all()
    towns = T("first_stage").query("who == 'Cities, towns and counties'")
    assert towns[towns["measure"].eq("all")].eval("lo < 0 and hi > 0").all()                                         # "budgets show no clear change"
    assert towns[towns["measure"].eq("bonds") & towns["outcome"].eq("Local tax revenue")].iloc[0].hi < 0             # "show taxes falling after a bond"


def test_the_five_tests_for_the_school_building_figure(says):
    t = T("school_tests")
    first = t[t["figure"].eq("building and equipment, year 1")].set_index("check")
    five = first.loc[["nothing before the vote", "same kind of places on both sides", "fake thresholds", "no pile-up at the line", "chance of having data"]]
    assert five["verdict"].tolist() == ["passes", "warning", "passes", "passes", "fails"]
    some = next(k for k in first.index if k.startswith("chance of having data, votes of"))
    years, figure = some.split(", ")[1], first.loc["the figure itself" + some[len("chance of having data"):]]
    assert first.loc[some, "verdict"] == "passes" and round(figure.est) == round(first.loc["the figure itself", "est"])
    for path in (PAGE, README):                                          # the notice stands beside the number
        says(f"The {first.loc['the figure itself', 'est']:.0f}% failed one of our own tests", path)
    assert 'href="#building"' in (ROOT / PAGE).read_text() and 'id="building"' in (ROOT / PAGE).read_text()
    says(f"It passes three and gets a warning on the traits (p = {five.iloc[1].p:.2f}). It fails the one on missing data (p = {five.iloc[4].p:.3f}), and by our rule that")
    says(f"For the {years}, {100 * first.loc[some, 'share_with_data']:.1f}% have their accounts. There the test passes, and the figure is the same, +{figure.est:.0f}%")


def test_value_per_dollar(says):
    t = T("value_per_dollar").query("bonds == 'all bonds'").set_index("what")
    r, near = t.loc["dollars per dollar, using the size of each bond"], t.loc["dollars per dollar, using size and also adjusted for neighboring places"]
    dose = t.loc["money approved within 3 years, percent of the value of homes"]
    assert r.reading == near.reading == "cannot tell"
    says(f"The votes fit anything from a loss of ${abs(r.lo):.2f} to a gain of {100 * r.hi:.0f} cents per dollar", PAGE)
    says(f"The middle of that range is a loss of {abs(100 * r.est):.0f} cents", PAGE)
    assert round((r.lo + r.hi) / 2, 2) == round(r.est, 2)
    says(f"a loss of {abs(100 * near.est):.0f} cents (-${abs(near.lo):.2f} to +${near.hi:.2f})", PAGE)
    says(f"anything from a loss of ${abs(r.lo):.2f} to a gain of ${r.hi:.2f} in home value per dollar of bonds, with a loss of ${abs(r.est):.2f} in the middle", README)
    says(f"it is -${abs(near.est):.2f} (-${abs(near.lo):.2f} to +${near.hi:.2f})", README)
    says(f"new bonds worth only {dose.est:.1f}% of")
    assert 0.4 <= 0.4 * dose.est <= 0.6 * dose.est <= 0.75               # wasting all of it: "about half a percent"
    says(f"about ${round(r.smallest_detectable, 1):.2f}")
    promised = pd.read_csv(RESULTS / "blind" / "value_per_dollar.csv").query("bonds == 'all bonds'").set_index("what").loc["dollars per dollar, using the size of each bond"]
    says(f"an effect of ${promised.smallest_detectable:.2f} would be visible", README)
    says(f"an effect of about {round(100 * promised.smallest_detectable, -1):.0f} cents per dollar of bonds would be visible", PAGE)


def test_purposes_and_side_questions(says):
    a = T("atlas").query("role == 'effect'")
    assert len(a) == 14 and ((a["lo"] < 0) & (a["hi"] > 0)).all()          # "none shows a clear effect"
    says(f"({len(a)} comparisons; even the clearest would be a false alarm in {100 * a['q'].min():.0f} of 100 such findings)", README)
    says("We asked the 14 questions that have at least 200 close votes", PAGE)
    assert a["close_votes"].min() >= 200 and not {"water_sewer", "health"} & set(a["purpose"])                           # "had too few votes to test"
    r = a[a["purpose"].eq("roads") & a["y"].eq("hv_3")].iloc[0]
    says(f"anywhere from {-100 * r.lo:.1f}% lower to {100 * r.hi:.1f}% higher", PAGE)
    e = T("explore").query("when != 'before the vote'").dropna(subset=["est"])      # two questions had too few votes
    assert ((e["lo"] < 0) & (e["hi"] > 0)).all()
    t = e[e["question"].eq("school budget") & e["outcome"].eq("Pupils per teacher")].iloc[0]
    says(f"a change of {t.smallest_detectable:.1f} pupils per teacher, where")


def test_look_alikes(says):
    m = T("method_test").query("outcome == 'Home values, 3 years'")
    other = m[m["what"].eq("twins who had not asked, basic matching: yes-towns")].iloc[0]
    m = m[m["towns"].eq("every place")].set_index("what")
    r = m.loc["twins who voted no, basic matching"]
    votes, naive = m.loc["close votes, on the votes that basic matching can use"], m.loc["naive, on the votes that basic matching can use"]
    assert r.verdict == "agrees with the close votes"
    says(f"a close enough match for {pc(r.n_matched / r.n_treated)} of them. Three years later their home values had grown {100 * r.est:.1f}% more ({rng(r, 100)})")
    says(f"so they read {signed(100 * votes.est)}% here", PAGE)
    says(f"The close votes that matching can use say {100 * votes.est:.1f}%", PAGE)
    says(f"a gap of {100 * r.gap:.1f} points to the close votes ({signed(100 * r.gap_lo)} to {signed(100 * r.gap_hi)})", README)
    assert abs(naive.est - votes.est) < abs(r.est - votes.est)           # "without any matching came as close"
    four = m.loc[[f"twins who voted no, {k} matching{z}" for k in ("basic", "rich") for z in ("", ", close votes only")]]
    odd = four[four["lo"] > 0]
    assert list(odd.index) == ["twins who voted no, rich matching, close votes only"]
    says(f"says {signed(100 * odd.est.iloc[0])}% ({100 * odd.lo.iloc[0]:.1f}% to {100 * odd.hi.iloc[0]:.1f}%)")
    assert other.verdict == "too imprecise to tell"
    says(f"That says {signed(100 * other.est)}% ({rng(other, 100)}), but the test is too imprecise to tell")


def test_the_harder_test(says):
    t = T("look_alike_schools").query("votes == 'every state'").set_index(["what", "outcome"])
    mine, twins = t.loc["close votes"], t.loc["twins that voted no, votes within 5 points"]
    assert len(mine) == 8 and (twins["est"] > mine["est"]).all()
    assert [k.split(",")[0] for k in twins.index[twins["words"].eq("too high")]] == ["State aid"]
    says("comes out higher than the close votes on all eight")
    left = (twins["fair_gap"].abs() / twins["gap"]).rename(lambda k: k.split(",")[0])
    assert (left[["Building and equipment", "Total spending", "Local tax revenue", "Debt outstanding"]] < 0.15).all()       # "little is left of the gaps"
    assert (left.drop(["Building and equipment", "Total spending", "Local tax revenue", "Debt outstanding"]) > 0.3).all()
    h = T("first_stage").query("who == 'School districts' and measure == 'bonds'")["h"]
    assert 5.5 < h.min() and h.max() < 8.5                               # "within six to eight points"


def test_after_a_narrow_no(says):
    t = T("second_tries").query("passed == False").set_index("places")["won_within_3y"]
    says(f"{pc(t['school districts'])} of school votes that fell less than two points short (48% to 50% yes where half is enough) were followed by a win within three years. "
         f"In cities, towns and counties: {pc(t['cities, towns and counties'])}", PAGE)
    says(f"it is {pc(t['school districts'])}. In cities, towns and counties it is {pc(t['cities, towns and counties'])}", README)
    says(f"{pc(t['school districts'])} for school districts, {pc(t['cities, towns and counties'])} for cities, towns and counties", README)
    assert 0.49 < t["all"] < 0.51                                        # "half are followed by a win"
    a = T("after_a_loss").set_index(["places", "what"])["value"]
    won, same_kind = "share that win any later question within 3 years", "share that win any later question of the same kind within 3 years"
    school, town, kind = pc(a["school districts", won]), pc(a["cities, towns and counties", won]), pc(a["school districts", same_kind])
    says(f"In school districts, {school} of the losses that fell less than five points short were followed by a win within three years. In cities, towns and counties it was {town}", PAGE)
    says(f"Counting only a bond after a bond and a tax after a tax, it is {kind}", PAGE)
    says(f"Within five points it is {school} and {town}", README), says(f"its {school} become {kind}", README)
    known = "share that win any later question known to be new within 3 years"
    says(f"Counting only later votes known to be new, the {school} and {town} become {pc(a['school districts', known])} and {pc(a['cities, towns and counties', known])}", README)
    notes = re.sub(r"\s+", " ", (ROOT / "docs" / "deviations.md").read_text())
    assert (f"{pc(a['school districts', known])} instead of {school} of the school losses within five points were followed by a win within three years, "
            f"and {pc(a['cities, towns and counties', known])} instead of {town} of the others") in notes
    says(f"Of all votes that fell less than five points short, {pc(a['all', 'share that ask again within 3 years'])} are followed by another try within three years, half of those within "
         f"{'eight' if round(a['all', 'months until the next question, median']) == 8 else '?'} months, and {pc(a['all', 'share of next tries that win'])} of these next tries win", README)
    same, less, more = (a["all, bonds", f"request {k}: share that win"] for k in ("the same", "smaller", "larger"))
    says(f"the same amount again wins {pc(same)} of the time, a smaller one {pc(less)}, a larger one {pc(more)}", README)
    d = T("after_a_loss_adjusted").query("comparison == 'among similar first losses'").set_index(["kind", "request"])
    less, more = d.loc[("bonds", "smaller")], d.loc[("bonds", "larger")]
    says(f"a smaller bond still goes with {100 * less.difference:.0f} points more wins than the same amount ({100 * less.lo:.0f} to {100 * less.hi:.0f}). "
         f"For a larger one the gap is not clear ({signed(100 * more.lo, 0)} to {signed(100 * more.hi, 0)})")
    assert ((d.loc["taxes", "lo"] < 0) & (d.loc["taxes", "hi"] > 0)).all()                                                  # "for taxes no clear difference"


def test_other_cuts(says):
    c = T("checks")
    c = c[c["y"].eq("hv_3") & c["check"].ne("fake threshold") & c["detail"].ne("1 x chosen")]
    out = c[(c["lo"] > 0) | (c["hi"] < 0)]
    assert len(c) == 42 and len(out) == 2
    says("two of 42 cuts", PAGE), says("Of 42 other cuts of the data, two leave out zero", README)
    pick = lambda check, detail: c[c["check"].eq(check) & c["detail"].eq(detail)].iloc[0]
    taxes, bonds, la = pick("kind of measure", "taxes"), pick("kind of measure", "bonds"), pick("one state alone", "LA")
    for r, name in ((taxes, "taxes alone"), (la, "Louisiana alone")):
        says(f"{name} ({signed(100 * r.est)}%, {100 * r.lo:.1f}% to {100 * r.hi:.1f}%)")
    says(f"Bonds alone give {signed(100 * bonds.est)}% ({rng(bonds, 100)})", PAGE)
    assert bonds.lo < -0.005 and added("school bonds alone").lo < -0.5   # "such a fall fits the data": half a percent
    left = 100 * c[c["check"].eq("leave one state out")]["est"]
    says(f"Leaving out any one state gives between {signed(left.min())}% and {signed(left.max())}%", PAGE)
    says(f"Counting only votes half as far from the line gives {signed(100 * pick('bandwidth', '0.5 x chosen').est)}%, up to twice as far {signed(100 * pick('bandwidth', '2 x chosen').est)}%", PAGE)
    near = added("taxes alone", "Home values, 3 years, neighboring places held constant")
    says(f"Measured against places of the same kind in the same county, taxes alone give {signed(near.est)}% ({rng(near)})")


def test_the_five_tests(says):
    t = T("credibility")
    warnings = t[t["verdict"].eq("warning")]["headline"].str.split(",").str[0].value_counts()
    assert warnings.to_dict() == {"Home values": 1, "Housing permits per 1": 3, "Local tax revenue": 1, "Total spending": 1}
    says("New homes get three warnings, spending and local taxes of all places together one each, population none")
    h = t[t["headline"].eq("Home values, 3 years")].set_index("check")
    before, kind, pile = h.loc["nothing before the vote"], h.loc["same kind of places on both sides"], h.loc["no pile-up at the line"]
    joint = pd.read_csv(RESULTS / "design" / "joint_tests.csv").set_index(["sample", "test"])["p"]
    dens = pd.read_csv(RESULTS / "design" / "density.csv").set_index("by").loc["all"]
    says(f"show no clear gap: {signed(100 * before.est)}% ({rng(before, 100)})", PAGE)
    says(f"(p = {kind.p:.3f})")
    says(f"Among all votes they do not (p = {joint['all', 'all traits together']:.2f})", PAGE)
    says(f"(p = {pile.p:.2f} among the votes with home values, p = {dens.p_density:.3f} among all votes)", PAGE)
    c = T("checks").query("y == 'hv_3' and check == 'fake threshold'").set_index("detail")
    assert list(c.index[(c["lo"] > 0) | (c["hi"] < 0)]) == ["+5 points"]
    says(f"and then nothing shows (p = {h.loc['fake thresholds'].p:.2f}). Without adding them up, the six give p = {h.loc['fake thresholds, one by one'].p:.2f}", PAGE)
    says(f"One of them, five points above the real line, shows a gap of {signed(100 * c.loc['+5 points'].est)}% ({rng(c.loc['+5 points'], 100)})", PAGE)
    has = h.loc["chance of having data"]
    says(f"Winners are {-100 * has.est:.0f} points less likely than losers to have home values on file, which chance could explain (p = {has.p:.3f})", PAGE)


def test_false_alarms(says):
    """The two tables hold 200 runs each; in the second, all votes in a county on one day share a coin."""
    both = pd.concat([pd.read_csv(RESULTS / f"{name}.csv") for name in ("calibration", "calibration_neighbors")])
    g = both[both["clustered_by"].eq("gov_id")].groupby("outcome")[["runs", "false_alarms"]].agg({"runs": "sum", "false_alarms": "mean"})
    g = g.loc[["home values, 3 years", "permits, years 1-3", "population, 5 years", "total spending", "local tax"]]
    assert (g["runs"] == 400).all()
    says(f"400 times with a coin picking the winners, so that there was nothing to find: {100 * g['false_alarms'].min():.0f}% to {100 * g['false_alarms'].max():.1f}% of the runs raised a false alarm", PAGE)


def test_other_peoples_code(says):
    c = pd.read_csv(RESULTS / "replication" / "compare.csv")
    says(f"{c['agree'].sum()} of {c['compared'].sum()} numbers agree")
    v = pd.read_csv(RESULTS / "replication" / "versions.csv")
    says(f"ran {len(v)} versions of the main estimate")
    says(f"The middle one is {signed(v['est'].median())}%")
    assert ((v["lo"] > 0) | (v["hi"] < 0)).sum() == 4


def test_published_studies(says):
    b, t = T("benchmarks"), T("published_recipe").set_index(["recipe", "when"])
    r = b[b["study"].str.startswith("Biasi") & b["when"].eq("years 5 to 8")].iloc[0]
    says(f"Our votes say {signed(r.est)}% ({rng(r)})")
    assert round(r.published) == 4
    full, alone = t.loc[("their full equation", "years 5 to 8")], t.loc[("their full equation, without Los Angeles", "years 5 to 8")]
    says(f"full method gives {signed(full.est)}%")
    says(f"({rng(full)}) on our votes", README)
    says(f"{signed(alone.est)}% ({rng(alone)})")
    ca = b[b["study"].str.startswith("Cellini") & b["when"].eq("year 3")].iloc[0]
    says(f"found {signed(ca.published)}% after three years", PAGE)
    assert ca.lo < ca.published < ca.hi                                  # "our interval is too wide to disagree"


def test_the_sample(says):
    f = json.loads((RESULTS / "real" / "facts.json").read_text())
    says(f"{f['within_5']:,}"), says(f"In {f['within_5']:,} of them", README)
    says(f"We use {f['new_money']:,} votes on new local taxes and bonds in {f['states']} states", README)
    v = list(csv.DictReader((ROOT / "site" / "close_votes.csv").open()))
    later = [r for r in v if r["later"] == "1"]
    assert 0.66 < (len(v) - len(later)) / f["within_2"] < 0.72           # the study's own votes: some lists may not be passed on
    says(f"A single ballot decided {sum(r['by'] == '1' for r in v)} of them, and {sum(r['by'] == '0' for r in v)} ended exactly on the line", PAGE)
    says(f"The {len(later):,} marked \u201cfound later\u201d are not in the study's numbers", PAGE)
    assert not set(NONE_SHOWN) & {r["state"] for r in v}
    names = sorted(NONE_SHOWN.values())
    says(f"every vote from {', '.join(names[:-1])} and {names[-1]}", PAGE)


def test_the_pairs(says):
    p = json.loads((ROOT / "site" / "pairs.json").read_text())
    assert len(p) == 24
    says("24 pairs of places, one narrow yes and one narrow no in each")
    notes = (ROOT / "docs" / "pairs.md").read_text()
    for q in p:
        for side in ("narrow_yes", "narrow_no"):
            assert f"{q[side]['yes']:,} to {q[side]['no']:,}" in notes
    notes = re.sub(r"\s+", " ", notes)
    assert "In 16 of the 24 pairs" in notes and "In 4 pairs it took six years or more. In 4 we found none for the same project." in notes
    says("In 16 pairs, one of them only probably, the losing side won a vote for the same purpose within three years. In 4 it took six years or more. In 4 we found none for the same project. "
         "One of these 4, South Kitsap, did pass a smaller school tax for repairs within three years. The shares above count that as a win.", PAGE)
    listed = {(r["gov_name"], r["date"]): (int(r["yes"]), int(r["no"])) for r in csv.DictReader((ROOT / "site" / "close_votes.csv").open())}
    other = {q[side]["place"].split(",")[0] for q in p for side in ("narrow_yes", "narrow_no")
             if listed.get((q[side]["place"].split(",")[0], q[side]["date"]), (q[side]["yes"], q[side]["no"])) != (q[side]["yes"], q[side]["no"])}
    assert other == set()                                                  # votes with another count than their card are left out of the list (site_data.OTHER_COUNT)


@needs_outcomes
def test_shares_that_need_the_linked_votes(says):
    from closecalls.after_a_loss import second_try
    from closecalls.analysis import sample_new_money
    from closecalls.panel import drop_repeats, load_votes
    wide = pd.read_parquet(ROOT / "data" / "interim" / "wide.parquet")
    s = sample_new_money(wide)
    c = s[s["margin"].abs() < 5]
    top = c["state"].value_counts(normalize=True)
    assert set(top.index[:5]) == {"OH", "CA", "TX", "WI", "MI"}
    says(f"hold {pc(top.iloc[:5].sum())} of the close votes")
    says(f"in {c['state'].nunique()} states")
    names = dict(AL="Alabama", DE="Delaware", HI="Hawaii", IN="Indiana", KS="Kansas", KY="Kentucky", MD="Maryland", MS="Mississippi", MO="Missouri", SD="South Dakota", WV="West Virginia")
    assert c["state"].nunique() == 39 and not {"DC", *names} & set(c["state"]) and (c["state"].value_counts() < 12).sum() == 14      # "fourteen more have fewer than twelve"
    says("Eleven states have none: " + ", ".join(list(names.values())[:-1]) + " and West Virginia. Fourteen more have fewer than twelve. The later votes add some from six of the eleven.", PAGE)
    says(f"school districts hold {pc(c['gov_type'].eq('school_district').mean())}", PAGE), says(f"school districts {pc(c['gov_type'].eq('school_district').mean())}", README)
    assert round(3 * c["purpose"].eq("schools").mean()) == 2             # "two thirds are about schools"
    private = c["source"].isin(["co_clarity", "landvote", "nd_leg", "oh_osba", "oh_sos", "or_osba"])
    says(f"{private.sum():,} of the study's {len(c):,} close votes, and all close votes of {private.groupby(c['state']).all().sum()} states", README)
    says(f"They hold {pc(private.mean())} of its close votes", PAGE)
    two = s[s["margin"].abs() <= 2]
    hidden = two["source"].isin(["co_clarity", "landvote", "nd_leg", "oh_osba", "oh_sos", "or_osba"]).groupby(two["state"]).mean()
    assert (hidden == 1).sum() == 12 and {"CO", "OR", "PA", "FL"} <= set(hidden.index[hidden == 1]) and hidden["OH"] > 0.5 and hidden["NJ"] > 0.5
    tries = second_try(wide).merge(wide[["vote_id", "gov_name"]], on="vote_id")
    assert tries[tries["gov_name"].str.startswith("South Kitsap") & tries["date"].eq("2016-02-09")]["won_later"].tolist() == [True]
    v = drop_repeats(load_votes())
    says(f"We gathered {len(v):,} local votes in {v['state'].nunique()} states from {v['source'].nunique()} lists", PAGE)


@needs_outcomes
def test_the_usual_number_of_pupils_per_teacher(says):
    wide = pd.read_parquet(ROOT / "data" / "interim" / "wide.parquet")
    e = pd.read_parquet(ROOT / "data" / "interim" / "outcomes" / "school_enrollment.parquet")
    s = wide[wide["usable"] & wide["mechanism"].eq("budget") & wide["pupils_per_teacher_after"].notna() & (wide["margin"].abs() < 5)]
    m = s.assign(year=s["date"].dt.year - 1).merge(e, on=["gov_id", "year"])
    says(f"where {(m['enrollment'] / m['teachers_fte']).median():.1f} is usual")


def test_nothing_is_left_to_fill_in():
    for path in [ROOT / PAGE, ROOT / "site" / "pairs.json", ROOT / README, *(ROOT / "docs").rglob("*.md")]:
        assert not re.search(r"\bREPO\b|TODO|FIXME|XXX", path.read_text()), path


def test_links_inside_the_repository_lead_somewhere():
    for path in [ROOT / README, ROOT / "replication" / "README.md", *(ROOT / "docs").rglob("*.md")]:
        for link in re.findall(r"\]\((?!https?:|#|mailto:)([^)#\s]+)", path.read_text()):
            assert (path.parent / link).exists(), f"{path.relative_to(ROOT)}: {link}"


def test_the_page_links_to_one_version_of_this_repository():
    text = (ROOT / PAGE).read_text() + (ROOT / "site" / "pairs.json").read_text()
    links = re.findall(r"https://github\.com/kiankyars/policy/(?:blob|tree)/(\w+)/?([^\"#]*)", text)
    assert len(links) == 11 and len({version for version, _ in links}) == 1 and len(links[0][0]) == 40
    assert all((ROOT / path).exists() for _, path in links)
