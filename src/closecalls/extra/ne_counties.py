"""Nebraska: local questions in the counties' own result reports, 2002 to 2026.

Votes. Counties print a summary of every statewide election and pass it to the state, which keeps the PDFs in one folder
(countyelectionresults.nebraska.gov, 2014 to 2026, primary in May and general in November). Sarpy and Cass counties use the state's
result site instead (results.enr.clarityelections.com/NE), which also holds Sarpy's special elections. Platte and Buffalo counties keep
older reports on their own sites; Platte's print the whole question.

ne_counties_votes.csv is a hand-made table of the local questions in these files: one line for each question and county, with the file, the
page, the government, the kind of question and the counts. load() looks up every pair of counts on its page (in the text, or in what tesseract
reads in a scan) and stops if one is not there. Column `read` says "eye" where the counts were read from the picture itself, because tesseract
misses a figure. Lines with the same key are parts of one vote and are added up. Column `whole` says "all" where the county prints the total of
all counties of a district.
ne_counties_files.csv lists the files that are not in the state's folder.

Whose question it is stands in the heading ("Centura School Bond") or, in the reports of Platte County, in the question. Where a heading names no
place, the place is known from a race of the same report with the same number of ballots, or from its size; the column `note` says so. A heading
that names only a fire, cemetery, fair or hospital district is read as a question to exceed the levy limit. A question whose place or kind could
not be told is left out and listed in the card. Nothing that was printed after the vote counts, above all not the city's later sales tax rate: it
would give a name only to questions that passed.

A report counts as unofficial if its pages say so. Where they are silent, the name of the file decides (HEADED holds the files whose name is wrong).

Threshold. More than half of the votes on the question. A tie fails. Nothing else counts, neither turnout nor the day.
  school bonds            "a majority of the ballots cast ... in favor", Nebraska Revised Statutes 10-702
  city and county bonds   10-404, 10-406 and 23-120, parks and pools 17-954
  levy above the limit    "a majority of the votes cast upon such question", 77-3444
  local sales tax         77-27,142 and 77-27,142.02
  economic development    18-2713, lotteries 9-625
  county levy for a historical society or museum    "a majority of the legal voters voting thereon", 23-355.01
  https://nebraskalegislature.gov/laws/statutes.php?statute=77-3444 (the others the same way)
A school district that asks for more "property tax request authority" needs 60% (79-3405, since 2023).

Kinds. A question to exceed the levy limit (townships, cemeteries, fire districts, fairs) is levy_limit_override. An economic development program spends
money of the sales tax but sets no tax: other. So is a change in what a sales tax may be used for. A bond that is paid from a sales tax is a
bond. A heading that says only "tax" is an other_tax. Townships in Nebraska keep the local roads, but the headings do not say what a township levy
is for: unknown.

New or renewal: where the words say so, or an earlier question of the same government does. Bonds are new unless the words say otherwise. A sales tax
is also new where the city had none in force on the day of the vote (the state's "Nebraska Tax Rate Chronologies, Table 5", revenue.nebraska.gov).
Levies above the limit run for five years at most and are asked again and again, but the headings do not say so: unknown.
"""
from __future__ import annotations

import csv
import io
import re
import sys
import zipfile
from functools import lru_cache
from urllib.parse import quote

import pandas as pd

from ..geo import load_govs
from ..purpose import purpose_from_text
from ..schema import computed_result
from . import web
from .common import save_extra
from .ia_ne_text import pages

DIR = web.DIR / "ne_counties"
HERE = __file__.removesuffix(".py")
HOST = "https://countyelectionresults.nebraska.gov/election_files/"
KINDS = {                                                       # kind in the table: mechanism, purpose (None: from the words)
    "school bond": ("bond", "schools"), "bond": ("bond", None), "sales tax": ("sales_tax", None), "property tax": ("property_tax", None),
    "tax": ("other_tax", None), "levy override": ("levy_limit_override", None), "request authority": ("levy_limit_override", "schools"), "occupation tax": ("other_tax", None),
    "economic development": ("other", "other"), "tax use": ("other", None), "lottery": ("other", "other"), "alcohol": ("alcohol", "other"), "council": ("governance", "other"),
    "townships": ("governance", "other"), "weed board": ("governance", "other"), "governance": ("governance", "other"), "ordinance": ("governance", "other"),
}
HEADED = {**dict.fromkeys(["Buffalo/2020_General", "Clay/2014_Primary", "Dixon/2024_General", "Holt/2016_General", "Holt/2024_Primary", "Howard/2026_Primary",
                          "Merrick/2016_General", "Pawnee/2020_General", "Webster/2020_Primary"], " (unofficial)"),
          **dict.fromkeys(["Cuming/2020_General", "Kearney/2020_Primary", "Perkins/2012_General", "Richardson/2020_Primary"], "")}
DISTRICTS = {"Cemetery": "cemetery", "Fire": "fire", "Hospital": "hospital", "Library": "library", "Agricultural": "fair", "Sanitary": "water_sewer",
             "College": "college", "Natural Resources": "natural_resources"}
