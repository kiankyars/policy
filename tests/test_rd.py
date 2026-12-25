"""The estimator must recover effects we planted, and must not find effects we did not."""
import numpy as np
import pandas as pd
import pytest

from closecalls.rd import influence, joint, per_unit, fdr, government_day_weights, rd, scramble


def towns(seed, effect, n_gov=1500, sort_on_wealth=0.0):
    """Fake towns. Richer towns both vote yes more and grow faster, so passers beat failers even with no effect."""
    r = np.random.default_rng(seed)
    g = pd.DataFrame({"gov_id": np.arange(n_gov), "wealth": r.normal(size=n_gov)})
    k = r.poisson(3, n_gov) + 1
    d = g.loc[g.index.repeat(k)].reset_index(drop=True)
    d["date"] = r.integers(0, 40, len(d))
    d["margin"] = np.clip(5 * d.wealth + r.normal(0, 11, len(d)), -49, 49)
    d["trend"] = 0.02 * d.wealth + r.normal(0, 0.04, len(d))
    town_noise = r.normal(0, 0.03, n_gov)[d.gov_id]
    d["y"] = effect * (d.margin >= 0) + 0.02 * d.wealth + 0.5 * d.trend + town_noise + r.normal(0, 0.05, len(d))
    d["w"] = government_day_weights(d)
    return d


def test_recovers_a_planted_effect_that_a_naive_comparison_gets_wrong():
    ests, naive = [], []
    for s in range(12):
        d = towns(s, effect=0.02)
        ests.append(rd(d, "y", covs=["trend"])["est"])
        naive.append(d.y[d.margin >= 0].mean() - d.y[d.margin < 0].mean())
    assert abs(np.mean(ests) - 0.02) < 0.004
    assert np.mean(naive) > 0.035          # the naive gap is far too big, because wealth drives both


def test_false_positive_rate_is_close_to_nominal():
    p = np.array([rd(towns(100 + s, effect=0.0, n_gov=700), "y", covs=["trend"])["p"] for s in range(60)])
    assert (p < 0.05).mean() <= 0.15       # 5% expected; 60 draws allow for chance


def test_scramble_destroys_the_effect_but_keeps_distances():
    d = towns(7, effect=0.08)
    s = scramble(d)
    assert np.allclose(np.sort(d.margin.abs()), np.sort(s.margin.abs()))
    assert abs(rd(d, "y")["est"]) > 0.05
    assert abs(rd(s, "y")["est"]) < 0.03


def test_questions_on_one_day_share_one_vote():
    d = pd.DataFrame({"gov_id": [1, 1, 1, 2], "date": [5, 5, 6, 5]})
    assert government_day_weights(d).tolist() == [0.5, 0.5, 1.0, 1.0]


def test_refuses_tiny_samples():
    d = towns(1, 0.0).head(50)
    assert np.isnan(rd(d, "y")["est"])


def test_no_estimate_where_no_bandwidth_can_be_chosen(capsys):
    r = np.random.default_rng(0)
    few = pd.DataFrame(dict(margin=np.r_[-r.choice([1.0, 1.5, 2.0, 2.5], 22), r.choice([1.0, 1.5, 2.0, 2.5, 30.0], 22)], y=r.normal(size=44), gov_id=range(44), w=1.0))
    got = rd(few, "y")
    capsys.readouterr()
    assert np.isnan(got["est"]) and got["n_left"] == 22


def test_fdr_matches_hand_calculation():
    q = fdr(pd.Series([0.01, 0.04, 0.03, np.nan]))
    assert q[:3].round(4).tolist() == [0.03, 0.04, 0.04]
    assert np.isnan(q[3])


def _town_votes(rng, n=6000, towns=2500):
    m = rng.normal(2, 10, n)
    return pd.DataFrame(dict(margin=m, gov_id=rng.integers(0, towns, n), w=1.0))


def test_the_joint_test_is_honest_and_notices_a_jump():
    """Three facts that share noise. False alarms near 5%; a jump in one of them is found."""
    p, found = [], []
    for seed in range(150):
        rng = np.random.default_rng(seed)
        d = _town_votes(rng)
        common = rng.normal(size=len(d))
        for j in range(3):
            d[f"y{j}"] = 0.02 * d["margin"] + common + rng.normal(size=len(d))
        p.append(joint([influence(d, f"y{j}", 8) for j in range(3)])["p"])
        d["y0"] += 0.8 * (d["margin"] >= 0)
        found.append(joint([influence(d, f"y{j}", 8) for j in range(3)])["p"] < 0.05)
    assert 0.01 <= np.mean(np.array(p) < 0.05) <= 0.11 and np.mean(found) > 0.8


def test_influence_repeats_the_robust_estimate():
    d = _town_votes(np.random.default_rng(5))
    d["y"] = 0.3 * (d["margin"] >= 0) + 0.02 * d["margin"] + np.random.default_rng(6).normal(size=len(d))
    r = rd(d, "y", h=9.0, b=9.0)
    est, share = influence(d, "y", 9.0)
    assert np.isclose(est, (r["lo"] + r["hi"]) / 2, atol=1e-6) and np.isclose(np.sqrt((share ** 2).sum()), r["se"], rtol=0.02)


def test_per_unit_finds_what_one_dollar_does():
    """Losers win a second vote half of the time, so the dose is not simply the size of the measure."""
    rng = np.random.default_rng(8)
    d = _town_votes(rng, 20000, 20000)
    d["size"] = rng.uniform(0.2, 5, len(d))
    won, later = d["margin"] >= 0, rng.random(len(d)) < 0.5
    d["dose"] = d["size"] * (won | later)
    d["y"] = -0.6 * d["dose"] + 0.3 * d["size"] + 0.02 * d["margin"] + rng.normal(size=len(d))
    r = per_unit(d, "y", "size", 8, dose="dose")
    assert r["lo"] < -0.6 < r["hi"] and r["se"] < 0.1
    asked = per_unit(d, "y", "size", 8)
    assert asked["lo"] < -0.3 < asked["hi"]                       # per dollar asked, half of it would have come anyway
