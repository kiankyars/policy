"""Utah: local questions of November 2023, 2024, 2025 and 2026.

Votes. The state's results site, https://electionresults.utah.gov/results/public/utah, offers one file for each election since 2023, with every county's
questions and counts. The primaries of 2023, 2024, 2025 and 2026 hold no local question. Older results are on another site of the state, which turns
programs away. The counts of a question are those of one county, except Park City's bond of 2023, whose voters live in two counties: their counts are added.

Threshold. More than half for every kind of question: bonds (https://le.utah.gov/xcode/Title11/Chapter14/11-14-S201.html), sales taxes for recreation,
arts and parks (counties: https://le.utah.gov/xcode/Title59/Chapter12/59-12-S703.html, cities: 59-12-S1402.html) and for rural health care
(59-12-S802.html). For the additional tax of resort towns the law (59-12-S402.html) asks for the voters' approval and names no higher share. The site
prints no result; it is computed.

Kinds. The files name only the number of many questions. ut_questions_votes.csv says what was asked, and known_from says where that comes from: "ballot"
(the words of the ballot, in the state's file or as printed by the government), "notice" (the government's own notice or pamphlet), "press" (a newspaper,
a broadcaster or a voters' guide). A tax for recreation, arts and parks lasts ten years; a town that had one before asks for a renewal. A vote to repeal a
tax is "other": yes ends the tax. Pleasant Grove's referendum of 2023 asked whether the city council's increase of the property tax should stand: yes is
for the tax.
"""
from __future__ import annotations

import json
import re
import sys

import pandas as pd

from ..geo import load_govs
from ..schema import computed_result
from . import web
from .common import save_extra

DIR = web.DIR / "ut_results"
SITE = "https://electionresults.utah.gov/cdn/results"
FILES = {"2023-Nov-General": "utah", "general11052024": "Utah", "general11042025": "Utah", "General11032026": "Utah"}
YES = re.compile(r"(yes|for)\b", re.I)
NO = re.compile(r"(no|against)\b", re.I)
JUDGE = re.compile(r"retention|retained|justice court", re.I)


def fetch():
    for name, folder in FILES.items():
        web.get(f"{SITE}/{folder}/export-{name}.json", DIR / f"{name}.json")


def questions(name: str) -> pd.DataFrame:
    """Every local question of an election that has one yes and one no, but those about judges."""
    d = json.loads((DIR / f"{name}.json").read_text(encoding="utf-8"))
    rows = []
    for county in d["localResults"]:
        for item in county["ballotItems"] or []:
            votes = {o["name"] or "": o["voteCount"] for o in item["ballotOptions"] or []}
            yes, no = ([n for a, n in votes.items() if rx.match(a)] for rx in (YES, NO))
            statewide = item["type"] == "State" or item["id"].startswith("State-")
            if len(votes) == 2 and len(yes) == len(no) == 1 and not statewide and not JUDGE.search(item["name"]):
                rows.append(dict(file=name, date=d["electionDate"], county=county["name"].removesuffix(" County"), id=item["id"], yes=yes[0], no=no[0]))
    return pd.DataFrame(rows)


def load() -> pd.DataFrame:
    found = pd.concat(map(questions, FILES), ignore_index=True)
    known = pd.read_csv(f"{__file__.removesuffix('.py')}_votes.csv", dtype={"id": str})
    d = found.merge(known, on=["file", "county", "id"], how="outer", indicator="where")
    if (d["where"] != "both").any():
        raise ValueError(f"not in both the state's files and the list of questions:\n{d.loc[d['where'] != 'both', ['file', 'county', 'id', 'where']]}")
    counties = load_govs().query("state == 'UT' and kind == 'county'")
    d["covers"] = d.county.str.upper().map(dict(zip(counties["name"].str.removeprefix("COUNTY OF "), counties["county_fips"])))
    d["id"] = d.county + " " + d.id
    words = ["gov_name", "gov_type", "district_kind", "mechanism", "purpose", "new_or_renewal", "amount", "title"]
    d = d[d.left_out.isna()].groupby(["file", "date", *words], dropna=False, sort=False, as_index=False).agg(
        county=("county", ", ".join), covers=("covers", "|".join), id=("id", ", ".join), yes=("yes", "sum"), no=("no", "sum"))
    d["amount_kind"] = d.mechanism.map({"bond": "principal", "sales_tax": "rate_percent"}).fillna("annual_levy").where(d.amount.notna())
    return d.assign(source="ut_questions", source_ref=d.file + ": " + d.id, state="UT", threshold=50.0, passed=computed_result(d.yes, d.no, 50.0),
                    passed_basis="computed")


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    else:
        save_extra("ut_questions", load(), public=True)
