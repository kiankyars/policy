"""Incomes, tax returns, jobs, businesses and rents of places, carried over from ZIP codes.

    python -m closecalls.extra.zip_outcomes fetch     the raw files, cut down to a few columns: data/raw/extra/zip_outcomes
    python -m closecalls.extra.zip_outcomes build     data/interim/extra_outcomes/zip_outcomes.parquet

Sources, all by ZIP code.
- income_per_return and returns: individual income tax statistics of the Internal Revenue Service, 1998, 2001, 2002 and 2004 to 2023. Adjusted
  gross income of all income groups together, divided by the number of returns, in dollars. The number of returns stands for households.
- jobs and businesses: ZIP Code Business Patterns of the Census, 1994 to 2023. Employees in the week of March 12, and establishments.
- rent: Zillow Observed Rent Index, all homes, December of 2015 to 2025, in dollars a month.
- where the ZIP codes lie: the gazetteer files of the Census. They only serve to find the neighbors of a ZIP code.

From ZIP codes to places (docs/extra_sources_plan.md, section 4c). The study's own function for home values does it: from one year to the next
each ZIP code has a change of its logarithm, a place gets the average of these changes over its ZIP codes, weighted by where its residents live,
and the changes are added up, starting from the average level in the place's first year. So a ZIP code that starts or stops makes no jump.
Years in which less than half of a place's weight has a number are left out.

ZIP codes are cut, renumbered and given other addresses all the time. Then people or firms seem to come and go although nobody moved. So:
- if a number changes a lot in one code and the other way in codes near it, those codes get the change of their sum in that step (find_pools)
- a new code has the changes of the codes it was cut from before it came up, or those of its neighbors if it was cut from none (a new town)
- codes that the agencies' own lists left out for years are put back (LATE for the taxes, "hole" in _businesses for 2002 and 2003)
Rents need none of this: they are not sums.

Numbers that are not there.
- The Census prints a zero where it hides the number of jobs. We leave it blank, never zero. Numbers with noise added by the Census are used.
- The tax files have no 1999, 2000 and 2003. We leave out 2007 as well, because it counts about 10 million people who filed only to get the
  stimulus payment of 2008. These four years are filled in by a straight line between their neighbors.
- An average income below 5,000 dollars is left blank: there a few large losses hide the rest.
- A number of tax returns that stands out for one year only is left blank, and so is its income (_one_year_only).
Across a gap in the numbers of one ZIP code a straight line is drawn too, so that its change is not lost. But those years do not count as covered.
Otherwise numbers that stand out are left as printed.

Coverage, checks and what could mislead: docs/data/extra_zip_outcomes.md.
"""
from __future__ import annotations

import re
import sys
import zipfile

import numpy as np
import pandas as pd
import xlrd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from ..geo import ROOT
from ..outcomes.home_values import WEIGHTS, _matrix, chain
from . import web

DIR = web.DIR / "zip_outcomes"
OUT = ROOT / "data" / "interim" / "extra_outcomes" / "zip_outcomes.parquet"
IRS, CENSUS = "https://www.irs.gov/pub/irs-soi", "https://www2.census.gov"
ZILLOW = "https://files.zillowstatic.com/research/public_csvs/zori/Zip_zori_uc_sfrcondomfr_sm_month.csv"
IRS_YEARS, ZBP_YEARS = [1998, 2001, 2002, *range(2004, 2024)], [*range(1994, 2024)]

# Three state sheets of 1998 print their last ZIP code twice and leave another one out. The state's total row less all others gives its numbers.
LEFT_OUT = {1998: [("36601", 373, 36_677), ("60301", 1_095, 59_424), ("92701", 15_233, 358_065)]}
NO_LABEL = {("zptab02ca.xls", 5030): "92504"}              # a total row without its ZIP code, between 92503 and 92505

