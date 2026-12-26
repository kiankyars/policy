"""The checks that were added after two numbers had come out against what we expected: homes next door, votes near the line, votes with errors, and the words on them."""
from types import SimpleNamespace as N

import numpy as np
import pandas as pd
import pytest

from closecalls.extra import around, closer, fresh, later, report, rules, settle
from closecalls.extra.common import ROOT
from closecalls.votes import private
from closecalls.extra.around import NAMES, ONE_WINDOW, OWN_WINDOW

from conftest import needs_govs


# ------------------------------------------------------------------ homes in the rest of the county
def test_the_rest_of_a_county_is_what_lies_outside_the_place():
    w = pd.DataFrame([("M1", "tract", "a", 1.0, 1.0, 90), ("M1", "tract", "b", 0.05, 0.004, 5), ("M1", "zip", "z1", 1.0, 0.4, 95), ("C1", "tract", "a", 0.3, 1.0, 100), ("C1", "tract", "b", 0.3, 1.0, 100), ("C1", "tract", "c", 0.4, 1.0, 300),
                      ("C1", "zip", "z1", 0.5, 1.0, 200), ("C1", "zip", "z2", 0.5, 1.0, 200), ("C2", "tract", "d", 1.0, 1.0, 50)], columns=["gov_id", "unit", "unit_id", "weight", "inside", "jobs"])
    got = around.rest_of_county(w, ["M1"]).set_index("unit_id")["weight"].to_dict()
    assert got == {"b": 0.25, "c": 0.75, "z2": 1.0}                      # tract a and ZIP code z1 hold homes of the place; county C2 has none of them


def table_of_homes(rest_zillow, rest_fhfa, less=(-0.01, -0.03, 0.01), before=(0.0, -0.01, 0.01)):
    """All rows that `next_door` reads: each number is (estimate, low, high)."""
    rows = []
    for index in NAMES.values():
        for sample in ("fresh votes", "the study's votes", "all votes together"):
            for what in (report.HERE, report.REST, report.LESS):
                for window in (OWN_WINDOW, ONE_WINDOW):
                    r = {report.HERE: (-0.03, -0.05, -0.01), report.REST: rest_zillow if index.startswith("Zillow") else rest_fhfa, report.LESS: less}[what]
                    rows += [dict(index=index, sample=sample, what=what, when=when, window=window, h=5.0, est=x[0], lo=x[1], hi=x[2]) for when, x in ((report.AFTER, r), (report.NOTHING_YET, before))]
    return pd.DataFrame(rows)


def test_the_words_on_homes_next_door_follow_the_plan():
    lower, none = (-0.014, -0.030, -0.001), (-0.005, -0.020, 0.010)
    top, section = report.next_door(table_of_homes(lower, none))
    assert "By Zillow's index, homes in the rest of the county are lower too: −1.4% (−3.0% to −0.1%), though the interval only just leaves out zero. So a part of the fall was not made by the votes." in top
    assert "By FHFA's index there is no clear sign of that" in top and "shows no clear change in either index" in top
    text = "\n".join(section)
    assert "by one of the three indexes, and the place less the rest of its county holds zero by all of them" in text and "all 54 rows of this kind hold zero" in text
    top, _ = report.next_door(table_of_homes(none, none))
    assert "not made by the votes" not in top and "By FHFA's index and Zillow's index there is no clear sign of that" in top
    top, section = report.next_door(table_of_homes(lower, lower, less=(-0.03, -0.05, -0.01), before=(0.02, 0.01, 0.03)))
    assert "a clear change in both indexes" in top and "54 of 54 rows leave out zero" in "\n".join(section)


# ------------------------------------------------------------------ near the line, and with and without the errors
def made_up(n=3000, seed=4, jump=0.0, near=0.0):
    """Votes with a jump at the line for all winners, and one for winners within a point."""
    r = np.random.default_rng(seed)
    d = pd.DataFrame(dict(vote_id=[f"v{i}" for i in range(n)], gov_id=[f"g{i}" for i in range(n)], state=r.choice(["OH", "MI"], n), date=pd.to_datetime(r.integers(2001, 2005, n).astype(str)) + pd.Timedelta(days=300),
                          margin=r.uniform(-10, 10, n), hv_trend=r.normal(0, 0.03, n), new_or_renewal="new", mechanism="levy"))
    d["hv_3"] = jump * (d["margin"] >= 0) + near * d["margin"].between(0, 1, inclusive="left") + 0.5 * d["hv_trend"] + r.normal(0, 0.03, n)
    return d


