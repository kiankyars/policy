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
    return match_att(d[d.passed], d[~d.passed], "y", ["size", "trend"], ["state", "year"], extra=("pre",))[0]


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
    assert match_att(d[d.passed], d[~d.passed], "y", ["size"], ["state", "year"])[0]["n_matched"] == 0


def test_error_bars_allow_for_towns_that_serve_as_twins_many_times():
    """400 yes-towns share 60 possible twins. Counting only the noise of the yes-towns would raise far too many false alarms."""
    z = []
    for seed in range(200):
        r = np.random.default_rng(seed)
        d = pd.DataFrame({"gov_id": [f"g{i}" for i in range(460)], "state": "MA", "year": 2005, "size": r.uniform(-1, 1, 460),
                          "w": 1.0, "passed": np.arange(460) < 400, "y": r.normal(size=460)})
        m, score = match_att(d[d.passed], d[~d.passed], "y", ["size"], ["state", "year"])
        z.append(m["est"] / m["se"])
    assert np.mean(np.abs(z) > 1.96) < 0.12 and 0.8 < np.std(z) < 1.25
    assert m["n_twins"] <= 60 and np.isclose(score.sum(), 0, atol=1e-9)


def test_error_bars_that_let_a_county_move_together():
    """Counties boom together and choose together. Then errors by town are far too small, and errors by county are about right."""
    found, by_town, by_county = [], [], []
    for seed in range(60):
        r = np.random.default_rng(seed)
        county = np.repeat(np.arange(100), 12)
        d = pd.DataFrame({"gov_id": [f"g{i}" for i in range(1200)], "county": county, "state": "MA", "size": r.normal(size=1200), "w": 1.0})
        d["passed"] = (r.random(100) < 0.4)[county] ^ (r.random(1200) < 0.1)
        d["y"] = r.normal(0, 0.03, 100)[county] + r.normal(0, 0.03, 1200)
        m = match_att(d[d.passed], d[~d.passed], "y", ["size"], ["state"], area="county")[0]
        found.append(m["est"]), by_town.append(m["se"]), by_county.append(m["se_area"])
    assert np.mean(by_town) < 0.6 * np.std(found) and 0.8 < np.mean(by_county) / np.std(found) < 1.25
    m = match_att(d[d.passed], d[~d.passed], "y", ["size"], ["state"], area="gov_id")[0]
    assert abs(m["se"] - m["se_area"]) < 1e-12
