"""The extra sources: reading a site's rules, choosing the fresh votes, pairing two records of one vote, and before-and-after averages."""
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from closecalls.extra import common, fair, fresh, later, report, rules, second_records, side, web
from closecalls.geo import ROOT

from conftest import needs_govs

TRAINING = "User-agent: GPTBot\nUser-agent: ClaudeBot\nUser-agent: CCBot\nDisallow: /\n\nUser-agent: *\nDisallow:\n"


def may(monkeypatch, robots, path, state="read"):
    monkeypatch.setattr(web, "rules", lambda host: (web._parse(robots), state))
    return web.allowed("https://example.org" + path)


@pytest.mark.parametrize("robots, path, ok, pause", [
    (TRAINING, "/results", True, 2.0),                                                                     # names only crawlers for training
    ("User-agent: *\nDisallow: /", "/results", False, 2.0),
    ("User-agent: *\nDisallow:\n\nUser-agent: Claude-User\nDisallow: /", "/results", False, 2.0),          # the name under which a person's question is answered
    ("User-agent: *\nCrawl-delay: 10\nDisallow: /search", "/results", True, 10.0),
    ("User-agent: *\nCrawl-delay: 10\nDisallow: /search", "/search?q=bond", False, 10.0),
    ("User-agent: *\nDisallow: /files/\nAllow: /files/votes/", "/files/votes/2010.pdf", True, 2.0),        # the longer rule wins
    ("User-agent: *\nDisallow: /*.pdf$", "/a/b.pdf", False, 2.0),
    ("User-agent: *\nContent-Signal: search=yes,ai-input=no\nAllow: /", "/results", False, 2.0),           # "do not feed this to an AI"
    ("User-agent: *\nContent-Signal: search=yes,ai-train=no\nAllow: /", "/results", True, 2.0),
])
def test_the_rules_of_a_site(monkeypatch, robots, path, ok, pause):
    said = may(monkeypatch, robots, path)
    assert said[0] is ok and said[1] == pause


def test_rules_that_cannot_be_read_mean_no(monkeypatch):
    assert may(monkeypatch, "", "/results", "no answer (403)")[0] is False


@pytest.mark.parametrize("code, page, state", [("404", "gone", "none"), ("400", "<Error/>", "none"), ("200", "<!doctype html><p>Home", "none"), ("403", "no", "no answer"),
                                              ("429", "slow down", "no answer"), ("503", "", "no answer"), ("200", TRAINING, "read")])
def test_what_an_answer_to_robots_txt_means(monkeypatch, tmp_path, code, page, state):
    monkeypatch.setattr(web, "DIR", tmp_path)
    monkeypatch.setattr(web.time, "sleep", lambda s: None)
    monkeypatch.setattr(web, "_curl", lambda url, out, *a, seconds=0: (out.write_text(page), (int(code), "text/plain"))[1])
    assert web.rules("example.org")[1].startswith(state)


def rows(*r):
    names = ["vote_id", "source", "gov_id", "date", "yes", "no", "is_money"]
    d = pd.DataFrame([dict(zip(names, x)) for x in r]).assign(state="IL", new_or_renewal="unknown", purpose="unknown", amount=np.nan, amount_kind="unknown")
    return d.assign(date=pd.to_datetime(d["date"]), yes_share=100 * d["yes"] / (d["yes"] + d["no"]))


def test_a_vote_that_the_study_may_have_is_left_out():
    study = rows(("s1", "old", "M1", "2010-11-02", 510.0, 490.0, True), ("s2", "old", "M2", "2010-11-02", 300.0, 200.0, False))
    v = rows(("a", "x", "M1", "2010-11-05", 700.0, 300.0, True),         # money, same week: left out though the counts differ
             ("b", "x", "M1", "2010-11-02", 700.0, 300.0, False),        # another kind of question
             ("c", "x", "M1", "2010-12-10", 510.0, 490.0, True),         # same counts, five weeks later: a mistyped date
             ("d", "x", "M1", "2011-05-03", 510.0, 490.0, True),         # same counts half a year later: another vote
             ("e", "x", "M2", "2010-11-02", 700.0, 300.0, True),         # the study has no money question of that day
             ("f", "x", "M3", "2010-11-02", 520.0, 490.0, True))
    assert v.loc[fresh.may_be_known(v, study), "vote_id"].tolist() == ["a", "c"]
    study = rows(("s1", "old", "M1", "2001-04-02", 671.0, 678.0, True))
    v = rows(("a", "x", "M9", "2001-04-03", 671.0, 678.0, True),         # the same 1,349 ballots, given to another place
             ("b", "x", "M9", "2001-07-01", 671.0, 678.0, True),         # and three months later
             ("c", "x", "M9", "2002-04-02", 671.0, 678.0, True))         # a year later: chance
    assert v.loc[fresh.may_be_known(v, study), "vote_id"].tolist() == ["a", "b"]
    assert not fresh.may_be_known(v.assign(state="IN"), study).any()
    assert not fresh.may_be_known(v.assign(yes=71.0, no=78.0), study.assign(yes=71.0, no=78.0)).any()                      # small counts agree by chance


