"""Did homes fall next door too? A vote on a tax in one place should do nothing to the rest of its county.

    python -m closecalls.extra.around                  all checks (files around_*.csv in data/results/extra/real)
    python -m closecalls.extra.around homes|scores     one part

The checks stand at the end of docs/extra_sources_plan.md ("The rest of the county"), written before this was run. Two readers who had been asked to
break the two unexpected numbers had looked in this direction first.

- homes: for every vote (whole counties aside) the homes of its county outside the place that voted, by census tract (FHFA), by ZIP code (Zillow), and
  with the index of the main number. Each row chooses its own window; a second set of rows takes the window of the main number.
  The index of these homes is made with the same code as the index of the places. The state average that is taken off the place is taken off the rest of
  its county too, so "the place less the rest" does not depend on it.
- bins and lines: the average change in home values by distance from the line, in steps of one point, made like the study's own picture.
- scores: the county's other districts, and districts below and above the middle size.
- marks: the scores less the average change of the state's districts, because a new passing mark moves the typical district (same plan, "The test scores
  and new passing marks").
"""
from __future__ import annotations

import sys
import warnings

import numpy as np
import pandas as pd

from ..added import BONDS
from ..analysis import ADJ, POWER, bins, lines, ready, run_jobs, sample_new_money
from ..geo import ROOT
from ..outcomes import home_values
from ..outcomes_wide import BASE_M, BASE_Y, MIN_COVERAGE
from ..panel import Series, county_of, peer_group, window_table
from ..rd import rd
from .common import PRIVATE
from .fresh import OUT
from .later import TABLES, Table, all_votes, scores

PART, OWN = 0.10, 0.01            # a county counts if it holds a tenth of the place's homes; a tract or ZIP code is outside if at most 1% of its homes lie in the place
YEARLY, MONTHLY = ("year", BASE_Y, 3, -4), ("month", BASE_M, 36, -39)                          # period, base, three years later, start of the trend
INDEXES = {"tract": ("hpi_area", "tract", YEARLY), "zip": ("zhvi_area", "zip", MONTHLY), "city": ("zhvi_city", "zip", MONTHLY)}      # the place's own series, and the units outside it
NAMES = {"tract": "FHFA, by census tract", "zip": "Zillow, by ZIP code", "main": "as in the main number"}        # that is Zillow's city index where there is one, FHFA elsewhere
OWN_WINDOW, ONE_WINDOW = "chosen for each row", "that of the main number"


def rest_of_county(weights: pd.DataFrame, places) -> pd.DataFrame:
    """For every place, the tracts or ZIP codes of its counties that lie outside it, weighted by the homes they have in the county."""
    units = weights[weights["gov_id"].str.startswith("C")].rename(columns={"gov_id": "county"})[["county", "unit", "unit_id", "jobs"]]
    own = weights[weights["gov_id"].isin(places) & ~weights["gov_id"].str.startswith("C")]
    lies = own[own["unit"] == "tract"].merge(units.loc[units["unit"] == "tract", ["unit_id", "county"]], on="unit_id").groupby(["gov_id", "county"], as_index=False)["weight"].sum()
    rest = lies.loc[lies["weight"] >= PART, ["gov_id", "county"]].merge(units, on="county")
    rest = rest.merge(own[["gov_id", "unit", "unit_id", "inside"]], on=["gov_id", "unit", "unit_id"], how="left")
    rest = rest[rest["inside"].fillna(0) <= OWN]
    rest = rest.groupby(["gov_id", "unit", "unit_id"], as_index=False)["jobs"].sum()               # a ZIP code can lie in two of the counties
    rest["weight"] = rest["jobs"] / rest.groupby(["gov_id", "unit"])["jobs"].transform("sum")
    return rest.assign(inside=0.0)


def rest_tables(places) -> dict[str, pd.DataFrame]:
    """The index of the rest of the county, one row per place and period, made with the code that makes the index of the places."""
    weights = pd.read_parquet(home_values.WEIGHTS)
    rest, out = rest_of_county(weights, places), {}
    for unit in ("tract", "zip"):
        file = PRIVATE / f"rest_{unit}.parquet"
        if unit == "tract":
            home_values.average_up(home_values.tract_values(weights), unit, rest, "year", file)
        else:
            values, steps = home_values._zillow(home_values.ZIP_CSV, "RegionName")
            home_values.average_up(values, unit, rest, "month", file, steps)
        out[unit] = pd.read_parquet(file)
    return out


