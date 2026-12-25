"""Police officers and crimes by city, town, township and county: the FBI's yearly tables, and California's own files.

    python -m closecalls.extra.police fetch     the raw files: data/raw/extra/fbi_tables and data/raw/extra/ca_doj
    python -m closecalls.extra.police build     data/interim/extra_outcomes/police.parquet

Sources (all addresses are in police_files.csv).
- The FBI's yearly book "Crime in the United States" lists crimes and police staff by agency. The editions of 1995 to 2003 and 2010 to 2019 are on
  ucr.fbi.gov. Those of 2004 to 2009 are on another server that is closed to programs, so these six years are missing. The FBI's files of raw
  reports are closed to programs too. We used neither.
- California's Department of Justice has files of its own, without a gap: crimes from 1985 and staff from 1991, both to 2025.

One row is one police agency in one year. Where both sources have it, California's file counts. Officers are full-time sworn officers on 31 October.
Crimes are those of the calendar year.

Which agencies. Police of cities, towns and townships, sheriffs, and county police. A name is linked to the study's list of governments if the
list leaves no doubt. All others were decided by hand: police_names.csv holds them, with the reason. Left out are state police, campus, park, port,
transit, tribal and private police, prosecutors, and forces that several places share.

Missing is not zero.
- The FBI prints only what it got: agencies with twelve full months among the crimes, and agencies that sent in their staff. Any other agency has no row here.
- California's staff file writes zero where nothing was reported. So zero officers are missing.
- No violent or no property crime in a whole year is taken as missing where the agency usually has ten or more.
- California's crimes come by month. A month counts as reported if it has a number that is not under a tenth of that year's middle month
  (this second test only where the middle month has ten crimes or more).

The books of 1995 to 2003 are PDF files, two or three columns of names to a page. Numbers stand flush right, so where one is left blank
the right edges of the others tell which ones are there.

Coverage, checks and what could mislead: docs/data/extra_police.md.
"""
from __future__ import annotations

import html
import io
import re
import subprocess
import sys
import unicodedata
import zipfile
from pathlib import Path

import pandas as pd

from .. import geo
from . import web

FBI, CA = web.DIR / "fbi_tables", web.DIR / "ca_doj"
FILES, NAMES = (Path(__file__).with_name(f"police_{x}.csv") for x in ("files", "names"))
OUT = geo.ROOT / "data" / "interim" / "extra_outcomes" / "police.parquet"

STATES = {n.upper(): s for n, s in {
    "Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR", "California": "CA", "Colorado": "CO", "Connecticut": "CT", "Delaware": "DE",
    "District of Columbia": "DC", "Florida": "FL", "Georgia": "GA", "Hawaii": "HI", "Idaho": "ID", "Illinois": "IL", "Indiana": "IN", "Iowa": "IA",
    "Kansas": "KS", "Kentucky": "KY", "Louisiana": "LA", "Maine": "ME", "Maryland": "MD", "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN",
    "Mississippi": "MS", "Missouri": "MO", "Montana": "MT", "Nebraska": "NE", "Nevada": "NV", "New Hampshire": "NH", "New Jersey": "NJ",
    "New Mexico": "NM", "New York": "NY", "North Carolina": "NC", "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK", "Oregon": "OR",
    "Pennsylvania": "PA", "Rhode Island": "RI", "South Carolina": "SC", "South Dakota": "SD", "Tennessee": "TN", "Texas": "TX", "Utah": "UT",
    "Vermont": "VT", "Virginia": "VA", "Washington": "WA", "West Virginia": "WV", "Wisconsin": "WI", "Wyoming": "WY",
    "Mighigan": "MI"}.items()} | {"DlSTRICT OF COLUMBIA": "DC"}                                      # two headings as the FBI misprinted them
