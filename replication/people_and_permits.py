#!/usr/bin/env python3
"""Close Calls, housing permits and population: an independent replication of the permits and population rows of primary.csv,
atlas.csv (with q-values and readings) and event_study.csv, written from docs/deviations.md (final definitions, 23 December 2026).

    python3 people_and_permits.py --wide VOTES.parquet --out RESULTS.csv [--home-values HOMES.parquet]

Reads only the vote columns from --wide (VOTE_COLUMNS below), never the study's outcome columns and never the counts. The atlas also
has rows for home values, which this script does not rebuild: --home-values points to a table of vote_id, hv_3, hv_trend and hv_-3
(made without the vote results). Without it, q-values cover permits and population only and are marked so.

Outcomes, all net of the average among places of the same kind in the same state and vote year (at least 8 places; townships are a
kind of their own except in New England), then pulled in to the 1st and 99th percentiles over all votes in the file:
  population   change in log population_linked from the year before the vote to k years after. Trend: from 4 years to 1 year before.
               census: from the last census before the vote to the first at least five years after it (census day is April 1).
               Population after 2020 is left out where at least three silent years of made-up permits add up to 1% of the people.
  permits      homes permitted per 1,000 residents: mean of years 1 to 3 (4 to 6; 6 to 4 before) minus mean of years 3 to 1
               before, two values needed in each. Only years with at least one month reported, places of 100 people or more, no
               zero-runs of three years in places over 10,000, no change of the area served between the first and last year used.
               Counties: all offices in the county added up, years in which under 75% of the homes were reported left out, and so are
               votes across a change in what the county's own office covers.
Estimates      rdrobust: triangular kernel, local linear, default bandwidth, clustered by government, |margin| <= 30. Questions one
               government asked on one day share a weight of one among the rows that enter. 40 votes a side, 30 inside the bandwidth.

`outcomes` holds the study's first definitions of permits and of the change between censuses; `extras` holds the checker's corrections, which
the study then took over. The corrected columns are the ones estimated here.
"""
import argparse
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from rdrobust import rdrobust

ROOT = Path(__file__).resolve().parents[1]
VOTE_COLUMNS = ["vote_id", "date", "gov_id", "gov_type", "margin", "purpose", "mechanism", "new_or_renewal", "is_money", "lowers", "usable"]
YEARS = np.arange(1960, 2050)          # wide enough that a shift of 20 years never falls off the end
LAGS = [-5, -4, -3, -2, 0, 1, 2, 3, 4, 5, 6, 7, 8]
NEW_ENGLAND = {"09", "23", "25", "33", "44", "50"}
PURPOSES = ["schools", "roads", "public_safety", "parks_culture", "water_sewer", "general", "health"]
WRONG = "has the numbers of|have the numbers of|more homes than the place|reported for all of|one shared figure|the form went to"


# ---------------------------------------------------------------- panels as tables: government x year
def load_panels(folder):
    pop = pd.read_parquet(f"{folder}/population.parquet", columns=["gov_id", "year", "population", "population_linked", "source"])
    pop = pop.sort_values(["gov_id", "year", "source"]).drop_duplicates(["gov_id", "year"])
    per = pd.read_parquet(f"{folder}/permits.parquet", columns=["gov_id", "year", "units_total", "months_reported", "zero_years", "covers"])
    off = pd.read_parquet(f"{folder}/permits_offices.parquet", columns=["county", "year", "units_total", "units_reported", "months_reported", "link"])
    return pop, per, off


def whole_counties(off, wrong=WRONG):
    """Homes permitted by all offices in a county, in years when offices with at least three quarters of the homes reported."""
    off = off[~off.link.str.contains(wrong)]
    c = off.assign(gov_id="C" + off.county.astype(str), any=off.months_reported > 0).groupby(["gov_id", "year"], as_index=False).agg(
        units_total=("units_total", "sum"), units_reported=("units_reported", "sum"), any=("any", "any"))
    c = c[c["any"] & ~(c.units_reported < .75 * c.units_total)].sort_values(["gov_id", "year"], ignore_index=True)
    # length of each unbroken run of records without a single home
    zero, run, runs = c.units_total.eq(0), 0, np.zeros(len(c), int)
    start = 0
    for i in range(len(c) + 1):
        if i < len(c) and zero[i] and i > start and c.gov_id[i] == c.gov_id[i - 1]:
            continue
        if i > start:
            runs[start:i] = i - start
        start = i if i < len(c) and zero[i] else i + 1
    return c.assign(zero_years=runs, covers="whole county", months_reported=1)


