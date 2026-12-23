"""Housing permits and population by local government and year.

    python -m closecalls.outcomes.permits_population fetch|build|check          (PYTHONPATH=src)

What the numbers mean, and what could mislead: docs/data/permits.md and docs/data/population.md
"""
from __future__ import annotations

import csv
import re
import subprocess
import sys
import time

import duckdb
import numpy as np
import pandas as pd
from rapidfuzz import fuzz

from closecalls.geo import FIPS_STATE, RAW, ROOT, STATE_FIPS, load_govs, norm, place_keys

BPS, POP = RAW / "bps", RAW / "popest"
OUT = ROOT / "data" / "interim" / "outcomes"
FETCH = ROOT / "src" / "closecalls" / "fetch.sh"
YEARS = range(1980, 2026)
REGIONS = {"ne": "Northeast", "mw": "Midwest", "so": "South", "we": "West"}
BPS_WEB = "https://www2.census.gov/econ/bps"
POP_WEB = "https://www2.census.gov/programs-surveys/popest"

# Counties whose code changed: old code -> code in the master list.
COUNTY_NOW = {"12025": "12086", "29193": "29186", "46113": "46102", "02270": "02158", "51780": "51083"}


# ---------------------------------------------------------------------------------------------------------- downloads

def sources() -> list[tuple[str, object]]:
    """Every file the build and the checks read: (web address, where it goes)."""
    s = [(f"{BPS_WEB}/Place/{name}%20Region/{r}{y}a.txt", BPS / "place" / f"{r}{y}a.txt")
         for y in YEARS for r, name in REGIONS.items()]
    s += [(f"{BPS_WEB}/State/st{y}a.txt", BPS / "state" / f"st{y}a.txt") for y in YEARS]
    s += [(f"{BPS_WEB}/Documentation/placeasc.pdf", BPS / "placeasc.pdf"),
          ("https://www.census.gov/construction/bps/xls/annualhistorybystate.xls", BPS / "annualhistorybystate.xls"),
          ("https://www2.census.gov/geo/docs/maps-data/data/rel/zcta_county_rel_10.txt", BPS / "zcta_county_rel_10.txt"),
          ("https://www2.census.gov/geo/docs/reference/county_adjacency/county_adjacency2023.txt",
           BPS / "county_adjacency2023.txt")]
    s += [(f"{POP_WEB}/{path}", POP / path.split("/")[-1]) for path in (
        "tables/1990-2000/2000-subcounties-evaluation-estimates/sc2000f_us.txt",
        "datasets/2000-2010/intercensal/cities/sub-est00int.csv",
        "datasets/2010-2020/intercensal/cities/sub-est2020int.csv",
        "datasets/2020-2025/cities/totals/sub-est2025.csv",
        "technical-documentation/file-layouts/1990-2000/stch-intercensal_layout.txt",
        *(f"tables/1990-2000/intercensal/st-co/stch-icen{y}.txt" for y in range(1990, 2000)),
        # published totals, only to check against
        "tables/1990-2000/intercensal/national/us-est90int-07.csv",
        "tables/2000-2010/intercensal/state/st-est00int-01.csv",
        "tables/2010-2020/intercensal/national/nst-est2020int-pop.xlsx",
        "tables/2020-2025/state/totals/NST-EST2025-POP.xlsx")]
    return s


def fetch():
    failed = []
    for url, out in sources():
        if out.exists():
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        r = subprocess.run(["bash", str(FETCH), url, str(out)], capture_output=True, text=True)
        print(out.name, (r.stdout + r.stderr).strip(), flush=True)
        if r.returncode:
            failed.append(url)
        time.sleep(1.5)
    if failed:
        sys.exit("not downloaded:\n" + "\n".join(failed))


# ------------------------------------------------------------------------------------------- permits: read the files

SIZES = ["units_1", "units_2", "units_34", "units_5plus"]
# The survey marks offices that count only some sizes of building (1988-2013; the marks stop, the limits may not).
LIMITED = {"@1": "5+ unit buildings only", "@2": "1-4 unit buildings only", "@4": "1-3 unit buildings only",
           "@5": "1-2 unit buildings only"}
# Montana counties (Gallatin, Lake, Missoula) that kept the first mark after they had begun to count houses as well.
HOUSES_FROM = {"30031": 2004, "30047": 2004, "30063": 2005}


def tidy(raw: str) -> str:
    """Office name without leader dots and footnote marks, spelled the way geo.norm spells names."""
    s = re.sub(r"\(N\)|[#*]|@\d|(?<=[a-z])\d$", " ", re.sub(r"[ .]+$", "", raw)).replace(",", " ").strip()
    s = re.sub(r" +(TN|VA|AR|TX|KS|MO|KANS)$", "", s)                     # Bristol TN and VA, Kansas City KS and MO
    s = re.sub(r"(?i)\b(CO\.?|COUNTY|PAR\.?|PARISH) PT\b", r"\1 PART", s)
    return norm(s).replace("W00D", "WOOD")


def read_place_file(path) -> list[tuple]:
    """The last 24 columns are always buildings, units and value for four sizes: first with imputation, then reported."""
    rows = list(csv.reader(open(path, encoding="latin-1")))
    head = [" ".join(f"{a} {b}".split()) for a, b in zip(rows[0], rows[1])]
    name_at = [b.strip() for b in rows[1]].index("Name")
    months_at = [b.strip() for b in rows[1]].index("Months Rep")
    code_at = [head.index(h) if h in head else None for h in ("FIPS Place Code", "FIPS MCD Code", "Zip Code")]
    year, out = int(path.stem[2:6]), []
    for r in rows[2:]:
        if len(r) < 35 or not r[-1].strip():
            continue
        v = [int(x) for x in r[-24:]]
        codes = ["" if i is None else r[i].strip() for i in code_at]
        out.append((year, r[1].strip().zfill(2), r[2].strip().zfill(6), r[3].strip().zfill(3),
                    ",".join(r[name_at:-24]).strip(), *codes, int(r[months_at]), *v[1:12:3], sum(v[13::3]), sum(v[2:12:3])))
    return out


def read_permits() -> pd.DataFrame:
    rows = [r for f in sorted((BPS / "place").glob("*a.txt")) for r in read_place_file(f)]
    d = pd.DataFrame(rows, columns=["year", "st", "office", "county", "raw", "place", "mcd", "zip", "months_reported",
                                    *SIZES, "units_reported", "value_dollars"])
    d["zip"] = d.zip.str[:5]
    d = d[d.st.isin(FIPS_STATE)].reset_index(drop=True)                    # leaves out Puerto Rico and the Virgin Islands
    d["county"] = (d.st + d.county).replace(COUNTY_NOW)
    d["name"] = d.raw.map({n: tidy(n) for n in d.raw.unique()})
    d["units_total"] = d[SIZES].sum(axis=1)
    d["limit"] = d.raw.str.extract(r"(@\d)")[0].map(LIMITED)
    d.loc[d.name.str.contains("UNINC") & (d.year >= d.county.map(HOUSES_FROM)), "limit"] = None
    return d


# -------------------------------------------------------------------------------- permits: which government is each office?