def test_one_copy_stays_and_it_is_the_better_one(monkeypatch):
    monkeypatch.setattr(fresh, "RANK", {"state": 0, "county": 1})
    v = rows(("c1", "county", "M1", "2010-11-02", 510.0, 490.0, True), ("s1", "state", "M1", "2010-11-02", 512.0, 490.0, True),
             ("c2", "county", "M1", "2010-11-02", 700.0, 300.0, True),            # a second question on the same ballot
             ("c3", "county", "M2", "2010-11-02", 510.0, 490.0, True), ("s3", "state", "M2", "2010-12-01", 510.0, 490.0, True))
    assert sorted(fresh.one_copy(v)["vote_id"]) == ["c2", "s1", "s3"]
    known = v.assign(new_or_renewal=["renewal", "unknown", "new", "new", "new"], amount=[5.0, np.nan, 7.0, 8.0, 9.0], amount_kind=["rate_mills", *["principal"] * 4])
    kept = fresh.one_copy(known).set_index("vote_id")
    assert kept.loc["s1", ["new_or_renewal", "amount", "amount_kind"]].tolist() == ["renewal", 5.0, "rate_mills"]          # what only the other copy knew
    assert kept.loc["s3", ["new_or_renewal", "amount"]].tolist() == ["new", 9.0]
    assert sorted(fresh.one_copy(v, pd.Series([True, False, True, True, True]))["vote_id"]) == ["c1", "c2", "s3"]          # a list that lacks defeats gives way
    monkeypatch.setattr(fresh, "RANK", {"state": 0})
    with pytest.raises(ValueError, match="no rank for"):
        fresh.one_copy(v)


def votes_on_file(n, seed, missing=0.0, **more):
    """`n` made-up votes with margins as in life, of which a share of the defeats was never written down."""
    r = np.random.default_rng(seed)
    m = r.normal(6, 12, n)
    d = pd.DataFrame(dict(vote_id=[f"{seed}-{i}" for i in range(n)], gov_id=[f"M{seed}{i}" for i in range(n)], date=pd.Timestamp("2010-11-02"), margin=m, passed=m >= 0,
                          is_money=True, new_or_renewal="new", covers="all", source="x", usable=True)).assign(**more)
    return d[d["passed"] | (r.random(n) >= missing)]


def test_a_list_must_show_its_defeats():
    study = votes_on_file(5000, 1)
    lists = [votes_on_file(400, 2, source="whole"), votes_on_file(400, 3, 1.0, source="only wins"), votes_on_file(600, 4, 0.6, source="most defeats missing"),
             *[votes_on_file(60, 10 + i, 1.0 if i == 0 else 0.0, source="counties", covers=f"2600{i}") for i in range(8)], votes_on_file(6, 30, 1.0, source="short")]
    v = pd.concat(lists, ignore_index=True)
    sound, log = fresh.shows_defeats(v, study)
    assert sound.groupby(v["source"]).mean().round(1).to_dict() == {"whole": 1, "only wins": 0, "most defeats missing": 0, "counties": 0.9, "short": 1}
    assert not sound[v["covers"].eq("26000")].any() and sound[v["covers"].eq("26001")].all()          # one clerk who writes down wins only
    assert log.loc[log["verdict"].str.startswith("set aside"), "record"].tolist() == ["26000", "whole list", "whole list"]


def test_small_sums_are_left_out(monkeypatch):
    monkeypatch.setattr(fresh, "load_govs", lambda: pd.DataFrame(dict(gov_id=["M1", "S1"], kind=["municipality", "school_district"], population=[1000.0, 1000.0])))
    v = pd.DataFrame([("M1", 9000.0, "annual_levy", True), ("M1", 11000.0, "annual_levy", True), ("S1", 11000.0, "principal", True), ("M1", 0.5, "rate_mills", True), ("M1", np.nan, "unknown", True),
                      ("M1", 5.0, "principal", False)], columns=["gov_id", "amount", "amount_kind", "is_money"])
    assert fresh.too_small(v).tolist() == [True, False, True, False, False, False]                    # a rate or an unknown sum stays; 1,000 pupils stand for 6,500 residents


def test_a_second_try_must_have_been_visible(monkeypatch):
    monkeypatch.setattr(fresh, "BY_TOWN", {"town reports"})
    v = pd.DataFrame([("a", "county", "M1", "26001", "2010-05-01"), ("b", "county", "M2", "26001", "2014-05-01"), ("c", "county", "M3", "26003", "2010-05-01"), ("d", "county", "M3", "26003", "2012-05-01"),
                      ("e", "town reports", "M4", "all", "2010-05-01"), ("f", "town reports", "M4", "all", "2014-05-01"),
                      *[(f"g{y}", "town reports", "M5", "all", f"{y}-05-01") for y in range(2010, 2015)]], columns=["vote_id", "source", "gov_id", "covers", "date"]).assign(date=lambda d: pd.to_datetime(d["date"]))
    lost = v[v["vote_id"].isin(["a", "c", "e", "g2010", "g2012"])]
    assert dict(zip(lost["vote_id"], fresh.watched(lost, v))) == {"a": True, "c": False, "e": False, "g2010": True, "g2012": False}


def test_the_shaky_test_is_judged_by_draws(monkeypatch):
    monkeypatch.setattr(fair, "by_lot", lambda s, p: 0.2 if len(s) == 3 else 0.004)
    t = pd.DataFrame(dict(headline=["a", "b", "c", "a"], check=[fair.TRAITS] * 3 + ["nothing before the vote"], p=[0.001, 0.02, 0.3, 0.001], verdict=["fails", "warning", "passes", "fails"]))
    got = fair.settle(t, {"a": range(3), "b": range(4), "c": range(5)})
    assert got["verdict"].tolist() == ["passes", "fails", "passes", "fails"] and got["p_plain"].tolist() == t["p"].tolist()


@pytest.mark.parametrize("lean, low, high", [(0.0, 0.05, 1.0), (1.5, 0.0, 0.05)])
def test_draws_see_a_real_difference(monkeypatch, lean, low, high):
    r = np.random.default_rng(8)
    n = 500
    s = pd.DataFrame(dict(gov_id=[f"g{i}" for i in range(n)], date=pd.Timestamp("2010-11-02"), margin=r.uniform(-15, 15, n), votes_cast=1000.0))
    s["log_price"] = r.normal(size=n) + lean * (s["margin"] >= 0)
    p = fair._joint_job(fair.same_towns_job(s.assign(log_votes=1.0), {}))["p"]
    monkeypatch.setattr(fair, "WORKERS", 1)
    assert low <= fair.by_lot(s, p, 40) <= high


