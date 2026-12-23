"""Road deaths by county, city and town, from the national census of fatal crashes (FARS), 1982 to 2024.

python -m closecalls.outcomes.crashes fetch|build|check      (PYTHONPATH=src)

Counties use the county code on every crash. Cities and towns use the crash's coordinates, laid over 2020 boundaries,
from 2001; before that (and in a few states with gaps up to 2007) FARS has only a city code, which is used where later
crashes that carry both show that it means what it says, and from the year after the code was first seen. A place that
was covered and had no fatal crash gets a zero.
"""
from __future__ import annotations

import subprocess
import sys
import time
import zipfile
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from closecalls.geo import FIPS_STATE, RAW, ROOT, STATE_FIPS, load_govs, match_one
from closecalls.outcomes.baseline import COUSUB_ALIAS, PLACE_ALIAS, STATE_NAME, WHOLE_COUNTY

OUT = ROOT / "data" / "interim" / "outcomes" / "road_deaths.parquet"
FETCH = Path(__file__).resolve().parents[1] / "fetch.sh"
FARS, TIGER, GSA = RAW / "fars", RAW / "tiger2020", RAW / "gsa" / "glc_united_states.xlsx"
FHWA, COUSUBS = FARS / "fhwa_fi20.csv", RAW / "gazetteer" / "2026_Gaz_cousubs_national.zip"
YEARS = range(1982, 2025)
EARLIER = range(1975, 1982)      # used only to see which city codes were already in use

# Cahokia Heights, Illinois, was formed in 2021 from three places on the 2020 map.
MERGED = {"1710370": "M1710373", "1712203": "M1710373", "1700958": "M1710373"}
NEW_YORK_CITY = {"M3651000": ["36005", "36047", "36061", "36081", "36085"]}

# FARS keeps retired county codes: Dade, Ste. Genevieve, Shannon, and three Virginia cities now inside their county.
COUNTY_RECODE = {"12025": "12086", "29193": "29186", "46113": "46102", "02270": "02158", "51515": "51019",
                 "51560": "51005", "51780": "51083"}
# First year a county can be counted under its present borders, where that is later than 1982.
COUNTY_FROM = {"04012": 1983, "04027": 1983, "08014": 2002}
ALASKA_FROM, ALASKA_REDRAWN = 1993, {"02063", "02066", "02105", "02195", "02198", "02230", "02275"}

MIN_LOCATED = 0.80       # every place in a state has a row for a year when at least this share of crashes has coordinates
MIN_OWNER = 0.80         # deaths on locally owned roads are left blank when the owner is known for fewer of a state's deaths
FILL_BELOW = 0.95        # when fewer have them, the other crashes are placed by city code where codes pass the tests
# Tests of city codes: share of crashes on which code and map must agree, both ways; crashes needed to judge one place, or
# a state's places of one kind and size taken together; and how alike a state's use of codes must be in the years compared.
MIN_MATCH, MIN_CRASHES, MIN_GROUP, SAME_PRACTICE = 0.80, 10, 30, 0.20
SIZE_CLASSES = [0, 2500, 10000, np.inf]


def get(url: str, out: Path) -> bool:
    if out.exists() and out.stat().st_size > 0:
        return True
    out.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["bash", str(FETCH), url, str(out)], capture_output=True, text=True)
    print(out.name, (r.stdout + r.stderr).strip(), flush=True)
    time.sleep(1)
    return r.returncode == 0


def fetch() -> None:
    s = [(f"https://static.nhtsa.gov/nhtsa/downloads/FARS/{y}/National/FARS{y}NationalCSV.zip",
          FARS / f"FARS{y}NationalCSV.zip") for y in [*EARLIER, *YEARS]]
    s += [(f"https://www2.census.gov/geo/tiger/TIGER2020/{k.upper()}/tl_2020_{st}_{k}.zip",
           TIGER / f"tl_2020_{st}_{k}.zip") for st in STATE_FIPS.values() for k in ("place", "cousub")]
    s += [(f"https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2026_Gazetteer/{COUSUBS.name}", COUSUBS)]
    # The GSA file name carries its date. If it has moved: gsa.gov/reference/geographic-locator-codes
    s += [("https://www.gsa.gov/system/files/FRPP%20GLC%20-%20United%20States_DECEMBER_8_2026%20%281%29.xlsx", GSA),
          ("https://datahub.transportation.gov/resource/nxha-wg33.csv?$limit=100000", FHWA)]
    bad = [u for u, out in s if not get(u, out)]
    print(f"{len(bad)} downloads failed", *bad, sep="\n  ")
    if bad:
        sys.exit(f"{len(bad)} downloads failed")