SUFFIX = re.compile(r" (CHARTER TOWNSHIP|TOWNSHIP|TOWN|VILLAGE|BOROUGH|CITY|PLANTATION|MUNICIPALITY|CORPORATION)$")
TOWN_IS_TOWNSHIP = {"CT", "ME", "MA", "NH", "RI", "VT", "NY", "WI", "MN"}
COUNTY_WORDS = re.compile(r"\b(COUNTY|PARISH|PARRISH|UNI\w*ATED?|UNINC|ININC|BAL OF C\w*|CENSUS DIV|\w+ ZON(ING)?( DISTRICT)?)\b")
PLACES_NOT_COUNTIES = {"COUNTY LINE TOWN", "PARISH TOWN", "PARISH VILLAGE", "MADISON TOWNSHIP PICKAWAY COUNTY"}

# Governments made by a merger: mostly a city with its county, a few pairs of neighbours. From the first year given, every
# office in the county with such a name reports for the merged government. Before it, the places had other borders, so
# their own rows get no id. (Mergers before 1980 have 1980 here.)
MERGED = [("02020", "ANCHORAGE", 1980, "M0203000"), ("02110", "JUNEAU", 1980, "M0236400"),
          ("02220", "SITKA", 1980, "M0270540"), ("02275", "WRANGELL", 1980, "M0286380"),
          ("02230", "MUNICIPALITY OF SKAGWAY", 2008, "C02230"), ("02232", "SKAGWAY", 2008, "C02230"),
          ("12031", "JACKSONVILLE(?! BEACH)", 1980, "M1235000"),
          ("13021", "MACON|BIBB COUNTY", 2014, "M1349008"), ("13053", "CUSSETA|CHATTAHOOCHEE", 2004, "M1321017"),
          ("13059", "ATHENS|CLARKE COUNTY", 1992, "M1303436"), ("13239", "GEORGETOWN|QUITMAN", 2007, "M1332528"),
          ("13245", "AUGUSTA|RICHMOND COUNTY", 1996, "M1304204"), ("13307", "WEBSTER COUNTY", 2009, "M1381128"),
          ("15003", "HONOLULU", 1980, "M1517000"), ("18097", "INDIANAPOLIS$", 1980, "M1836003"),
          ("21067", "LEXINGTON", 1980, "M2146027"), ("21111", "LOUISVILLE|JEFFERSON COUNTY", 2003, "M2148003"),
          ("30023", "ANACONDA|DEER LODGE COUNTY", 1980, "M3001675"), ("30093", "BUTTE", 1980, "M3011390"),
          ("36005", "BRONX BOROUGH", 1980, "M3651000"), ("36047", "BROOKLYN BOROUGH", 1980, "M3651000"),
          ("36061", "MANHATTAN BOROUGH", 1980, "M3651000"), ("36081", "QUEENS BOROUGH", 1980, "M3651000"),
          ("36085", "STATEN ISLAND BOROUGH", 1980, "M3651000"), ("47037", "NASHVILLE", 1980, "M4752004"),
          ("47127", "LYNCHBURG|MOORE COUNTY", 1987, "M4744382"),
          ("47169", "HARTSVILLE|TROUSDALE COUNTY", 2004, "M4732742"),
          ("05107", "HELENA|WEST HELENA", 2006, "M0531190"), ("13271", "MC ?RAE|HELENA", 2015, "M1349100"),
          ("27019", "NORWOOD|YOUNG AMERICA$", 1997, "M2747520"), ("27139", "ELKO|NEW MARKET$", 2006, "M2718662"),
          ("34021", "PRINCETON(?: BOROUGH| TOWNSHIP)?$", 2013, "M3460900"),
          ("45063", "BATESBURG|LEESVILLE", 1995, "M4504300"), ("55059", "SALEM|SILVER LAKE", 2017, "M5571163")]
# Offices shared by a county and a city that is still separate. The row goes to the county.
JOINT = re.compile("^(?:ATHENS CLARKE|CHATSWORTH|CLAREMORE|COLORADO SPRINGS|DANVILLE|HARTSVILLE|KODIAK CITY|LIMA|MACON BIBB)")
# Places that took a new name and a new office number together, and a town listed as the village where it has its office.
RENAMED = {("26125", "AVON TOWNSHIP"): "M2669035",                         # Rochester Hills
           ("26125", "PONTIAC TOWNSHIP"): "M2604105",                      # Auburn Hills
           ("26099", "EAST DETROIT"): "M2624290",                          # Eastpointe
           ("34027", "PASSAIC TOWNSHIP"): "M3441362",                      # Long Hill
           ("17031", "WESTHAVEN VILLAGE"): "M1756627",                     # Orland Hills
           ("17031", "EAST CHICAGO HEIGHTS VILLAGE"): "M1726710",          # Ford Heights
           ("17197", "PARK FOREST SOUTH VILLAGE"): "M1776935",             # University Park
           ("17111", "SUNNYSIDE VILLAGE"): "M1738479",                     # Johnsburg
           ("13051", "SAVANNAH BEACH"): "M1378036",                        # Tybee Island
           ("09011", "JEWETT CITY BOROUGH"): "M0933900"}                   # Griswold town, under its own name from March 1992 on
# Names printed wrongly in one year: (state, office number, year).
MISPRINTED = {("55", "152500", 1985): "PEWAUKEE VILLAGE",                  # printed as plain Pewaukee
              ("51", "006600", 1982): "BEDFORD"}                           # the city, printed as Bedford County
