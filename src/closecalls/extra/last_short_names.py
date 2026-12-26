"""Three Missouri counties whose reports print only short names (Christian, Cole, St. Francois), 2000 to 2026, and Douglas County, Kansas, 2021 to 2024.

Votes. Christian (https://www.christiancountymo.gov/offices/county-clerk/election-information/), Cole (https://www.colecounty.org/443/Election-Results and
/750/Archived-Election-Results) and St. Francois (https://www.sfcgov.org/county-elections/election-results/) keep one report for each election. Douglas County lists
its elections since 2021 at https://www.dgcoks.gov/county-clerk/voting-and-elections/results-and-archive; the counts stand at www.livevoterturnout.com.
last_short_names_files.csv holds one line for each report (count: "unofficial" where the county shows no later count), last_short_names_votes.csv one line for each question with its counts, typed in by hand (most
reports are pictures). share: percent of yes votes as printed, where it is printed for the whole count; checked in load(). left_out: why load() skips it.

Words. The Missouri reports print no question, only a name. A question is taken if (words = name) the name says that it was a bond, a levy or a tax, or if
a page that is OLDER than the count says so: a local newspaper, a local station or the city itself. last_short_names_words.csv holds these pages with
their day. No page about a result was used for a label. A question whose name says nothing, and for which no older page turned up, is not in the list,
whoever won. The card counts them.

Threshold. Taxes: more than half. General obligation bonds in Missouri: four sevenths at the April election and at the August and November elections of even
years, else two thirds (Missouri Constitution, Article VI, section 26; needed() in mo_more_counties.py). The report on the recount in Nixa (May 2014)
prints the four sevenths itself. Tax levies of fire, road and library districts and of schools (below $6 per $100): more than half. A tax levy of a city
or county can need two thirds, four sevenths or one half (Article X, section 11, and laws for single purposes). Where only the name is known and the
result, or whether it was close, hangs on this, the question is left out, whoever won. Kansas: more than half (K.S.A. 12-187, 10-120). The result is
computed.

Whole votes. Left out: governments that reach into other counties, if the report counts only a part. The two Kansas school votes count the places outside
Douglas County too: the page lists them as "Franklin 348", "Johnson 491" and "Leavenworth 491".

Kinds. From the name or the older page. New or renewal is "unknown" if neither says it. $0.10 per $100 is 1 mill. amount is the rise where the tax rises.
"""
from __future__ import annotations

import sys

import pandas as pd

from ..schema import computed_result
from . import web
from .common import save_extra
from .mo_more_counties import AMOUNT, needed

HERE = __file__.removesuffix(".py")
COVERS = {"Christian": "29043", "Cole": "29051", "St. Francois": "29187", "Douglas": "20045"}
MORE = {"Baldwin City USD 348": "20045|20059", "Eudora USD 491": "20045|20091|20103"}


def fetch():
    for r in pd.read_csv(f"{HERE}_files.csv").itertuples():
        web.get(r.url, web.DIR / r.file)


def load() -> pd.DataFrame:
    d = pd.read_csv(f"{HERE}_votes.csv")
    day = pd.read_csv(f"{HERE}_words.csv").set_index("words").day.str.removeprefix("before ")
    assert d.words.isin(["name", *day.index]).all() and day.index.isin(d.words).all()
    assert (d.words.map(day).fillna(d.date) <= d.date).all()  # no label from a page that is newer than the vote
    d = d[d.left_out.isna()].merge(pd.read_csv(f"{HERE}_files.csv"), on=["county", "date"], validate="many_to_one")
    off = (100 * d.yes / (d.yes + d.no) - d.share).abs() > 0.011
    assert not off.any(), d[off]
    kansas = d.county.eq("Douglas")
    law = pd.Series([needed(*q) for q in zip(d.date, d.mechanism, d.title)], index=d.index).mask(kansas, 50.0)
    d["threshold"] = d.needed.fillna(law)
    d["amount_kind"] = d.mechanism.map(AMOUNT).where(d.amount.notna())
    return d.assign(source="last_short_names", source_ref=d.file + ": " + d.gov_name + ", " + d.title + d["count"].map({"unofficial": " (unofficial count)"}).fillna(""),
                    state=kansas.map({True: "KS", False: "MO"}),
                    covers=d.gov_name.map(MORE).fillna(d.county.map(COVERS)), passed=computed_result(d.yes, d.no, d.threshold), passed_basis="computed")


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    else:
        save_extra("last_short_names", load(), public=True)