def add_rest(v: pd.DataFrame, rest: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """The place itself, the rest of its county and the difference: change after three years and trend before the vote."""
    cols = {}
    for name, (table, unit, (period, base, end, start)) in INDEXES.items():
        d = pd.read_parquet(home_values.OUT / f"{table}.parquet")
        place, others = (Series(x[x["coverage"] >= MIN_COVERAGE] if "coverage" in x else x, "log_index", period, monthly=period == "month", log=False) for x in (d, rest[unit]))
        for when, (a, b) in dict(after=(base, end), trend=(start, base)).items():
            own, raw = place.change(v["gov_id"], v["date"], a, b), place.change(v["gov_id"], v["date"], a, b, relative=False)
            around = others.change(v["gov_id"], v["date"], a, b, relative=False) - (raw - own)     # raw - own is the state average
            cols |= {f"{name}_place_{when}": own, f"{name}_rest_{when}": around, f"{name}_gap_{when}": own - around}
    city = v["hv_source"].eq("zillow city")
    for part in ("place", "rest", "gap"):
        for when in ("after", "trend"):
            cols[f"main_{part}_{when}"] = np.where(city, cols[f"city_{part}_{when}"], cols[f"tract_{part}_{when}"])
    return v.assign(**cols)


def homes(sets: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """The place, the rest of its county, and the place less the rest: each row with its own window, and all with the window of the main number."""
    what = {"place": "the place that voted", "rest": "homes in the rest of its county", "gap": "the place less the rest of its county"}
    jobs = []
    for name, s in sets.items():
        main = rd(ready(s, "hv_3", ADJ), "hv_3", covs=ADJ)
        for index in NAMES:
            d = s[~s["gov_type"].eq("county") & s[[f"{index}_{p}_{t}" for p in what for t in ("after", "trend")]].notna().all(axis=1)]
            for part, label in what.items():
                for window, kw in ((OWN_WINDOW, {}), (ONE_WINDOW, dict(h=main["h"], b=main["b"]))):
                    meta = dict(index=NAMES[index], sample=name, what=label, window=window)
                    jobs += [(d, dict(**meta, when="three years after"), dict(y=f"{index}_{part}_after", covs=[f"{index}_{part}_trend"], **kw)),
                             (d, dict(**meta, when="three years before (should be zero)"), dict(y=f"{index}_{part}_trend", **kw))]
    return run_jobs(jobs)


def test_scores() -> pd.DataFrame:
    """Test scores in years 1 to 4 after a school bond: the district, the county's other districts, small and large districts."""
    v = all_votes(True)
    v = scores(v[v["gov_type"].eq("school_district") & v["mechanism"].isin(BONDS)].reset_index(drop=True))
    t, year = pd.read_parquet(TABLES / "test_scores.parquet"), v["date"].dt.year - (v["date"].dt.month < 7)
    x = Table(t[t["score"].notna()], "score", v["gov_id"], year)
    base = x.mean((-1, 0), 1)
    here = county_of(pd.Series(x.govs)).to_numpy()
    for name, change in dict(after=x.mean((1, 4), 2) - base, before=x.mean((-3, -2), 1) - base).items():
        ok = np.isfinite(change)
        d = pd.DataFrame(np.where(ok, change, 0.0)).groupby(here)
        total, count = d.transform("sum").to_numpy() - np.where(ok, change, 0.0), pd.DataFrame(ok.astype(float)).groupby(here).transform("sum").to_numpy() - ok
        with np.errstate(invalid="ignore", divide="ignore"):
            v[f"others_{name}"] = x.at(np.where(count >= 2, total / count, np.nan))
    size = Table(t[t["tested"].notna()], "tested", v["gov_id"], year)
    v["pupils"] = size.at(size.mean((-1, 0), 1))
    v["gap_after"], v["gap_before"] = v["score_1to4"] - v["others_after"], v["score_before"] - v["others_before"]
    s = sample_new_money(v)
    both = s[s["score_1to4"].notna() & s["others_after"].notna()]
    middle = s.loc[s["score_1to4"].notna() & s["margin"].abs().le(10), "pupils"].median()
    when = "years 1 to 4 after"
    jobs = [(both, dict(what="the district that voted (where the county has at least two others)", when=when), dict(y="score_1to4")),
            (both, dict(what="the county's other districts", when=when), dict(y="others_after")),
            (both, dict(what="the district less the county's others", when=when), dict(y="gap_after")),
            (s[s["others_before"].notna()], dict(what="the county's other districts", when="years 3 to 2 before (should be zero)"), dict(y="others_before")),
            (s[s["pupils"].lt(middle)], dict(what=f"districts below the middle size ({middle:,.0f} pupils tested)", when=when), dict(y="score_1to4")),
            (s[s["pupils"].ge(middle)], dict(what="districts above the middle size", when=when), dict(y="score_1to4"))]
    rows = [run_jobs(jobs)]
    for y, years in (("score_1to4", when), ("score_5to8", "years 5 to 8 after")):          # straight to rd(): run_jobs() would put the usual weights back
        d = ready(s, y, ["pupils"])
        r = rd(d.assign(w=d["w"] * d["pupils"]), y)
        rows.append(pd.DataFrame([dict(what="the district that voted, counted by pupils tested", when=years, **r, smallest_detectable=POWER * r["se"])]))
    return pd.concat(rows, ignore_index=True)


def like_size(x: Table, change: np.ndarray, size: np.ndarray) -> np.ndarray:
    """`change` less the average change of the state's districts on the same side of its middle size."""
    out, kind = np.full(change.shape, np.nan), peer_group(x.govs)
    for k in np.unique(kind):
        rows = np.flatnonzero(kind == k)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)                     # a year without any district
            small = size[rows] < np.nanmedian(size[rows], axis=0)
        for side in (small, ~small & np.isfinite(size[rows])):
            d = np.where(side, change[rows], np.nan)
            n = np.isfinite(d).sum(axis=0)
            less = d - np.where(n >= x.min_peers, np.nansum(d, axis=0) / np.maximum(n, 1), np.nan)
            out[rows] = np.where(np.isfinite(less), less, out[rows])
    return out


def passing_marks() -> pd.DataFrame:
    """Test scores in years 1 to 4 once the average change of the state's districts is taken off, and without districts whose scores jump for other reasons."""
    v = all_votes(True)
    v = scores(v[v["gov_type"].eq("school_district") & v["mechanism"].isin(BONDS)].reset_index(drop=True))
    t, year = pd.read_parquet(TABLES / "test_scores.parquet"), v["date"].dt.year - (v["date"].dt.month < 7)
    x = Table(t[t["score"].notna()], "score", v["gov_id"], year)
    size = t.pivot(index="gov_id", columns="year", values="tested").reindex(index=x.govs).reindex(columns=range(x.first, x.first + x.x.shape[1])).to_numpy(float)
    base, before = x.mean((-1, 0), 1), window_table(size, -1, 0, 1)
    after, earlier = x.mean((1, 4), 2) - base, x.mean((-3, -2), 1) - base
    v["less_state"], v["less_state_before"], v["less_alike"], v["pupils"] = x.at(x.less_peers(after)), x.at(x.less_peers(earlier)), x.at(like_size(x, after, before)), x.at(before)
    e = pd.read_parquet(ROOT / "data" / "interim" / "outcomes" / "school_enrollment.parquet", columns=["gov_id", "year", "enrollment"]).drop_duplicates(["gov_id", "year"])
    e = Table(e[e["enrollment"].gt(0)], "enrollment", v["gov_id"], year)
    jump = np.zeros(e.x.shape)
    with np.errstate(invalid="ignore", divide="ignore"):
        jump[:, 1:] = np.abs(e.x[:, 1:] / e.x[:, :-1] - 1) > 0.25
    v["jumped"] = e.at(np.column_stack([jump[:, j:j + 5].max(axis=1) for j in range(jump.shape[1])]))
    s, when = sample_new_money(v), "years 1 to 4 after"
    s = s[s["score_1to4"].notna()]
    big, calm = s["pupils"].gt(200), s["jumped"].ne(1)
    return run_jobs([
        (s, dict(what="as planned", when=when), dict(y="score_1to4")),
        (s, dict(what="less the average change of the state's districts", when=when), dict(y="less_state")),
        (s, dict(what="less the average change of the state's districts", when="years 3 to 2 before (should be zero)"), dict(y="less_state_before")),
        (s, dict(what="less the average change of the state's districts of about the same size", when=when), dict(y="less_alike")),
        (s[big], dict(what="without districts with 200 or fewer pupils tested", when=when), dict(y="score_1to4")),
        (s[calm], dict(what="without districts whose enrollment jumped by more than a quarter", when=when), dict(y="score_1to4"))])


def write(name: str, t: pd.DataFrame) -> None:
    t.to_csv(OUT / "real" / f"around_{name}.csv", index=False)
    print(f"\n== {name}\n{t.round(4).to_string(max_colwidth=60)}", flush=True)


def main(parts=("homes", "scores")) -> None:
    if "scores" in parts:
        write("scores", test_scores())
        write("marks", passing_marks())
    if "homes" not in parts:
        return
    study, fresh = pd.read_parquet(ROOT / "data" / "interim" / "wide.parquet"), pd.read_parquet(PRIVATE / "fresh_real.parquet")
    old, new = sample_new_money(study).reset_index(drop=True), sample_new_money(fresh).reset_index(drop=True)
    keep = ["vote_id", "gov_id", "gov_type", "state", "date", "margin", "passed", "hv_3", "hv_source", *ADJ]
    old, new = (d[[c for c in d if c in keep or c in ("usable", "year", "mechanism")]] for d in (old, new))
    write("bins", bins(new, "hv_3", ADJ))
    write("lines", pd.DataFrame([lines(new, "hv_3", ADJ)]))
    rest = rest_tables(pd.unique(pd.concat([old["gov_id"], new["gov_id"]]).dropna()))
    old, new = add_rest(old, rest), add_rest(new, rest)
    write("homes", homes({"fresh votes": new, "the study's votes": old, "all votes together": pd.concat([old, new], ignore_index=True)}))


if __name__ == "__main__":
    main(sys.argv[1:] or ("homes", "scores"))
