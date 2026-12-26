"""Iowa: local measures of 2021 to 2026, from the state's own result site, with the questions from the counties' papers.

Votes. The Secretary of State's election night site (electionresults.iowa.gov, made with Clarity) gives every contest of the city and school
elections of November 2021, 2023 and 2025, and of the general elections of 2024 and 2026, added up over all counties. So a school district that
lies in five counties has its whole vote in one row. For 2024 and 2026 the site leaves out the measures of counties. The site calls a measure by
a letter only ("Tipton School - Public Measure A"). It can lack one: a question of Decorah's schools of November 2024 (WD) stands in Allamakee County's
report, not on the site.

Questions. ia_measures_labels.csv says for each of the 645 measures what it asks, and how that is known:
  a file        the ballot, notice, canvass or list of measures of a county that took part (in data/raw/extra/ia_counties, from the modules ia_counties*)
  "law"         at a general election a school district or college may ask for bonds or other debt only (Iowa Code 39.2(4)(c) and (d))
  "series"      a county-wide vote on the local sales tax: one measure for each city, all on one day, with letters that follow each other
  "news"        a local report; where possible one from before the vote
A measure whose question could not be found has an empty kind and is left out. So has one that is known only from a text that speaks of it because of its
result (a list of what passed, a report on another try after a defeat). load() prints how many of them passed and failed. The words are the
question's own, without the names and instructions that stand around them on a ballot; " ..." shows where something was cut.

New or renewal. Only what the question says, or a paper from before the vote. Renewal: a sales tax "without repeal of the existing" one or with "(renewal)",
a levy the board wants to "continue". New: every bond; a levy that is "additional", that the voters "establish" or that is raised; and three kinds that by law
do not run out, so that nobody is asked to renew them: a hotel tax (423A.4), a school's playground levy (300.2) and a school's debt levy above $2.70
(298.18). All others are unknown: a levy or a sales tax that ran out and is asked for again reads like a new one.

Threshold, from the Iowa Code (https://www.legis.iowa.gov/docs/code/<section>.pdf):
  60%   bonds and loans of any local government (75.1; 384.26(4) cities, 331.442(4) counties, 296.6 schools, 260C.21 colleges), a school's debt
        levy above $2.70 (298.18(3)), a county's levy for emergency medical services (422D.1(3))
  more than half   bonds paid from the state's sales tax for schools, asked for by petition (423F.4), physical plant and equipment levy (298.2(4)),
        instructional support (257.18), playground levy (300.2), local sales tax (423B.1), hotel tax (423A.4), city levies (384.12, 384.7),
        revenue purpose statement (423F.3), franchises (364.2), utility boards (388.2), library boards (392.5), gambling (99F.7)

Kinds. A revenue purpose statement says what a school may do with its share of the state's sales tax. It sets no tax: other. So is a change in the
use of a city's sales tax. A local sales tax is voted on by each city by itself, except that cities which touch each other vote as one block; the block
and the unincorporated area of a county are no governments of their own, so they are kept as districts that are not linked. A county's own question on
this tax is asked in its unincorporated area only (423B.1).

Whole votes. A county that the site lists with no vote at all is taken as counted: where few voters live across the county line, nobody may have come
(Boone County's canvass shows this for Slater in 2024). A county that is missing from the list was not counted, and then the vote is refused if more than
0.5% of the residents live there.

Counts. The site's files were last written on 8 November 2021, 16 November 2023, 16 December 2024, 19 November 2025 and 24 November 2026. The first is one day
before the counties' canvass, so a count of 2021 can be one or two votes away from the final one: source_ref says so.
"""
from __future__ import annotations

import csv
import io
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

import pandas as pd

from ..geo import load_govs
from ..purpose import purpose_from_text
from ..schema import computed_result
from . import web
from .common import save_extra