def test_the_gap_between_two_samples():
    rng = np.random.default_rng(3)
    n = 3000
    d = pd.DataFrame(dict(gov_id=[f"g{i}" for i in range(n)], date=pd.Timestamp("2010-11-02"), margin=rng.uniform(-20, 20, n)))
    d["y"] = 0.02 * (d["margin"] >= 0) + rng.normal(0, 0.05, n)
    other = d.assign(gov_id="h" + d["gov_id"], y=d["y"].to_numpy() + 0.06 * (d["margin"] >= 0))
    same, apart = fresh.gap(d, d.copy(), "y", []), fresh.gap(other, d, "y", [])
    assert abs(same["est"]) < 1e-12 and same["se"] < 0.01 * apart["se"]           # the same votes twice: no gap, and no doubt about it
    assert apart["lo"] < 0.06 < apart["hi"] and apart["p"] < 0.01


def test_averages_over_years():
    t = pd.DataFrame(dict(gov_id=["S1"] * 4 + ["S2"], year=[2009, 2010, 2012, 2013, 2012], score=[1.0, 2.0, 4.0, 6.0, 9.0]))
    gov, year = pd.Series(["S1", "S2", "S3"]), pd.Series([2010, 2010, 2010])
    x = later.Table(t, "score", gov, year)
    assert x.at(x.mean((-1, 0), 1))[0] == 1.5
    after = x.at(x.mean((1, 4), 2))
    assert after[0] == 5.0 and np.isnan(after[1:]).all()                          # one year of four is not enough; an unknown place has none
    late = later.Table(t, "score", gov, pd.Series([2030, 1980, 2010]))
    assert np.isnan(late.at(late.mean((1, 3), 1))).all()                          # votes outside the years on file


def test_the_average_change_of_the_state_is_taken_off(monkeypatch):
    monkeypatch.setattr(later, "peer_group", lambda govs: np.array([0] * 9 + [1] * 2))
    t = pd.DataFrame([dict(gov_id=f"M{i:02d}", year=y, n=10.0 + (y == 2011) * (i if i < 9 else 5)) for i in range(11) for y in (2010, 2011)])
    x = later.Table(t, "n", pd.Series(["M00", "M08", "M09"]), pd.Series([2010] * 3))
    got = x.at(x.less_peers(x.mean((1, 1), 1) - x.mean((0, 0), 1)))
    assert got[:2].tolist() == [-4.0, 4.0] and np.isnan(got[2])                   # changes of 0 and 8 where the average is 4; two places are too few to compare with


def test_percent_of_the_middle():
    assert later.percent(np.array([0.0, 11.0, 0.0]), np.array([5.0, 9.0, 0.0])).tolist()[:2] == [-200.0, 20.0]
    assert np.isnan(later.percent(np.array([0.0]), np.array([0.0]))[0])


def test_words_for_police():
    says = pd.Series(["Police and fire levy", "Sheriff's operations", "Law-enforcement tax", "Insurance policy", "Fire engine", "Vernon Police Jury -- 3 Mills, Library", "Police Jurors' pay",
                      "Police Jury -- Sheriff's jail"]).str.contains(later.POLICE, case=False, regex=True)
    assert says.tolist() == [True, True, True, False, False, False, False, True]                      # a Police Jury governs a parish


def test_forces_that_leave_the_tables_for_good():
    every = (2010, 2011, 2012, 2013, 2014)
    t = pd.DataFrame([(g, y, n) for g, years, n in (("M1700001", (2010, 2011), 5.0), ("M1700005", (2010, 2011), 12.0), ("M1700003", (2010, 2011, 2012, 2013), 5.0), ("M1800001", (2010, 2011), 5.0),
                                                    *[(f"M17001{i:02d}", every, 5.0) for i in range(40)], *[(f"M19001{i:02d}", every if i < 6 else (2010, 2011), 5.0) for i in range(8)])
                      for y in years], columns=["gov_id", "year", "officers"]).assign(officers_reported=True)
    crimes_only = pd.DataFrame({"gov_id": "M1700004", "year": [2010, 2011, 2012, 2013, 2014], "officers": [3.0, 3.0, np.nan, np.nan, np.nan], "officers_reported": [True, True, False, False, False]})
    t = pd.concat([t, crimes_only], ignore_index=True)                # still there with its crimes: not closed
    got = later.with_closed(t).iloc[int(t["officers_reported"].sum()):]
    assert [tuple(x) for x in got.to_numpy()] == [("M1700001", 2012, 0.0), ("M1700001", 2013, 0.0), ("M1700001", 2014, 0.0)]
    # not closed: gone for one year only, twelve officers, or gone together with a quarter of the state's list or all of it


def test_a_vote_that_forbids_must_say_so():
    v = pd.DataFrame(dict(source="x", title=["Sale of beer", "Prohibit the sale of beer [yes=prohibits]"], margin=[2.0, 2.0]))
    assert later.freer(v)["margin"].tolist() == [2.0, -2.0]
    with pytest.raises(ValueError, match="speak of forbidding"):
        later.freer(v.assign(title=["Sale of beer", "Shall the sale of beer be prohibited"]))


@needs_govs
def test_counts_of_one_county_are_not_a_whole_district():
    govs = common.county_shares()
    split = next(g for g, c in govs.items() if g.startswith("S") and max(c.values()) < 0.9)
    whole = next(g for g, c in govs.items() if g.startswith("S") and max(c.values()) > 0.9999)
    top = lambda g: max(govs[g], key=govs[g].get)
    assert common.share_covered(split, top(split)) < common.NEARLY_ALL < common.share_covered(whole, top(whole))
    assert common.share_covered(split, "|".join(govs[split])) == pytest.approx(1) and common.share_covered(split, "all") == 1