# From 2009 to 2022 the tax files keep an old list of ZIP codes. A code that came up later is not in them until 2010 or 2023, although the codes it was
# cut from lost their people long before. For each such code: the year of the loss, and the codes that lost. The last one is an old code that took
# in another one in 2009, but shows it only in 2010.
LATE = {**{f"851{x}": (2009, f"852{x}") for x in "18 19 20 21 22 23 28 31 32 35 37 38 39 40 42 43 45 47 72 73 92 93 94".split()},
        "19060": (2009, "19061"), "50324": (2009, "50311 50322"), "54482": (2009, "54481"), "60484": (2009, "60466 60477"), "80504": (2009, "80501"),
        "49685": (2010, "49684"), "49696": (2010, "49686"), "85378": (2010, "85374"), "11249": (2011, "11211"), "24739": (2011, "24740"),
        "25387": (2011, "25312"), "75033": (2011, "75034"), "84129": (2011, "84118 84084 84119"), "99623": (2011, "99654"), "78599": (2013, "78596"),
        "87547": (2016, "87544"), "60418": (2017, "60445"), "72713": (2018, "72712"), "75036": (2018, "75034"), "75072": (2018, "75070"),
        "84059": (2018, "84058"), "72405": (2019, "72401"), "92878": (2020, "92880"), "85288": (2022, "85281"), "98258": (2009, "98205")}


def _text(v) -> str:
    return re.sub(r"\.0$", "", str(v).strip())


def _column(sheet, words: str) -> int:
    """The column whose heading, spread over up to three rows, starts with these words."""
    for r in range(12):
        for c in range(1, 9):
            if " ".join(str(sheet.cell_value(q, c)) for q in range(r, r + 3)).lower().split()[:len(words.split())] == words.split():
                return c
    raise ValueError(f"no column '{words}'")


def _state_sheets(path) -> pd.DataFrame:
    """1998 to 2008: one report per state. Each ZIP code has a row with its total, and below it rows by income, where small numbers are hidden."""
    rows = []
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if not name.lower().endswith(".xls") or re.search(r"us\.xls|zpdoc|flds", name):
                continue
            s, file = xlrd.open_workbook(file_contents=z.read(name)).sheet_by_index(0), name.split("/")[-1]
            returns, agi = _column(s, "number of returns"), _column(s, "adjusted gross income")
            for r in range(8, s.nrows):
                label = NO_LABEL.get((file, r)) or _text(s.cell_value(r, 0)) or (_text(s.cell_value(r, 1)) if returns > 1 else "")
                if re.fullmatch(r"\d{3,5}", label):
                    rows.append((file, label.zfill(5), s.cell_value(r, returns), s.cell_value(r, agi)))
    return pd.DataFrame(rows, columns=["file", "zip", "returns", "agi"]).drop_duplicates().drop(columns="file")


def _irs(year: int) -> pd.DataFrame:
    """ZIP code, number of returns, adjusted gross income in thousands of dollars."""
    name = f"{year}zipcode.zip" if year < 2011 else f"{year % 100}zpallnoagi.csv"
    path = web.get(f"{IRS}/{name}", DIR / "irs" / name, seconds=600)
    if year < 2009:
        d = pd.concat([_state_sheets(path), pd.DataFrame(LEFT_OUT.get(year, []), columns=["zip", "returns", "agi"])])
    else:
        with (zipfile.ZipFile(path).open(f"{year % 100:02d}zpallnoagi.csv") if year < 2011 else open(path, "rb")) as f:
            d = pd.read_csv(f, dtype=str, usecols=lambda c: c.strip().lower() in ("zipcode", "n1", "a00100"), encoding="latin1")
        d = d.rename(columns=lambda c: {"zipcode": "zip", "n1": "returns", "a00100": "agi"}[c.strip().lower()])
        d["zip"] = d["zip"].str.strip().str.zfill(5)
    d[["returns", "agi"]] = d[["returns", "agi"]].astype(float)
    d = d[d["zip"].between("00501", "99998")]                              # 00000 is the state, 99999 all other ZIP codes
    path.unlink()
    return d.groupby("zip", as_index=False).sum()                           # a few ZIP codes lie in two states


def _zbp(year: int) -> pd.DataFrame:
    """ZIP code, post office, businesses, jobs. A zero in the jobs column is a hidden number, so it is left blank."""
    name = f"zbp{year % 100:02d}totals.zip"
    path = web.get(f"{CENSUS}/programs-surveys/cbp/datasets/{year}/{name}", DIR / "zbp" / name)
    d = pd.read_csv(path, dtype=str, encoding="latin1", keep_default_na=False).rename(columns=str.lower)
    d = pd.DataFrame({"zip": d["zip"], "name": d["name"].str.upper(), "businesses": d["est"].astype(int), "jobs": d["emp"].astype(int)})
    path.unlink()
    return d[d["zip"].ne("99999")].drop_duplicates("zip").astype({"jobs": "Int64"}).assign(jobs=lambda t: t["jobs"].where(t["jobs"] > 0))