VIOLENT, PROPERTY = ["murder", "rape", "robbery", "assault"], ["burglary", "larceny", "car_theft"]
STAFF = ["employees", "officers", "civilians"]
# How the column heads of the spreadsheets begin.
HEADS = {"population": "population", "violent": "violent", "murder": "murder", "forcible rape": "rape", "robbery": "robbery", "aggravated": "assault",
         "property": "property", "burglary": "burglary", "larceny": "larceny", "motor": "car_theft", "total law": "employees",
         "total officers": "officers", "total civilians": "civilians"}
# Number of each table in the printed book: crimes and officers, of cities and of counties. The numbers changed for one year.
TABLES = {("crimes", "city"): 8, ("crimes", "county"): 10, ("staff", "city"): 78, ("staff", "county"): 80}
TABLES_2016 = {("crimes", "city"): 6, ("crimes", "county"): 8, ("staff", "city"): 26, ("staff", "county"): 28}
STATE_POLICE = "State Police|Highway Patrol|State Patrol|Department of Public Safety|State Highway|State Troopers"
KEY, NUMBERS = ["gov_id", "agency", "year"], ["officers", "civilians", "violent", "property"]


def fetch() -> None:
    for f in pd.read_csv(FILES).itertuples():
        web.get(f.address, web.DIR / f.file, seconds=900)


def _plain(text) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(text))).strip()


def _state(text: str) -> str | None:
    """'NEW YORK—Continued' or 'OHIO3' -> the state's two letters. Anything else, also a city named Delaware, -> None."""
    return STATES.get(re.sub(r"[\s\d,—–-]+$", "", re.sub(r"[\s—–-]*\(?Continued\)?.*$", "", _plain(text))))


def _sheet(source) -> pd.DataFrame:
    """One spreadsheet. The state stands in the first column, beside the names (2010 on) or in a row of its own above them (to 2003)."""
    cells = pd.read_excel(source, header=None)
    first = cells[0].map(lambda v: "" if pd.isna(v) else _plain(v))
    top = first.str.fullmatch("State|(City|County) by state").idxmax()
    own_column = first[top] == "State"
    d = pd.DataFrame({"state": first.str.replace(r"\s*[—–-]\s*(Non)?metropolitan Counties", "", regex=True, case=False).map(_state).ffill(),
                      "name": cells[1].map(lambda v: "" if pd.isna(v) else _plain(v)) if own_column else first})
    for i, head in cells.loc[top].items():
        for start, column in HEADS.items():
            if i > 0 and _plain(head).lower().startswith(start):
                d[column] = pd.to_numeric(cells[i], errors="coerce").combine_first(d[column] if column in d else pd.Series(dtype=float))
    posts = ~own_column & cells[0].astype(str).str.match(r"\s")                                       # set in below "Boone State Police:"
    return d[(d.index > top) & d["name"].ne("") & d.iloc[:, 2:].notna().any(axis=1) & ~posts]


def _new_tables(year: int) -> list[pd.DataFrame]:
    """2010 to 2019: one spreadsheet per table with all states, in one zip per year."""
    out = []
    with zipfile.ZipFile(FBI / f"cius{year}_tables.zip") as z:
        for (kind, place), n in (TABLES_2016 if year == 2016 else TABLES).items():
            pattern = rf"10tbl0?{n}\.xls" if year == 2010 else rf"Table_{n}_(Offenses|Full).*(by_State_by|Employees_by_Metropolitan_Non).*"
            [name] = [x for x in z.namelist() if re.fullmatch(pattern, x.split("/")[-1]) and "__MACOSX" not in x]
            out.append(_sheet(io.BytesIO(z.read(name))).assign(year=year, kind=kind, place=place))
    return out


