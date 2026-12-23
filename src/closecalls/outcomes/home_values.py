"""Home values by government.

zhvi_city          Zillow's index for a city or New England town, in dollars, monthly
zhvi_area          Zillow's ZIP index averaged up to every kind of government, monthly
hpi_area           the federal (FHFA) census-tract index averaged up the same way, yearly
area_weights       how each government's residents are spread over ZIP areas and census tracts
zillow_city_match  every Zillow city row with the government it was given, or why it was left out

python -m closecalls.outcomes.home_values fetch|build|check
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from scipy.sparse import csr_matrix, identity

from closecalls import geo
from closecalls.geo import RAW, ROOT, STATE_FIPS

INTERIM = ROOT / "data" / "interim"
OUT = INTERIM / "outcomes"
WEIGHTS = INTERIM / "area_weights.parquet"
CITY_MATCH = INTERIM / "zillow_city_match.parquet"

CITY_CSV, ZIP_CSV = RAW / "zillow" / "city_zhvi.csv", RAW / "zillow" / "zip_zhvi.csv"
TRACT_CSV = RAW / "fhfa" / "hpi_at_tract.csv"
POP_CSV = RAW / "popest" / "sub-est2025.csv"
LODES = RAW / "lodes8"

ZILLOW_URL = ("https://files.zillowstatic.com/research/public_csvs/zhvi/"
              "{}_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv")
LODES_URL = "https://lehd.ces.census.gov/data/lodes/LODES8"
# Alaska stopped reporting jobs after 2016; its 2019 file holds only residents who work in other states.
RESIDENTS_YEAR = {"ak": 2016}

NEW_ENGLAND = {"CT", "MA", "ME", "NH", "RI", "VT"}

# Governments whose code in the master list is not the one the Census uses for the same land.
SAME_LAND = {"M1517000": "C15003",      # Honolulu: the city is the whole county
             "M2148003": "C21111",      # Louisville Metro: likewise
             "M2028410": "C20071",      # Greeley County, Kansas: likewise
             "M4752004": "M4752006", "M1303436": "M1303440", "M3011390": "M3011397",    # Nashville, Athens, Butte
             "M3469270": "M3469274", "M2519370": "M2519365",                            # South Orange, Easthampton
             "M2743270": "M2767130"}                                                     # Minnetonka Beach

# Places Zillow calls something the name matcher cannot get from the official name.
ZILLOW_NAMES = {tuple(k.split(", ")): v for k, v in {
    "Louisville, KY": "M2148003", "Nashville, TN": "M4752004", "Washington, DC": "M1150000", "Lexington, KY": "M2146027",
    "Baton Rouge, LA": "M2205000", "Lafayette, LA": "M2240735", "Houma, LA": "M2236255", "Columbus, GA": "M1319000",
    "Augusta, GA": "M1304204", "Macon, GA": "M1349008", "Athens, GA": "M1303436", "Cusseta, GA": "M1321017",
    "Kansas City, KS": "M2036000", "Butte, MT": "M3011390", "Anaconda, MT": "M3001675", "Hartsville, TN": "M4732742",
    "Lynchburg, TN": "M4744382", "Ventura, CA": "M0665042", "Paso Robles, CA": "M0622300", "Angels Camp, CA": "M0602112",
    "Hallandale, FL": "M1228452", "Ocean Breeze Park, FL": "M1250875", "Riverdale, MD": "M2466635", "Pryor, OK": "M4061000",
    "Breckinridge, OK": "M4008600", "Latrobe, PA": "M4241680", "Susquehanna, PA": "M4275568", "New Bloomfield, PA": "M4207040",
    "Mapleton Depot, PA": "M4247248", "Saint John, MO": "M2964478", "Velda Village, MO": "M2975796",
    "Bellerive, MO": "M2904248", "Merriam Woods Village, MO": "M2947520", "The Village of Indian Hill, OH": "M3976582",
    "Wayne Lakes Park, OH": "M3982348", "Ranson, WV": "M5466988", "Salem, WI": "M5571163", "Cajahs Mountain, NC": "M3709530",
    "Grosse Pointe Shores, MI": "M2682453", "Minnetonka Beach, MN": "M2743270", "Beaux Arts Village, WA": "M5304895",
    "Creede, CO": "M0814765", "Alvin, IL": "M1701242", "Bay View Garden, IL": "M1704273", "Victory Mills, NY": "M3677431",
    "Buffalo Springs, TX": "M4811155", "Stafford Springs, CT": "M0972090", "Pomfret Center, CT": "M0961030",
    "Manchester, MA": "M2537995", "China Village, ME": "M2312735", "Westport, ME": "M2384140", "Verona, ME": "M2378925",
    "Portage, ME": "M2360300", "Mt Chase Plantation, ME": "M2347560", "Beaver Cove Plantation, ME": "M2303740"}.items()}

OLD_CT_COUNTIES = {"Fairfield": "09001", "Hartford": "09003", "Litchfield": "09005", "Middlesex": "09007",
                   "New Haven": "09009", "New London": "09011", "Tolland": "09013", "Windham": "09015"}


def fetch():
    files = {CITY_CSV: ZILLOW_URL.format("City"), ZIP_CSV: ZILLOW_URL.format("Zip"),
             TRACT_CSV: "https://www.fhfa.gov/hpi/download/annual/hpi_at_tract.csv",
             POP_CSV: "https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/sub-est2025.csv"}
    for st in map(str.lower, STATE_FIPS):
        blocks, residents = _lodes(st)
        files[blocks] = f"{LODES_URL}/{st}/{blocks.name}"
        files[residents] = f"{LODES_URL}/{st}/rac/{residents.name}"
    for out, url in files.items():
        if not out.exists():
            out.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["bash", str(Path(geo.__file__).with_name("fetch.sh")), url, str(out)], check=True)
            time.sleep(1)


def _lodes(st):
    return LODES / f"{st}_xwalk.csv.gz", LODES / f"{st}_rac_S000_JT00_{RESIDENTS_YEAR.get(st, 2019)}.csv.gz"


def _connect():
    con = duckdb.connect()
    con.execute("SET threads=2; SET memory_limit='1500MB'; SET preserve_insertion_order=false")
    con.execute(f"SET temp_directory='{tempfile.gettempdir()}/duckdb-{os.getpid()}'")
    return con


# ---------------------------------------------------------------- where each government's residents live

def build_weights():
    """Count job-holders by home block, then add them up by government and ZIP area, and by government and tract."""
    con = _connect()
    ids = geo.load_govs()["gov_id"].unique()
    codes = pd.DataFrame({"code": [SAME_LAND.get(i, i) for i in ids], "gov_id": ids})
    con.execute("create table codes as select * from codes")
    con.execute("create table part (gov_id text, unit text, unit_id text, jobs bigint)")
    con.execute("create table counties (gov_id text, county text, county_name text)")
    con.execute("create table shared (place text, town text, jobs bigint)")
    for st in map(str.lower, STATE_FIPS):
        blocks, residents = _lodes(st)
        con.execute(f"""create or replace temp table block as
            with x as (select tabblk2020 block, trct tract, zcta zip, cty, ctyname, 'M' || stplc place,
                              'M' || substr(ctycsub, 1, 2) || substr(ctycsub, 6, 5) town,
                              'S' || stschool school, 'S' || stsecon high_school
                       from read_csv('{blocks}', all_varchar=true)),
                 r as (select h_geocode block, C000::int jobs from read_csv('{residents}', all_varchar=true))
            select x.*, coalesce(jobs, 0) jobs from x left join r using (block)""")
        con.execute("""create or replace temp table home as
            select distinct block, tract, zip, cty, ctyname, jobs, gov_id
            from (select *, unnest([place, town, 'C' || cty, school, high_school]) code from block) join codes using (code)""")
        con.execute("""insert into part
            select gov_id, 'tract', tract, sum(jobs) from home group by all union all
            select gov_id, 'zip', zip, sum(jobs) from home where zip <> '99999' group by all""")
        # Zillow still files Connecticut under its eight old counties, which survive in the block number.
        con.execute("""insert into counties select distinct gov_id,
            case when cty like '09%' then substr(block, 1, 5) else cty end, ctyname from home where gov_id not like 'S%'""")
        con.execute("insert into shared select place, town, sum(jobs) from block where place <> town group by all")
    w = con.sql("""
        with unit_total as (select unit, unit_id, sum(jobs) all_jobs from part where gov_id like 'C%' group by all)
        select gov_id, unit, unit_id, jobs / sum(jobs) over (partition by gov_id, unit) weight,
               jobs / all_jobs inside, jobs::int jobs
        from part join unit_total using (unit, unit_id)
        where jobs > 0 order by gov_id, unit, unit_id""").df()
    w.to_parquet(WEIGHTS, index=False)
    return w, con.sql("from counties").df(), con.sql("from shared").df()


# ---------------------------------------------------------------- Zillow cities

def _plain(name):
    return unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode()


def _tight(key):
    return re.sub(r"BURGH\b", "BURG", re.sub(r"BORO\b", "BOROUGH", key)).replace(" ", "")


def _county_key(state, name):
    s = geo.norm(_plain(name))
    if state == "AK":
        s = re.sub(r" (CITY AND BOROUGH|BOROUGH|CENSUS AREA|MUNICIPALITY)$", "", s)
    return state, s.replace(" ", "")


def _latest_govs():
    """The master list with one row per government; a school district has one for every name it has used."""
    return geo.load_govs().sort_values("last_year").drop_duplicates("gov_id", keep="last")


def _population():
    """2020 population by gov_id. Zillow ranks its areas by population of about that date."""
    p = pd.read_csv(POP_CSV, dtype=str, encoding="latin1")
    p["n"] = pd.to_numeric(p["ESTIMATESBASE2020"], errors="coerce")
    ids = {"162": "M" + p["STATE"] + p["PLACE"], "061": "M" + p["STATE"] + p["COUSUB"], "050": "C" + p["STATE"] + p["COUNTY"]}
    pop = pd.concat([p[p["SUMLEV"] == k].groupby(i)["n"].sum() for k, i in ids.items()])
    pop = pop[~pop.index.duplicated()]                       # a city that is also its own township appears twice
    g = _latest_govs().set_index("gov_id")
    g = g[g["kind"] != "school_district"]
    return pd.Series([pop.get(i, pop.get(SAME_LAND.get(i), n)) for i, n in g["population"].items()], g.index).replace(0, np.nan)


def _fits(area, place):
    return 0.8 <= area / place <= 1.25


def match_cities(weights, counties, shared):
    """One row per Zillow 'city' with its gov_id, or the reason it has none.

    Zillow gives no codes and no map, only a name, a county and the rank of the area by population. In New England its areas
    are the towns themselves, and there the rank gives the population to within about 2%. That scale tells us how many people
    live in the area behind any other row, and so which of two governments with the same name it can be.
    """
    z = pd.read_csv(CITY_CSV, usecols=["RegionID", "SizeRank", "RegionName", "State", "CountyName"], dtype={"RegionID": str})
    g = geo.load_govs()
    g = g[g["kind"].isin(["municipality", "township"])].set_index("gov_id")
    pop = _population()
    kind, state, descriptor = g["kind"].to_dict(), g["state"].to_dict(), g["descriptor"].to_dict()

    names = {}
    for gid, st, name in zip(g.index, g["state"], g["name"]):
        for literal, key in enumerate(geo.place_keys(_plain(name))):
            names.setdefault((st, _tight(key)), []).append((gid, literal))
    code = {_county_key(geo.FIPS_STATE[c[:2]], re.sub(r", [A-Z]{2}$", "", n)): c
            for c, n in zip(counties["county"], counties["county_name"]) if c[:2] != "09"}
    code |= {("CT", _county_key("CT", n + " County")[1]): c for n, c in OLD_CT_COUNTIES.items()}
    lies_in = counties.groupby("gov_id")["county"].agg(set).to_dict()
    zips = weights[weights["unit"] == "zip"]
    zips_of = zips[(zips["weight"] >= 0.005) & zips["gov_id"].str.startswith("M")].groupby("gov_id")["unit_id"].agg(set).to_dict()
    county_zips = zips[zips["gov_id"].str.startswith("C")].groupby("gov_id")["unit_id"].agg(set).to_dict()
    filed = pd.read_csv(ZIP_CSV, usecols=["RegionName", "City", "State", "CountyName"], dtype=str)
    zips_named = filed.groupby(["City", "State", "CountyName"])["RegionName"].agg(set).to_dict()

    def same_name(r):
        """Governments of that name in the county Zillow names, else ones that share a ZIP area with it. Best spelling only."""
        if (r.RegionName, r.State) in ZILLOW_NAMES:
            return [ZILLOW_NAMES[r.RegionName, r.State]], "known name"
        county, found = code[_county_key(r.State, r.CountyName)], {}
        says = re.search(r"^VILLAGE(?= OF )|(TOWNSHIP|BOROUGH|PLANTATION|VILLAGE|TOWN|CITY)$", r.RegionName.upper())
        for i, key in enumerate(geo.place_keys(_plain(r.RegionName))):
            whole_name = i == 0 and says and says.start() > 0         # "Elk Grove Village" is that place's name, not its type
            for gid, literal in names.get((r.State, _tight(key)), []):
                type_words = descriptor[gid] + (" CITY" if kind[gid] == "municipality" else "")
                if not says or whole_name or says[0] in type_words:   # "Boonton Township" is not the town of Boonton
                    found[gid] = min(found.get(gid, 9), i + literal)
        here = {k: v for k, v in found.items() if county in lies_in.get(k, ())}
        how = "name and county"
        if not here:
            here = {k: v for k, v in found.items() if zips_of.get(k, set()) & county_zips.get("C" + county, set())}
            how = "name and a ZIP area shared with the county"
        return [k for k, v in here.items() if v == min(here.values())], how

    found = [same_name(r) for r in z.itertuples()]
    z["rivals"], z["how"] = [f[0] for f in found], [f[1] for f in found]

    # The scale: places whose area we know, being New England towns and cities that fill their county.
    tracts = weights[weights["unit"] == "tract"]
    jobs = tracts.groupby("gov_id")["jobs"].sum()
    own_counties = ("C" + tracts["unit_id"].str[:5]).groupby(tracts["gov_id"]).unique()
    fills = {i for i, c in own_counties.items() if i[0] == "M" and jobs[i] >= 0.95 * jobs.reindex(c).sum()}
    ref = z[(z["rivals"].map(len) == 1) & (z["how"] == "name and county")].sort_values("SizeRank")
    ref = ref.assign(gov=ref["rivals"].str[0]).query("State in @NEW_ENGLAND or gov in @fills")
    ref = ref.assign(pop=ref["gov"].map(pop)).dropna(subset="pop")
    people = np.minimum.accumulate(np.log(ref["pop"]).rolling(5, center=True, min_periods=1).median())
    z["area_people"] = np.exp(np.interp(np.log1p(z["SizeRank"]), np.log1p(ref["SizeRank"]), people)).round()
    # Below about 750 people the rank says nothing, and there is too little to go on for the ten largest.
    z.loc[~z["SizeRank"].between(10, 21000), "area_people"] = np.nan

    overlap = {pair: n for p, t, n in shared.itertuples(index=False) for pair in ((p, t), (t, p))}

    def clear(gid, r):
        """A rival is a same-name government that is mostly other people and not five times smaller. With no rival the name is
        enough. With one, the number of people in Zillow's area must fit this government and not the rival, and the ZIP areas
        Zillow files under the name must not be home to the rival's people and none of this government's."""
        real = [o for o in r.rivals if o != gid and overlap.get((gid, o), 0) < 0.75 * jobs.get(o, 0)
                and not pop[gid] >= 5 * pop[o]]
        there = [o for o in [gid, *real] if zips_of.get(o, set()) & zips_named.get((r.RegionName, r.State, r.CountyName), set())]
        return not real or (_fits(r.area_people, pop[gid]) and not any(_fits(r.area_people, pop[o]) for o in real)
                            and (gid in there or not there))

    gov, why = [], []
    for r in z.itertuples():
        eligible = [i for i in r.rivals if kind[i] == "municipality" or state[i] in NEW_ENGLAND]
        sure = [i for i in eligible if len(r.rivals) == 1 or clear(i, r)]
        gov.append(sure[0] if len(sure) == 1 else None)
        why.append("matched" if len(sure) == 1 else "ambiguous: several governments share the name" if eligible else
                   "township outside New England" if r.rivals else "no government of that name there")
    z["gov_id"], z["result"] = gov, why
    z["area_ratio"] = (z["area_people"] / z["gov_id"].map(pop)).round(2)
    z.loc[z["gov_id"].isna(), "how"] = None
    twice = z["gov_id"].notna() & z["gov_id"].duplicated(keep=False)
    z.loc[twice, "result"] = "ambiguous: several rows for one government"
    z.loc[twice, ["gov_id", "how", "area_ratio"]] = None
    z["rivals"] = z["rivals"].map(", ".join)
    z.to_parquet(CITY_MATCH, index=False)
    return z


# ---------------------------------------------------------------- the panels

def _zillow(path, key):
    """Zillow's index in logs, areas x months, with its data breaks widened, and the median monthly change in each state.

    Where Zillow's own data break it leaves one to six months blank, and the level after them is not comparable with the level
    before: FHFA's index shows none of the change. Its smoothing also leaves part of the jump in the two months on either side,
    so those are blanked too.
    """
    z = pd.read_csv(path, dtype={key: str}).set_index(key)
    v = np.log(z[[c for c in z.columns if c[:2] == "20"]])
    v.columns = pd.to_datetime(v.columns).to_period("M").to_timestamp()
    x = v.to_numpy(copy=True)
    seen = ~np.isnan(x)
    gap = ~seen & np.maximum.accumulate(seen, axis=1) & np.maximum.accumulate(seen[:, ::-1], axis=1)[:, ::-1]
    near = gap.copy()
    for k in (1, 2):
        near[:, k:] |= gap[:, :-k]
        near[:, :-k] |= gap[:, k:]
    x[near] = np.nan
    print(f"{path.name}: {gap.any(axis=1).sum():,} of {len(v):,} areas have a break; "
          f"{(near & seen).sum():,} months beside one blanked")
    v = pd.DataFrame(x, v.index, v.columns)
    step = v.diff(axis=1)
    return v, step.groupby(z["State"].map(STATE_FIPS)).median().fillna(step.median())  # the country's where a state has none yet


def chain(values, weights, state_step=None):
    """Average small-area indexes up to governments without letting one that starts or stops move the level.

    values: small areas x periods, log index, NaN where missing.  weights: governments x small areas, rows sum to one.
    Each step is the weighted mean of the log change over the areas seen on both sides of it.

    FHFA leaves a year blank when few homes sold, and the level after it is still right, so the change is spread over the gap.
    A blank in Zillow is a break, so there the area counts as gone and come back. If that leaves a government with no area on
    both sides of a step, state_step (governments x periods, the median change in its state) links the two runs.

    Returns the log index (0 in its first period), the share of weight with a value, and a flag: for FHFA the share of weight
    bridged over a gap, for Zillow the number of the unbroken run the period belongs to.
    """
    seen = ~np.isnan(values)
    filled = pd.DataFrame(values.T).interpolate(limit_area="inside").to_numpy().T if state_step is None else values
    step = np.diff(filled, axis=1)
    both = ~np.isnan(step)
    with np.errstate(invalid="ignore", divide="ignore"):
        change = (weights @ np.where(both, step, 0)) / (weights @ both.astype(float))
    change = np.column_stack([np.full(len(change), np.nan), change])

    coverage = weights @ seen.astype(float)
    periods, valued = np.arange(values.shape[1]), coverage > 1e-9
    first = np.where(valued, periods, len(periods)).min(axis=1, keepdims=True)
    last = np.where(valued, periods, -1).max(axis=1, keepdims=True)
    broken = np.isnan(change) & (periods > first) & (periods <= last)
    if state_step is None:
        assert not broken.any()
        flag = weights @ (~np.isnan(filled) & ~seen).astype(float)
    else:
        change = np.where(broken, state_step, change)
        assert not np.isnan(change[broken]).any()
        flag = 1 + np.cumsum(np.diff(broken.astype(int), axis=1, prepend=0) == 1, axis=1)
    index = np.cumsum(np.where(periods > first, change, 0), axis=1)
    index[~valued] = np.nan
    return index, coverage, flag


def build_city(match):
    """Dollars as Zillow gives them, and a log index with the breaks taken out."""
    m = match.dropna(subset="gov_id").set_index("RegionID")
    values, steps = _zillow(CITY_CSV, "RegionID")
    values = values.loc[m.index].to_numpy()
    index, _, run = chain(values, identity(len(m), format="csr"), steps.reindex(m["gov_id"].str[1:3]).to_numpy())
    row, col = np.nonzero(~np.isnan(index))
    z = pd.DataFrame({"gov_id": m["gov_id"].to_numpy()[row], "month": steps.columns[col], "zhvi": np.exp(values[row, col]).round(2),
                      "log_index": index[row, col].round(5), "run": run[row, col].astype("int8"),
                      "area_ratio": m["area_ratio"].to_numpy(dtype="float32")[row]})
    z.sort_values(["gov_id", "month"]).to_parquet(OUT / "zhvi_city.parquet", index=False)


def _matrix(weights, unit, values):
    """Governments, and their weights on the rows of values as a sparse matrix."""
    w = weights[weights["unit"] == unit]
    govs = pd.Index(w["gov_id"].unique())
    w = w[w["unit_id"].isin(values.index)]
    return govs, csr_matrix((w["weight"], (govs.get_indexer(w["gov_id"]), values.index.get_indexer(w["unit_id"]))),
                            shape=(len(govs), len(values)))


def average_up(values, unit, weights, period, out, steps=None):
    """Write one parquet row per government and period from a table of small areas x periods."""
    govs, m = _matrix(weights, unit, values)
    w = weights[weights["unit"] == unit]
    own = (w["weight"] * w["inside"]).groupby(w["gov_id"]).sum().reindex(govs).to_numpy()
    writer = None
    for i in range(0, len(govs), 4000):
        part = govs[i:i + 4000]
        index, coverage, flag = chain(values.to_numpy(), m[i:i + 4000],
                                      None if steps is None else steps.reindex(part.str[1:3]).to_numpy())
        row, col = np.nonzero(~np.isnan(index))
        flag = {"bridged": flag[row, col].round(4).astype("float32")} if steps is None else {"run": flag[row, col].astype("int8")}
        t = pa.table({"gov_id": pa.array(part.to_numpy()[row]), period: pa.array(values.columns.to_numpy()[col]),
                      "log_index": index[row, col].round(5),
                      "coverage": np.clip(coverage, 0, 1)[row, col].round(4).astype("float32"), **flag,
                      "own_share": own[i:i + 4000][row].round(4).astype("float32")})
        writer = writer or pq.ParquetWriter(out, t.schema)
        writer.write_table(t)
    writer.close()


def tract_values(weights):
    h = _connect().sql(f"""select tract, year::int y, try_cast(hpi as double) hpi
        from read_csv('{TRACT_CSV}', all_varchar=true)""").df().dropna()
    known = h["tract"].isin(weights.loc[weights["unit"] == "tract", "unit_id"])
    print(f"FHFA tracts in the 2020 crosswalk: {h.loc[known, 'tract'].nunique():,} of {h['tract'].nunique():,}")
    if known.mean() < 0.99:
        raise ValueError("FHFA's tract codes no longer match 2020 census tracts; a conversion is needed")
    return np.log(h.pivot(index="tract", columns="y", values="hpi"))


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    weights, counties, shared = build_weights()
    build_city(match_cities(weights, counties, shared))
    values, steps = _zillow(ZIP_CSV, "RegionName")
    average_up(values, "zip", weights, "month", OUT / "zhvi_area.parquet", steps)
    average_up(tract_values(weights), "tract", weights, "year", OUT / "hpi_area.parquet")


# ---------------------------------------------------------------- checks

DISASTERS = {"Paradise CA, fire": ("95969", "2018-11"), "Panama City FL, hurricane": ("32401", "2018-10"),
             "Port St Joe FL, hurricane": ("32456", "2018-10"), "Sanibel FL, hurricane": ("33957", "2022-09"),
             "Fort Myers Beach FL, hurricane": ("33931", "2022-09"), "New Orleans LA 70124, flood": ("70124", "2005-08"),
             "Louisville CO, fire": ("80027", "2021-12"), "Altadena CA, fire": ("91001", "2025-01"),
             "Pacific Palisades CA, fire": ("90272", "2025-01"), "Santa Rosa CA 95403, fire": ("95403", "2017-10"),
             "Talent OR, fire": ("97540", "2020-09"), "Lahaina HI, fire": ("96761", "2023-08")}


def _check_chain():
    """Made-up areas whose answer is known: one dear area starts late, another stops, and a gap hides a jump."""
    line = 0.01 * np.arange(8)
    starts, stops, jump = 14 + line, 14 + line, 12 + line
    starts[:4] = stops[4:] = jump[3:5] = np.nan
    jump[5:] += 0.3
    half, state = csr_matrix([[0.5, 0.5]]), np.full((1, 8), 0.01)
    for other in (starts, stops, jump):
        assert np.allclose(chain(np.array([12 + line, other]), half, state)[0], line)
    index, _, run = chain(jump[None], csr_matrix([[1.0]]), state)           # on its own: the state's change fills the link
    assert np.allclose(index[0, [0, 2, 5, 7]], line[[0, 2, 5, 7]]) and np.isnan(index[0, 3:5]).all()
    assert run[0, [0, 2, 5, 7]].tolist() == [1, 1, 2, 2]
    assert np.isclose(chain(np.array([jump, 12 + line]), half)[0][0, -1], 0.07 + 0.15)          # FHFA: the change is kept


def _check_entries(weights, values, steps):
    """Size of a county's monthly step when ZIPs enter or leave, against the months beside it and against a plain average."""
    govs, m = _matrix(weights[weights["gov_id"].str.startswith("C")], "zip", values)
    v = values.to_numpy()
    index, coverage, _ = chain(v, m, steps.reindex(govs.str[1:3]).to_numpy())
    with np.errstate(invalid="ignore", divide="ignore"):
        plain = (m @ np.nan_to_num(v)) / (m @ (~np.isnan(v)).astype(float))
    moves = np.abs(np.diff(coverage)) > 0.05
    beside = np.zeros_like(moves)
    beside[:, 1:] |= moves[:, :-1]
    beside[:, :-1] |= moves[:, 1:]
    size = lambda x, where: np.nanmean(np.abs(np.diff(x)[where]))
    print(f"counties, months when over 5% of the weight enters or leaves ({moves.sum():,}): mean absolute step "
          f"{size(index, moves):.4f} chained, {size(plain, moves):.4f} plain average; "
          f"same counties a month before and after {size(index, beside & ~moves):.4f}")