def test_rounding_never_changes_a_stated_winner():
    raw = pd.DataFrame(dict(yes_share=[50.0, 66.7, 49.6, 60.0, 54.0], threshold=[50.0, 200 / 3, 50.0, 60.0, 55.0], passed=[True, False, True, False, True]))
    got = common._as_counts(raw, 0.5)
    share = 100 * got["yes"] / common.SCALE
    assert share[0] > 50 and share[1] < 200 / 3 and share[2] > 50 and share[3] < 60 and share[4] == 54.0


def test_the_report_says_what_the_gap_decides():
    from types import SimpleNamespace as N
    from closecalls.extra.report import agree_words, change_words
    row = lambda est, lo, hi, **more: N(est=est, lo=lo, hi=hi, eff_left=700, eff_right=800, **more)
    fresh, study = row(-0.007, -0.025, 0.012), row(0.0024, -0.0043, 0.0109)
    wide = agree_words(fresh, study, row(-0.009, -0.030, 0.010, smallest_detectable=0.029))
    same = agree_words(fresh, study, row(-0.001, -0.011, 0.010, smallest_detectable=0.015))
    other = agree_words(fresh, study, row(-0.030, -0.050, -0.010, smallest_detectable=0.029))
    assert "do not contradict" in wide and "too few to confirm" in wide and "2.9% would have been noticed four times in five" in wide and "1,500 close votes" in wide
    assert "The fresh votes agree with" in same
    assert "disagree with" in other and "leaves out zero" in other and "noticed" not in other
    assert "fail two of the study's own tests (a, b), so they decide nothing" in agree_words(fresh, study, row(-0.009, -0.030, 0.010, smallest_detectable=0.029), ["a", "b"])
    failed = agree_words(fresh, study, row(-0.030, -0.050, -0.010, smallest_detectable=0.029), ["no pile-up at the line"])
    assert failed.startswith("**The fresh votes fail one of the study's own tests (no pile-up at the line), so they decide nothing.**") and "they disagree with" in failed
    with pytest.raises(ValueError, match="nothing can be said"):
        agree_words(fresh, study, row(np.nan, np.nan, np.nan, smallest_detectable=np.nan))
    assert change_words("Scores", row(np.nan, np.nan, np.nan), "") == "Scores: too few votes to say."
    assert "no clear change" in change_words("Scores", row(0.05, -0.02, 0.12), "")
    assert "lower" in change_words("Scores", row(-0.05, -0.08, -0.02), "")


def test_the_report_never_says_more_than_its_tables():
    from types import SimpleNamespace as N
    say = lambda r: "so much"
    one = lambda name, reading: dict(name=name, outcome="home values", decides=True, reading=reading, scale=False)
    t = pd.DataFrame([one("Shops", "a hint"), one("Smoke", "a difference, but its own check fails"), one("Parking", "too few to say"), one("Schools", "no clear difference")])
    words = report.rules_words(t, say)
    assert "**Hints:** shops, home values: so much." in words and "Smoke, home values: a difference shows (so much), but it was there before the rule too" in words and words.endswith("to say anything: parking.")
    assert report.rules_words(t[t["name"].isin(["Parking", "Schools"])], say).startswith("The one rule that could be judged gives no hint. Too few")
    assert report.rules_words(t[t["name"].isin(["Smoke", "Schools"])], say).startswith("None of the two rules that could be judged gives a hint. Smoke, home values: a difference shows")
    casino = lambda est, lo, hi: report.casino_words(dict(est=est, lo=lo, hi=hi, smallest_detectable=1.0), "so much")
    assert "too few places" in casino(np.nan, np.nan, np.nan) and "None shows" in casino(0.3, -0.4, 1.0) and "does not work well here" in casino(0.9, 0.2, 1.6)
    row = lambda est, lo, hi: N(est=est, lo=lo, hi=hi)
    clear, unclear, none = row(2.0, 1.0, 3.0), row(0.5, -1.0, 2.0), row(np.nan, np.nan, np.nan)
    assert report.also_before(clear, clear) and not report.also_before(clear, unclear) and not report.also_before(unclear, clear) and not report.also_before(clear, none)


@needs_govs
def test_zip_changes_are_percent_and_less_the_state(monkeypatch, tmp_path):
    from closecalls.geo import load_govs
    g = load_govs().drop_duplicates("gov_id")
    towns = g[(g["state"] == "OH") & (g["kind"] == "municipality")]["gov_id"].head(12).tolist()
    t = pd.DataFrame([(town, year, m, 10 + 0.01 * (year - 2000) + (0.02 if town == towns[0] and year > 2010 else 0), 1.0)
                      for town in towns for year in range(2000, 2016) for m in side.ZIP], columns=["gov_id", "year", "measure", "value", "coverage"])
    t.to_parquet(tmp_path / "zip_outcomes.parquet")
    monkeypatch.setattr(side, "TABLES", tmp_path)
    monkeypatch.setattr(side, "winsor", lambda x: x)
    v = side.zip_changes(pd.DataFrame({"gov_id": towns[:2], "date": pd.to_datetime(["2010-11-02"] * 2)}))
    assert v["jobs_after"].tolist() == pytest.approx([2 - 2 / 12, -2 / 12]) and v["jobs_before"].tolist() == pytest.approx([0, 0])