def test_the_plain_difference_finds_where_a_jump_sits():
    t = closer.at_the_line({"all": made_up(jump=-0.03), "near": made_up(near=-0.05)}).set_index(["sample", "check", "detail"])
    at = lambda *k: t.loc[k]
    for k in (("all", "plain difference", "within one point"), ("all", "plain difference", "from one to five points"), ("all", "without the nearest votes", 1.0), ("near", "plain difference", "within one point")):
        assert at(*k)["hi"] < 0, k
    for k in (("near", "plain difference", "from one to five points"), ("near", "without the nearest votes", 1.0)):
        assert at(*k)["lo"] < 0 < at(*k)["hi"], k                      # a jump of the nearest votes only leaves no trace among the others
    assert at("all", "plain difference", "within one point")["eff_left"] + at("all", "plain difference", "within one point")["eff_right"] == pytest.approx(300, abs=60)


def test_votes_of_the_same_state_and_year_are_compared_with_each_other():
    d = made_up(jump=-0.03)
    odd = d.assign(hv_3=d["hv_3"] + 0.5 * d["state"].eq("MI") * d["date"].dt.year.eq(2002))         # one state in one year moves a lot
    got = closer.same_state_and_year(odd, 8.0, 10.0)
    assert got["cells"] == 8 and got["lo"] < -0.03 < got["hi"] and got["se"] < 0.006


def test_the_number_without_the_votes_in_which_readers_found_errors(monkeypatch, tmp_path):
    s, study = made_up(jump=-0.03), made_up(seed=9)
    bad = s.index[s["margin"].between(0, 4)][:300]
    s.loc[bad, "hv_3"] -= 0.2
    pd.DataFrame(dict(vote_id=[*s.loc[bad[:250], "vote_id"], *s.loc[bad[250:], "vote_id"], "v1"], verdict=["wrong"] * 250 + ["open"] * 50 + ["right"])).to_csv(tmp_path / "read.csv", index=False)
    monkeypatch.setattr(closer, "READ", tmp_path / "read.csv")
    monkeypatch.setattr(closer, "carried_on", lambda s: s["vote_id"].isin(["v2", "v3"]))
    t = closer.without_errors(s, study).set_index("detail")
    assert t["left_out"].tolist() == [0, 250, 300, 2, len(set(s.loc[bad, "vote_id"]) | {"v2", "v3"})]
    assert t.at["as planned", "est"] < t.at["without the votes in which something is wrong", "est"] < t.at["also without those in which something is open", "est"] + 0.02
    clean = t.loc["also without those in which something is open"]
    assert clean["lo"] < -0.03 < clean["hi"] and clean["gap_lo"] < -0.03 < clean["gap_hi"]


def test_a_sales_tax_of_iowa_that_was_there_before(monkeypatch, tmp_path):
    pd.DataFrame(dict(gov_id=["a", "a", "b", "c"], fiscal_year=[1999, 2005, 2012, 1999], sales_tax=[0.0, 5.0, 7.0, 3.0])).to_parquet(tmp_path / "money.parquet")
    monkeypatch.setattr(closer, "FINANCE", tmp_path / "money.parquet")
    row = lambda gov, state="IA", kind="sales_tax", label="unknown": dict(gov_id=gov, state=state, mechanism=kind, new_or_renewal=label, date=pd.Timestamp("2010-05-04"))
    s = pd.DataFrame([row("a"), row("a", label="new"), row("a", kind="levy"), row("b"), row("c", "NE"), row("d")])
    assert closer.carried_on(s).tolist() == [True, False, False, False, False, False]          # b began after the vote, c is no town of Iowa, and nothing is known about d


