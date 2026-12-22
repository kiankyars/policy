import numpy as np
import pandas as pd

from closecalls.screen import screen


def votes(seed, lose_failures_before=None, n=3000):
    r = np.random.default_rng(seed)
    m = r.normal(4, 10, n)
    d = pd.DataFrame({"vote_id": np.arange(n), "gov_id": r.integers(0, 600, n), "source": "s", "mechanism": "bond",
                      "date": pd.to_datetime(dict(year=r.integers(1985, 2020, n), month=r.integers(1, 13, n), day=1)),
                      "margin": m, "passed": m > 0})
    if lose_failures_before:
        d = d[d.passed | (d.date.dt.year >= lose_failures_before)]
    return d.reset_index(drop=True)


def test_fair_records_are_kept_even_when_most_measures_pass():
    d, log = screen(votes(1))
    assert d.usable.mean() > 0.95


def test_years_that_record_only_winners_are_dropped_and_the_rest_kept():
    d, log = screen(votes(2, lose_failures_before=2000))
    y = d.date.dt.year
    assert not d.usable[y < 2000].any()
    assert d.usable[y >= 2000].mean() > 0.8