def clean(pop, per, off, wrong=WRONG):
    silent = per[per.year.between(2020, 2024) & (per.months_reported == 0)].groupby("gov_id").units_total.agg(["size", "sum"])
    people = pop[pop.year == 2020].set_index("gov_id").population.reindex(silent.index)
    made_up = silent.index[(silent["size"] >= 3) & (silent["sum"] > 0.01 * people)]
    pop = pop[~((pop.year > 2020) & pop.gov_id.isin(made_up))]
    per = pd.concat([per[per.gov_id.str[0] != "C"], whole_counties(off, wrong)], ignore_index=True)
    per = per[per.months_reported > 0].merge(pop[["gov_id", "year", "population"]], on=["gov_id", "year"])
    per = per[(per.population >= 100) & ~((per.zero_years >= 3) & (per.population > 10_000))].copy()
    per["rate"] = 1000 * per.units_total / per.population
    per["area"] = pd.factorize(per.covers.fillna(""))[0].astype(float)
    return pop, per


def table(rows, column):
    return rows.pivot(index="gov_id", columns="year", values=column).reindex(columns=YEARS)


def at(t, k):
    """The value k years after each year."""
    return t.shift(-k, axis=1)


def mean_over(t, first, last, least=2):
    window = np.stack([at(t, k).to_numpy() for k in range(first, last + 1)])
    n = np.isfinite(window).sum(axis=0)
    return pd.DataFrame(np.where(n >= least, np.nansum(window, axis=0) / np.maximum(n, 1), np.nan), t.index, t.columns)


def same_area(t, first, last):
    window = np.stack([at(t, k).to_numpy() for k in range(first, last + 1)])
    with np.errstate(invalid="ignore"):
        low, high = np.fmin.reduce(window), np.fmax.reduce(window)
    return pd.DataFrame(low == high, t.index, t.columns)


def pull_in(s, share=0.01):
    return s.clip(s.quantile(share), s.quantile(1 - share))


# ---------------------------------------------------------------- outcomes, one value per vote
def outcomes(votes, pop, per, township):
    def net_of_state(change):
        cell = pd.Index([g[:3] + ("t" if g in township and g[1:3] not in NEW_ENGLAND else "") for g in change.index])
        groups = change.groupby(cell)
        return (change - groups.transform("mean")).where(groups.transform("count") >= 8)

    def look_up(t):
        r, c = t.index.get_indexer(votes.gov_id), t.columns.get_indexer(votes.date.dt.year)
        return pd.Series(np.where((r >= 0) & (c >= 0), t.to_numpy(dtype=float)[r, c], np.nan), votes.index)

    out = {}
    level = np.log(table(pop[pop.population_linked > 0], "population_linked"))
    for k in LAGS:
        out[f"pop_y{k}"] = pull_in(look_up(net_of_state(at(level, k) - at(level, -1))))
    out["pop_trend"] = pull_in(look_up(net_of_state(at(level, -1) - at(level, -4))))
    out["pop_early"] = pull_in(look_up(net_of_state(at(level, -4) - at(level, -6))))
    census = pd.DataFrame(np.nan, level.index, level.columns)
    for y in range(1991, 2016):
        before, after = max(c for c in (1990, 2000, 2010, 2020) if c < y), min(c for c in (2000, 2010, 2020) if c >= y + 5)
        census[y] = level[after] - level[before]
    out["pop_census"] = pull_in(look_up(net_of_state(census)))

    rate, area = table(per, "rate"), table(per, "area")
    out["permits_level"] = pull_in(look_up(mean_over(rate, -3, -1)))
    windows = {"permits_1to3": (1, 3, -3, 3), "permits_4to6": (4, 6, -3, 6), "permits_before": (-6, -4, -6, -1)}
    for name, (first, last, start, end) in windows.items():
        change = net_of_state(mean_over(rate, first, last) - mean_over(rate, -3, -1))
        out[name] = pull_in(look_up(change.where(same_area(area, start, end))))
    return pd.DataFrame(out)


