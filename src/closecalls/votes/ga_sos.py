"""Georgia: local questions in the Secretary of State's election results, 2012 and November 2024 to now.

Sources, all public election records:
  state     https://results.sos.ga.gov, one JSON file per election (cdn/results/Georgia/export-<id>.json), votes by county.
  counties  https://results.enr.clarityelections.com/GA/<county>, the older results sites of five counties, 2012 to 2023.
            The other 154 counties' sites are closed to the public or empty.
  taxes     the revenue department's history of every local sales tax: kind, first and last day
            (https://dor.georgia.gov/sales-tax-rates-general). Used for new_or_renewal and as a check, never for the result.

Years. Only five of the state's 119 files hold local questions (check with scan() below): 31 July 2012 (the regional
transportation taxes), 5 November 2024, 4 November 2025, 19 May 2026 and 3 November 2026. For the years between, the state
posted state and federal contests only, so 2013 to 2023 rests on five counties. Special elections that had local questions
alone, such as March 2025, are not posted either. This source is therefore broad (all 159 counties) but short. For the
elections it covers it is nearly complete: 73 sales taxes began, for the first time or after a pause, on a date that points to
one of these elections, and all 73 votes are in the files. Two questions known from newspapers are absent, a Toombs County
school bond (November 2025, passed 1,089 to 434, The Advance) and a Towns County sales tax (November 2026).
Wilcox (FLOST, ESPLOST) and Dade (ESPLOST) voted on the same taxes in November 2025 and again in May 2026.

Result. The files give votes, not a result, so it is worked out ("computed"). They were made after certification. The tax
record agrees every time: check_taxes() finds no passed tax that should have begun by now and did not, and no failed one that
began without a later vote.
Threshold: more than half of the votes on the question, for every kind of local question:
  county sales tax (SPLOST)     O.C.G.A. 48-8-111(d): "If more than one-half of the votes cast are in favor of imposing the tax"
  school sales tax (E-SPLOST)   Constitution VIII.VI.IV and O.C.G.A. 48-8-141
  transportation sales tax      48-8-244(c) regional (2012), 48-8-263 county
  tax-relief sales tax (FLOST)  48-8-109.32(d), added by House Bill 581 of 2024; HOST 48-8-103
  bonds                         Constitution IX.V.I(a)
  alcohol                       3-3-7 (Sundays), 3-4-91 (spirits by the drink), 3-4-41 (package sales of spirits)
  freeport exemption 48-5-48.2(f), redevelopment powers 36-44-22, homestead exemptions: "more than one-half of the votes
  cast" in each local act
(https://law.onecle.com/georgia/title-48/48-8-111.html and so on; https://gov.georgia.gov/document/2024-signed-legislation/hb-581/download.)
The clause for the municipal water and sewer tax (MOST, 48-8-200 on) was not found; none of those votes was close. A tie fails.

What a question is about. The names are short: "SPLOST", "House Bill 1537", "City of Bremen Referendum". Local acts named by
number were read (https://gov.georgia.gov/document/2026-signed-legislation/hb-1537/download and so on). Where the place is not
named, it is the town whose own contests that day were voted on in exactly the same precincts. A few names are wrong, as the
tax record or the news shows: the "SPLOST" of Washington and Taliaferro in 2024 was the schools' tax, that of Jones in 2024
and Douglas in 2026 a road tax. SETTLED lists every such case.
A yes on a homestead or freeport exemption LOWERS a tax; the title says so and the mechanism is "other".
A sales tax is a renewal if one of its kind was in force on election day or had ended within the year before. Where the
question itself says so ("continuation", "SPLOST VII"; 104 cases) this rule agrees every time.

School questions belong to the school district, although a school sales tax is levied across the county and shared with any
city school system. Questions of one city in two counties are added up. In the county sites, Atlanta, College Park and Lula
have only one county's part; the reference says so and none is close.
"""
from __future__ import annotations

import csv
import io
import json
import re
import subprocess
import time
import zipfile
from collections import defaultdict
from functools import lru_cache

import pandas as pd

from ..geo import RAW, load_govs, norm
from ..schema import computed_result
from .common import save

DIR = RAW / "ga_sos"
STATE = "https://results.sos.ga.gov/"
CLARITY = "https://results.enr.clarityelections.com/GA/"
TAXES = "https://dor.georgia.gov/document/document/january-2027-historical-sales-tax-chart/download"
AGENT = "natural-experiments-research/0.1"

