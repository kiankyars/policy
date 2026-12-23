"""Timing and peer adjustment must be exact: an off-by-one here would invent or hide effects."""
import numpy as np
import pandas as pd

from closecalls import panel
from closecalls.panel import Budget, Series, drop_repeats

from conftest import needs_govs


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


@needs_govs
def test_change_starts_and_ends_in_the_right_month():
    s = world()
    raw = s.change(V.gov_id, V.date, -3, 4, relative=False)
    assert np.isclose(raw[0], 0.07) and np.isclose(raw[1], 0.07)       # October: the jump has not happened yet
    raw = s.change(V.gov_id, V.date, -3, 5, relative=False)
    assert np.isclose(raw[0], 0.18) and np.isclose(raw[1], 0.08)       # November: it has


@needs_govs
def test_peer_average_removes_the_common_trend_only():
    s = world()
    rel = s.change(V.gov_id, V.date, -3, 36)
    assert np.isclose(rel[0], 0.10 * 29 / 30) and np.isclose(rel[1], -0.10 / 30)
    assert np.isnan(rel[2])                                            # a place without data stays missing


@needs_govs
def test_before_the_vote_is_flat():
    s = world()
    assert np.allclose(s.change(V.gov_id, V.date, -3, -36)[:2], 0)


@needs_govs
def test_outside_the_data_is_missing_not_wrapped_around():
    s = world()
    late = pd.to_datetime(pd.Series(["2012-06-01"] * 3)); early = pd.to_datetime(pd.Series(["2000-01-15"] * 3))
    assert np.isnan(s.change(V.gov_id, late, -3, 36)).all()
    assert np.isnan(s.change(V.gov_id, early, -3, 12)).all()


@needs_govs
def test_window_change_on_yearly_levels():
    y = range(1990, 2011)
    df = pd.concat([pd.DataFrame({"gov_id": f"M25{i:05d}", "year": y, "u": [5.0 + (3 if i == 0 and t > 2005 else 0) for t in y]})
                    for i in range(20)])
    s = Series(df, "u", "year", monthly=False, log=False)
    got = s.window_change(V.gov_id, V.date, (-3, -1), (1, 3))
    assert np.isclose(got[0], 3 * 19 / 20) and np.isclose(got[1], -3 / 20) and np.isnan(got[2])


@needs_govs
def test_window_change_allows_one_missing_year_only_when_told():
    y = [t for t in range(1990, 2011) if t != 2006]
    df = pd.concat([pd.DataFrame({"gov_id": f"M25{i:05d}", "year": y, "u": 5.0}) for i in range(20)])
    s = Series(df, "u", "year", monthly=False, log=False)
    assert np.isnan(s.window_change(V.gov_id, V.date, (-3, -1), (1, 3))).all()
    assert np.allclose(s.window_change(V.gov_id, V.date, (-3, -1), (1, 3), need=2)[:2], 0)


@needs_govs
def test_budget_effect_is_a_percent_of_the_old_budget_net_of_the_state():
    # 20 towns spend 100 a year (in constant dollars) and raise 40 in tax; town 0 raises 10 more from 2006 on.
    rows = [dict(gov_id=f"M25{i:05d}", fy=t, cpi=100 + t - 1990, spend=100 * (100 + t - 1990) / 320,
                 tax=(40 + (10 if i == 0 and t > 2005 else 0)) * (100 + t - 1990) / 320)
            for i in range(20) for t in range(1990, 2012)]
    b = Budget(pd.DataFrame(rows), "fy", "spend", "cpi")
    ev = pd.Series([2005, 2005, 2005])
    got = b.effect("tax", V.gov_id, ev, (1, 3), winsor_pct=0)
    assert np.isclose(got[0], 10 * 19 / 20) and np.isclose(got[1], -10 / 20) and np.isnan(got[2])
    assert np.allclose(b.effect("tax", V.gov_id, ev, (-1, -1), winsor_pct=0)[:2], 0)     # nothing before the vote
    assert np.isclose(b.effect("tax", V.gov_id, ev, (1, 1), winsor_pct=0)[0], 9.5)       # and from the first year after


