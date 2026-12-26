"""St. Charles County, Missouri (suburbs of St. Louis): local taxes, bonds and fees of 2006 to 2014.

Votes. The county's election authority keeps its official reports at https://sccmo.org/Archive.aspx?AMID=50. mo_st_charles_votes.csv holds every
tax, bond and fee whose words stand in the reports of April 2006 to November 2014, typed in by eye, with the printed share of yes and, where the
report prints it, the result. The counts include the provisional votes where the report adds them; the printed share is without them. Two counts are
misprinted; the printed total and share tell the right ones: Lake St. Louis, April 2012, proposition 2, 886 yes (printed 866), and West Alton, April
2013, 52 yes (printed 42). Cottleville's sales tax of April 2013 is printed as "one-half of 0.5%"; we read one half of 1%, the most that the law allows
for storm water and parks (Revised Statutes 644.032).

Whole votes. The county holds all residents of the governments in the table. Left out: the schools of Washington and the East Central college, which lie
mostly in Franklin County, the city of Foristell, a third of whose people live in Warren County, districts of a single road, and annexations.

Threshold. Taxes and fees: more than half, as the reports print. Revenue bonds: more than half (Missouri Constitution, Article VI, section 27; Revised
Statutes 250.070). General obligation bonds: four sevenths at the April election and at the August and November elections of even years (Article VI,
section 26). For three bonds the reports print something else, and there we follow the law. For those of Fort Zumwalt's schools of April 2013 they
print "simple majority"; 64.1% were in favor. For the revenue bonds of St. Peters (November 2006) and Wentzville (November 2008) they print four
sevenths; more than 70% were in favor.

Kinds. From the words in the reports. "New": a bond, or a tax where the words say increase or add. "Renewal": the words say extend or roll over.
Else "unknown". Fees for sewers, for repairs of sewer and water lines and for permits are "other", not taxes; a business license fee is a tax.
Where a report prints only a name such as "PROP S", as nearly all do since 2014, the vote is left out, whoever won.
"""
from __future__ import annotations

import sys

import pandas as pd

from ..schema import computed_result
from . import web
from .common import save_extra

HERE = __file__.removesuffix(".py")
AMOUNT = {"bond": "principal", "sales_tax": "rate_percent", "property_tax": "rate_mills"}


def fetch():
    for r in pd.read_csv(f"{HERE}_files.csv").itertuples():
        web.get(r.url, web.DIR / r.file)


def load() -> pd.DataFrame:
    d = pd.read_csv(f"{HERE}_votes.csv")
    d["threshold"] = d["needed"].fillna(50.0).replace(57.14, 57.1429)
    d["passed"] = computed_result(d["yes"], d["no"], d["threshold"])
    if (off := (100 * d["yes"] / (d["yes"] + d["no"]) - d["share"]).abs() > 0.03).any():
        raise ValueError(f"count and printed share do not fit:\n{d.loc[off, ['date', 'title', 'yes', 'no', 'share']]}")
    if (off := d["printed"].notna() & d["printed"].eq("passed").ne(d["passed"].astype(bool))).any():
        raise ValueError(f"count and printed result do not fit:\n{d.loc[off, ['date', 'title', 'yes', 'no', 'printed']]}")
    return d.assign(source="mo_st_charles", source_ref=d["file"] + ": " + d["gov_name"] + ", " + d["title"], state="MO", county="St. Charles", covers="29183",
                    amount_kind=d["mechanism"].map(AMOUNT).where(d["amount"].notna()), passed_basis="computed")


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    else:
        save_extra("mo_st_charles", load(), public=True)