@needs_govs
def test_a_yes_that_forbids_alcohol_is_turned_around(monkeypatch, tmp_path):
    from closecalls.geo import load_govs
    g = load_govs().drop_duplicates("gov_id")
    towns = g[(g["state"] == "TX") & (g["kind"] == "municipality")]["gov_id"].head(40).tolist()
    t = pd.DataFrame([(town, year, 5000, 10, 20, False) for town in towns for year in range(2003, 2020)],
                     columns=["gov_id", "year", "population", "drinking_crashes", "injury_crashes", "too_low"])
    t.loc[t["gov_id"].eq(towns[0]) & t["year"].between(2011, 2013), ["drinking_crashes", "injury_crashes", "too_low"]] = 0, 0, True
    t.to_parquet(tmp_path / "tx_crashes.parquet")
    seen = []
    monkeypatch.setattr(side, "TABLES", tmp_path)
    monkeypatch.setattr(side, "read", lambda *a: None)
    monkeypatch.setattr(side, "rd", lambda d, y: seen.append(d) or dict(est=0.0, se=1.0, lo=-2.0, hi=2.0, p=1.0))
    v = pd.DataFrame({"gov_id": towns, "date": pd.to_datetime("2010-05-08"), "state": "TX", "mechanism": "alcohol", "usable": True, "margin": 3.0,
                      "title": ["Sale of all alcohol"] * 39 + ["Prohibit the sale [yes=prohibits]"]})
    names = side.crashes(v)["what"]
    assert sorted(seen[0]["margin"]) == [-3.0] + [3.0] * 38           # the first town has no trustworthy count after its vote
    assert names[2].endswith("every year counted") and sorted(seen[2]["margin"]) == [-3.0] + [3.0] * 39


# ------------------------------------------------------------------ rules that places chose
@needs_govs
def test_who_can_be_a_look_alike(monkeypatch):
    from closecalls.geo import load_govs
    g = load_govs().drop_duplicates("gov_id")
    a, b, c, d, e, f, other = g[(g["state"] == "OH") & (g["kind"] == "municipality")]["gov_id"].head(7)
    t = pd.DataFrame({"gov_id": [a, b, c, d, e, f, f], "state": "OH", "adopted": [1, 1, 1, 1, 0, 1, 1], "full": [1, 1, 0, 1, 0, 0, 1],
                      "date": pd.to_datetime(["2015-06-10", "2016-03-01", "2020-01-15", None, None, "2001-05-01", "2018-09-20"])})
    q = rules.candidates("parking", t)
    first = q[(q["date"] == "2015-06-01") & (q["adopted"] == 0)].set_index("gov_id")["free_years"]
    assert a not in first and b not in first                    # has the rule itself; takes it up within the years counted
    assert c in first and 4 < first[c] < 5                      # takes it up later: fine for three years, not for five
    assert d not in first and first[other] == 99                # on the list without a date: nobody knows since when
    assert e not in first and f not in first                    # only a part of the rule; a smaller reform long before
    chose = q[q["adopted"] == 1].set_index("gov_id")
    assert chose["strict"].to_dict() == {a: True, b: True, c: False, f: True}
    assert chose.at[f, "date"] == pd.Timestamp("2018-09-01")    # the day of the full reform, not of the smaller one before it
    monkeypatch.setitem(rules.RULES, "parking", replace(rules.RULES["parking"], says_no=("refused",)))
    said = lambda what: set(rules.candidates("parking", t.assign(answer=what)).query("adopted == 0")["gov_id"])
    assert e in said("refused") and e not in said("a plan")     # turned it down: a real no; only planned it: neither
    assert other in said("refused")
    monkeypatch.setitem(rules.HIDDEN, "parking", {other})
    assert other not in said("refused")                         # known to have a part of the rule, though the list does not say so


def test_dealing_the_rule_out_anew_keeps_the_numbers():
    q = pd.DataFrame({"state": ["OH"] * 10 + ["PA"] * 10, "gov_type": "municipality", "date": pd.Timestamp("2015-06-01"), "adopted": [1, 1, 1] + [0] * 7 + [1] + [0] * 9})
    new = rules.deal_anew(q, 1)
    assert new.groupby("state")["adopted"].sum().to_dict() == {"OH": 3, "PA": 1} and not new["adopted"].equals(q["adopted"])


def test_the_trial_with_dealt_out_rules_shows_nothing_of_the_real_difference():
    r = np.random.default_rng(5)
    n = 600
    q = pd.DataFrame({"gov_id": [f"M{i}" for i in range(n)], "state": "OH", "gov_type": "municipality", "county": [f"c{i % 60}" for i in range(n)], "date": pd.Timestamp("2015-06-01"), "size": r.normal(size=n), "w": 1.0})
    q["adopted"], q["strict"] = (r.random(n) < 0.5).astype(int), True
    q["free_years"] = np.where(q["adopted"] == 1, 99.0, np.where(r.random(n) < 0.2, 3.5, 99.0))              # some of the others take the rule up after three and a half years
    q["y"], q["early"] = 0.05 * q["adopted"] + 0.05 * (q["free_years"] == 3.5) + r.normal(0, 0.02, n), r.normal(0, 0.02, n)
    o = rules.Outcome("home values", "y", "early", ["size"], 5)
    real, trials = rules.compare(q, o), [rules.compare(q, o, seed)["est"] for seed in range(12)]
    assert 4 < real["est"] < 6 and real["n_matched"] > 200
    assert abs(np.mean(trials)) < 0.4


