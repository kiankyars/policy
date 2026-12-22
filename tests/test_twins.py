"""Matching must work when similarity is all that matters, and must fail in the way theory says when it is not."""
import numpy as np
import pandas as pd

from closecalls.twins import match_att, naive_gap


def towns(seed, effect, hidden):
    r = np.random.default_rng(seed)
    n = 4000
    d = pd.DataFrame({"gov_id": [f"g{i}" for i in range(n)], "state": r.choice(["MA", "WA"], n), "year": r.integers(2003, 2007, n),
                      "size": r.normal(size=n), "trend": r.normal(size=n), "w": 1.0})
    optimism = r.normal(size=n)                                        # nobody records this
    d["passed"] = 0.8 * d["size"] + hidden * optimism + r.normal(size=n) > 0
    d["y"] = effect * d.passed + 0.03 * d["size"] + 0.02 * d.trend + 0.03 * hidden * optimism + r.normal(0, 0.05, n)
    d["pre"] = 0.0 * d["size"] + r.normal(0, 0.05, n)
    return d


def run(d):
    return match_att(d[d.passed], d[~d.passed], "y", ["size", "trend"], ["state", "year"], extra=("pre",), n_boot=100)


def test_recovers_the_effect_when_differences_are_visible():
    d = towns(1, 0.02, hidden=0.0)
    m = run(d)
    assert abs(m["est"] - 0.02) < 0.006
    assert naive_gap(d, "y", ["state", "year"])["est"] > 0.04
    assert abs(m["est_pre"]) < 0.01 and m["n_matched"] > 1500


def test_is_fooled_by_what_nobody_recorded_and_its_own_check_does_not_notice():
    m = run(towns(2, 0.0, hidden=1.0))
    assert m["lo"] > 0.01                                              # finds an effect that is not there
    assert m["lo_pre"] < 0 < m["hi_pre"]                               # and passes the pre-vote test


def test_a_town_is_never_its_own_twin():
    d = towns(3, 0.0, hidden=0.0).head(200)
    d["gov_id"] = "same"
    assert match_att(d[d.passed], d[~d.passed], "y", ["size"], ["state", "year"])["n_matched"] == 0