def extras(votes, pop, per, off, township):
    """The checker's versions: see the top of the file."""
    own = per[per.gov_id.str[0].eq("C") & (per.months_reported > 0)]
    own = table(own.assign(area=pd.factorize(own.covers.fillna(""))[0].astype(float)), "area")
    fixed = outcomes(votes, *clean(pop, per, off, WRONG.replace("|reported for all of", "")), township)
    out, y, r = {}, votes.date.dt.year, own.index.get_indexer(votes.gov_id)
    for name, start, end in (("permits_1to3", -3, 3), ("permits_4to6", -3, 6), ("permits_before", -6, -1)):
        w = np.stack([at(own, k).to_numpy() for k in range(start, end + 1)])
        changed = np.fmin.reduce(w) < np.fmax.reduce(w)
        out[name + "_checked"] = fixed[name].where(~((r >= 0) & changed[r, own.columns.get_indexer(y)]))
    pop, _ = clean(pop, per, off)
    level = np.log(table(pop[pop.population_linked > 0], "population_linked"))
    cell = pd.Index([g[:3] + ("t" if g in township and g[1:3] not in NEW_ENGLAND else "") for g in level.index])
    late, strict = votes.date >= pd.to_datetime(y.astype(str) + "-04-01"), pd.Series(np.nan, votes.index)
    for (year, after_april), v in votes.groupby([y, late]):
        before = [c for c in (1990, 2000, 2010) if c < year or c == year and after_april]
        after = [c for c in (2000, 2010, 2020) if c >= year + 5 + (after_april and year % 10 == 5)]
        if before and after:
            change = level[after[0]] - level[before[-1]]
            by = change.groupby(cell)
            strict[v.index] = (change - by.transform("mean")).where(by.transform("count") >= 8).reindex(v.gov_id).to_numpy()
    return pd.DataFrame(out | {"pop_census_strict": pull_in(strict)})


