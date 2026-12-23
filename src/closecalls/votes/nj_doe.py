"""New Jersey: school budget votes of April 2001, 2003 and 2009, and school building bonds of December 2001.

Sources. The state education department published every district's yes and no votes the day after each April school
election, but only the 2001 page and the December 2001 bond sheet are still on its site. The Garden State Coalition of
Schools kept copies of the department's 2003 and 2009 district files. The addresses are in FILES. The department's press
releases for 2007 to 2010 are still online, but the result folders they point to are gone (checked in December 2026), and
no copy of another year was found.

Results. The files state pass or fail. They are first counts: absentee and provisional ballots could still turn a close
one. nj_doe_final.csv holds three corrections from local newspapers, with the address of each article: one defeat that
became a win when provisional ballots were counted, and two towns for which the 2009 file repeats the town's vote on the
regional high school budget instead of its own. The department's later table of pass rates by county (1994 to 2007,
https://www.gscschools.org, "Annual School Budget Election Results by County") shows that one Bergen County defeat and one
Camden County win of 2001 were also reversed, without naming them; see REVERSED.

Check. 391 articles of central New Jersey weeklies (https://archive.centraljersey.com, April 2001, 2003 and 2009) give the
vote on 133 of these budgets: 105 are identical, 25 differ by a few votes with the same winner, 3 are the corrections.
Long Branch 2009 is identical in https://kwwalter22.blogspot.com/2009/06/lb-school-budget-fails-by-nine-votes.html (the
reporter's own copy of his article). The Mercer and Upper Freehold bond votes of December 2001 are identical too.

Threshold: more yes than no votes. N.J.S.A. 18A:24-23 for bonds ("by a majority of the legal votes cast thereon"); people
who leave the question blank do not count, N.J.S.A. 19:3-6. The legislature's own text file has no larger share for
budgets or bonds anywhere in the school title (https://pub.njleg.gov/Statutes/STATUTES-TEXT.zip), and in all four files
every result agrees with a simple majority, ties being defeats. From about 2007 extra questions above the state's spending
limit needed 60%, while the budget itself still needed a simple majority (Star-Ledger, 11 June 2009, on Denville).

What a defeat does. The town council reviews a defeated budget and may cut the tax or leave it alone (N.J.S.A. 18A:22-37),
so a defeat can mean a small cut: Freehold Borough's council planned to take $70,000 off a $5.26 million school tax in 2003
(https://archive.centraljersey.com/?p=288752). It can also mean no cut: in the poorest city districts the state set a
minimum school tax, and Long Branch's council passed the defeated 2009 budget unchanged because it was already at that
minimum (https://kwwalter22.blogspot.com/2009/07/city-council-approves-defeated-school.html). The vote is on the yearly
tax for the general budget, not on a new tax. The
extra questions (93 in 2001) are listed without vote counts and are left out.
"""
from __future__ import annotations

import html
import re
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd

from ..geo import ROOT
from .common import save

DIR = ROOT / "data" / "raw" / "nj_doe"
GSCS = "https://www.gscschools.org/gsc/School%20%20Facts%20-%20%20Information%20%26%20Funding%20Data%20%26%20Reports/"
FILES = {
    "budgets_2001.html": "https://www.nj.gov/education/news/2001/0418ele_a.htm",
    "bonds_2001-12.xls": "https://www.nj.gov/education/news/2001/Referendum12-11-01.xls",
    "budgets_2003.pdf": GSCS + "Important%20School%20Funding%20Data%20Reports/School%20Budget%20Referenda%20Results%20"
                               "Statewide%202003%20%28pdf%29.pdf",
    "budgets_2009.pdf": GSCS + "4-22-09%20Statewide%20District%20by%20District%20Results%20FY0910%20School%20Budget%20"
                               "Elections.pdf",
    "budgets_2009_counties.pdf": GSCS + "4-22-09%20Statewide%20County%20by%20County%20Results%20FY0910%20School%20"
                                        "Budget%20Elections.pdf",
}
FINAL = Path(__file__).with_name("nj_doe_final.csv")
DAY = {2001: "2001-04-17", 2003: "2003-04-15", 2009: "2009-04-21"}
COUNTIES = ("ATLANTIC|BERGEN|BURLINGTON|CAMDEN|CAPE MAY|CUMBERLAND|ESSEX|GLOUCESTER|HUDSON|HUNTERDON|MERCER|MIDDLESEX|"
            "MONMOUTH|MORRIS|OCEAN|PASSAIC|SALEM|SOMERSET|SUSSEX|UNION|WARREN")
