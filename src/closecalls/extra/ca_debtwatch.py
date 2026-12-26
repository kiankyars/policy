"""California: local taxes and bonds of November 1990 and November 1994, and later ones that the study's archive lacks.

Source: DebtWatch, "Elections", of the California Debt and Investment Advisory Commission in the State Treasurer's office, which
collects the results of every local tax and bond measure from the counties. https://debtwatch.treasurer.ca.gov/ (tab Data
Portal, set "Elections"). The page fills its table from an open address, which also gives the whole set as one file.
Records of a state agency; nothing on the site forbids passing them on.

What is taken. The file has 7,149 measures, 1986 to June 2026. The study's list (ca_ceda) begins on 28 February 1995.
- 1986 and 1988: whole percentages only, too coarse for close votes. Left out (160 local measures).
- 1990 and 1994 (the November elections; the file has no other vote from 1987 to 1995): percentages with one decimal. Taken.
- 1996 to 2025: only measures that ca_ceda lacks, nearly all of them of special districts (fire, water, hospital), which
  that archive leaves out by design. We compared place, day, letter and share. Where the file names the wrong place (Willits for
  Willows, Turlock for Tustin and some 25 more) or the wrong day, the measure is in ca_ceda and is not taken again.
  The same goes for 12 measures whose share differs by up to 3 points, or that count one county's part only.
- 2026: all, since ca_ceda ends in 2025.

Counts. The file gives the shares of yes and no, not the votes. One decimal up to about 2010, two decimals later, so a share
is right to 0.05 points.

Threshold: printed with every measure.
  50       "Majority": general taxes, and special taxes put on the ballot by citizens (since 2017).
  66.6667  "Two-thirds": special and parcel taxes, general obligation bonds.
  55       "55%": school and college bonds under Proposition 39, passed on 7 November 2000.
The laws are named in votes/ca_ceda.py. State Treasurer, Debt Issuance Primer: https://www.treasurer.ca.gov/cdiac/debtpubs/primer.pdf

Result: the "Pass" or "Fail" of the file (passed_basis "official"). Three small districts are marked "Pass" below two thirds; the
checks throw them out.

Labels: ca_debtwatch_labels.csv has one line for every measure of 1990 and 1994 and every later one that ca_ceda seemed to lack,
found by date, agency, letter, share of yes and words: the government as it should be called, the kind of measure and its purpose, or
why it is left out. The words are short ("Parcel Tax: $19 per parcel"), so new or renewal is often not known. A tax is a renewal
where the words say so, or where an earlier tax of the same place for the same purpose, of known length, ends just before it. Many measures
listed under a county are votes of a small zone of it; they carry the zone's name and are special districts.
Five county-wide "hotel taxes" of a half per cent in 1990 can only have been sales taxes and are labelled so.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd

from . import web
from .common import save_extra

SOURCE = "ca_debtwatch"
HERE = Path(__file__).parent
FILE = web.DIR / SOURCE / "elections.csv"
URL = "https://debtwatch.treasurer.ca.gov/api/dataset/elections/search?format=csv"
ASK = ('{"searchTerm":"","sorting":{"columnId":"ElectionDate","ascending":false},'
       '"pagination":{"pageNumber":1,"pageSize":10000},"filters":{}}')
NEED = {"Majority": 50.0, "55%": 55.0, "Two-thirds": 66.6667}
KEY = ["date", "agency", "letter", "yes", "words"]
# Shares that another record corrects. Two lines have yes and no the wrong way round: the reports of californiacityfinance.com have 46.1% yes for
# the first and 44.6% (an early count) for the second; both needed two thirds and failed. Red Bluff's 62.51% was not the last count: the county's
# certified statement has 1,706 to 1,122 (https://www.tehama.gov/wp-content/uploads/2026/07/SOV-Tehama-County-06-02-2026.pdf).
SHARES = {("2018-11-06", "Julian Cuyamaca Fire Protection District"): 46.14, ("2024-11-05", "Broadmoor Police Protection District"): 42.59,
          ("2026-06-02", "Red Bluff"): 60.33}
# One line carries the words of another measure of that day (Mesa Park, Measure L). What Fairfax asked is in the town attorney's analysis,
# https://storage.googleapis.com/proudcity/fairfaxca/2026/03/c4d9c021-fairfax-town-attorneys-impartial-analysis-transactions-and-use-tax-tut-measure-june-2-2026-election.pdf
WORDS = {("2026-06-02", "Fairfax, Town of"): "Sales tax: 1% general sales tax from April 2027, when the present tax of 0.75% expires"}
_DISTRICT = re.compile(r"District|Authority|Commission|Zone|\bCSA\b|\bCFD\b|Agency|Service Area|Library|\bFire\b|Park Circle|Distirct|\bSA No|Rail Transit|"
                       r"Swimming|Occupancy Tax Area|Slope|County \(CSA|Pollock Pines|Zoo|Whittier Schools", re.I)
_KINDS = [("fire", r"\bfire|paramedic|ambulance|emergency response"), ("library", r"librar"), ("park", r"recreation|\bpark|open space|pool|zoo"),
          ("hospital", r"hospital|health|medical|life support"), ("water_sewer", r"water|sanita|flood|drainage"), ("road", r"road|transport|transit")]


def fetch() -> None:
    web.get(URL, FILE, "-X", "PUT", "-H", "Content-Type: application/json", "-d", ASK, seconds=110)


def rows() -> pd.DataFrame:
    """The whole file but for the state's own measures."""
    d = pd.read_csv(FILE, dtype=str, keep_default_na=False)
    d.columns = ["date", "name", "county", "occasion", "letter", "kind", "words", "yes", "no", "need", "result", "purpose"]
    d["row"] = d.index + 2
    d["date"] = pd.to_datetime(d["date"])
    return d[~d["county"].str.contains("State of California")].copy()