def table(y: int, name: str) -> pd.DataFrame:
    z = zipfile.ZipFile(FARS / f"FARS{y}NationalCSV.zip")
    member = next(n for n in z.namelist() if n.lower().split("/")[-1] == name)
    d = pd.read_csv(z.open(member), encoding="latin1", low_memory=False)
    d.columns = [c.replace("ï»¿", "").strip().upper() for c in d.columns]
    return d.set_index("ST_CASE")


def places_coded(a: pd.DataFrame, y: int) -> pd.DataFrame:
    st, county = a["STATE"].astype(int).map("{:02d}".format), a["COUNTY"].astype(int).map("{:03d}".format)
    return pd.DataFrame({"year": y, "st": st, "fips": (st + county).replace(COUNTY_RECODE), "city": a["CITY"].astype(int)})


def load_year(y: int) -> pd.DataFrame:
    a = table(y, "accident.csv")
    a = a[a["STATE"] <= 56]                      # Puerto Rico is in some files
    d = places_coded(a, y).assign(deaths=a["FATALS"].astype(float))
    lat, lon = (pd.to_numeric(a[c], errors="coerce") if y >= 2001 else pd.Series(np.nan, a.index)
                for c in ("LATITUDE", "LONGITUD"))
    ok = lat.between(17, 72) & lon.between(-180, -65)     # unknown positions are coded 77.7777, 88.8888, 99.9999
    d["lat"], d["lon"] = lat.where(ok), lon.where(ok)

    # Every road without an interstate, US or state highway sign. States move their local streets between the codes for
    # county, township, city, "other" and "unknown" (Massachusetts in 1994, California in 2018), so those are not told apart.
    sign = a["ROUTE"] if y >= 1987 else a["CL_TWAY"]
    highway = sign.isin([1, 2, 3])
    if y >= 2023:       # New code, "secondary route". Montana, Pennsylvania and South Carolina had these down as state highways.
        highway |= (sign == 12) & a["STATE"].isin([30, 42, 45])
    d["on_local"] = ~highway * d["deaths"]
    # Owner: county, town, city, or a local park, toll or other agency; then not on the inventory, not reported or unknown.
    d["on_locally_owned"] = a["RD_OWNER"].isin([2, 3, 4, 12, 25, 32]) * d["deaths"] if y >= 2015 else np.nan
    d["owner_unknown"] = a["RD_OWNER"].isin([95, 96, 98, 99]) * d["deaths"] if y >= 2015 else np.nan

    # NHTSA's ten imputed blood-alcohol values per crash, in hundredths of a percent; a known value is repeated ten times.
    draws = [f"A{i}" for i in range(1, 11)]
    everyone, drivers = (table(y, f)[draws].reindex(a.index).fillna(0) for f in ("miacc.csv", "midrvacc.csv"))
    d["alcohol_related"] = (everyone >= 1).mean(axis=1) * d["deaths"]
    d["alcohol_impaired"] = (drivers >= 8).mean(axis=1) * d["deaths"]
    d["alcohol_imputed"] = everyone.ne(everyone["A1"], axis=0).any(axis=1) * d["deaths"]
    assert d.index.is_unique
    return d.reset_index(names="case")


def locate(c: pd.DataFrame) -> pd.DataFrame:
    """Add the 2020 place, county subdivision and county around each crash that has coordinates."""
    con = duckdb.connect()
    con.execute("install spatial; load spatial; set threads=2; set memory_limit='2GB'")
    out = []
    for st, p in c[c["lat"].notna()][["id", "st", "lat", "lon"]].groupby("st"):
        con.register("p", p)
        con.execute("create or replace temp table pt as select id, st_point(lon, lat) g from p")
        found = p[["id"]]
        for k, cols in (("place", "PLACEFP place"), ("cousub", "COUSUBFP cousub, COUNTYFP map_county")):
            name = f"tl_2020_{st}_{k}"
            con.execute(f"""create or replace temp table area as select {cols}, st_setcrs(geom, '') geom
                            from st_read('/vsizip/{TIGER}/{name}.zip/{name}.shp')""")
            hit = con.sql("select pt.id, area.* exclude (geom) from pt join area on st_intersects(area.geom, pt.g)").df()
            found = found.merge(hit.sort_values(list(hit)).drop_duplicates("id"), on="id", how="left")
        out.append(found)
        print(st, len(p), "located in boundaries", f"{found['cousub'].notna().mean():.4f}", flush=True)
    return c.merge(pd.concat(out), on="id", how="left")


