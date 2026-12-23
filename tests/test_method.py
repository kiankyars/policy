"""The look-alike test on made-up towns, where yes-towns were always going to grow faster and the true effect is known."""
import numpy as np
import pandas as pd

from closecalls import method_test

TRUE, HEAD_START, ASKERS = 0.05, 0.004, 0.03      # effect of a yes; extra growth per point of support; extra growth of towns that ask at all


def towns(r, n, asked):
    support = r.normal(0, 10, n)                                  # hidden from anyone without the vote counts
    d = pd.DataFrame({"gov_id": [f"{'M' if asked else 'N'}{i:05d}" for i in range(n)], "state": "CA", "gov_type": "municipality",
                      "date": pd.to_datetime([f"{y}-06-01" for y in r.integers(2004, 2012, n)]),
                      **{c: r.normal(size=n) for c in (*method_test.RICH, "hv_trend", "pop_trend", "hv_early", "pop_early")}})
    d["hv_3"] = r.normal(0, 0.04, n) + 0.01 * d["t_log_pop"] + 0.02 * d["hv_trend"]
    d["pop_y5"] = np.nan
    if asked:
        d["margin"], d["passed"] = support, support > 0
        d["hv_3"] += ASKERS + HEAD_START * support + TRUE * d["passed"]
    return d


def test_the_look_alike_method_shows_its_bias_and_close_votes_do_not():
    r = np.random.default_rng(1)
    v = towns(r, 3000, True).assign(vote_id=lambda d: d.index.astype(str), usable=True, set_aside=False, is_money=True, mechanism="bond", new_or_renewal="new", lowers=False)
    t = method_test.compare(v, towns(r, 6000, False), "hv_3")
    row = lambda what: t[t["what"].eq(what) & t["towns"].str.startswith("places")].iloc[0]
    close = row("close votes, on the votes that basic matching can use")
    assert close["lo"] < TRUE < close["hi"]
    naive = row("naive: yes against no")
    assert naive["lo"] > TRUE + 0.03                              # support itself goes with growth
    twins = row("twins who voted no, basic matching")
    assert twins["lo"] > TRUE + 0.03 and twins["gap_lo"] > 0 and twins["verdict"].startswith("biased")
    nothing = row("twins who had not asked, basic matching: narrow no-towns (right answer: `expected`, what their other wins bring)")
    assert nothing["dose"] == nothing["expected"] == 0            # each town votes once here, so a loser gets nothing
    assert nothing["lo"] > 0 and abs(nothing["est"] - (ASKERS - HEAD_START * 2.5)) < 0.012       # the method "finds" an effect where no tax was passed
    assert nothing["lo_early"] < 0 < nothing["hi_early"]          # and its own test before the vote does not warn


def test_a_loser_that_wins_something_else_got_money():
    d = pd.DataFrame({"gov_id": ["a", "a", "a", "b"], "date": pd.to_datetime(["2000-05-01", "1996-05-01", "2004-05-01", "2000-05-01"])})
    wins = pd.DataFrame({"gov_id": ["a", "a"], "date": pd.to_datetime(["2000-05-01", "2002-11-05"])})
    assert method_test.got_money(d, wins, 1096).tolist() == [1, 0, 0, 0]
    assert method_test.got_money(d, wins, 5000).tolist() == [1, 1, 0, 0]


def test_the_words_follow_from_the_two_intervals():
    def words(gap, early, fair=None, what="twins who voted no, basic matching"):
        r = dict(what=what, y="hv_3", gap=sum(gap) / 2, gap_lo=gap[0], gap_hi=gap[1], lo_early=early[0], hi_early=early[1])
        if fair:
            r |= dict(fair_gap=sum(fair) / 2, fair_gap_lo=fair[0], fair_gap_hi=fair[1])
        return method_test.verdict(r)
    calm, drifting = (-0.002, 0.002), (0.001, 0.005)
    assert words((-0.008, 0.010), calm) == "agrees with the close votes"
    assert words((-0.005, 0.020), calm) == "too imprecise to tell"
    assert words((0.010, 0.030), drifting) == "biased, and its own check gave it away"
    assert words((0.010, 0.030), calm) == "biased, and its own check did not notice"
    assert words((0.001, 0.007), (-0.004, 0.004)) == "biased, and its own check was too weak to tell"
    # twins who had not asked are held against both gaps
    asked = "twins who had not asked, basic matching: yes-towns"
    assert words((0.010, 0.030), calm, (-0.004, 0.020), asked) == "too imprecise to tell"
    assert words((0.010, 0.030), calm, (0.002, 0.024), asked) == "biased, and its own check did not notice"