@needs_govs
def test_a_countys_smoke_free_law_holds_in_its_towns(monkeypatch, tmp_path):
    from closecalls.geo import load_govs
    pd.DataFrame({"state": ["WV"], "restaurants_date": [None], "bars_date": [None]}).to_csv(tmp_path / "smoke_free_states.csv", index=False)
    monkeypatch.setattr(rules, "FOLDERS", [tmp_path])
    g = load_govs().drop_duplicates("gov_id")
    g = g[(g["state"] == "WV") & (g["kind"] == "municipality")]
    inside = g[g["county_fips"] == g["county_fips"].value_counts().index[0]]
    fips, (own_later, other, spared) = inside["county_fips"].iloc[0], inside["gov_id"].head(3)
    town = inside.set_index("gov_id")["name"][spared].split(" OF ")[1].title()
    outside, free = g.loc[g["county_fips"] != fips, "gov_id"].head(2)
    t = pd.DataFrame({"gov_id": [f"C{fips}", own_later, outside], "state": "WV", "adopted": 1, "whole_county": [1, 0, 0], "date": pd.to_datetime(["2008-03-01", "2012-05-01", "2007-02-01"]),
                      "name": [f"Some County (except the cities of Nowhere, and {town})", "x", "y"]})
    q = rules.candidates("smoke_free", t)
    assert q[q["adopted"] == 1]["gov_id"].tolist() == [outside]      # the town inside the county already had the rule when it passed its own law
    look_alikes = set(q[q["adopted"] == 0]["gov_id"])
    assert {free, spared} <= look_alikes and not {own_later, other} & look_alikes
    assert rules.exceptions("Indianapolis/Marion County (except the cities of Beech Grove, Lawrence, Southport, and Speedway)") == {"BEECH GROVE", "LAWRENCE", "SOUTHPORT", "SPEEDWAY"}
    assert rules.exceptions("Perry County (except the city of Hazard)") == {"HAZARD"} and not rules.exceptions("Olmsted County")


def test_the_words_for_a_rule():
    say = lambda n, q, before: rules.reading(dict(n_matched=n, q=q, p_before=before))
    assert say(12, np.nan, np.nan) == "too few to say"
    assert say(80, 0.2, 0.5) == say(80, np.nan, 0.5) == "no clear difference"
    assert say(80, 0.01, 0.5) == "a hint"
    assert say(80, 0.01, 0.01) == "a difference, but its own check fails"


def test_a_local_smoke_free_law_needs_a_state_without_one(monkeypatch, tmp_path):
    pd.DataFrame({"state": ["CA", "MA"], "restaurants_date": ["1995-01-01", "2004-07-05"], "bars_date": ["1998-01-01", "2004-07-05"]}).to_csv(tmp_path / "smoke_free_states.csv", index=False)
    monkeypatch.setattr(rules, "FOLDERS", [tmp_path])
    t = pd.DataFrame({"state": ["CA", "CA", "MA", "TX"], "date": pd.to_datetime(["1994-06-01", "1996-06-01", "2000-01-01", "2010-01-01"])})
    assert rules.smoke_free(t).index.tolist() == [0, 2, 3]


@needs_govs
def test_a_town_that_was_smoke_free_just_before_its_state_is_nobodys_look_alike(monkeypatch, tmp_path):
    from closecalls.geo import load_govs
    pd.DataFrame({"state": ["MA"], "restaurants_date": ["2004-07-05"], "bars_date": ["2004-07-05"]}).to_csv(tmp_path / "smoke_free_states.csv", index=False)
    monkeypatch.setattr(rules, "FOLDERS", [tmp_path])
    g = load_govs().drop_duplicates("gov_id")
    a, b, other = g[(g["state"] == "MA") & (g["kind"] == "township")]["gov_id"].head(3)
    t = pd.DataFrame({"gov_id": [a, b], "state": "MA", "adopted": 1, "date": pd.to_datetime(["2001-06-01", "2002-08-01"])})
    q = rules.candidates("smoke_free", t)
    assert q[q["adopted"] == 1]["gov_id"].tolist() == [a]           # b's law is too close to the state's to be counted
    assert b not in set(q[q["adopted"] == 0]["gov_id"]) and other in set(q[q["adopted"] == 0]["gov_id"])


@needs_govs
def test_home_values_for_rules_are_those_of_the_study():
    from closecalls.outcomes_wide import home_values, read
    if read("hpi_area", ["gov_id"]) is None or read("zhvi_city", ["gov_id"]) is None:
        pytest.skip("the outcome tables are not built")
    ids = read("hpi_area", ["gov_id"])["gov_id"].drop_duplicates().sample(300, random_state=1).to_list()
    q = pd.DataFrame({"gov_id": ids, "date": pd.to_datetime(["2005-06-01", "2015-11-01", "2021-08-01"] * 100)})
    study, mine = home_values(q, neighbors=False), rules.homes(q, {3, 5})
    for c in mine:
        np.testing.assert_allclose(mine[c], study[c], equal_nan=True)


# ------------------------------------------------------------------ the table of every source
def test_the_page_of_every_source_is_the_table():
    from closecalls.extra import all_sources
    if not (ROOT / "data" / "extra" / "all_sources.csv").exists():
        pytest.skip("the table is not made yet")
    d = all_sources.load()
    assert (ROOT / "docs" / "all_sources.md").read_text() == all_sources.page(d)
    assert not d[["holds", "years", "why"]].stack().str.contains(r"\?|TODO|\bI\b").any()          # nothing left open, nothing from the notes
    links = d.loc[d["link"].ne(""), "link"]
    assert links.str.match(r"https?://[^\s|)]+$").all()


@needs_govs
def test_a_win_that_did_not_count_stops_the_list(monkeypatch, tmp_path):
    monkeypatch.setattr(common, "PUBLIC", tmp_path)
    from closecalls.geo import load_govs
    g = load_govs().drop_duplicates("gov_id")
    g = g[(g["state"] == "OR") & (g["kind"] == "municipality")].head(30)
    raw = pd.DataFrame(dict(source="or_x", source_ref=[f"row {i}" for i in range(30)], state="OR", date="2006-05-16", gov_name=g["name"].str.replace("CITY OF ", "").to_numpy(), gov_type="municipality", county="",
                            title="Levy for the library", mechanism="property_tax", purpose="parks_culture", new_or_renewal="new", yes=300, no=200, threshold=50.0, passed=True, passed_basis="official",
                            amount=np.nan, amount_kind="unknown", covers="all"))
    assert len(common.save_extra("or_x", raw, public=True)) == 30
    raw.loc[3, "passed"] = False
    with pytest.raises(ValueError, match="turnout rule"):
        common.save_extra("or_x", raw, public=True)
    assert len(common.save_extra("or_x", raw, public=True, lost_above="the city withdrew it")) == 29
    with pytest.raises(ValueError, match="too coarse"):
        common.save_extra("or_x", raw, public=True, percent_only=0.5)