EXPORTS = {"2012JulGenPriSpec": "2012-07-31", "2024NovGen": "2024-11-05", "MunicipalGeneralSpecialElectionPSC11042025": "2025-11-04",
           "GeneralPrimary51926": "2026-05-19", "11032026GeneralAndSpecialElection": "2026-11-03"}
COUNTY_SITES = ["Cobb", "Fulton", "Hall", "Sumter", "Thomas"]

NOT_LOCAL = re.compile(r"constitutional amendment|statewide referendum|party question|pregunta|"
                       r"(?:republican|democratic|rep|dem) (?:party )?question|municipal (?:court )?judge", re.I)
LEFT_OUT = [      # (date, county, start of the name, why)
    ("2016-11-08", "Cobb", "CITY OF MARIETTA", "advisory question on term limits (ajc.com)"),
    ("2016-11-08", "Fulton", "COLLEGE PARK NOISE", "advisory question on airport noise, House Bill 1002 of 2016"),
    ("2017-11-07", "Fulton", "EAST POINT AIRPORT", "the same question on airport noise in the next city"),
    ("2016-11-08", "Hall", "Advisory", "advisory"),
    ("2020-03-24", "", "", "primary called off; the questions were voted on and counted on 9 June 2020"),
    ("2022-05-24", "Sumter", "TSPLOST", "one county's part of a regional question whose other parts are not posted"),
    ("2026-05-19", "Ware", "Nonbinding", "advisory"),
    ("2026-11-03", "Union", "Advisory", "advisory, House Bill 1120 of 2026"),
    ("2026-11-03", "Johnson", "Question", "four opinion questions about a county service (staffing, hours, cleanliness, funding)"),
]

