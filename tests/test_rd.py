"""The estimator must recover effects we planted, and must not find effects we did not."""
import numpy as np
import pandas as pd
import pytest

from closecalls.rd import fdr, government_day_weights, rd, scramble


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


def test_fdr_matches_hand_calculation():
    q = fdr(pd.Series([0.01, 0.04, 0.03, np.nan]))
    assert q[:3].round(4).tolist() == [0.03, 0.04, 0.04]
    assert np.isnan(q[3])