def place(name: str, county: str) -> tuple[str, str, str]:
    """(name, kind of government, kind of special district), as far as the agency's name tells."""
    s = re.sub(r"\s+", " ", name.replace("Distirct", "District")).strip()
    s = re.sub(r"^(.*), (City|Town) of$", r"\1", s)
    s = re.sub(r"^(City|Town) of ", "", s)
    if re.match(r"San Francisco City & County", s):
        return "San Francisco", "municipality", ""
    if re.search(r"Community College|Junior College", s) and not re.search("Improvement District|SFID", s):
        return s, "special_district", "community_college"
    if re.search(r"School District$|Office of Education", s) and "Improvement" not in s and "CFD" not in s:
        return s, "school_district", ""
    if re.fullmatch(r"[\w. ]+ County", s):
        return s, "county", ""
    if _DISTRICT.search(s):
        return s, "special_district", next((k for k, rx in _KINDS if re.search(rx, s, re.I)), "other")
    return s, "municipality", ""


def load() -> pd.DataFrame:
    labels = pd.read_csv(HERE / "ca_debtwatch_labels.csv", dtype=str, keep_default_na=False)
    d = rows().rename(columns={"name": "agency", "purpose": "printed"})
    d["date"] = d["date"].dt.strftime("%Y-%m-%d")
    d = d.drop_duplicates(KEY)      # a few lines stand in the file twice
    d = labels.merge(d, on=KEY, how="left", validate="one_to_one")
    if d["need"].isna().any():
        raise ValueError(f"labels without a measure: {d.loc[d['need'].isna(), KEY].head().to_string()}")
    d = d[d["leave_out"].eq("")].copy()
    d["source_ref"] = [f"{day} {name}, {('Measure ' + letter) if letter else 'no letter'}" for day, name, letter in zip(d["date"], d["agency"], d["letter"])]
    d["date"] = d["date_is"].where(d["date_is"].ne(""), d["date"])
    d["words"] = [WORDS.get((day, name), words) for day, name, words in zip(d["date"], d["agency"], d["words"])]
    bond = d["kind"].eq("General Obligation Bond")
    d["title"] = d["words"].where(~bond, "General obligation bond " + d["words"]) + " (" + d["printed"] + ")"
    d["yes_share"] = [SHARES.get((day, name), float(yes)) for day, name, yes in zip(d["date"], d["agency"], d["yes"])]
    d["threshold"] = d["need"].map(NEED)
    d["passed"] = d["result"].map({"Pass": True, "Fail": False})
    d["amount"], d["amount_kind"] = pd.to_numeric(d["amount"]), d["amount_kind"].replace("", None)
    return d.assign(source=SOURCE, state="CA", passed_basis="official", covers="all").drop(columns=["yes", "no", "row"])


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    else:
        save_extra(SOURCE, load(), public=True, percent_only=0.0501)
