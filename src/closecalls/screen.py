"""Was the coin fair? Screen each vote source before it may be used.

Some officials record a measure only when it passes. Near the line that leaves too few failures, and comparing
the many recorded winners with the few recorded losers is no longer a coin toss. The screen looks at vote counts
only, never at outcomes, so it cannot favour any result.

A cell is one source and one mechanism. Its years are cut into blocks. A block is dropped when its close votes
(within 3 points) pass so often, or so rarely, that an even coin would do it less than once in 1,000 tries, or when it
holds enough close votes to judge and fewer than one in ten failed. What is left must then pass a density
test at the line, which allows for a sloping distribution.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from scipy.stats import binomtest

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    from rddensity import rddensity

BLOCK_YEARS = 5
NEAR = 3.0
ALPHA_BLOCK = 1e-3
ALPHA_CELL = 0.01


def density_p(margin: pd.Series) -> float:
    x = margin[margin.abs() < 40].to_numpy(float)
    if min((x < 0).sum(), (x >= 0).sum()) < 30:
        return np.nan
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            return float(rddensity(x).test["p_jk"])
        except Exception:
            return np.nan


def one_per_day(df: pd.DataFrame) -> pd.DataFrame:
    """Questions on one ballot rise and fall together, so count each government-day once: its closest question."""
    return df.assign(_a=df["margin"].abs()).sort_values(["_a", "vote_id"]).drop_duplicates(["gov_id", "date"]).drop(columns="_a")


def screen(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (df with a boolean `usable` column, one row of evidence per cell and block)."""
    df = df.copy()
    df["usable"] = False
    year = pd.to_datetime(df["date"]).dt.year
    df["_block"] = year // BLOCK_YEARS * BLOCK_YEARS
    log = []
    for (src, mech), cell in df.groupby(["source", "mechanism"]):
        keep = []
        for blk, g in cell.groupby("_block"):
            near = one_per_day(g[g["margin"].abs() <= NEAR])
            n, k = len(near), int(near["passed"].sum())
            p = binomtest(k, n).pvalue if n else np.nan
            bad = n > 0 and (p < ALPHA_BLOCK or (n >= 12 and (k / n > 0.9 or k / n < 0.1)))
            log.append(dict(source=src, mechanism=mech, block=int(blk), measures=len(g), close_days=n, close_passed=k, p=p,
                            verdict="dropped: close votes do not split like a coin" if bad else "kept"))
            if not bad:
                keep.append(blk)
        kept = cell[cell["_block"].isin(keep)]
        p = density_p(one_per_day(kept)["margin"]) if len(kept) else np.nan
        ok = not (p < ALPHA_CELL)
        log.append(dict(source=src, mechanism=mech, block=-1, measures=len(kept),
                        close_days=int((one_per_day(kept)["margin"].abs() <= NEAR).sum()) if len(kept) else 0,
                        close_passed=int(one_per_day(kept).query("abs(margin) <= @NEAR")["passed"].sum()) if len(kept) else 0,
                        p=p, verdict="cell kept" if ok else "cell dropped: density jumps at the line"))
        if ok:
            df.loc[kept.index, "usable"] = True
    return df.drop(columns="_block"), pd.DataFrame(log)
