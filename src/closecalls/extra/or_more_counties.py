"""Clatsop, Tillamook and Lincoln Counties, Oregon (the coast): local measures of 1997 to 2023.

Votes. The election archives of the three county clerks: Clatsop (https://www.clatsopcounty.gov/1047/Election-Archives-Data, reports as files; 1997 to
2023 read here), Tillamook (https://www.tillamookcounty.gov/1020/Election-History, one page for each year; 2008 to 2023) and Lincoln
(https://www.co.lincoln.or.us/222/Election-History, a report for each election). Of Lincoln only the elections were read where a plain majority decides
(see Majority): the general elections of even years from 1998 to 2022 and the May and November elections from 2009 to 2023.
or_more_counties_votes.csv holds one line for each local measure with its counts (typed in by eye for Clatsop and Tillamook, read by a program from the
text of Lincoln's reports), the share of yes that the report prints and, where that share is taken of all ballots, the number of ballots (base).
load() stops if a count and its share do not fit. yes_2 and no_2 are the counts of the other county for a fire district that lies in two of them. A
question mark behind a number: the report prints none, it follows from the row of numbers.

Words. From the reports, from the notices of the measures (Tillamook), from the voters' pamphlets (Clatsop, 2022 and 2023) and from pamphlets and sample
ballots (Lincoln). Clatsop's reports of 2008, 2009, 2011 to 2016, May 2017 and May 2018 often print only the name of the place. Those measures stay in the table with "no words" in left_out and are
not used, whoever won. Also left out: advisory votes and districts that lie in part in a county not read here.

Place. Where the report names no place, it is the city or district whose precincts voted. The road districts of Astoria and Warrenton have exactly the
precincts of the city: their three levies stand under the city.

Majority. More than half of yes and no. From 5 December 1996 to 3 December 2008 a property tax or a bond paid from property tax also needed half of all
registered voters to take part, except at the general election of even years. Since then this holds only outside May and November (Oregon Constitution,
Article XI, sections 11(8) and 11k, https://www.oregonlegislature.gov/bills_laws/Pages/OrConst.aspx). turnout_rule says "met", "below half" or "not
known"; turnout_from says where the number comes from. Where turnout was below half, or is not known, the vote says nothing about the majority: the title
says so, the kind becomes "other" and the result stays empty, for winners and losers alike. This is the rule of or_counties. The reports print no result;
it is computed.

Kinds. As in or_counties: a new district that comes with a tax rate is a property tax. A levy is a renewal where the measure's own words say that it
renews, continues or replaces an earlier one, also at a higher rate, or where an earlier levy of the same place for the same purpose, of known length,
ends just before it (the column renewal_from says which). One that comes back after a gap is new. Else it is "unknown". Where the words give the total
of a levy over several years, amount holds the dollars a year.
"""
from __future__ import annotations

import sys

import pandas as pd

from ..schema import computed_result
from . import web
from .common import save_extra

SOURCE = "or_more_counties"
DIR = web.DIR / SOURCE
HERE = __file__.removesuffix(".py")
FIPS = {"Clatsop": "41007", "Tillamook": "41057", "Lincoln": "41041"}
UNSURE = {"below half": " [turnout below half: fails by law]", "not known": " [turnout not known]"}


def fetch():
    for r in pd.read_csv(f"{HERE}_files.csv").itertuples():
        web.get(r.url, DIR / r.file)


def table() -> pd.DataFrame:
    """Every measure read, also those left out. Stops where a count does not give the printed share."""
    d = pd.read_csv(f"{HERE}_votes.csv", dtype={"number": str})
    share = 100 * d["yes"] / d["base"].fillna(d["yes"] + d["no"])
    wrong = (share - d["share"]).abs() > 0.011
    if wrong.any():
        raise ValueError(f"count and printed share do not fit:\n{d.loc[wrong, ['date', 'number', 'yes', 'no', 'base', 'share']]}")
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
    second = d["file_2"].str.split("/").str[0].map(FIPS)
    d["covers"] = d["county"].map(FIPS) + ("|" + second).fillna("")
    return d.assign(source=SOURCE, source_ref=d["file"] + (" and " + d["file_2"]).fillna("") + ": measure " + d["number"], state="OR", passed_basis="computed")


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    else:
        save_extra(SOURCE, load(), public=True)
