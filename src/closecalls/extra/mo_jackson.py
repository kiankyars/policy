"""Jackson County, Missouri (Kansas City and its suburbs): local questions of 2009 to 2026.

Votes. Two election boards count this county: the Jackson County board (https://jcebmo.org) and the Kansas City board (https://www.kceb.org), which
counts the part inside Kansas City. mo_jackson_votes.csv holds one line for each local question of the Jackson County board with its counts, the
file, the printed share of yes, and, for the county and for school districts that reach into Kansas City, the counts of the Kansas City board
(kc_yes, kc_no). load() adds the two parts. The schools of Center lie wholly inside Kansas City: their three votes come from its board alone. The counts
come from the official summaries; for August 2018 to August 2020 from the board's results pages.

Whole votes. Left out: Lee's Summit, Oak Grove and their schools, the Lone Jack C-6 schools, the Sni-Valley fire district and the junior college (they
reach into other counties), questions of Kansas City itself (four counties), and votes for which the Kansas City part was not found.

Threshold. Taxes, levies, revenue bonds and charters: more than half. General obligation bonds: four sevenths at the April election and at the August
and November elections of even years, else two thirds (Missouri Constitution, Article VI, section 26,
https://www.sos.mo.gov/CMSImages/Publications/CurrentMissouriConstitution.pdf). The election of 2 June 2020 was the April election, put off. A school
levy above $6 per $100 would need two thirds (Article X, section 11); none here is that high. The boards print no result; it is computed.

Kinds. Taken from the boards' legal notices and sample ballots. Three questions of November 2009 are known only by the names in the Kansas City
board's summary ("COMBAT", "Bond"). 21 votes were labelled from a web search (Grain Valley schools 2012 and 2013, Blue Springs 2014, Raytown 2014
and 2022, Grandview 2017, Buckner 2020, Independence 2016 and 2024). Where no words were found, the question is left out. "New": the words say
additional or increase, or the tax can only be asked for when there is none (use tax, marijuana tax); Buckner's tax, voted on three times, is new
because the news called it an increase. "Renewal": the words say continue, renew, extend, replace or refund. Sales taxes to "impose" with nothing
more said are "unknown".
"""
from __future__ import annotations

import sys

import pandas as pd

from ..schema import computed_result
from . import web
from .common import save_extra

DIR = web.DIR / "mo_jackson"
HERE = __file__.removesuffix(".py")
AMOUNT = {"bond": "principal", "sales_tax": "rate_percent", "property_tax": "rate_mills"}


def fetch():
    for r in pd.read_csv(f"{HERE}_files.csv").itertuples():
        web.get(r.url, web.DIR / r.file)


def needed(date: str, mechanism: str, title: str) -> float:
    """Percent of yes votes that a question needs. A law gave two more days four sevenths: 3 November 2009 for school bonds and 5 August 2003 for repairs
    after storms (section 115.121). We learned this after the results were known, so the rule here is unchanged and the cards name the votes it gets wrong."""
    if mechanism != "bond" or "revenue bonds" in title:
        return 50.0
    year, month = int(date[:4]), int(date[5:7])
    usual = month == 4 or (month in (8, 11) and year % 2 == 0) or date == "2020-06-02"
    return 57.1429 if usual else 66.6667


def load() -> pd.DataFrame:
    d = pd.read_csv(f"{HERE}_votes.csv")
    wrong = (100 * d.yes / (d.yes + d.no) - d.share).abs() > 0.011
    if wrong.any():
        raise ValueError(f"count and printed share do not fit:\n{d.loc[wrong, ['date', 'title', 'yes', 'no', 'share']]}")
    d = d[d.left_out.isna()].copy()
    d["yes"], d["no"] = d.yes + d.kc_yes.fillna(0), d.no + d.kc_no.fillna(0)
    d["threshold"] = [needed(*q) for q in zip(d.date, d.mechanism, d.title)]
    d["amount_kind"] = d.mechanism.map(AMOUNT).where(d.amount.notna())
    return d.assign(source="mo_jackson", source_ref=d.file + (" and " + d.kc_file).fillna("") + ": " + d.gov_name + ", " + d.title, state="MO",
                    county="Jackson", covers="29095", passed=computed_result(d.yes, d.no, d.threshold), passed_basis="computed")


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    else:
        save_extra("mo_jackson", load(), public=True)
