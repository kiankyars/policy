"""Iowa: local votes from the result papers of the counties, 1976 to 2026.

Votes. Iowa had no state list of local votes before November 2021 (that list is ia_measures). Each county auditor counts the votes, and many put
the reports of past elections on the county's site. Used are the sites whose rules for programs allow reading them. 51 of the 99 counties are in the
list. About 40 refuse programs; the others keep no results, or none that name the question. Most sites share one template (ia_counties_sites.csv,
read by ia_counties_fetch.py). Johnson, Story, Dallas, Pottawattamie and Polk have pages of their own. Where the minutes of the county board give
the canvass, the minutes are used, because they are final and print the whole question: Polk 1996 to 2025, Woodbury 1998 to 2020, Cedar, Muscatine,
and single elections of ten more counties.

ia_counties_votes.csv is a hand-made table, one line for each vote and paper, made by reading the papers: file, page, government, kind of question and
counts. load() looks up each pair of counts on its page and stops if one is not there. Column `read`: "eye" where the counts were read from the picture
of the page and no program can find them there (a poor scan, or counts written in words); load() does not test these lines. Lines with the same key are
parts of one vote and are added up.
Column `left_out`: why a vote is not used; load() checks its counts too and then drops it.
ia_counties_files.csv says where each file came from.

Kinds. Reports before 2010 often print "Public Measure A" and nothing more. The kind then comes from the sample ballot, the notice, the board's
minutes, the needed share printed on the report, or a local paper; the column `note` says so where it is not one of the first three. A question
whose kind is not known is left out, whoever won. So is one whose kind is known only from a paper printed after the count (column `left_out`),
because papers write above all about the bonds that fail, and about those that pass and are spent. Minutes and canvasses are written for every
election and may name the kind. The card lists the closest votes left out.

Whole votes (Iowa Code 47.2). Until 1 July 2019 the county with the most taxable property of a city or school district ran its special, city and
school elections for all its voters, also those across the county line. A report of such an election is the whole vote. Since then, and at every
general election, each county counts its own voters. Then a vote is used only if the paper gives the total of all counties (a second canvass about
two weeks after the vote), if the parts were found in each county, or if the county holds 99.5% of the residents. Community colleges reach over
many counties, and each county always counted its own part, so only canvasses that add up all of them are used. A vote on the local sales tax is held
city by city in each county, so a report covers only its own county at any date. Column `whole` overrules this where the paper itself says it.
Laws: https://www.legis.iowa.gov/docs/code/2017/47.2.pdf and https://www.legis.iowa.gov/docs/code/2019/47.2.pdf

Threshold, from the Iowa Code (https://www.legis.iowa.gov/docs/code/<section>.pdf), as in ia_measures. In addition:
  60%              levy of a district for emergency medical services (357F.8). For bonds the rule is older than the list: Johnson County prints
                   "60% required" beside the bond votes of 1976 to 1985
  more than half   county levy above the limit (331.425), revenue bonds of a joint building authority of a county and a city (346.27(10)), city
                   levies for a memorial building, museum or library (384.12), levy of the county extension council (176A.10), telephone
                   surcharge for the emergency number (34A.6), sales tax for school buildings voted by county until 2008 (422E.2, read for the
                   study's ia_doe), schoolhouse and enrichment levies of the 1970s and 1980s (Johnson County prints "50% required"), union or
                   end of school districts (275.20, 275.55), end of a city (368.3), sale of school property and textbooks (278.1)

New or renewal: only where the paper says so. Bonds are new.
"""
from __future__ import annotations

import re
import sys
from datetime import date
from functools import lru_cache

import pandas as pd
from bs4 import BeautifulSoup

from ..geo import link, load_govs
from ..purpose import purpose_from_text
from ..schema import computed_result
from . import web
from .common import county_shares, save_extra
from .ia_measures import KINDS as STATE_KINDS
from .ia_ne_text import pages

