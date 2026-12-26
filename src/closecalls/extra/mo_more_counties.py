"""Jefferson County (south of St. Louis), 1997 to 2023, and Cass County (south of Kansas City), 2018 to 2023, both in Missouri: local questions.

Votes. Jefferson (https://www.jeffcomo.org/389/Election-Results): the county clerk keeps one summary for each election, with the counts and the words of
most questions. Cass (https://www.casscounty.com/2228/Past-Election-Results): the summaries print counts, shares and short names; the words come from the
county's sample ballots, which start in November 2018. mo_more_counties_files.csv holds one line for each election, mo_more_counties_votes.csv one line
for each question with its counts, typed in by hand (many reports are pictures). needed: the majority the summary prints, or a majority set by law that
differs from the rule below. share: percent of yes votes as printed (Cass), checked in load(). left_out: why load() skips the question.
For 7 August 2018 Jefferson's summary prints only names. The words of the use taxes come from a letter of the city of Festus, which prints the ballot, and
from two reports that cover all ten places. Those of the Dunklin school bonds come from a newspaper of the days before the vote; the counts stand in the
state auditor's register of bonds too (https://app.auditor.mo.gov/Repository/Bonds/27186.pdf).

Threshold. Taxes and fees: more than half. General obligation bonds: four sevenths at the April election and at the August and November elections of
even years, else two thirds (Missouri Constitution, Article VI, section 26,
https://www.sos.mo.gov/CMSImages/Publications/CurrentMissouriConstitution.pdf). The April election of 2020 was held on 2 June. Revenue bonds for water
and sewers: more than half in a city, four sevenths in a sewer district (section 250.070 RSMo). A water district's bonds that are paid from the water
bills alone: more than half; the law calls them special obligation bonds (section 247.130 RSMo, https://revisor.mo.gov/main/OneSection.aspx?section=247.130).
A school levy above $6 per $100 would need two thirds (Article X, section 11); none here is that high. Where the summary prints another majority than the
law, the law is used if the result is the same; if not, the question is left out. The result is computed.

Whole votes. Left out: governments that reach into other counties (the archive counts only a part of their votes) and votes about a part of the county.

Kinds. Taken from the words. Where only a name is known, the question is left out, whoever won. "Renewal": the words say continue, replace or refund,
or a levy goes up while the debt levy goes down by as much. A sales tax that cuts the property tax by half of its yield is new. $0.10 per $100 is 1
mill. The general and the capital improvements sales tax and the use tax count as "general". The question whether the sales tax goes on for vehicles
bought elsewhere is "other", as in mo_jackson.
"""
from __future__ import annotations

import sys

import pandas as pd

from ..schema import computed_result
from . import web
from .common import save_extra

HERE = __file__.removesuffix(".py")
AMOUNT = {"bond": "principal", "sales_tax": "rate_percent", "other_tax": "rate_percent", "property_tax": "rate_mills",
          "levy_limit_override": "rate_mills"}
COVERS = {"Jefferson": "29099", "Cass": "29037"}


def fetch():
    for r in pd.read_csv(f"{HERE}_files.csv").itertuples():
        web.get(r.url, web.DIR / r.file)
        if isinstance(r.ballot_url, str):
            web.get(r.ballot_url, web.DIR / r.ballot_file)


def needed(date: str, mechanism: str, title: str) -> float:
    """Percent of yes votes that a question needs. A law gave two more days four sevenths: 3 November 2009 for school bonds and 5 August 2003 for repairs
    after storms (section 115.121). We learned this after the results were known, so the rule here is unchanged and the cards name the votes it gets wrong."""
    if mechanism != "bond" or "revenue bonds" in title or "special obligation" in title:
        return 50.0
    year, month = int(date[:4]), int(date[5:7])
    usual = month == 4 or (month in (8, 11) and year % 2 == 0) or date == "2020-06-02"
    return 57.1429 if usual else 66.6667


def load() -> pd.DataFrame:
    d = pd.read_csv(f"{HERE}_votes.csv")
    d = d[d.left_out.isna()].merge(pd.read_csv(f"{HERE}_files.csv"), on=["county", "date"], validate="many_to_one")
    off = (100 * d.yes / (d.yes + d.no) - d.share).abs() > 0.011
    assert not off.any(), d[off]
    law = pd.Series([needed(*q) for q in zip(d.date, d.mechanism, d.title)], index=d.index)
    d["threshold"] = d.needed.fillna(law)
    d["amount_kind"] = d.mechanism.map(AMOUNT).where(d.amount.notna())
    return d.assign(source="mo_more_counties", source_ref=d.file + ": " + d.gov_name + ", " + d.title, state="MO", covers=d.county.map(COVERS),
                    passed=computed_result(d.yes, d.no, d.threshold), passed_basis="computed")


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    else:
        save_extra("mo_more_counties", load(), public=True)
