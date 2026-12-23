"""Baseline traits of every local government: the 2000 census long form and three ACS five-year surveys.

python -m closecalls.outcomes.baseline fetch|build|check      (PYTHONPATH=src, about 1,400 small downloads)
"""
from __future__ import annotations

import io
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from closecalls.geo import RAW, ROOT, STATE_FIPS, load_govs

OUT = ROOT / "data" / "interim" / "outcomes" / "traits.parquet"

CENSUS = "https://www2.census.gov"
FETCH = Path(__file__).resolve().parents[1] / "fetch.sh"

STATE_NAME = dict(
    AL="Alabama", AK="Alaska", AZ="Arizona", AR="Arkansas", CA="California", CO="Colorado", CT="Connecticut",
    DE="Delaware", DC="District of Columbia", FL="Florida", GA="Georgia", HI="Hawaii", ID="Idaho", IL="Illinois",
    IN="Indiana", IA="Iowa", KS="Kansas", KY="Kentucky", LA="Louisiana", ME="Maine", MD="Maryland", MA="Massachusetts",
    MI="Michigan", MN="Minnesota", MS="Mississippi", MO="Missouri", MT="Montana", NE="Nebraska", NV="Nevada",
    NH="New Hampshire", NJ="New Jersey", NM="New Mexico", NY="New York", NC="North Carolina", ND="North Dakota",
    OH="Ohio", OK="Oklahoma", OR="Oregon", PA="Pennsylvania", RI="Rhode Island", SC="South Carolina",
    SD="South Dakota", TN="Tennessee", TX="Texas", UT="Utah", VT="Vermont", VA="Virginia", WA="Washington",
    WV="West Virginia", WI="Wisconsin", WY="Wyoming")

ACS_TABLES = ["B01001", "B03002", "B08301", "B15002", "B19013", "B25001", "B25002", "B25003", "B25035", "B25064",
              "B25077"]
ACS_SEQ_YEARS = (2010, 2016)                      # last year of the five; older layout, one zip per state and sequence
ACS_SEQ = {2010: [10, 13, 30, 40, 53, 95, 97, 98, 99], 2016: [2, 5, 28, 43, 59, 103, 105, 106]}
SF3_SEGMENTS = [1, 3, 6, 56, 58, 59, 60]
GAZETTEER = ["place", "cousubs", "counties", "elsd", "scsd", "unsd"]


def get(url: str, out: Path) -> bool:
    """Download once. True if the file is there afterwards."""
    if out.exists() and out.stat().st_size > 0:
        return True
    out.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["bash", str(FETCH), url, str(out)], capture_output=True, text=True)
    print(out.name, (r.stdout + r.stderr).strip(), flush=True)
    time.sleep(1)
    return r.returncode == 0


def sources() -> list[tuple[str, Path]]:
    acs = f"{CENSUS}/programs-surveys/acs/summary_file"
    s = [(f"{acs}/2010/documentation/5_year/user_tools/Sequence_Number_and_Table_Number_Lookup.txt",
          RAW / "acs/2010/lookup.txt"),
         (f"{acs}/2016/documentation/user_tools/ACS_5yr_Seq_Table_Number_Lookup.txt", RAW / "acs/2016/lookup.txt")]
    s += [(f"{acs}/2023/table-based-SF/data/5YRData/acsdt5y2023-{t.lower()}.dat",
           RAW / f"acs/2023/acsdt5y2023-{t.lower()}.dat") for t in ACS_TABLES]
    s += [(f"{acs}/2023/table-based-SF/documentation/Geos20235YR.txt", RAW / "acs/2023/Geos20235YR.txt")]
    s += [(f"{CENSUS}/geo/docs/maps-data/data/gazetteer/2026_Gazetteer/2026_Gaz_{g}_national.zip",
           RAW / f"gazetteer/2026_Gaz_{g}_national.zip") for g in GAZETTEER]
    for ab in STATE_FIPS:
        a, name = ab.lower(), STATE_NAME[ab]
        for y in ACS_SEQ_YEARS:
            folder = name.title().replace(" ", "")
            base = f"{acs}/{y}/data/5_year_seq_by_state/{folder}/All_Geographies_Not_Tracts_Block_Groups"
            files = [f"g{y}5{a}.csv"] + [f"{y}5{a}{q:04d}000.zip" for q in ACS_SEQ[y]]
            s += [(f"{base}/{f}", RAW / f"acs/{y}/{f}") for f in files]
        base = f"{CENSUS}/census_2000/datasets/Summary_File_3/{name.replace(' ', '_')}"
        files = [f"{a}geo_uf3.zip"] + [f"{a}{q:05d}_uf3.zip" for q in SF3_SEGMENTS]
        s += [(f"{base}/{f}", RAW / f"sf3_2000/{f}") for f in files]
    return s