# date | county | start of the name | whose, if the name does not say | same question as | what it is about
# "school" = the county's school district, "school:X" = X's own school system, "city:X" = a city or town.
SETTLED = """
2024-11-05|Appling|Appling Ad Valorem|school||homestead exemption from school taxes
2024-11-05|Barrow|Homestead Exemption|school||
2024-11-05|Carroll|City of Bremen|city:Bremen|City of Bremen - Brunch Bill|
2024-11-05|Elbert|Property Taxes Exemption for Certain|county||
2024-11-05|Gordon|City of Fairmount|city:Fairmount||package sale of distilled spirits
2024-11-05|Glynn|(S) 1% Sales Tax|school||renewal of the ESPLOST
2024-11-05|Hall|Special HB 1271|school:Gainesville||
2024-11-05|Hancock|(S) Hancock SPLOST|school||for educational purposes, up to $2,200,000
2024-11-05|Irwin|Ocilla|county||
2024-11-05|Jackson|Homestead Exemption HB 1003|school||senior citizens, school taxes
2024-11-05|Jackson|Homestead Exemption HB 1004|school||senior citizens, school taxes
2024-11-05|Jackson|Homestead Exemption HB 1068|school:Jefferson||school taxes
2024-11-05|Jackson|Homestead Exemption HB 1460|school:Commerce||school taxes
2024-11-05|Jackson|Homestead Exemption HB 1461|county||county taxes
2024-11-05|Jenkins|Special 1% Sales|county||SPLOST
2024-11-05|Jones|One (1%) Percent|county||in fact a TSPLOST, for transportation
2024-11-05|Murray|Impose 1%|county||TSPLOST, for roads and bridges
2024-11-05|Oconee|Reconstitution|school||
2024-11-05|Putnam|(S) Putnam Ad Valorem|school||homestead exemption from school taxes
2024-11-05|Rabun|Sunday|city:Clayton||
2024-11-05|Screven|Sales and Use Tax|county||SPLOST, continued
2024-11-05|Taliaferro|SPLOST|school||in fact the ESPLOST
2024-11-05|Washington|(S) SPLOST|school||in fact the ESPLOST, renewed, up to $28,000,000
2024-11-05|Wilkes|GA HB 1483|city:Washington||term limits for the mayor and council
2025-11-04|Bartow|Homestead Exemption (Cart|school:Cartersville||school taxes
2025-11-04|Berrien|Enigma SP|city:Enigma||package sale of distilled spirits
2025-11-04|Bryan|Homestead Referendum|school||school taxes
2025-11-04|Carroll|Continuation of 1%|county||SPLOST
2025-11-04|Chatham|School Tax Relief|school||homestead exemption
2025-11-04|Cherokee|Senior Homestead Exemption|school||school taxes
2025-11-04|Clayton|Sales and Use Tax|county||SPLOST, reimposed
2025-11-04|Clinch|1% Sales Tax|county||SPLOST
2025-11-04|Coweta|Continuation of One|school||ESPLOST
2025-11-04|Coweta|Increased Senior|school||school taxes
2025-11-04|Dawson|Homestead Exemption From County And|county||House Bill 824, closes older exemptions to newcomers
2025-11-04|DeKalb|Act 358, SB 330|school:Atlanta|Ad Valorem City of Atlanta|
2025-11-04|Effingham|Package Sales|city:Rincon||
2025-11-04|Effingham|Sunday Package|city:Rincon||
2025-11-04|Fayette|Peachtree City|city:Peachtree City||homestead exemption
2025-11-04|Fulton|Ad Valorem City of Atlanta|school:Atlanta||homestead exemption from school taxes, Senate Bill 330
2025-11-04|Fulton|East Point|city:East Point||1% sales tax for water and sewer (MOST)
2025-11-04|Fulton|General Obligation Bond|city:Johns Creek||
2025-11-04|Gilmer|Special 1%|county||SPLOST, renewed
2025-11-04|Gordon|Homestead Exemption - Calhoun|school:Calhoun||school taxes
2025-11-04|Gordon|Homestead Exemption - Gordon|school||school taxes
2025-11-04|Jasper|Sales and Use Tax|county||FLOST
2025-11-04|Jasper|School Board|school||homestead exemption
2025-11-04|Jeff Davis|Authorization|city:Hazlehurst||
2025-11-04|Jones|One Percent|county||SPLOST
2025-11-04|Laurens|Homestead Exemption-Act|school:Dublin||school taxes
2025-11-04|Laurens|School Bonds|school||
2025-11-04|Lincoln|BOE Resolution|school||ESPLOST
2025-11-04|Montgomery|Redevelopment|city:Vidalia|Redevelopment Powers (Vidalia)(Montgomery)|
2025-11-04|Oglethorpe|Senior Homestead|school||school taxes
2025-11-04|Paulding|Freeport|city:Hiram||
2025-11-04|Pickens|Jasper Go Bond|city:Jasper||to be repaid from the county SPLOST
2025-11-04|Pickens|Senior Tax Exemption|school||school taxes
2025-11-04|Polk|Redevelopment|city:Cedartown||
2025-11-04|Schley|Sales Tax|county||FLOST
2025-11-04|Troup|Ad Valorem Tax|school||homestead exemption from school taxes
2025-11-04|Walker|Homestead for Educational|school:Chickamauga||
2025-11-04|Walker|Homestead for Municipal|city:Chickamauga||
2025-11-04|Washington|Sunday Alcohol|city:Harrison||
2025-11-04|Whitfield|Increases Homestead Exemption from Independent|school:Dalton||
2025-11-04|Whitfield|Provides Homestead Exemption from Independent|school:Dalton||
2026-05-19|Barrow|General Obligation|county||to enlarge the courthouse and jail
2026-05-19|Catoosa|Homestead Exemption|school||school taxes
2026-05-19|Dade|Continuation of Special 1%|school||ESPLOST
2026-05-19|Early|Homestead Exemption|school||school taxes
2026-05-19|Gwinnett|Homestead Exemption|school||school taxes
2026-05-19|Lee|1% Sales Tax|school||ESPLOST
2026-05-19|Paulding|Homestead Exemption|school||school taxes
2026-05-19|Pulaski|Pulaski Sales Tax|school||ESPLOST
2026-05-19|Richmond|Reimposition|county||SPLOST
2026-05-19|Richmond|Special One-Half|county||FLOST
2026-05-19|Toombs|Sales Tax|county||SPLOST
2026-05-19|Wayne|Sunday Alcohol|city:Odum||
2026-05-19|Wilkinson|Issuance|city:Toomsboro||
2026-05-19|Wilkinson|Drink Sales|city:Toomsboro||
2026-05-19|Wilkinson|Sunday|city:Toomsboro||
2026-11-03|Bibb|House Bill 1537|school||homestead exemption from school taxes
2026-11-03|Bibb|House Bill 1538|county||homestead exemption from county taxes
2026-11-03|Bryan|Homestead Exemption|school||school taxes
2026-11-03|Candler|HB 57|city:Metter||
2026-11-03|Carroll|Special City of Bremen|school:Bremen|Special Bremen Homestead Exemption|
2026-11-03|Charlton|Sunday Sales|city:Homeland||
2026-11-03|Chatham|BOE Tax|school||homestead exemption
2026-11-03|Chattooga|Trion|school:Trion||
2026-11-03|Columbia|Referendum Pursuant|county||tax credit for homeowners
2026-11-03|Coweta|Town of Sharpsburg|city:Sharpsburg||package sale of distilled spirits
2026-11-03|Douglas|SPLOST|county||in fact a TSPLOST, for transportation
2026-11-03|Effingham|Homeowner's|county||tax credit for homeowners
2026-11-03|Effingham|Redevelopment|city:Springfield||
2026-11-03|Franklin|Referendum for Senior|city:Franklin Springs||
2026-11-03|Glascock|Notice of Election|county||SPLOST
2026-11-03|Gwinnett|Homestead Exemption|school||school taxes
2026-11-03|Hall|HB 1602|school:Gainesville||
2026-11-03|Haralson|Special Bremen|school:Bremen||school taxes
2026-11-03|Harris|Special West Point|city:West Point|SPECIAL City of West Point Homestead Exemption|
2026-11-03|Lee|House Bill 156|school||homestead exemption from school taxes
2026-11-03|Macon|Sunday Alcohol|city:Marshallville||
2026-11-03|McIntosh|General Obligation|city:Darien||to be repaid from the TSPLOST
2026-11-03|Montgomery|One Percent|county||SPLOST, continued
2026-11-03|Newton|Homestead|city:Covington||
2026-11-03|Peach|General Obligation Debt|county||to be repaid from the TSPLOST
2026-11-03|Pickens|Senior Tax|school||school taxes
2026-11-03|Walker|Special Homestead|school||school taxes
2026-11-03|Ware|House Bill Act|school||homestead exemption from school taxes
2012-11-06|Fulton|CITY OF ROSWELL|city:Roswell||bonds for roads, recreation and a fire station
2013-11-05|Cobb|Marietta Bond|city:Marietta||for redevelopment
2016-03-01|Fulton|CITY OF ATLANTA 1%|city:Atlanta||renewal of the MOST, water and sewer
2016-11-08|Fulton|SOUTH FULTON COUNTY|city:South Fulton||to create the City of South Fulton
2016-11-08|Fulton|UNION CITY BONDS|city:Union City||for a community center
2018-11-06|Cobb|Powder Spgs|city:Powder Springs||
2019-11-05|Fulton|SOUTH FULTON|city:South Fulton||
2020-06-09|Fulton|MOST|city:Atlanta||renewal
2020-06-09|Hall|General Obligation Bonds Question - City|school:Gainesville||
2020-06-09|Hall|General Obligation Bonds Question - Hall|school||
2021-11-02|Thomas|Thomasville School Bond|school:Thomasville||
2022-05-24|Cobb|Cityhood Question (East|city:East Cobb||
2022-05-24|Cobb|Cityhood Question (Lost|city:Lost Mountain||
2022-05-24|Cobb|Cityhood Question (Vin|city:Vinings||
2022-11-08|Cobb|Cityhood Question - Mab|city:Mableton||
"""
# What the names leave out (date, county, start of the name -> dollars of a bond, or percent of a sales tax), from official
# notices, the ballot text or news on the vote.
AMOUNTS = {
    ("2012-11-06", "Fulton", "CITY OF ROSWELL"): 14.7e6,                 # patch.com/georgia/roswell, ajc.com
    ("2013-11-05", "Cobb", "Marietta Bond"): 68e6,                       # ajc.com
    ("2016-11-08", "Fulton", "JOHNS CREEK BOND"): 40e6,                  # LandVote
    ("2016-11-08", "Fulton", "CITY OF MILTON BOND"): 25e6,               # LandVote
    ("2016-11-08", "Fulton", "UNION CITY BONDS"): 5e6,                   # wabe.org
    ("2016-11-08", "Fulton", "ATLANTA MARTA"): 0.5,                      # ajc.com, as the next two
    ("2016-11-08", "Fulton", "ATLANTA T-SPLOST"): 0.4,
    ("2016-11-08", "Fulton", "FULTON COUNTY T-SPLOST"): 0.75,
    ("2020-06-09", "Hall", "General Obligation Bonds Question - Hall"): 258e6,               # gainesvilletimes.com
    ("2020-06-09", "Hall", "General Obligation Bonds Question - City"): 83e6,
    ("2024-11-05", "DeKalb", "Chamblee Bond"): 30e6,                     # ballotpedia.org
    ("2025-11-04", "Fulton", "General Obligation Bond"): 40e6,           # johnscreekga.gov
    ("2025-11-04", "Laurens", "School Bonds"): 40e6,                     # ballot text
    ("2026-05-19", "Barrow", "General Obligation Bond"): 28e6,           # barrowga.org
    ("2026-11-03", "Calhoun", "LHOST"): 1.0,                             # ballot text
    ("2026-11-03", "Fulton", "Special TSPLOST"): 0.75,                   # fultoncountyga.gov
    ("2026-11-03", "Peach", "General Obligation Debt"): 18.2e6,          # ballot text
    ("2026-11-03", "Tattnall", "General Obligation School Bonds"): 20e6,                     # ballot text
}
ONE_COUNTY_ONLY = re.compile(r"^(Atlanta|College Park|Lula|Austell|Meigs)\b")      # cities that reach into a second county


