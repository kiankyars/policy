"""Timing and peer adjustment must be exact: an off-by-one here would invent or hide effects."""
import numpy as np
import pandas as pd

from closecalls.panel import Series


def world(monthly=True):
    # 30 places in one state growing 1% a month; place 0 also jumps 10% in the 5th month after its vote (June 2005).
    t = pd.date_range("2000-01-01", "2012-12-01", freq="MS")
    rows = []
    for i in range(30):
        lv = 100 * np.exp(0.01 * np.arange(len(t)))
        if i == 0:
            lv = lv * np.where(t >= "2005-11-01", np.exp(0.10), 1.0)
        rows.append(pd.DataFrame({"gov_id": f"M25{i:05d}", "month": t, "v": lv}))
    return Series(pd.concat(rows), "v", "month", monthly=True, log=True)


V = pd.DataFrame({"gov_id": ["M2500000", "M2500001", "M2599999"], "date": pd.to_datetime(["2005-06-14"] * 3)})


def test_change_starts_and_ends_in_the_right_month():
    s = world()
    raw = s.change(V.gov_id, V.date, -3, 4, relative=False)
    assert np.isclose(raw[0], 0.07) and np.isclose(raw[1], 0.07)       # October: the jump has not happened yet
    raw = s.change(V.gov_id, V.date, -3, 5, relative=False)
    assert np.isclose(raw[0], 0.18) and np.isclose(raw[1], 0.08)       # November: it has


def test_peer_average_removes_the_common_trend_only():
    s = world()
    rel = s.change(V.gov_id, V.date, -3, 36)
    assert np.isclose(rel[0], 0.10 * 29 / 30) and np.isclose(rel[1], -0.10 / 30)
    assert np.isnan(rel[2])                                            # a place without data stays missing


def test_before_the_vote_is_flat():
    s = world()
    assert np.allclose(s.change(V.gov_id, V.date, -3, -36)[:2], 0)


def test_outside_the_data_is_missing_not_wrapped_around():
    s = world()
    late = pd.to_datetime(pd.Series(["2012-06-01"] * 3)); early = pd.to_datetime(pd.Series(["2000-01-15"] * 3))
    assert np.isnan(s.change(V.gov_id, late, -3, 36)).all()
    assert np.isnan(s.change(V.gov_id, early, -3, 12)).all()


def test_window_change_on_yearly_levels():
    y = range(1990, 2011)
    df = pd.concat([pd.DataFrame({"gov_id": f"M25{i:05d}", "year": y, "u": [5.0 + (3 if i == 0 and t > 2005 else 0) for t in y]})
                    for i in range(20)])
    s = Series(df, "u", "year", monthly=False, log=False)
    got = s.window_change(V.gov_id, V.date, (-3, -1), (1, 3))
    assert np.isclose(got[0], 3 * 19 / 20) and np.isclose(got[1], -3 / 20) and np.isnan(got[2])