def fetch() -> None:
    bad = [u for u, out in sources() if not get(u, out)]
    print(f"{len(bad)} downloads failed", *bad, sep="\n  ")
    if bad:
        sys.exit(f"{len(bad)} downloads failed")


# Cells to add up. ACS: table and cell numbers. 2000: file segment and positions, read off 0SF3_table_matrix.doc.
ACS_CELLS = {
    "population": ("B01001", [1]), "under18": ("B01001", [*range(3, 7), *range(27, 31)]),
    "over65": ("B01001", [*range(20, 26), *range(44, 50)]), "people": ("B01001", [1]),
    "race_known": ("B03002", [1]), "white_nh": ("B03002", [3]),
    "workers": ("B08301", [1]), "by_car": ("B08301", [2]), "at_home": ("B08301", [21]),
    "adults": ("B15002", [1]), "bachelors": ("B15002", [*range(15, 19), *range(32, 36)]),
    "housing_units": ("B25001", [1]), "units": ("B25002", [1]), "vacant": ("B25002", [3]),
    "households": ("B25003", [1]), "owners": ("B25003", [2])}
SF3_CELLS = {
    "population": (1, [3]), "people": (1, [37]), "under18": (1, [*range(39, 57), *range(78, 96)]),
    "over65": (1, [*range(71, 77), *range(110, 116)]), "race_known": (1, [20]), "white_nh": (1, [22]),
    "workers": (3, [76]), "by_car": (3, [77]), "at_home": (3, [91]),
    "adults": (3, [207]), "bachelors": (3, [*range(221, 225), *range(238, 242)]),
    "housing_units": (56, [5]), "units": (56, [15]), "vacant": (56, [17]), "households": (56, [18]), "owners": (56, [19])}
ACS_MEDIANS = {"median_household_income": "B19013", "median_home_value": "B25077", "median_rent": "B25064",
               "median_year_built": "B25035"}
SF3_MEDIANS = {"median_household_income": (6, 83), "median_home_value": (60, 247), "median_rent": (59, 198),
               "median_year_built": (58, 92)}
SHARES = {"share_owner_occupied": ("owners", "households"), "share_bachelors": ("bachelors", "adults"),
          "share_65plus": ("over65", "people"), "share_under18": ("under18", "people"),
          "share_white_nonhispanic": ("white_nh", "race_known"), "vacancy_rate": ("vacant", "units"),
          "share_commute_by_car": ("by_car", "workers"), "share_work_from_home": ("at_home", "workers")}
# A "census designated place" (CDP) is an unincorporated settlement: a stand-in for a city chartered later.
LEVELS = {"050": "county", "060": "county subdivision", "160": "place", "170": "consolidated city",
          "950": "school district", "960": "school district", "970": "school district"}