# ------------------------------------------------------------------ what the report says
def test_what_is_said_right_after_the_disagreement():
    line = pd.DataFrame([dict(sample="fresh votes", check=c, detail=x, est=e, lo=lo, hi=hi, eff_left=140, eff_right=149)
                         for c, x, e, lo, hi in (("plain difference", "within one point", -0.03, -0.05, -0.01), ("plain difference", "from one to five points", 0.005, -0.004, 0.015), ("without the nearest votes", "1.0", 0.008, -0.018, 0.038))])
    more = pd.DataFrame([dict(check=c, detail=x, est=-0.014, lo=-0.03, hi=-0.003, h=9.0) for c, x in (("window", "fresh votes, the study's window"), ("other yardstick", "the county's other places"))])
    less = (-0.010, -0.025, 0.003)
    def words(gap_hi, hits, alike=0.13):
        errors = pd.DataFrame([dict(detail=x, left_out=n, est=e, lo=e - 0.02, hi=e + 0.01, gap_lo=-0.05, gap_hi=gap_hi) for x, n, e in (("as planned", 0, -0.03), ("without the votes in which something is wrong", 12, -0.024), ("also without those in which something is open", 33, -0.02))])
        tables = dict(closer_line=line, closer_errors=errors, why_lot=pd.DataFrame([dict(draws=2000, as_far_from_zero=(hits + 1) / 2001, number=-0.03)]), around_homes=table_of_homes((-0.014, -0.030, -0.001), (-0.005, -0.020, 0.010), less=less),
                      why_more=more, closer_alike_lot=pd.DataFrame([dict(as_far_from_zero=alike)]))
        return "\n".join(report.what_we_make_of_it(tables.__getitem__))
    a, b = words(-0.01, 1), words(0.01, 0)
    assert "A small one, of 1 or 2 percent, is not ruled out. Without the votes within one point the number lies between −1.8% and +3.8%, and against the rest of its county between −2.5% and +0.3%." in a
    assert "among votes of the same state and year there is no clear difference" in a and "same state and year" not in words(-0.01, 1, alike=0.02)
    assert a.startswith("But we do not read this as an effect of the votes, for two reasons. We looked for both only after the number was known:") and "winners did 3.0% worse than losers" in a and "without the 12 votes" in a and "and without 21 more" in a
    assert "The gap to the study leaves out zero each time" in a and "once in 2,000 tries" in a and "The gap to the study then holds zero" in b and "less than once in 2,000 tries" in b


def test_lists_that_were_set_aside_are_named_with_the_reason(monkeypatch):
    monkeypatch.setattr(report, "county", lambda code: f"county {code}")
    r = lambda record, verdict, **kw: {**dict(source="ohio", record=record, measures=60, lost=20, usual=0.35, close_days=20, close_passed=10, expected=0.5, verdict=verdict), **kw}
    t = pd.DataFrame([r("1", "set aside: hardly any defeats", lost=1), r("2", "set aside: close votes split too unevenly", close_passed=2), r("3", "shows its defeats"), r("whole list", "shows its defeats")])
    words = report.left_out(t)[0]
    assert "seems to lack defeats: ohio, county 1 (1 defeat in 60 questions)." in words and "one way too often: ohio, county 2 (2 of 20 won)." in words and "about none of the 4 lists and counties" in words
    assert report.left_out(t.iloc[2:])[0].startswith("By our rule no list and no county had to be left out") and "show no defeat" not in report.left_out(t.iloc[2:])[0]
    assert "2 of the 3 counties in them show no defeat, but with 4 to 9 questions each" in report.left_out(pd.concat([t.iloc[2:], pd.DataFrame([r("4", "shows its defeats", measures=9, lost=0), r("5", "shows its defeats", measures=4, lost=0)])]))[0]
    many = pd.concat([t.iloc[2:3]] * 300, ignore_index=True)
    r = np.random.default_rng(1)
    lost, won = r.binomial(60, 0.35, 40_000), r.binomial(20, 0.5, 40_000)
    from scipy.stats import binom, binomtest
    uneven = np.array([binomtest(k, 20, 0.5).pvalue < fresh.UNLIKELY for k in range(21)])
    drawn = ((lost / 60 < fresh.RARE * 0.35) & (binom.cdf(lost, 60, 0.35) < fresh.UNLIKELY)) | uneven[won]
    assert report.set_aside_by_chance(many) / 300 == pytest.approx(drawn.mean(), abs=0.0015)


def test_words_on_building_follow_the_numbers():
    row = lambda est, lo, hi: N(est=est, lo=lo, hi=hi, y="raw")
    more, unclear, gap, none = row(13.0, 1.0, 22.0), row(8.0, -3.0, 19.0), row(-9.5, -22.0, -0.3), row(-3.0, -14.0, 9.0)
    assert report.building_words(more, gap).startswith(" So the fresh votes too say that a yes builds, but less than the study. This gap leaves out zero as well")
    assert "The fresh votes alone show no clear sign of it. The gap to the study holds zero" in report.building_words(unclear, none)
    assert report.building_words(row(np.nan, np.nan, np.nan), none) == ""


