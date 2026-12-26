"""Delaware: every school district referendum with a result sheet at the state's Department of Elections, 1987 to 2026.

Votes. The department keeps one page per kind of school election (https://elections.delaware.gov/school/results.html and /school/referendum.html) with
a link to the official sheet of every referendum of each district. The older sheets of New Castle County's districts are tables with all referendums before
1999, passed or not. A sheet names the question and gives the votes for and against, mostly by polling place. A third of the sheets are scans, and no two are laid
out alike, so all of them were read by eye and typed into de_referendums_votes.csv, one line per question. fetch() gets the sheets again.

What is left out. Where a sheet asks "for bonds" and then, in another section, which of two amounts, only the first is a yes/no question. Appoquinimink put the same
second question once in the form for or against (2003: local money above the state's formula, 3,087 to 1,711); it is left out like the others. The bonds of Christina
of December 1990 stand in the table without counts. Laurel's sheet for 2011 is a copy of Woodbridge's, so Laurel's own vote of that year, if there was one, is missing.
Capital's sheet of 2010 has two sections without a word on what they ask; the first is used. Capital's vote of April 2019 is not on the state's page.

Threshold. More than half of the votes cast, for a tax (14 Del. C. section 1911, https://delcode.delaware.gov/title14/c019/sc01/index.html) and for bonds
(section 2123, https://delcode.delaware.gov/title14/c021/index.html). No turnout rule. A district may ask twice in twelve months, which is why a lost vote is often
followed by a second one within weeks.

Kind. "Additional taxes", "current expense" and "operating expenses" are a tax without an end date, so all of them are new. "Bond issue", "major capital
improvement" and "renovations" are bonds, repaid from a tax of their own that comes with them; the state pays most of the building. Where one question asks for bonds
and for a tax for running costs, the first named counts. Votes that only move a tax from debt to running costs, at the same rate, are "other". Column `note` says
where a sheet does not name the question or the day.

Whole districts. The department runs the vote in the whole district, also where it reaches into a second county (Smyrna, Milford, Woodbridge), so the counts are complete.
"""
from __future__ import annotations

import sys

import pandas as pd

from ..schema import computed_result
from . import web
from .common import save_extra

DIR = web.DIR / "de_referendums"
SITE = "https://elections.delaware.gov/school/"


def votes() -> pd.DataFrame:
    return pd.read_csv(__file__.replace(".py", "_votes.csv"), sep="|", dtype=str, keep_default_na=False)


def fetch() -> None:
    for file in votes()["file"].unique():
        web.get(SITE + file, DIR / file.replace("/", "__").replace("&", "_and_"))


def load() -> pd.DataFrame:
    v = votes()
    yes, no, amount = v["yes"].astype(int), v["no"].astype(int), pd.to_numeric(v["amount"], errors="coerce")
    nth = (v.groupby(["file", "date"]).cumcount() + 1).astype(str)
    return pd.DataFrame({
        "source": "de_referendums", "source_ref": v["file"] + " " + v["date"] + " #" + nth, "state": "DE", "date": v["date"], "gov_name": v["district"] + " School District",
        "gov_type": "school_district", "district_kind": None, "county": None, "title": v["title"], "mechanism": v["kind"], "purpose": "schools",
        "new_or_renewal": v["kind"].map({"other": "unknown"}).fillna("new"), "amount": amount, "amount_kind": amount.notna().map({True: "principal", False: "unknown"}),
        "yes": yes, "no": no, "threshold": 50.0, "passed": computed_result(yes, no, 50.0), "passed_basis": "computed", "covers": "all"})


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    else:
        save_extra("de_referendums", load(), public=True)