# Offices that carry another office's numbers. Found by eye, among places with far more permits than new residents and among
# pairs of offices with (nearly) the same homes and dollars in one year, where the figure fits the history of only one of them.
# The years run on through the estimates that the survey made from the wrong report.
WRONG_NUMBERS = [("M3954040", 1993, 2012, "Newark OH reported for all of Licking County"),
                 ("M5568625", 1998, 2003, "Rock town WI has the numbers of Marshfield city"),
                 ("M2649560", 2001, 2006, "Lowell township MI has the numbers of Cascade township"),
                 ("M2769952", 1992, 1992, "White Bear Lake township MN has the numbers of White Bear township"),
                 ("M3647537", 1980, 1994, "Milton town NY has the numbers of Marlborough, where there is a hamlet called Milton"),
                 ("M4237480", 2004, 2024, "Jackson, Venango County PA has the numbers of Jackson, Snyder County"),
                 ("M2637840", 1995, 2000, "Hersey township MI has the numbers of the Osceola County office"),
                 ("M2643900", 1990, 1994, "Krakow township MI has the numbers of Alpena city"),
                 ("M0168280", 1998, 2006, "Sardis City AL has the numbers of Boaz city"),
                 ("M3656088", 2004, 2011, "Painted Post village NY has the numbers of Erwin town"),
                 ("M0844320", 2002, 2002, "Leadville CO has the numbers of Lake County"),
                 ("C13019", 2023, 2023, "Berrien County GA has the numbers of Ray City"),
                 ("M1315508", 1992, 1992, "Chatsworth GA reported for all of Murray County"),
                 ("M1330732", 2006, 2012, "Forsyth GA has the numbers of Monroe County"),
                 ("M1376168", 1985, 1993, "Thomaston GA has the numbers of Upson County"),
                 *[(gov, 2016, 2017, "Minidoka County ID and its three cities sent one shared figure")
                   for gov in ("C16067", "M1637360", "M1661210")],
                 ("M1670660", 2016, 2016, "Minidoka County ID and its three cities sent one shared figure"),
                 ("M1782309", 2015, 2015, "Windsor village IL has the numbers of Princeton city"),
                 ("M1814716", 1990, 1990, "Columbia City IN has the numbers of Whitley County"),
                 ("M1839366", 2005, 2007, "Kempton town IN has the numbers of Kendallville city"),
                 ("M1879964", 2024, 2024, "Walton town IN has the numbers of Cass County"),
                 ("M1982740", 1992, 2014, "Waukon IA has the numbers of Allamakee County"),
                 ("M2652760", 2020, 2020, "Mecosta village MI has the numbers of Morton township"),
                 ("M2668400", 1988, 1989, "Richmond township MI has the numbers of Richmond city"),
                 ("M2675680", 2020, 2025, "Springdale township MI has the numbers of Benzie County"),
                 ("M2679160", 2023, 2023, "Tekonsha village MI has the numbers of Albion city"),
                 ("C28151", 1995, 2004, "Washington County MS has the numbers of Greenville city"),
                 ("C31033", 2002, 2003, "Cheyenne County NE has the numbers of Sidney city"),
                 ("M3621589", 2004, 2004, "East Aurora village NY has the numbers of Aurora town"),
                 ("M3624020", 2004, 2004, "Ellicottville village NY has the numbers of Ellicottville town"),
                 ("M3625527", 2008, 2008, "Fayetteville village NY has the numbers of Manlius town"),
                 ("M3626770", 1994, 1994, "Fort Edward village NY has the numbers of Fort Edward town"),
                 ("M3655882", 1999, 1999, "Owego village NY has the numbers of Owego town"),
                 ("M3664320", 1994, 1994, "Rye town NY has the numbers of Rye city"),
                 ("C38059", 1991, 1993, "Morton County ND has the numbers of Mandan city"),
                 ("M4200308", 1997, 1998, "Adams, Cambria County PA has the numbers of Adams, Snyder County"),
                 ("M4283856", 1982, 1989, "West Pittston PA has the numbers of Pittston city"),
                 ("M4775000", 2025, 2025, "Trenton TN has the numbers of Gibson County"),
                 ("C48007", 2003, 2003, "Aransas County TX has the numbers of Aransas Pass city"),
                 ("M4835576", 2025, 2025, "Hurst TX has the numbers of Helotes city"),
                 ("M5485228", 1994, 1996, "Welch WV has the numbers of McDowell County"),
                 ("M5523075", 2017, 2017, "Elderon village WI has the numbers of Nekoosa city"),
                 ("M5546425", 2002, 2012, "Luxemburg town WI has the numbers of Luxemburg village"),
                 ("M5584500", 2024, 2024, "Wausau town WI has the numbers of Wausau city"),
                 ("C13257", 2021, 2025, "Stephens County GA has the numbers of Toccoa city"),
                 ("M1372780", 2015, 2015, "Springfield GA has the numbers of Effingham County"),
                 ("M1384960", 2015, 2016, "Young Harris GA has the numbers of Towns County"),
                 ("C19061", 2021, 2021, "Dubuque County IA has the numbers of Dubuque city"),
                 ("C20111", 2004, 2005, "Lyon County KS has the numbers of Emporia city"),
                 ("C21059", 2002, 2002, "Daviess County KY has the numbers of Owensboro city"),
                 ("M2604320", 1996, 2005, "Au Sable township MI has the numbers of Richfield township"),
                 *[("C30111", first, last, "Yellowstone County MT has the numbers of Billings city")
                   for first, last in ((2013, 2013), (2015, 2020), (2022, 2022), (2024, 2025))],
                 ("M3620951", 2025, 2025, "Dryden village NY has the numbers of Dryden town"),
                 *[("M3624020", first, last, "Ellicottville village NY has the numbers of Ellicottville town")
                   for first, last in ((1983, 1991), (1993, 2000))],
                 ("M3642950", 2003, 2006, "Livonia village NY has the numbers of Livonia town"),
                 ("M3665475", 1996, 2015, "Schaghticoke village NY has the numbers of Schaghticoke town"),
                 ("M4258872", 2008, 2009, "Penn borough, Westmoreland County PA has the numbers of Penn township"),
                 ("M4279504", 2015, 2017, "Valencia borough PA has the numbers of Adams township"),
                 ("M4279504", 2020, 2020, "Valencia borough PA has the numbers of Adams township"),
                 ("C46065", 1993, 1993, "Hughes County SD has the numbers of Pierre city"),
                 ("M4840384", 1999, 1999, "La Joya TX has the numbers of Grapevine city"),
                 ("M4908020", 1988, 1988, "Brian Head UT has the numbers of St. George city"),
                 ("M4950700", 1990, 1990, "Moab UT has the numbers of Grand County"),
                 ("M5405332", 2008, 2009, "Beckley WV has the numbers of Raleigh County"),
                 ("M5531750", 2009, 2016, "Grover, Taylor County WI has the numbers of Grover, Marinette County")]
# Figures that nobody else reported but that cannot be right either. At two people a home, the homes would add a quarter or
# more to the residents, who did not grow in number; three quarters or more are one-family homes, at least five times as many
# as in the years around. Resorts, and towns rebuilt after a disaster, are left alone.
WRONG_NUMBERS += [(gov, first, last, f"{name}: more homes than the place could hold") for gov, first, last, name in (
    ("M0828105", 2021, 2021, "Foxfield CO"), ("M1808092", 1982, 1982, "Brooksburg IN"), ("M1812610", 1999, 1999, "Churubusco IN"),
    ("M1819756", 1993, 1998, "East Germantown IN"), ("M1961365", 2002, 2002, "Panorama Park IA"),
    ("M1961365", 2018, 2018, "Panorama Park IA"), ("M1984835", 2007, 2007, "Westwood IA"), ("M2467400", 2000, 2003, "Rock Hall MD"),
    ("M2637660", 2003, 2007, "Hendricks township MI"), ("M2637660", 2017, 2017, "Hendricks township MI"),
    ("M2682450", 1986, 1986, "Clarkston MI"), ("M2710468", 1993, 1993, "Cedar Mills MN"), ("M2732786", 1980, 1980, "Kent MN"),
    ("M2736530", 1984, 1984, "Leonidas MN"), ("M2764210", 1980, 1980, "Taopi MN"), ("M3445330", 2018, 2024, "Mendham borough NJ"),
    ("M3938192", 2020, 2020, "Jacksonburg OH"), ("M3938192", 2022, 2022, "Jacksonburg OH"),
    ("M3975574", 1990, 1991, "Summitville OH"), ("M4627940", 1997, 1997, "Hazel SD"), ("M5348540", 2021, 2025, "Nespelem WA"),
    ("M5478964", 2004, 2004, "Sylvester WV"), ("M5548175", 2004, 2004, "Maiden Rock WI"),
    ("M5559475", 1982, 1982, "Ogdensburg WI"), ("M5586750", 2020, 2025, "White Lake WI"))]


