"""Was the coin fair? Screen each vote source before it may be used.

Some officials record a measure only when it passes. Near the line that leaves too few failures, and comparing the many
recorded winners with the few recorded losers is no longer a coin toss. The screen looks at vote counts only, never at
outcomes, so it cannot favor any result.

1. Lists that outside evidence shows to be missing defeats are set aside whole (INCOMPLETE).
2. A cell is one source, one mechanism, school districts or other governments, new measures or renewals. Its years are cut
   into blocks of five. A block is dropped when its close votes split in a way that chance would produce less than once in
   1,000 tries, or when its failures are so much rarer than in the cell's other years that chance would do that less than
   once in 1,000 tries. Popular measures win a little more than half of the close votes even on a perfect record, because
   votes thin out across the line, so the expected split comes from a smooth curve fitted to the cell.
3. What is left of each cell must pass a density test at the line, which allows for a sloping distribution.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from scipy.stats import binomtest, norm

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    from rddensity import rddensity

BLOCK_YEARS = 5
NEAR = 3.0
ALPHA_BLOCK = 1e-3
ALPHA_CELL = 0.01
RARE = 1 / 3                # a block with less than a third of the usual share of failures looks cut
SAME_LIST = {"ma_sos_overrides": "ma_dls"}                       # two halves of one record


def state_election_day(date: pd.Series) -> pd.Series:
    """The Tuesday after the first Monday in November of even years."""
    return date.dt.month.eq(11) & (date.dt.year % 2).eq(0) & date.dt.weekday.eq(1) & date.dt.day.between(2, 8)


# Lists shown to be missing defeats, with the evidence. Each function marks the rows to set aside.
INCOMPLETE = {
    "Massachusetts revenue department, votes held on other days than state elections": (
        lambda d: d["source"].eq("ma_dls") & ~(state_election_day(d["date"]) & ~d["date"].dt.year.isin([2016, 2020])),
        "On state election days, where the state's own results site is complete, the department's list has 131 of 150 wins but "
        "only 56 of 131 defeats. Nothing completes it for town elections."),
    "Texas Bond Review Board, cities and counties before September 2002": (
        lambda d: d["source"].eq("tx_brb") & d["gov_type"].ne("school_district") & (d["date"] < "2002-09-01"),
        "Two failures in the first hundred bonds, against about one in five afterwards."),
    "LandVote, Missouri": (
        lambda d: d["source"].eq("landvote") & d["state"].eq("MO"),
        "All 25 measures on file passed, eight of them by less than five points; elsewhere LandVote has one defeat in four."),
}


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


def density_jump(margin: pd.Series) -> dict:
    """How many more narrow wins than narrow losses there are at the line, as a log ratio, with its standard error and the test's p-value."""
    x = margin[margin.abs() < 40].dropna().to_numpy(float)
    out = dict(est=np.nan, se=np.nan, p=np.nan, n=len(x), eff_left=int(((x < 0) & (x > -1)).sum()), eff_right=int(((x >= 0) & (x < 1)).sum()))
    if min((x < 0).sum(), (x >= 0).sum()) < 30:
        return out
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            r = rddensity(x)
        except Exception:
            return out
    out.update(est=float(np.log(r.hat["right"] / r.hat["left"])), p=float(r.test["p_jk"]),
               se=float(np.hypot(r.sd_jk["right"] / r.hat["right"], r.sd_jk["left"] / r.hat["left"])))
    return out


def one_per_day(df: pd.DataFrame) -> pd.DataFrame:
    """Questions on one ballot rise and fall together, so count each government-day once: its closest question."""
    return df.assign(_a=df["margin"].abs()).sort_values(["_a", "vote_id"]).drop_duplicates(["gov_id", "date"]).drop(columns="_a")


def expected_split(margin: pd.Series, near: float = NEAR) -> float:
    """The share of close votes that would pass if margins followed a smooth curve with the middle and spread seen here."""
    m = margin[margin.abs() < 35]
    if len(m) < 50:
        return 0.5
    mid, sd = m.median(), (m.quantile(0.84) - m.quantile(0.16)) / 2
    below, line, above = norm.cdf([-near, 0, near], mid, sd)
    return float(np.clip((above - line) / (above - below), 0.35, 0.65))


def screen(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (df with two boolean columns, one row of evidence per cell and block).

    usable       fit for the main sample
    set_aside    passes every test on its counts but comes from a list known to be missing defeats
    """
    df = df.copy()
    date = pd.to_datetime(df["date"])
    df["date"] = date
    cut = pd.Series(False, index=df.index)
    log = []
    for name, (which, why) in INCOMPLETE.items():
        hit = which(df)
        cut |= hit
        near = one_per_day(df[hit & (df["margin"].abs() <= NEAR)])
        log.append(dict(source=name, mechanism="", governments="", kind="", block=-1, measures=int(hit.sum()), close_days=len(near),
                        close_passed=int(near["passed"].sum()), expected=np.nan, p=np.nan, verdict="set aside: " + why))
    passed = pd.Series(False, index=df.index)
    cells = dict(_src=df["source"].replace(SAME_LIST), _who=np.where(df["gov_type"].eq("school_district"), "school districts", "others"),
                 _kind=np.where(df["new_or_renewal"].eq("renewal"), "renewals", "new or unknown"), _block=date.dt.year // BLOCK_YEARS * BLOCK_YEARS)
    df = df.assign(**cells)
    for part in (~cut, cut):
        for (src, mech, who, kind), cell in df[part].groupby(["_src", "mechanism", "_who", "_kind"]):
            tag, keep = dict(source=src, mechanism=mech, governments=who, kind=kind), []
            split = expected_split(one_per_day(cell)["margin"])
            for blk, g in cell.groupby("_block"):
                near = one_per_day(g[g["margin"].abs() <= NEAR])
                n, k = len(near), int(near["passed"].sum())
                p = binomtest(k, n, split).pvalue if n else np.nan
                rest = cell[cell["_block"] != blk]
                usual = 1 - rest["passed"].mean() if len(rest) >= 50 else np.nan
                failed = int((~g["passed"]).sum())
                rare = failed / len(g) < RARE * usual and binomtest(failed, len(g), usual, alternative="less").pvalue < ALPHA_BLOCK
                verdict = "dropped: close votes split too unevenly" if p < ALPHA_BLOCK else "dropped: failures far too rare" if rare else "kept"
                log.append(dict(**tag, block=int(blk), measures=len(g), close_days=n, close_passed=k, expected=round(split, 3), p=p, verdict=verdict))
                if verdict == "kept":
                    keep.append(blk)
            kept = cell[cell["_block"].isin(keep)]
            if not len(kept):
                continue
            days = one_per_day(kept)
            p = density_p(days["margin"])
            ok = not p < ALPHA_CELL
            near = days[days["margin"].abs() <= NEAR]
            log.append(dict(**tag, block=-1, measures=len(kept), close_days=len(near), close_passed=int(near["passed"].sum()), expected=round(split, 3),
                            p=p, verdict="cell kept" if ok else "cell dropped: density jumps at the line"))
            if ok:
                passed[kept.index] = True
    return df.drop(columns=list(cells)).assign(usable=passed & ~cut, set_aside=passed & cut), pd.DataFrame(log)
