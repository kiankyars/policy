"""The study's five tests, with one of them judged by trials.

One of the five asks whether the same kind of places stand on both sides of the line. It looks at some fifteen facts at once, and in small samples it
cries wolf: with winners drawn by lot, 500 votes failed it (p below 0.01) in 30 of 100 trials, 1,000 votes in 15 and 2,000 votes in 7. The study's
rules say that a verdict that hangs on this test alone is compared with scrambled votes before it is worded. Here that is part of the test. Wherever
it gives p below 0.05, the winners among the same votes are drawn by lot 500 times, and p is the share of the draws with a result as extreme. If 15 of
the first 100 draws are as extreme, p is far above 0.05 and the drawing stops there.
"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from ..analysis import BALANCE, HEADLINES, _joint_job, credibility, same_towns_job, sample_new_money
from ..rd import scramble

TRAITS = "same kind of places on both sides"
FIRST, DRAWS, WORKERS = 100, 500, 3


def _draw(a) -> list[float]:
    s, seeds = a
    return [_joint_job(same_towns_job(scramble(s, seed=k), {}))["p"] for k in seeds]


def by_lot(s: pd.DataFrame, p: float, draws: int = DRAWS) -> float:
    """The share of draws in which the test comes out at least as extreme as `p`."""
    s = s.assign(log_votes=np.log(s["votes_cast"].astype(float)))
    s = s[[c for c in ("gov_id", "date", "margin", "log_votes", *BALANCE) if c in s]]
    found = np.empty(0)
    with ProcessPoolExecutor(WORKERS) as ex:
        for start, end in ((0, min(FIRST, draws)), (min(FIRST, draws), draws)):
            if start < end and (found <= p).sum() < 0.15 * FIRST:
                found = np.concatenate([found, *ex.map(_draw, [(s, range(start + i, end, WORKERS)) for i in range(WORKERS)])])
    return (1 + int((found <= p).sum())) / (1 + len(found))


def settle(t: pd.DataFrame, samples: dict[str, pd.DataFrame], by: str = "headline") -> pd.DataFrame:
    """`t` with the alarms of the one test judged by draws. `samples` holds the votes behind each headline number."""
    t = t.assign(p_plain=t["p"])
    for i in t.index[t["check"].eq(TRAITS) & (t["p"] < 0.05)]:
        p = by_lot(samples[t.at[i, by]], t.at[i, "p"])
        t.loc[i, ["p", "verdict"]] = p, "fails" if p < 0.01 else "warning" if p < 0.05 else "passes"
    return t


def five_tests(v: pd.DataFrame, headlines=None, before=None) -> pd.DataFrame:
    s = sample_new_money(v)
    return settle(credibility(v, headlines, before), {name: s[s[y].notna()] for name, y, _ in headlines or HEADLINES})