def test_test_scores_counted_by_pupils():
    t = lambda a, b: pd.DataFrame([dict(what="the district that voted, counted by pupils tested", when=f"years {y} after", est=x[0], lo=x[1], hi=x[2]) for y, x in (("1 to 4", a), ("5 to 8", b))])
    assert "which holds zero and the published figure, and years 5 to 8 say +0.03" in report.by_pupils(t((-0.03, -0.13, 0.05), (0.03, -0.24, 0.27)))
    assert "which holds neither zero nor the published figure" in report.by_pupils(t((-0.10, -0.15, -0.05), (0.03, -0.24, 0.27)))


def test_a_failed_test_is_told_by_what_it_found():
    names = list(report.TESTS)
    g = lambda *v: pd.DataFrame(dict(check=names[:len(v)], verdict=v))
    assert report.said(g("warning", "passes", "passes", "passes", "passes")) == "passes, with a warning (near the line there are a few more wins than losses)"
    assert report.said(g("fails", "fails", "passes")) == f"**not credible** ({report.TESTS[names[0]]}; it also jumps at made-up lines, where nothing was decided)" and report.said(g(*["passes"] * 5)) == "passes all five"
    assert set(pd.read_csv(ROOT / "data" / "results" / "extra" / "real" / "later_tests.csv")["check"]) - {"fake thresholds, one by one"} == set(names)


def test_the_years_from_which_all_others_are_measured():
    t = pd.DataFrame([dict(at=k, est=0.1 * k, lo=0.1 * k - 1, hi=0.1 * k + 1, eff_left=5, eff_right=6) for k in (-2, -1, 0, 1, 2)])
    words = report.by_year(t, lambda r: f"{r['est']:.1f}", base=(-1, 0))
    assert words.count("measured from here") == 2 and "| 2 years before | -0.2 | 11 |" in words and "| 1 year after | 0.1 | 11 |" in words


def test_a_bound_that_only_looks_like_zero_is_marked():
    say = lambda r: f"{100 * r['est']:.1f}% ({100 * r['lo']:.1f}% to {100 * r['hi']:.1f}%)"
    run = lambda lo, hi: ("a", dict(est=(lo + hi) / 2, lo=lo, hi=hi, eff_left=1, eff_right=2))
    assert "yes (just)" in report.run_table(["", ""], [run(-0.029, -0.0004)], say) and "| yes |" in report.run_table(["", ""], [run(-0.029, -0.02)], say) and "| no |" in report.run_table(["", ""], [run(-0.029, 0.0004)], say)


def test_places_that_are_not_compared_are_counted():
    r = dict(est=0.2, chose=100, with_numbers=70, n_matched=60)
    assert report.places_compared(r) == "60 of 100 (30 without numbers, 10 without a look-alike)" and report.places_compared({**r, "est": np.nan, "n_matched": 19}) == "19 of 100, too few"


# ------------------------------------------------------------------ rules
def test_the_check_before_a_rule_reads_the_same_way_for_all_outcomes(monkeypatch):
    seen = {}
    def fake(took, others, y, match, cell, extra, area):
        seen["n"] = len(took)
        return {"n_treated": 40, "n_matched": 35, "n_twins": 50, "est": 0.01, "se_area": 0.002, "est_early": 0.004, "se_area_early": 0.001}, None
    monkeypatch.setattr(rules, "match_att", fake)
    monkeypatch.setattr(rules, "naive_gap", lambda *a, **k: dict(est=0.0, lo=-0.1, hi=0.1))
    d = pd.DataFrame(dict(gov_id=[f"M{i}" for i in range(100)], adopted=[1] * 45 + [0] * 55, free_years=[99.0] * 95 + [1.0] * 5))
    ahead, back = (rules.compare(d, rules.Outcome("x", "y", "early", [], 3, 100.0, turn)) for turn in (1.0, -1.0))
    assert (ahead["est_before"], back["est_before"]) == pytest.approx((0.4, -0.4)) and back["lo_before"] < back["est_before"] < back["hi_before"]
    assert ahead["est"] == back["est"] == pytest.approx(1.0) and (ahead["chose"], ahead["with_numbers"], ahead["n_matched"]) == (45, 40, 35)