def _match_rates(match, pop):
    """Zillow rows and governments matched, by state."""
    m = match.assign(result="rows " + match["result"].str.split(":").str[0])
    rows = m.pivot_table(index="State", columns="result", values="RegionID", aggfunc="count", fill_value=0)
    g = _latest_govs()
    g = g[(g["kind"] == "municipality") | ((g["kind"] == "township") & g["state"].isin(NEW_ENGLAND))]        # as in match_cities
    g = g.assign(hit=g["gov_id"].isin(match["gov_id"]), people=g["gov_id"].map(pop))
    g["people_hit"] = g["people"] * g["hit"]
    by = g.groupby("state").agg(governments=("hit", "size"), matched=("hit", "sum"),
                                people=("people", "sum"), people_hit=("people_hit", "sum"))
    by["share_matched"] = (by["matched"] / by["governments"]).round(3)
    by["share_of_people"] = (by.pop("people_hit") / by.pop("people")).round(3)
    return rows.join(by)


def _check_spring(con):
    """Does FHFA confirm the local part of what Zillow shows between January and June? Its change from the year before to the
    year after, regressed on that part and on the rest of Zillow's change, all net of the state."""
    d = con.sql("""
        with c as (select gov_id, year(t) y, avg(log_index) v, min(run) run,
                          max(log_index) filter (month(t) = 6) - max(log_index) filter (month(t) = 1) spring
                   from zhvi_city group by all having count(*) = 12),
             h as (select gov_id, t y, log_index v from hpi_area where coverage >= 0.5),
             d as (select state, people, m.y, m.spring, b.v - a.v city, hb.v - ha.v tract
                   from c m join c a on a.gov_id = m.gov_id and a.y = m.y - 1 join c b on b.gov_id = m.gov_id and b.y = m.y + 1
                   join h ha on ha.gov_id = m.gov_id and ha.y = a.y join h hb on hb.gov_id = m.gov_id and hb.y = b.y
                   join g on g.gov_id = m.gov_id where a.run = b.run)
        select y, people, spring - avg(spring) over w spring, city - spring - avg(city - spring) over w rest,
               tract - avg(tract) over w tract from d window w as (partition by state, y)""").df()
    slopes = {}
    for y, s in d.groupby("y"):
        both = [np.linalg.lstsq(x[["spring", "rest"]], x["tract"], rcond=None)[0] for x in (s, s[s["people"] >= 25000])]
        slopes[y] = [*both[0], *both[1], s["spring"].std()]
    _table("SPRING: how much of Zillow's local change FHFA confirms (slope), January to June and the rest of the two years",
           pd.DataFrame(slopes, index=["Jan-June", "rest", "Jan-June, over 25,000 people", "rest, over 25,000 people",
                                       "spread of Jan-June"]).T.round(3), True)