def test_second_records_are_counted_list_by_list(monkeypatch, tmp_path):
    monkeypatch.setattr(second_records, "SECOND", tmp_path)
    monkeypatch.setattr(second_records, "PRIVATE", tmp_path / "none")
    names = ["vote_id", "margin", "points_apart", "same_winner"]
    pd.DataFrame([("oh_sos-1", 2.0, 0.0, True), ("oh_sos-2", 3.0, 4.0, False), ("oh_sos-3", 9.0, 0.5, True), ("oh_sos-4", 1.0, 2.0, False)], columns=names).to_csv(tmp_path / "a.csv", index=False)
    pd.DataFrame([("oh_sos-1", 2.0, 3.0, False), ("oh_sos-2", 3.0, 0.0, True)], columns=names).to_csv(tmp_path / "b.csv", index=False)
    pd.DataFrame([("nj_counties-1", True), ("nj_counties-2", False)], columns=["vote_id", "same_winner"]).to_csv(tmp_path / "winners_only.csv", index=False)
    pd.DataFrame([("oh_sos-1", "both right (different questions)")], columns=["vote_id", "finding"]).to_csv(tmp_path / "b_traced.csv", index=False)
    pd.DataFrame([("oh_sos-2", "second right")], columns=["vote_id", "finding"]).to_csv(tmp_path / "a_traced.csv", index=False)
    t = second_records.by_list(second_records.pairs(), second_records.traced()).set_index("source")
    ohio = t.loc["oh_sos"]
    assert (ohio["votes"], ohio["other_winner"], ohio["of_them_wrong_winner"], ohio["other_winner_not_traced"], ohio["close"]) == (4, 2, 1, 1, 3)      # the last vote was never looked up
    assert ohio["within_a_tenth"] == 0.25 and ohio["in_study"]
    assert t.loc["nj_counties", ["votes", "other_winner", "with_share"]].tolist() == [2, 1, 0] and not t.loc["nj_counties", "in_study"]


def test_the_yes_share_of_a_record():
    both = pd.DataFrame(dict(yes=[60, np.nan, np.nan], no=[40, np.nan, np.nan], yes_share=[61.0, 55.5, np.nan]))
    np.testing.assert_allclose(common.yes_in_percent(both), [60, 55.5, np.nan])               # the counts first, then what is printed
    np.testing.assert_allclose(common.yes_in_percent(both.drop(columns="yes_share")), [60, np.nan, np.nan])
    np.testing.assert_allclose(common.yes_in_percent(both.drop(columns=["yes", "no"])), [61, 55.5, np.nan])


def test_a_pair_starts_from_the_copy_that_the_study_kept():
    p = pd.DataFrame([("oh_osba-1", "oh_sos-1", "x", 60.0, 59.0, 1.0, False), ("oh_osba-1", "oh_counties-1", "y", 60.0, 59.5, 0.5, True), ("oh_sos-2", "oh_counties-2", "z", 40.0, 41.0, 1.0, True),
                      ("oh_sos-3", "oh_more_counties-3", "u", 70.0, 71.0, 1.0, True), ("ct_local-4", np.nan, "v", 55.0, 45.0, 10.0, False)],
                     columns=["vote_id", "vote_id_2", "pair", "yes_share", "yes_share_2", "points_apart", "same_winner"]).assign(differ=lambda d: ~d["same_winner"])
    t = pd.DataFrame([("oh_osba-1", "x", "second right"), ("ct_local-4", "v", "second right")], columns=["vote_id", "pair", "finding"])
    got = second_records.of_the_study(p, t, pd.Series(["oh_sos-1", "oh_sos-2", "oh_sos-3", "ct_local-4"]))
    assert got["vote_id"].tolist() == ["oh_sos-1", "oh_osba-1", "oh_sos-2", "oh_sos-3", "ct_local-4"] and got["yes_share_2"].tolist() == [60.0, 59.5, 41.0, 71.0, 45.0]
    assert got["finding"].tolist() == ["study right", "", "", "", "second right"]                    # the study kept the better copy
    assert second_records.in_all(got).iloc[0].tolist() == [4, 2, 1, 1, 0]                             # one vote in three lists counts once
    assert second_records.in_all(got.assign(finding="")).iloc[0].tolist() == [4, 2, 0, 0, 2]          # nobody looked at the originals


def test_votes_that_were_looked_up_one_by_one_are_counted_apart():
    p = pd.DataFrame([("oh_osba-1", False), ("oh_osba-2", True), ("or_osba-1", False)], columns=["vote_id", "same_winner"]).assign(differ=lambda d: ~d["same_winner"], pair="x_looked_up")
    p["source"], p["finding"] = p["vote_id"].str.split("-").str[0], ["second right", "study right", "cannot tell"]
    asked = pd.DataFrame(dict(vote_id=["oh_osba-1", "oh_osba-2", "oh_osba-3", "oh_osba-4", "or_osba-1", "or_osba-2", "landvote-1"])).assign(source=lambda d: d["vote_id"].str.split("-").str[0], picked=["nearest"] * 6 + ["several"])
    t = second_records.looked_up(p, asked).set_index(["picked", "source"])
    assert t.loc[("nearest", "oh_osba")].tolist() == [4, 2, 1, 1] and t.loc[("nearest", "or_osba")].tolist() == [2, 1, 1, 0] and t.loc[("several", "landvote")].tolist() == [1, 0, 0, 0]
    near, _, several, *_ = report.looked_up_words(t.reset_index())
    assert "6 votes of the study" in near and "found it for 3, and the study has the wrong winner in 1 of these" in near and "In 1 more the winner differs too" in near
    assert "looked up 1 votes" in several and "found it for 0" in several


