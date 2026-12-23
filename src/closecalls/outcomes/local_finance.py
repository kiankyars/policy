"""Local government finances: what each county, city, town and township raised, spent and owed, by year.

    python -m closecalls.outcomes.local_finance fetch|build|check|dates

Two Census Bureau sources, joined between 2011 and 2012 (both cover 2012, which is how the join is checked):
  historical database   1967 and 1970-2012, one row per government and year, one column per item
  unit files            2012-2024, one file per year, one row per government and item code
Amounts are thousands of dollars in both, dollars in the panel.

`year` is the Census survey year Y: the fiscal year that ended between 1 July of Y-1 and 30 June of Y. For a town whose
books close in December that is calendar year Y-1. `fiscal_year`, the calendar year in which the fiscal year ended, is
the one to use for deciding what came before and after an event.
"""
from __future__ import annotations

import calendar
import io
import itertools
import re
import subprocess
import sys
import time
import zipfile

import duckdb
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.csv as pacsv

from closecalls.geo import GOVS, RAW, place_keys
from closecalls.prices import monthly

SRC = RAW / "census_govfin"
OUT = GOVS.parent / "outcomes"
PANEL, IMPUTED, UNLINKED = (OUT / f"local_finance{s}" for s in (".parquet", "_imputed.parquet", "_unlinked.csv"))
FETCH = RAW.parents[1] / "src" / "closecalls" / "fetch.sh"
WEB = "https://www2.census.gov/programs-surveys/gov-finances"
HIST_YEARS = [1967, *range(1970, 2012)]
UNIT_YEARS = range(2012, 2025)
FULL_CENSUS = range(1972, 2025, 5)      # 1967 was a census too, but this file holds only a sample of it
KIND = {"1": "county", "2": "municipality", "3": "township"}


def files() -> list[tuple[str, object]]:
    """(web address, where it goes) for everything the build and the checks read."""
    old = "datasets/{0}/public-use-datasets/"
    unit = {2012: old + "2012_Individual_Unit_File.zip", 2013: old + "2013-individual-unit-file-revised.zip",
            2014: old + "2014-individual-unit-file.zip", 2015: old + "2015-individual-unit-file.zip",
            2016: old + "2016_Individual_Unit_file.zip", 2023: "tables/2023/2023_Individual_Unit_Files.zip",
            2024: "tables/2024/2024_Individual_Unit_Files.zip"}
    f = [(f"{WEB}/datasets/historical/_IndFin_1967-2012.zip", SRC / "IndFin_1967-2012.zip"),
         (f"{WEB}/data/PID_to_GID_Crosswalk.zip", SRC / "PID_to_GID_Crosswalk.zip")]
    f += [(f"{WEB}/" + unit.get(y, "tables/{0}/{0}_Individual_Unit_File.zip").format(y), SRC / f"unit_{y}.zip")
          for y in UNIT_YEARS]
    f += [(f"{WEB}/tables/{p}", SRC / "published" / p.split("/")[-1]) for p in
          ("2007/summary-tables/07slsstab2a.xls", "2007/summary-tables/07slsstab2b.xls",
           "2012/summary-tables/12slsstab2a.xlsx", "2012/summary-tables/12slsstab2b.xlsx", "2017/17slsstab2.xlsx")]
    changes = "2022/Summary%20of%20Content%20Changes%20for%20State%20and%20Local%20Government%20Finance%20Surveys.pdf"
    f += [(f"{WEB}/tables/{p}", SRC / "docs" / n) for p, n in
          (("2022/2022_methodology.pdf", "2022_methodology.pdf"), ("2024/2024_methodology.pdf", "2024_methodology.pdf"),
           (changes, "2022_content_changes.pdf"))]
    # A second copy of the price index, to check the one in prices.py.
    f += [("https://api.worldbank.org/v2/country/USA/indicator/FP.CPI.TOTL?format=json&per_page=100",
           RAW / "cpi_u" / "worldbank_us_cpi_annual.json")]
    return f


def download(wanted: list[tuple[str, object]]):
    failed = []
    for url, out in wanted:
        if out.exists():
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        r = subprocess.run(["bash", str(FETCH), url, str(out)], capture_output=True, text=True, check=False)
        print(out.name, (r.stdout + r.stderr).strip(), flush=True)
        if r.returncode:
            failed.append(url)
        time.sleep(1.5)
    if failed:
        sys.exit("not downloaded:\n" + "\n".join(failed))


def fetch():
    download(files())


# Panel column: (columns of the historical database, item codes of the unit files). A single letter stands for every code
# beginning with it. Money held for pensions and other insurance trusts is left out of both, because the unit files
# stopped carrying it in 2017. Current spending on a function is direct spending less capital outlay.
MONEY = {
    "rev_total": ("General Revenue + Liquor Stores Revenue + Total Utility Revenue", "A B C D T U"),
    "rev_own": ("Gen Rev-Own Sources + Liquor Stores Revenue + Total Utility Revenue", "A T U"),
    "rev_state_aid": ("Total State IG Revenue", "C"),
    "taxes_total": ("Total Taxes", "T"),
    "property_tax": ("Property Tax", "T01"),
    "sales_tax": ("Total Gen Sales Tax", "T09"),
    "exp_total": ("General Expenditure + Liquor Stores-Tot Exp + Total Util-Total Exp", "E F G I J L M"),
    "exp_current": ("Total Current Oper", "E"),
    "exp_capital": ("Total Capital Outlays", "F G"),
    "exp_interest": ("Total Interest on Debt", "I"),
    "exp_to_governments": ("Total IG Expenditure", "L M"),
    "police_current": ("Police Prot-Direct Exp - Police Prot-Cap Outlay", "E62"),
    "police_capital": ("Police Prot-Cap Outlay", "F62 G62"),
    "fire_current": ("Fire Prot-Direct Exp - Fire Prot-Cap Outlay", "E24"),
    "fire_capital": ("Fire Prot-Cap Outlay", "F24 G24"),
    "highways_current": ("Total Highways-Dir Exp - Total Highways-Cap Out", "E44 E45"),
    "highways_capital": ("Total Highways-Cap Out", "F44 G44 F45 G45"),
    "parks_current": ("Parks & Rec-Direct Exp - Parks & Rec-Cap Outlay", "E61"),
    "parks_capital": ("Parks & Rec-Cap Outlay", "F61 G61"),
    "libraries_current": ("Libraries-Direct Exp - Libraries-Cap Outlay", "E52"),
    "libraries_capital": ("Libraries-Cap Outlay", "F52 G52"),
    "sewerage_current": ("Sewerage-Direct Expend - Sewerage-Cap Outlay", "E80"),
    "sewerage_capital": ("Sewerage-Cap Outlay", "F80 G80"),
    "solid_waste_current": ("SW Mgmt-Direct Expend - SW Mgmt-Capital Outlay", "E81"),
    "solid_waste_capital": ("SW Mgmt-Capital Outlay", "F81 G81"),
    "water_current": ("Water Util-Total Exp - Water Util-Inter Exp - Water Util-Cap Outlay", "E91"),
    "water_capital": ("Water Util-Cap Outlay", "F91 G91"),
    "health_hospitals_current": (("Health-Direct Expend - Health-Capital Outlay + Total Hospital-Dir Exp"
                                  " - Total Hospital-Cap Out"), "E32 E36"),
    "health_hospitals_capital": ("Health-Capital Outlay + Total Hospital-Cap Out", "F32 G32 F36 G36"),
    # finance, courts, central staff and public buildings
    "administration_current": (("Fin Admin-Direct Exp - Fin Admin-Cap Outlay + Judicial-Direct Expend - Judicial-Cap Outlay"
                                " + Cen Staff-Direct Exp - Cen Staff-Cap Outlay + Gen Pub Bldg-Total Exp"
                                " - Gen Pub Bldg-Cap Out"), "E23 E25 E29 E31"),
    "administration_capital": ("Fin Admin-Cap Outlay + Judicial-Cap Outlay + Cen Staff-Cap Outlay + Gen Pub Bldg-Cap Out",
                               "F23 G23 F25 G25 F29 G29 F31 G31"),
    "education_current": ("Total Educ-Direct Exp - Total Educ-Assist & Sub - Total Educ-Cap Outlay", "E12 E16 E18"),
    "education_capital": ("Total Educ-Cap Outlay", "F12 G12 F16 G16 F18 G18"),
    # Debt issued on behalf of private users (hospitals, factories) is repaid by them, and left the survey in 2022.
    "debt_outstanding": ("Total Debt Outstanding - LTD Out-Private Purp", "49U 64V"),
    "debt_issued": ("Total LTD Issued - LTD Iss-Private Purp", "29U"),
    "private_debt_outstanding": ("LTD Out-Private Purp", "44T"),
    "private_debt_issued": ("LTD Iss-Private Purp", "24T"),
}
COLS = list(MONEY)
ASIDE = {"debt_repaid": ("Total LTD Retired - LTD Ret-Private Purp", "39U")}     # read for debt_gap(), not kept in the panel
SHARES = {"imputed_share_rev": "rev_total", "imputed_share_exp": "exp_total", "imputed_share_debt": "debt_outstanding"}


