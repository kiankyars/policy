"""Local questions of four counties: Riley, Kansas (Manhattan), 1970 to 2026; Adams, Illinois (Quincy), 1974 to 2026; Callaway, Missouri (Fulton), 2014 to
2026; Gloucester, New Jersey, 2010 to 2025.

Where the data come from.
Riley: one document of the county clerk with the words and the votes of the questions since 1966 (https://www.rileycountyks.gov/DocumentCenter/View/703),
and two abstracts of the county's canvassers for two votes that it lacks. Their reports since 2002 are a second record.
Adams: the county's reports of 2003 to 2026 and its scanned book of 1970 to 2003 (https://www.adamscountyil.gov/public-records/election-results/). A second
book ends in 1969, before the study's first year. Bare names were filled in from the state board of education's list of school votes (see
il_counties), the school boards' association and the Quincy Herald-Whig of the days before a vote; the titles say so.
Callaway: the county clerk's summaries (https://callawaycountyclerk.com), most of them pictures. They print short names only. The words come from the clerk's
sample ballots of April 2026 and from what two local broadcasters wrote before the count (KOMU television and KBIA radio); the titles say so.
Gloucester: the county clerk's sheets with the printed questions (https://www.gloucestercountynj.gov/452/Public-Questions) and her result files. The
county's database of old elections (https://electionhistory.gloucestercountynj.gov) is a second record.
last_four_counties_files.csv: every file with its address, also reports without a local question. last_four_counties_votes.csv: one line for each question.
winner: as the document marks it. needed: a share that differs from the rule below. left_out: why load() skips the question.

Threshold. More yes than no; a tie fails. Kansas: "a majority of the electors voting thereon" (K.S.A. 12-187, as a web search quotes it from a bill of 2021,
https://www.kslegislature.gov/li_2022/b2021_22/measures/documents/sb21_enrolled.pdf, and the printed ballots). Riley's document marks the winner of 128 votes,
and all agree.
Illinois: 105 ILCS 5/17-3 and 5/19-3 for schools, 55 ILCS 5/5-1006.5 and 5/5-1006.7 for county sales taxes, all at
https://www.ilga.gov/legislation/ilcs/ilcs.asp; the other laws stand in il_counties. Missouri: bonds need four sevenths in April and at the August and
November elections of even years, else two thirds (Constitution, Article VI, section 26,
https://www.sos.mo.gov/CMSImages/Publications/CurrentMissouriConstitution.pdf); mo_more_counties.needed holds the rule. New Jersey: N.J.S.A. 18A:24-23 for
school bonds and 18A:7F-39 for school taxes above the cap, as in nj_counties.

Whole votes. Kansas: one county board canvasses the whole vote of a city or a school district, that of the county where most people of the city live or
where the district is at home (K.S.A. 25-3101, the same since 1968,
https://www.kslegislature.gov/li_2022/b2021_22/statute/025_000_0000_chapter/025_031_0000_article/025_031_0001_section/025_031_0001_k/). Questions of places
at home in another county are left out. In the other states a report covers its county only, and places that reach over the border are left out.

Kinds. From the words of the question, or from texts older than the count. A question without words is left out, whoever won. A road tax of a Kansas
township that follows the last one without a gap is a renewal, else new. The four of August 1982 are "unknown": the taxes before them ran out in 1980, and
Riley's document has no township question of that year, though Bala and Swede Creek asked every two years from 1970 to 1978 and from 1982 to 1988. A 911
ordinance goes before the voters of an Illinois county when it puts a surcharge on telephone lines (50 ILCS 750/15.3), so it is a tax. A bond together
with the sales tax that pays it is a bond. A swap of the tax on interest for the property tax, the sale of land or water works and an exemption from tax
are "other". A bond with an unchanged debt levy is new.

Limits. 12 counts are marked unofficial (4 of Adams, 7 of Callaway, 1 of Gloucester); the titles say so. Many of Adams' questions are bare headings, which
do not say whether a tax renews an old one; they count as new, as in il_counties. Riley's document is not complete: it also lacks two state questions of
November 1992, so local ones from before 2002 may be missing too.
"""
from __future__ import annotations

import re
import subprocess
import sys
import zipfile

import pandas as pd

from ..schema import computed_result
from . import web
from .common import save_extra
from .mo_more_counties import needed

HERE = __file__.removesuffix(".py")
RAW = web.DIR / "last_four_counties"
COUNTY = {"KS": "Riley", "IL": "Adams", "MO": "Callaway", "NJ": "Gloucester"}
COVERS = {"KS": "all", "IL": "17001", "MO": "29027", "NJ": "34015"}
AMOUNT = {"bond": "principal", "sales_tax": "rate_percent", "other_tax": "rate_percent", "property_tax": "rate_mills",
          "levy_limit_override": "annual_levy"}


def fetch():
    for r in pd.read_csv(f"{HERE}_files.csv").itertuples():
        web.get(r.url, RAW / r.file)


def load() -> pd.DataFrame:
    d = pd.read_csv(f"{HERE}_votes.csv", dtype={"page": str})
    d = d[d.left_out.isna()].copy()
    d["amount_kind"] = d.mechanism.map(AMOUNT).where(d.amount.notna())
    law = [needed(*q) if s == "MO" else 50.0 for s, *q in zip(d.state, d.date, d.mechanism, d.title)]
    d["threshold"] = d.needed.fillna(pd.Series(law, index=d.index))
    d["passed"] = d.winner.eq("yes").where(d.winner.notna(), computed_result(d.yes, d.no, d.threshold))
    d["passed_basis"] = d.winner.notna().map({True: "official", False: "computed"})
    place = d.file + (" p. " + d.page).fillna("")
    return d.assign(source="last_four_counties", source_ref=place + ": " + d.date + ", " + d.gov_name + ", " + d.title,
                    county=d.state.map(COUNTY), covers=d.state.map(COVERS))


def check():
    """Looks for both typed counts in the text of the page or of the result file, and prints the rows that must be compared by eye."""
    for r in load().itertuples():
        path = RAW / r.file
        if path.suffix == ".zip":
            text = zipfile.ZipFile(path).read("summary.csv").decode("latin-1")
        else:
            first, last = r.page.split("-")[0], r.page.split("-")[-1]
            text = subprocess.run(["pdftotext", "-layout", "-f", first, "-l", last, path, "-"], capture_output=True, text=True).stdout
        numbers = re.findall(r"\d+", re.sub(r"(?<=\d),(?=\d{3})", "", text))
        if not {str(int(r.yes)), str(int(r.no))} <= set(numbers):
            print("no text:" if len(text.strip()) < 40 else "not found:", r.source_ref, int(r.yes), int(r.no))


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    elif sys.argv[1] == "check":
        check()
    else:
        save_extra("last_four_counties", load(), public=True)
