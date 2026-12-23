"""Written AFTER the results were visible, and exploratory: does the recipe of a published study give its result on our votes?

    python -m closecalls.published_recipe

Biasi, Lafortune and Schoenholzer (2024) find home prices 4.2% higher five to eight years after a narrow yes to a school bond; we find no
gain. Their recipe differs from ours in four ways: all votes with one straight line in the margin (not close votes with a line on each
side); districts weighted by enrollment; only losers that pass no bond in the next ten years; prices in points of an index (1989 = 100),
not in percent. This changes one of them at a time. It is as near to their recipe as our data allow: our votes, our price index, and no
terms for a district's other questions.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .analysis import RESULTS, sample_new_money
from .geo import ROOT

STATES = "AZ CA CO CT DE FL GA ID IN IA LA MD MI MN MS NC NE NV NY ND OH OR PA RI TX VA WA WV WI".split()          # theirs, from the note to their Figure 1
BONDS = ["bond", "debt_exclusion"]
SPANS = {"three years before": "before", "years 1 to 4": "early", "years 5 to 8": "late"}


def wins_later(s: pd.DataFrame, v: pd.DataFrame, years: int = 10) -> pd.Series:
    """Does the same district pass a bond in the ten years after this vote?"""
    won = v[v["usable"] & v["gov_type"].eq("school_district") & v["mechanism"].isin(BONDS) & v["passed"].astype(bool)]
    days = won.groupby("gov_id")["date"].apply(lambda d: np.sort(d.to_numpy())).to_dict()
    span = np.timedelta64(int(365.25 * years), "D")
    return pd.Series([bool(((days[g] > d) & (days[g] <= d + span)).any()) if g in days else False for g, d in zip(s["gov_id"], s["date"].to_numpy())], index=s.index)


def jump(d: pd.DataFrame, y: str, free: bool, weight: str, window: float) -> tuple[float, float, int, int]:
    """Weighted least squares on a yes and the margin, less state-by-year averages; errors allow for repeated votes of one district."""
    d = d[d[y].notna() & d[weight].notna() & (d["margin"].abs() <= window)]
    x, w = d["margin"].to_numpy(float), d[weight].to_numpy(float)
    yes = (x >= 0).astype(float)
    cell = pd.factorize(d["state"] + d["year"].astype(str))[0]
    less = lambda a: a - (np.bincount(cell, w * a) / np.bincount(cell, w))[cell]
    X = np.column_stack([less(c) for c in ([yes, x, x * yes] if free else [yes, x])])
    out = less(d[y].to_numpy(float))
    bread = np.linalg.inv((X.T * w) @ X)
    b = bread @ (X.T * w) @ out
    score = pd.DataFrame(X * ((out - X @ b) * w)[:, None]).groupby(d["gov_id"].to_numpy()).sum().to_numpy()
    return b[0], float(np.sqrt((bread @ score.T @ score @ bread)[0, 0])), len(d), int((x < 0).sum())


def sample(v: pd.DataFrame) -> pd.DataFrame:
    s = sample_new_money(v)
    s = s[s["gov_type"].eq("school_district") & s["mechanism"].isin(BONDS) & s["year"].between(1990, 2017)].copy()
    s["wins_later"] = wins_later(s, v)
    pupils = pd.read_parquet(ROOT / "data" / "interim" / "outcomes" / "school_enrollment.parquet", columns=["gov_id", "year", "enrollment"])
    s = s.merge(pupils.dropna().drop_duplicates(["gov_id", "year"]), on=["gov_id", "year"], how="left")
    s["alike"] = 1 / s.groupby(["gov_id", "date"])["margin"].transform("size")
    s["by_pupils"] = s["alike"] * s["enrollment"]
    s["before"] = -100 * s["hv_-3"]
    s["early"], s["late"] = (100 * s[[f"hv_{k}" for k in years]].mean(axis=1, skipna=False) for years in ((1, 2, 3, 4), (5, 6, 7, 8)))
    # The federal index in points, 1995 = 100: few districts in our lists have an index that goes back to 1989.
    h = pd.read_parquet(ROOT / "data" / "interim" / "outcomes" / "hpi_area.parquet", columns=["gov_id", "year", "log_index", "coverage"])
    h = h[h["coverage"] >= 0.5].pivot_table(index="gov_id", columns="year", values="log_index")
    points = 100 * np.exp(h[h[1995].notna()].sub(h[1995].dropna(), axis=0)).stack()
    at = lambda k: points.reindex(pd.MultiIndex.from_arrays([s["gov_id"], s["year"] + k])).to_numpy()
    after95 = s["year"] >= 1996
    s["before_points"] = np.where(after95, at(-1) - at(-4), np.nan)
    s["early_points"], s["late_points"] = (np.where(after95, np.mean([at(k) for k in years], axis=0) - at(-1), np.nan) for years in ((1, 2, 3, 4), (5, 6, 7, 8)))
    return s


def main() -> None:
    v = pd.read_parquet(ROOT / "data" / "interim" / "wide.parquet")
    s = sample(v)
    lost, close = ~s["passed"].astype(bool), s["margin"].abs() < 5
    print(f"narrow losers (under 5 points) that pass a bond within ten years: {s[lost & close]['wins_later'].mean():.0%}; winners that pass another: {s[~lost & close]['wins_later'].mean():.0%}")
    never = s[~(lost & s["wins_later"])]
    theirs, ours = dict(free=False, weight="by_pupils", window=100), dict(free=True, weight="alike", window=10)
    steps = [("theirs, as near as our data allow", never[never["state"].isin(STATES)], theirs, ""),
             ("theirs, in all our states", never, theirs, ""),
             ("theirs, with prices in index points (1995 = 100)", never, theirs, "_points"),
             ("theirs, every vote counting alike", never, {**theirs, "weight": "alike"}, ""),
             ("theirs, with a line on each side", never, {**theirs, "free": True}, ""),
             ("theirs, with all losers", s, theirs, ""),
             ("ours (votes within 10 points), but only losers that pass no bond in ten years", never, ours, ""),
             ("ours (votes within 10 points), but weighted by enrollment", s, {**ours, "weight": "by_pupils"}, ""),
             ("ours (votes within 10 points)", s, ours, "")]
    rows = []
    for name, d, how, unit in steps:
        for when, y in SPANS.items():
            est, se, n, n_lost = jump(d, y + unit, **how)
            rows.append(dict(recipe=name, when=when, unit="index points" if unit else "percent", est=est, se=se, lo=est - 1.96 * se, hi=est + 1.96 * se, n=n, n_lost=n_lost))
    t = pd.DataFrame(rows)
    t.to_csv(RESULTS / "real" / "published_recipe.csv", index=False)
    print(t.round(2).to_string())


if __name__ == "__main__":
    main()
