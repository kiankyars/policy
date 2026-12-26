"""Florida: local tax and bond votes of 2010 to 2020 from the tables of Florida TaxWatch, where the counties' own pages are missing.

Votes. "A Decade of Self-Taxing" (February 2021, https://floridataxwatch.org/ftw-document/3144/) lists 189 votes on taxes and 86 on bonds with their counts.
TaxWatch collected them from the 67 county supervisors of elections. The tables were turned into votes_2010_2020.csv (one line per vote, 275 lines), which
stays with the raw files: the report is "all rights reserved", so its rows are not passed on. The sums of the bonds are in the label file (millions in the report).

Which rows. Only those that fl_counties.py lacks, because an official page is better: 155 of the 275 are on official pages and served as a check. fl_taxwatch_rows.csv
names the others by their number in the table and gives the day, the government and the kind, or the reason for leaving the vote out. The report prints the year and
the type of election only. Regular elections have one day in the state; the days of special elections come from news reports and county sites. Three votes are left
out because their day was not found.

Errors. 161 votes can be compared with an official page. For 147 the counts are the same (in one county under each other's titles), for 8 they differ by a few votes, and for
6 they are wrong. The wrong ones are left out, and so are three whose counts are too small to be the whole county. Of the rows used here a few in a hundred may be wrong as well.
Marion schools 2014 is in doubt: the report has 53.9% yes, the local paper wrote "nearly 52%". Both say that the tax passed.

Threshold. More than half, as in fl_counties.py, where the law is cited.

New or renewal. As the report says ("new" or "ext"), save for five school votes that break the rule of fl_counties.py. Most school votes of November 2010 were about a
quarter mill that the boards had been allowed to raise for two years without asking; the question was whether it goes on, so they are renewals. Hamilton and Taylor
raised it too in 2010-11 (Florida Senate, interim report 2011-126), and in Citrus and Volusia the tax of 2012 took the place of the quarter mill that voters had
allowed until June 2013: renewals, not new. Marion 2014 was the first school tax of its kind there: new, not a renewal.

Left out as well: two votes of Hernando County in 2012 that were not binding, and the two beach districts of Longboat Key in 2011, each a part of the town.
"""
from __future__ import annotations

import sys

import pandas as pd

from ..schema import computed_result
from . import web
from .common import save_extra

DIR = web.DIR / "fl_taxwatch"
REPORT = "https://floridataxwatch.org/ftw-document/3144/"


def fetch() -> None:
    web.get(REPORT, DIR / "3144.pdf")


def load() -> pd.DataFrame:
    table = pd.read_csv(DIR / "votes_2010_2020.csv", dtype=str, keep_default_na=False)
    rows = pd.read_csv(__file__.replace(".py", "_rows.csv"), dtype=str, keep_default_na=False)
    v = rows[rows["leave_out"].eq("")].merge(table[["row", "table", "county", "purpose", "rate", "yes", "no"]], on="row", suffixes=("", "_printed"))
    yes, no = v["yes"].astype(int), v["no"].astype(int)
    county = v["county"].str.split("/").str[0]
    title = (county + ": " + v["table"].str.lower() + ", " + v["purpose_printed"].str.strip() + " " + v["rate"].str.strip()).str.strip() + v["about"].map(lambda a: f" ({a})" if a else "")
    return pd.DataFrame({
        "source": "fl_taxwatch", "source_ref": "A Decade of Self-Taxing, vote " + v["row"], "state": "FL", "date": v["date"], "gov_name": v["gov_name"], "gov_type": v["gov_type"],
        "district_kind": v["district_kind"].replace("", None), "county": county, "title": title, "mechanism": v["mechanism"], "purpose": v["purpose"], "new_or_renewal": v["new_or_renewal"],
        "amount": pd.to_numeric(v["amount"], errors="coerce"), "amount_kind": v["amount_kind"].replace("", "unknown"), "yes": yes, "no": no, "threshold": 50.0,
        "passed": computed_result(yes, no, 50.0), "passed_basis": "computed", "covers": "all"})


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    else:
        save_extra("fl_taxwatch", load(), public=False)