# ---------------------------------------------------------------- download
def _get(url: str) -> bytes:
    time.sleep(1)
    r = subprocess.run(["curl", "-sSf", "-L", "-m", "300", "-A", AGENT, url], capture_output=True)
    return r.stdout if r.returncode == 0 else b""


def fetch() -> None:
    DIR.mkdir(parents=True, exist_ok=True)
    listing = _get(STATE + "results/public/api/jurisdictions/Georgia")
    (DIR / "jurisdictions_Georgia.json").write_bytes(listing)
    for e in json.loads(listing.decode("utf-8-sig"))["elections"]:
        out = DIR / f"export-{e['publicElectionId']}.json"
        if not out.exists():
            out.write_bytes(_get(f"{STATE}cdn/results/Georgia/{out.name}"))
    pdf = DIR / "tax_record" / "history.pdf"
    pdf.parent.mkdir(exist_ok=True)
    pdf.write_bytes(_get(TAXES))
    subprocess.run(["pdftotext", "-layout", str(pdf), str(pdf.with_suffix(".txt"))], check=True)
    for county in COUNTY_SITES:
        folder = DIR / "county_sites" / county
        folder.mkdir(parents=True, exist_ok=True)
        listing = _get(f"{CLARITY}{county}/elections.json")
        (folder / "elections.json").write_bytes(listing)
        for e in json.loads(listing.decode("utf-8-sig")):
            version = _get(f"{CLARITY}{county}/{e['EID']}/current_ver.txt").decode().strip()
            if version:
                (folder / f"{e['EID']}.zip").write_bytes(_get(f"{CLARITY}{county}/{e['EID']}/{version}/reports/summary.zip"))