def test_votes_that_may_lack_a_county():
    shares = {"A": {"39001": 0.8, "39003": 0.2}, "B": {"39001": 0.96, "39003": 0.04}, "M": {"26001": 0.6, "26003": 0.4}}
    s = pd.DataFrame([("1", "oh_osba", "A", 1.0, "2015-11-03"), ("2", "oh_osba", "B", 1.0, "2015-11-03"), ("3", "oh_osba", "A", 3.5, "2015-11-03"), ("4", "oh_osba", "A", -1.0, "2015-11-03"), ("5", "oh_sos", "A", 1.0, "2015-11-03"),
                      ("6", "mi_treasury", "M", 1.0, "2004-06-14"), ("7", "mi_treasury", "M", -3.0, "2005-05-03"), ("8", "tx_brb", "not known", 1.0, "2015-11-03")], columns=["vote_id", "source", "gov_id", "margin", "date"])
    assert s.loc[second_records.may_lack_a_county(s, pd.Series(["4"]), shares), "vote_id"].tolist() == ["1", "7"]      # 4 is confirmed by a second record


def test_the_second_records_that_are_put_into_the_main_number():
    p = pd.DataFrame([("same", "x", 0.0, True, 51.0), ("slip", "x", 2.0, True, 53.0), ("other question", "x", 9.0, False, 44.0), ("study right", "x", 5.0, False, 46.0), ("turnout rule", "x", 0.0, False, 55.0),
                      ("winner only", "x", np.nan, False, np.nan), ("two records", "x", 1.0, True, 52.0), ("two records", "y", 4.0, False, 47.0)], columns=["vote_id", "pair", "points_apart", "same_winner", "yes_share_2"])
    p["differ"] = ~p["same_winner"]
    t = pd.DataFrame([("other question", "x", "both right (another question)"), ("study right", "x", "study right"), ("two records", "y", "second right"), ("turnout rule", "x", "second right")], columns=["vote_id", "pair", "finding"])
    got = second_records.differing(second_records.of_the_study(p.assign(yes_share=50.0), t, p["vote_id"]))
    assert {*got.index} == {"slip", "turnout rule", "winner only", "two records"}
    assert got[["slip", "two records"]].tolist() == [53.0, 47.0] and got[["turnout rule", "winner only"]].isna().all()


def test_which_votes_stand_behind_each_row_of_the_main_number(monkeypatch):
    v = pd.DataFrame([("oh_osba-1", 0.4), ("oh_osba-2", -0.3), ("or_osba-1", 0.6), ("tx_brb-1", 0.1), ("tx_brb-2", 8.0), ("tx_brb-3", 1.0)], columns=["vote_id", "margin"])
    v = v.assign(source=v["vote_id"].str.split("-").str[0], threshold=50.0)
    p = pd.DataFrame([("oh_osba-2", 49.7, 49.7, 0.0, True), ("tx_brb-2", 58.0, 46.0, 12.0, False), ("tx_brb-3", 51.0, 51.0, 0.0, False)], columns=["vote_id", "yes_share", "yes_share_2", "points_apart", "same_winner"])
    p = p.assign(differ=~p["same_winner"], finding="")
    seen = []
    monkeypatch.setattr(second_records, "sample_new_money", lambda v: v)
    monkeypatch.setattr(second_records, "run_jobs", lambda jobs: seen.extend(jobs) or pd.DataFrame([dict(tag, est=0.01 * i, se=0.1, lo=0.0, hi=0.0) for i, (_, tag, _) in enumerate(jobs)]))
    t = second_records.main_number(p, v)
    margins = [dict(zip(d["vote_id"], d["margin"].round(6))) for d, _, _ in seen]
    assert margins[0] == dict(zip(v["vote_id"], v["margin"]))
    assert margins[1] == {"oh_osba-1": 0.4, "oh_osba-2": -0.3, "or_osba-1": 0.6, "tx_brb-1": 0.1, "tx_brb-2": -4.0}      # tx_brb-3 lost by another rule and is left out
    assert {*margins[2]} == {"oh_osba-1", "oh_osba-2", "or_osba-1", "tx_brb-1"}
    assert {*margins[3]} == {*v["vote_id"]} - {"oh_osba-1"}                                          # near the line, from an association, and confirmed by nobody
    assert t["votes_changed"].tolist() == [0, 2, 2, 1] and t["worth_saying"].tolist() == [False, True, True, True]


def test_the_draws_stop_early_only_when_the_answer_is_clear(monkeypatch):
    s = pd.DataFrame(dict(gov_id=["a", "b"], date=pd.Timestamp("2010-11-02"), margin=[1.0, -1.0], votes_cast=[10.0, 10.0]))
    asked = []

    class Here:                                                    # runs in this process, so the stand-in below is seen
        def __init__(self, n): pass
        def __enter__(self): return self
        def __exit__(self, *a): pass
        def map(self, f, x): return [f(i) for i in x]

    monkeypatch.setattr(fair, "ProcessPoolExecutor", Here)
    monkeypatch.setattr(fair, "_draw", lambda a: [asked.append(k) or k / 500 for k in a[1]])                   # draw k gives p = k / 500
    assert fair.by_lot(s, 0.03) == 17 / 101 and sorted(asked) == list(range(100))                              # draws 0 to 15 are as extreme: enough
    asked.clear()
    assert fair.by_lot(s, 0.02) == 12 / 501 and sorted(asked) == list(range(500))