# ---- reading the two sources ---------------------------------------------------------------------------------------

def _member(z: zipfile.ZipFile, key: str) -> bytes:
    hits = [n for n in z.namelist() if key.lower() in n.lower()]
    if len(hits) != 1:
        raise ValueError(f"{key}: {hits}")
    return z.read(hits[0])


def _terms(formula: str) -> list[tuple[int, str]]:
    parts = re.split(r" ([+-]) ", formula)
    return [(1, parts[0])] + [(1 if s == "+" else -1, c) for s, c in zip(parts[1::2], parts[2::2])]


REPORTED = set("ACEFKORTUVWY")          # letters after the year from 2001 on; every other letter is some kind of estimate


def _hist_status(year: int, code: pd.Series, flag: pd.Series, zero: pd.Series) -> np.ndarray:
    """What the historical database says about where a record's numbers came from."""
    letters = code.str.extract(r"([A-Za-z]+)")[0].fillna("").str.upper()
    digits = code.str.extract(r"(\d+)")[0].fillna("")
    this_year = digits == f"{year % 100:02d}"
    est = ~letters.isin(["", "DD", "BB", "GG", "NN", "CC", *REPORTED])
    return np.select(
        [zero.eq("1") | letters.isin(["NN", "GG"]),
         flag.eq("1") | est & (year < 2002),
         est,                                               # an estimate code, yet at least one item was reported
         letters.eq("CC") | letters.eq("") & digits.ne("") & ~this_year,
         letters.eq("BB") | letters.eq("") & digits.eq("")],
        ["no_data", "imputed", "partly_imputed", "earlier_year", "unknown"], "reported")


TEXT = ["Type Code", "Name", "FYEndDate", "YearofData", "YearPop", "ZeroData", "Imputed Record"]


def _hist_columns(year: int, want: set[str]) -> pd.DataFrame:
    """These columns of the historical database for counties, municipalities and townships, by census id."""
    z = zipfile.ZipFile(SRC / "IndFin_1967-2012.zip")
    d = None
    for part in "abc":                                      # each year is split by column into three files
        raw = _member(z, f"IndFin{year % 100:02d}{part}.txt")
        header = pd.read_csv(io.BytesIO(raw), nrows=0, encoding="latin1").columns
        cols = [c for c in header if c == "ID" or c in want or (part == "a" and c in TEXT)]
        bad = []
        t = pacsv.read_csv(
            io.BytesIO(raw), read_options=pacsv.ReadOptions(encoding="latin1"),
            parse_options=pacsv.ParseOptions(invalid_row_handler=lambda r, bad=bad: bad.append(r) or "skip"),
            convert_options=pacsv.ConvertOptions(
                include_columns=cols, null_values=["", "."], strings_can_be_null=False,
                column_types={c: pa.string() if c in ["ID", *TEXT] else pa.float64() for c in cols})).to_pandas()
        if len(bad) > 1:                                    # one broken special-district row in 2012, nothing else
            raise ValueError(f"{year}{part}: {len(bad)} unreadable rows")
        t["ID"] = t["ID"].str.strip()
        t = t[t["ID"].str[2].isin(list(KIND))].set_index("ID")
        d = t if d is None else d.join(t, how="left", validate="1:1")
    missing = want - set(d.columns)
    if missing:
        raise ValueError(f"{year}: columns not found: {missing}")
    for c in TEXT:
        d[c] = d[c].astype(str).str.strip()
    return d


def historical(year: int) -> pd.DataFrame:
    """One year of the historical database, in dollars."""
    d = _hist_columns(year, {"Population"} | {c for formula, _ in (MONEY | ASIDE).values() for _, c in _terms(formula)})
    out = pd.DataFrame({
        "census_id": d.index, "year": year, "source": "historical", "census_type": d["Type Code"].map(KIND).to_numpy(),
        "name": d["Name"].to_numpy(), "population": d["Population"].to_numpy(),
        "population_year": pd.to_numeric(d["YearPop"], errors="coerce").to_numpy(), "fye": d["FYEndDate"].to_numpy(),
        "status": _hist_status(year, d["YearofData"], d["Imputed Record"], d["ZeroData"])})
    for c, (formula, _) in (MONEY | ASIDE).items():
        out[c] = 1000 * sum(sign * d[name] for sign, name in _terms(formula)).to_numpy()
    if year < 1982:                                         # not split out before then: part of total debt
        out[["private_debt_outstanding", "private_debt_issued"]] = np.nan
    return out