def land_areas() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Incorporated places, and county subdivisions. A settlement chartered after 2020 has no known limits on this map."""
    con = duckdb.connect()
    con.execute("load spatial; set threads=2")
    got = {}
    for k, cols in (("place", "PLACEFP code"), ("cousub", "COUSUBFP code, COUNTYFP county")):
        got[k] = pd.concat([con.sql(f"""select '{st}' st, {cols}, ALAND land from st_read(
            '/vsizip/{TIGER}/tl_2020_{st}_{k}.zip/tl_2020_{st}_{k}.shp') where CLASSFP not like 'U%'""").df()
                            for st in STATE_FIPS.values()])
    return got["place"], got["cousub"]


def government_areas(govs: pd.DataFrame) -> tuple[dict, dict, dict]:
    """Map codes of places and of county subdivisions -> gov_id, and governments that fill whole counties -> counties."""
    who = govs.drop_duplicates("gov_id").set_index("gov_id")
    place, cousub = land_areas()
    county = cousub["st"] + cousub["county"]
    place = place.set_index(place["st"] + place["code"])["land"]
    town = pd.Series(("M" + cousub["st"] + cousub["code"]).to_numpy(), county + cousub["code"])
    # The same township code can stand for townships in two counties. (The 2020 map has Connecticut's former counties.)
    home = town.map(who["county_fips"]) == town.index.str[:5]
    town = town[home | (town.map(who["kind"]) == "municipality") | (town.index.str[:2] == "09")]
    p, s = {c: "M" + c for c in place.index}, town.to_dict()
    # Other codes only for a government whose own code is not on the map: a retired code can be given to another place.
    p.update({c: g for c, g in PLACE_ALIAS.items() if c in p and g[1:] not in p})
    p.update(MERGED)
    s.update({c: g for c, g in COUSUB_ALIAS.items() if c in set(county + cousub["code"]) and g not in set(town)})
    p, s = ({c: g for c, g in m.items() if g in who.index} for m in (p, s))

    county_land = cousub.groupby(county)["land"].sum()
    town_land = pd.Series(cousub["land"].to_numpy(), county + cousub["code"])
    whole = {g: [who["county_fips"][g]] for m, land in ((p, place), (s, town_land)) for c, g in m.items()
             if land[c] == county_land.get(who["county_fips"][g])}
    return p, s, {**whole, **{g: [c] for g, c in WHOLE_COUNTY.items()}, **NEW_YORK_CITY}


def city_codes_by_name(govs: pd.DataFrame) -> pd.DataFrame:
    """FARS city code -> government with that name, for the codes and governments that pair off one to one."""
    g = pd.read_excel(GSA, sheet_name=0, dtype=str).dropna(subset=["City Code", "City Name"])
    g = pd.DataFrame({"st": g["State Code"].str.zfill(2), "city": g["City Code"].astype(int), "name": g["City Name"],
                      "county": g["County Name"], "fips": g["State Code"].str.zfill(2) + g["County Code"].str.zfill(3)})
    g["gov_id"] = [match_one(FIPS_STATE[st], "municipality", name, county, fuzzy=False)[0]
                   for st, name, county in zip(g["st"], g["name"], g["county"])]
    who = govs.drop_duplicates("gov_id").set_index("gov_id")
    # A name found once in a state is matched even if the county differs: Baldwin, New York, is a settlement on Long Island,
    # not the small town upstate. (Connecticut's counties have been replaced since.)
    g = g[(g["fips"] == g["gov_id"].map(who["county_fips"])) | (g["st"] == "09") & g["gov_id"].notna()]
    g = g[["st", "city", "gov_id"]].drop_duplicates()
    g = g[~g.duplicated("gov_id", keep=False) & ~g.duplicated(["st", "city"], keep=False)]
    size = pd.cut(g["gov_id"].map(who["population"]), SIZE_CLASSES).astype(str)
    return g.assign(group=g["gov_id"].map(who["kind"]) + " " + size)


def city_code_map(c: pd.DataFrame, inside: pd.DataFrame, names: pd.DataFrame, need: pd.DataFrame,
                  home: pd.Series) -> pd.DataFrame:
    """For each state and year that needs city codes: which code stands for which government.

    The evidence is crashes since 2001 with both a code and coordinates, from years when the state gave codes about as
    often. A code found by name counts if, for governments of its kind and size in the state taken together, codes and map
    agree. That does not depend on how many crashes the place itself had later. Failing that, a place gets in on its own
    record, which needs enough later crashes, so those rows carry a different method.

    A name can mislead: the police may use "Manchester" for the township around the borough. A code whose later crashes fall
    mostly in one other government, and hardly in the one it was named for, is not used for the named one.

    One code in ten joined the list after 1982. Until a code has been seen, no crash may only mean no code, so "in_use"
    starts the year after the first crash with it, looking back to 1975. (That crash's own year would always count one.)
    """
    coded = c["city"].between(1, 9896)
    use = coded.groupby([c["st"], c["year"]]).mean()
    recent = c.loc[coded & (c["year"] >= 2001), ["city", "fips"]].drop_duplicates()
    seen = pd.concat([places_coded(table(y, "accident.csv"), y) for y in EARLIER] + [c[["year", "st", "fips", "city"]]])
    seen = seen[seen["city"].between(1, 9896)].merge(recent.assign(later=1), on=["city", "fips"], how="left")
    seen["later"] = seen["later"].fillna(0)
    same_list = seen.groupby(["st", "year"])["later"].mean()
    rows, cache = [], {}

    falls = inside.groupby(["st", "city", "gov_id"]).size()         # where the later crashes with each code happened
    by_place, by_city = (pd.MultiIndex.from_frame(names[k]) for k in (["st", "city", "gov_id"], ["st", "city"]))
    here = falls.reindex(by_place).fillna(0).to_numpy()
    most = falls.groupby(["st", "city"]).max().reindex(by_city).fillna(0).to_numpy()
    total = c[c["cousub"].notna()].groupby(["st", "city"]).size().reindex(by_city).fillna(0).to_numpy()
    names = names[~((total >= 5) & (most >= total / 2) & (here <= total / 4))]

    def agree(d):
        return (d["both"] >= MIN_MATCH * d["n_map"]) & (d["both"] >= MIN_MATCH * d["n_code"])

    for st, year in need.itertuples(index=False):
        if same_list.get((st, year), 0) < 0.5:       # New Hampshire used another list of codes until 1985
            continue
        share = use[st]
        near = frozenset(y for y in share.index if y >= 2001 and abs(share[y] / share[year] - 1) <= SAME_PRACTICE)
        if (st, near) not in cache:
            here = inside[(inside["st"] == st) & inside["year"].isin(near)]
            points = c[(c["st"] == st) & c["year"].isin(near) & c["cousub"].notna()]
            n_map, n_code = here["gov_id"].value_counts(), points["city"].value_counts()
            both = here[here["city"].between(1, 9896)].groupby(["gov_id", "city"]).size().rename("both")

            def tally(d):
                return d.assign(n_map=d["gov_id"].map(n_map).astype(float).fillna(0),
                                n_code=d["city"].map(n_code).astype(float).fillna(0))

            own = tally(both.reset_index())
            own["fit"] = 2 * own["both"] / (own["n_map"] + own["n_code"])
            own = own.sort_values("fit", ascending=False).drop_duplicates("gov_id")
            own = own[(own["n_map"] >= MIN_CRASHES) & (own["n_code"] >= MIN_CRASHES)]
            named = tally(names[names["st"] == st]).merge(both.reset_index(), on=["gov_id", "city"], how="left")
            named["both"] = named["both"].fillna(0)
            group = named.groupby("group")[["both", "n_map", "n_code"]].sum()
            group = group[agree(group) & (group[["n_map", "n_code"]].min(axis=1) >= MIN_GROUP)]
            # Whatever its group does, a place stays out if it has enough crashes on either count and fails on that count.
            unfit = pd.concat([(named[n] >= MIN_CRASHES) & (named["both"] < MIN_MATCH * named[n])
                               for n in ("n_map", "n_code")], axis=1).any(axis=1)
            by_group = named[named["group"].isin(group.index) & ~unfit].assign(method="city code")
            by_self = own[agree(own) & ~own["gov_id"].isin(by_group["gov_id"])].assign(method="city code, own record")
            cache[st, near] = pd.concat([by_group, by_self])[["gov_id", "city", "method"]]
        rows.append(cache[st, near].assign(st=st, year=year))
    m = pd.concat(rows, ignore_index=True)
    m = m[~m.duplicated(["st", "year", "city"], keep=False)]          # a code two governments could claim is no use
    seen = seen[seen.groupby(["st", "year"])["later"].transform("mean") >= 0.5]
    seen = seen.merge(m[["st", "city", "gov_id"]].drop_duplicates(), on=["st", "city"])
    seen = seen[(seen["later"] == 1) | (seen["fips"] == seen["gov_id"].map(home))]
    first = seen.groupby(["gov_id", "city"])["year"].min().rename("first").reset_index()
    m = m.merge(first, on=["gov_id", "city"], how="left")
    m["in_use"] = m["year"] > m["first"]
    return m.drop(columns="first")


SUMS = {"fatal_crashes": "one", "deaths": "deaths", "alcohol_related_deaths": "alcohol_related",
        "alcohol_impaired_deaths": "alcohol_impaired", "alcohol_imputed": "alcohol_imputed",
        "deaths_on_local_roads": "on_local", "deaths_on_locally_owned_roads": "on_locally_owned",
        "deaths_owner_unknown": "owner_unknown"}


def panel(rows: pd.DataFrame, frame: pd.DataFrame) -> pd.DataFrame:
    """Sum crashes by government and year on to the frame of covered government-years. No crash means zero."""
    s = rows.assign(one=1.0).groupby(["gov_id", "year"])[list(SUMS.values())].sum()
    s.columns = list(SUMS)
    return frame.merge(s.reset_index(), on=["gov_id", "year"], how="left").fillna({c: 0.0 for c in SUMS})


def build() -> pd.DataFrame:
    c = pd.concat([load_year(y) for y in YEARS], ignore_index=True)
    c["id"] = np.arange(len(c))
    c = locate(c)
    # Alaska's boroughs have been redrawn often, so use the map where there are coordinates.
    alaska = (c["st"] == "02") & c["map_county"].notna()
    c.loc[alaska, "fips"] = "02" + c.loc[alaska, "map_county"]
    located = c[c["year"] >= 2001].groupby(["st", "year"])["cousub"].apply(lambda s: s.notna().mean())

    govs = load_govs()
    govs = govs[govs["kind"] != "school_district"]
    county_ids = set(govs.loc[govs["kind"] == "county", "gov_id"].str[1:])

    # Counties
    first = {f: (2001 if f in ALASKA_REDRAWN else ALASKA_FROM) if f[:2] == "02" else COUNTY_FROM.get(f, 1982)
             for f in county_ids if f[:2] != "09"}
    frame = pd.DataFrame([("C" + f, y) for f, y0 in first.items() for y in YEARS if y >= y0], columns=["gov_id", "year"])
    known = c["fips"].isin(county_ids).groupby([c["st"], c["year"]]).mean()
    county_rows = c[c["fips"].isin(first)].assign(gov_id=lambda d: "C" + d["fips"])
    counties = panel(county_rows, frame).assign(method="county code")
    counties["located_share"] = [known[g[1:3], y] for g, y in zip(counties["gov_id"], counties["year"])]

    # Connecticut's planning regions replaced its counties in 2022. FARS still uses the old codes, so go by town.
    gaz = pd.read_csv(COUSUBS, sep="|", dtype=str)
    region = {g[5:]: "C" + g[:5] for g in gaz["GEOID"] if g[:2] == "09"}
    ct = c[(c["st"] == "09") & c["cousub"].notna()].assign(gov_id=lambda d: d["cousub"].map(region)).dropna(subset="gov_id")
    frame = pd.DataFrame([(g, y) for g in sorted(set(region.values()) & set(govs["gov_id"])) for y in range(2001, 2025)],
                         columns=["gov_id", "year"])
    regions = panel(ct, frame).assign(method="coordinates")
    regions["located_share"] = [located["09", y] for y in regions["year"]]

    # Cities and towns
    towns = govs[govs["gov_id"].str[0] == "M"]
    p, s, whole = government_areas(towns)
    in_place = c.assign(gov_id=(c["st"] + c["place"]).map(p)).dropna(subset="gov_id")
    in_cousub = c.assign(gov_id=(c["st"] + c["map_county"] + c["cousub"]).map(s)).dropna(subset="gov_id")
    inside = pd.concat([in_place, in_cousub]).drop_duplicates(["id", "gov_id"])       # a village and its township both count
    years = pd.MultiIndex.from_product([sorted(STATE_FIPS.values()), YEARS], names=["st", "year"])
    share = located.reindex(years).fillna(0).rename("located_share").reset_index()
    need = share[share["located_share"] < FILL_BELOW][["st", "year"]]
    mapped = pd.DataFrame({"gov_id": sorted((set(p.values()) | set(s.values())) - set(whole))})
    mapped["st"] = mapped["gov_id"].str[1:3]
    names = city_codes_by_name(towns)
    codes = city_code_map(c, inside[~inside["gov_id"].isin(whole)], names[names["gov_id"].isin(mapped["gov_id"])], need,
                          home=towns.drop_duplicates("gov_id").set_index("gov_id")["county_fips"])
    by_code = c[c["cousub"].isna()].merge(codes, on=["st", "year", "city"])
    full = mapped.merge(share[share["located_share"] >= MIN_LOCATED], on="st")
    frame = full.merge(codes.drop(columns="city"), on=["gov_id", "year", "st"], how="outer").drop(columns="located_share")
    frame = frame.merge(share, on=["st", "year"])
    frame = frame[(frame["located_share"] >= MIN_LOCATED) | (frame["in_use"] == True)]          # noqa: E712 (it has gaps)
    by_map = frame["located_share"] > 0
    frame["method"] = np.where(by_map & frame["method"].notna(), "coordinates and " + frame["method"].fillna(""),
                               frame["method"].fillna("coordinates"))
    frame.loc[frame["located_share"] >= MIN_LOCATED, "method"] = frame["method"].str.removesuffix(", own record")
    frame = frame[["gov_id", "year", "method", "located_share"]]
    cities = panel(pd.concat([inside[~inside["gov_id"].isin(whole)], by_code]), frame)

    # Cities that are whole counties
    w = pd.DataFrame([(g, "C" + f) for g, fs in whole.items() for f in fs], columns=["gov_id", "county"])
    x = w.merge(counties, left_on="county", right_on="gov_id", suffixes=("", "_c")).drop(columns=["gov_id_c", "method"])
    x = x.groupby(["gov_id", "year"], as_index=False).agg({**{k: "sum" for k in SUMS}, "located_share": "min"})
    d = pd.concat([counties, regions, cities, x.assign(method="county code")], ignore_index=True)

    d["alcohol_imputed_share"] = (d.pop("alcohol_imputed") / d["deaths"]).where(d["deaths"] > 0)
    d.loc[d["year"] < 2015, ["deaths_on_locally_owned_roads", "deaths_owner_unknown"]] = np.nan
    # Texas in every year, Michigan until 2017 and a few others do not say who owns most roads: a zero there means nothing.
    o = c.groupby(["st", "year"])[["owner_unknown", "deaths"]].sum()
    blank = o.index[o["owner_unknown"] > (1 - MIN_OWNER) * o["deaths"]]
    d.loc[pd.MultiIndex.from_arrays([d["gov_id"].str[1:3], d["year"]]).isin(blank), "deaths_on_locally_owned_roads"] = np.nan
    whole_numbers = ["fatal_crashes", "deaths", "deaths_on_local_roads", "deaths_on_locally_owned_roads",
                     "deaths_owner_unknown"]
    d[whole_numbers] = d[whole_numbers].astype("Int32")
    cols = ["gov_id", "year", "fatal_crashes", "deaths", "alcohol_related_deaths", "alcohol_impaired_deaths",
            "alcohol_imputed_share", "deaths_on_local_roads", "deaths_on_locally_owned_roads", "deaths_owner_unknown",
            "method", "located_share"]
    d = d[cols].sort_values(["gov_id", "year"], ignore_index=True)
    assert not d.duplicated(["gov_id", "year"]).any()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    d.to_parquet(OUT, index=False)
    print(d.shape, d["gov_id"].nunique(), "governments")
    return d


# Final counts of US deaths: NHTSA Quick Facts 2024 (rosap.ntl.bts.gov/view/dot/91902) and, for 1982 to 2017, IIHS's copy
# of NHTSA's series (iihs.org, "overview of fatality facts").
US_DEATHS = {1982: 43945, 1990: 44599, 2000: 41945, 2007: 41259, 2010: 32999, 2017: 37473, 2022: 42721, 2023: 41025,
             2024: 39254}
# NHTSA, Traffic Safety Facts 2021, table 124: deaths in large cities, first count, by the police report's city code.
CITY_DEATHS_2021 = {
    "New York": ("M3651000", 252), "Los Angeles": ("M0644000", 332), "Chicago": ("M1714000", 233),
    "Houston": ("M4835000", 337), "Phoenix": ("M0455000", 291), "Philadelphia": ("M4260000", 133),
    "San Antonio": ("M4865000", 200), "Dallas": ("M4819000", 228), "Jacksonville": ("M1235000", 180),
    "Columbus OH": ("M3918000", 97), "Indianapolis": ("M1836003", 144), "Seattle": ("M5363000", 45),
    "Detroit": ("M2622000", 150), "Milwaukee": ("M5553000", 71), "Boston": ("M2507000", 32),
    "Las Vegas": ("M3240000", 34), "Albuquerque": ("M3502000", 133), "Springfield MA": ("M2567000", 6)}


def state_breaks(raw: pd.DataFrame, part: str, least: float, sure: float) -> list[tuple[str, int, float]]:
    """Years in which a part of a state's deaths jumps, as a share of them, by `least` more than in the whole country.

    Up to three years are set against the three before, so that a break in the last two years shows as well. A jump must
    also be `sure` standard errors from none; of several within two years, the largest is given.
    """
    def windows(x):
        return x[::-1].rolling(3, min_periods=1).sum()[::-1], x.shift(1).rolling(3, min_periods=1).sum()

    a, b = windows(raw.groupby(["year", "st"])[[part, "deaths"]].sum().unstack())
    us, us_before = windows(raw.groupby("year")[[part, "deaths"]].sum())
    step = (a[part] / a["deaths"] - b[part] / b["deaths"]).sub(
        us[part] / us["deaths"] - us_before[part] / us_before["deaths"], axis=0)
    p = (a[part] + b[part]) / (a["deaths"] + b["deaths"])
    t = pd.DataFrame({"step": step.stack(), "se": np.sqrt(p * (1 - p) * (1 / a["deaths"] + 1 / b["deaths"])).stack()})
    t = t[(t["step"].abs() >= least) & (t["step"].abs() >= sure * t["se"])].reset_index()
    t = t[[abs(r.step) == t[(t["st"] == r.st) & ((t["year"] - r.year).abs() <= 2)]["step"].abs().max()
           for r in t.itertuples()]].sort_values(["st", "year"])
    return [(FIPS_STATE[r.st], r.year, round(r.step, 2)) for r in t.itertuples()]


def check() -> None:
    d = pd.read_parquet(OUT)
    who = load_govs().drop_duplicates("gov_id").set_index("gov_id").query("kind != 'school_district'")
    d["kind"], d["st"] = d["gov_id"].map(who["kind"]), d["gov_id"].str[1:3]
    assert not d.duplicated(["gov_id", "year"]).any() and d["kind"].notna().all()
    assert (d["deaths"] >= d["fatal_crashes"]).all() and ((d["deaths"] == 0) == (d["fatal_crashes"] == 0)).all()
    for part, total in (("alcohol_impaired_deaths", "alcohol_related_deaths"), ("alcohol_related_deaths", "deaths"),
                        ("deaths_on_local_roads", "deaths"), ("deaths_on_locally_owned_roads", "deaths")):
        x = d.dropna(subset=[part, total])
        print(f"{part} > {total}: {(x[part].astype(float) > x[total].astype(float) + 1e-9).sum()} rows")

    raw = pd.concat([load_year(y)[["year", "st", "deaths", "on_local", "alcohol_impaired"]] for y in YEARS])
    us = raw.groupby("year")["deaths"].sum()
    print("\nUS deaths, files against published:", {y: (int(us[y]), n) for y, n in US_DEATHS.items()})
    assert all(us[y] == n for y, n in US_DEATHS.items())
    counties = d[(d["kind"] == "county") & (d["st"] != "09")].groupby("year")["deaths"].sum()
    rest = us - raw[raw["st"] == "09"].groupby("year")["deaths"].sum()
    print("Share of deaths outside Connecticut that reach a county row:", (counties / rest).astype(float).round(4).to_dict())

    local = raw.groupby("year")["on_local"].sum() / us
    print(f"\nShare of US deaths on local roads: lowest year {local.min():.3f}, highest {local.max():.3f}")
    print("States where it shifts by 10 points or more beyond the national change:", state_breaks(raw, "on_local", 0.1, 5))
    # NHTSA fills in missing alcohol results partly from what the police wrote, so a new police form can move a whole state.
    print("States where the alcohol-impaired share shifts by 6 points or more beyond the national change:",
          state_breaks(raw, "alcohol_impaired", 0.06, 4))

    f = pd.read_csv(FHWA)
    fips = {STATE_NAME[ab]: st for ab, st in STATE_FIPS.items()} | {"Dist. of Columbia": "11"}
    f["st"] = f["state"].map(fips)
    f = f.dropna(subset="st").groupby(["st", "year"])["fatalities"].sum()
    both = pd.concat([raw.groupby(["st", "year"])["deaths"].sum(), f], axis=1, join="inner")
    gap = both["deaths"] - both["fatalities"]
    print(f"\nState-years against FHWA table FI-20: {len(gap)}, identical {(gap == 0).mean():.3f}, "
          f"within 2 {(gap.abs() <= 2).mean():.3f}")

    x = d[d["year"] == 2021].set_index("gov_id")["deaths"]
    print("\n2021 deaths, this panel against NHTSA's city table:",
          {c: (int(x[g]), n) for c, (g, n) in CITY_DEATHS_2021.items()})

    show = [1982, 1990, 1995, 2000, 2001, 2002, 2003, 2004, 2005, 2006, 2007, 2008, 2013, 2024]
    has = pd.DataFrame({y: who.index.isin(d.loc[d["year"] == y, "gov_id"]) for y in show}, who.index)
    print("\nShare of governments with a row, by kind and year; then the share of their residents")
    for weight in (pd.Series(1, who.index), who["population"].fillna(0)):
        total = weight.groupby(who["kind"]).sum()
        print(has.mul(weight, axis=0).groupby(who["kind"]).sum().div(total, axis=0).round(3).to_string())
    t = d[d["kind"] != "county"]
    print("\nGovernments covered, by kind, method and year")
    print(t.groupby(["kind", "method", "year"]).size().unstack("year").fillna(0).astype(int)[show].to_string())
    print("\nShare of rows with no death:", d["deaths"].eq(0).groupby([d["kind"], d["method"]]).mean().round(3).to_dict())
    m, v = (t.pivot(index="gov_id", columns="year", values=c) for c in ("method", "deaths"))
    old, new = [1997, 1998, 1999, 2000], [2005, 2006, 2007]
    v = v[(m[old] == "city code").all(axis=1) & (m[new] == "coordinates").all(axis=1)].astype(float)
    print(f"\nChange of method: deaths a year in {len(v)} places by city code 1997-2000 {v[old].sum().mean():.0f}, "
          f"by map 2005-07 {v[new].sum().mean():.0f}; US {us[old].mean():.0f}, {us[new].mean():.0f}")

    # Zeros from before a city code existed would show as empty first years that the place's later crashes make unlikely.
    total = raw.groupby(["st", "year"]).size()
    t = t.assign(crashes=t["fatal_crashes"].astype(float), of=[total[k] for k in zip(t["st"], t["year"])])
    later = t[t["method"].str.startswith("coordinates")].groupby("gov_id")[["crashes", "of"]].sum()
    e = t[t["method"].str.startswith("city code") & (t["year"] <= 2000)].sort_values(["gov_id", "year"])
    empty = e.groupby("gov_id")["crashes"].cumsum() == 0
    due = (e["of"] * e["gov_id"].map(later["crashes"] / later["of"])).where(empty, 0).groupby(e["gov_id"]).sum()
    print(f"\nEmpty first years with odds under 1 in 1000: {(np.exp(-due) < 0.001).sum()} of {len(due)} places by city code")

    # A break in how a state places its crashes would show as a jump in the share that falls in the same set of cities.
    total = total.unstack()
    print("\nYearly change in places' share of their state's crashes, in standard errors (chance alone gives sd 1)")
    for kind in ("municipality", "township"):
        places, z = t[t["kind"] == kind].pivot(index="gov_id", columns="year", values="crashes"), {}
        for y in YEARS[1:]:
            x = places[[y - 1, y]].dropna().groupby(lambda g: g[1:3]).sum()
            x = x[x.sum(axis=1) >= 30]
            n = total.loc[x.index, [y - 1, y]]
            p = x.sum(axis=1) / n.sum(axis=1)
            z[y] = (x[y] / n[y] - x[y - 1] / n[y - 1]) / np.sqrt(p * (1 - p) * (1 / n).sum(axis=1)).where(p < 1)
        z = pd.DataFrame(z)
        for name, part in (("1983-2000", z.loc[:, :2000]), ("2001, new method", z[[2001]]), ("2002-2024", z.loc[:, 2002:])):
            q = part.stack().dropna()
            print(f"{kind}, {name}: {len(q)} state-years, mean {q.mean():.2f}, sd {q.std():.2f}, "
                  f"beyond 3: {[(FIPS_STATE[s], y) for s, y in q.index[q.abs() > 3]]}")


if __name__ == "__main__":
    {"fetch": fetch, "build": build, "check": check}[sys.argv[1]]()