def _words(pdf: Path) -> list[list[tuple]]:
    """The words of each page: left edge, right edge, foot, text. The dots that lead from a name to its numbers are dropped."""
    text = subprocess.run(["pdftotext", "-bbox", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    # Now and then a number is torn after its comma: "48, 441".
    text = re.sub(r'xMax="[\d.]+" (yMax="[\d.]+">[\d,]+,)</word>\s*<word [^>]*(xMax="[\d.]+") [^>]*>(\d{3})</word>', r"\2 \1\3</word>", text)
    word = re.compile(r'<word xMin="(.*?)" yMin=".*?" xMax="(.*?)" yMax="(.*?)">(.*?)</word>')
    return [[(float(a), float(b), float(y), _plain(html.unescape(w))) for a, b, y, w in word.findall(page) if not re.fullmatch(r"[.\s]+", w)]
            for page in text.split("<page ")[1:]]


def _lines(words: list[tuple]) -> list[list[tuple]]:
    lines = []
    for w in sorted(words, key=lambda w: w[2]):
        if lines and w[2] - lines[-1][0][2] <= 3:
            lines[-1].append(w)
        else:
            lines.append([w])
    return [sorted(line) for line in lines]


def _is_number(word: tuple) -> bool:
    return re.fullmatch(r"\d{1,3}([,.]\d{3})*|\d+|[—–-]+", word[3]) is not None


def _edges(columns: list[list[list[tuple]]], n: int) -> list[float]:
    """Numbers stand flush right. The right edge of each of the n columns of numbers, from the rows where all n are there."""
    whole = [line[-n:] for lines in columns for line in lines if len(line) > n and all(map(_is_number, line[-n:]))]
    return [sorted(line[i][1] for line in whole)[len(whole) // 2] for i in range(n)] if whole else [0.0] * n


def _column(lines: list[list[tuple]], names: list[str], edges: list[float], state: str | None) -> tuple[list[dict], str | None]:
    """The rows of one column of a printed table, and the state it ends in."""
    n, rows, begun, indent = len(names), [], "", None
    for line in lines:
        numbers, tail = {}, []
        while line and len(tail) < n and _is_number(line[-1]) and line[-1][1] > edges[0] - 6:
            tail.append(line.pop())
        if len(tail) < 3:                                  # a page number, or a year in a heading
            line, tail = line + tail[::-1], []
        for i, word in enumerate(tail[::-1]):
            if len(tail) < n:                              # a blank somewhere: the right edge tells which numbers are there
                i = min(range(n), key=lambda i: abs(edges[i] - word[1]))
                assert abs(edges[i] - word[1]) < 6 and names[i] not in numbers, (line, tail)
            numbers[names[i]] = int(re.sub(r"\D", "", word[3]) or 0)                                  # a dash is a zero
        text = re.sub(r"[\s.]+$", "", " ".join(w[3] for w in line))
        if indent is not None and line and line[0][0] <= indent + 3:
            indent = None
        if numbers:
            if indent is None and state:
                rows.append({"state": state, "name": f"{begun} {text}".strip(), **numbers})
            begun = ""
        elif found := _state(f"{begun} {text}") or _state(text):
            state, begun = found, ""
        elif re.match("(OTHER|STATE|FEDERAL) (AREAS|AGENCIES)|U.S. TERRITORIES", text):
            state = None
        elif text.endswith(":"):                          # "Kanawha State Police:", with its posts set in below
            indent, begun = line[0][0], ""
        else:
            begun = text if len(text) < 45 and not re.search("Continued|footnote|CRIME IN|PERSONNEL|REPORTED|etropolitan Counties", text) else ""
    return rows, state


def _book(year: int) -> list[pd.DataFrame]:
    """1995 to 2003: the printed book as PDF files. Section II holds the crimes, section VI the officers."""
    crimes = ["violent", *VIOLENT, "property", *PROPERTY, "arson"] if year == 2003 else ["index", "modified_index", *VIOLENT, *PROPERTY, "arson"]
    tables = {8: ("crimes", "city", ["population", *crimes]), 10: ("crimes", "county", crimes), 11: ("crimes", "county", crimes),
              78: ("staff", "city", STAFF), 80: ("staff", "county", STAFF), 81: ("staff", "county", STAFF)}
    if year == 2003:                                       # table 10 took in all counties, and 11 went to the state agencies
        del tables[11]
    columns = {}                                           # by table and by side: left and right pages have other margins
    for section in (2, 6):
        for number, page in enumerate(_words(FBI / "old" / f"{year}_{year % 100:02d}sec{section}.pdf")):
            title = re.search(r"Table (\d+)\b", " ".join(w[3] for line in _lines([w for w in page if w[2] < 130]) for w in line))
            if not title or int(title[1]) not in tables:
                continue
            ends = sorted(w[1] for w in page if w[3] == "civilians" and w[2] < 140) or [1000]        # two or three columns of names side by side
            for i, (left, right) in enumerate(zip([-5, *ends], ends)):
                columns.setdefault((int(title[1]), number % 2, i), []).append((number, _lines([w for w in page if left + 5 <= w[0] < right + 5])))
    # Officers always come as three numbers. Among the crimes there are blanks, and there the edges tell which number is which.
    edges = {key: _edges([lines for _, lines in pages], len(tables[key[0]][2])) if tables[key[0]][0] == "crimes" else [0.0] * 3 for key, pages in columns.items()}
    out, state = [], None
    for number, i, key, lines in sorted((number, key[2], key, lines) for key, pages in columns.items() for number, lines in pages):
        kind, place, names = tables[key[0]]
        rows, state = _column(lines, names, edges[key], state)
        out.append(pd.DataFrame(rows).assign(year=year, kind=kind, place=place))
    return out


def _small_places(year: int) -> list[pd.DataFrame]:
    """2001 to 2003: crimes in cities under 10,000 and in rural counties under 25,000 people. The book leaves them out, the site has them as spreadsheets."""
    city, county = {2001: ("table8apop.under01", "table11a_leosrural01"), 2002: ("table8a_pop.under02", "table11a_leos_rural02"),
                    2003: ("table8A_03", "table10A_03")}[year]
    return [_sheet(FBI / "old" / f"{year}_{name}.xls").assign(year=year, kind="crimes", place=place) for name, place in ((city, "city"), (county, "county"))]


def _california() -> pd.DataFrame:
    """The state's own two files: crimes by agency from 1985, with a second file by month, and staff by agency from 1991."""
    sums = {"Homicide_sum": "murder", "ForRape_sum": "rape", "Robbery_sum": "robbery", "AggAssault_sum": "assault", "Violent_sum": "violent",
            "Burglary_sum": "burglary", "LTtotal_sum": "larceny", "VehicleTheft_sum": "car_theft", "Property_sum": "property"}
    key = ["Year", "County", "NCICCode"]
    months = pd.read_csv(CA / "crimes_by_month_1985_2025.csv", usecols=[*key, "Month", "Violent_sum", "Property_sum"], low_memory=False)
    months["NCICCode"] = months["NCICCode"].replace("San Juan Bautista", "San Juan Bautisto")         # as the other two files write it
    months["n"] = pd.to_numeric(months["Violent_sum"], errors="coerce") + pd.to_numeric(months["Property_sum"], errors="coerce")
    usual = months["n"].where(months["n"] > 0).groupby([months[k] for k in key]).transform("median")
    months["there"] = months["n"].notna() & ~((usual >= 10) & (months["n"] < usual / 10))
    crimes = pd.read_csv(CA / "crimes_1985_2025.csv", usecols=[*key, *sums], low_memory=False)
    crimes = crimes.merge(months.groupby(key)["there"].sum().rename("months_reported").reset_index(), on=key, how="left", validate="1:1")
    assert crimes["months_reported"].notna().all()
    crimes = crimes.rename(columns={**sums, "Year": "year", "NCICCode": "name"}).assign(kind="crimes")

    staff = pd.read_csv(CA / "personnel_1991_2025.csv", dtype={"NCIC_AGENCY": str})
    codes = pd.read_excel(CA / "agency_codes.xlsx", dtype=str).set_axis(["_", "County", "code", "name", "start", "end"], axis=1)
    codes["code"] = codes["code"].str.zfill(4)
    staff = staff.rename(columns={"NCIC_AGENCY": "code", "YEAR": "year"}).merge(codes, on="code")
    survey = pd.to_datetime(staff["year"].astype(str) + "-10-31")
    of_its_time = ~(pd.to_datetime(staff["start"], errors="coerce", format="mixed") > survey) & ~(pd.to_datetime(staff["end"], errors="coerce", format="mixed") < survey)
    staff = staff[of_its_time | ~staff["code"].isin(codes.loc[codes["code"].duplicated(), "code"])]          # five codes had two owners
    staff["officers"] = staff["FUNDED_NON_JAIL_SWORN_TOTAL"] + staff["FUNDED_JAIL_SWORN_TOTAL"]
    staff["civilians"] = staff["FUNDED_NON_JAIL_CIVIL_TOTAL"] + staff["FUNDED_JAIL_CIVIL_TOTAL"]
    d = pd.concat([crimes, staff[staff["officers"] > 0].assign(kind="staff")], ignore_index=True)
    sheriff = d["name"].str.extract(r"^(.*?)(?: Co\.)? Sheriff's Department$")[0]
    return d.assign(state="CA", place=sheriff.notna().map({True: "county", False: "city"}), name=sheriff.fillna(d["name"]))


def _clean(name: str) -> str:
    """One way of writing: no footnote marks, plain quotes and dashes, and "Butler Township (Schuykill County)" with a comma."""
    name = re.sub(r"\s*[–—]\s*", "-", re.sub("[’‘`]", "'", name)).strip(" :,.")
    name = re.sub(r"(?:[\s,]*\d+)+$", "", re.sub(r"^\d+\s+", "", name))
    return re.sub(r"\s+", " ", re.sub(r"\s*[,(]\s*([^,()]*?)\)?$", r", \1", name)).strip(" .,")


def _find(state: str, place: str, name: str) -> str | None:
    """The government of that name, where the list of governments leaves no doubt."""
    if place == "county":
        name = re.sub(r"\s*(?:County)?\s*(?:Unified |Metropolitan |Metro )?(?:Police Department|Police|Bureau of Police|Public Safety|Sheriff.*)$", "", name)
        return geo.match_one(state, "county", re.sub(" County$", "", name), fuzzy=False)[0]
    name, county = m.groups() if (m := re.match(r"(.*?), (.*?)(?: County| Parish)?$", name)) else (name, None)
    return geo.match_one(state, "township" if re.search(r"\b(Township|Town)$", name) else "municipality", name, county=county, fuzzy=False)[0]


def _link(d: pd.DataFrame) -> pd.DataFrame:
    """Adds gov_id and agency: first by the list made by hand, then by name. Rows that the list leaves out drop out."""
    d = d.reset_index(drop=True)
    hand = pd.read_csv(NAMES, dtype=str, keep_default_na=False)
    span = hand[["first", "last"]].apply(pd.to_numeric)
    hand = hand.assign(first=span["first"].fillna(0), last=span["last"].fillna(9999)).rename(columns={"kind": "only"})
    hit = d[["state", "place", "name", "year", "kind"]].reset_index().merge(hand, on=["state", "place", "name"])
    hit = hit[hit["year"].between(hit["first"], hit["last"]) & (hit["only"].eq("") | hit["only"].eq(hit["kind"]))].set_index("index")
    assert hit.index.is_unique, hit[hit.index.duplicated(keep=False)]
    d = d.join(hit[["gov_id", "agency"]])
    names = d.loc[d["gov_id"].isna(), ["state", "place", "name"]].drop_duplicates()
    found = names.assign(found=[_find(*n) for n in names.itertuples(index=False)])
    d = d.merge(found, on=["state", "place", "name"], how="left")
    d["gov_id"] = d["gov_id"].fillna(d["found"])
    own = d["name"].str.contains("Police|Public Safety").map({True: "county police", False: "county"}).where(d["place"].eq("county"), "police")
    return d.assign(agency=d["agency"].where(d["agency"].fillna("").ne(""), own))


def _fbi() -> pd.DataFrame:
    """All tables of the FBI, with the governments the names stand for. No name may stay open."""
    d = pd.concat([t for y in range(1995, 2020) if not 2004 <= y <= 2009
                   for t in (_new_tables(y) if y >= 2010 else _book(y) + (_small_places(y) if y >= 2001 else []))], ignore_index=True)
    d["name"] = d["name"].map(_clean)
    d = _link(d[~d["name"].str.contains(STATE_POLICE, case=False)])
    assert d["gov_id"].notna().all(), d.loc[d["gov_id"].isna(), ["state", "place", "name"]].drop_duplicates()
    return d


def build() -> None:
    d = pd.concat([_link(_california()).assign(origin="ca_doj"), _fbi().assign(origin="fbi_table")], ignore_index=True)
    d = d[d["gov_id"].fillna("").ne("")]
    for whole, parts in (("violent", VIOLENT), ("property", PROPERTY)):
        d[whole] = d[whole].fillna(d[parts].sum(axis=1, skipna=False))                                # the book has no totals until 2002
    d.loc[d["origin"].eq("fbi_table") & d["kind"].eq("crimes"), "months_reported"] = 12               # it prints only full years
    d = d.drop_duplicates([*KEY, "kind", "origin", "name", *NUMBERS])                                 # eight counties are printed twice
    double = d.duplicated([*KEY, "kind", "origin"], keep=False)
    assert not double.any(), d[double]

    crimes, staff = (d[d["kind"] == k].drop_duplicates(KEY) for k in ("crimes", "staff"))             # California's own files stand first
    t = crimes[[*KEY, "state", "name", "origin", "violent", "property", "months_reported"]].merge(
        staff[[*KEY, "state", "name", "origin", "officers", "civilians"]], on=KEY, how="outer", suffixes=("", "_staff"))
    both = t["origin"].notna() & t["origin_staff"].notna() & t["origin"].ne(t["origin_staff"])
    t["origin"] = t["origin"].fillna(t["origin_staff"]).mask(both, "ca_doj+fbi_table")
    t["state"], t["name"] = t["state"].fillna(t["state_staff"]), t["name"].fillna(t["name_staff"])
    for c in ("violent", "property"):                                                                 # a zero where ten and more are usual is a blank
        usual = t[c].where(t[c] > 0).groupby([t["gov_id"], t["agency"]]).transform("median")
        t[c] = t[c].mask(t[c].eq(0) & (usual >= 10))
    t["months_reported"] = t["months_reported"].where(t["violent"].notna() | t["property"].notna())
    t["officers_reported"] = t["officers"].notna()
    t = t[t["officers_reported"] | t["months_reported"].notna()]
    t = t.merge(d.dropna(subset=["population"]).drop_duplicates(KEY)[[*KEY, "population"]], on=KEY, how="left")
    census = pd.read_parquet(geo.ROOT / "data" / "interim" / "outcomes" / "population.parquet", columns=["gov_id", "year", "population"])
    t = t.merge(census.rename(columns={"population": "residents"}), on=["gov_id", "year"], how="left")
    t = t[["gov_id", "state", "year", "agency", "name", "population", "residents", "officers", "civilians", "officers_reported",
           "violent", "property", "months_reported", "origin"]].sort_values(KEY, ignore_index=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    t.to_parquet(OUT, index=False)
    print(f"{len(t):,} rows, {t['gov_id'].nunique():,} governments, {t['year'].min()} to {t['year'].max()}")


if __name__ == "__main__":
    {"fetch": fetch, "build": build}[sys.argv[1]]()
