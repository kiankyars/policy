"""Portland and the rest of Multnomah County, Oregon: property tax votes from May 1995 to May 2025.

Votes. The Tax Supervising and Conservation Commission (https://www.tsccmultco.com) checks the budgets of the county's local governments. Each of
its yearly reports has a table "Local Government Financing Elections": the votes on bonds, levies and permanent tax rates, won and lost, with place,
month, amount, purpose, yes, no, share of yes and result. No single report has them all, because the older votes drop out as new ones come in. So all
twenty reports from 2006-07 to 2025-26 were read by a program: 163 votes. last_portland_votes.csv holds one line for each, last_portland_files.csv
says where each report is and on which pages the table stands. check() reads the tables again and stops if a vote is missing here, or if a count,
share or result differs from the report named in the line. The table leaves out taxes on income, fuel, business, cannabis and payroll. One property
tax vote is known to be missing in it: Gresham's levy for police, fire and parks of May 2014 (26-157), which lost with 49% (see the card).

Which count. Where the reports differ, the column note says how, and other_counts holds the other count. For three votes of 2013 and 2014 the first
reports print only the votes of Multnomah County and later ones the total; for Portland's schools in 2019 it is the other way round. The difference
is the count in the reports of Clackamas and Washington Counties. The total is used. Four defeats of November 2008 have counts that are 2 to 4 percent
smaller from 2016-17 on, with the same share. The larger ones are used, because a count only grows until it is final.

Whole places. covers is "all" where the place lies wholly in Multnomah County (the report of 2013-14, pages 40 and 41, lists the value of each place by
county; for the levee district see the report of 2024-25, page E-12) or where the neighbours' reports show that the count is the total. For four votes
the votes of the other counties are added (elsewhere_yes, elsewhere_no): for the city of Portland from the City Auditor's official results of 2020 and
2023, for its schools and Metro from the neighbours' reports. "41051" means that the count may leave out voters of another county. save_extra() then
keeps the city of Portland, where 99.6% of the residents live in Multnomah County, and drops the school districts Portland, Gresham-Barlow, Centennial
and Riverdale. Special districts of that kind are left out here.

Dates. The table gives month and year. The day is the state's election day of that month.

Majority. More than half of yes and no. From 5 December 1996 to 3 December 2008 a property tax or a bond paid from property tax also needed half of all
registered voters to take part, except at the general election of even years. Since then this holds only outside May and November (Oregon Constitution,
Article XI, sections 11(8) and 11k, https://www.oregonlegislature.gov/bills_laws/Pages/OrConst.aspx). The report marks with F* a vote that had more yes
than no and failed on this rule, and says nothing about the turnout of those that failed anyway. So turnout_rule says "met" or "below half" only where
a source shows it for winners and losers alike. "Below half": the kind becomes "other" and the result stays empty, as in or_counties. "Not known":
left out, whoever won.

Winners. last_portland_in_force.csv lists the bonds and levies that later reports show as sold or charged, with the month in which the voters approved
them. check() stops if a vote that was lost is among them, and names those that were won and are not.

Kinds. A levy is a renewal where the ballot question says so, or where an earlier levy of the same place for the same purpose, of known length, ends
just before it (renewal_from). Local option levies exist only since 1997. So the first one of a place is new, and so is one that
comes after a gap or after a defeat. The levies of 1996 and the first library levy of 1997 are unknown. Bonds and
increases of a tax base are new. The words of the title are the report's, with abbreviations written out. For four levies of Gresham the words in
brackets come from the other papers that the card names. The ballot questions (26-...) stand in the voters' pamphlets of Washington County (2002 to
2019) and Clackamas County (2008 to 2023), the neighbours' counts in their reports. Both lie in the raw folder of or_counties.
"""
from __future__ import annotations

import re
import subprocess
import sys

import pandas as pd

from ..schema import computed_result
from . import web
from .common import save_extra

SOURCE = "last_portland"
DIR = web.DIR / SOURCE
HERE = __file__.removesuffix(".py")
LOW = " [turnout below half: fails by law]"
ROW = re.compile(r"^\s*(?P<place>\S.*?)\s+(?P<month>[A-Z][a-z]{2}- ?\d\d)\s+(?P<words>\S.*?)\s{2,}"
                 r"(?P<yes>\d[\d, ]*?)\s{2,}(?P<no>\d[\d, ]*?)\s+(?P<share>\d+(?:\.\d)?)%\s+(?P<result>[PFp]\*?)\s*$")


def fetch():
    for r in files().itertuples():
        web.get(r.url, DIR / r.file)


def files() -> pd.DataFrame:
    """The yearly reports, with the first and last page of the table, and the few other papers that were used."""
    return pd.read_csv(f"{HERE}_files.csv", dtype={"report": str})


