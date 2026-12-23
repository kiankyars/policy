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
    assert twins["lo"] > TRUE + 0.03 and twins["gap"] > 2 * twins["gap_se"]
    nothing = row("twins who never voted, basic matching: narrow no-towns (right answer: about zero)")
    assert nothing["lo"] > 0 and abs(nothing["est"] - (ASKERS - HEAD_START * 2.5)) < 0.012       # the method "finds" an effect where no tax was passed
    assert nothing["lo_early"] < 0 < nothing["hi_early"]          # and its own test before the vote does not warn