WORDS = {"BORO": "BOROUGH", "TWP": "TOWNSHIP", "REG": "REGIONAL", "SCH": "SCHOOL", "DIST": "DISTRICT", "CO": "COUNTY"}


def fetch() -> None:
    DIR.mkdir(parents=True, exist_ok=True)
    for name, url in FILES.items():
        if (DIR / name).exists():
            continue
        subprocess.run(["curl", "-sSfL", "-m", "120", "-A", "natural-experiments-research/0.1", "-o", str(DIR / name), url],
                       check=True)
        time.sleep(1)


def _pdf(name: str) -> list[str]:
    done = subprocess.run(["pdftotext", "-layout", str(DIR / name), "-"], capture_output=True, text=True, check=True)
    return done.stdout.replace("\f", "\n").split("\n")


def _n(text: str) -> int:
    return int(text.replace(",", ""))


def budgets() -> pd.DataFrame:
    """Every district line of the three April files, checked against the totals each file or its companion prints."""
    rows, county, printed = [], None, {}
    page = html.unescape((DIR / "budgets_2001.html").read_text("latin1"))
    for line in page.split("\n"):
        if m := re.match(r"^=+([A-Z ]+?)=+\s*$", line.strip()):
            county = m[1]
        elif m := re.match(r"^ (\S.{0,31}?)\s+([YN])\s+(\d+)\s+(\d+)(?:\s+\d+){0,2}\s*$", line):
            rows.append((2001, county, m[1], m[2], int(m[3]), int(m[4])))
        elif m := re.search(r"(# LEA VOTING|DEFEATED|PASSED):\s+(\d+)\s", line + " "):
            printed.setdefault(county, {})[m[1]] = int(m[2])
    for line in _pdf("budgets_2003.pdf"):
        if m := re.match(rf"^\s*({COUNTIES})\s+(\S.*?)\s+(?:[A-J]{{1,2}}\s+)?([YN])\s+([\d,]+)\s+([\d,]+)\s+[\d.]+%", line):
            rows.append((2003, m[1], m[2], m[3], _n(m[4]), _n(m[5])))
    for line in _pdf("budgets_2009.pdf"):
        if m := re.match(rf"^\s*\d\d\s+({COUNTIES})\s+\d{{4}}\s+(\S.*?)\s+([YN])\s+([\d,]+)\s+([\d,]+)", line):
            rows.append((2009, m[1], m[2], m[3], _n(m[4]), _n(m[5])))
    d = pd.DataFrame(rows, columns=["year", "county", "district", "flag", "yes", "no"])
    got = d[d.year == 2001].groupby("county").flag.agg(["size", lambda f: (f == "Y").sum()])
    for c, t in printed.items():
        n, won = (551, 447) if c == "NEW JERSEY" else (got.loc[c, "size"], got.loc[c].iloc[1])
        assert t.get("# LEA VOTING", n) == n and t.get("PASSED", won) == won and t.get("DEFEATED", n - won) == n - won, c
    late = d[d.year == 2009].groupby("county").flag.agg(["size", lambda f: (f == "Y").sum()])
    for line in _pdf("budgets_2009_counties.pdf"):
        if (m := re.match(r"^\s*([A-Z][A-Za-z ]+?)\s+(\d+)\s+(\d+)\s+[\d.]+%", line)) and m[1].upper() in late.index:
            extra = m[1] == "Essex"     # the totals leave out South Orange-Maplewood, which the district file has
            assert (int(m[2]) + extra, int(m[3]) + extra) == tuple(late.loc[m[1].upper()]), m[1]
    assert d.groupby("year").size().to_dict() == {2001: 551, 2003: 548, 2009: 551}
    return d


# The later county table shows one Bergen defeat of April 2001 became a win and one Camden win became a defeat. These four
# were decided by fewer than 20 votes and could be the ones; which two is not known, so none of the four is used. The
# December 2001 Medford bond was a tie (1,702 each) with ballots still in dispute, and its end is not known either.
REVERSED = {(2001, "BERGEN", "CARLSTADT BORO"), (2001, "BERGEN", "MIDLAND PARK BORO"),
            (2001, "CAMDEN", "CHERRY HILL TWP"), (2001, "CAMDEN", "GLOUCESTER TWP")}


