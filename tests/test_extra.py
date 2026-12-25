"""The extra sources: reading a site's rules, choosing the fresh votes, pairing two records of one vote, and before-and-after averages."""
import numpy as np
import pandas as pd
import pytest

from closecalls.extra import common, fresh, later, rules, side, web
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
    d = pd.DataFrame([dict(zip(names, x)) for x in r])
    return d.assign(date=pd.to_datetime(d["date"]), yes_share=100 * d["yes"] / (d["yes"] + d["no"]))


def test_a_vote_that_the_study_may_have_is_left_out():
    study = rows(("s1", "old", "M1", "2010-11-02", 510.0, 490.0, True), ("s2", "old", "M2", "2010-11-02", 300.0, 200.0, False))
    v = rows(("a", "x", "M1", "2010-11-05", 700.0, 300.0, True),         # money, same week: left out though the counts differ
             ("b", "x", "M1", "2010-11-02", 700.0, 300.0, False),        # another kind of question
             ("c", "x", "M1", "2010-12-10", 510.0, 490.0, True),         # same counts, five weeks later: a mistyped date
             ("d", "x", "M1", "2011-05-03", 510.0, 490.0, True),         # same counts half a year later: another vote
             ("e", "x", "M2", "2010-11-02", 700.0, 300.0, True),         # the study has no money question of that day
             ("f", "x", "M3", "2010-11-02", 510.0, 490.0, True))
    assert v.loc[fresh.may_be_known(v, study), "vote_id"].tolist() == ["a", "c"]


def test_one_copy_stays_and_it_is_the_better_one(monkeypatch):
    monkeypatch.setattr(fresh, "RANK", {"state": 0, "county": 1})
    v = rows(("c1", "county", "M1", "2010-11-02", 510.0, 490.0, True), ("s1", "state", "M1", "2010-11-02", 512.0, 490.0, True),
             ("c2", "county", "M1", "2010-11-02", 700.0, 300.0, True),            # a second question on the same ballot
             ("c3", "county", "M2", "2010-11-02", 510.0, 490.0, True), ("s3", "state", "M2", "2010-12-01", 510.0, 490.0, True))
    assert sorted(fresh.one_copy(v)["vote_id"]) == ["c2", "s1", "s3"]
    monkeypatch.setattr(fresh, "RANK", {"state": 0})
    with pytest.raises(ValueError, match="no rank for"):
        fresh.one_copy(v)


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
    says = pd.Series(["Police and fire levy", "Sheriff's operations", "Law-enforcement tax", "Insurance policy", "Fire engine"]).str.contains(later.POLICE, case=False, regex=True)
    assert says.tolist() == [True, True, True, False, False]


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
    same = agree_words(fresh, study, row(-0.009, -0.030, 0.010, smallest_detectable=0.029))
    other = agree_words(fresh, study, row(-0.030, -0.050, -0.010, smallest_detectable=0.029))
    assert "agree with" in same and "less than about 2.9%" in same and "1,500 close votes" in same
    assert "disagree with" in other and "leaves out zero" in other and "unnoticed" not in other
    assert "no clear change" in change_words("Scores", row(0.05, -0.02, 0.12), "")
    assert "lower" in change_words("Scores", row(-0.05, -0.08, -0.02), "")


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
    monkeypatch.setattr(side, "rd", lambda d, y: seen.append(d) or dict(est=0.0, se=1.0, lo=-2.0, hi=2.0, p=1.0))
    v = pd.DataFrame({"gov_id": towns, "date": pd.to_datetime("2010-05-08"), "state": "TX", "mechanism": "alcohol", "usable": True, "margin": 3.0,
                      "title": ["Sale of all alcohol"] * 39 + ["Prohibit the sale [yes=prohibits]"]})
    names = side.crashes(v)["what"]
    assert sorted(seen[0]["margin"]) == [-3.0] + [3.0] * 38           # the first town has no trustworthy count after its vote
    assert names[2].endswith("every year counted") and sorted(seen[2]["margin"]) == [-3.0] + [3.0] * 39


# ------------------------------------------------------------------ rules that places chose
@needs_govs
def test_who_can_be_a_look_alike():
    from closecalls.geo import load_govs
    g = load_govs().drop_duplicates("gov_id")
    a, b, c, d, other = g[(g["state"] == "OH") & (g["kind"] == "municipality")]["gov_id"].head(5)
    t = pd.DataFrame({"gov_id": [a, b, c, d], "state": "OH", "adopted": 1, "full": [1, 1, 0, 1],
                      "date": pd.to_datetime(["2015-06-10", "2016-03-01", "2020-01-15", None])})
    q = rules.candidates("parking", t)
    first = q[(q["date"] == "2015-06-01") & (q["adopted"] == 0)].set_index("gov_id")["free_years"]
    assert a not in first and b not in first                    # has the rule itself; takes it up within the years counted
    assert c in first and 4 < first[c] < 5                      # takes it up later: fine for three years, not for five
    assert d not in first and first[other] == 99                # on the list without a date: nobody knows since when
    assert q[q["adopted"] == 1].set_index("gov_id")["strict"].to_dict() == {a: True, b: True, c: False}


def test_dealing_the_rule_out_anew_keeps_the_numbers():
    q = pd.DataFrame({"state": ["OH"] * 10 + ["PA"] * 10, "gov_type": "municipality", "date": pd.Timestamp("2015-06-01"), "adopted": [1, 1, 1] + [0] * 7 + [1] + [0] * 9})
    new = rules.deal_anew(q, 1)
    assert new.groupby("state")["adopted"].sum().to_dict() == {"OH": 3, "PA": 1} and not new["adopted"].equals(q["adopted"])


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