# ---------------------------------------------------------------- read the files
def _text(x) -> str:
    return x if isinstance(x, str) else str(x[0].get("text", "")) if x else ""


def _drop_precincts(o: dict) -> dict:           # they are nine tenths of a file and are not needed here
    o.pop("precinctResults", None)
    o.pop("groupResults", None)
    return o


def _is_question(options: list) -> bool:
    return len(options) in (2, 3) and any(re.match(r"\s*(yes|no)\b", a, re.I) for a, _ in options)


def _yes_no(options: list) -> tuple[int, int]:
    return tuple(sum(v for a, v in options if re.match(rf"\s*{w}\b", a, re.I)) for w in ("yes", "no"))


def _state_file(election: str):
    """(county, question, yes, no) for every yes/no question listed under a county."""
    data = json.loads((DIR / f"export-{election}.json").read_text(encoding="utf-8-sig"), object_hook=_drop_precincts)
    for place in data.get("localResults") or []:
        for item in place.get("ballotItems") or []:
            options = [(_text(o["name"]), o.get("voteCount") or 0) for o in item.get("ballotOptions") or []]
            if _is_question(options):
                yield _text(place["name"]).replace(" County", ""), re.sub(r"\s+", " ", _text(item["name"])).strip(), *_yes_no(options)


def _county_files(county: str):
    folder = DIR / "county_sites" / county
    listing = {e["EID"]: e for e in json.loads((folder / "elections.json").read_text(encoding="utf-8-sig"))}
    for f in sorted(folder.glob("*.zip")):
        with zipfile.ZipFile(f) as z:
            rows = list(csv.DictReader(io.StringIO(z.read(z.namelist()[0]).decode("utf-8-sig", "replace"))))
        votes = defaultdict(list)
        for r in rows:
            votes[r["contest name"]].append((r["choice name"], int(r["total votes"] or 0)))
        date = pd.to_datetime(listing[f.stem]["Date"].split()[0]).strftime("%Y-%m-%d")
        for name, options in votes.items():
            if _is_question(options):
                yield f"county_sites/{county}/{f.name}", date, re.sub(r"\s*\(Vote For 1\)|<br>.*", "", name, flags=re.S).strip(), *_yes_no(options)