# ------------------------------------------------------------------ after a loss
def test_all_narrow_losses_are_counted_beside_those_with_a_long_record(monkeypatch):
    v = pd.DataFrame(dict(vote_id=list("abcde"), gov_type=["school_district", "school_district", "municipality", "municipality", "county"], margin=[-1.0, -4.0, -2.0, -6.0, 3.0]))
    tries = pd.DataFrame(dict(vote_id=["a", "c"], gov_type=["school_district", "municipality"], asked=[True, False], won_later=[True, False], passed_next=[True, None]))
    monkeypatch.setattr(fresh, "second_try", lambda t: tries)
    monkeypatch.setattr(fresh, "watched", lambda t, every: np.ones(len(t), bool))
    monkeypatch.setattr(fresh, "sample_new_money", lambda d: d)
    t = fresh.after_a_loss(v.iloc[:0], v, v).set_index("places")
    assert t["all_lost"].tolist() == [3, 2, 1] and t["lost"].tolist() == [2, 1, 1] and t.at["all", "won_within_3_years"] == 0.5


@needs_govs
def test_the_rest_of_the_county_is_measured_against_the_same_state(monkeypatch, tmp_path):
    from closecalls.geo import load_govs
    g = load_govs().drop_duplicates("gov_id")
    towns = g[(g["state"] == "OH") & (g["kind"] == "municipality")]["gov_id"].head(12).tolist()
    years, months = range(2000, 2016), pd.date_range("2005-01-01", "2015-12-01", freq="MS")
    grown = lambda town, year: 0.01 * (year - 2000) + (0.05 if town == towns[0] and year > 2010 else 0.0)
    yearly = pd.DataFrame([(t, y, grown(t, y), 1.0) for t in towns for y in years], columns=["gov_id", "year", "log_index", "coverage"])
    monthly = pd.DataFrame([(t, m, grown(t, m.year), 1.0) for t in towns for m in months], columns=["gov_id", "month", "log_index", "coverage"])
    for name, t in (("hpi_area", yearly), ("zhvi_area", monthly), ("zhvi_city", monthly.drop(columns="coverage"))):
        t.to_parquet(tmp_path / f"{name}.parquet")
    monkeypatch.setattr(around.home_values, "OUT", tmp_path)
    also = lambda t, when: t.assign(log_index=t["log_index"] + 0.02 * (t["gov_id"].eq(towns[0]) & (t[when] > (2010 if when == "year" else pd.Timestamp("2010-12-31")))) - 0.05 * (t["gov_id"].eq(towns[0]) & (t[when] > (2010 if when == "year" else pd.Timestamp("2010-12-31")))))
    rest = {"tract": also(yearly, "year"), "zip": also(monthly, "month")}                                    # next door the first town's county rose by 2 percent, not by 5
    v = around.add_rest(pd.DataFrame(dict(gov_id=towns[:2], date=pd.to_datetime(["2010-11-02"] * 2), hv_source=["fhfa tract", "zillow city"])), rest)
    state = 0.05 / 12                                                                                         # what the first town adds to the average change of the state
    for name in ("tract", "zip", "main"):
        assert v[f"{name}_place_after"].tolist() == pytest.approx([0.05 - state, -state]) and v[f"{name}_rest_after"].tolist() == pytest.approx([0.02 - state, -state]) and v[f"{name}_gap_after"].tolist() == pytest.approx([0.03, 0.0], abs=1e-9)
    assert v[["tract_place_trend", "zip_rest_trend"]].to_numpy().ravel() == pytest.approx(0.0, abs=1e-9)


# ------------------------------------------------------------------ what may be passed on
def test_small_groups_of_an_unshared_list_do_not_say_who_won():
    t = pd.DataFrame([("open", 1, 1, 1, 0, None), ("closed", 1, 1, 1, 0, None), ("closed", 9, 3, 2, 1, 1.0), ("closed", 40, 9, 8, 3, 0.7), ("closed", 3, 0, 0, 0, None)], columns=["source", "measures", "lost", "close_days", "close_passed", "p"])
    got = fresh.hush(t, {"closed"})
    assert got["lost"].isna().tolist() == [False, True, False, False, True] and got["close_passed"].isna().tolist() == [False, True, True, False, False]
    assert got["measures"].tolist() == t["measures"].tolist() and np.isnan(got["p"][2]) and got["p"][3] == 0.7 and t["lost"].notna().all()