# Medians in the lowest or highest bracket are published as these values, without a margin of error: "less than" the first,
# "at least" the second.
BRACKET = {
    "median_household_income": {2000: (2499, 200001), 2010: (2499, 250001), 2016: (2499, 250001), 2023: (2499, 250001)},
    "median_home_value": {2000: (9999, 1000001), 2010: (9999, 1000001), 2016: (9999, 2000001), 2023: (9999, 2000001)},
    "median_rent": {2000: (99, 2001), 2010: (99, 2001), 2016: (99, 3501), 2023: (99, 3501)},
    "median_year_built": {2000: (1939, 1999), 2010: (1939, 2005), 2016: (1939, 2016), 2023: (1938, 2021)}}


def read_sequence_files(year: int) -> pd.DataFrame:
    """ACS 2006-2010 and 2012-2016: one zip per state and sequence, no headers, joined on a record number."""
    look = pd.read_csv(RAW / f"acs/{year}/lookup.txt", dtype=str, encoding="latin1")
    look = look[look["Start Position"].fillna("").str.strip() != ""].drop_duplicates("Table ID").set_index("Table ID")
    where = {t: (int(look.loc[t, "Sequence Number"]), int(look.loc[t, "Start Position"]) - 1) for t in ACS_TABLES}
    out = []
    for ab in STATE_FIPS:
        a = ab.lower()
        g = pd.read_csv(RAW / f"acs/{year}/g{year}5{a}.csv", header=None, dtype=str, encoding="latin1",
                        usecols=[2, 3, 4, 48, 49]).set_axis(["level", "part", "rec", "geoid", "name"], axis=1)
        g = g[g["level"].isin(LEVELS) & (g["part"] == "00")].set_index("rec")
        for q in ACS_SEQ[year]:
            z = zipfile.ZipFile(RAW / f"acs/{year}/{year}5{a}{q:04d}000.zip")
            for kind in "em":
                need = {f"{t}_{kind}{i:03d}": at + i - 1 for t, (sq, at) in where.items() if sq == q
                        for i in needed_cells(t, kind)}
                if need:
                    v = pd.read_csv(z.open(f"{kind}{year}5{a}{q:04d}000.txt"), header=None, dtype=str,
                                    usecols=[5, *need.values()]).set_index(5)
                    v = v[list(need.values())].set_axis(list(need), axis=1)
                    g = g.join(v.apply(pd.to_numeric, errors="coerce"))
        out.append(g)
    d = pd.concat(out, ignore_index=True)
    d["code"] = d["geoid"].str.split("US").str[1]
    d["cdp"] = d["name"].str.contains(" CDP,")
    return tidy_acs(d, year)


def needed_cells(table: str, kind: str) -> list[int]:
    if table in ACS_MEDIANS.values():
        return [1]
    return sorted({i for t, cells in ACS_CELLS.values() if t == table for i in cells}) if kind == "e" else []


def read_table_files(year: int) -> pd.DataFrame:
    """ACS 2019-2023: one national file per table, with headers."""
    con = duckdb.connect()
    con.execute("set threads=2; set memory_limit='1500MB'")
    d = None
    for t in ACS_TABLES:
        cols = [f'"{t}_{k.upper()}{i:03d}"::double as "{t}_{k}{i:03d}"' for k in "em" for i in needed_cells(t, k)]
        x = con.sql(f"""select left(GEO_ID, 3) as level, split_part(GEO_ID, 'US', 2) as code, {', '.join(cols)}
            from read_csv('{RAW}/acs/{year}/acsdt5y{year}-{t.lower()}.dat', delim='|', header=true, all_varchar=true)
            where left(GEO_ID, 3) in {tuple(LEVELS)} and substr(GEO_ID, 4, 4) = '0000'""").df()
        x = x.set_index(["level", "code"]).mask(lambda v: v <= -222222222)      # codes for "no estimate"
        d = x if d is None else d.join(x, how="outer")
    cdp = con.sql(f"""select SUMLEVEL as level, split_part(GEO_ID, 'US', 2) as code, contains(NAME, ' CDP,') as cdp
        from read_csv('{RAW}/acs/{year}/Geos{year}5YR.txt', delim='|', header=true, all_varchar=true, quote='')
        where SUMLEVEL in {tuple(LEVELS)} and COMPONENT = '00'""").df().set_index(["level", "code"])
    return tidy_acs(d.join(cdp).reset_index(), year)


