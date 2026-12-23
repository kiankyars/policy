"""The whole pipeline on a made-up country: plant an effect, check it comes out; plant none, check none does."""
import numpy as np
import pandas as pd
import pytest

from closecalls import analysis, panel

from conftest import needs_outcomes


@pytest.fixture
def country(tmp_path, monkeypatch):
    def make(effect, seed=0, towns=350):
        r = np.random.default_rng(seed)
        ids = [f"M{25 + (i % 2)}{i:05d}" for i in range(towns)]
        wealth = r.normal(size=towns)
        votes = []
        for i, g in enumerate(ids):
            for _ in range(r.poisson(7) + 1):
                m = float(np.clip(4 * wealth[i] + r.normal(0, 9), -45, 45))
                votes.append(dict(source="s", state="MA", gov_id=g, gov_type="municipality", mechanism="bond", purpose="schools",
                                  new_or_renewal="new", is_money=True, title="t", margin=m, yes_share=50 + m, passed=m > 0,
                                  yes=500 + 10 * m, no=500 - 10 * m, votes_cast=1000, date=pd.Timestamp(int(r.integers(2004, 2018)), int(r.integers(1, 13)), 5)))
        v = pd.DataFrame(votes)
        v.insert(0, "vote_id", [f"s-{i}" for i in range(len(v))])
        months = pd.date_range("2000-01-01", "2024-12-01", freq="MS")
        x = np.cumsum(r.normal(0.003, 0.002, (towns, len(months))) + 0.0004 * wealth[:, None], axis=1)
        pos = {g: i for i, g in enumerate(ids)}
        for q in v[v.passed].itertuples():
            k = (q.date.year - 2000) * 12 + q.date.month - 1
            x[pos[q.gov_id], k + 12:] += effect
        z = pd.DataFrame({"gov_id": np.repeat(ids, len(months)), "month": np.tile(months, towns), "zhvi": 1e5 * np.exp(x).ravel(),
                          "log_index": x.ravel(), "area_ratio": 1.0})
        (tmp_path / "votes").mkdir(exist_ok=True); (tmp_path / "out").mkdir(exist_ok=True)
        v.to_csv(tmp_path / "votes" / "s.csv.gz", index=False)
        z.to_parquet(tmp_path / "out" / "zhvi_city.parquet")
        yearly = z.assign(year=z.month.dt.year).groupby(["gov_id", "year"]).zhvi.mean().reset_index()
        yearly.assign(log_index=np.log(yearly.zhvi), coverage=1.0, own_share=1.0).to_parquet(tmp_path / "out" / "hpi_area.parquet")
        monkeypatch.setattr(panel, "VOTE_DIRS", [tmp_path / "votes"])
        monkeypatch.setattr(panel, "OUT", tmp_path / "out")
        return analysis.build()[0]
    return make


@needs_outcomes
def test_planted_effect_is_recovered_after_but_not_before_the_vote(country):
    v = country(0.05)
    s = analysis.sample_new_money(v)
    after, before = analysis.rd(s, "hv_3", covs=["hv_trend"]), analysis.rd(s, "hv_-3")
    assert after["lo"] < 0.05 < after["hi"] and after["p"] < 0.01
    assert before["lo"] < 0 < before["hi"]
    blind = analysis.rd(analysis.scramble(s), "hv_3", covs=["hv_trend"])
    assert blind["lo"] < 0 < blind["hi"]


def test_value_per_dollar_finds_a_known_answer():
    """Homes lose 0.6 dollars for each dollar approved, and half of the losing places win a second vote a year later."""
    r = np.random.default_rng(3)
    n = 4000
    m = r.normal(3, 9, n)
    size = r.uniform(1, 5, n)                                    # percent of the value of all homes
    won, later = m > 0, r.random(n) < 0.5
    first = pd.DataFrame({"gov_id": [f"S26{i:05d}" for i in range(n)], "date": pd.Timestamp("2010-05-04"), "margin": m, "passed": won})
    again = first[~won & later].assign(date=pd.Timestamp("2011-05-03"), margin=25.0, passed=True)
    v = pd.concat([first, again])
    v = v.assign(usable=True, lowers=False, is_money=True, mechanism="bond", new_or_renewal="new", gov_type="school_district", amount_kind="principal",
                 homes_total=1e9, hv_trend=r.normal(0, 0.05, len(v)), hv_own=1.0, near_3=r.normal(0, 0.03, len(v)),
                 alone_3=(r.random(len(v)) < 0.2).astype(float))
    size = np.concatenate([size, size[~won & later]])
    v["amount"] = size * 1e7
    got = won | later
    noise = r.normal(0, 0.03, n)
    y = noise - 0.006 * np.concatenate([size[:n]]) * got
    v["hv_3"] = np.concatenate([y, np.full(len(again), np.nan)])
    t = analysis.value_per_dollar(v.reset_index(drop=True)).set_index(["bonds", "what"])
    money = t.loc[("school bonds", "money approved within 3 years, percent of the value of homes")]
    each = t.loc[("school bonds", "dollars of home value per dollar approved")]
    assert money["lo"] < 1.5 < money["hi"]                       # three percent on average, for half of the losers too
    assert each["lo"] < -0.6 < each["hi"] and each["se"] < 0.5
    sized = t.loc[("all bonds", "dollars per dollar, using the size of each bond")]
    assert sized["lo"] < -0.6 < sized["hi"] and sized["hi"] < 0 and sized["reading"] == "worth less than residents paid"
    assert sized["se"] < t.loc[("all bonds", "dollars of home value per dollar approved"), "se"]      # knowing the size of each bond helps