def test_the_committed_tables_say_nothing_on_small_groups_of_unshared_lists():
    from closecalls.geo import ROOT
    unshared = {"in_referendums", "fl_taxwatch", "az_stifel", "or_cities", "oh_web_archive"}
    for part in ("real", "blind"):
        for name in ("fresh_records", "fresh_screen"):
            t = pd.read_csv(ROOT / "data" / "results" / "extra" / part / f"{name}.csv")
            assert unshared <= set(t["source"]) and t.loc[t["source"].isin(unshared) & t["close_days"].between(1, 4), "close_passed"].isna().all()


@needs_govs
def test_a_district_is_compared_with_others_of_its_size():
    """Eight small districts fall by 1 and eight large ones by 3. Against the whole state each looks moved, against its like none does."""
    govs = [f"SOH{i:05d}" for i in range(16)]
    t = pd.DataFrame([dict(gov_id=g, year=y, score=(0.0 if y == 2010 else -1.0 if i < 8 else -3.0)) for i, g in enumerate(govs) for y in (2010, 2011)])
    x = later.Table(t, "score", pd.Series(govs), pd.Series([2010] * 16))
    change = x.mean((1, 1), 1) - x.mean((0, 0), 1)
    size = np.repeat([[100.0] if i < 8 else [900.0] for i in range(16)], 2, axis=1).reshape(16, 2)
    assert np.allclose(x.at(x.less_peers(change)), [1.0] * 8 + [-1.0] * 8)
    assert np.allclose(x.at(around.like_size(x, change, size)), 0.0)
    x.min_peers = 9
    assert np.isnan(x.at(around.like_size(x, change, size))).all()                         # too few of one size to say


@pytest.mark.parametrize("lo, hi, words", [(-0.21, -0.03, "New passing marks do not explain it"), (-0.21, 0.02, "a part of the fall may come from new passing marks")])
def test_the_words_on_new_passing_marks_follow_the_plan(lo, hi, words):
    after, row = "years 1 to 4 after", dict(est=-0.1, lo=-0.2, hi=-0.05)
    t = pd.DataFrame([dict(what="less the average change of the state's districts", when=after, est=-0.1, lo=lo, hi=hi),
                      dict(what="less the average change of the state's districts", when="years 3 to 2 before (should be zero)", est=0.0, lo=-0.1, hi=0.1),
                      dict(what="less the average change of the state's districts of about the same size", when=after, **row),
                      dict(what="without districts with 200 or fewer pupils tested", when=after, **row),
                      dict(what="without districts whose enrollment jumped by more than a quarter", when=after, **row)])
    assert words in report.new_marks(t)[0]


# ------------------------------------------------------------------ added after readers had held the report against the plan
def test_a_coin_that_picks_the_winners_judges_the_row_on_the_same_state_and_year(monkeypatch):
    monkeypatch.setattr(closer, "DRAWS", 40)
    d = made_up(n=1200)
    d["hv_3"] += 0.2 * d.groupby(["state", d["date"].dt.year])["hv_3"].transform("size").rank(pct=True)
    fall = d.assign(hv_3=d["hv_3"] - 0.05 * d["margin"].ge(0))
    lot = lambda d: closer.alike_by_lot(d, closer.same_state_and_year(d, 8.0, 10.0), 8.0, 10.0).iloc[0]
    assert lot(fall)["draws"] == 40 and lot(fall)["as_far_from_zero"] == pytest.approx(1 / 41) and lot(d)["as_far_from_zero"] > 0.05
    with pytest.raises(ValueError, match="do not give the number"):                       # a row of other votes than the ones that are drawn
        closer.alike_by_lot(d, closer.same_state_and_year(fall, 8.0, 10.0), 8.0, 10.0)


def test_what_the_later_test_can_see(monkeypatch):
    """A larger fall must be easier to confirm, and must never count as evidence against a fall of 3 percent."""
    monkeypatch.setattr(settle, "DRAWS", 32)
    v = made_up(n=1500).rename(columns={"hv_3": settle.AFTER, "hv_trend": settle.TREND})
    t = settle.strength(v, v, {name: 1.5 * h for name, h in settle.SPANS.items()}).set_index("true_fall")
    assert t["confirmed"].is_monotonic_increasing and t["speaks_against_3"].is_monotonic_decreasing and t.loc[0.05, "speaks_against_3"] == 0 and t.loc[0.05, "confirmed"] > 0.9
    assert t["votes in the window of 9 points"].iloc[0] > t["votes in the window of 5 points"].iloc[0] > 0