def tidy_acs(d: pd.DataFrame, year: int) -> pd.DataFrame:
    out = d[["level", "code", "cdp"]].assign(vintage=year)
    for c, (t, cells) in ACS_CELLS.items():
        out[c] = d[[f"{t}_e{i:03d}" for i in cells]].sum(axis=1, min_count=len(cells))
    for c, t in ACS_MEDIANS.items():
        out[c], out[c + "_moe"] = d[f"{t}_e001"], d[f"{t}_m001"]
    return out


def read_sf3() -> pd.DataFrame:
    out = []
    for ab in STATE_FIPS:
        a = ab.lower()
        z = zipfile.ZipFile(RAW / f"sf3_2000/{a}geo_uf3.zip")
        geo = {}
        for line in io.TextIOWrapper(z.open(z.namelist()[0]), "latin1"):        # fixed columns: 0SF3_geo_header.doc
            level = line[8:11]
            if level in ("050", "060", "160", "170") and line[11:13] == "00":
                st, county = line[29:31], line[31:34]
                code = {"050": county, "060": county + line[36:41], "160": line[45:50], "170": line[68:73]}[level]
                geo[line[18:25]] = level, st + code, level == "160" and line[50] == "U"
        g = pd.DataFrame.from_dict(geo, orient="index", columns=["level", "code", "cdp"])
        cells = {**SF3_CELLS, **{c: (q, [i]) for c, (q, i) in SF3_MEDIANS.items()}}
        for q in SF3_SEGMENTS:
            z = zipfile.ZipFile(RAW / f"sf3_2000/{a}{q:05d}_uf3.zip")
            need = {c: i for c, (sq, i) in cells.items() if sq == q}
            v = pd.read_csv(z.open(z.namelist()[0]), header=None, dtype={4: str},
                            usecols=[4, *(i + 4 for ii in need.values() for i in ii)]).set_index(4)
            for c, ii in need.items():
                g[c] = v[[i + 4 for i in ii]].sum(axis=1).reindex(g.index)
        out.append(g)
    d = pd.concat(out, ignore_index=True).assign(vintage=2000)
    d[list(SF3_MEDIANS)] = d[list(SF3_MEDIANS)].where(d[list(SF3_MEDIANS)] > 0)      # zero means nothing to take a median of
    return d


# Codes under which the Census has listed a government at some time, where that is not the code in its id: renamed,
# respelt or newly chartered places. Found by comparing names for every government without a match, and for every match.
PLACE_ALIAS = {
    "0205200": "M0281920", "0215450": "M0215430", "0236550": "M0236540", "0269220": "M0256600", "0513472": "M0513450",
    "0602132": "M0602112", "0649194": "M0649187", "0812910": "M0812900", "1216325": "M1216335", "1228450": "M1228452",
    "1239075": "M1239081", "1243075": "M1243083", "1250900": "M1250875", "1269550": "M1269555", "1270275": "M1270345",
    "1377625": "M1377652", "1727572": "M1761216", "1729119": "M1729125", "1731992": "M1731991", "1817722": "M1817704",
    "1830654": "M1830594", "1861488": "M1861470", "1919360": "M1919315", "2116084": "M2116110", "2500765": "M2500840",
    "2501260": "M2501185", "2503600": "M2503690", "2519330": "M2519370", "2519365": "M2519370", "2525100": "M2525172",
    "2527100": "M2527060", "2540710": "M2540675", "2573440": "M2573405", "2635560": "M2682453", "2682455": "M2644715",
    "2767130": "M2743270", "2953606": "M2953650", "3409220": "M3409250", "3468670": "M3437560", "3479820": "M3482423",
    "3721100": "M3721095", "3727320": "M3727324", "3736513": "M3736514", "3914282": "M3914254", "3929288": "M3908859",
    "3981214": "M3981718", "3981942": "M3981935", "3983111": "M3983090", "4055700": "M4055750", "4113425": "M4172950",
    "4252330": "M4250528", "4252332": "M4252432", "4257200": "M4229732", "4265512": "M4265496", "4740240": "M4764668",
    "4817024": "M4817021", "4833980": "M4834018", "4847335": "M4847337", "4856516": "M4873493", "4859066": "M4859065",
    "4869812": "M4869830", "4878064": "M4878076", "4921115": "M4920890", "5000625": "M5000850", "5418040": "M5466988",
    "5632650": "M5624750"}