def scan() -> pd.Series:
    """How many local yes/no questions each state file holds: shows that nothing was missed. Slow: reads all 119 files."""
    n = {}
    for f in sorted(DIR.glob("export-*.json")):
        names = pd.Series([q for _, q, *_ in _state_file(f.stem[7:]) if not NOT_LOCAL.search(q)], dtype="object")
        n[f.stem[7:]] = (names.map(names.value_counts()) < 60).sum()        # one name in 60 counties is a statewide question
    return pd.Series(n)


def questions() -> pd.DataFrame:
    rows = []
    for election, date in EXPORTS.items():
        rows += [(f"export-{election}.json", date, *q) for q in _state_file(election)]
    for county in COUNTY_SITES:
        for ref, date, name, yes, no in _county_files(county):
            if not name.startswith("TSPLOST - "):               # the regional tax of 2012, counted in full in the state's file
                rows.append((ref, date, county, name, yes, no))
    q = pd.DataFrame(rows, columns=["file", "date", "county", "name", "yes", "no"])
    q = q[~q["name"].str.contains(NOT_LOCAL)]
    out = [any(d == date and county.startswith(c) and name.startswith(start) for d, c, start, _ in LEFT_OUT)
           for date, county, name in zip(q["date"], q["county"], q["name"])]
    return q[[not o for o in out]].reset_index(drop=True)


# ---------------------------------------------------------------- whose question, and what about
def _settled() -> list[list[str]]:
    return [line.split("|") for line in SETTLED.strip().splitlines()]


@lru_cache(maxsize=1)
def _cities() -> list[tuple[str, str]]:
    g = load_govs()
    g = g[(g["state"] == "GA") & (g["kind"] == "municipality")]["name"].str.replace(r"^(CITY|TOWN) OF ", "", regex=True)
    return sorted({(norm(n), n.title().replace("Lagrange", "LaGrange").replace("Mcd", "McD")) for n in g}, key=lambda t: -len(t[0]))


def _city_in(name: str, county: str) -> str | None:
    """The city named in the question, the county's own name aside (Dawson is a county and, elsewhere, a city)."""
    s = f" {norm(re.sub(r'[()]', ' ', name))} "
    s = re.sub(rf" (city of )?{norm(county)}(?= )", lambda m: m[0] if m[1] else " ", s, count=0)
    return next((nice for short, nice in _cities() if f" {short} " in s), None)


SCHOOL = re.compile(r"\bschool|educat|e-?splost|\bBOE\b", re.I)


def whose(date: str, county: str, name: str, code: str) -> tuple[str, str, str | None]:
    if name.startswith("TSPLOST - "):                       # 2012: twelve regions, each a special district for this tax
        return re.sub(r"^TSPLOST - | District$", "", name) + " Transportation District", "special_district", "road"
    kind, _, place = code.partition(":")
    if kind == "city":
        return place, "municipality", None
    if kind == "school" or (not kind and SCHOOL.search(name)):
        return f"{place} City" if place else f"{county} County", "school_district", None
    city = None if kind == "county" else _city_in(name, county)
    return (city, "municipality", None) if city else (f"{county} County", "county", None)


def classify(text: str, gov_type: str) -> tuple[str, str]:
    """(mechanism, purpose) from the name and the note on it."""
    has = lambda rx: re.search(rx, text, re.I)
    school = gov_type == "school_district"
    if has(r"alcohol|sunday|package sale|distilled|spirits|liquor|brunch|malt bev|\bdrink\b|pouring|issuance of licenses"):
        return "alcohol", "other"
    if has(r"tax credit|exempt|ad valorem|freeport") or (has(r"homestead") and not has(r"local option")):
        return "other", "schools" if school else "general"
    own_bond = has(r"repaid from|^general obligation debt")             # not the many "sales tax and bond" questions
    if not own_bond and has(r"splost|flost|[hl]host|ptrlost|\bmost\b|\bmarta\b|local option|floating sales|"
                            r"sales\W+(and |& )?(use )?tax"):
        if school:
            return "sales_tax", "schools"
        if has(r"t-?splost|transp|transit|mobility|marta"):
            return "sales_tax", "roads"
        if has(r"\bmost\b"):
            return "sales_tax", "water_sewer"
        return "sales_tax", "general" if has(r"lost\b|lhost|option|floating") else "unknown"
    if has(r"\bbonds?\b|general obligation"):
        for rx, purpose in ((r"tsplost", "roads"), (r"performing arts|chamblee|johns creek|milton|community center", "parks_culture"),
                            (r"redevelopment", "other"), (r"jail", "public_safety"), (r"roads, recreation|splost", "general")):
            if has(rx):
                return "bond", purpose
        return "bond", "schools" if school else "unknown"
    if has(r"annex|cityhood|term limit|reconstitution|to create the city"):
        return "governance", "other"
    if has(r"redevelopment|revelopment"):
        return "other", "other"                              # lets a city or county set up tax allocation districts
    if has(r"fluori|flouri"):
        return "other", "water_sewer"
    return "other", "schools" if school else "unknown"


