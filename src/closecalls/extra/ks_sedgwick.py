"""Sedgwick County, Kansas (Wichita): local questions of 2000 to 2026.

Votes. The county's election office keeps a page for each election since 2000, https://www.sedgwickcounty.org/elections/election-results/. Until 2019
the counts stand in the page itself; since then the page links to the official summary. A summary with a recount replaces the first count (casino vote
of August 2007). Each page lists every contest of the day.

Whole votes. Many school districts and two cities reach into other counties, and these pages show only the votes cast in Sedgwick County. Such votes are
left out, but for the Renwick schools in April 2019: there the page also gives the certificate of Reno County (15 yes, 49 no), and the two are added.

Threshold. More than half. Sales taxes: "a majority of the electors of the city voting thereon" (K.S.A. 12-187, as a web search quotes it from
https://www.kslegislature.gov/li_2022/b2021_22/measures/documents/sb21_enrolled.pdf). The pages of the law on school bonds turn programs away. The state's yearly list of school bond elections marks the
bonds of Wichita (2008, 51.1% yes) and Maize (2015, 53.2%) as passed, which fits more than half. The county prints no result; it is computed.

Kinds. The county's own title says what most questions were. Where it does not, the question is left out, unless the county's notice of the election
gives the words. ks_sedgwick_votes.csv holds the reading. Two more are in, because something that does not depend on who won tells what was asked.
"Haysville Question" (April 2014) was a sales tax of 1%, by a news agency's report of the next day
(https://m.washingtontimes.com/news/2014/apr/2/haysville-residents-approve-1-cent-sales-tax/). And a school district's vote on running a historical
museum (Derby, April 2001) is by law a vote on a tax of at most one mill (K.S.A. 12-1684, https://kslegislature.gov/li/s/statute/012_000_0000_chapter/
012_016_0000_article/012_016_0084_section/012_016_0084_k.pdf). A local option budget (LOB) lets a school board raise more property tax than the state's
basic amount: levy_limit_override. Township questions on paying for a building from money at hand are "other".

New or renewed. A sales tax that takes the place of one that runs out, at the same rate, is a renewal. Haysville's 1% ran from July 2014 to June 2024
(https://www.haysvilleks.gov/sales-tax), so the votes of 2023 and 2024 are renewals. Derby's half cent ran from 2003 to 2009, then to 2014, then to 2024
(the city's own page, https://www.derbyks.gov/611/History, as quoted by a web search): 2007 and 2013 are renewals, and 2023 is new, for it asked for twice the
rate. The other sales taxes are new: the county's pages show no earlier one that passed in the same city, and the state's list of local tax rates
(Publication 1700, January 2027, https://www.ksrevenue.gov/salesratechanges.html) shows none today or one that began after the vote. Valley Center has
had 1% since 2021; its notice of 2026 asks for 1% for police and fire and names no tax that ends. The state's list also shows that the "tax questions" of
Garden Plain (2021) and Kechi (2023) were sales taxes.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys

import pandas as pd

from ..schema import computed_result
from . import web
from .common import save_extra

DIR = web.DIR / "ks_sedgwick"
HERE = __file__.removesuffix(".py")
COUNTY = "20173"
NOT_LOCAL = re.compile(r"court|judge|justice|retain|appeals|amendment|recall|dist ct|\bcoa\b", re.I)
HEADING = re.compile(r"(\(with \d.*|total\b.*|vote for.*|election early.*|day person.*|vote %.*|)$", re.I)


def fetch():
    for r in pd.read_csv(f"{HERE}_files.csv").itertuples():
        web.get(r.url, DIR / ("pages" if r.file.endswith(".html") else "") / r.file)


def page(path) -> list[tuple]:
    """The questions of a page of 2000 to 2019: name, yes, no."""
    text = path.read_text(encoding="utf-8", errors="replace")
    races, _ = json.JSONDecoder().raw_decode(text, text.index("const Results = ") + len("const Results = "))
    out = []
    for race in races["Races"]:
        votes = {re.sub(r"\W.*", "", c["Name"].strip().upper()): c["Tally"] for c in race["Candidates"]}
        if {"YES", "NO"} <= set(votes):
            out.append((race["Name"], votes["YES"], votes["NO"]))
    return out


def summary(path) -> list[tuple]:
    """The questions of an official summary (PDF): the last line of words above "Yes", then the first number behind yes and no."""
    text = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, check=True).stdout
    lines = [" ".join(s.split()) for s in text.replace("\f", "\n").split("\n")]
    number = [re.match(r"(yes|no)\b[ .]*([\d,]+)", s, re.I) for s in lines]
    out = []
    for i, m in enumerate(number):
        if m and m[1].lower() == "yes":
            no = next(n for n in number[i + 1:i + 5] if n)
            title = next(s for s in reversed(lines[:i]) if not HEADING.match(s))
            out.append((title, *(int(n[2].replace(",", "")) for n in (m, no))))
    return out


def load() -> pd.DataFrame:
    rows = []
    for f in pd.read_csv(f"{HERE}_files.csv").itertuples():
        read, folder = (page, "pages") if f.file.endswith(".html") else (summary, "")
        rows += [(f.date, f.file, " ".join(title.split()), yes, no) for title, yes, no in read(DIR / folder / f.file) if not NOT_LOCAL.search(title)]
    found = pd.DataFrame(rows, columns=["date", "file", "title", "yes", "no"]).sort_values("file", key=lambda s: s.str.contains("recount"), kind="stable")
    found = found.drop_duplicates(["date", "title"], keep="last")
    d = found.merge(pd.read_csv(f"{HERE}_votes.csv"), on=["date", "title"], how="outer", indicator="where")
    if (d["where"] != "both").any():
        raise ValueError(f"not in both the county's files and the list of questions:\n{d.loc[d['where'] != 'both', ['date', 'title', 'yes', 'where']]}")
    d = d[d.left_out.isna()].copy()
    d["yes"], d["no"] = d.yes + d.more_yes.fillna(0), d.no + d.more_no.fillna(0)
    d["covers"] = "all"
    d["amount_kind"] = d.mechanism.map({"bond": "principal", "sales_tax": "rate_percent", "property_tax": "rate_mills"}).where(d.amount.notna())
    return d.assign(source="ks_sedgwick", source_ref=d.file + ": " + d.title, state="KS", county="Sedgwick", threshold=50.0,
                    passed=computed_result(d.yes, d.no, 50.0), passed_basis="computed")


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    else:
        save_extra("ks_sedgwick", load(), public=True)