COUSUB_ALIAS = {
    "1713526904": "M1726094", "1805780666": "M1882714", "1817729512": "M1829250", "2011511825": "M2012437",
    "2300978920": "M2378925", "2301584135": "M2384140", "2303165760": "M2365725", "2500546575": "M2546598",
    "2501127025": "M2527060", "2501352105": "M2552144", "2501377850": "M2577890", "2501501325": "M2501370",
    "2502107665": "M2507740", "2502155955": "M2556000", "2502178865": "M2578972", "2502308085": "M2508130",
    "2502580930": "M2581005", "2502763270": "M2563345",
    "2703719376": "M2719358", "2713754070": "M2754060", "2713913726": "M2713708", "2714103286": "M2703282",
    "2714556752": "M2756724", "3401369274": "M3469270", "3402177210": "M3463850", "3402918130": "M3473125",
    "3603301528": "M3675676", "3901778246": "M3983150", "4200351696": "M4251794", "4200359032": "M4259040",
    "4205776985": "M4276984", "4205776992": "M4276984", "4206176984": "M4277000", "4206900140": "M4281668",
    "4610310425": "M4610380", "4610320950": "M4620900", "4610331150": "M4631100", "5000126275": "M5026300",
    "5001123875": "M5024050", "5001300700": "M5000860", "5501532800": "M5532790", "5502587750": "M5587725",
    "5505909825": "M5509800", "5507367325": "M5567320", "5508731550": "M5531525", "5510166375": "M5566350",
    "5510189575": "M5589550", "5513344850": "M5544847", "5513950850": "M5526982"}
SCHOOL_ALIAS = {
    "0402710": "S0400607", "1700130": "S1700310", "1708680": "S1701385", "1709780": "S1700333", "1711670": "S1701388",
    "1721690": "S1701381", "1903240": "S1900031", "1903330": "S1900032", "2206840": "S2200125", "2300001": "S2300066",
    "2300002": "S2300064", "2300003": "S2300069", "2310950": "S2314815", "2311880": "S2314809", "2314760": "S2314777",
    "2612000": "S2601103", "3105070": "S3100163", "3600971": "S3621000", "3606750": "S3600024", "3803790": "S3800053",
    "3830049": "S3800392", "4005000": "S4000750", "4016440": "S4000033", "4110920": "S4110890", "4111470": "S4111450",
    "5002085": "S5000025"}
COUNTY_RENUMBERED = {"02270": "02158", "46113": "46102"}
# City governments that cover a whole county. The county's figures are used unless the Census lists the merged city itself.
WHOLE_COUNTY = {"M1303436": "13059", "M1321017": "13053", "M1332528": "13239", "M1349008": "13021", "M1381128": "13307",
                "M1517000": "15003", "M2028410": "20071", "M2148003": "21111", "M3011390": "30093", "M4732742": "47169",
                "M4752004": "47037"}


