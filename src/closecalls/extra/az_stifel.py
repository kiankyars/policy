"""Arizona: local questions of 2022 to 2025, from the election reports of an investment bank (percentages only).

Votes. Stifel advises Arizona's school districts and cities on bonds and publishes a list of every local question after each election day: place, day,
question, pass or fail, and the share of yes with one decimal. Six reports, August 2022 to November 2025 (stifelinstitutional.com). They
are headed "Final Unofficial Results". Those of the four November elections were printed 6 to 13 days after the vote, before the last ballots were
counted. No vote counts are given, so the counts stay empty.
The site turned our program away from the page that lists the reports, so fetch() names what is missing and does not ask again.

Left out:
  statewide questions;
  shares given in whole percents: the report of 2022 and that of May 2023 print those of Maricopa County as "67.0%", "44.0%";
  questions reported by county ("This is Gila County result. Jurisdiction is also in Pinal County"): only a part of the vote, twice;
  two votes of November 2023 in school districts that lie in two counties, where the report does not say that both are counted (ONE_COUNTY).

Threshold. More than half for every kind of question. All printed results agree with it. The law:
  school overrides, bonds      https://www.azleg.gov/ars/15/00481.htm and https://www.azleg.gov/ars/15/00491.htm
  city and county bonds        Constitution, article 9, section 8: https://www.azleg.gov/const/9/8.htm
  spending limits              Constitution, article 9, section 20: https://www.azleg.gov/const/9/20.htm
  fire districts' bonds        https://www.azleg.gov/ars/48/00806.htm
  county road taxes, levies    https://www.azleg.gov/ars/42/06105.htm and https://www.azleg.gov/ars/42/17201.htm
  The 60 percent that voters set in 2022 for new taxes holds for statewide questions only.

Kinds. A school budget override lets the district spend, and tax, above the state's limit for seven years: levy_limit_override. The reports do
not say whether it follows an earlier one. az_stifel_labels.csv says so for 45 of them, from ballot texts, voters' pamphlets, the districts and the
press. For two more only papers from after the vote say it, and these do not count. All overrides within five points of the line were looked up, whoever won. Same rule as in az_pima: one that continues or replaces an earlier
one, at any rate, is a renewal. The rest is "unknown". The state also limits what cities and counties may spend. A vote to lift that limit changes
no tax: governance, as in the study's list for California.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pdfplumber

from ..geo import load_govs
from ..purpose import purpose_from_text
from ..schema import MONEY
from . import web
from .common import save_extra

DIR = web.DIR / "az_stifel"
SITE = "https://stifelinstitutional.com/wp-content/uploads/"
FILES = {
    "August-November-2022-Unofficial-Election-Results.pdf": "2022/11/",
    "March-May-2023-Unofficial-Election-Results.pdf": "2023/05/",
    "August-November-2023-Results-11-14.pdf": "2023/11/",
    "March_May_2024_Results.pdf": "2024/07/",
    "July-Nov-2024-Unofficial-Election-Results.pdf": "2024/11/",
    "Aug_Nov_2025_Unofficial_Election_Results.pdf": "2025/11/",
}
WHOLE = ("August-November-2022", "March-May-2023")   # reports that print Maricopa County's shares as whole percents
HEADS = {"SCHOOL DISTRICT BOND AND OVERRIDE QUESTIONS": "school money", "SCHOOL DISTRICT OTHER ISSUES": "school",
         "COUNTY, CITY/TOWN AND SPECIAL DISTRICT QUESTIONS": "local", "STATE OF ARIZONA": "state"}
NOTE = re.compile(r"Also located in|This is [\w ]+ County result|Measure (also )?(pass|fail)", re.I)
DATES = {"11/4/24": "11/5/24"}                        # one row of the 2024 report; the election was on the 5th
AMOUNTS = {("Dysart Unified No. 89", "$217,000,000"): "$127,000,000"}      # misprint of 2025; the voters' pamphlet says 127 million
LABELS = Path(__file__).with_name("az_stifel_labels.csv")
NAMES = {"Case Grande": "Casa Grande", "Yuma (City)": "Yuma", "Huachuca": "Huachuca City", "Jail District": "Cochise County Jail District",
         "Eastern Arizona College": "Graham County Community College District", "Valleywise Health": "Maricopa County Special Health Care District",
         "Pinetop Fire": "Pinetop Fire District"}
DISTRICTS = {"fire": "Fire", "hospital": "Hospital|Health ?Care", "community_college": "College", "law_enforcement": "Jail District",
             "water_sewer": "Sanitary|Groundwater", "school": "Education Center"}
ONE_COUNTY = {"Sedona-Oak Creek Joint Unified District": "04025", "Ash Fork Joint Unified District": "04005"}      # the larger part
SERVES = {"fire": "public_safety", "hospital": "health", "water_sewer": "water_sewer", "community_college": "schools"}
GENERAL = r"civic buildings|city operations|city hall|education, economic development|\b(police|fire)\b.*\b(street|road|park)"
KINDS = [
    ("bond", r"\bbonds? for|general obligation bonds|revenue bonds|loan agreement"),
    ("levy_limit_override", r"\boverride\b"),
    ("property_tax", r"property tax (levy|to|used|implementation)|(imposition of|authorized existing District) secondary property tax"),
    ("other_tax", r"lodging|hospitality"),
    ("sales_tax", r"(excise|sales|privilege) tax"),
    ("land_use", r"general plan|\bplan tucson\b|rezon|zoning|open space / recreation land"),
    ("governance", r"charter|expenditure limit|franchise|term(s| limits)? (for|of)|years of a|incorporat|council|management area|participation in"),
]
RENEWAL = re.compile(r"^(continue|extend)s|continuation of the city|amendment extending|scheduled to expire", re.I)


def fetch():
    for name, folder in FILES.items():
        if not (DIR / name).exists():
            print(f"missing: {name} from {SITE}{folder}{name}")


def _lines(page) -> list[list[dict]]:
    out: list[list[dict]] = []
    for w in sorted(page.extract_words(x_tolerance=1.5), key=lambda w: (w["top"], w["x0"])):
        if out and abs(w["top"] - out[-1][0]["top"]) < 3.5:
            out[-1].append(w)
        else:
            out.append([w])
    return [sorted(line, key=lambda w: w["x0"]) for line in out]


def read(name: str) -> pd.DataFrame:
    """The rows of one report. A row begins on the line that holds the share; words belong to a column by their place on the line."""
    rows, section, county, day = [], None, "", None
    with pdfplumber.open(DIR / name) as pdf:
        for number, page in enumerate(pdf.pages, 1):
            row, nth = None, 0
            for line in _lines(page):
                text = " ".join(w["text"] for w in line)
                if head := next((v for k, v in HEADS.items() if k in text), None):
                    section, row = head, None
                elif re.fullmatch(r"[A-Z][A-Z. ]+ COUNTY", text):
                    section, county, row = "local", text.removesuffix(" COUNTY").title(), None
                elif re.fullmatch(r"(Page )?\d{1,2}", text) or section is None:
                    row = None
                elif line[-1]["x0"] > 555 and re.fullmatch(r"\d+(\.\d+)?%", line[-1]["text"]):
                    nth += 1
                    date = next((w for w in line if re.fullmatch(r"\d{1,2}/\d{1,2}/\d{2,4}", w["text"]) and w["x0"] < 200), None)
                    day = date or day
                    left = [w for w in line if w["x1"] <= day["x0"]]
                    if section in ("local", "state"):
                        left = left[1:]                                      # the number of the question
                    row = {"file": name, "page": number, "nth": nth, "section": section, "county": county if section == "local" else "", "date": day["text"],
                           "place": left, "title": [w for w in line if day["x1"] <= w["x0"] < 515 and not (section == "school money" and w["text"][0] == "$" and w["x0"] > 436)],
                           "amount": next((w["text"] for w in line if section == "school money" and w["text"][0] == "$" and w["x0"] > 436), ""),
                           "passed": line[-2]["text"] == "Pass", "yes_share": float(line[-1]["text"][:-1]), "note": ""}
                    if line[-2]["text"] not in ("Pass", "Fail"):
                        raise ValueError(f"no result in {name}, page {number}: {text}")
                    rows.append(row)
                elif row and NOTE.search(text) and line[0]["x0"] > 210:
                    row["note"] = text
                elif row:
                    row["place"] += [w for w in line if w["x0"] < day["x0"] and w["x1"] <= day["x1"]]
                    row["title"] += [w for w in line if w["x0"] >= day["x1"]]
    d = pd.DataFrame(rows)
    for c in ("place", "title"):
        d[c] = d[c].map(lambda ws: " ".join(w["text"] for w in ws).replace("- ", "-"))
    return d


def _school(place: str) -> str:
    """"Agua Fria Union No. 216" as the state's list of districts has it."""
    name = re.sub(r" No\..*", "", place)
    if "Education Center" in name:
        return name
    return f"{name} High School District" if name.endswith("Union") else f"{name} District"