DIR = web.DIR / "ia_counties"
HERE = __file__.removesuffix(".py")
OWN_COUNTY = date(2019, 7, 1)                                   # since this day each county counts its own voters at every election
KINDS = STATE_KINDS | {                                         # kind: mechanism, percent needed, purpose (None: from the words), the kind in words
    "losst repeal": ("other", 50, "general", "end of the local option sales tax (yes ends it)"),
    "enrichment levy": ("property_tax", 50, "schools", "school enrichment levy"),
    "schoolhouse levy": ("property_tax", 50, "schools", "schoolhouse levy"),
    "silo": ("sales_tax", 50, "schools", "county sales tax for school buildings"),
    "county levy": ("levy_limit_override", 50, "general", "county levy above the legal limit"),
    "city levy": ("property_tax", 50, "parks_culture", "city levy outside the general limit"),
    "extension levy": ("property_tax", 50, "other", "levy of the county extension council"),
    "college levy": ("property_tax", 50, "schools", "levy of the community college for its buildings and equipment"),
    "authority bond": ("bond", 50, "public_safety", "revenue bonds of a joint building authority of the county and a city"),
    "franchise fee": ("other_tax", 50, "general", "fee of the gas and electric companies that is passed on to their customers"),
    "annexation": ("governance", 50, "other", "annexation of land by the city"),
    "ems district": ("property_tax", 60, "public_safety", "levy of a district for emergency medical services"),
    "e911": ("other_tax", 50, "public_safety", "telephone surcharge for the emergency number"),
    "merger": ("governance", 50, "schools", "union of school districts"),
    "dissolution": ("governance", 50, "schools", "end of a school district"),
    "property": ("other", 50, "schools", "sale or use of school property"),
    "textbook": ("other", 50, "schools", "textbooks"),
    "land use": ("land_use", 50, "other", "land use"),
    "ordinance": ("governance", 50, "other", "city ordinance"),
    "governance": ("governance", 50, "other", "form of government"),
    "city ends": ("governance", 50, "other", "end of the city"),
    "bars": ("other", 50, "other", "who may be in bars after ten at night"),
    "city charge": ("other", 50, "general", "monthly charge on the city's utility bills"),
}
SALES_TAX = {"losst", "losst use", "losst repeal"}
SCHOOLS = {"West Burlington": "West Burlington Independent School District", "Olin": "Olin Consolidated School District"}


def fetch():
    for f, url in pd.read_csv(f"{HERE}_files.csv").values:
        web.get(url, DIR / f)


@lru_cache(maxsize=None)
def _text(file: str) -> list[str]:
    """The pages of a paper; a web page or a table is one page."""
    path = DIR / file
    if path.suffix == ".pdf":
        return pages(path)
    if path.suffix == ".xlsx":
        return [" ".join(str(x) for x in sheet.to_numpy().ravel() if pd.notna(x)) for sheet in pd.read_excel(path, sheet_name=None, header=None).values()]
    return [BeautifulSoup(path.read_bytes(), "lxml").get_text(" ")]


def _printed(row) -> bool:
    """Do both counts stand on the page?"""
    sheets = _text(row.path)
    sheets = [sheets[int(row.page) - 1]] if row.page else sheets
    whole = [re.sub(r"\d+[.,]\d+", " ", re.sub(r"(?<=\d)[,.](?=\d{3}\b)", "", s)) for s in sheets]      # 1,234 is 1234; shares like 56.12 are no counts
    return any({row.yes, row.no} <= set(re.findall(r"\d+", s)) for s in whole)


def _government(name: str, kind: str) -> str:
    return SCHOOLS.get(name, name + " Community School District") if kind == "school_district" else name