def govern(a: pd.DataFrame, govs: pd.DataFrame) -> pd.DataFrame:
    """Give each census area its gov_id, and keep one area per government and vintage."""
    ids = govs.drop_duplicates("gov_id").set_index("gov_id")
    code, level = a["code"], a["level"]
    county, town, place, school = level == "050", level == "060", level.isin(["160", "170"]), level >= "950"
    alias = code.where(place).map(PLACE_ALIAS).fillna(code.where(town).map(COUSUB_ALIAS))
    # A school district's new id takes over the old code's area once the new id is in use.
    renamed = code.where(school).map(SCHOOL_ALIAS)
    alias = alias.fillna(renamed.where(renamed.map(govs.groupby("gov_id")["first_year"].min()) <= a["vintage"]))
    own = np.select([county, town, place],
                    ["C" + code.replace(COUNTY_RENUMBERED), "M" + code.str[:2] + code.str[5:], "M" + code], "S" + code)
    rank = level.map({"170": 0, "160": 2}).fillna(3).mask(a["cdp"], 4) + 0.5 * alias.notna()
    a = a.assign(gov_id=alias.fillna(pd.Series(own, a.index)), rank=rank)
    # The same township code can stand for townships in two counties. Connecticut's counties have been redrawn.
    home = a["gov_id"].map(ids["county_fips"])
    elsewhere = town & alias.isna() & (code.str[:5] != home) & (code.str[:2] != "09")
    whole = a[county].assign(gov_id=code.map({c: g for g, c in WHOLE_COUNTY.items()}), rank=1).dropna(subset="gov_id")
    a = pd.concat([a[~elsewhere], whole], ignore_index=True)
    a = a[a["gov_id"].isin(ids.index)].sort_values(["rank", "population"], ascending=[True, False])
    return a.drop_duplicates(["gov_id", "vintage"]).drop(columns="rank")


def gazetteer(govs: pd.DataFrame) -> pd.DataFrame:
    out = []
    for g in GAZETTEER:
        z = zipfile.ZipFile(RAW / f"gazetteer/2026_Gaz_{g}_national.zip")
        d = pd.read_csv(z.open(z.namelist()[0]), sep="|", dtype=str, encoding="utf8")
        d.columns = d.columns.str.strip()
        d = d.rename(columns={"GEOID": "code", "ALAND_SQMI": "land_area_sqmi", "INTPTLAT": "latitude",
                              "INTPTLONG": "longitude"})
        d["level"] = {"place": "160", "cousubs": "060", "counties": "050"}.get(g, "950")
        d["cdp"] = d["NAME"].str.endswith(" CDP")
        out.append(d[["level", "code", "cdp", "land_area_sqmi", "latitude", "longitude"]])
    d = pd.concat(out, ignore_index=True)
    num = ["land_area_sqmi", "latitude", "longitude"]
    d[num] = d[num].apply(pd.to_numeric)
    d = govern(d.assign(vintage=2026, population=d["land_area_sqmi"]), govs)
    return d.set_index("gov_id")[num]


def build() -> pd.DataFrame:
    govs = load_govs()
    d = pd.concat([read_sf3(), *(read_sequence_files(y) for y in ACS_SEQ_YEARS), read_table_files(2023)], ignore_index=True)
    return finish(d, govs)


def finish(d: pd.DataFrame, govs: pd.DataFrame) -> pd.DataFrame:
    d = govern(d, govs)
    for c, (part, whole) in SHARES.items():
        d[c] = (d[part] / d[whole]).where(d[whole] > 0)
    medians = []
    for c, ends in BRACKET.items():
        low, high = (d["vintage"].map({y: e[i] for y, e in ends.items()}) for i in (0, 1))
        bare = d[c + "_moe"].isna()
        d[c + "_coded"] = np.select([bare & (d[c] == low), bare & (d[c] == high)], ["bottom", "top"], "")
        medians += [c, c + "_moe", c + "_coded"]
    d["census_area"] = d["level"].map(LEVELS).mask(d["cdp"], "unincorporated place")
    d = d.rename(columns={"code": "census_code"}).join(gazetteer(govs), on="gov_id")
    whole_numbers = ["population", "housing_units", *BRACKET, *(c + "_moe" for c in BRACKET)]
    d[whole_numbers] = d[whole_numbers].astype("Int64")
    d = d[["gov_id", "vintage", "census_area", "census_code", "population", *medians, *SHARES, "housing_units",
           "land_area_sqmi", "latitude", "longitude"]].sort_values(["gov_id", "vintage"], ignore_index=True)
    assert not d.duplicated(["gov_id", "vintage"]).any()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    d.to_parquet(OUT, index=False)
    print(d.shape, d["gov_id"].nunique(), "governments")
    return d


