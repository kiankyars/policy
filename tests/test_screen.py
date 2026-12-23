import numpy as np
import pandas as pd

from closecalls.screen import INCOMPLETE, screen


def votes(seed, lose_failures_before=None, n=3000, middle=4, source="s", gov_type="school_district", state="OH"):
    r = np.random.default_rng(seed)
    m = r.normal(middle, 10, n)
    d = pd.DataFrame({"vote_id": np.arange(n), "gov_id": r.integers(0, 600, n), "source": source, "mechanism": "bond", "gov_type": gov_type,
                      "state": state,
                      "new_or_renewal": "new", "date": pd.to_datetime(dict(year=r.integers(1985, 2020, n), month=r.integers(1, 13, n), day=1)),
                      "margin": m, "passed": m > 0})
    if lose_failures_before:
        d = d[d.passed | (d.date.dt.year >= lose_failures_before)]
    return d.reset_index(drop=True)


def test_fair_records_are_kept_even_when_most_measures_pass():
    for middle in (4, 12):
        d, log = screen(votes(1, middle=middle))
        assert d.usable.mean() > 0.95


def test_years_that_record_only_winners_are_dropped_and_the_rest_kept():
    d, log = screen(votes(2, lose_failures_before=2000))
    y = d.date.dt.year
    assert not d.usable[y < 2000].any()
    assert d.usable[y >= 2000].mean() > 0.8


def test_missing_failures_are_caught_even_with_few_close_votes():
    d = votes(3, middle=8)
    y = d.date.dt.year
    d = d[(y >= 1990) | (d.passed & (d.margin > 6))]            # early years list only comfortable wins
    out, log = screen(d.reset_index(drop=True))
    assert not out.usable[out.date.dt.year < 1990].any()


def test_lists_known_to_be_missing_defeats_are_set_aside():
    d, log = screen(votes(4, source="ma_dls", gov_type="municipality"))
    assert not d.usable.any() and d.set_aside.mean() > 0.95
    assert log.verdict.str.startswith("set aside").sum() == len(INCOMPLETE)


def test_only_the_missouri_part_of_landvote_is_set_aside():
    d, log = screen(pd.concat([votes(5, source="landvote", gov_type="municipality", state="MO", n=200),
                               votes(6, source="landvote", gov_type="municipality", state="NJ")], ignore_index=True))
    assert not d.usable[d.state == "MO"].any()
    assert d.usable[d.state == "NJ"].mean() > 0.95