def _rent() -> pd.DataFrame:
    """ZIP code, year, asking rent of December in dollars a month."""
    path = web.get(ZILLOW, DIR / "zori" / ZILLOW.split("/")[-1], seconds=300)
    d = pd.read_csv(path, dtype={"RegionName": str}).set_index("RegionName").rename_axis("zip")
    d = d[[c for c in d.columns if re.fullmatch(r"20\d\d-12-\d\d", c)]].rename(columns=lambda c: int(c[:4])).rename_axis(columns="year")
    path.unlink()
    return d.stack().dropna().rename("rent").reset_index()


def _middles() -> pd.DataFrame:
    """Where each ZIP code lies: the middle of its area in 2020, or else in 2010, 2000 or 1990. Codes for post office boxes have no area."""
    base, parts = f"{CENSUS}/geo/docs/maps-data/data/gazetteer", []
    for y in (2021, 2020):                                                   # the lists of 2021 have the areas of 2020, those of 2020 the areas of 2010
        path = web.get(f"{base}/{y}_Gazetteer/{y}_Gaz_zcta_national.zip", DIR / "places" / f"{y}_Gaz_zcta_national.zip")
        d = pd.read_csv(path, sep="\t", dtype=str).rename(columns=str.strip)
        parts.append(d[["GEOID", "INTPTLAT", "INTPTLONG"]].set_axis(["zip", "lat", "lon"], axis=1))
    path = web.get(f"{base}/zcta5.zip", DIR / "places" / "zcta5.zip")
    d = pd.read_fwf(path, colspecs=[(2, 7), (136, 146), (146, 157)], names=["zip", "lat", "lon"], dtype=str, encoding="latin1")
    parts.append(d[d["zip"].str.fullmatch(r"\d{5}")])
    path = web.get(f"{base}/zips.zip", DIR / "places" / "zips.zip")
    d = pd.read_csv(path, header=None, usecols=[1, 4, 5], names=["zip", "lon", "lat"], dtype=str)
    parts.append(d[["zip", "lat"]].assign(lon="-" + d["lon"]))
    return pd.concat(parts).drop_duplicates("zip").astype({"lat": float, "lon": float})


def fetch() -> None:
    jobs = [(f"irs_{y}", _irs, (y,)) for y in IRS_YEARS] + [(f"zbp_{y}", _zbp, (y,)) for y in ZBP_YEARS] + [("rent", _rent, ()), ("middles", _middles, ())]
    for name, read, args in jobs:
        if not (out := DIR / f"{name}.csv.gz").exists():
            d = read(*args)
            d.to_csv(out, index=False)
            print(f"{name}: {len(d):,} rows", flush=True)


# ---------------------------------------------------------------- ZIP codes that came up, were cut or were closed

def _wide(d: pd.DataFrame, column: str) -> pd.DataFrame:
    return d.pivot(index="zip", columns="year", values=column).astype(float)


def _nearest(size: pd.Series, middles: pd.DataFrame, office: pd.Series, least: int) -> np.ndarray:
    """For each ZIP code the row numbers of its 30 nearest codes, nearest first, and -1 beyond 80 km. Codes that never had `least` are left aside.

    A code without an area, such as one for post office boxes, lies where the largest code of the same post office lies."""
    at = middles.reindex(size.index)
    largest = at.assign(office=office, size=size).dropna().sort_values("size").drop_duplicates("office", keep="last").set_index("office")
    at = at.fillna(largest[["lat", "lon"]].reindex(office.reindex(size.index)).set_axis(size.index))
    known = np.flatnonzero(at["lat"].notna() & (size >= least))
    lat, lon = np.radians(at.to_numpy()[known]).T
    km, other = cKDTree(xyz := 6371 * np.column_stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)])).query(xyz, k=31)
    near = np.full((len(at), 31), -1)
    near[known] = np.where((km <= 80) & (known[other] != known[:, None]), known[other], -1)
    return near


def _clear(extra: np.ndarray, size: np.ndarray, least: int) -> np.ndarray:
    """Sets to zero what may be chance: under twice what is usual for the code (its median), or under the square root of its size."""
    usual = np.nanmedian(np.where(size >= least, np.abs(extra), np.nan), axis=1, keepdims=True)
    return np.where(np.abs(extra) >= np.fmax(2 * usual, np.sqrt(size)), extra, 0)