def unit_file(year: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """One yearly unit file, in dollars, and a table of the same shape: the share of each amount that Census imputed."""
    z = zipfile.ZipFile(SRC / f"unit_{year}.zip")
    old = year <= 2016                                      # the government id was 14 characters, then 12
    w = 14 if old else 12

    def lines(key):
        return pa.table({"l": [x.rstrip("\r") for x in _member(z, key).decode("latin1").split("\n") if x.strip()]})

    con = duckdb.connect(config={"threads": 2, "memory_limit": "1500MB"})
    con.register("raw", lines("FinEstDAT"))
    con.execute(f"""create temp table item as select substr(l,1,{w}) id, substr(l,{w + 1},3) item,
        1000 * cast(trim(substr(l,{w + 4},12)) as bigint) amt, trim(substr(l,{w + 20})) flag
        from raw where substr(l,3,1) in ('1','2','3') and regexp_full_match(substr(l,1,{w}), '[0-9]+')""")
    con.unregister("raw")
    codes = [r[0] for r in con.sql("select distinct item from item").fetchall()]
    odd = [c for c in codes if c[0] not in "ABCDEFGIJLMTUWXYZ" and c[2] not in "TUV"]
    if odd:
        raise ValueError(f"{year}: item codes this module does not know: {odd}")
    pairs = [(code, col) for col, (_, pats) in (MONEY | ASIDE).items() for p in pats.split() for code in codes
             if code == p or (len(p) == 1 and code[0] == p)]
    con.register("m", pd.DataFrame(pairs, columns=["item", "col"]))
    s = con.sql("""select id, col, sum(amt) amt,
        coalesce(sum(abs(amt)) filter (flag = 'I'), 0) / nullif(sum(abs(amt)), 0) imp
        from item join m using (item) group by all""").df()
    ids = con.sql("select distinct id from item").df()["id"]
    amt = s.pivot(index="id", columns="col", values="amt").reindex(index=ids, columns=[*COLS, *ASIDE]).fillna(0.0)
    imp = s.pivot(index="id", columns="col", values="imp").reindex(index=ids, columns=COLS)
    if year >= 2022:
        amt[["private_debt_outstanding", "private_debt_issued"]] = np.nan

    n = w + 1                                               # directory of names, codes, population, year end
    con.register("raw", lines(f"Fin_{'GID' if old else 'PID'}_{year}.txt"))
    st, place, pop, fye = (n + 99, n + 104, n + 109, n + 133) if old else (1, n + 99, n + 104, n + 128)
    cty = n + 101 if old else 4
    who = con.sql(f"""select substr(l,1,{w}) id, trim(substr(l,{n},64)) "name", substr(l,{st},2) st, substr(l,{cty},3) cty,
        substr(l,{place},5) place, try_cast(trim(substr(l,{pop},9)) as double) population,
        try_cast(trim(substr(l,{pop + 9},2)) as int) population_year, trim(substr(l,{fye},4)) fye from raw""").df()
    who = who.set_index("id").reindex(ids)
    share = imp[list(SHARES.values())].set_axis(list(SHARES), axis=1)
    known = share.notna().any(axis=1)
    out = pd.DataFrame({
        "census_id": ids.str[:9] if old else ids.str[6:], "year": year, "source": "unit", "census_type": ids.str[2].map(KIND),
        "status": np.select([~known, (share.fillna(1) == 1).all(axis=1), (share.fillna(0) == 0).all(axis=1)],
                            ["no_data", "imputed", "reported"], "partly_imputed")})
    out = pd.concat([out.set_index(ids), who, share, amt], axis=1).reset_index(drop=True)
    return out, imp.reset_index(drop=True)


# ---- whose record is it ----------------------------------------------------------------------------------------------

# Census ids of one place whose county changed, so that a name-and-county match cannot find it: Broomfield, Colorado.
SAME_PLACE = {"062007701": "M0809280"}
# And one id given to two places: in 1967 it was the old Juneau borough's, and since 2008 it is Skagway's.
OTHER_PLACE = [("021028028", 1967)]


def _codes() -> tuple[dict, dict, dict]:
    """Census id -> PID (the id used since 2017), census county -> FIPS county, census id -> FIPS place."""
    z = zipfile.ZipFile(SRC / "PID_to_GID_Crosswalk.zip")
    rows = _member(z, "PID_GID_Crosswalk.txt").decode("latin1").splitlines()
    pid = {r[7:16]: r[:6] for r in rows if r[16:21] == "00000"}
    z = zipfile.ZipFile(SRC / "IndFin_1967-2012.zip")
    county, place = {}, {}
    for y in (2007, 2012):
        t = pd.read_excel(io.BytesIO(_member(z, f"GOVS_to_FIPS_Codes_State_&_County_{y}.xls")), sheet_name="County Codes",
                          header=None, dtype=str).fillna("")
        for r in t.itertuples(index=False):
            if re.fullmatch(r"\d{5}", r[1]) and r[3] != "000":
                county[r[1]] = r[5] + (r[7] or r[6])
    for y in (2002, 2012):
        t = pd.read_excel(io.BytesIO(_member(z, f"GOVS_ID_to_FIPS_Place_Codes_{y}.xls")), header=None, dtype=str).fillna("")
        for r in t.itertuples(index=False):
            if re.fullmatch(r"\d{9}", r[1]):
                place[r[1]] = r[8] + r[10]
    return pid, county, place


def link(rows: pd.DataFrame) -> pd.DataFrame:
    """Add gov_id and linked_by to records that carry census_id, year, name, population and, where known, FIPS codes.

    pid            the census id is the one in the list of governments
    code           not in the list, but its FIPS code is: the town that became the city now holding the code
    same_place     no such code, but a government of the same name and similar size in the same county replaced it
    not_in_list    has a FIPS code but no longer exists; keeps an id built from that code
    A record linked by code or same_place is used only for years before the listed government's own first record.
    "Replaced" means the listed one was missing from the full count of 1972 and the other stopped when it appeared, so a
    township that lives on beside a village of the same name is never given the village's id.
    """
    pid, county, place = _codes()
    moved = {pid.get(k, k): v for k, v in SAME_PLACE.items()}
    govs = pd.read_parquet(GOVS)
    govs = govs[govs["kind"] != "school_district"]
    by_pid = govs.dropna(subset=["census_pid6"]).set_index("census_pid6")["gov_id"].to_dict()
    listed = {g.gov_id: set(place_keys(g.name)) for g in govs.itertuples()}

    r = rows[["census_id", "year", "census_type", "name", "population", "st", "cty", "place"]].copy()
    r["unit"] = r["census_id"].where(r["census_id"].str.len() == 6, r["census_id"].map(pid)).fillna(r["census_id"])
    old = r["census_id"].str.len() == 9
    cc = r["census_id"].where(old).str[:2] + r["census_id"].where(old).str[3:6]
    r["county"] = (r["st"] + r["cty"]).where(r["st"].notna(), cc.map(county))
    code = ("M" + r["st"] + r["place"]).where(r["st"].notna(), "M" + r["census_id"].map(place))
    r["code"] = code.where(r["census_type"] != "county", "C" + r["county"])
    r = r.sort_values(["unit", "year"])
    u = r.groupby("unit").agg(type=("census_type", "last"), name=("name", "last"), county=("county", "last"),
                              code=("code", "last"), y0=("year", "min"), y1=("year", "max"),
                              pop0=("population", "first"), pop1=("population", "last"))

    u["gov_id"] = u.index.map(by_pid)
    u["linked_by"] = np.where(u["gov_id"].notna(), "pid", None)
    own = u.dropna(subset=["gov_id"]).set_index("gov_id")
    names: dict[tuple, list[str]] = {}
    for g in govs[govs["kind"] != "county"].itertuples():
        for k in place_keys(g.name):
            names.setdefault((g.county_fips, k), []).append(g.gov_id)

    u["until"] = 9999
    for x in u[u["gov_id"].isna()].itertuples():
        hit, how = moved.get(x.Index), "same_place"
        # Census reused some county codes (Anchorage's became Yakutat's), so there the name must agree as well.
        if hit is None and x.code in listed and (x.type != "county" or listed[x.code] & set(place_keys(x.name))):
            hit, how = x.code, "code"
        elif hit is None and x.type != "county":
            found = next((names[x.county, k] for k in place_keys(x.name) if (x.county, k) in names), [])
            found = [g for g in found if g in own.index and own.at[g, "y0"] > max(x.y0, 1972)
                     and x.y1 <= own.at[g, "y0"] + 2 and 0.5 <= own.at[g, "pop0"] / max(x.pop1, 1) <= 2]
            hit = found[0] if len(found) == 1 else None
        if hit is not None:
            u.at[x.Index, "until"] = own.at[hit, "y0"] if hit in own.index else 9999
        elif isinstance(x.code, str) and x.code not in listed:
            hit, how = x.code, "not_in_list"
        if hit is not None:
            u.at[x.Index, "gov_id"], u.at[x.Index, "linked_by"] = hit, how
    r = r.join(u[["gov_id", "linked_by", "until"]], on="unit")
    late = r["year"] >= r["until"]
    other = pd.MultiIndex.from_frame(r[["census_id", "year"]]).isin(OTHER_PLACE)
    r.loc[late | other, ["gov_id", "linked_by"]] = None
    return rows.join(r[["gov_id", "linked_by"]])


# ---- dates and prices ------------------------------------------------------------------------------------------------

def _month_day(fye: pd.Series, year: pd.Series) -> pd.Series:
    """Fiscal year end as month*100+day. Unusable codes ('BBBB', '0001', '1069', '8236') become missing."""
    s = fye.fillna("").astype(str).str.strip()
    n = pd.to_numeric(s.where(s.str.fullmatch(r"\d{1,4}")), errors="coerce")
    month_only = year.between(1973, 1976) & n.between(2, 12)        # a lone 1 is a filler code, not January
    n = n.where(~month_only, n * 100 + 31)
    n = n.where(~n.between(101, 115), 1231)                 # closed on 1 to 15 January: the year before's books
    month, day = n // 100, n % 100
    return n.where(month.between(1, 12) & day.between(1, 31))


# Census did not ask for the year-end date every year. It copied it from a directory whose dates change only at these
# years in the data (at each, 5 to 20% of governments get a new month; in other years almost none, and none after 2012).
REFRESHED = [1972, 1977, 1987, 1991, 2000, 2012]
# Dates that the state's own accounts show to be wrong: first and last survey year, and the month the books really close in.
# In each case three or more records match the state's figures to 0.2% for the neighbouring year, and none for the same year.
CLOSES_IN = [
    ("M3673000", 1995, 2011, 6), ("M3680186", 1995, 2024, 5), ("M3600408", 2000, 2011, 12),     # Syracuse, West Hampton Dunes, Airmont
    ("M3635969", 2002, 2011, 12), ("M3639853", 2023, 2024, 12), ("M4214224", 2012, 2024, 12),   # Hudson, Kiryas Joel, Clifford PA
    ("M0636000", 2003, 2009, 9), ("M0636000", 2018, 2024, 6), ("M0622412", 2021, 2024, 6),      # Huntington Beach, El Segundo
    ("M0636546", 2003, 2009, 9), ("M0643000", 2003, 2009, 9), ("M0646492", 2003, 2024, 6),      # Inglewood, Long Beach, Maywood
    ("M0613294", 2012, 2024, 6), ("M0650398", 2012, 2024, 6)]                                   # Chowchilla, National City
# Here the month is right, but the record holds the books of the year before.
YEAR_BEHIND = [("M4260000", 2014, 2024), ("M3616628", 2012, 2024), ("M3639853", 2021, 2022),       # Philadelphia, Cobleskill, Kiryas Joel
               ("M0636000", 2007, 2009), ("M0636546", 2007, 2009), ("M0643000", 2006, 2009)]       # the September cities of California


def add_dates(d: pd.DataFrame) -> pd.DataFrame:
    """fy_end, fiscal_year (the calendar year it falls in), and fy_end_sure.

    A month that differs at the directory's next refresh may have been out of date for years: fy_end_sure is False. It is
    also False where the record has no usable date and the nearest one is filled in. Changes after 2012 cannot be seen.
    """
    d = d.sort_values(["gov_id", "year"], ignore_index=True)
    md = _month_day(d["fye"], d["year"])
    g = md.groupby(d["gov_id"])
    filled = g.bfill().fillna(g.ffill())
    era = pd.Series(np.searchsorted(REFRESHED, d["year"], side="right"), index=d.index, name="era")
    months = (md // 100).groupby([d["gov_id"], era]).last().unstack()
    after = months.shift(-1, axis=1).bfill(axis=1).stack().rename("after")
    after = d[["gov_id"]].assign(era=era).join(after, on=["gov_id", "era"])["after"]
    d["fy_end_sure"] = md.notna() & (after.isna() | (after == md // 100))
    rows = lambda gov, first, last: d["gov_id"].eq(gov) & d["year"].between(first, last)
    for gov, first, last, month in CLOSES_IN:
        filled[rows(gov, first, last)] = month * 100 + 31
        d.loc[rows(gov, first, last), "fy_end_sure"] = True
    month, day = filled // 100, filled % 100
    y = d["year"] - (month >= 7)
    for place in YEAR_BEHIND:
        y[rows(*place)] -= 1
    ok = filled.notna()
    last = [calendar.monthrange(int(a), int(b))[1] for a, b in zip(y[ok], month[ok])]
    d.loc[ok, "fy_end"] = pd.to_datetime(pd.DataFrame(
        {"year": y[ok], "month": month[ok], "day": np.minimum(day[ok], last)}).astype(int))
    d["fiscal_year"] = d["fy_end"].dt.year.astype("Int16")
    # A corrected date can put two records in one calendar year. The earlier one, whose date was stale, loses its label,
    # so gov_id and fiscal_year also identify a record.
    clash = d.duplicated(["gov_id", "fiscal_year"], keep="last") & d["fiscal_year"].notna()
    d.loc[clash, "fiscal_year"] = pd.NA
    return d.drop(columns="fye")


def add_prices(d: pd.DataFrame) -> pd.DataFrame:
    """cpi_u is the average of calendar year `year`; cpi_u_fiscal_year is that of the 12 months ending at fy_end."""
    m = monthly()                                           # October 2025 was never published, so 11 months will do
    y = m.groupby(m.index.year).agg(["mean", "size"])
    d["cpi_u"] = d["year"].map(y["mean"].where(y["size"] >= 11)).round(3)
    trailing = m.asfreq("M").rolling(12, min_periods=11).mean().round(3)
    d["cpi_u_fiscal_year"] = d["fy_end"].dt.to_period("M").map(trailing).astype(float)
    return d


# ---- build -------------------------------------------------------------------------------------------------------------

def beside(v: pd.Series, d: pd.DataFrame, ends: bool = True) -> tuple[pd.Series, pd.Series]:
    """The amounts in a place's records before and after each one. A first or last record has only one of them: with `ends`
    it stands for both if it is within five years, the time between full counts. `d` must be in order of year."""
    year, gov = d.loc[v.index, "year"].astype(float), d.loc[v.index, "gov_id"]
    before, after = v.groupby(gov).shift(1), v.groupby(gov).shift(-1)
    if not ends:
        return before, after
    since, until = year.groupby(gov).diff(), -year.groupby(gov).diff(-1)
    return before.fillna(after.where(until <= 5)), after.fillna(before.where(since <= 5))


def suspect(d: pd.DataFrame, wrong: pd.Series | None = None) -> pd.Series:
    """Likely errors in the source. One of revenue and spending is zero while the other is over $100,000, so half of the form
    is missing. Or one of them is ten times, or a tenth of, both the record before and the one after; five times is enough
    if it is also five times, or a fifth of, the other one, except that a fivefold rise of revenue alone is often a real
    grant or sale. A building project is not an error: a village that builds a water plant does spend ten times its usual
    budget. So a high record passes if, without capital outlay, it is within three times its neighbours, and the year's
    revenue and the place's debt cover three quarters of the spending. Taxes of ten times or a fifth of both neighbours count
    too, but only between two records, because a vote can change them for good. No record is judged by one that failed, or by
    those in `wrong`."""
    out = d["rev_total"].eq(0) & (d["exp_total"] > 1e5) | d["exp_total"].eq(0) & (d["rev_total"] > 1e5)
    project = pd.Series(False, index=d.index)
    if {"exp_capital", "debt_issued", "debt_outstanding"} <= set(d.columns):
        debt = np.maximum(d["debt_issued"].fillna(0), d["debt_outstanding"].fillna(0))
        project = d["rev_total"] + debt >= 0.75 * d["exp_total"]
    for c, other in (("rev_total", "exp_total"), ("exp_total", "rev_total")):
        v = (d[c] if wrong is None else d[c].mask(wrong)).dropna()
        for ends in (False, True):              # first and last records come second, so that none is judged by a bad one
            a, b = beside(v, d, ends)
            hi, lo, o = np.maximum(a, b), np.minimum(a, b), d.loc[v.index, other]
            high = (v > 1e5) & ((v > 10 * hi) | (v > 5 * hi) & (v > 5 * o) & (c == "exp_total"))
            low = (lo > 1e5) & ((10 * v < lo) | (5 * v < lo) & (5 * v < o))
            if project.any():
                built = project[v.index] & (v - d.loc[v.index, "exp_capital"] <= 3 * hi)
                out |= (high & ~built | low).reindex(d.index, fill_value=False)
            else:
                out |= (high | low).reindex(d.index, fill_value=False)
            v = v[~(high | low)]
    v = d["taxes_total"].mask(out if wrong is None else out | wrong).dropna()
    a, b = beside(v, d, ends=False)
    odd = (v > 1e5) & (v > 10 * np.maximum(a, b)) | (np.minimum(a, b) > 1e5) & (5 * v < np.minimum(a, b))
    return out | odd.reindex(d.index, fill_value=False)


def fallen(d: pd.DataFrame) -> pd.Series:
    """Errors that last for years, which the records before and after cannot show: Pinal County, Arizona, goes from $384
    million of revenue in 2022 to $9 million in 2023 and 2024. A place of 1,000 people or more has under a fifth of what
    similar places have per head that year (same kind, size and state), and under a fifth of its own usual amount: the median
    of its last three records that are not so low, the newest at most ten years old. A county that sells its hospital falls as
    far, but not below its peers. Only the past counts, so that growth after a vote cannot make the year before look wrong."""
    out = pd.Series(False, index=d.index)
    size = pd.cut(d["population"], [0, 500, 2500, 10_000, 50_000, np.inf], labels=False)
    like = [d["year"], d["census_type"], size, d["gov_id"].str[1:3]]
    for c in ("rev_total", "exp_total"):
        v = d[c].where(d[c] > 0)
        head = v / d["population"]
        usual = pd.Series(np.nan, index=d.index)
        for n in (4, 3):
            g = head.groupby(like[:n])
            usual = usual.fillna(g.transform("median").where(g.transform("count") >= 10))
        low = 5 * head < usual
        ok = v[~low].dropna()
        own = ok.groupby(d.loc[ok.index, "gov_id"]).rolling(3, min_periods=1).median().droplevel(0)
        own = own.reindex(d.index).groupby(d["gov_id"]).ffill()
        when = d["year"].astype(float).where(d.index.isin(ok.index)).groupby(d["gov_id"]).ffill()
        out |= low & (5 * v < own) & (own > 1e5) & (d["year"] - when <= 10) & (d["population"] >= 1000)
    return out


def shared(d: pd.DataFrame) -> pd.Series:
    """One place's form under two names, as for the two Union Townships of New Jersey in 2004: in the same year at least seven
    in ten of eight or more amounts are equal, two of the totals among them. One of the two is wrong and the file cannot say
    which, so both count."""
    s = d[d["rev_total"] > 1e5].reset_index(names="row")
    amounts, both = s[COLS].fillna(0).to_numpy(), set()
    for pair in (["rev_total", "taxes_total"], ["rev_total", "exp_total"], ["exp_total", "exp_current"]):
        twice = s[s.duplicated(["year", *pair], keep=False) & (s[pair] > 0).all(axis=1)]
        for rows in twice.groupby(["year", *pair]).groups.values():
            for i, j in itertools.combinations(rows, 2):
                a, b = amounts[i], amounts[j]
                some = (a != 0) | (b != 0)
                if some.sum() >= 8 and ((a == b) & some).sum() >= 0.7 * some.sum():
                    both |= {s.at[i, "row"], s.at[j, "row"]}
    return pd.Series(d.index.isin(both), index=d.index)


def cut_short(d: pd.DataFrame) -> pd.Series:
    """Part of the form is missing: neither taxes nor state aid, though the records before and after have both; or nothing
    for police, fire, highways and administration, though those have at least two of the four."""
    s = d[d["rev_total"].notna()]
    around = lambda c: np.minimum(*beside(s[c], s)) > 0
    money = s["taxes_total"].eq(0) & s["rev_state_aid"].eq(0) & around("taxes_total") & around("rev_state_aid")
    four = [f"{f}_current" for f in ("police", "fire", "highways", "administration")]
    work = s[four].eq(0).all(axis=1) & (sum(around(c).astype(int) for c in four) >= 2)
    return (money | work).reindex(d.index, fill_value=False)


def repeats(d: pd.DataFrame) -> pd.Series:
    """Records that are an older year used again: the same revenue, taxes and spending as the last usable one, to the dollar,
    or at least two thirds of eight or more amounts over $20,000. Below $100,000 of revenue the same few round numbers can
    come up twice by chance, so small records are left alone."""
    same = ["rev_total", "rev_own", "taxes_total", "property_tax", "exp_total", "exp_current", "exp_capital"]
    s = d.loc[~d["status"].isin(EMPTY), ["gov_id", "year", *COLS]].sort_values(["gov_id", "year"])
    copy, amounts, equal = pd.Series(True, index=s.index), 0, 0
    for c in COLS:
        last = s.groupby("gov_id")[c].shift()
        amounts += (s[c] >= 2e4) | (last >= 2e4)
        equal += (s[c] >= 2e4) & s[c].eq(last)
        copy &= s[c].eq(last) | (c not in same)
    copy |= (amounts >= 8) & (3 * equal >= 2 * amounts)
    return (copy & (s["rev_total"] > 1e5)).reindex(d.index, fill_value=False)


def grown(d: pd.DataFrame) -> pd.Series:
    """Records up to 1976 that are the one before plus 5% a year, to the rounding. That is how Census filled in a missing
    report then: all it marks as estimated in 1970-71, and 96% in 1974-76, are made so. Many more carry no mark. Of records
    over $500,000 4,283 grew by just 5% and none by just 1, 2, 3, 4, 6, 7 or 8%. Chance matches start below $40,000: judging
    by the 1980s, when nothing was filled in this way, about 12 in all above that, and one in five of those below."""
    same = ["rev_total", "rev_own", "taxes_total", "property_tax", "exp_total", "exp_current"]
    s = d.loc[d["year"] <= 1976, ["gov_id", "year", *same]].sort_values(["gov_id", "year"]).astype({"year": int})
    last = s.groupby("gov_id")[["year", *same]].shift()
    years = (s["year"] - last["year"]).mask(s["year"].eq(1970) & last["year"].eq(1967), 2)      # 1.05 squared, not cubed
    near = (s[same] - last[same].mul(1.05 ** years, axis=0)).abs().le(2000).all(axis=1)
    return (near & years.le(2) & s["year"].ne(1972) & (s["rev_total"] > 4e4)).reindex(d.index, fill_value=False)


# ---- questions that were not asked ---------------------------------------------------------------------------------------

# In these years small cities, towns and townships got a short form, and the file shows 0 for what it left out. Each entry:
# survey year, the population below which, and the items. The limits are sharp. In 1972, of the places of 2,400 to 2,499
# people that have a fire service in both 1982 and 1987, none shows one; of those of 2,500 to 2,599, 85% do.
MOST = "parks libraries sewerage solid_waste health_hospitals"
SHORT_FORM = [
    (1967, 5000, "sales_tax"), (1967, 500, "police fire highways water administration " + MOST),
    (1970, 1000, "fire water " + MOST), (1971, 1000, "fire water " + MOST),
    (1972, 2500, "sales_tax exp_to_governments fire water education " + MOST),
    (1977, 1000, "exp_interest " + MOST), (1977, 5000, "libraries solid_waste"), (1977, np.inf, "administration"),
    (1978, 1000, "exp_interest administration " + MOST), (1978, 5000, "libraries"),
    (1979, 1000, "exp_interest exp_to_governments " + MOST), (1979, 5000, "libraries"),
    (1980, 1000, "exp_interest " + MOST)]


def not_asked(d: pd.DataFrame) -> pd.DataFrame:
    """Zeros that mean "not on the form". Some states sent full detail all the same (Ohio in 1977), so an item counts as asked
    if at least half of the places that report it in both 1982 and 1987 do so in that year (nine tenths for administration,
    which every place has), among places of the same size, kind and state, or where there are fewer than ten of those, of
    the same size and kind, or of the same size."""
    out = pd.DataFrame(False, index=d.index, columns=COLS)
    usable = ~d["status"].isin(EMPTY)
    for year, limit, items in SHORT_FORM:
        x = d[d["year"].eq(year) & d["census_type"].ne("county") & (d["population"] < limit)]
        size = pd.cut(x["population"], [0, 500, 1000, 2500, 5000, np.inf], right=False, labels=False)
        like = [size, x["census_type"], x["gov_id"].str[1:3]]
        for item in items.split():
            cols = [item] if item in COLS else [f"{item}_current", f"{item}_capital"]
            some = d[cols].fillna(0).ne(0).any(axis=1)
            later = [set(d.loc[usable & some & d["year"].eq(y), "gov_id"]) for y in (1982, 1987)]
            sure = some[x.index].astype(float).where(usable[x.index] & x["gov_id"].isin(later[0] & later[1]))
            share = pd.Series(np.nan, index=x.index)
            for n in (3, 2, 1):
                g = sure.groupby(like[:n])
                share = share.fillna(g.transform("mean").where(g.transform("count") >= 10))
            enough = 0.9 if item == "administration" else 0.5
            out.loc[x.index[~some[x.index] & (share < enough)], cols] = True
    return out


def debt_gap(d: pd.DataFrame) -> pd.Series:
    """Debts of zero that the same record contradicts: the place paid $20,000 or more of interest, none of it for private
    users, and owed at least ten times that within the last five years; but what it repaid in the year, less what it
    borrowed, is not ten times the interest, so the debt was not paid off. Many are in Utah and Kentucky. A zero with a
    repayment that explains it is kept. `d` must be in order of year."""
    owed = d["debt_outstanding"].where(d["debt_outstanding"] > 0)
    last, when = owed.groupby(d["gov_id"]).ffill(), d["year"].where(owed.notna()).groupby(d["gov_id"]).ffill()
    enough = 10 * d["exp_interest"]
    return (d["debt_outstanding"].eq(0) & (d["exp_interest"] >= 2e4) & ~(d["private_debt_outstanding"] > 0)
            & (last >= enough) & (d["year"] - when <= 5) & (d["debt_repaid"].fillna(0) - d["debt_issued"].fillna(0) < enough))


LEAD = ["gov_id", "year", "fiscal_year", "fy_end", "fy_end_sure", "census_year", "status", "suspect", *SHARES,
        "population", "population_year", "cpi_u", "cpi_u_fiscal_year"]
TRAIL = ["source", "census_type", "census_id", "name", "linked_by"]
EMPTY = ["imputed", "earlier_year", "no_data", "unknown"]                        # nothing reported for that year


def read_all() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Every record of both sources, and a table of the same shape marking the amounts that are wholly imputed."""
    parts, masks = [], []
    for y in HIST_YEARS:
        h = historical(y)
        parts.append(h)
        masks.append(pd.DataFrame(False, index=h.index, columns=COLS))
        print(y, len(h), h["status"].value_counts().to_dict(), flush=True)
    for y in UNIT_YEARS:
        h, imp = unit_file(y)
        parts.append(h)
        masks.append(imp == 1)
        print(y, len(h), h["status"].value_counts().to_dict(), flush=True)
    return pd.concat(parts, ignore_index=True), pd.concat(masks, ignore_index=True)


def build():
    d, all_imputed = read_all()
    # Two-digit population years: take the latest such year that is not after the survey year.
    d["population_year"] = (d["year"] - (d["year"] - d["population_year"].astype(float)) % 100).astype("Int16")
    d["population"] = d["population"].where(d["population"] > 0)
    # Neither revenue nor spending is an empty form, not a budget of zero. Some 650 governments are in the 2000 file only
    # for their pension funds, and other years hold up to a hundred blank records.
    empty = d["rev_total"].eq(0) & d["exp_total"].eq(0)
    d.loc[empty & ~d["status"].isin(EMPTY), "status"] = "no_data"
    # Census can know a place's debt without having its form. Then all it shows is debt and interest: the rest is missing.
    only_debt = d["rev_total"].eq(0) & d["exp_total"].eq(d["exp_interest"]) & ~d["status"].isin(EMPTY)
    print("records with nothing but debt and interest:", int(only_debt.sum()))
    d.loc[only_debt, [c for c in COLS if "debt" not in c and c != "exp_interest"]] = np.nan

    d = link(d)
    lost = d[d["gov_id"].isna()]
    lost.groupby(["census_id", "census_type", "name"], as_index=False).agg(
        first_year=("year", "min"), last_year=("year", "max"), records=("year", "size"), population=("population", "last")
    ).to_csv(UNLINKED, index=False)
    all_imputed = all_imputed[d["gov_id"].notna()]
    d = d[d["gov_id"].notna()]
    twice = d.duplicated(["gov_id", "year"], keep=False)
    if twice.any():
        raise ValueError("two records for one government and year:\n" + d.loc[twice, LEAD[:2] + TRAIL[2:]].to_string())

    copied, estimated = repeats(d), grown(d) & ~d["status"].isin(EMPTY)
    print("without a code that says so: records that repeat the one before", int(copied.sum()),
          "| that add 5% to it", int(estimated.sum()))
    d["status"] = d["status"].mask(copied, "earlier_year").mask(estimated, "imputed")
    unasked = not_asked(d)
    print("zeros that mean not asked, now missing:", unasked.sum()[unasked.any()].to_dict())
    d[COLS] = d[COLS].mask(unasked)

    all_imputed = all_imputed | np.isin(d["status"], EMPTY)[:, None]
    gap = debt_gap(d[["gov_id", "year", *ASIDE]].join(d[COLS].mask(all_imputed)))
    print("debts of zero that are gaps, now missing:", int(gap.sum()))
    d["debt_outstanding"] = d["debt_outstanding"].mask(gap)
    all_imputed["gov_id"], all_imputed["year"] = d["gov_id"], d["year"]
    d = add_prices(add_dates(d))
    d["census_year"] = d["year"].isin(FULL_CENSUS)
    d["year"] = d["year"].astype("int16")
    d["suspect"] = False
    d = d[LEAD + COLS + TRAIL]
    blank = d[["gov_id", "year"]].merge(all_imputed, on=["gov_id", "year"], validate="1:1")[COLS].to_numpy()

    OUT.mkdir(parents=True, exist_ok=True)
    d[blank.any(axis=1)].drop(columns="suspect").to_parquet(IMPUTED, index=False)
    d[COLS] = d[COLS].mask(blank)
    wrong = fallen(d) | shared(d) | cut_short(d)
    d["suspect"] = wrong | suspect(d, wrong)
    d.to_parquet(PANEL, index=False)
    print("panel", d.shape, "governments", d["gov_id"].nunique(), "| unlinked records", len(lost),
          "of", lost["census_id"].nunique(), "governments")


# ---- check -------------------------------------------------------------------------------------------------------------

# Panel columns, added together, against lines of the published tables. "~" marks lines below the heading "Direct
# expenditure by function", because some names occur both above and below it. The published water line includes interest,
# which the panel leaves out.
PUBLISHED = {
    "rev_total": "general revenue + utility revenue + liquor store revenue",
    "rev_own": "general revenue from own sources + utility revenue + liquor store revenue",
    "rev_state_aid": "from state government", "taxes_total": "taxes", "property_tax": "property",
    "sales_tax": "general sales", "exp_total": "expenditure - insurance benefits and repayments",
    "exp_current": "current operations", "exp_capital": "capital outlay", "exp_interest": "interest on debt",
    "exp_to_governments": "intergovernmental expenditure", "police": "~police protection", "fire": "~fire protection",
    "highways": "~highways", "parks": "~parks and recreation", "libraries": "~libraries", "sewerage": "~sewerage",
    "solid_waste": "~solid waste management", "water": "~water supply", "health_hospitals": "~hospitals + ~health",
    "administration": "~financial administration + ~judicial and legal + ~general public buildings"
                      " + ~other governmental administration", "education": "~education",
    "debt_outstanding": "~debt outstanding - ~public debt for private purposes",
    "debt_issued private_debt_issued": "~long-term debt issued"}


def _published(year: int) -> pd.DataFrame:
    """National totals by kind of government, in dollars, from the Census of Governments."""
    if year == 2022:                                        # no table by kind of government; the state-by-type file has it
        raw = _member(zipfile.ZipFile(SRC / "unit_2022.zip"), "22statetypepu.txt").decode("latin1").splitlines()
        t = pd.DataFrame([(r[2], r[4:7], int(r[8:20])) for r in raw if r[:2] == "00"], columns=["kind", "item", "amt"])
        t = t[t["kind"].isin(["5", "6", "7"])].pivot_table(index="item", columns="kind", values="amt", aggfunc="sum")
        out = {}
        for name in PUBLISHED:
            cols = [c for k in name.split() for c in ([k] if k in MONEY else [f"{k}_current", f"{k}_capital"])]
            codes = [i for c in cols for p in MONEY[c][1].split() for i in t.index
                     if i == p or len(p) == 1 and i[0] == p]
            out[name] = t.reindex(codes).sum() * 1000
        return pd.DataFrame(out).T.set_axis(list(KIND.values()), axis=1)
    f, sheet, c = {2007: ("07slsstab2a.xls", "2007_US_MS", 0), 2012: ("12slsstab2a.xlsx", "2012_US_MS", 1),
                   2017: ("17slsstab2.xlsx", "2017_US_WY", 1)}[year]
    lines, section = {}, ""
    for r in pd.read_excel(SRC / "published" / f, sheet_name=sheet, header=None).itertuples(index=False, name=None):
        name = re.sub(r"[\s\d]+$", "", str(r[c])).strip().lower()
        if isinstance(r[c + 1], (int, float)) and pd.notna(r[c + 1]):
            lines.setdefault(section + name, np.array(r[c + 1:c + 4], float))
        if name == "direct expenditure by function":
            section = "~"
    out = {k: 1000 * sum(sign * lines[n] for sign, n in _terms(v)) for k, v in PUBLISHED.items()}
    return pd.DataFrame(out, index=list(KIND.values())).T


def _source_total(year: int) -> pd.DataFrame:
    d = historical(year) if year < 2012 else unit_file(year)[0]
    t = d.groupby("census_type")[COLS].sum()
    return pd.DataFrame({k: sum(t[c] for x in k.split() for c in ([x] if x in MONEY else [f"{x}_current", f"{x}_capital"]))
                         for k in PUBLISHED}).T


A_DOZEN = ["M2500170", "M5305560", "M5548000", "M4805000", "C17031", "M4279000", "M5010675", "M3977000", "M3634000",
           "M2270000", "M4075000", "M1932025", "C53033"]


def check():
    pd.set_option("display.width", 220, "display.max_columns", 60, "display.max_rows", 500)
    con = duckdb.connect(config={"threads": 2, "memory_limit": "1500MB"})
    q = lambda sql: con.sql(sql.replace("PANEL", f"'{PANEL}'").replace("GOVS", f"'{GOVS}'")).df()

    print("\n1. One row per government and year\n", q("""select count(*) n, count(distinct (gov_id, year)) keys,
        count(distinct gov_id) governments, min(year) y0, max(year) y1 from PANEL""").to_string(index=False))

    print("\n2. National totals: these files, imputed records included, as a ratio to the published totals")
    for y in (2007, 2012, 2017, 2022):
        mine, pub = _source_total(y), _published(y)
        r = (mine / pub).add_suffix(" ratio")
        print(y, "\n", pd.concat([(pub / 1e9).round(1).add_suffix(" $bn"), r.round(4)], axis=1).to_string())

    print("\n3. The same governments in both sources, 2012: share agreeing within 1%")
    h12 = historical(2012)
    a = h12.set_index("census_id")
    b = unit_file(2012)[0].set_index("census_id")
    both = a.index.intersection(b.index)
    a, b = a.loc[both, COLS], b.loc[both, COLS]
    any_ = (a != 0) | (b != 0)
    same = (a - b).abs() <= 0.01 * a.abs() + 1000
    print(pd.DataFrame({"governments with an amount": any_.sum(), "within 1%": (same & any_).sum() / any_.sum(),
                        "total, unit / historical": b.sum() / a.sum()}).round(4).to_string())

    print("\n4. A dozen governments across the join ($ thousands; h = historical, u = unit files)")
    d = q(f"""select * from PANEL where gov_id in {tuple(A_DOZEN)} and year in (2002, 2007, 2010, 2011, 2012, 2013, 2014,
        2017, 2022)""")
    now = d[d["year"] == 2012].set_index("census_id")["gov_id"]
    again = h12[h12["census_id"].isin(now.index)].assign(gov_id=lambda x: x["census_id"].map(now))
    d = pd.concat([d, again]).sort_values(["gov_id", "year", "source"])
    show = ["rev_total", "property_tax", "exp_total", "exp_capital", "police_current", "highways_current", "debt_outstanding"]
    d[show] = (d[show] / 1000).round(0)
    d["from"] = d["source"].str[0]
    print(d[["gov_id", "name", "year", "from", "status", "population", *show]].to_string(index=False))

    revenue_sharing()


def revenue_sharing():
    print("""\n5. Which months does survey year Y cover? Federal revenue sharing paid its first cheque in December 1972 and its
last in October 1986. If year Y holds the books that closed from July of Y-1 to June of Y, then in "1973" a place that closes
in September shows none, in December one payment and in June several; in "1987" September and December show nearly a full year
and June only the last payment.""")
    for y in (1972, 1973, 1974, 1986, 1987, 1988):
        d = _hist_columns(y, {"Fed IGR-Gen Rev Shar", "General Revenue"})
        d = d[d["YearofData"].isin(["DD", str(y % 100)]) & (d["General Revenue"] > 0)]
        month = (_month_day(d["FYEndDate"], pd.Series(y, index=d.index)) // 100).map({6: "June", 9: "September", 12: "December"})
        share = d["Fed IGR-Gen Rev Shar"] / d["General Revenue"]
        print(y, "median share of general revenue", share.groupby(month).median().round(4).to_dict(),
              "| places with none", share.eq(0).groupby(month).mean().round(2).to_dict())


def dates():
    """Which fiscal year of the state's own accounts does each record match? This is where CLOSES_IN and YEAR_BEHIND come
    from: empty the two tables and build to see the places as Census dates them. The three state panels must exist."""
    lines = {"ny": ["property_tax", "rev_state_aid", "police_current", "fire_current", "highways_current"],
             "pa": ["property_tax", "rev_state_aid", "police_total", "fire_total", "highways_total"],
             "ca": ["police_current", "fire_current", "highways_current"]}
    own = pd.concat([pd.read_parquet(OUT / f"local_finance_{s}.parquet", columns=["gov_id", "fiscal_year", *c]) for s, c in lines.items()])
    d = duckdb.sql(f"""select * from '{PANEL}' where status in ('reported', 'partly_imputed') and fiscal_year is not null
        and year >= 1995 and gov_id in (select gov_id from own)""").df()
    for f in ("police", "fire", "highways"):
        d[f + "_total"] = d[f + "_current"] + d[f + "_capital"].fillna(0)
    cols = [c for c in own if c not in ("gov_id", "fiscal_year")]
    hits = {}
    for k in range(-2, 3):
        x = d.merge(own.assign(fiscal_year=own["fiscal_year"] + k), on=["gov_id", "fiscal_year"], how="left", suffixes=("", "_own"))
        hits[k] = sum((((x[c] - x[c + "_own"]).abs() <= 0.002 * x[c]) & (x[c] > 50_000)).to_numpy().astype(int) for c in cols)
    hits = pd.DataFrame(hits)
    best = hits.max(axis=1)
    clear = best.gt(0) & hits.eq(best, axis=0).sum(axis=1).eq(1)
    d = d[clear].assign(late=hits[clear].idxmax(axis=1))        # +1: the record holds books a year older than its label
    print("records by the number of years between their label and the books they match",
          d["late"].groupby(d["gov_id"].str[1:3]).value_counts().unstack(fill_value=0).to_string(), sep="\n")
    g = d.sort_values("year").groupby("gov_id").agg(
        name=("name", "last"), n=("late", "size"), off=("late", lambda v: (v != 0).sum()),
        by_year=("late", lambda v: " ".join(f"{y % 100:02d}:{k:+d}" for y, k in zip(d.loc[v.index, "year"], v, strict=True))))
    g = g[g["n"] >= 3]
    print("places with three or more:", len(g), "\nthree or more off, by survey year (a run of one sign is a wrong date; mixed signs are chance):")
    print(g[g["off"] >= 3].to_string())


if __name__ == "__main__":
    {"fetch": fetch, "build": build, "check": check, "dates": dates}[sys.argv[1]]()