@lru_cache(maxsize=1)
def tax_record() -> pd.DataFrame:
    """place, kind, start, end of every local sales tax. Each block of the PDF names a place, then a kind, then its periods."""
    rows, place, kind = [], "", ""
    for line in (DIR / "tax_record" / "history.txt").read_text(encoding="utf-8").replace("\f", "").splitlines():
        head = re.match(r"\s?\d{3}[A-Z]?\s{2,}(\S+( \S+)*)", line)
        if head:
            place, line = head[1], line[head.end():]
        period = re.search(r"(\d\d/\d\d/\d{4})(?:\s+(\d\d/\d\d/\d{4}))?\s+[\d.]+\s*$", line)
        if period:
            kind = line[:period.start()].strip() or kind
            rows.append((place, kind, period[1], period[2]))
    t = pd.DataFrame(rows, columns=["place", "kind", "start", "end"])
    t["start"] = pd.to_datetime(t["start"], format="%m/%d/%Y")
    t["end"] = pd.to_datetime(t["end"], format="%m/%d/%Y", errors="coerce").fillna(pd.Timestamp("2200-01-01"))    # no end, or 2999
    t["place"] = t["place"].str.replace("Dekalb", "DeKalb")
    return t


def _periods(gov_name: str, gov_type: str, county: str, purpose: str, text: str) -> pd.DataFrame | None:
    """The periods in which this government had a tax of the kind the question is about."""
    kind = ("ELOST" if gov_type == "school_district" else "PTRLOST" if re.search(r"flost|floating|flexible|property tax relief", text, re.I)
            else "Local MARTA" if "MARTA" in text else "TSPLOST" if purpose == "roads" else "Other Local" if purpose == "water_sewer"
            else "HOST" if "LHOST" in text else "SPLOST" if purpose == "general" else None)
    if kind is None or gov_type == "special_district":
        return None
    t = tax_record()
    t = t[t["place"].str.match(re.escape(county) + r"(\*| \(|$)") & (t["kind"] != "TSPLOST 1")]       # 1 is the regional tax
    if gov_type == "municipality":
        t = t[t["place"].str.contains(f"({gov_name})", regex=False)]
    return t[t["kind"].str.contains(rf"\b{kind}")]


def _renewal(date: str, mechanism: str, text: str, periods: pd.DataFrame | None) -> str:
    if mechanism == "bond" or re.search(r"^tsplost - .* district", text, re.I):         # the regional tax of 2012 was the first
        return "new"
    if mechanism != "sales_tax" or periods is None:
        return "unknown"
    day = pd.Timestamp(date)
    return "renewal" if ((periods["start"] <= day) & (periods["end"] >= day - pd.Timedelta(days=365))).any() else "new"


def _amount(date: str, county: str, name: str, mechanism: str, gov_type: str, text: str) -> tuple[float, str]:
    known = next((v for (d, c, start), v in AMOUNTS.items() if (d, c) == (date, county) and name.startswith(start)), float("nan"))
    if mechanism == "bond":
        return known, "principal"
    if mechanism != "sales_tax":
        return float("nan"), "unknown"
    if known == known:
        return known, "rate_percent"
    if re.search(r"one-half percent", text, re.I):
        return 0.5, "rate_percent"
    stated = re.search(r"\b1\s?%|\b1 percent|\bone (\(1%?\) )?percent", text, re.I)
    regional = gov_type == "special_district"                               # 48-8-241: 1 percent
    by_law = regional or ((gov_type == "school_district" or re.search(r"splost|\bmost\b|special purpose local option", text, re.I))
                          and not re.search(r"t-?splost|transp|transit", text, re.I))   # SPLOST, E-SPLOST, MOST: 1 percent
    return (1.0 if stated or by_law else float("nan")), "rate_percent"