SERVICE = {"Fire": "public_safety", "Hospital": "health", "Library": "parks_culture", "Cemetery": "other", "Agricultural": "other", "Schools": "schools", "College": "schools"}


def fetch():
    votes = pd.read_csv(f"{HERE}_votes.csv", dtype=str, keep_default_na=False)
    urls = dict(pd.read_csv(f"{HERE}_files.csv").values)
    for f in votes["file"].drop_duplicates():
        web.get(urls.get(f) or HOST + quote(f), DIR / f)


@lru_cache(maxsize=None)
def _text(file: str) -> list[str]:
    """The pages of a report; for the state's result site, one "page" for each contest."""
    if file.endswith(".pdf"):
        return pages(DIR / file)
    with zipfile.ZipFile(DIR / file) as z:
        rows = list(csv.DictReader(io.StringIO(z.read("summary.csv").decode("utf8", "replace"))))
    contests: dict[str, str] = {}
    for r in rows:
        contests[r["contest name"]] = contests.get(r["contest name"], "") + f" {r['choice name']}  {r['total votes']}\n"
    return list(contests.values())


def _printed(row) -> bool:
    """Do both counts stand on the page?"""
    sheets = _text(row.file)
    sheets = [sheets[int(row.page) - 1]] if row.page else sheets
    return any({row.yes, row.no} <= set(re.findall(r"\d+", s.replace(",", ""))) for s in sheets)


def votes() -> pd.DataFrame:
    """The table, checked against the files, one row for each vote."""
    v = pd.read_csv(f"{HERE}_votes.csv", dtype=str, keep_default_na=False)
    lost = [f"{r.file} page {r.page}: {r.yes} to {r.no}" for r in v.itertuples() if r.read != "eye" and not _printed(r)]
    if lost:
        raise ValueError(f"{len(lost)} counts are not in their files: {lost[:12]}")
    fips = {r.county: r.county_fips for r in load_govs().query("state == 'NE' and kind == 'county'").itertuples()}
    v = v.assign(code=v["county"].str.upper().map(fips).mask(v["whole"].eq("all"), "all"), yes=v["yes"].astype(int), no=v["no"].astype(int),
                 ref=v["file"] + v["page"].map(lambda p: f" page {p}" if p else "") + v["read"].map(lambda r: f" (read by {r})" if r else "")
                 + v["file"].map(lambda f: HEADED.get(re.sub(r"_(un)?official_results.pdf", "", f), " (unofficial)" if "_unofficial_" in f else "")))
    same = ["key", "date", "government", "gov_type", "kind", "question", "amount", "renewal"]
    if v.groupby("key")[same].nunique().max().max() > 1:
        raise ValueError("lines with one key must agree on everything but the county and the counts")
    return v.groupby(same, as_index=False, sort=False).agg(county=("county", "first"), covers=("code", lambda c: "all" if "all" in set(c) else "|".join(sorted(set(c)))),
                                                          yes=("yes", "sum"), no=("no", "sum"), ref=("ref", "; ".join))


def _purpose(kind: str, question: str, government: str) -> str:
    """From the kind; else from the words of the question; else from what the district is for."""
    if KINDS[kind][1]:
        return KINDS[kind][1]
    said = purpose_from_text(question)
    return next((p for w, p in SERVICE.items() if w in government), "unknown") if said == "unknown" else said


def load() -> pd.DataFrame:
    v = votes()
    v["threshold"] = v["kind"].map(lambda k: 60.0 if k == "request authority" else 50.0)
    amount = pd.to_numeric(v["amount"], errors="coerce")
    return pd.DataFrame({
        "source": "ne_counties", "source_ref": v["ref"] + ": " + v["question"], "state": "NE", "date": v["date"],
        "gov_name": v["government"], "gov_type": v["gov_type"],
        "district_kind": [next((k for w, k in DISTRICTS.items() if w in g), "other") if t == "special_district" else pd.NA for g, t in zip(v["government"], v["gov_type"])],
        "county": v["county"], "title": v["question"], "mechanism": v["kind"].map(lambda k: KINDS[k][0]),
        "purpose": [_purpose(*x) for x in zip(v["kind"], v["question"], v["government"])],
        "new_or_renewal": v["renewal"].replace("", "unknown").where(v["renewal"].ne("") | ~v["kind"].isin(["school bond", "bond"]), "new"),
        "amount": amount, "amount_kind": amount.notna().map({True: "principal", False: pd.NA}),
        "yes": v["yes"], "no": v["no"], "threshold": v["threshold"], "passed": computed_result(v["yes"], v["no"], v["threshold"]), "passed_basis": "computed",
        "covers": v["covers"],
    })


def build():
    save_extra("ne_counties", load(), public=True)


if __name__ == "__main__":
    {"fetch": fetch, "build": build}[sys.argv[1]]()
