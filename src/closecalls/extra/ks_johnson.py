"""Johnson County, Kansas (suburbs of Kansas City): local questions of 1998 to 2026.

Votes. The county's election office keeps every election since 1998, https://www.jocoelection.org/events-elections: the official results, and for most
questions a page with the words of the ballot. Most files are pictures of old web pages. So ks_johnson_votes.csv holds the counts as read from the
pictures, one line for each question, with the file and the printed share of yes; load() checks that count and share fit.

Whole votes. All cities but Spring Hill lie wholly in the county, and so do the De Soto, Olathe and Shawnee Mission schools and 99.95% of the Blue
Valley schools. The schools of Spring Hill and Gardner Edgerton reach into Miami County. Their votes by mail were run by Johnson County for the whole
district and are used; votes of Spring Hill at the polls show Johnson County's part only and are left out.

Threshold. More than half. Sales taxes: "a majority of the electors of the city voting thereon" (K.S.A. 12-187, as a web search quotes it from
https://www.kslegislature.gov/li_2022/b2021_22/measures/documents/sb21_enrolled.pdf). The pages of the law on school bonds turn programs away; the state's yearly list of school bond elections marks
bonds with 51.1% and 53.2% yes as passed. The county prints no result; it is computed.

Kinds. Taken from the words of the ballot. Where the county has no words, the question is left out. Lists of what passed are not used to fill such
gaps, for they never show what lost. The one exception: seven school bonds of 2008 to 2021 whose kind and amount come from the state's list of passed
bonds (https://www.ksde.gov); no school question that lost since 2008 lacks its words. Close questions were treated alike, whatever side won: for each of
the five within five points of the line that have no words at the county, a web search looked for them. Four were found, in the search results; the pages
were not downloaded: the bonds of the De Soto schools of November 2006 (a trade paper's list of bonds that passed and that failed, https://www.asumag.com/
news/article/20839172/november-2006-school-bond-referendum-results), the county's sales tax of August 2008 (https://www.kcur.org/government/2008-07-28/
johnson-county-votes-in-august-on-sales-tax), Roeland Park's sales tax of November 2012 (https://johnsoncountypost.com/2013/08/13/
roeland-park-to-put-sales-tax-hike-up-for-vote-again-this-year-20390/) and the park bonds of the city of De Soto of March 2020 (https://www.desotoks.us/251/
Bond-Referendum). Fairway's question of November 2006 stays out. A sales tax is "new" when the words say additional, new or
increase, or when the county's other questions show that there was no such tax. It is a "renewal" when it starts as another one ends. Otherwise it is
"unknown". A local option budget lets a school board raise more property tax: levy_limit_override.
"""
from __future__ import annotations

import sys

import pandas as pd

from ..schema import computed_result
from . import web
from .common import save_extra

DIR = web.DIR / "ks_johnson"
HERE = __file__.removesuffix(".py")
AMOUNT = {"bond": "principal", "sales_tax": "rate_percent", "property_tax": "rate_mills", "levy_limit_override": "rate_mills"}


def fetch():
    for r in pd.read_csv(f"{HERE}_files.csv").itertuples():
        web.get(r.url, DIR / ("pages" if r.file.endswith(".html") else "") / r.file)


def load() -> pd.DataFrame:
    d = pd.read_csv(f"{HERE}_votes.csv")
    off = (100 * d.yes / (d.yes + d.no) - d.share).abs()
    wrong = off > (d.date < "2001-10").map({True: 0.1, False: 0.011})  # until spring 2001 one decimal, cut off; then two decimals
    if wrong.any():
        raise ValueError(f"count and printed share do not fit:\n{d.loc[wrong, ['date', 'title', 'yes', 'no', 'share']]}")
    d = d[d.left_out.isna()].copy()
    d["covers"] = "all"
    d["amount_kind"] = d.mechanism.map(AMOUNT).where(d.amount.notna())
    return d.assign(source="ks_johnson", source_ref=d.file + ": " + d.gov_name + ", " + d.title, state="KS", county="Johnson", threshold=50.0,
                    passed=computed_result(d.yes, d.no, 50.0), passed_basis="computed")


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    else:
        save_extra("ks_johnson", load(), public=True)
