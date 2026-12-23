"""One id per local government, and a name matcher that would rather say "I don't know" than guess.

gov_id
  M + state FIPS (2) + place or county-subdivision FIPS (5)   cities, villages, boroughs, towns, townships
  C + state FIPS (2) + county FIPS (3)                        counties and parishes
  S + NCES LEA id (7)                                         school districts
The five-digit codes are unique within a state across places and townships, and the same codes appear in the Census
permit, population and government-finance files.
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from rapidfuzz import fuzz, process

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
GOVS = ROOT / "data" / "interim" / "govs.parquet"

STATE_FIPS = dict(AL="01", AK="02", AZ="04", AR="05", CA="06", CO="08", CT="09", DE="10", DC="11", FL="12", GA="13",
                  HI="15", ID="16", IL="17", IN="18", IA="19", KS="20", KY="21", LA="22", ME="23", MD="24", MA="25",
                  MI="26", MN="27", MS="28", MO="29", MT="30", NE="31", NV="32", NH="33", NJ="34", NM="35", NY="36",
                  NC="37", ND="38", OH="39", OK="40", OR="41", PA="42", RI="44", SC="45", SD="46", TN="47", TX="48",
                  UT="49", VT="50", VA="51", WA="53", WV="54", WI="55", WY="56")
FIPS_STATE = {v: k for k, v in STATE_FIPS.items()}

_ABBR = {"ST": "SAINT", "STE": "SAINTE", "MT": "MOUNT", "FT": "FORT", "TWP": "TOWNSHIP", "TWSP": "TOWNSHIP",
         "TNSHP": "TOWNSHIP", "CTY": "COUNTY", "CO": "COUNTY", "VLG": "VILLAGE", "VIL": "VILLAGE", "HTS": "HEIGHTS",
         "HGTS": "HEIGHTS", "SPGS": "SPRINGS", "SPRGS": "SPRINGS", "JCT": "JUNCTION", "PT": "POINT", "LK": "LAKE",
         "BORO": "BOROUGH", "DIST": "DISTRICT", "SCH": "SCHOOL", "SCHS": "SCHOOLS", "ELEM": "ELEMENTARY",
         "ISD": "INDEPENDENT SCHOOL DISTRICT", "CISD": "CONSOLIDATED INDEPENDENT SCHOOL DISTRICT",
         "MSD": "MUNICIPAL SCHOOL DISTRICT", "USD": "UNIFIED SCHOOL DISTRICT", "SD": "SCHOOL DISTRICT",
         "CSD": "CENTRAL SCHOOL DISTRICT", "UFSD": "UNION FREE SCHOOL DISTRICT", "HS": "HIGH SCHOOL",
         "JT": "JOINT", "COMM": "COMMUNITY", "CONS": "CONSOLIDATED", "CONSOL": "CONSOLIDATED", "EX": "EXEMPTED",
         "VILL": "VILLAGE", "UN": "UNION", "UNIF": "UNIFIED", "REG": "REGIONAL", "NO": "NUMBER"}
_LEAD = re.compile(r"^((THE )?(CHARTER TOWNSHIP|CITY AND COUNTY|CITY AND BOROUGH|CITY PARISH|MUNICIPALITY|TOWNSHIP|VILLAGE|BOROUGH|"
                   r"PLANTATION|COUNTY|PARISH|CITY|TOWN|(UNIFIED|CONSOLIDATED|METROPOLITAN|METRO|URBAN COUNTY) GOVERNMENT) OF )+")
# Cities merged with their county, which people call by the city's name.
_MERGED = {"BATON ROUGE EAST BATON ROUGE": "BATON ROUGE", "ATHENS CLARKE COUNTY": "ATHENS", "AUGUSTA RICHMOND COUNTY": "AUGUSTA",
           "MACON BIBB": "MACON", "NASHVILLE DAVIDSON COUNTY": "NASHVILLE", "LOUISVILLE JEFFERSON COUNTY": "LOUISVILLE",
           "LEXINGTON FAYETTE": "LEXINGTON", "BUTTE SILVER BOW": "BUTTE", "WYANDOTTE COUNTY AND KANSAS CITY": "KANSAS CITY"}
_TAIL = re.compile(r" (CHARTER TOWNSHIP|CIVIL TOWNSHIP|TOWNSHIP|VILLAGE|BOROUGH|PLANTATION|COUNTY|PARISH|CITY|TOWN)$")
# Words that say what kind of school district it is. They separate "Fremont Unified" from "Fremont Union High".
_SCHOOL_KIND = ["EXEMPTED VILLAGE", "UNION HIGH", "UNION FREE", "UNION ELEMENTARY", "CONSOLIDATED INDEPENDENT",
                "INDEPENDENT", "UNIFIED", "ELEMENTARY", "HIGH", "CITY", "LOCAL", "CENTRAL", "COUNTY", "PARISH", "JOINT",
                "UNION", "CONSOLIDATED", "COMMUNITY UNIT", "COMMUNITY", "AREA", "REGIONAL", "MUNICIPAL", "TOWNSHIP"]
_SCHOOL_NOISE = re.compile(r"\b(SCHOOL|SCHOOLS|DISTRICT|DISTRICTS|PUBLIC|BOARD|OF|EDUCATION|THE|NUMBER|INC|CORPORATION|"
                           r"CORP|SYSTEM|K 12|K12|R)\b")


def norm(name) -> str:
    s = str(name).upper().replace("&", " AND ")
    s = re.sub(r"\(.*?\)", " ", s)
    s = re.sub(r"['’`]", "", s)
    s = re.sub(r"[^A-Z0-9]+", " ", s).strip()
    s = re.sub(r"\b(C )?I S D\b", lambda m: "CISD" if m[1] else "ISD", s)
    s = " ".join(_ABBR.get(t, t) for t in s.split())
    return re.sub(r"\s+", " ", s).strip()


def place_keys(name) -> list[str]:
    """Ways to write one place, most literal first: 'CITY OF BENTON CITY' -> ['BENTON CITY', 'BENTON']."""
    s = norm(name)
    keys = [_LEAD.sub("", s)]
    k = _TAIL.sub("", keys[0])
    if k and k not in keys:
        keys.append(k)
    k2 = _TAIL.sub("", k)             # "Barnstable Town city"
    if k2 and k2 not in keys:
        keys.append(k2)
    if keys[0] in _MERGED:
        keys.insert(1, _MERGED[keys[0]])
    return [k for k in keys if k]


def school_key(name) -> tuple[str, frozenset]:
    s = norm(name)
    kinds = set()
    for k in _SCHOOL_KIND:
        if re.search(rf"\b{k}\b", s):
            kinds.add(k)
            s2 = re.sub(rf"\b{k}\b", " ", s)
            if re.sub(r"\W+", "", _SCHOOL_NOISE.sub(" ", s2)):   # never strip the whole name away
                s = s2
    core = re.sub(r"\s+", " ", _SCHOOL_NOISE.sub(" ", s)).strip()
    core = re.sub(r"\b0+(\d)", r"\1", core)
    return core or norm(name), frozenset(kinds)


def build_govs(gus_xlsx: Path, lea_csv: Path, popest_csv: Path, out: Path = GOVS) -> pd.DataFrame:
    import duckdb
    g = pd.read_excel(gus_xlsx, sheet_name="General Purpose", dtype=str)
    kind = g["UNIT_TYPE"].str[0].map({"1": "county", "2": "municipality", "3": "township"})
    st, pl = g["FIPS_STATE"].str.zfill(2), g["FIPS_PLACE"].str.zfill(5)
    cty = st + g["FIPS_COUNTY"].str.zfill(3)
    a = pd.DataFrame({
        "gov_id": np.where(kind == "county", "C" + cty, "M" + st + pl), "kind": kind, "state": st.map(FIPS_STATE),
        "name": g["UNIT_NAME"], "descriptor": g["POLITICAL_CODE_DESCRIPTION"], "county": g["COUNTY_AREA_NAME"],
        "county_fips": cty, "population": pd.to_numeric(g["POPULATION"].str.replace(",", ""), errors="coerce"),
        "census_pid6": g["CENSUS_ID_PID6"], "first_year": 1970, "last_year": 2026})
    # Counties merged with a city (Orleans, San Francisco, Philadelphia) or without a government of their own are
    # missing from the governments list, but they hold votes and have outcome data, so take them from the population file.
    p = pd.read_csv(popest_csv, dtype=str, encoding="latin1")
    p = p[p["SUMLEV"] == "050"]
    c = pd.DataFrame({
        "gov_id": "C" + p["STATE"] + p["COUNTY"], "kind": "county", "state": p["STATE"].map(FIPS_STATE), "name": p["NAME"],
        "descriptor": "COUNTY AREA", "county": p["NAME"], "county_fips": p["STATE"] + p["COUNTY"],
        "population": pd.to_numeric(p["POPESTIMATE2024"], errors="coerce"), "census_pid6": None, "first_year": 1970,
        "last_year": 2026})
    a = pd.concat([a, c[~c["gov_id"].isin(a["gov_id"])]], ignore_index=True)
    # One row per district and spelling of its name. `county` is the latest on record; `counties` holds every one it was ever
    # listed in, because a vote report may name any county of a district that spans two.
    d = duckdb.sql(f"""
        with a as (select lpad(leaid, 7, '0') leaid, lea_name, year::int y, fips::int fips, agency_type, try_cast(enrollment as double) enrollment,
                          case when try_cast(county_code as int) > 0 then county_code::int end code,
                          case when length(county_name) > 2 then county_name end county_name
                   from read_csv('{lea_csv}', all_varchar=true) where agency_type in ('1', '2', '3') and lea_name is not null),
             c as (select leaid, max_by(code, y) filter (code is not null) county_code,
                          max_by(county_name, y) filter (county_name is not null) county,
                          array_to_string(list_sort(list(distinct upper(county_name))), '|') counties from a group by leaid)
        select leaid, lea_name, min(fips) fips, any_value(county) county, any_value(counties) counties,
               any_value(county_code) county_code, min(y) first_year,
               max(y) last_year, max(enrollment) enrollment, max(agency_type) agency_type
        from a join c using (leaid) group by leaid, lea_name order by leaid, lea_name""").df()
    b = pd.DataFrame({
        "gov_id": "S" + d["leaid"], "kind": "school_district",
        "state": d["fips"].astype(int).astype(str).str.zfill(2).map(FIPS_STATE), "name": d["lea_name"],
        "descriptor": "agency type " + d["agency_type"], "county": d["county"], "counties": d["counties"],
        "county_fips": d["county_code"].map(lambda v: f"{int(v):05d}" if pd.notna(v) else None),
        "population": d["enrollment"], "census_pid6": None, "first_year": d["first_year"], "last_year": d["last_year"]})
    govs = pd.concat([a.sort_values(["gov_id", "name"]), b], ignore_index=True).dropna(subset=["state"])
    out.parent.mkdir(parents=True, exist_ok=True)
    govs.to_parquet(out, index=False)
    return govs


@lru_cache(maxsize=1)
def load_govs() -> pd.DataFrame:
    return pd.read_parquet(GOVS)


_KINDS = {"municipality": ("municipality", "township"), "township": ("township",), "county": ("county",),
          "school_district": ("school_district",)}


def _county(name) -> str:
    return re.sub(r" (COUNTY|PARISH)$", "", re.sub(r"^(COUNTY|PARISH) OF ", "", norm(name)))


def _counties(names) -> set[str]:
    """The county or counties named: "McLennan, Bell" is two, "Lewis and Clark" is one."""
    if names is None or pd.isna(names) or not str(names).strip():
        return set()
    return {_county(names)} | {_county(p) for p in re.split(r"[,;/]", str(names)) if p.strip()}


@lru_cache(maxsize=1)
def _lives() -> pd.DataFrame:
    """First and last year of each government under any name. Those in the latest list are still open."""
    d = load_govs().groupby("gov_id").agg(first=("first_year", "min"), last=("last_year", "max"))
    d.loc[d["last"] >= 2023, "last"] = 2100
    return d


@lru_cache(maxsize=256)
def _index(state: str, gov_type: str):
    g = load_govs()
    # Some county names are misspelled in the list ("SAN BERNADINO"); each county's own row has it right.
    own = g[(g["state"] == state) & (g["kind"] == "county")].drop_duplicates("county_fips").set_index("county_fips")["name"].map(_county)
    g = g[(g["state"] == state) & g["kind"].isin(_KINDS[gov_type])]
    lives = _lives()
    idx: dict[str, list[tuple]] = {}
    for r in g.itertuples(index=False):
        listed = next((x for x in (r.counties, r.county) if isinstance(x, str)), "")
        cty = frozenset({own.get(r.county_fips), *map(_county, listed.split("|"))} - {None, ""})
        if gov_type == "school_district":
            core, kinds = school_key(r.name)
            entries = [(core, 0)]
        else:
            kinds, entries = frozenset([r.kind]), [(k, i) for i, k in enumerate(place_keys(r.name))]
        for k, rank in entries:
            idx.setdefault(k, []).append((r.gov_id, rank, kinds, cty, norm(r.name), r.first_year, r.last_year,
                                          lives.at[r.gov_id, "first"], lives.at[r.gov_id, "last"]))
    return idx


def _one(cands):
    ids = {c[0] for c in cands}
    return ids.pop() if len(ids) == 1 else None


def match_one(state: str, gov_type: str, name: str, county: str | None = None, year: int | None = None,
              fuzzy: bool = True) -> tuple[str | None, str]:
    """Return (gov_id, how). `how` explains a failure as well as a success."""
    if gov_type not in _KINDS or state not in STATE_FIPS:
        return None, "no id for this kind of government"
    idx = _index(state, gov_type)
    cty = _counties(county)
    school = gov_type == "school_district"
    if school:
        core, kinds = school_key(name)
        keys = [core]
    else:
        keys, kinds = place_keys(name), frozenset()

    def settle(cands, how):
        full = norm(name)
        if year:                                             # a district closed or not yet formed that year cannot have voted
            alive = [c for c in cands if c[7] - 1 <= year <= c[8] + 1]
            here = lambda cs: any(c[3] & cty for c in cs)
            if alive and (here(alive) or not here(cands)):   # but the right county counts for more than the years on file
                cands = alive
            brief = [c for c in cands if c[8] - c[7] <= 3]    # records that lasted a year or two, during a merger
            if len({c[0] for c in cands}) > 1 and len(brief) < len(cands):
                cands = [c for c in cands if c not in brief]
        steps = [("", cands)]
        same = [c for c in cands if c[4] == full]
        if same:
            steps.insert(0, (" full name", same))
        for tag, cs in steps:
            hit = _one(cs)
            if hit:
                return hit, how + tag
            if cty:
                near = [c for c in cs if c[3] & cty]
                hit = _one(near)
                if hit:
                    return hit, how + tag + " + county"
                cs = near or cs
            if school and kinds:
                words = lambda k: set(" ".join(k).split())
                like = lambda c: len(words(c[2]) & words(kinds)) - len(words(c[2]) ^ words(kinds))
                best = max(map(like, cs))
                cs = [c for c in cs if like(c) == best]
                hit = _one(cs)
                if hit:
                    return hit, how + tag + " + kind"
            if not school and gov_type == "municipality":
                inc = [c for c in cs if "municipality" in c[2]]
                hit = _one(inc)
                if hit:
                    return hit, how + tag + " + incorporated"
            if year:
                for alive in ([c for c in cs if c[7] <= year <= c[8]], [c for c in cs if c[5] <= year <= c[6]]):
                    hit = _one(alive)
                    if hit:
                        return hit, how + tag + " + year"
        return None, f"ambiguous: {len({c[0] for c in cands})} governments"

    for k in keys:
        if k in idx:
            top = min(c[1] for c in idx[k])
            hit, how = settle([c for c in idx[k] if c[1] == top], "exact")
            if not hit and top == 0 and len({c[1] for c in idx[k]}) > 1:
                hit, how = settle(idx[k], "exact")
            return hit, how
    joined = {k for k in idx if k.replace(" ", "") == keys[0].replace(" ", "")} if keys else set()
    if len(joined) == 1:
        return settle(idx[joined.pop()], "exact but for spaces")
    if fuzzy and keys and len(keys[0]) >= 5:
        res = process.extract(keys[0], list(idx), scorer=fuzz.ratio, limit=3, score_cutoff=88)
        res = [r for r in res if r[0][0] == keys[0][0] and re.findall(r"\d+", r[0]) == re.findall(r"\d+", keys[0])]
        if res and (len(res) == 1 or res[0][1] - res[1][1] >= 4):
            # a near name in another county is another place, unless the difference is a single letter in a long name
            cands = [c for c in idx[res[0][0]] if not cty or not c[3] or c[3] & cty or res[0][1] >= 95]
            if cands:
                return settle(cands, f"fuzzy {res[0][1]:.0f}")
    return None, "no such name"


def link(df: pd.DataFrame) -> pd.DataFrame:
    """Add gov_id and link_how. Special districts keep an id made of state, kind and name so they can be clustered."""
    key = ["state", "gov_type", "gov_name", "county", "_year"]
    df = df.drop(columns=[c for c in ("gov_id", "link_how") if c in df])
    # School districts open, merge and close, so the year matters for them.
    df = df.assign(_year=pd.to_datetime(df["date"]).dt.year.where(df["gov_type"] == "school_district", 2010))
    u = df[key].drop_duplicates()
    got = [match_one(r[0], r[1], r[2], r[3], int(r[4])) for r in u.itertuples(index=False)]
    u = u.assign(gov_id=[g[0] for g in got], link_how=[g[1] for g in got])
    out = df.merge(u, on=key, how="left").drop(columns="_year")
    miss = out["gov_id"].isna()
    made = "X" + out["state"] + "|" + out["gov_type"] + "|" + out["gov_name"].map(norm) + "|" + out["county"].map(
        lambda c: norm(c) if pd.notna(c) else "")
    out["linked"] = ~miss
    out.loc[miss, "gov_id"] = made[miss]
    return out


# --- building the list -------------------------------------------------------------------------------------------------
SOURCES = {                                              # file under data/raw -> where it comes from
    "geo/Govt_Units_2026_Final.xlsx": "https://www2.census.gov/programs-surveys/gus/datasets/2026/gov_units_2026.zip",
    "edu/lea_directory.csv": "https://educationdata.urban.org/csv/ccd/school-districts_lea_directory.csv",
    "popest/sub-est2025.csv": "https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/sub-est2025.csv",
}


def fetch():
    import subprocess
    import zipfile
    for name, url in SOURCES.items():
        out = RAW / name
        if out.exists():
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        got = out.with_name(url.rsplit("/", 1)[1])
        subprocess.run(["bash", str(Path(__file__).with_name("fetch.sh")), url, str(got)], check=True)
        if got.suffix == ".zip":
            with zipfile.ZipFile(got) as z:
                out.write_bytes(z.read(next(n for n in z.namelist() if n.endswith(out.name))))
            got.unlink()
        elif got != out:
            got.rename(out)


if __name__ == "__main__":                               # python -m closecalls.geo fetch|build
    import sys
    fetch() if sys.argv[1] == "fetch" else print(len(build_govs(*[RAW / n for n in SOURCES])), "rows")
