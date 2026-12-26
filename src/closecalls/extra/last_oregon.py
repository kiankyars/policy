"""Coos, Deschutes, Hood River, Jackson, Polk, Umatilla and Union Counties, Oregon: local measures of 1997 to 2026.

Votes. The reports of the seven county clerks, on the counties' own sites:
    Coos        November 2016 to November 2026  https://www.co.coos.or.us/election-year-2026 (one page for each year)
    Deschutes   May 2012 to November 2026       https://webapps.deschutes.org/Elections/Home/List
    Hood River  November 2000 to November 2026  https://www.hoodrivercounty.gov/past-elections
    Jackson     November 2004 to November 2025  https://webarchive.jacksoncountyor.gov/tabid/41/Default.aspx
    Polk        March 1997 to November 2026     https://apps2.co.polk.or.us/Elections/Search/DocumentSearch?docid=2&folder=2
    Umatilla    March 2000 to November 2025     https://www.umatillacounty.gov/departments/elections/election-results/previous-election-results
    Union       May 2012 to November 2024       https://unioncountyor.gov/county-clerk/elections/2024-elections/ (one page for each year)
last_oregon_files.csv has the address of every file. last_oregon_votes.csv holds one line for each local measure in the reports, also those that are left
out (left_out says why). number is the county's number of the measure, or a letter where the report prints none. Counts from scans were typed in by eye;
where a report holds text, most were read by a program. share is the share of yes and total the sum of yes and no that the report prints: table() stops if
they do not fit. yes_2 and no_2 are the voters of a second county. Where a report itself gives the sum over several counties, yes and no are that sum, and
covers names the counties.

Official or not. Deschutes heads all its pages of results "Unofficial", also those last updated weeks after the vote. The official canvass is open for six
days: all 24 counts are the same there, and those days point to the canvass. For the other days source_ref says "headed unofficial". It says "early count"
where the only report was printed in the night of the vote or on the day after.

Words. words_from says where the words of a measure stand: in the report of the result, the voters' pamphlet, a notice, a sample ballot, the county's list
of measures, the list of all measures of the day by the League of Oregon Cities (fetched for or_cities; its terms do not let us pass its pages on, so those
titles are in our own short words), or a newspaper story printed before the vote (eight measures of Hood River). Nothing comes from a story about the
result. A measure whose words were not found is left out, whoever won. Also left out: advisory votes, votes of a small area only, places that reach into a
county whose votes the report does not have, and votes that or_cities has.

Majority. More than half of yes and no (Oregon Constitution, Article II section 1, Article IV section 1). From 5 December 1996 to 3 December 2008 a new
property tax, or a bond paid from it, also needed half of the registered voters to take part, except at the general election of an even year. Since then
this holds only outside May and November (Article XI, sections 11(8) and 11k, https://www.oregonlegislature.gov/bills_laws/Pages/OrConst.aspx).
turnout_rule says "met", "below half" or "not known"; turnout is the share of the place's registered voters who took part. Where it was below half, or is
not known, the vote says nothing about the majority: the title says so, the kind becomes "other" and the result stays empty, for winners and losers alike.
This is the rule of or_counties. The same is done with five fee votes of North Bend ("of all voters"): the notice of measure 6-221 says that the city's
charter asked for the yes of a majority of all registered voters for higher fees from May 2020 until May 2025. The reports print no result; it is computed.

Kinds. As in or_counties. A vote that lets a government borrow is a bond, whatever pays it back. A new district with a tax rate in its words is a property
tax. A fee that every household pays is another tax; one that only users pay is "other". A levy is a renewal where the words say that it renews,
continues or replaces an earlier one, also at a higher rate, or where an earlier levy of the same place for the same purpose, of known length, ends just
before it. It is new where the words say so, on top of a running levy, or after a gap. Else it is "unknown". amount holds the dollars a year or in all,
or the rate, as amount_kind says.
"""
from __future__ import annotations

import sys

import pandas as pd

from ..schema import computed_result
from . import web
from .common import save_extra

SOURCE = "last_oregon"
DIR = web.DIR / SOURCE
HERE = __file__.removesuffix(".py")
FIPS = {"Coos": "41011", "Deschutes": "41017", "Hood River": "41027", "Jackson": "41029", "Polk": "41053", "Umatilla": "41059", "Union": "41061"}
UNSURE = {"below half": " [turnout below half: fails by law]", "not known": " [turnout not known]",
          "of all voters": " [needed a majority of all registered voters]"}


def fetch():
    for r in pd.read_csv(f"{HERE}_files.csv").itertuples():
        web.get(r.url, DIR / r.file)


def table() -> pd.DataFrame:
    """Every measure read, also those left out. Stops where a count does not give the printed share or the printed sum."""
    d = pd.read_csv(f"{HERE}_votes.csv", dtype={"number": str, "covers": str})
    n = d["yes"] + d["no"]
    wrong = (100 * d["yes"] / n - d["share"]).abs().gt(0.011) | (d["total"].notna() & d["total"].ne(n))
    if wrong.any():
        raise ValueError(f"count and printed share or sum do not fit:\n{d.loc[wrong, ['date', 'number', 'yes', 'no', 'total', 'share']]}")
    low = d["turnout"].notna() & (d["turnout"].ge(50) != d["turnout_rule"].eq("met"))
    if low.any() or d.duplicated(["county", "date", "number"]).any():
        raise ValueError(f"turnout and rule do not fit, or a measure is there twice:\n{d.loc[low, ['date', 'number', 'turnout_rule', 'turnout']]}")
    return d


def load() -> pd.DataFrame:
    d = table()
    d = d[d["left_out"].isna()].copy()
    d["yes"], d["no"] = d["yes"] + d["yes_2"].fillna(0), d["no"] + d["no_2"].fillna(0)
    d["title"] += d["turnout_rule"].map(UNSURE).fillna("")
    unsure = d["turnout_rule"].isin(UNSURE)
    d["mechanism"] = d["mechanism"].mask(unsure, "other")
    d["threshold"] = 50.0
    d["passed"] = computed_result(d["yes"], d["no"], d["threshold"]).astype("boolean").mask(unsure)
    d["covers"] = d["covers"].fillna(d["county"].map(FIPS))
    note = d["note"].fillna("")
    mark = note.str.contains("unofficial").map({True: " (headed unofficial)", False: ""}) + note.str.contains("early count|evening of the vote").map({True: " (early count)", False: ""})
    return d.assign(source=SOURCE, source_ref=d["file"] + mark + ": measure " + d["number"], state="OR", passed_basis="computed")


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    else:
        save_extra(SOURCE, load(), public=True)