DIR = web.DIR / "ia_measures" / "state"
HERE = __file__.removesuffix(".py")
SITE = "https://electionresults.iowa.gov/IA"
ELECTIONS = {                                                   # number of the election on the site: version of its files, day
    "111395": ("284644", "2021-11-02"), "118686": ("324701", "2023-11-07"), "122322": ("356043", "2024-11-05"),
    "124196": ("366738", "2025-11-04"), "127077": ("387428", "2026-11-03"),
}
LATEST = "127077"
EARLY = {"111395"}                                              # counts of the day before the counties' canvass
KINDS = {                                                       # kind: mechanism, percent needed, purpose (None: from the words), the kind in words
    "bond": ("bond", 60, None, "general obligation bonds"),
    "save bond": ("bond", 50, "schools", "bonds paid from the state's sales tax for schools"),
    "debt levy": ("levy_limit_override", 60, "schools", "school debt levy above $2.70 and up to $4.05 per $1,000"),
    "ppel": ("property_tax", 50, "schools", "physical plant and equipment levy"),
    "isl": ("property_tax", 50, "schools", "instructional support levy"),
    "perl": ("property_tax", 50, "parks_culture", "public recreation and playground levy"),
    "ems": ("property_tax", 60, "public_safety", "county levy for emergency medical services"),
    "ems city": ("property_tax", 50, "public_safety", "city levy for emergency medical services"),
    "library levy": ("property_tax", 50, "parks_culture", "library levy"),
    "capital levy": ("property_tax", 50, "general", "capital improvements reserve levy"),
    "losst": ("sales_tax", 50, None, "local option sales and services tax"),
    "hotel": ("other_tax", 50, None, "hotel and motel tax"),
    "losst use": ("other", 50, None, "change in the use of the local sales tax"),
    "rps": ("other", 50, "schools", "revenue purpose statement"),
    "gambling": ("other", 50, "other", "gambling"),
    "franchise": ("governance", 50, "other", "franchise"),
    "library board": ("governance", 50, "parks_culture", "library board"),
    "utility": ("governance", 50, "other", "city utility board"),
    "directors": ("governance", 50, "schools", "number, terms or election of school directors"),
    "council": ("governance", 50, "other", "number, terms or election of council members"),
    "charter": ("governance", 50, "other", "city charter"),
}
SAME = {                                                        # one vote that the site shows under two names, because the counties wrote it differently
    ("118686", "Glidden Ralston School - Public Measure DC"): "Glidden-Ralston School - Public Measure DC",
    ("118686", "City of West Branch - Public Measure MF"): "City of West Branch - Public Measure DP",      # Johnson County's letter, Cedar County's letter
    ("124196", "Winfield Mt. Union School - Public Measure KA"): "Winfield-Mt. Union School - Public Measure KA",
    ("124196", "North Butler School - Public Measure CQ"): "North Butler - Public Measure CQ",
    ("124196", "Dallas Center Grimes School - Public Measure DG"): "Dallas Center-Grimes School - Public Measure DG",
    ("124196", "Des Moines Independent School - Public Measure DM"): "Des Moines School - Public Measure DM",
    ("124196", "Iowa Central Community College - Public Measure RD"): "Iowa Central Community College - Public Measure VT",
    ("124196", "Iowa Valley Community College - Public Measure SE"): "Iowa Western Community College - Public Measure SE",       # Mills County's votes; it lies in Iowa Western
}

NO_VOTES = {                                                    # a county with 4 to 12% of the residents is listed without a single vote: not the whole vote
    ("118686", "East Union School - Public Measure UH"), ("124196", "Tri-County School - Public Measure MN"), ("124196", "West Bend-Mallard School - Public Measure RE"),
}


def fetch():
    """The totals of each contest, and its votes by county: an XML file, or for 2026 two files with keys and names."""
    for eid, (version, _) in ELECTIONS.items():
        base = f"{SITE}/{eid}/{version}"
        web.get(f"{base}/reports/summary.zip", DIR / f"{eid}_summary.zip")
        if eid == LATEST:
            web.get(f"{base}/json/details.json", DIR / f"{eid}_details.json")
            web.get(f"{base}/json/sum.json", DIR / f"{eid}_sum.json")
        else:
            web.get(f"{base}/reports/detailxml.zip", DIR / f"{eid}_detailxml.zip")


def _text(raw: bytes) -> str:
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252")


def _name(contest: str) -> str:
    return re.sub(r"\s+", " ", contest.replace("(Vote For 1)", "")).strip()


def _counties(eid: str) -> dict[str, dict[str, int]]:
    """Votes on each contest by county."""
    out: dict[str, dict[str, int]] = {}
    if eid == LATEST:
        names = {c["K"]: c["C"] for c in json.loads((DIR / f"{eid}_sum.json").read_text(encoding="utf-8-sig"))["Contests"]}
        for c in json.loads((DIR / f"{eid}_details.json").read_text(encoding="utf-8-sig"))["Contests"]:
            out[_name(names.get(c["K"], ""))] = {p: sum(v) for p, v in zip(c["P"], c["V"])}
        return out
    with zipfile.ZipFile(DIR / f"{eid}_detailxml.zip") as z:
        for c in ET.fromstring(z.read("detail.xml")).iter("Contest"):
            votes = out.setdefault(_name(c.get("text")), {})
            for county in c.iterfind("Choice/VoteType/County"):
                votes[county.get("name")] = votes.get(county.get("name"), 0) + int(county.get("votes"))
    return out


def contests() -> pd.DataFrame:
    """Every local measure of the site: election, name, yes, no, and the codes of the counties with votes on it."""
    fips = {r.county: r.county_fips for r in load_govs().query("state == 'IA' and kind == 'county'").itertuples()}
    out, where = [], {}
    for eid in ELECTIONS:
        for name, votes in _counties(eid).items():
            where.setdefault((eid, SAME.get((eid, name), name)), set()).update(fips[c.upper()] for c, n in votes.items() if n or (eid, name) not in NO_VOTES)
        with zipfile.ZipFile(DIR / f"{eid}_summary.zip") as z:
            rows = list(csv.DictReader(io.StringIO(_text(z.read(z.namelist()[0])))))
        for r in rows:
            if "measure" in r["contest name"].lower() and (side := re.match(r"yes|no\b", r["choice name"].strip(), re.I)):
                name = _name(r["contest name"])
                out.append(dict(eid=eid, contest=SAME.get((eid, name), name), side=side[0].lower(), votes=int(r["total votes"])))
    d = pd.DataFrame(out).pivot_table(index=["eid", "contest"], columns="side", values="votes", aggfunc="sum").reset_index()
    d["covers"] = ["|".join(sorted(where.get(k, ()))) for k in zip(d["eid"], d["contest"])]
    return d.astype({"yes": int, "no": int})