def _partners(i: int, extra: np.ndarray, near: np.ndarray) -> np.ndarray:
    """The codes near a code that changed the other way: each by a quarter of its change or more, and together by half of it, else none."""
    k = near[i][near[i] >= 0]
    part = np.maximum(-extra[k] / extra[i], 0)
    part[part < 0.25] = 0
    return k[(part > 0) & (np.cumsum(part) - part < 0.8) & (part.sum() >= 0.5)]          # nearest first, until most of it is found


def _links(pairs: list[tuple[int, int]], n: int) -> csr_matrix:
    row, col = np.array(pairs or [(0, 0)]).T
    return csr_matrix((np.ones(len(row)), (row, col)), shape=(n, n))


def find_pools(t: pd.DataFrame, near: np.ndarray, least: int, times: int, known: dict[int, list] | None = None) -> tuple:
    """Which ZIP codes to take together in each step from one year to the next.

    If a number changes by more than a fifth beyond what is usual that year, by half of `least` or more and by more than chance (_clear), and codes
    near it change the other way, then it moved between them, and they are taken together. If one of them is new, this holds for two more steps,
    because people and firms change over to a new code bit by bit. `known` adds pairs of codes for a step.
    A code came up in the last step before which it had never had one part in `times` of what it has two years later. Until then it follows
    the codes it was cut from. If nobody near it lost, it lies in a new town, and it follows its eight nearest codes for two more steps.

    Returns for each step a label per code, equal for codes taken together; for each code the step in which it came up (-1: always there)
    and the last step in which it follows others; and whom it follows."""
    c, (a, b) = t.fillna(0).to_numpy(), (t.to_numpy()[:, :-1], t.to_numpy()[:, 1:])
    n, steps = a.shape
    extra = np.nan_to_num(b - a * np.nanmedian(np.where((a >= least) & (b >= least), b / np.where(a > 0, a, np.nan), np.nan), axis=0))
    clear, turned = _clear(extra, np.minimum(a, b), least), np.fmin(a, b) < np.fmax(a, b) / 5
    large = (np.abs(extra) >= least / 2) & (np.abs(extra) > np.fmin(a, b) / 5) & (turned | (clear != 0))
    ever, later = np.maximum.accumulate(c, axis=1)[:, :-1], c[:, np.minimum(np.arange(steps) + 3, steps)]
    tiny, new = (ever < later / times) & (later >= least), (ever < later / 2) & (later >= least) & (c[:, 1:] >= later / times)
    came = np.where(tiny.any(axis=1), steps - 1 - np.argmax(tiny[:, ::-1], axis=1), -1)
    labels, links, until, follows = [], [[], []], np.full(n, -1), []
    for j in range(steps):
        links.append([])
        for i in np.flatnonzero((large[:, j] | (came == j)) & (extra[:, j] != 0)):
            k = _partners(i, (extra if turned[i, j] else clear)[:, j], near)
            links[j + 2] += [(i, p) for p in k]
            if came[i] == j:
                until[i] = j - 1 if len(k) else j + 2
                follows += [(i, p) for p in (k if len(k) else near[i][(near[i] >= 0) & (c[near[i], j] > 0)][:8])]
        labels.append(connected_components(_links(links[j] + links[j + 1] + links[j + 2] + (known or {}).get(j, []), n), directed=False)[1])
        links[j + 2] = [(i, p) for i, p in links[j + 2] if new[i, j]]
    return labels, came, until, _links(follows, n)


def change(t: pd.DataFrame, pools: tuple) -> np.ndarray:
    """For each code and step the change of the logarithm: that of the sum over the codes taken together, of those with a number in both years,
    or, for a code that follows others, the average of their changes, weighted by size."""
    labels, _, until, follows = pools
    t, steps = t.to_numpy(), []
    for j, label in enumerate(labels):
        a, b = np.where(np.isnan(t[:, [j]]) | np.isnan(t[:, [j + 1]]), 0, t[:, [j, j + 1]]).T
        step = (np.log(np.bincount(label, b)) - np.log(np.bincount(label, a)))[label]
        step[until >= j] = np.nan
        for last in np.unique(until[until >= j]):                                   # those who follow first come first, others may follow them
            weight = np.where(np.isfinite(step), a + 0.001, 0)
            step = np.where(until == last, (follows @ (weight * np.where(weight > 0, step, 0))) / (follows @ weight), step)
        steps.append(np.where(np.isfinite(step), step, np.nan))
    return np.column_stack(steps)