def _table(title, frame, index=False):
    print(f"\n{title}", frame.to_string(index=index), sep="\n")


def check():
    """Print the numbers in the data card, and write the by-state ones next to the panels."""
    _check_chain()
    weights, match, pop = pd.read_parquet(WEIGHTS), pd.read_parquet(CITY_MATCH), _population()
    con = _connect()
    for name, period in (("zhvi_city", "month"), ("zhvi_area", "month"), ("hpi_area", "year")):
        con.execute(f"create view {name} as select *, {period} t from '{OUT / name}.parquet'")
        n, govs, first, last, blank, twice, step = con.sql(f"""
            with s as (select gov_id, t, log_index v, lag(t) over w = t as twice, log_index - lag(log_index) over w step
                       from {name} window w as (partition by gov_id order by t))
            select count(*), count(distinct gov_id), min(t), max(t), sum((v is null)::int), sum(twice::int), max(abs(step)) from s
            """).fetchall()[0]
        print(f"{name}: {n:,} rows, {govs:,} governments, {str(first)[:7]} to {str(last)[:7]}, {blank} blank, "
              f"{twice} duplicates, largest step {step:.2f} in logs")
        assert not blank and not twice
    for name in ("zhvi_city", "zhvi_area"):
        print(name, "governments with a break re-linked at the state's median change:",
              con.sql(f"select count(distinct gov_id) from {name} where run > 1").fetchall()[0][0])
    values, steps = _zillow(ZIP_CSV, "RegionName")
    _check_entries(weights, values, steps)

    g = _latest_govs()
    g["group"] = g["kind"] + np.where(g["last_year"] < 2020, ", closed before 2020", "")
    g["area"] = g["gov_id"].isin(weights["gov_id"])
    _table("GOVERNMENTS WITH AN AREA", g.groupby("group")["area"].agg(["sum", "size"]), True)
    g = g[g["last_year"] >= 2020].assign(people=lambda d: d["gov_id"].map(pop).fillna(d["population"]).fillna(0).clip(lower=0))
    con.execute("create table g as select gov_id, kind, state, people from g")
    for name, year, when in (("zhvi_city", "year(t)", "month(t) = 6"), ("zhvi_area", "year(t)", "month(t) = 6 and coverage >= 0.5"),
                             ("hpi_area", "t", "coverage >= 0.5")):
        d = con.sql(f"""
            with total as (select kind, count(*) n, sum(people) p from g group by all)
            select kind, {year}::int y, count(*) / any_value(n) a, sum(people) / any_value(p) b
            from {name} join g using (gov_id) join total using (kind)
            where {when} and ({year} % 5 = 0 or {year} > 2021) group by all""").df()
        d["cell"] = [f"{a:.2f} ({b:.2f})" for a, b in zip(d["a"], d["b"])]
        _table(f"{name}: SHARE OF GOVERNMENTS (AND OF THEIR PEOPLE OR PUPILS) WITH A VALUE" +
               ("" if name == "zhvi_city" else ", at least half covered"),
               d.pivot(index="y", columns="kind", values="cell").fillna(""), True)
    own = weights.assign(own=weights["weight"] * weights["inside"]).groupby(["unit", "gov_id"])["own"].sum().reset_index()
    _table("OWN SHARE: part of the index that comes from the government's own homes", own.merge(g[["gov_id", "kind"]]).groupby(
        ["unit", "kind"])["own"].describe(percentiles=[0.1, 0.25, 0.5, 0.75, 0.9]).round(2), True)

    # Three-year changes of calendar-year averages, for municipalities present in all three panels at both ends.
    con.execute("""create temp table change as
        with c as (select gov_id, year(t) y, avg(log_index) v, avg(ln(zhvi)) published, min(run) run, any_value(area_ratio) ratio
                   from zhvi_city group by all having count(*) = 12),
             z as (select gov_id, year(t) y, avg(log_index) v, any_value(own_share) own from zhvi_area where coverage >= 0.5
                   group by all having count(*) = 12),
             l as (select gov_id, y, ratio, own, run, published, c.v city, z.v zip, h.log_index tract
                   from c join z using (gov_id, y) join hpi_area h on h.gov_id = c.gov_id and h.t = y and h.coverage >= 0.5),
             d as (select state, people, b.gov_id, b.y, b.ratio, b.own, b.run > a.run broken, b.published - a.published published,
                          b.city - a.city city, b.zip - a.zip zip, b.tract - a.tract tract
                   from l a join l b on a.gov_id = b.gov_id and b.y = a.y + 3
                   join g on g.gov_id = b.gov_id and kind = 'municipality')
        select *, city - avg(city) over w net_city, zip - avg(zip) over w net_zip, tract - avg(tract) over w net_tract,
               published - avg(city) over w net_published
        from d window w as (partition by state, y)""")
    pairs = "count(distinct gov_id) places, " + ", ".join(
        f"round(corr({net}{a}, {net}{b}), 2) {net}{a}_{b}"
        for net in ("", "net_") for a, b in (("city", "zip"), ("city", "tract"), ("zip", "tract")))
    print("\nAGREEMENT of 3-year log changes, municipalities in all three panels; net = less the state's average that year")
    for what, cut in (("all", "'all'"),
                      ("area_ratio", "case when ratio is null then 'e unknown' when ratio < 0.8 then 'a under 0.8' "
                       "when ratio <= 1.25 then 'b 0.8 to 1.25' when ratio <= 2 then 'c to 2' else 'd over 2' end"),
                      ("people", "case when people < 1000 then 'a under 1,000' when people < 5000 then 'b to 5,000' "
                       "when people < 25000 then 'c to 25,000' else 'd over 25,000' end"),
                      ("own_share, ZIPs", "case when own < 0.25 then 'a under 0.25' when own < 0.5 then 'b to 0.5' "
                       "when own < 0.75 then 'c to 0.75' else 'd over 0.75' end")):
        print(con.sql(f'select {cut} as "{what}", {pairs} from change group by all order by 1').df().to_string(index=False))
    _table("BREAKS: FHFA's 3-year change on Zillow's, net of the state, when the window does or does not cross a break", con.sql("""
        select broken, count(*) windows, round(regr_slope(net_tract, net_published), 2) slope_as_published,
               round(corr(net_tract, net_published), 2) r_as_published, round(regr_slope(net_tract, net_city), 2) slope_relinked,
               round(corr(net_tract, net_city), 2) r_relinked from change group by broken order by broken""").df())

    _check_spring(con)

    # First year in which half of a state's municipalities (and New England towns) have a value.
    starts = con.sql(f"""
        with e as (select gov_id, state, count(*) over (partition by state) n from g
                   where kind = 'municipality' or (kind = 'township' and state in {tuple(sorted(NEW_ENGLAND))})),
             f as (select 'city' what, gov_id, min(year(t)) y from zhvi_city group by all union all
                   select 'zip', gov_id, min(year(t)) from zhvi_area where coverage >= 0.5 group by all union all
                   select 'tract', gov_id, min(t) from hpi_area where coverage >= 0.5 group by all),
             r as (select what, state, y, row_number() over (partition by what, state order by y) / n share
                   from f join e using (gov_id))
        select 'half_have_' || what what, state, min(y)::int y from r where share >= 0.5 group by all""").df()
    by_state = _match_rates(match, pop).join(starts.pivot(index="state", columns="what", values="y").astype("Int64")).join(
        con.sql(f"select state, {pairs} from change group by all").df().set_index("state"))
    by_state.to_csv(OUT / "home_values_by_state.csv", index_label="state")
    _table("BY STATE", by_state, True)

    d = con.sql("""select gov_id, t, step - avg(step) over (partition by substr(gov_id, 2, 2), t) step from
        (select gov_id, t, log_index - lag(log_index) over (partition by gov_id order by t) step from zhvi_city)""").df()
    d = d.pivot(index="gov_id", columns="t", values="step").to_numpy()
    echo = []
    for k in range(1, 7):
        a, b = d[:, k:].ravel(), d[:, :-k].ravel()
        ok = ~np.isnan(a) & ~np.isnan(b)
        echo.append(round(float(np.corrcoef(a[ok], b[ok])[0, 1]), 2))
    print("\nSMOOTHING: correlation of a month's change with the change 1 to 6 months earlier", echo)
    rows = {}
    for name, (code, month) in DISASTERS.items():
        when = pd.date_range(pd.Timestamp(month) - pd.DateOffset(months=3), periods=13, freq="MS")
        state = STATE_FIPS[name.split(",")[0].replace(" " + code, "")[-2:]]
        rows[name] = (100 * (values.loc[code].diff() - steps.loc[state]).reindex(when)).round(1).to_numpy()
    _table("DISASTERS: monthly % change less the state's median, by months since the event",
           pd.DataFrame(rows, index=range(-3, 10)).T, True)


if __name__ == "__main__":
    {"fetch": fetch, "build": build, "check": check}[sys.argv[1]]()