def government(name: str) -> tuple[str, str, str]:
    """Name, type and kind of district, from the first half of a contest's name."""
    if m := re.fullmatch(r"(.+?) County \((Unincorporated|Contiguous)( Area)?\)|(.*Metro Block.*)", name):
        return name.removeprefix("City of "), "special_district", "sales_tax_area"
    if m := re.fullmatch(r"(.+) Community College", name):
        return name, "special_district", "college"
    if m := re.fullmatch(r"(.+) County", name):
        return m[1], "county", ""
    if m := re.fullmatch(r"City of (.+)", name):
        return m[1], "municipality", ""
    return re.sub(r"( Independent)? School$", "", name) + " Community School District", "school_district", ""


def load() -> pd.DataFrame:
    d = contests()
    labels = pd.read_csv(f"{HERE}_labels.csv", dtype=str, keep_default_na=False)
    labels["contest"] = [SAME.get(k, k[1]) for k in zip(labels["eid"], labels["contest"])]
    labels = labels[labels["kind"].ne("")].drop_duplicates(["eid", "contest"])
    d = d.merge(labels, on=["eid", "contest"], how="left")
    share, unknown = d["yes"] / (d["yes"] + d["no"]), d["kind"].isna()
    print(f"ia_measures: {len(d)} measures, question not known for {unknown.sum()}: {(unknown & (share > 0.6)).sum()} with more than 60% yes, "
          f"{(unknown & share.between(0.5, 0.6, inclusive='right')).sum()} with 50 to 60%, {(unknown & (share <= 0.5)).sum()} with less")
    d = d[~unknown].reset_index(drop=True)
    place = pd.DataFrame([government(re.split(r"\s*(?:-\s*)?Pub\w* Measure", c)[0]) for c in d["contest"]], columns=["gov_name", "gov_type", "district_kind"])
    kind = pd.DataFrame([KINDS[k] for k in d["kind"]], columns=["mechanism", "threshold", "purpose", "words"])
    rest = place["gov_type"].eq("county") & d["kind"].str.startswith("losst")          # a county's question on the sales tax goes to its unincorporated area only
    place.loc[rest, "gov_name"] += " County (Unincorporated Area)"
    place.loc[rest, ["gov_type", "district_kind"]] = ["special_district", "sales_tax_area"]
    amount = pd.to_numeric(d["amount"], errors="coerce")
    said = d["words"].str.replace(r"\s+", " ", regex=True)
    title = d["contest"] + ": " + kind["words"] + amount.map(lambda a: f", ${a:,.0f}" if a > 0 else "") + said.map(lambda w: f". {w}" if w else "")
    school = place["gov_type"].eq("school_district") | place["district_kind"].eq("college")
    purpose = [p if isinstance(p, str) else "schools" if s else purpose_from_text(w) for p, s, w in zip(kind["purpose"], school, said)]
    again = d["kind"].eq("losst") & said.str.contains(r"without repeal|\(renew", case=False)
    levy = d["kind"].isin(["isl", "ppel"])
    again |= levy & said.str.contains(r"\bcontinu(?:e|ing) (?:to levy|levying)", case=False)
    new = d["kind"].isin(["bond", "save bond", "debt levy", "hotel", "perl"])
    new |= (levy | d["kind"].str.contains("levy|^ems")) & said.str.contains(r"exceed(?:ing)? an additional|\bestablish a\b|\bcreation and maintenance|^increase|\bincreasing the\b", case=False)
    return pd.DataFrame({
        "source": "ia_measures",
        "source_ref": [f"{SITE}/{e}/{ELECTIONS[e][0]} {c}" + (" (counts of 8 November 2021, before the canvass)" if e in EARLY else "") + f"; question: {v}" for e, c, v in zip(d["eid"], d["contest"], d["evidence"])],
        "state": "IA", "date": d["eid"].map(lambda e: ELECTIONS[e][1]), **place.replace("", pd.NA), "county": pd.NA, "title": title,
        "mechanism": kind["mechanism"], "purpose": purpose,
        "new_or_renewal": again.map({True: "renewal", False: "unknown"}).mask(new, "new"),
        "amount": amount, "amount_kind": amount.notna().map({True: "principal", False: pd.NA}), "yes": d["yes"], "no": d["no"],
        "threshold": kind["threshold"].astype(float), "passed": computed_result(d["yes"], d["no"], kind["threshold"].astype(float)), "passed_basis": "computed", "covers": d["covers"],
    })


def build():
    save_extra("ia_measures", load(), public=True)


if __name__ == "__main__":
    {"fetch": fetch, "build": build}[sys.argv[1]]()