def in_todays_borders(own: pd.DataFrame, step: np.ndarray, pools: tuple) -> pd.DataFrame:
    """A logarithm by ZIP code and year that starts from the code's own last number and goes back by these changes.

    The few people or firms that a code had before it came up do not count. After its last number a code stays blank."""
    before = np.arange(own.shape[1]) <= pools[1][:, None]
    own = own.mask(before)
    step = np.where(own.bfill(axis=1).isna().to_numpy()[:, 1:], 0, step)
    back = np.column_stack([np.cumsum(step[:, ::-1], axis=1)[:, ::-1], np.zeros(len(step))])
    return (own.ffill(axis=1).iloc[:, [-1]].to_numpy() - pd.DataFrame(back, own.index, own.columns)).where(own.notna() | before)


# ---------------------------------------------------------------- from ZIP codes to places

def to_places(values: pd.DataFrame, weights: pd.DataFrame, measure: str) -> pd.DataFrame:
    """The study's own function for home values, for every calendar year from the first to the last."""
    years = range(values.columns[0], values.columns[-1] + 1)
    seen = values.notna().astype(float).reindex(columns=years)
    seen = seen.ffill(axis=1).eq(1) & seen.bfill(axis=1).eq(1)                    # a year without a file needs both of its neighbors
    values = values.reindex(columns=years).interpolate(axis=1, limit_area="inside")
    govs, m = _matrix(weights, "zip", values)
    state = weights.drop_duplicates("unit_id").set_index("unit_id")["gov_id"].str[1:3].reindex(values.index)
    usual = values.diff(axis=1).groupby(state).median().reindex(govs.str[1:3]).fillna(values.diff(axis=1).median())
    index, _, run = chain(values.to_numpy(), m, usual.to_numpy())
    coverage = m @ seen.to_numpy(dtype=float)
    keep = coverage >= 0.5
    first = np.argmax(keep, axis=1)[:, None]
    level = (m @ np.where(seen, values, 0)) / np.where(coverage > 0, coverage, np.nan)
    value = np.take_along_axis(level, first, 1) + index - np.take_along_axis(index, first, 1)
    row, col = np.nonzero(keep)
    print(f"{measure}: {len(row):,} rows, {len(set(row)):,} governments; {(run[keep] > 1).sum():,} rows after a break bridged by the state's usual change")
    return pd.DataFrame({"gov_id": govs[row], "year": np.array(years)[col], "measure": measure, "value": value[row, col].round(5),
                         "coverage": np.minimum(coverage[row, col], 1).round(4)})


def _files(name: str, years: list[int]) -> pd.DataFrame:
    return pd.concat([pd.read_csv(DIR / f"{name}_{y}.csv.gz", dtype={"zip": str}).assign(year=y) for y in years], ignore_index=True)


def _businesses(weights: pd.DataFrame, middles: pd.DataFrame) -> list[pd.DataFrame]:
    d = _files("zbp", ZBP_YEARS)
    office = d.drop_duplicates("zip", keep="last").set_index("zip")["name"]
    count, jobs = _wide(d, "businesses"), _wide(d, "jobs")
    near = _nearest(count.max(axis=1), middles, office, 10)

    # A code has zero before it came up and after it was closed. One that drops out with fewer than 20 became too small to be printed: it stays blank.
    last, over = count.ffill(axis=1), count.bfill(axis=1).isna()
    whole = last.fillna(0).mask(over, 0).mask(over & last.lt(20))
    whole[1998] = whole[1998].mask(count[1998].isna(), whole[1999])              # codes that the file of 1998 leaves out and that of 1999 has again

    # In 2002 and 2003 the Census did not know the newest codes yet, and put firms there under 99999, "no known ZIP code". So a straight line is drawn
    # from 2001 to 2004 for each group of codes between which numbers moved in these three years, if one of them was unknown.
    label = find_pools(whole[[2001, 2004, 2005, 2006]], near, 20, 3)[0][0]
    unknown = whole[2003].lt(whole[2004] / 5) & whole[2004].ge(10) | whole[2001].ge(20) & whole[2002].eq(0)
    hole = (np.bincount(label, unknown)[label] > 0) & (np.bincount(label)[label] > 1)
    size = (jobs / count).interpolate(axis=1, limit_direction="both")            # jobs per business, also where the jobs are hidden
    for t in (whole, count, size):
        t.loc[hole, [2002, 2003]] = np.nan
        t.loc[hole, 2001:2004] = t.loc[hole, 2001:2004].interpolate(axis=1, limit_area="inside")
    jobs.loc[hole, [2002, 2003]] = (size * count).loc[hole, [2002, 2003]]
    print(f"    2002 and 2003 filled in for {hole.sum():,} ZIP codes")

    together = [*zip(np.flatnonzero(hole), pd.Series(range(len(whole))).groupby(label).transform("min")[hole])]          # each with the first of its group
    pools = find_pools(whole, near, 20, 3, dict.fromkeys(range(ZBP_YEARS.index(2001), ZBP_YEARS.index(2004)), together))
    return [to_places(in_todays_borders(np.log(count), change(whole, pools), pools), weights, "businesses"),
            to_places(in_todays_borders(np.log(jobs), change((size * whole).mask(whole.eq(0), 0), pools), pools), weights, "jobs")]