def _plain(name: str) -> str:
    """A district's name in small letters, without "school", "district", numbers and signs. The lists of districts spell them in several ways."""
    return re.sub(r"\bno\. ?\d+|school|district|[^a-z]", "", name.lower())


def load() -> pd.DataFrame:
    d = pd.concat([read(f) for f in FILES], ignore_index=True)
    d = d[d["section"].ne("state")]
    d["date"] = pd.to_datetime(d["date"].replace(DATES).str.replace(r"/(\d\d)$", r"/20\1", regex=True), format="%m/%d/%Y")
    d["place"] = d["place"].replace(NAMES)
    for (place, wrong), right in AMOUNTS.items():
        d.loc[d["place"].eq(place) & d["amount"].eq(wrong), "amount"] = right
    school = d["section"].str.startswith("school")
    g = load_govs()
    g = g[g["state"].eq("AZ") & g["kind"].eq("school_district")]
    where = g.assign(name=g["name"].map(_plain)).drop_duplicates("name", keep="last").set_index("name")["county"].str.title()
    d["gov_name"] = d["place"].where(~school, d["place"].map(_school))
    d["county"] = d["county"].where(~school, d["gov_name"].map(_plain).map(where).fillna("").str.replace(r" County$", "", regex=True))
    whole = d["file"].str.startswith(WHOLE) & d["county"].eq("Maricopa") & d["yes_share"].mod(1).eq(0)
    part = d["note"].str.contains("County result|also pass|Also located")
    print(f"questions in the reports: {len(d)}; left out: {whole.sum()} with whole percents, {part.sum()} reported by county")
    d = d[~whole & ~part].copy()
    school = school[d.index]

    title = d["title"]
    d["mechanism"] = np.select([title.str.contains(rx, case=False, regex=True) for _, rx in KINDS], [k for k, _ in KINDS], "other")
    kind = d["place"].map(lambda p: next((k for k, rx in DISTRICTS.items() if re.search(rx, p)), "")).where(~d["county"].eq(d["place"].str.removesuffix(" County")), "")
    d["district_kind"] = kind.where(kind.ne(""))
    d["gov_type"] = np.select([kind.ne(""), school, d["place"].str.endswith(" County")], ["special_district", "school_district", "county"], "municipality")
    money = d["mechanism"].isin(MONEY)
    d["purpose"] = title.map(purpose_from_text).where(~school, "schools")
    d["purpose"] = d["purpose"].mask(d["purpose"].eq("unknown") & money, kind.map(SERVES).fillna("unknown")).mask(money & title.str.contains(GENERAL, case=False), "general")
    renews = title.str.contains(RENEWAL)
    d["new_or_renewal"] = np.select([~money | d["mechanism"].eq("levy_limit_override"), renews], ["unknown", "renewal"], "new")
    principal = title.str.extract(r"\$([\d,]{7,}) general obligation bonds", flags=re.I)[0]
    d["amount"] = pd.to_numeric(d["amount"].where(d["amount"].ne(""), principal).astype(str).str.replace(r"[$,]", "", regex=True), errors="coerce")
    d["amount_kind"] = np.where(d["amount"].isna(), None, np.where(d["mechanism"].eq("levy_limit_override"), "annual_levy", "principal"))
    key = ["date", "gov_name", "what"]                                       # a district can ask for both kinds of override on one day
    label = pd.read_csv(LABELS, parse_dates=["date"]).set_index(key)["new_or_renewal"]
    what = np.where(title.str.contains("District Additional Assistance"), "capital", "running costs")
    at = pd.MultiIndex.from_frame(d.assign(what=what)[key])
    if len(lost := label.index.difference(at)):
        raise ValueError(f"labels without a question: {list(lost)}")
    d["new_or_renewal"] = label.reindex(at).set_axis(d.index).where(d["mechanism"].eq("levy_limit_override")).fillna(d["new_or_renewal"])
    return d.assign(source="az_stifel", state="AZ", threshold=50.0, passed_basis="official", yes=np.nan, no=np.nan,
                    covers=d["gov_name"].map(ONE_COUNTY).where(d["date"].eq("2023-11-07")).fillna("all"),
                    source_ref=d["file"] + ", page " + d["page"].astype(str) + ", row " + d["nth"].astype(str) + " (unofficial)")


if __name__ == "__main__":
    fetch()
    if "build" in sys.argv:
        save_extra("az_stifel", load(), public=False, percent_only=0.05)
