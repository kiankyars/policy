"""Michigan: school bond elections, 1996 to now, from the state Treasury.

Source: "School Elections for State Qualified Bonds 1996-Present", the Department of Treasury's public search page.
One query returns every record: county, district, election day, proposition number, result, yes and no votes, the
amount to be borrowed and the ballot wording.
  https://treas-secure.state.mi.us/apps/findschoolbondelectinfo.asp
Law: a district needs "the majority of the school electors voting on the question" (Revised School Code,
MCL 380.1351(2), https://www.legislature.mi.gov/Laws/MCL?objectName=mcl-380-1351), so the threshold is 50% throughout.
Test: all 2,257 records with votes carry an official Passed or Failed, and every one agrees with more than half.
Known limits: only bonds a district asked the state to back ("qualified") are listed, which is most but not all school
bond votes, and no other kind of levy. Eight defeats from 1997-2002 have no counts, and five records have no result yet.
"""
from __future__ import annotations

import re
import subprocess

import pandas as pd
from bs4 import BeautifulSoup

from ..geo import RAW
from .common import save

DIR = RAW / "mi_treasury"
URL = ("https://treas-secure.state.mi.us/apps/findschoolbondelectinfo.asp"
       "?countyname=All&SelectYear=AllYears&electionresult=All&sortorder=ByCountyName&Submit1=Go")
# The site cuts county names at 18 letters.
COUNTY = {"GRAND TRAVERSE COU": "GRAND TRAVERSE", "SAINT JOSEPH COUNT": "SAINT JOSEPH", "PRESQUE ISLE COUNT": "PRESQUE ISLE",
          "LIVINGSTON CO": "LIVINGSTON", "MONTMORENCY CO.": "MONTMORENCY"}


def fetch() -> None:
    if (DIR / "all_years.html").exists():
        return
    DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run(["curl", "-fsS", "-m", "120", "-A", "natural-experiments-research/0.1", "-o", str(DIR / "all_years.html"),
                    URL], check=True)


def _records() -> pd.DataFrame:
    """Each election is a row of eight cells followed by a one-cell row with the ballot wording."""
    html = (DIR / "all_years.html").read_text(encoding="cp1252", errors="replace")
    rows = [[c.get_text(" ", strip=True) for c in r.find_all(["td", "th"])]
            for r in BeautifulSoup(html, "lxml").find("table").find_all("tr")]
    out = []
    for i, r in enumerate(rows):
        if len(r) == 8 and re.fullmatch(r"\d\d?/\d\d?/\d{4}", r[2]):
            wording = rows[i + 1][0] if i + 1 < len(rows) and len(rows[i + 1]) == 1 else ""
            out.append(r + ["" if wording.lower() == "null" else wording])
    return pd.DataFrame(out, columns=["county", "district", "date", "prop", "architect", "result", "votes", "amount", "wording"])


def load() -> pd.DataFrame:
    d = _records()
    votes = d["votes"].str.replace(",", "").str.extract(r"^(\d+)\s*/\s*(\d+)$").apply(pd.to_numeric)
    county = d["county"].replace(COUNTY).str.removesuffix(" COUNTY").str.title()
    return pd.DataFrame({
        "source": "mi_treasury",
        # The site has no record numbers; these four fields together identify a record.
        "source_ref": d["county"] + " | " + d["district"] + " | " + d["date"] + " | prop " + d["prop"],
        "state": "MI", "date": pd.to_datetime(d["date"], format="%m/%d/%Y"),
        # "Bloomingdale Public School District No. 16": the number is not part of the name in the federal school list.
        "gov_name": d["district"].str.replace(r"(School District) No\. \d+$", r"\1", regex=True),
        "gov_type": "school_district", "county": county,
        "title": ("School bond proposal " + d["prop"] + ", " + d["amount"] + ": " + d["wording"]).str.rstrip(": "),
        "mechanism": "bond", "purpose": "schools", "new_or_renewal": "new",
        "amount": pd.to_numeric(d["amount"].str.replace(r"[$,]", "", regex=True), errors="coerce"),
        "amount_kind": "principal", "yes": votes[0], "no": votes[1], "threshold": 50.0,
        "passed": d["result"].map({"Passed": True, "Failed": False}), "passed_basis": "official",
    })


if __name__ == "__main__":
    save("mi_treasury", load(), public=True)
