"""What came after: test scores after school bonds, officers and crimes after votes on police money.

    python -m closecalls.extra.later             winners picked by a coin: tries the code, shows how small an effect can be seen
    python -m closecalls.extra.later --unblind   the real votes

Sections 3 and 4 of docs/extra_sources_plan.md. The study's votes and the fresh ones go in together. The two tables come from
test_scores.py and police.py, which were written without sight of any vote. Fixed here, before the real run, where the plan leaves room:

- A window counts if at least half of its years are on file (two of three for police, one of two before a vote on schools).
- Changes in officers and crimes are in percent of the average of before and after. So a police force that is founded or
  closed counts as 200 percent, not as infinity, and small towns do not outweigh the rest.
- A place with several police agencies gets the one with the most officers.
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from ..added import BONDS
from ..analysis import RESULTS, credibility, run_jobs, sample_new_money
from ..geo import ROOT
from ..rd import scramble
from .common import PRIVATE

TABLES = ROOT / "data" / "interim" / "extra_outcomes"
POLICE = r"\bpolic(?:e|ing)\b|\bsheriff|\blaw[ -]?enforcement"
PUBLISHED = {"score_1to4": 0.04, "score_5to8": 0.09}               # Biasi, Lafortune and Schönholzer (2024), same unit


def average(table: pd.DataFrame, value: str, gov_id: pd.Series, year: pd.Series, span, least: int) -> np.ndarray:
    """Mean of `value` over the years year+span[0] .. year+span[1], missing where fewer than `least` of them are on file."""
    wide = table.pivot(index="gov_id", columns="year", values=value)
    row, years = wide.index.get_indexer(gov_id), range(span[0], span[1] + 1)
    grid, got = wide.to_numpy(float), []
    for k in years:
        col = wide.columns.get_indexer(year + k)
        got.append(np.where((row >= 0) & (col >= 0), grid[np.maximum(row, 0), np.maximum(col, 0)], np.nan))
    got = np.array(got)
    n = np.isfinite(got).sum(axis=0)
    return np.where(n >= least, np.nansum(got, axis=0) / np.maximum(n, 1), np.nan)


def scores(v: pd.DataFrame) -> pd.DataFrame:
    """Test scores in the spread between districts. A school year is named by its autumn; the base is that of the vote and the one before."""
    t = pd.read_parquet(TABLES / "test_scores.parquet")
    t = t[t["score"].notna()]
    year = v["date"].dt.year - (v["date"].dt.month < 7)
    take = lambda span, least: average(t, "score", v["gov_id"], year, span, least)
    base = take((-1, 0), 1)
    return v.assign(score_1to4=take((1, 4), 2) - base, score_5to8=take((5, 8), 2) - base, score_before=take((-3, -2), 1) - base)


def percent(after: np.ndarray, before: np.ndarray) -> np.ndarray:
    middle = (after + before) / 2
    return np.where(middle > 0, 100 * (after - before) / np.where(middle > 0, middle, 1), np.nan)


def police(v: pd.DataFrame) -> pd.DataFrame:
    t = pd.read_parquet(TABLES / "police.parquet")
    size = t.groupby(["gov_id", "agency"])["officers"].mean().fillna(0).sort_values(ascending=False).reset_index().drop_duplicates("gov_id")
    t = t.merge(size[["gov_id", "agency"]], on=["gov_id", "agency"])
    staff, full = t[t["officers_reported"].astype(bool)], t[t["months_reported"].eq(12)]
    cols = {}
    for name, table, value in (("officers", staff, "officers"), ("violent", full, "violent"), ("property", full, "property")):
        after, before, early = (average(table, value, v["gov_id"], v["date"].dt.year, span, 2) for span in ((1, 3), (-3, -1), (-6, -4)))
        cols[f"{name}_after"], cols[f"{name}_early"] = percent(after, before), percent(early, before)
    return v.assign(**cols)


def groups(v: pd.DataFrame) -> dict:
    """The samples of the plan, all from lists that pass the fairness screen."""
    new, any_money = sample_new_money(v), v[v["usable"] & v["is_money"] & v["mechanism"].ne("budget") & ~v["lowers"]]
    school, bond = new["gov_type"].eq("school_district"), new["mechanism"].isin(BONDS)
    names_police = lambda d: d[d["gov_type"].isin(["municipality", "township", "county"]) & d["title"].fillna("").str.contains(POLICE, case=False, regex=True)]
    return {"school bonds": new[school & bond], "other new school taxes": new[school & ~bond],
            "new money for police": names_police(new), "new or renewed money for police": names_police(any_money)}


def estimates(v: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    g = groups(v)
    jobs, tests = [], []
    for who in ("school bonds", "other new school taxes"):
        d = scores(g[who])
        for y, what in (("score_1to4", "test scores, years 1 to 4"), ("score_5to8", "test scores, years 5 to 8"), ("score_before", "test scores, years 3 to 2 before (should be zero)")):
            jobs.append((d, dict(sample=who, what=what, published=PUBLISHED.get(y, np.nan) if who == "school bonds" else np.nan), dict(y=y)))
        heads = [("Test scores, years 1 to 4", "score_1to4", []), ("Test scores, years 5 to 8", "score_5to8", [])]
        tests.append(credibility(d, heads, {"score_1to4": "score_before", "score_5to8": "score_before"}).assign(sample=who))
    for who in ("new money for police", "new or renewed money for police"):
        d = police(g[who])
        for y in ("officers", "violent", "property"):
            what = {"officers": "full-time officers", "violent": "violent crimes", "property": "property crimes"}[y]
            jobs += [(d, dict(sample=who, what=f"{what}, years 1 to 3"), dict(y=f"{y}_after")), (d, dict(sample=who, what=f"{what}, years 6 to 4 before (should be zero)"), dict(y=f"{y}_early"))]
        if who == "new money for police":
            tests.append(credibility(d, [("Full-time officers, years 1 to 3", "officers_after", [])], {"officers_after": "officers_early"}).assign(sample=who))
    t = run_jobs(jobs)
    t["holds_published"] = np.where(t["published"].notna() & t["lo"].notna(), (t["lo"] <= t["published"]) & (t["published"] <= t["hi"]), None)
    return t, pd.concat(tests, ignore_index=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--unblind", action="store_true")
    a = ap.parse_args(argv)
    folder = RESULTS / "extra" / ("real" if a.unblind else "blind")
    folder.mkdir(parents=True, exist_ok=True)
    fresh = pd.read_parquet(PRIVATE / "fresh_real.parquet" if a.unblind else PRIVATE / "fresh_blind.parquet")
    study = pd.read_parquet(ROOT / "data" / "interim" / "wide.parquet")
    names = [c for c in study.columns if c in fresh.columns]
    v = pd.concat([study[names], fresh[names]], ignore_index=True)
    if not a.unblind:
        v = scramble(v)
        v["passed"] = v["margin"] >= 0
    t, tests = estimates(v)
    for name, d in (("later", t), ("later_tests", tests)):
        d.to_csv(folder / f"{name}.csv", index=False)
        print(f"\n== {name}\n{d.round(3).to_string(max_colwidth=60)}")


if __name__ == "__main__":
    main()