# ---------------------------------------------------------------- the estimate
def jump(d, y, covariates=(), min_side=40, min_inside=30):
    d = d.dropna(subset=[y, "margin", *covariates])
    d = d[d.margin.abs() <= 30]
    left, right = int((d.margin < 0).sum()), int((d.margin >= 0).sum())
    res = dict(y=y, covariates="+".join(covariates), n=len(d), n_left=left, n_right=right, est=np.nan, se=np.nan, lo=np.nan, hi=np.nan, p=np.nan)
    if min(left, right) < min_side:
        return res
    weight = 1 / d.groupby(["gov_id", "date"])[y].transform("size")
    extra = {"covs": (d[list(covariates)] - d[list(covariates)].mean()).to_numpy()} if covariates else {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = rdrobust(y=d[y].to_numpy(), x=d.margin.to_numpy(), kernel="triangular", p=1, bwselect="mserd", all=True,
                     cluster=pd.factorize(d.gov_id)[0], weights=weight.to_numpy(), **extra)
    h = float(r.bws.iloc[0, 0])
    res |= dict(h=h, b=float(r.bws.iloc[1, 0]), eff_left=int(d.margin.between(-h, 0, inclusive="left").sum()), eff_right=int(d.margin.between(0, h).sum()))
    if min(res["eff_left"], res["eff_right"]) >= min_inside:
        res |= dict(est=float(r.coef.iloc[0, 0]), se=float(r.se.iloc[2, 0]), lo=float(r.ci.iloc[2, 0]), hi=float(r.ci.iloc[2, 1]), p=float(r.pv.iloc[2, 0]))
    return res


def q_values(p):
    """Benjamini-Hochberg: the smallest false-discovery rate at which each test would count."""
    p = np.asarray(p, float)
    ok = np.isfinite(p)
    m, q = ok.sum(), np.full(len(p), np.nan)
    for i in np.flatnonzero(ok):
        q[i] = min(1, min(p[j] * m / (p[ok] <= p[j]).sum() for j in np.flatnonzero(ok) if p[j] >= p[i]))
    return q


def atlas(money, homes, least=200):
    """The secondary family. A finding: q < 0.10, a second version of the same sign with p < 0.10, and p >= 0.05 before the vote."""
    family = [("Home values, 3 years", "hv_3", ("hv_trend",), (), "hv_-3")] if homes else []
    family += [("New homes permitted per 1,000 people, years 1-3", "permits_1to3", (), ("permits_level",), "permits_before"),
               ("Population, 5 years", "pop_y5", (), ("pop_trend",), "pop_y-3")]
    rows = []
    for purpose in ["all", *PURPOSES]:
        g = money if purpose == "all" else money[money.purpose == purpose]
        for name, y, covs, other, before in family:
            if purpose == "all" and y == "hv_3":
                continue                                        # that is the primary estimate, not part of this family
            close = int(((g.margin.abs() < 5) & g[[y, *covs]].notna().all(axis=1)).sum())
            if close < least:
                continue
            for role, y_, c in (("effect", y, covs), ("second version", y, other), ("before", before, ())):
                rows.append(dict(set="atlas", purpose=purpose, outcome=name, role=role, close_votes=close) | jump(g, y_, c))
    t = pd.DataFrame(rows)
    e = t[t.role == "effect"].copy()
    e["q"] = q_values(e.p)
    for i, r in e.iterrows():
        same = t[(t.purpose == r.purpose) & (t.outcome == r.outcome)].set_index("role")
        agrees = same.p["second version"] < .10 and same.est["second version"] * r.est > 0
        quiet = not same.p["before"] < .05
        t.loc[i, ["q", "reading"]] = r.q, ("finding" if agrees and quiet else "lead") if r.q < .10 else "no sign of an effect"
    if not homes:
        t["reading"] = t.reading + " (family without home values)"
    return t


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--wide", required=True, help="votes, one row each (parquet)")
    a.add_argument("--out", required=True, help="where to write the estimates (csv)")
    a.add_argument("--panels", default=ROOT / "data/interim/outcomes", help="folder with population.parquet, permits.parquet and permits_offices.parquet")
    a.add_argument("--govs", default=ROOT / "data/interim/govs.parquet", help="list of governments with their kind")
    a.add_argument("--home-values", default="none", help="vote_id, hv_3, hv_trend, hv_-3, as written by home_values.py --keep; optional")
    a.add_argument("--save-outcomes")
    a.add_argument("--no-estimates", action="store_true")
    a = a.parse_args()

    votes = pd.read_parquet(a.wide, columns=VOTE_COLUMNS).set_index("vote_id")
    votes["date"] = pd.to_datetime(votes.date)
    g = pd.read_parquet(a.govs, columns=["gov_id", "kind"]).drop_duplicates("gov_id")
    township, panels = set(g.gov_id[g.kind.eq("township")]), load_panels(a.panels)
    out = outcomes(votes, *clean(*panels), township)
    if a.save_outcomes:
        out.reset_index().to_parquet(a.save_outcomes)
    if a.no_estimates:
        return
    votes = votes.join(out).join(extras(votes, *panels, township))
    votes["pop_census"] = votes["pop_census_strict"]
    for y in ("permits_1to3", "permits_4to6", "permits_before"):
        votes[y] = votes[f"{y}_checked"]
    homes = Path(a.home_values).exists()
    if homes:
        votes = votes.join(pd.read_parquet(a.home_values, columns=["vote_id", "hv_3", "hv_trend", "hv_-3"]).set_index("vote_id"))
    money = votes[votes.usable & votes.is_money & (votes.mechanism != "budget") & (votes.new_or_renewal != "renewal") & ~votes.lowers].copy()
    money.loc[money.gov_type.eq("school_district"), "purpose"] = "schools"

    plan = [("permits_1to3", ()), ("permits_1to3", ("permits_level",)), ("permits_4to6", ()), ("permits_4to6", ("permits_level",)), ("permits_before", ()),
            ("pop_y5", ()), ("pop_y5", ("pop_trend",)), ("pop_census", ()), ("pop_y-3", ())]
    rows = [dict(set="primary", purpose="all", **jump(money, y, c)) for y, c in plan]
    rows += [dict(set="event_study", purpose="all", at=k, **jump(money, f"pop_y{k}")) for k in LAGS]
    res = pd.concat([pd.DataFrame(rows), atlas(money, homes)], ignore_index=True)
    res.to_csv(a.out, index=False)
    print(f"{len(votes):,} votes read, {len(money):,} on new money; home values {'included' if homes else 'NOT included'} in the atlas")
    print(res.drop(columns=["b", "n_left", "n_right"]).to_string(index=False, float_format=lambda x: f"{x:.4f}"))


if __name__ == "__main__":
    main()