# ---------------------------------------------------------------- the parser
def load() -> pd.DataFrame:
    q = questions()
    table, used = _settled(), set()
    code, same, note = [], [], []
    for date, county, name in zip(q["date"], q["county"], q["name"]):
        hit = next((i for i, t in enumerate(table) if t[0] == date and t[1] == county and name.startswith(t[2])), None)
        used.add(hit)
        code.append(table[hit][3] if hit is not None else "")
        same.append(table[hit][4] if hit is not None and table[hit][4] else name)
        note.append(table[hit][5] if hit is not None else "")
    unused = [t for i, t in enumerate(table) if i not in used]
    if unused:
        raise ValueError(f"SETTLED lines that match no question: {unused}")
    gov = [whose(*r) for r in zip(q["date"], q["county"], q["name"], code)]
    q["gov_name"], q["gov_type"], q["district_kind"] = zip(*gov)
    q["title"], q["note"], q["votes"] = same, note, q["yes"] + q["no"]
    # One question of one government on one day, in however many counties. The part with most votes names it.
    q = q.sort_values("votes", ascending=False, kind="stable")
    q["note"] = q["note"].where(q["note"] != "")
    d = q.groupby(["date", "gov_type", "gov_name", "title"], sort=False).agg(
        file=("file", "first"), county=("county", "first"), counties=("county", lambda s: "+".join(s)), note=("note", "first"),
        district_kind=("district_kind", "first"), yes=("yes", "sum"), no=("no", "sum")).reset_index()
    d["text"] = d["title"] + d["note"].map(lambda n: f" [{n}]" if isinstance(n, str) else "")
    kind = [classify(t, g) for t, g in zip(d["text"], d["gov_type"])]
    d["mechanism"], d["purpose"] = zip(*kind)
    tag = []
    for m, t in zip(d["mechanism"], d["text"]):
        lowers = m == "other" and re.search(r"exempt|ad valorem|freeport|homestead|tax credit", t, re.I) and "closes older" not in t
        tag.append(" [yes = allow sales]" if m == "alcohol" else " [yes lowers property tax]" if lowers else "")
    part = ["; one county's part" if f.startswith("county_sites") and ONE_COUNTY_ONLY.match(g) else "" for f, g in zip(d["file"], d["gov_name"])]
    amount = [_amount(*r) for r in zip(d["date"], d["county"], d["title"], d["mechanism"], d["gov_type"], d["text"])]
    region = d["gov_type"] == "special_district"
    periods = [_periods(*r) for r in zip(d["gov_name"], d["gov_type"], d["county"], d["purpose"], d["text"])]
    return pd.DataFrame({
        "source": "ga_sos", "source_ref": d["file"] + ": " + d["counties"] + " / " + d["title"] + part,
        "state": "GA", "date": pd.to_datetime(d["date"]), "gov_name": d["gov_name"], "gov_type": d["gov_type"],
        "district_kind": d["district_kind"], "county": (d["county"] + " County").where(~region),
        "title": d["text"] + tag, "mechanism": d["mechanism"], "purpose": d["purpose"],
        "new_or_renewal": [_renewal(*r) for r in zip(d["date"], d["mechanism"], d["text"], periods)],
        "amount": [a for a, _ in amount], "amount_kind": [k for _, k in amount],
        "yes": d["yes"], "no": d["no"], "threshold": 50.0,
        "passed": computed_result(d["yes"], d["no"], pd.Series(50.0, index=d.index)), "passed_basis": "computed",
    })


def check_taxes(d: pd.DataFrame) -> pd.Series:
    """Votes on a sales tax by result and by what the tax record shows after the vote."""
    d = d[d["mechanism"] == "sales_tax"]
    seen = []
    for r in d.itertuples():
        p = _periods(r.gov_name, r.gov_type, str(r.county).replace(" County", ""), r.purpose, r.title)
        if p is None:
            seen.append("not looked up")
        elif ((p["start"] > r.date) & (p["start"] <= r.date + pd.Timedelta(days=1100))).any():
            seen.append("a new period began")
        else:
            seen.append("the old period still runs" if ((p["start"] <= r.date) & (p["end"] >= tax_record()["start"].max())).any() else "no tax")
    return d.groupby([d["passed"], pd.Series(seen, index=d.index)]).size()


if __name__ == "__main__":
    save("ga_sos", load(), public=True)
