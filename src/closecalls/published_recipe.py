"""Written AFTER the results were visible, and exploratory: does the method of a published study give its result on our votes?

    python -m closecalls.published_recipe

Biasi, Lafortune and Schoenholzer (2024) find home prices 4.2% higher five to eight years after a narrow yes to a school bond; we find no
gain. Two tests, both on our votes and our price index:

parts   Four parts of their method, changed one at a time: all votes with one straight line in the margin (not close votes with a line on
        each side); districts weighted by enrollment; only losers that pass no bond in the next ten years; prices in points of an index,
        not in percent. This leaves out the terms that their equation has for every other bond vote of the same district.
full    Their equation (3) with those terms. A reviewer found that they were missing and wrote the first version of `full`; a second
        program of the reviewer, with other algebra, gives the same numbers.

In `full`, each district and year has one bond: the largest, or the closest to the line where an amount is missing. For each year c it takes
the districts that pass a bond in c, and those that vote on one in c, do not pass it and pass none in the ten years after. It follows
them from c-5 to c+10, with prices up to 2021. For every k from -15 to 15 except 0 the equation asks: k years before, did the district pass
a bond, did it vote on one, and by what margin? It has effects of district by c and of state by c by year. Errors are clustered by district.
Los Angeles is taken out in some rows because it holds a tenth of the weight. When one district matters that much, clustered errors are
too small, so the intervals of the rows with Los Angeles in them look better than they are.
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
    """Does the same district pass a bond in the ten years after this vote? For a loser, another bond that won on the same day counts too."""
    won = v[v["usable"] & v["gov_type"].eq("school_district") & v["mechanism"].isin(BONDS) & v["passed"].astype(bool)]
    days = won.groupby("gov_id")["date"].apply(lambda d: np.sort(d.to_numpy())).to_dict()
    span = np.timedelta64(int(365.25 * years), "D")
    first = s["date"].to_numpy() + np.where(s["passed"].astype(bool), 1, 0) * np.timedelta64(1, "D")
    return pd.Series([bool(((days[g] >= a) & (days[g] <= d + span)).any()) if g in days else False for g, a, d in zip(s["gov_id"], first, s["date"].to_numpy())], index=s.index)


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
    # The federal index in points, 1995 = 100: only a third of our votes are in districts with an index that goes back to 1989.
    h = pd.read_parquet(ROOT / "data" / "interim" / "outcomes" / "hpi_area.parquet", columns=["gov_id", "year", "log_index", "coverage"])
    h = h[h["coverage"] >= 0.5].pivot_table(index="gov_id", columns="year", values="log_index")
    points = 100 * np.exp(h[h[1995].notna()].sub(h[1995].dropna(), axis=0)).stack()
    at = lambda k: points.reindex(pd.MultiIndex.from_arrays([s["gov_id"], s["year"] + k])).to_numpy()
    after95 = s["year"] >= 1996
    s["before_points"] = np.where(after95, at(-1) - at(-4), np.nan)
    s["early_points"], s["late_points"] = (np.where(after95, np.mean([at(k) for k in years], axis=0) - at(-1), np.nan) for years in ((1, 2, 3, 4), (5, 6, 7, 8)))
    return s


# ---------------------------------------------------------------- their equation in full
LOS_ANGELES, LAGS, LAST_PRICE = "S0622710", [k for k in range(-15, 16) if k], 2021


def bond_years(v: pd.DataFrame, school_years: bool) -> pd.DataFrame:
    """One bond per district and year. School years are named by the spring in which they end."""
    b = sample_new_money(v)
    b = b[b["gov_type"].eq("school_district") & b["mechanism"].isin(BONDS) & b["state"].isin(STATES)].copy()
    b["year"] = b["date"].dt.year + (school_years & (b["date"].dt.month >= 7))
    b["size"] = b["amount"].where(b["amount_kind"].eq("principal"))
    known = b.groupby(["gov_id", "year"])["size"].transform(lambda x: x.notna().all())
    b["first"], b["near"] = np.where(known, -b["size"].fillna(0), 0.0), b["margin"].abs()
    b = b.sort_values(["gov_id", "year", "first", "near"]).drop_duplicates(["gov_id", "year"])
    return b.assign(won=b["passed"].astype(float))[["gov_id", "state", "year", "won", "margin"]]


def stacked(e: pd.DataFrame) -> pd.DataFrame:
    """One row per district, year of its vote (c) and year of the price."""
    o = ROOT / "data" / "interim" / "outcomes"
    h = pd.read_parquet(o / "hpi_area.parquet", columns=["gov_id", "year", "log_index", "coverage"])
    h = h[(h["coverage"] >= 0.5) & h["gov_id"].isin(set(e["gov_id"]))]
    p = pd.read_parquet(o / "school_enrollment.parquet", columns=["gov_id", "year", "enrollment"]).dropna().query("enrollment > 0")
    p = p[p["gov_id"].isin(set(e["gov_id"]))].pivot_table(index="gov_id", columns="year", values="enrollment")
    p = p.reindex(columns=range(1986, 2026)).ffill(axis=1).bfill(axis=1)
    h = h.merge(p.stack().rename("pupils").reset_index(), on=["gov_id", "year"])
    wins = e[e["won"].eq(1)].groupby("gov_id")["year"].apply(np.array).to_dict()
    never = np.array([not any(c < y <= c + 10 for y in wins.get(g, ())) for g, c in zip(e["gov_id"], e["year"])])
    c = e[e["year"].between(1990, 2017) & (e["won"].eq(1) | never)].rename(columns={"year": "c"})[["gov_id", "state", "c", "won"]]
    d = pd.concat([c.assign(year=c["c"] + k, k=k) for k in range(-5, 11)]).query("year <= @LAST_PRICE").merge(h, on=["gov_id", "year"])
    d = d[d.groupby(["gov_id", "c"])["k"].transform(lambda k: (k == 0).any())]
    return d.assign(y=100 * d["log_index"], alike=1.0)


def full(d: pd.DataFrame, e: pd.DataFrame, weight: str = "pupils", y: str = "y") -> dict[str, tuple[float, float]]:
    """{span: (estimate, standard error)} of the average effect of passing a bond over the years of the span."""
    votes = e.set_index(["gov_id", "year"])[["won", "margin"]]
    look = [votes.reindex(pd.MultiIndex.from_arrays([d["gov_id"], d["year"] - k])) for k in LAGS]
    x = np.column_stack([d[y], *[q["won"].fillna(0) for q in look], *[q["won"].notna() for q in look], *[q["margin"].fillna(0) / 10 for q in look]]).astype(float)
    w = np.array(d[weight] / d[weight].mean(), dtype=float)
    cells = [pd.factorize(d["gov_id"] + "_" + d["c"].astype(str))[0], pd.factorize(d["state"] + "_" + d["c"].astype(str) + "_" + d["year"].astype(str))[0]]
    for _ in range(2000):                                                       # take out both sets of effects, in turns, until nothing moves
        old = x.copy()
        for f in cells:
            x -= np.column_stack([np.bincount(f, w * col) for col in x.T])[f] / np.bincount(f, w)[f][:, None]
        if np.abs(x - old).max() < 1e-7:
            break
    out, x = x[:, 0], x[:, 1:]
    bread = np.linalg.pinv((x.T * w) @ x, rcond=1e-10)
    b = bread @ ((x.T * w) @ out)
    g = pd.factorize(d["gov_id"])[0]
    s = np.column_stack([np.bincount(g, col) for col in (x * ((out - x @ b) * w)[:, None]).T])
    cov, r = bread @ s.T @ s @ bread, {}
    for when, years in {"three years before": (-3,), "years 1 to 4": range(1, 5), "years 5 to 8": range(5, 9)}.items():
        a = np.zeros(x.shape[1])
        a[[LAGS.index(k) for k in years]] = 1 / len(years)
        r[when] = (float(a @ b), float(np.sqrt(a @ cov @ a)))
    return r


def in_full(v: pd.DataFrame) -> list[dict]:
    rows = []
    for school_years in (False, True):
        e = bond_years(v, school_years)
        d, how = stacked(e), ", votes dated by school year" if school_years else ""
        rest = d[d["gov_id"] != LOS_ANGELES]
        runs = [("their full equation" + how, d, "pupils"), ("their full equation, without Los Angeles" + how, rest, "pupils"), ("their full equation, every district counting alike" + how, d, "alike")]
        for name, part, weight in runs:
            u = part.drop_duplicates(["gov_id", "c"])
            for when, (est, se) in full(part, e, weight).items():
                rows.append(dict(recipe=name, when=when, unit="percent", est=est, se=se, lo=est - 1.96 * se, hi=est + 1.96 * se, n=len(u), n_lost=int((1 - u["won"]).sum())))
        if not school_years:
            share = d.groupby("gov_id")["pupils"].sum().sort_values(ascending=False) / d["pupils"].sum()
            print(f"Los Angeles holds {share[LOS_ANGELES]:.1%} of the weight; the next district {share.drop(LOS_ANGELES).iloc[0]:.1%}")
            late = {g: full(d[d["gov_id"] != g], e)["years 5 to 8"][0] for g in share.index[:26] if g != LOS_ANGELES}
            for name, est in (("lowest", min(late.values())), ("highest", max(late.values()))):
                rows.append(dict(recipe=f"their full equation, without any one of the 25 next largest districts: {name}", when="years 5 to 8", unit="percent", est=est))
    return rows


def main() -> None:
    v = pd.read_parquet(ROOT / "data" / "interim" / "wide.parquet")
    s = sample(v)
    print("states:", " ".join(sorted(set(s["state"]) & set(STATES))))
    lost, close = ~s["passed"].astype(bool), s["margin"].abs() < 5
    print(f"narrow losers (under 5 points) that pass a bond within ten years: {s[lost & close]['wins_later'].mean():.0%}; winners that pass another: {s[~lost & close]['wins_later'].mean():.0%}")
    s = s[s["state"].isin(STATES)]
    never = s[~(lost & s["wins_later"])]
    theirs, ours = dict(free=False, weight="by_pupils", window=100), dict(free=True, weight="alike", window=10)
    steps = [("theirs, but without the terms for a district's other votes", never, theirs, ""),
             ("the same, with prices in index points (1995 = 100)", never, theirs, "_points"),
             ("the same, every vote counting alike", never, {**theirs, "weight": "alike"}, ""),
             ("the same, with a line on each side", never, {**theirs, "free": True}, ""),
             ("the same, with all losers", s, theirs, ""),
             ("ours (votes within 10 points), but only losers that pass no bond in ten years", never, ours, ""),
             ("ours (votes within 10 points), but weighted by enrollment", s, {**ours, "weight": "by_pupils"}, ""),
             ("ours (votes within 10 points)", s, ours, "")]
    rows = []
    for name, d, how, unit in steps:
        for when, y in SPANS.items():
            est, se, n, n_lost = jump(d, y + unit, **how)
            rows.append(dict(recipe=name, when=when, unit="index points" if unit else "percent", est=est, se=se, lo=est - 1.96 * se, hi=est + 1.96 * se, n=n, n_lost=n_lost))
    t = pd.DataFrame(rows + in_full(v))
    t.to_csv(RESULTS / "real" / "published_recipe.csv", index=False)
    print(t.round(2).to_string())


if __name__ == "__main__":
    main()