def test_wins_within_three_years_count_every_new_measure_once():
    d = pd.DataFrame([("a", "2010-05-04", 1, "schools"), ("a", "2011-05-03", 1, "roads"), ("a", "2014-04-08", 1, "schools"),
                      ("b", "2010-05-04", -1, "schools"), ("b", "2010-11-02", -1, "schools"), ("b", "2012-05-01", 1, "schools"),
                      ("c", "2010-05-04", -1, "schools"), ("c", "2011-05-03", 1, "parks"), ("z", "2020-05-05", 1, "roads")],
                     columns=["gov_id", "date", "margin", "purpose"])
    d = pd.concat([d] * 40, keys=range(40)).reset_index(level=0).rename(columns={"level_0": "copy"})
    d = d.assign(gov_id=d["gov_id"] + d["copy"].astype(str), date=pd.to_datetime(d["date"]), passed=d["margin"] > 0, usable=True, is_money=True, lowers=False,
                 mechanism="bond", new_or_renewal="new", hv_3=0.0, hv_trend=np.random.default_rng(1).normal(size=len(d)),
                 gov_type=np.where(d["gov_id"].eq("c"), "county", "school_district"))
    d["margin"] = d["margin"] * np.random.default_rng(2).uniform(0.05, 9, len(d))
    table, _, s = analysis.second_tries(d)
    n = table.groupby("places")["n"].sum()
    assert n["all"] == n["school districts"] + n["cities, towns and counties"] and (n > 0).all()
    s = s.drop_duplicates(["gov_id", "date"]).set_index(["gov_id", "date"])
    got = {(g[:1], str(t.date())): (int(s.loc[(g, t), "wins_3y"]), int(s.loc[(g, t), "won_within_3y"])) for g, t in s.index if g.endswith("0") and len(g) == 2}
    assert got == {("a", "2010-05-04"): (2, 1), ("a", "2011-05-03"): (2, 1), ("a", "2014-04-08"): (1, 1),
                   ("b", "2010-05-04"): (1, 1), ("b", "2010-11-02"): (1, 1), ("b", "2012-05-01"): (1, 1),
                   ("c", "2010-05-04"): (1, 0), ("c", "2011-05-03"): (1, 1)}


def test_a_bump_that_both_sides_share_cancels_in_mirrored_fake_thresholds():
    r = np.random.default_rng(5)
    n = 12_000
    m = r.uniform(-20, 20, n)
    d = pd.DataFrame({"gov_id": [f"g{i}" for i in range(n)], "date": pd.Timestamp("2010-05-04"), "margin": m, "w": 1.0})

    def p_value(y):
        parts = []
        for c in analysis.FAKE_LINES:
            side = d.assign(y=y)[(m >= 0) == (c > 0)]
            parts.append(analysis.influence(side.assign(margin=side["margin"] - c), "y", 4.0))
        return analysis.joint(parts)["p"], analysis.joint(analysis.mirrored(parts))["p"]
    noise = r.normal(0, 1, n)
    single, mirrored = p_value(noise - 1.0 * (np.abs(m) > 5))             # a drop at 5 points, whoever won
    assert single < 1e-4 and mirrored > 0.01
    single, mirrored = p_value(noise - 1.0 * (m > 5))                     # a drop among winners only
    assert single < 1e-4 and mirrored < 1e-4


def test_the_pass_mark_is_strict_for_all_votes_and_lenient_for_parts():
    dens = pd.DataFrame({"by": ["all", "state", "source"], "group": ["all", "OH", "x"], "p_density": [0.02, 0.004, np.nan]})
    j = pd.DataFrame({"sample": ["all", "school districts"], "test": ["all traits together"] * 2, "p": [0.30, 0.004]})
    assert analysis.pass_mark(dens, j) == []
    assert len(analysis.pass_mark(dens.assign(p_density=[0.009, 0.0009, 0.5]), j.assign(p=[0.009, 0.0009]))) == 4
