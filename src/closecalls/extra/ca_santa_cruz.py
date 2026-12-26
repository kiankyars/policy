"""California: every local measure in Santa Cruz County, June 1980 to June 2022, from the county's public library.

Source: Santa Cruz Public Libraries, "Ballot Measures", https://www.santacruzpl.org/ballot_measures/. The library keeps a page for each election
day with the words of every local measure, "Approved" or "Failed", and the votes for yes and no. 342 measures on 76 days.

What is new. The study's California list (ca_ceda) begins on 28 February 1995: 120 votes here are older. The later ones are nearly all in ca_ceda
too and serve as a second record of it.

Whose votes. The counts are those of Santa Cruz County. Districts that reach into Monterey, San Benito, Santa Clara or San Mateo counties
are left out: the labels do it for special districts, the checks for school districts. The checks do not know the Scotts Valley elementary
district, which closed in 1995 (WHOLE). The unified district that took its place lies wholly in the county, so the elementary district did too.

Threshold. The page prints "2/3 majority required" or "55% majority required"; without a note it is more than half. The note is missing for nine
special taxes and bonds. The label file (column need_is) gives them the line that the law sets: two thirds for special taxes and bonds (California
Constitution, article XIII A section 4, article XVI section 18, article XIII C section 2), 55% for school bonds under Proposition 39 of
November 2000 (article XIII A section 1). With that line every printed result fits its votes. Laws and links: votes/ca_ceda.py.

Labels. ca_santa_cruz_labels.csv holds place, kind, purpose, new or renewal and amount of every measure, or why it is left out. They were
set by rules on the words and then read one by one for every tax and bond.

Dates. Three pages carry a day that was no election day (SLIPS); the true day comes from the calendar and from ca_ceda.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup

from . import web
from .common import save_extra

SOURCE = "ca_santa_cruz"
HERE = Path(__file__).parent
RAW = web.DIR / SOURCE
SITE = "https://www.santacruzpl.org/ballot_measures/"
COUNTY = "06087"
WHOLE = "Scotts Valley Union Elementary School District"
SLIPS = {"1997-06-02": "1997-06-03", "2004-03-04": "2004-03-02", "2014-11-08": "2014-11-04"}      # days of the page that were no election days
DECADES = ["1980s", "1990s", "2000s", "2010s", "2020s"]


def elections() -> list[str]:
    """The names of the election pages, such as 1990nov06."""
    pages = (BeautifulSoup((RAW / f"{d}.html").read_text(encoding="utf-8"), "lxml") for d in DECADES)
    return sorted({m[1] for p in pages for a in p.find_all("a", href=True) if (m := re.search(r"\.\./(\d{4}[a-z]{3}\d\d)/", a["href"]))})


def _plain(html: str) -> str:
    return " ".join(BeautifulSoup(html, "lxml").get_text(" ").split())


def read(election: str) -> list[dict]:
    """One row per measure of an election page: letter, whose measure, subject, words, result as printed, votes."""
    day = pd.to_datetime(election, format="%Y%b%d").strftime("%Y-%m-%d")
    page = (RAW / f"{election}.html").read_text(encoding="utf-8").replace("&nbsp;", " ")
    out = []
    for letter, part in re.findall(r"<h3><font[^>]*>Measure ([^<]*)</font></h3>(.*?)(?=<div id=|<div class=|$)", page, re.S):
        end = re.search(r"<strong>\s*(Approved|Failed|No result)\.\s*</strong>(.*?)Votes yes:\s*(\d+).*?Votes no:\s*(\d+)(.*)", part, re.S)
        name, words = re.match(r"\s*<strong>(.*?)</strong>(.*?)<br", part, re.S).groups()
        body, _, subject = (_plain(x) for x in re.split(r"(<br ?/>)", name, maxsplit=1))
        out.append(dict(date=day, letter=letter.strip(), body=body, subject=subject, words=_plain(part.split("</strong>", 1)[1].split("[Full text")[0]),
                        result=end[1], need=66.6667 if "2/3 majority" in end[2] else 55.0 if "55% majority" in end[2] else 50.0, yes=int(end[3]), no=int(end[4]), note=_plain(end[5])))
    return out


def fetch() -> None:
    for d in DECADES:
        web.get(SITE + d + "/", RAW / f"{d}.html")
    for e in elections():
        web.get(SITE + e, RAW / f"{e}.html")


def load() -> pd.DataFrame:
    labels = pd.read_csv(HERE / "ca_santa_cruz_labels.csv", dtype=str, keep_default_na=False)
    d = pd.DataFrame([row for e in elections() for row in read(e)]).merge(labels, on=["date", "letter"], how="outer", validate="one_to_one", indicator=True)
    if d["_merge"].ne("both").any():
        raise ValueError(f"page and labels do not hold the same measures: {d.loc[d['_merge'].ne('both'), ['date', 'letter']].head().to_string()}")
    d = d[d["leave_out"].eq("")].copy()
    d["source_ref"] = [f"{SITE}{pd.Timestamp(day):%Y%b%d}".lower() + f"#{letter}" for day, letter in zip(d["date"], d["letter"])]
    d["date"] = d["date"].replace(SLIPS)
    d["title"] = (d["subject"].str.rstrip(" .") + ". " + d["words"]).str.slice(0, 600)
    d["threshold"] = pd.to_numeric(d["need_is"]).fillna(d["need"])
    d["amount"], d["amount_kind"] = pd.to_numeric(d["amount"]), d["amount_kind"].replace("", None)
    return d.assign(source=SOURCE, state="CA", county="Santa Cruz", covers=d["gov_name"].eq(WHOLE).map({True: "all", False: COUNTY}), passed=d["result"].eq("Approved"), passed_basis="official")


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    else:
        save_extra(SOURCE, load(), public=True)