def _name(raw: str) -> str:
    """'PENNS GRV-CARNEY'S PT REG' -> 'Penns Grove-Carneys Point Regional'"""
    s = raw.upper().replace("'", "").replace("H.S DIST.", "HIGH SCHOOL DISTRICT").replace("H.S. DIST", "HIGH SCHOOL DISTRICT")
    s = s.replace("PENNS GRV-CARNEYS PT", "PENNS GROVE-CARNEYS POINT").replace("WOOD RIDGE", "WOOD-RIDGE")
    s = " ".join(WORDS.get(w.strip("."), w) for w in s.split())
    s = re.sub(r"[A-Z]+", lambda m: m[0].capitalize(), s)
    return re.sub(r"\b(Of|The)\b", lambda m: m[0].lower(), s)


def bonds(april: pd.DataFrame) -> pd.DataFrame:
    """The December 2001 sheet. Its short names ('Medford') are matched to the April list of the same county."""
    x = pd.read_excel(DIR / "bonds_2001-12.xls", header=0).rename(columns=str.strip)
    x = x[x["County"].notna() & x["District"].notna()]
    assert len(x) == 32 and x["For"].sum() == 45997 and x["Against"].sum() == 34316    # the sheet's own totals
    names = april[april.year == 2001]
    out = []
    for r in x.to_dict("records"):
        short, _, q = str(r["District"]).partition("-Q")
        county, key = r["County"].upper(), re.sub(r" TWP\.?$", " TWP", short.upper()).replace("REGIONAL", "REG")
        here = names[names.county == county].district
        same = [d for d in here if d.replace("REGIONAL", "REG") == key] or \
               [d for d in here if re.fullmatch(re.escape(key) + r" (BORO|TWP|CITY|TOWN|BOROUGH)", d)]
        assert len(same) == 1, (county, short, same)
        local, state = float(r["Local Share"]), pd.to_numeric(r["State Share"], errors="coerce")
        note = "" if pd.isna(r["Notes"]) else f" ({r['Notes']})"
        refinancing = "Refinancing" in note
        title = f"School construction bonds{', question ' + q if q else ''}: local share ${local:,.0f}"
        title += f", state share ${state:,.0f}" if state > 0 else ""
        out.append({"source_ref": f"bonds_2001-12.xls {r['County']} {r['District']}", "date": "2001-12-11",
                    "county": county, "district": same[0], "title": title + note, "mechanism": "bond",
                    "new_or_renewal": "unknown" if refinancing else "new", "amount": local, "amount_kind": "principal",
                    "yes": r["For"], "no": r["Against"], "passed": None if r["For"] == r["Against"] else r["Result"] == "Pass"})
    return pd.DataFrame(out)


def load() -> pd.DataFrame:
    a = budgets()
    a["passed"] = (a.flag == "Y").astype(object)
    a["source_ref"] = [f"budgets_{y} {c} {d}" for y, c, d in zip(a.year, a.county, a.district)]
    for f in pd.read_csv(FINAL).itertuples():
        row = (a.year == f.year) & (a.county == f.county) & (a.district == f.district)
        assert row.sum() == 1, f
        a.loc[row, ["yes", "no", "passed", "source_ref"]] = [f.yes, f.no, f.yes > f.no, f.url]
    a.loc[[k in REVERSED for k in zip(a.year, a.county, a.district)], "passed"] = None
    a["title"] = [f"School budget for {y}-{(y + 1) % 100:02d}: local school tax for the general budget" for y in a.year]
    a = a.assign(date=a.year.map(DAY), mechanism="budget", new_or_renewal="unknown", amount=None, amount_kind=None)
    d = pd.concat([a, bonds(a)], ignore_index=True)
    return d.assign(source="nj_doe", state="NJ", gov_type="school_district", gov_name=d.district.map(_name),
                    county=d.county.str.title(), purpose="schools", threshold=50.0, passed_basis="official")


if __name__ == "__main__":
    if "fetch" in sys.argv:
        fetch()
    save("nj_doe", load(), public=True)