def votes() -> pd.DataFrame:
    """The table, checked against the papers, one row for each vote."""
    v = pd.read_csv(f"{HERE}_votes.csv", dtype=str, keep_default_na=False)
    v["path"] = v["county"].str.lower().str.replace(" ", "_") + "/" + v["file"]
    lost = [f"{r.path} page {r.page}: {r.yes} to {r.no}" for r in v.itertuples() if r.read != "eye" and not _printed(r)]
    if lost:
        raise ValueError(f"{len(lost)} counts are not in their files: {lost[:12]}")
    fips = {r.county: r.county_fips for r in load_govs().query("state == 'IA' and kind == 'county'").itertuples()}
    v = v.assign(code=v["county"].str.upper().map(fips), yes=v["yes"].astype(int), no=v["no"].astype(int),
                 ref=v["path"] + v["page"].map(lambda p: f" page {p}" if p else "") + v["read"].map(lambda r: " (read by eye)" if r else "")
                 + v["unofficial"].map(lambda u: " (unofficial)" if u else "") + v["note"].map(lambda n: f" ({n})" if n else ""))
    same = ["key", "date", "government", "gov_type", "district", "kind", "question", "amount", "renewal", "whole", "left_out"]
    if v.groupby("key")[same].nunique().max().max() > 1:
        raise ValueError("lines with one key must agree on everything but the county and the counts")
    return v.groupby(same, as_index=False, sort=False).agg(county=("county", "first"), codes=("code", lambda c: "|".join(sorted(set(c)))),
                                                          yes=("yes", "sum"), no=("no", "sum"), ref=("ref", "; ".join))


def _covers(v: pd.DataFrame) -> pd.Series:
    """'all' where one county counted for every voter of the city or school district (see "Whole votes" above); else the counties that counted."""
    when = pd.to_datetime(v["date"])
    general = when.dt.month.eq(11) & when.dt.year.mod(2).eq(0)
    one_count = v["gov_type"].isin(["municipality", "school_district"]) & when.lt(pd.Timestamp(OWN_COUNTY)) & ~general & ~v["kind"].isin(SALES_TAX)
    return v["codes"].where(~(one_count & v["whole"].ne("part") | v["whole"].eq("all")), "all")


def not_the_largest(v: pd.DataFrame) -> pd.DataFrame:
    """Votes taken as whole although the county holds less than half of the residents: each needs a second look."""
    d = v.assign(state="IA", gov_name=[_government(*x) for x in zip(v["government"], v["gov_type"])], covers=_covers(v), date=pd.to_datetime(v["date"]))
    d = link(d[d["covers"].eq("all")])
    held = [county_shares().get(g, {}).get(c, float("nan")) for g, c in zip(d["gov_id"], d["codes"].str[:5])]
    return d.assign(held=held).query("not held >= 0.5")[["date", "county", "gov_name", "kind", "yes", "no", "whole", "held"]]


def load() -> pd.DataFrame:
    v = votes()
    kind = pd.DataFrame([KINDS[k] for k in v["kind"]], columns=["mechanism", "threshold", "purpose", "words"])
    amount = pd.to_numeric(v["amount"], errors="coerce").where(kind["mechanism"].eq("bond"))
    title = kind["words"] + amount.map(lambda a: f", ${a:,.0f}" if a > 0 else "") + v["question"].map(lambda q: f": {q}" if q else "")
    threshold = kind["threshold"].astype(float)
    passed, out = computed_result(v["yes"], v["no"], threshold), v["left_out"].ne("")
    print(f"left out for the reason that the table gives: {out.sum()} votes, {(passed & out).sum()} of them won")
    return pd.DataFrame({
        "source": "ia_counties", "source_ref": v["ref"] + ": " + v["government"] + ", " + title, "state": "IA", "date": v["date"],
        "gov_name": [_government(*x) for x in zip(v["government"], v["gov_type"])], "gov_type": v["gov_type"], "district_kind": v["district"].replace("", pd.NA),
        "county": v["county"], "title": title, "mechanism": kind["mechanism"],
        "purpose": [p if isinstance(p, str) else "schools" if t == "school_district" else purpose_from_text(q)
                    for p, t, q in zip(kind["purpose"], v["gov_type"], v["question"])],
        "new_or_renewal": v["renewal"].replace("", "unknown").where(~kind["mechanism"].eq("bond"), "new"),
        "amount": amount, "amount_kind": amount.notna().map({True: "principal", False: pd.NA}),
        "yes": v["yes"], "no": v["no"], "threshold": threshold, "passed": passed, "passed_basis": "computed",
        "covers": _covers(v),
    })[~out].reset_index(drop=True)


def build():
    save_extra("ia_counties", load(), public=True)


if __name__ == "__main__":
    {"fetch": fetch, "build": build}[sys.argv[1]]()