# Published figures to compare with. US and Connecticut residents: Census 2000 and ACS table B01003.
US_POPULATION = {2000: 281421906, 2010: 303965272, 2016: 318558162, 2023: 332387540}
CONNECTICUT = {2000: 3405565, 2010: 3545837, 2016: 3588570}
# 2000 median household income and rent, from the Census profiles as reprinted by New York City's planning department:
# nyc.gov/assets/planning/download/pdf/planning-level/nyc-population/census2000/sf3top25.pdf
CITIES_2000 = {"M3651000": (38293, 705), "M1714000": (38625, 616), "M4835000": (36616, 575), "M0455000": (41207, 622),
               "M2622000": (29526, 486), "M2507000": (39629, 803), "M0668000": (70243, 1123), "M3918000": (37897, 586)}


def check() -> None:
    d = pd.read_parquet(OUT)
    govs = load_govs()
    span = govs.groupby("gov_id").agg(kind=("kind", "first"), first=("first_year", "min"), last=("last_year", "max"))
    d["kind"] = d["gov_id"].map(span["kind"])
    assert not d.duplicated(["gov_id", "vintage"]).any() and d["kind"].notna().all()
    assert d[list(SHARES)].stack().dropna().between(0, 1).all()

    print("Share of governments with a row, by kind and vintage (school districts: those operating that year)")
    for y in US_POPULATION:
        alive = span[(span["kind"] != "school_district") | ((span["first"] <= y) & (span["last"] >= y))]
        have = alive.index.isin(d.loc[d["vintage"] == y, "gov_id"])
        print(y, pd.Series(have, alive.index).groupby(alive["kind"]).mean().round(4).to_dict())

    # The gaps that remain are four Alaskan areas since split and two Virginia cities since merged into their counties.
    counties = d[d["kind"] == "county"].groupby("vintage")[["population", "land_area_sqmi"]].sum()
    print("\nResidents of all counties, against the published US total less any missing Connecticut:",
          {y: (int(counties["population"][y]), n - CONNECTICUT.get(y, 0)) for y, n in US_POPULATION.items()})
    print("Land area of all counties, square miles:", round(counties["land_area_sqmi"][2023]))

    x = d[d["vintage"] == 2000].set_index("gov_id")
    print("\nMedian income and rent in 2000, panel against published:",
          {g: ((int(x["median_household_income"][g]), int(x["median_rent"][g])), v) for g, v in CITIES_2000.items()})

    acs = d[d["vintage"] > 2000]
    for c in BRACKET:
        known = acs[acs[c].notna()]
        odd = ((known[c + "_coded"] != "") != known[c + "_moe"].isna()).sum()
        print(f"{c}: {(d[c + '_coded'] == 'top').sum()} top-coded, {(d[c + '_coded'] == 'bottom').sum()} bottom-coded, "
              f"{odd} where the flag and a missing margin disagree")

    print("\nCorrelation between one vintage and the next, governments with 5,000 or more people")
    big = d[d["population"] >= 5000]
    cols = [*BRACKET, *SHARES, "population", "housing_units"]
    wide = {c: big.pivot(index="gov_id", columns="vintage", values=c).astype(float) for c in cols}
    steps = list(zip(US_POPULATION, [*US_POPULATION][1:]))
    print(pd.DataFrame({c: {f"{a}-{b}": w[a].corr(w[b]) for a, b in steps} for c, w in wide.items()}).T.round(3))


if __name__ == "__main__":
    {"fetch": fetch, "build": build, "check": check}[sys.argv[1]]()