def test_window_table_matches_a_plain_loop():
    from closecalls.panel import window_table
    r = np.random.default_rng(0)
    x = np.where(r.random((6, 15)) < 0.25, np.nan, r.normal(size=(6, 15)))
    for lo, hi, need in [(-3, -1, 2), (1, 3, 1), (0, 0, 1), (2, 5, 4)]:
        got = window_table(x, lo, hi, need)
        for i in range(6):
            for e in range(15):
                w = [x[i, e + k] for k in range(lo, hi + 1) if 0 <= e + k < 15 and np.isfinite(x[i, e + k])]
                want = np.mean(w) if len(w) >= need else np.nan
                assert np.isclose(got[i, e], want, equal_nan=True)


def test_the_same_vote_in_two_lists_is_counted_once():
    row = lambda i, src, yes, no, day="2012-11-06", gov="S1", **k: dict(
        vote_id=i, source=src, gov_id=gov, date=pd.Timestamp(day), yes=yes, no=no, yes_share=100 * yes / (yes + no), is_money=True, title="",
        new_or_renewal="unknown", purpose="unknown", **k)
    v = pd.DataFrame([
        row("a", "oh_sos", 510, 490), row("b", "oh_osba", 500, 485),                                  # one vote, typed on election night
        row("c", "oh_sos", 600, 400, gov="S2"), row("d", "oh_sos", 590, 410, gov="S2"),               # two questions on one ballot ...
        row("e", "oh_osba", 601, 400, gov="S2"), row("f", "oh_osba", 588, 411, gov="S2"),             # ... and their copies
        row("g", "oh_osba", 700, 300, gov="S3"), row("h", "oh_osba", 700, 300, "2013-05-07", gov="S3"),   # one list, two elections
        row("i", "landvote", 510, 490, "2012-11-20", gov="S1"),                                       # same counts, mistyped date
        row("j", "wa_sos", 510, 490, gov="S9")])
    assert drop_repeats(v)["vote_id"].tolist() == ["a", "c", "d", "g", "h", "j"]


def _votes(rows):
    base = dict(is_money=True, title="Levy", new_or_renewal="unknown", purpose="unknown", threshold=50.0, mechanism="property_tax")
    v = pd.DataFrame([{**base, **r} for r in rows])
    v["date"] = pd.to_datetime(v["date"])
    v["yes_share"] = 100 * v["yes"] / (v["yes"] + v["no"])
    return v


def test_a_copy_lends_its_label_to_the_one_that_stays():
    v = _votes([dict(vote_id="a", source="oh_counties", gov_id="M39", date="2015-11-03", yes=600, no=500),
                dict(vote_id="b", source="oh_osba", gov_id="M39", date="2015-11-03", yes=590, no=495, new_or_renewal="renewal", purpose="schools")])
    left = drop_repeats(v)
    assert left["vote_id"].tolist() == ["a"] and left["new_or_renewal"].tolist() == ["renewal"] and left["purpose"].tolist() == ["schools"]


def test_a_list_without_defeats_does_not_take_wins_from_a_sound_one():
    v = _votes([dict(vote_id="a", source="ma_dls", gov_id="M25", date="2004-05-03", yes=600, no=500),
                dict(vote_id="b", source="landvote", gov_id="M25", date="2004-05-03", yes=600, no=500)])
    assert drop_repeats(v)["vote_id"].tolist() == ["a"]                                            # both sound: the state's list stays
    assert drop_repeats(v, sound=pd.Series([False, True]))["vote_id"].tolist() == ["b"]           # the state's list lacks defeats
    assert drop_repeats(v, sound=pd.Series([False, False]))["vote_id"].tolist() == ["a"]


@needs_govs
def test_neighbors_are_the_countys_other_places_of_that_kind(monkeypatch):
    """Eight cities in two counties grow at known rates; a ninth place of another kind in the first county must not count."""
    ids = [f"M39{i:05d}" for i in range(8)] + ["S3900099"]
    county = {g: "39-001" if i < 4 or i == 8 else "39-003" for i, g in enumerate(ids)}
    monkeypatch.setattr(panel, "county_of", lambda s: s.map(county))
    rate = np.arange(1, 10) / 100
    d = pd.DataFrame([dict(gov_id=g, year=2000 + t, x=r * t) for g, r in zip(ids, rate) for t in range(6)])
    s = Series(d, "x", "year", monthly=False, log=False)
    got = s.nearby(pd.Series([ids[0], ids[5], "S3900099"]), pd.Series([2001, 2002, 2001]), -1, 2)
    mean = rate[:8].mean()
    assert np.isclose(got[0], 3 * (rate[1:4].mean() - mean)) and np.isclose(got[1], 3 * (rate[[4, 6, 7]].mean() - mean)) and np.isnan(got[2])