def test_the_words_on_the_later_test():
    votes = pd.DataFrame([dict(first="2023-12-01", last=f"{y}-12-31", over_at_the_end_of=y + 3, close_votes=n, known_already=0, with_both_indexes=n // 2) for y, n in ((2024, 700), (2026, 1600))])
    strength = pd.DataFrame([dict(true_fall=x, last=f"{y}-12-31", confirmed=10 * x + (y - 2024) / 10, speaks_against_3=0.8 if x == 0 else 0.0) for y in (2024, 2026) for x in (0.0, 0.03, 0.05)])
    words = report.settle_words(votes, strength)
    assert "700 up to the end of 2024, and 1,600 up to November 2026" in words and "at the end of 2027" in words and "at the end of 2029" in words and "in 30 of 100 tries with the first votes and in 50 with all" in words
    with pytest.raises(ValueError, match="on file already"):
        report.settle_words(votes.assign(known_already=1), strength)


@pytest.mark.parametrize("too_narrow, hits, said, not_said", [(0.16, 0.13, ("too narrow, because 283 averages are taken off only 1,400 votes", "16 of 100 draws, not in 5", "there is no clear difference"), "seldom"),
                                                              (0.05, 0.01, ("chance alone seldom gives one like it",), "too narrow"), (0.05, 0.13, ("there is no clear difference",), "too narrow")])
def test_the_words_on_votes_of_the_same_state_and_year(too_narrow, hits, said, not_said):
    cells = pd.DataFrame([dict(sample=s, est=-0.013, lo=-0.028, hi=-0.003, cells=283, eff_left=672, eff_right=728) for s in ("fresh votes", report.OLD)]).set_index("sample")
    words = report.same_state_words(cells, dict(interval_leaves_out_zero=too_narrow, as_far_from_zero=hits), report.percent)
    assert all(w in words for w in said) and not_said not in words


def test_the_words_on_renewals_and_on_a_gap_that_holds_zero():
    row = lambda est, lo, hi: N(est=est, lo=lo, hi=hi, y="hv_3", smallest_detectable=0.049)
    low, gap, none = row(-0.03, -0.05, -0.01), row(-0.032, -0.057, -0.017), row(-0.01, -0.03, 0.01)
    assert report.renewal_words(low, gap, row(-0.018, -0.037, -0.005), row(-0.019, -0.041, -0.004)).startswith("They do not: here too the fresh votes lie below zero") and "But the difference is smaller." in report.renewal_words(low, gap, row(-0.018, -0.037, -0.005), gap)
    assert report.renewal_words(low, gap, none, none) == "They do: with the renewals the fresh votes hold zero."
    assert report.gap_words(none).endswith("holds zero, −1.0% (−3.0% to +1.0%), but only one of about 4.9 points would have been found in 4 of 5 tries.") and report.gap_words(gap).endswith("(−5.7% to −1.7%).")


def test_long_tables_stand_at_the_end_once():
    report.LONG.clear()
    assert report.aside("The fresh votes by list", "| a |") == report.aside("The fresh votes by list", "| a |") == "[The fresh votes by list](#the-fresh-votes-by-list)" and len(report.LONG) == 1
    report.LONG.clear()


def test_names_that_were_cut_stay_out():
    """No list in the repository holds a piece that goes. Doing it twice does no harm, and the id of a vote does not change."""
    d = pd.DataFrame(dict(vote_id=["ma_dls-a836f01412", "ma_dls-0"], title=["Purchase Of Land Owned By Somebody", "Land Owned By The Town"]))
    assert private.cut(d).tolist() == ["Purchase Of Land Owned By Private People", "Land Owned By The Town"] and private.cut(d.assign(title=private.cut(d))).equals(private.cut(d))
    met = set()
    for source in {i.split("-")[0] for i in private.CUTS}:
        t = next(pd.read_csv(f) for f in (ROOT / "data" / "votes" / f"{source}.csv.gz", ROOT / "data" / "extra" / "votes" / f"{source}.csv.gz") if f.exists())
        assert private.cut(t).equals(t["title"]), source
        met |= set(t["vote_id"])
    assert set(private.CUTS) <= met