def _one_year_only(count: pd.DataFrame) -> pd.DataFrame:
    """Households do not come and go for one year: a quarter more or a fifth less than the year before, and then back to within a tenth."""
    before, after = count.shift(axis=1), count.shift(-1, axis=1)
    return before.ge(300) & np.log(after / before).abs().lt(0.1) & np.log(count / before).abs().gt(np.log(1.25))


def _tax_returns(weights: pd.DataFrame, middles: pd.DataFrame) -> list[pd.DataFrame]:
    d = _files("irs", [y for y in IRS_YEARS if y != 2007])
    office = _files("zbp", ZBP_YEARS).drop_duplicates("zip", keep="last").set_index("zip")["name"]
    count, income = _wide(d, "returns"), 1000 * _wide(d, "agi")
    near = _nearest(count.max(axis=1), middles, office, 150)
    income = (income / count).where(income >= 5_000 * count)
    odd = _one_year_only(count)
    count, income = count.mask(odd), income.mask(odd)
    print(f"    {odd.to_numpy().sum()} numbers of tax returns that stood out for one year left blank")
    for code, (year, old) in LATE.items():
        before, old = count.columns[count.columns.get_loc(year) - 1], old.split()
        count.at[code, year] = np.nan_to_num(count.at[code, before]) + (count.loc[old, before] - count.loc[old, year].fillna(0)).sum()
        income.at[code, year] = income.loc[[code, old[0]], year].bfill().iloc[0]
        for t in (count, income):
            t.loc[code, year:] = t.loc[code, year:].interpolate(limit_area="inside")

    whole = count.ffill(axis=1).fillna(0).mask(count.bfill(axis=1).isna())       # zero before a code came up, blank once it is no longer printed
    closed = whole.index.isin(" ".join(old for _, old in LATE.values()).split())
    whole[closed] = whole[closed].fillna(0)
    cut = [(whole.index.get_loc("88081"), whole.index.get_loc("88021"))]         # Chaparral, New Mexico: the middles of the two areas lie 54 km apart
    pools = find_pools(whole, near, 300, 5, {whole.columns.get_loc(2002) - 1: cut})
    total = (income.interpolate(axis=1, limit_area="inside") * whole).mask(whole.eq(0), 0)
    return [to_places(in_todays_borders(np.log(count), change(whole, pools), pools), weights, "returns"),
            to_places(in_todays_borders(np.log(income), change(total, pools) - change(whole.where(total.notna()), pools), pools), weights, "income_per_return")]


def build() -> pd.DataFrame:
    weights = pd.read_parquet(WEIGHTS)
    weights = weights[weights["unit"].eq("zip")]
    middles = pd.read_csv(DIR / "middles.csv.gz", dtype={"zip": str}).set_index("zip")
    rent = np.log(_wide(pd.read_csv(DIR / "rent.csv.gz", dtype={"zip": str}), "rent"))
    with np.errstate(divide="ignore", invalid="ignore"):
        t = pd.concat([*_tax_returns(weights, middles), *_businesses(weights, middles), to_places(rent, weights, "rent")])
    t = t.sort_values(["measure", "gov_id", "year"], ignore_index=True)
    assert t["value"].notna().all() and not t.duplicated(["gov_id", "year", "measure"]).any()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    t.to_parquet(OUT, index=False)
    return t


if __name__ == "__main__":
    {"fetch": fetch, "build": build}[sys.argv[1]]()