def squash(s: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", s)


def alike(a: str, b: str) -> bool:
    """The same place written two ways: spacing, small misspellings, or a word left out."""
    ka, kb = [{squash(k) for k in place_keys(n)} for n in (a, b)]
    ta, tb = [set(place_keys(n)[-1].split()) for n in (a, b)]
    return bool(ka & kb) or ta <= tb or tb <= ta or max(fuzz.ratio(x, y) for x in ka for y in kb) >= 85


def office_kind(state: str, name: str) -> str:
    if name.startswith("BALANCE OF STATE") or "UNORGANIZED TERRITORY" in name or name == "WHITE LAKE AREA":
        return "state office or several places"
    if state == "OH" and name.endswith("COUNTY PART"):
        return "Ohio county office for buildings of 4+ families"
    if name in PLACES_NOT_COUNTIES:
        return "place"
    if COUNTY_WORDS.search(name) or (state == "AK" and "BOROUGH" in name) or (state == "SC" and "SCHOOL DISTRICT" in name):
        return "county"
    return "place"


def counties_of_places() -> set[tuple[str, str]]:
    """(gov_id, county) for every county a city, town or township has land in."""
    g = load_govs()
    g = g[g.kind.isin(["municipality", "township"])]
    pairs = set(zip(g.gov_id, g.county_fips))
    for f in ("sub-est00int.csv", "sub-est2020int.csv", "sub-est2025.csv"):
        x = pd.read_csv(POP / f, dtype=str, encoding="latin1", usecols=["SUMLEV", "STATE", "COUNTY", "PLACE"])
        x = x[x.SUMLEV == "157"]
        pairs |= set(zip("M" + x.STATE + x.PLACE, (x.STATE + x.COUNTY).replace(COUNTY_NOW)))
    known = set(g.gov_id)
    return {p for p in pairs if p[0] in known}


class Names:
    """The master list of cities, towns and townships, looked up by name inside one county."""

    def __init__(self):
        g = load_govs().set_index("gov_id")
        self.name, self.kind, self.desc = g.name.to_dict(), g.kind.to_dict(), g.descriptor.to_dict()
        self.county = g.county_fips.to_dict()
        self.counties: dict[str, set] = {}                                 # every county the place has land in
        self.idx: dict[tuple, dict[str, int]] = {}
        for gov, county in counties_of_places():
            self.counties.setdefault(gov, set()).add(county)
            for rank, key in enumerate(place_keys(self.name[gov])):
                self.idx.setdefault((county, squash(key)), {}).setdefault(gov, rank)

    @staticmethod
    def kind_of(state: str, name: str) -> tuple[str, str]:
        """(suffix, kind of government the survey's name stands for)."""
        suffix = m.group(1) if (m := SUFFIX.search(name)) else ""
        rural = "TOWNSHIP" in suffix or suffix == "PLANTATION" or (suffix == "TOWN" and state in TOWN_IS_TOWNSHIP)
        return suffix, "township" if rural else "municipality"

    def could_be(self, name: str, gov: str) -> bool:
        """False for a city, village or incorporated town set against the township around it."""
        return self.kind[gov] == "municipality" or self.kind_of(FIPS_STATE[gov[1:3]], name)[1] == "township"

    def find(self, county: str, name: str, any_kind: bool = False) -> str | None:
        """The government of that name and kind in the county. None when there is no such name, or two that fit."""
        suffix, want = self.kind_of(FIPS_STATE[county[:2]], name)
        for key in place_keys(name):
            hits = {g: r for g, r in self.idx.get((county, squash(key)), {}).items() if any_kind or self.kind[g] == want}
            best = [g for g, r in hits.items() if r == min(hits.values())]
            if len(best) > 1:                                              # a city and a village called Waukesha
                best = [g for g in best if self.desc[g] == (suffix or "CITY")]
            if hits:
                return best[0] if len(best) == 1 else None
        return None


def misfiled(d: pd.DataFrame, names: Names) -> pd.Series:
    """True where the survey's form went to a place of the same name in another county.

    The files give each office's ZIP code from 1999. The form went astray when that ZIP code is outside the government's
    counties and the counties next to them, but in the county of a namesake. (An office just across the county line is
    usually an inspection agency or a twin town.) The year after is dropped too, as part of it may be wrong, and so are
    later years that the survey filled in from the wrong reports."""
    z = pd.read_csv(BPS / "zcta_county_rel_10.txt", dtype={"ZCTA5": str, "GEOID": str}, usecols=["ZCTA5", "GEOID", "POPPT"])
    z["GEOID"] = z.GEOID.replace(COUNTY_NOW)
    main = z.sort_values("POPPT").drop_duplicates("ZCTA5", keep="last").set_index("ZCTA5").GEOID.to_dict()
    touches = z.groupby("ZCTA5").GEOID.agg(set).to_dict()
    next_to = pd.read_csv(BPS / "county_adjacency2023.txt", sep="|", dtype=str, encoding="latin1")
    next_to = next_to.groupby("County GEOID")["Neighbor GEOID"].agg(set).to_dict()

    def astray(gov, zipcode):
        near = set().union(*(next_to.get(c, {c}) for c in names.counties[gov]))
        return not touches[zipcode] & near and bool(
            names.idx.get((main[zipcode], squash(place_keys(names.name[gov])[-1]))))

    # Connecticut is left out: its counties in the ZIP file are the old ones, and its town names do not repeat.
    ask = d[d.gov_id.isin(names.counties) & d.zip.isin(main) & (d.st != "09")]
    pairs = {p for p in set(zip(ask.gov_id, ask.zip)) if astray(*p)}
    wrong = pd.Series([p in pairs for p in zip(d.gov_id, d.zip)], d.index)
    out = pd.Series(False, d.index)
    office = d.st + d.office
    for _, x in d[office.isin(office[wrong])].sort_values("year").groupby(["st", "office"]):
        before = dropped = False
        for i, now, months in zip(x.index, wrong[x.index], x.months_reported):
            out[i] = dropped = now or before or (dropped and months == 0)
            before = now
    return out


def link_offices(d: pd.DataFrame) -> pd.DataFrame:
    """Add gov_id and link (how it was found, or why there is none)."""
    d = d.assign(gov_id=None, link=None)
    for (state, office, year), name in MISPRINTED.items():
        d.loc[(d.st == state) & (d.office == office) & (d.year == year), "name"] = name
    kinds = d[["st", "name"]].drop_duplicates()
    kinds["kind"] = [office_kind(FIPS_STATE[s], n) for s, n in zip(kinds.st, kinds.name)]
    d = d.merge(kinds, on=["st", "name"], how="left")

    def put(rows, gov, how):
        rows = rows & d.gov_id.isna() & d.link.isna()
        d.loc[rows, "gov_id"] = gov[rows] if isinstance(gov, pd.Series) else gov
        d.loc[rows & d.gov_id.notna(), "link"] = how

    for county, pattern, first, gov in MERGED:
        named = (d.county == county) & d.name.str.contains(f"^(?:{pattern})")
        put(named & (d.year >= first), gov, "merged government")
        d.loc[named & (d.year < first) & (d.kind == "place"), "link"] = "none: place before it merged with another"

    counties = set(load_govs().query("kind == 'county'").gov_id)
    put(d.kind == "county", ("C" + d.county).where(("C" + d.county).isin(counties)), "county code")
    d.loc[d.link.isna() & (d.kind != "place"), "link"] = "none: " + d.kind
    place = d.kind == "place"

    # 1. The files carry place and township codes from 2007. A few are wrong, so the name or the county must agree too.
    names = Names()
    coded = d.loc[place & (d.year >= 2007), ["st", "county", "name", "place", "mcd"]].drop_duplicates()

    def from_code(r) -> str | None:
        for gov in (f"M{r.st}{r.place}", f"M{r.st}{r.mcd}"):
            if gov in names.name and names.could_be(r.name, gov) and (
                    alike(r.name, names.name[gov]) or names.county[gov] == r.county):
                return gov
        return None

    by_code = coded.assign(got=[from_code(r) for r in coded.itertuples(index=False)])
    put(place, d.merge(by_code, on=["st", "county", "name", "place", "mcd"], how="left").got.set_axis(d.index), "code")

    late, office = place & (d.year >= 1992), pd.MultiIndex.from_frame(d[["st", "office"]])
    key = pd.MultiIndex.from_frame(d[["county", "name"]])

    def same_office():
        """From 1992 on one office number is one office."""
        ids = d[late & d.gov_id.notna()].groupby(["st", "office"]).gov_id.agg(lambda s: s.value_counts().index[0])
        put(late, pd.Series(office.map(ids), d.index), "office number")

    def same_name():
        """A name that stands for one government in its county in some years does so in the others."""
        ids = d[place & d.gov_id.notna()].groupby(["county", "name"]).gov_id.agg(
            lambda s: s.iloc[0] if s.nunique() == 1 else None).dropna()
        put(place, pd.Series(key.map(ids), d.index), "name seen with a code")

    # 2. Carry the codes back to 1992. 3. The same name in the same county: first as learned from the coded years, then
    # in the master list.
    same_office()
    same_name()
    put(place, pd.Series(key.map(RENAMED), d.index), "documented new name")
    todo = d.loc[place & d.link.isna(), ["county", "name"]].drop_duplicates()
    found = pd.Series([names.find(*r) for r in todo.itertuples(index=False)], pd.MultiIndex.from_frame(todo), dtype=object)
    put(place, pd.Series(key.map(found), d.index), "name in county")
    same_office()
    same_name()

    # 4. Numbers before 1992 were sometimes given to another place, so follow them only to a similar name.
    early = d[place & (d.year < 1992)]
    known = early[early.gov_id.notna()].groupby(["st", "office", "name"]).gov_id.first().reset_index()
    todo = early.loc[early.link.isna(), ["st", "office", "name"]].drop_duplicates()
    m = todo.merge(known, on=["st", "office"], suffixes=("", "_known"))
    m = m[[alike(a, b) and names.could_be(a, g) for a, b, g in zip(m.name, m.name_known, m.gov_id)]]
    m = m.groupby(["st", "office", "name"]).gov_id.agg(lambda s: s.iloc[0] if s.nunique() == 1 else None).dropna()
    put(place & (d.year < 1992), pd.Series(pd.MultiIndex.from_frame(d[["st", "office", "name"]]).map(m), d.index),
        "old office number, similar name")

    # 5. A town that became a village or a city, or (New Jersey, 1980-83) a township: the only government of that name in the
    #    county, in years when that government has no office of its own. A village and the town around it stay apart.
    own = d[place & d.gov_id.notna()].groupby("gov_id").year.agg(set)
    todo = d[place & d.link.isna() & ~d.name.str.endswith("VILLAGE")]
    for (county, name), x in todo.groupby(["county", "name"]):
        gov = names.find(county, name, any_kind=True)
        if gov and (gov in own.index or names.kind[gov] == "municipality"):
            put(d.index.isin(x.index) & ~d.year.isin(own.get(gov, set())), gov, "changed its legal type")

    d["link"] = d.link.fillna("none: no such government in the master list")

    # 6. Reports that belong to somewhere else.
    d.loc[misfiled(d, names), ["gov_id", "link"]] = None, "none: the form went to a place of the same name in another county"
    for gov, first, last, why in WRONG_NUMBERS:
        d.loc[(d.gov_id == gov) & d.year.between(first, last), ["gov_id", "link"]] = None, "none: " + why
    return d


# ------------------------------------------------------------------------------------------------ permits: the panel

def what_it_covers(d: pd.DataFrame) -> pd.Series:
    """In words, for county offices and for offices that count only small or only large buildings."""
    words = np.select(
        [~d.gov_id.str.startswith("C"), d.name.str.contains(JOINT), d.name.str.contains(r"\bPART\b"),
         d.name.str.contains("UNI|BAL|ZON|SCHOOL")],
        ["", "county and city, one office", "part of the unincorporated area", "unincorporated area"], "county-wide office")
    return (pd.Series(words, d.index) + "; " + d.limit.fillna("")).str.strip("; ")


def build_permits() -> pd.DataFrame:
    d = link_offices(read_permits())
    d["months_reported"] = d.months_reported.clip(upper=12)
    d["units_2to4"] = d.units_2 + d.units_34
    d["imputed_units"] = (d.units_total - d.units_reported).clip(lower=0)  # four rows report more than the survey's own total
    d["covers"] = ""
    d.loc[d.gov_id.notna(), "covers"] = what_it_covers(d[d.gov_id.notna()])
    d[["year", "st", "county", "office", "raw", "place", "mcd", "zip", "units_total", "units_reported", "months_reported",
       "gov_id", "link"]].to_parquet(OUT / "permits_offices.parquet", index=False)

    # Places in two counties and counties split into parts have several offices: add them up, once if they are copies.
    add = ["units_total", "units_1", "units_2to4", "units_5plus", "value_dollars", "imputed_units"]
    x = d[d.gov_id.notna()].sort_values(["gov_id", "year", "units_total", "months_reported"], ascending=[1, 1, 0, 0])
    x = x[~(x.duplicated(["gov_id", "year", *add]) & (x.units_total > 0))]
    g = x.groupby(["gov_id", "year"], sort=False)
    p = g[add].sum().join(g[["months_reported", "covers", "link"]].first()).join(g.size().rename("offices")).reset_index()

    # Years in a row without a single unit. A long run may be true, or the county may have taken over the city's permits.
    none = p.units_total == 0
    starts = ~none | ~none.shift(fill_value=False) | (p.gov_id != p.gov_id.shift()) | (p.year != p.year.shift() + 1)
    p["zero_years"] = p.groupby(starts.cumsum()).gov_id.transform("size").where(none, 0)
    p = p[["gov_id", "year", "units_total", "units_1", "units_2to4", "units_5plus", "value_dollars", "months_reported",
           "imputed_units", "zero_years", "offices", "covers", "link"]]
    p.to_parquet(OUT / "permits.parquet", index=False)
    return p


# ----------------------------------------------------------------------------------------------- population: read the files

# One Census file per decade. Borders are fixed inside a file and differ between files.
FILES = {1990: "sc2000f_us.txt", 2000: "sub-est00int.csv", 2010: "sub-est2020int.csv", 2020: "sub-est2025.csv"}
SOURCE = {1990: "1990s estimate, never revised to Census 2000", 2000: "2000-2010 intercensal",
          2010: "2010-2020 intercensal", 2020: "2020-2025 estimate"}
# Virginia cities that gave up their charter and joined a county: counted with the county in every year.
JOINED_COUNTY = {"51560": "51005", "51515": "51019"}                       # Clifton Forge 2001, Bedford 2013
# Cities merged with their whole county: the county's figures, in every year.
WHOLE_COUNTY = {"M1303436": "C13059", "M1319000": "C13215", "M1321017": "C13053", "M1332528": "C13239", "M1349008": "C13021",
                "M1381128": "C13307", "M1517000": "C15003", "M2148003": "C21111", "M3011390": "C30093", "M4732742": "C47169",
                "M4744382": "C47127", "M4752004": "C47037"}
# Neighbours that merged and got a new code: in files from before the merger, the parts added up.
PARTS = {"M0531190": ["M0531180", "M0574450"],                             # Helena, West Helena
         "M1349100": ["M1349084", "M1337816"],                             # McRae, Helena
         "M1710373": ["M1710370", "M1712203", "M1700958"],                 # Cahokia, Centreville, Alorton
         "M2718662": ["M2718656", "M2745736"],                             # Elko, New Market
         "M5571163": ["M5571125", "M5574025"],                             # Salem, Silver Lake
         "M1726094": ["M1726090", "M1770772"], "M1765240": ["M1765234", "M1781607"],   # Illinois townships
         "M4662073": ["M4650180", "M4662060"]}                             # Strool, Plateau


def read_1990s() -> pd.DataFrame:
    """Table SU-2000-10: two printed blocks with the same rows. Estimates for 1990-2000 and the 2000 census count."""
    lines = open(POP / FILES[1990], encoding="latin-1").read().split("\n")
    one, two = [[r for r in lines if r.startswith(f"  {k}   ") and len(r) == n] for k, n in ((1, 150), (2, 138))]

    def codes(r):
        return r[6:9], r[10:12], r[13:16].strip(), r[17:22].strip(), r[23:28].strip(), r[32:72].strip()

    def numbers(r):
        return [int(x) for x in r[72:].replace(",", "").split()]

    if [codes(r) for r in one] != [codes(r) for r in two]:
        raise ValueError("the two halves of the 1990s file are out of step")
    return pd.DataFrame([(*codes(a), *numbers(a), *numbers(b)) for a, b in zip(one, two)],
                        columns=["SUMLEV", "STATE", "COUNTY", "COUSUB", "PLACE", "NAME", "last", *range(2000, 1989, -1), "first"])


def read_decade(start: int) -> pd.DataFrame:
    """One file: its codes, `first` (census count it starts from), July 1 estimates by year, `last` (the next census)."""
    if start == 1990:
        return read_1990s()
    d = pd.read_csv(POP / FILES[start], dtype=str, encoding="latin1").fillna("")
    d = d.rename(columns={f"ESTIMATESBASE{start}": "first", f"CENSUS{start + 10}POP": "last",
                          **{f"POPESTIMATE{y}": y for y in range(start, start + 11)}})
    num = numeric(d)
    d[num] = d[num].apply(pd.to_numeric)
    return d[[c for c in ("SUMLEV", "STATE", "COUNTY", "COUSUB", "PLACE", "CONCIT", "NAME") if c in d] + num]


def numeric(d: pd.DataFrame) -> list:
    return [c for c in d.columns if isinstance(c, int) or c in ("first", "last")]


def by_code(d: pd.DataFrame) -> pd.DataFrame:
    """One row per government code. Places and towns with land in several counties are added up."""
    county = (d.STATE + d.COUNTY).replace({**COUNTY_NOW, **JOINED_COUNTY})
    d = d.assign(county=county, NAME=d.NAME.str.replace(" (pt.)", ""))
    levels = [("C" + d.county, d.SUMLEV == "050"),
              ("M" + d.STATE + d.PLACE, (d.SUMLEV == "157") & ~d.PLACE.isin(["", "99990"])),
              ("M" + d.STATE + d.COUSUB, d.SUMLEV.isin(["060", "061"]) & ~d.COUSUB.isin(["", "00000"]))]
    if "CONCIT" in d:                                                      # cities merged with part of their county
        levels.append(("M" + d.STATE + d.CONCIT, d.SUMLEV == "170"))
    how = {**dict.fromkeys(numeric(d), "sum"), "NAME": "first", "county": lambda s: frozenset(s)}
    t = pd.concat([d[rows].groupby(code[rows]).agg(how) for code, rows in levels])
    return t[~t.index.duplicated()]                                        # a code at two levels: the place row has all of it


def counties_1990s() -> pd.DataFrame:
    """July 1 population of each county, 1990-1999, consistent with both censuses. Published as counts by age and race."""
    sql = f"""select cast(1900 + cast(substr(line, 1, 2) as int) as int) as year, substr(line, 5, 5) as county,
                     sum(cast(trim(substr(line, 17)) as bigint)) as population
              from read_csv('{POP}/stch-icen199*.txt', columns={{'line': 'varchar'}}, delim='\x01', header=false, quote='',
                            escape='') group by all"""
    with duckdb.connect() as con:
        con.execute("set threads=2; set memory_limit='1500MB'")
        d = con.sql(sql).df()
    d["gov_id"] = "C" + d.county.replace({**COUNTY_NOW, **JOINED_COUNTY})
    return d.pivot_table(index="gov_id", columns="year", values="population", aggfunc="sum")


# --------------------------------------------------------------------------- population: one code per government, all files

def add_missing(t: pd.DataFrame, newer: pd.DataFrame | None) -> pd.DataFrame:
    """Rows for governments that a file lists under other codes. `how` says which rule was used."""
    g = load_govs()
    g = g[g.kind.isin(["municipality", "township"])].set_index("gov_id")
    t = t.assign(how="")
    new = {}
    for gov, county in WHOLE_COUNTY.items():
        new[gov] = {**t.loc[county], "how": "whole county"}
    for gov, parts in PARTS.items():
        if gov not in t.index and set(parts) <= set(t.index):
            new[gov] = {**t.loc[parts, numeric(t)].sum(), "NAME": g.name[gov], "county": t.county[parts[0]], "how": "parts added up"}

    # The same place under an older code: the only unknown code in the county with that name, or else the only one with
    # the same census count. Unorganized territories (UT) are not governments.
    free = t[t.index.str.startswith("M") & ~t.index.isin(g.index) & ~t.NAME.str.contains(r"\bUT\b|unorg", case=False)]
    by_county: dict[str, list] = {}
    for r in free.itertuples():
        for c in r.county:
            by_county.setdefault(c, []).append(r)
    for gov in g.index.difference(t.index).difference(list(new)):
        if newer is not None and gov not in newer.index:                   # it did not exist yet
            continue
        counties = {g.county_fips[gov]} | (set(newer.county[gov]) if newer is not None else set())
        near = {r.Index: r for c in counties for r in by_county.get(c, [])}.values()
        same = [r.Index for r in near if alike(norm(r.NAME.split(" (")[0]), g.name[gov])]
        if not same and newer is not None and newer["first"][gov] >= 50:
            same = [r.Index for r in near if abs(r.last - newer["first"][gov]) <= 0.01 * newer["first"][gov]]
        if len(same) == 1:
            new[gov] = {**t.loc[same[0]], "how": f"listed under code {same[0][3:]}"}
    return pd.concat([t.drop(index=list(new), errors="ignore"), pd.DataFrame.from_dict(new, orient="index")])


def whole_counties(d: pd.DataFrame) -> pd.Series:
    """Cities and towns that take up all of one county or more (Virginia's cities, Philadelphia, New York): their counties."""
    d = d.assign(county="C" + (d.STATE + d.COUNTY).replace({**COUNTY_NOW, **JOINED_COUNTY}),
                 gov_id="M" + d.STATE + d.PLACE.where(d.SUMLEV == "157", d.COUSUB))
    people = d[d.SUMLEV == "050"].groupby("county")["last"].sum()
    part = d[d.SUMLEV.isin(["060", "157"])].groupby(["gov_id", "county"], as_index=False)["last"].sum()
    part["all"] = part["last"] == part.county.map(people)
    return part[part.groupby("gov_id")["all"].transform("all")].groupby("gov_id").county.agg(list)


def build_population() -> pd.DataFrame:
    files, newer = {}, None
    for start in sorted(FILES, reverse=True):
        newer = files[start] = add_missing(by_code(read_decade(start)), newer)

    # The 1990s estimates never saw the 2000 census. `april` is what they imply for the day of that census. Counties have a
    # second series that did see it, and so do cities that are a whole county.
    old = files[1990]
    old["april"] = old[1999] + 0.75 * (old[2000] - old[1999])
    old["revised"] = False
    county = counties_1990s()
    whole = {**{c: [c] for c in county.index}, **whole_counties(read_1990s()), **{g: [c] for g, c in WHOLE_COUNTY.items()}}
    better = pd.DataFrame({gov: county.loc[cs].sum() for gov, cs in whole.items() if gov in old.index}).T
    old.loc[better.index, better.columns] = better
    old.loc[better.index, "april"], old.loc[better.index, "revised"] = old["last"], True

    # Some 2000 counts in this file are wrong or on other borders (mostly a prison left out or put in the next town, and
    # corrected later). They lie more than 10% from both the file's own estimate and the next file's figure for the same day,
    # on the same side, while those two are closer to each other. There the next file's figure takes the place of the count.
    with np.errstate(divide="ignore", invalid="ignore"):
        mine, next_file = [np.log((x / old["last"]).astype(float)) for x in (old.april, files[2000]["first"].reindex(old.index))]
    nearer = np.minimum(mine.abs(), next_file.abs())
    wrong = (mine * next_file > 0) & (nearer > 0.1) & ((mine - next_file).abs() < nearer)
    old.loc[wrong, "last"] = files[2000]["first"]
    old.loc[wrong, "how"] = (old.how[wrong] + "; its 2000 count replaced by the 2000s file's").str.strip("; ")

    known, out = pd.Index(load_govs().query("kind != 'school_district'").gov_id.unique(), name="gov_id"), []
    link = pd.Series(1.0, known)                                           # from the borders of this file to those of 2025
    for start in sorted(FILES, reverse=True):
        t = files[start].reindex(known)
        p = t[range(start, min(start + 10, YEARS.stop))].melt(ignore_index=False, var_name="year", value_name="population")
        p = p.dropna().reset_index()
        p["revised"], p["source"] = True, SOURCE[start]
        growth = 1.0
        if start == 1990:
            p["revised"] = p.gov_id.map(t.revised).astype(bool)
            p.loc[p.revised, "source"] = "1990s county intercensal"
            miss = p.gov_id.map(t["last"] / t.april)                       # spread evenly over the ten years, as the Census
            growth = miss ** ((p.year - 1990 + 0.25) / 10)                 # Bureau does for later decades
        how = p.gov_id.map(t.how).fillna("")
        p["source"] += ("; " + how).where(how != "", "")
        p["population_linked"] = p.population * growth * p.gov_id.map(link)
        p["seam"] = np.nan
        if start > 1990:
            before = files[start - 10].reindex(known)
            p.loc[p.year == start, "seam"] = p.gov_id.map(t["first"] / before["april" if start == 2000 else "last"])
            link = link * t["first"] / before["last"]
        out.append(p)
    p = pd.concat(out).replace([np.inf, -np.inf], np.nan).sort_values(["gov_id", "year"])
    p = p.astype({"population": "int64", "year": "int64"})
    p = p[["gov_id", "year", "population", "population_linked", "seam", "revised", "source"]].reset_index(drop=True)
    p.to_parquet(OUT / "population.parquet", index=False)
    return p


# -------------------------------------------------------------------------------------------------------- build and check

def build():
    for name, make in (("permits", build_permits), ("population", build_population)):
        d = make()
        print(f"{name}.parquet: {len(d):,} rows, {d.gov_id.nunique():,} governments, {d.year.min()}-{d.year.max()}", flush=True)


# Read by eye from the raw files. Units authorised with imputation, and the part that is imputed.
PERMITS_BY_EYE = {("M2507000", 1980): (1307, 0),                           # Boston MA
                  ("M4805000", 1985): (6937, 0),                           # Austin TX
                  ("M2665080", 1988): (200, 0),                            # Plymouth township MI
                  ("M2545560", 1991): (31, 0),                             # Newton MA
                  ("M5363000", 1995): (1571, 0),                           # Seattle WA
                  ("C51107", 1999): (6071, 0),                             # Loudoun County VA
                  ("M1751622", 2000): (1129, 0),                           # Naperville IL
                  ("M1258715", 2005): (7341, 0),                           # Port St. Lucie FL
                  ("M4105800", 2010): (210, 0),                            # Bend OR
                  ("M2500170", 2015): (15, 1),                             # Abington MA
                  ("M1810342", 2018): (757, 0),                            # Carmel IN
                  ("M4813684", 2022): (3196, 0),                           # Celina TX
                  ("M0455000", 2022): (14598, 0),                          # Phoenix AZ
                  ("M2309200", 2025): (12, 12)}                            # Burlington ME, no report that year
POPULATION_BY_EYE = {("M2507000", 1995): 559422, ("M2507000", 2009): 612669,             # Boston MA
                     ("M2500170", 1999): 14916, ("M2500170", 2005): 15362,               # Abington MA
                     ("M2702908", 1995): 22245, ("M4105800", 2005): 66335,               # Austin MN, Bend OR
                     ("M4105800", 2015): 85102, ("M4105800", 2025): 107342,
                     ("M1751622", 2022): 150086, ("C51107", 2015): 374115}               # Naperville IL, Loudoun County VA


def published_permits() -> pd.Series:
    """Units authorised by state and year: the survey's history table to 2024, the state file for 2025."""
    parts = {}
    for state, d in pd.read_excel(BPS / "annualhistorybystate.xls", sheet_name=None, header=None, skiprows=8).items():
        if state in STATE_FIPS:
            parts[state] = d[[1, 3]].dropna().astype(int).set_index(1)[3]
    late = [r for r in csv.reader(open(BPS / "state" / "st2025a.txt", encoding="latin-1")) if len(r) > 24 and r[1] in FIPS_STATE]
    late = pd.Series({(FIPS_STATE[r[1]], 2025): sum(int(x) for x in r[-23:-12:3]) for r in late})
    return pd.concat([pd.concat(parts), late]).rename_axis(["state", "year"]).loc[lambda s: s.index.isin(YEARS, level="year")]


def published_population() -> pd.Series:
    """July 1 population by state and year, 2000 on, from the published state tables."""
    names = pd.read_csv(POP / FILES[2020], dtype=str, encoding="latin1", usecols=["STATE", "STNAME"]).drop_duplicates()
    names = {"." + n: FIPS_STATE[s] for s, n in zip(names.STATE, names.STNAME)}
    out = {}
    for file, years in (("st-est00int-01.csv", range(2000, 2010)), ("nst-est2020int-pop.xlsx", range(2010, 2020)),
                        ("NST-EST2025-POP.xlsx", range(2020, 2026))):
        d = (pd.read_csv if file.endswith("csv") else pd.read_excel)(POP / file, header=None, dtype=str)
        for r in d[d[0].isin(names)].itertuples(index=False):
            out |= {(names[r[0]], y): int(float(r[2 + i].replace(",", ""))) for i, y in enumerate(years)}
    return pd.Series(out).rename_axis(["state", "year"])


def check():
    pd.set_option("display.width", 200, "display.max_columns", 30)
    p, offices, n = [pd.read_parquet(OUT / f"{f}.parquet") for f in ("permits", "permits_offices", "population")]
    govs = load_govs().query("kind != 'school_district'").drop_duplicates("gov_id").set_index("gov_id")
    failed = []

    def must(what: str, ok) -> None:
        print("ok     " if ok else "FAILED ", what)
        if not ok:
            failed.append(what)

    def show(title: str, d: pd.DataFrame) -> None:
        print(f"\n{title}\n{d.to_string()}")

    def share_of_master(d: pd.DataFrame, years) -> pd.DataFrame:
        d = d[d.year.isin(years)]
        have = d.groupby([d.gov_id.map(govs.kind), "year"]).gov_id.nunique().unstack()
        return (100 * have.div(govs.kind.value_counts(), axis=0)).round(1)

    # Permits
    units = ["units_1", "units_2to4", "units_5plus"]
    must("permits: one row per government and year", not p.duplicated(["gov_id", "year"]).any())
    must("permits: every government is in the master list", p.gov_id.isin(govs.index).all())
    must("permits: no negative units or dollars", (p[[*units, "units_total", "value_dollars"]] >= 0).all(axis=None))
    must("permits: the sizes add up to the total", (p[units].sum(axis=1) == p.units_total).all())
    must("permits: estimated homes between 0 and the total", p.imputed_units.between(0, p.units_total).all())
    must("permits: months reported between 0 and 12", p.months_reported.between(0, 12).all())
    q = p.set_index(["gov_id", "year"])
    seen = {k: tuple(int(x) for x in q.loc[k, ["units_total", "imputed_units"]]) for k in PERMITS_BY_EYE}
    must(f"permits: {len(seen)} values read by eye from the raw files", seen == PERMITS_BY_EYE)

    # The published totals leave out offices found since the last count of permit places: marked (N) in 1980-83, unmarked in
    # 1991-93, and part of the count from 1984 and 1994.
    pub = published_permits()
    counted = offices[~(offices.raw.str.contains("(N)", regex=False) & (offices.year < 1984))]
    rows = counted.assign(state=counted.st.map(FIPS_STATE)).groupby(["state", "year"]).units_total.sum()
    t = pd.DataFrame({"published": pub.groupby("year").sum(), "survey rows": rows.groupby("year").sum()})
    t["rows/published"] = t["survey rows"] / t.published
    t["panel/all rows"] = p.groupby("year").units_total.sum() / offices.groupby("year").units_total.sum()
    t["imputed share"] = p.groupby("year").imputed_units.sum() / p.groupby("year").units_total.sum()
    off = (t["rows/published"] - 1).abs()
    must(f"permits: national totals within 0.75% of the published ones (worst {off.drop([1991, 1992, 1993]).max():.2%}), and within "
         f"3.1% in 1991-93", (off.drop([1991, 1992, 1993]) < 0.0075).all() and (off < 0.031).all())
    show("Units authorised, United States",
         t.loc[[1980, 1981, 1983, 1985, *range(1990, 1996), 2000, 2005, 2010, 2015, 2020, 2022, 2024, 2025]].round(4))
    gap = (rows / pub - 1).abs()[lambda x: ~x.index.isin([1991, 1992, 1993], level="year")]
    print(f"\nState totals outside 1991-93: {len(gap):,}; exact {(gap == 0).mean():.0%}, within 1% {(gap <= 0.01).mean():.0%}, "
          f"more than 5% off {(gap > 0.05).sum()}")

    era = pd.cut(offices.year, [1979, 1991, 2006, 2025], labels=["1980-91", "1992-2006", "2007-25"])
    link = offices.groupby(["link", era], observed=True).size().unstack(fill_value=0)
    show("Rows by how the office was linked", link.assign(units=offices.groupby("link").units_total.sum()).sort_values("2007-25", ascending=False))
    some = [1980, 1985, 1990, 1995, 2000, 2005, 2010, 2015, 2020, 2025]
    show("Permits: % of the master list with a row", share_of_master(p, some))
    show("Permits: % with at least one month reported", share_of_master(p[p.months_reported > 0], some))
    show("Permits: % of rows with no units", (100 * (p.units_total == 0).groupby([p.gov_id.str[0], p.year]).mean().unstack()[some]).round(1))

    # The survey gave its offices new numbers between 1991 and 1992. A bad link would show as places that jump in that year.
    w = p[p.gov_id.str.startswith("M")].pivot(index="gov_id", columns="year", values="units_total")
    jump = {}
    for y in range(1988, 1997):
        a, b = w[y - 1], w[y]
        big = a >= 20
        jump[f"{y - 1}-{y}"] = {"rank correlation": a[big].corr(b[big], method="spearman"), "lost %": 100 * b[big].isna().mean(),
                                "new %": 100 * a[b >= 20].isna().mean()}
    show("Places with 20+ units: from one year to the next", pd.DataFrame(jump).T.round(3))

    # Population
    print()
    must("population: one row per government and year", not n.duplicated(["gov_id", "year"]).any())
    must("population: every government is in the master list", n.gov_id.isin(govs.index).all())
    must("population: no negative numbers", (n[["population", "population_linked"]].fillna(0) >= 0).all(axis=None))
    span = n.groupby("gov_id").year.agg(["min", "max", "size"])
    must("population: no hole inside a series", (span["max"] - span["min"] + 1 == span["size"]).all())
    v = n.set_index(["gov_id", "year"]).population
    must(f"population: {len(POPULATION_BY_EYE)} values read by eye", all(v[k] == x for k, x in POPULATION_BY_EYE.items()))

    # State totals add up the counties. Connecticut's old counties are not in the master list, so there: every town and city,
    # without Groton city, which lies inside Groton town, and with two boroughs that are counted apart from any town.
    # Alaska before 2010 is short of Valdez-Cordova, which the master list has only as the two parts it was split into.
    state = n.gov_id.str[1:3].map(FIPS_STATE)
    towns = n.gov_id.map(govs.descriptor).isin(["TOWN", "CITY"]) & (n.gov_id != "M0934180") | n.gov_id.isin(["M0949880", "M0988050"])
    whole = np.where(state == "CT", n.gov_id.str.startswith("M") & towns, n.gov_id.str.startswith("C"))
    mine = n[whole].groupby([state[whole], "year"]).population.sum().rename_axis(["state", "year"])
    gap = (mine / published_population() - 1).dropna()
    gap = gap[~((gap.index.get_level_values("state") == "AK") & (gap.index.get_level_values("year") < 2010))]
    must(f"population: {len(gap):,} state totals 2000-2025 equal the published ones (worst {gap.abs().max():.4%})", (gap.abs() < 1e-4).all())
    us = [r for r in csv.reader(open(POP / "us-est90int-07.csv", encoding="latin-1")) if r and r[0].startswith("July 1, 199") and r[1] == "All Age"]
    must("population: 1990-1999 county estimates add up to the published national totals",
         counties_1990s().sum().to_dict() == {int(r[0][-4:]): int(r[2]) for r in us})
    show("Population: % of the master list with a row", share_of_master(n, [1990, 1999, 2000, 2009, 2010, 2019, 2020, 2025]))

    size = n[n.year.isin([2000, 2010, 2020])].dropna(subset=["seam"])
    size = size.assign(kind=np.where(size.gov_id.str.startswith("C"), "counties", "places and townships"), off=(size.seam - 1).abs(),
                       people=pd.cut(size.population, [-1, 500, 2500, 10000, 50000, 1e9], labels=["<500", "-2.5k", "-10k", "-50k", "50k+"]))
    g = size.groupby(["kind", "year", "people"], observed=True)
    show("Jump where two files meet: new figure over old one, same census day",
         pd.DataFrame({"n": g.size(), "median": g.seam.median().round(3), "% over 1%": (100 * g.off.agg(lambda x: (x > .01).mean())).round(1),
                       "% over 5%": (100 * g.off.agg(lambda x: (x > .05).mean())).round(1),
                       "% over 20%": (100 * g.off.agg(lambda x: (x > .2).mean())).round(1)}))
    if failed:
        sys.exit(f"{len(failed)} checks failed")


if __name__ == "__main__":
    {"fetch": fetch, "build": build, "check": check}[sys.argv[1]]()