def votes() -> pd.DataFrame:
    """Every vote of the table, also those left out. Stops where a count does not give the printed share, or not the printed result."""
    d = pd.read_csv(f"{HERE}_votes.csv", dtype={"covers": str, "report": str, "share": str}, keep_default_na=False,
                    na_values={c: [""] for c in ("amount", "amount_kind", "elsewhere_yes", "elsewhere_no")})
    exact, printed = 100 * d["yes"] / (d["yes"] + d["no"]), d["share"].astype(float)
    wrong = (exact - printed).abs() > d["share"].str.contains(".", regex=False).map({True: 0.051, False: 0.501})
    wrong &= ~d["note"].str.contains("share misprinted")
    won = d["yes"] > d["no"]
    odd = d["result"].map({"P": True, "F": False, "F*": True}).ne(won) & ~d["left_out"].str.startswith("counts and result")
    low = d["turnout_rule"].eq("below half") & d["result"].eq("P") | d["result"].eq("F*") & d["turnout_rule"].ne("below half")
    for bad, why in ((wrong, "count and share do not fit"), (odd, "count and result do not fit"), (low, "turnout and result do not fit"), (d["number"].duplicated(), "there twice")):
        if bad.any():
            raise ValueError(f"{why}:\n{d.loc[bad, ['date', 'place', 'yes', 'no', 'share', 'result']]}")
    return d


def table(report: str, file: str, first: int, last: int) -> pd.DataFrame:
    """The rows of the table in one report."""
    text = subprocess.run(["pdftotext", "-layout", "-f", str(first), "-l", str(last), DIR / file, "-"], capture_output=True, text=True, check=True).stdout
    d = pd.DataFrame([m.groupdict() for m in map(ROW.match, re.split(r"[\n\f]", text)) if m])
    for c in ("yes", "no"):
        d[c] = d[c].str.replace(r"\D", "", regex=True).astype(int)
    return d.assign(report=report, month=pd.to_datetime(d["month"].str.replace(" ", ""), format="%b-%y").dt.strftime("%Y-%m"))


def check() -> None:
    """Reads all reports again. Every row must be in the votes, by month and counts, and every vote must stand in the report it names."""
    d = votes()
    d["month"] = d["date"].str[:7]
    known = set(zip(d["month"], d["yes"], d["no"]))
    known |= {(d.set_index("number").at[n, "month"], y, x) for n, y, x in other_versions()}
    seen = pd.concat([table(r.report, r.file, r.first, r.last) for r in files().dropna(subset=["first"]).astype({"first": int, "last": int}).itertuples()])
    lost = seen[[k not in known for k in zip(seen["month"], seen["yes"], seen["no"])]]
    m = d.merge(seen, on=["report", "month", "yes", "no"], how="left", suffixes=("", "_read"))
    off = m[m["share"].ne(m["share_read"]) | m["result"].ne(m["result_read"].str.upper())]
    if len(lost) or len(off):
        raise ValueError(f"not in the votes:\n{lost}\nnot as in the report:\n{off[['date', 'place', 'yes', 'no', 'share', 'share_read', 'result', 'result_read']]}")
    print(f"{len(seen)} rows in {seen['report'].nunique()} reports, {len(d)} votes: all found, all as printed")
    print(in_force(d))


def in_force(d: pd.DataFrame) -> str:
    """The votes beside the bonds that were sold and the levies that were charged. Compared: bonds since 1998 and levies since 2008."""
    d = d.assign(kind=d["mechanism"].map({"bond": "bond", "property_tax": "levy"}))
    d = d[~d["title"].str.startswith("Permanent") & d["month"].ge("1998-11").where(d["kind"].eq("bond"), d["month"].ge("2008-11")) & d["month"].lt("2025")]
    m = d.merge(pd.read_csv(f"{HERE}_in_force.csv"), left_on=["gov_name", "month", "kind"], right_on=["gov_name", "approved", "kind"], how="left", suffixes=("", "_listed"))
    other = (m["amount"] / m["amount_listed"] - 1).abs() > 0.01                   # the same place asked for two bonds on one day
    listed, won = m["approved"].notna() & ~other, m["result"].eq("P")
    if (listed & ~won).any():
        raise ValueError(f"lost, and yet sold or charged:\n{m.loc[listed & ~won, ['date', 'place', 'title']]}")
    return (f"sold or charged later: {(listed & won).sum()} of {won.sum()} votes that were won, none of {(~won).sum()} that were lost; "
            f"not found: {'; '.join(m.loc[won & ~listed, 'month'] + ' ' + m.loc[won & ~listed, 'gov_name'])}")


def other_versions() -> list[tuple[str, int, int]]:
    """Counts of the same vote that other reports print (the column other_counts)."""
    d = votes()
    return [(n, *(int(x) for x in pair.split("-"))) for n, s in zip(d["number"], d["other_counts"]) for pair in s.split(";") if pair]


def load() -> pd.DataFrame:
    d = votes()
    d = d[d["left_out"].eq("")].copy()
    d["yes"], d["no"] = d["yes"] + d["elsewhere_yes"].fillna(0), d["no"] + d["elsewhere_no"].fillna(0)
    low = d["turnout_rule"].eq("below half")
    d["title"] = d["title"].mask(low, d["title"] + LOW)
    d["mechanism"] = d["mechanism"].mask(low, "other")
    d["threshold"] = 50.0
    d["passed"] = computed_result(d["yes"], d["no"], d["threshold"]).astype("boolean").mask(low)
    return d.assign(source=SOURCE, state="OR", county="Multnomah", passed_basis="official",
                    source_ref="TSCC annual report " + d["report"] + ", voting history of tax measures: " + d["date"].str[:7] + " " + d["place"] + ", number " + d["number"])


if __name__ == "__main__":
    {"fetch": fetch, "check": check, "build": lambda: save_extra(SOURCE, load(), public=True)}[sys.argv[1]]()
