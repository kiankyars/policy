"""Ohio: school district levies, bond issues and income taxes, 2010 to now.

Source: Ohio School Boards Association (OSBA), Levy Results database, exported with the site's own guest "Export
Records" button. One row per question per district, for the whole district, typed in by OSBA after each election.
  https://fms.ohioschoolboards.org/fmi/webd/LevyResults
Law: more than half of the votes cast on the question, for every kind of question here and for the whole period.
  Ohio Constitution, article XII, section 2   "at least a majority of the electors of the taxing district"
  ORC 5705.21, 5705.194-.197 and 5705.26      levies   https://codes.ohio.gov/ohio-revised-code/section-5705.26
  ORC 133.18(H)                               bonds    https://codes.ohio.gov/ohio-revised-code/section-133.18
  ORC 5748.02-.03                             school income tax
Known limits
  - OSBA typed counts for 2003-2009 as placeholders (1 for, 0 or 1 against), so those 3,254 questions are unusable.
  - The file gives only the month; the day is the legal election day of that month (ORC 3501.01).
  - The pass/fail field is worked out by OSBA from the share, so the result here is computed from the counts.
  - The counts are typed by hand, mostly on election night. Against the state's official counts of 2010-2012 and November 2018
    (oh_sos, 990 questions) OSBA's total is a median 1.9% short and the margin a median 0.14 points off; 5% are off by 1.5 points
    or more. Nine had another winner (six with yes and no exchanged, three with one county's votes only), among them 4 of the 153
    with an official margin within 2 points. Those nine and 14 whose margin was off by 3 points or more are refused (OFFICIAL).
    Years without an official source must hold about as many wrong ones, but the official reports of twelve counties
    (oh_counties, 2010 to 2026) name the same winner in all 761 questions found in both, 100 of them within 2 points
    (593 and 72 on days for which no state list is at hand).
  - OSBA's pass/fail marks of 2003-2009 are election-night results too: 16 of 282 votes within 2 points have the other winner in
    the state's certified count, and in every case what the district did next, or a news report, agrees with the state.
  - Some counts are typing slips or early partial returns. A question whose total vote is under 60% or over 200% of what the
    same district and the same election day lead one to expect is refused. The rule never looks at who won.
  - November 2017: from Shelby County to Wyandot County, in alphabetical order, every row holds the count of the row before
    it (27 rows). Stark County's official counts prove it for five of them. Bowling Green lost 3,468-4,019 (unofficial,
    https://bgindependentmedia.org/?p=15916); the next row, Mohawk Local, holds 3,471-4,021. A web search quotes Little
    Miami's own news page, which no longer opens, with 3,956-4,796; the next row, Springboro, holds 4,021-4,822.
    The 27 rows are refused, not moved back.
  - Four counts are copies of another row (COPIED); they are refused too. Refused counts stay visible in the rejected file.
  - Some school income taxes are listed as plain levies. A per cent sign beside the rate gives them away (15 rows, 2013 to 2015),
    or a rate written as a fraction, .0075 for 0.75% (11 rows of March 2016 and 13 of May 2021, when the list names no income
    tax at all; Mahoning County's report and the Dayton Daily News confirm two of them), and two rows of August 2016 by name;
    in November 2012 the 14 rows from Elida to Bowling Green stand together in the list, and the state's official report calls
    all of them income taxes. One "income tax" of 7.7 (Springfield, Summit County, August 2020) is a levy in
    mills: the district asked for the same 7.7 mills again that November.
  - "Combo" questions of 2019 and 2020 to build or renovate join a bond issue and a levy in one vote (ORC 5705.218). They count as
    bonds, as in the other Ohio files; without a dollar figure the amount is left open.
  - A substitute or replacement levy counts as a renewal, although the file's own field often calls it "New".
"""
from __future__ import annotations

import io
import os
import re
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from ..geo import RAW
from ..schema import computed_result
from .common import save

DIR = RAW / "oh_osba"
FILE = DIR / "levyresults.csv"
COLUMNS = ["Against", "Amount", "AmountTwo", "CountDate", "CountPassed", "County", "Date", "District", "FinalMillsPercent",
           "For", "Mills", "NewRenewal", "Purpose", "Mills2", "Years2", "Years", "Share", "Result", "Mills3", "Years3", "Diff"]
MARCH = {2012: "2012-03-06", 2016: "2016-03-15", 2020: "2020-03-17", 2024: "2024-03-19"}   # presidential primaries
KIND = {"new": "new", "additional": "new", "renewal": "renewal", "substitute": "renewal", "replacement": "renewal",
        "renew/increase": "renewal", "renew/decrease": "renewal"}


# The federal school list files career centers under the legal name of their joint vocational school district (JVSD).
NAMES = {
    "A-Tech JVSD": "Ashtabula County JVSD", "Auburn Vocational": "Auburn JVSD", "C-TEC of Licking County": "Licking County JVSD",
    "Collins Career Technical Center": "Lawrence County JVSD", "Coshocton County Career Center": "Coshocton County JVSD",
    "Cuyahoga Valley Career Center": "Cuyahoga Valley JVSD", "Delaware Area Career Center": "Delaware JVSD",
    "EHOVE Career Center": "EHOVE JVSD", "Four County Career Ctr": "Four County JVSD",
    "Great Oaks ITCD": "Great Oaks Inst of Technology", "Greene County Career Center": "Greene County JVSD",
    "Knox County Career Center": "Knox County JVSD", "Miami Valley Career Tech Ctr": "Miami Valley Career Tech JVSD",
    "Mid-East Career and Technology Centers": "Mid-East Ohio JVSD", "Ohio Hi-Point Career Center": "Ohio Hi-Point JVSD",
    "Scioto County Career Technical Center": "Scioto County JVSD",
    "Springfield-Clark Career Technology Center": "Springfield-Clark County JVSD",
    "Tri-Rivers Career Center": "Tri-Rivers JVSD", "Trumbull Career and Technical Center": "Trumbull County JVSD",
    "Trumbull Career & Technical Center": "Trumbull County JVSD", "Upper Valley Career Center": "Upper Valley JVSD",
    "Vantage Career Center": "Vantage JVSD", "Warren County Career Center": "Warren County JVSD",
    "Wayne County Schools Career Center": "Wayne County JVSD",
    "Ripley Union Lewis Hunt Local": "Ripley-Union-Lewis-Huntington Local", "Washington CH City": "Washington Court House City",
}


# The same two numbers were typed for another district or another election day. Ledgemont's official count is 1,089-1,197;
# Bristol's total would be 1.7 times its usual one; for Greenville it is not known which of the two days is right.
COPIED = {("Ledgemont Local", "2012-11-06"), ("Bristol Local", "2024-11-05"), ("Greenville City", "2010-02-02"),
          ("Greenville City", "2010-05-04")}

# Typed counts that the state's official report (see oh_sos, held for 2010 to 2012 and November 2018) shows to be wrong: another
# winner, mostly because yes and no were exchanged, or a margin that is off by 3 points or more. {row of the file: official count}
OFFICIAL = {
    3504: "625-494", 3579: "1,042-608", 3664: "2,955-2,124", 3726: "3,711-7,576", 3729: "4,450-2,137", 3816: "546-649",
    3826: "214-506", 3827: "468-494", 3900: "3,367-3,255", 3905: "1,675-1,552", 3911: "3,964-11,509", 3929: "6,698-7,975",
    3963: "56,567-56,566", 3973: "2,282-3,727", 3976: "1,314-1,769", 4047: "1,752-2,259", 4219: "1,497-1,600",
    4299: "4,850-5,707", 4322: "20,731-21,384", 4329: "5,181-3,147", 4376: "26,484-25,448", 5898: "1,280-578",
    5951: "3,211-2,657"}


def fetch() -> None:
    """The database is a FileMaker web page, so the export needs a browser (Playwright): see oh_osba_export.js."""
    if FILE.exists():
        return
    DIR.mkdir(parents=True, exist_ok=True)
    script = Path(__file__).with_name("oh_osba_export.js")
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True, check=True).stdout.strip()
    subprocess.run(["node", str(script), str(FILE)], check=True, env={**os.environ, "NODE_PATH": root})


def election_day(year: int, month: int) -> pd.Timestamp:
    """First Tuesday after the first Monday of February, May, August or November; or the presidential primary."""
    if month not in (2, 5, 8, 11):
        return pd.Timestamp(MARCH[year]) if month == 3 and year in MARCH else pd.NaT
    first = pd.Timestamp(year, month, 1)
    return first + pd.Timedelta(days=(0 - first.dayofweek) % 7 + 1)


def read() -> pd.DataFrame:
    text = FILE.read_bytes().decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")   # records end in a bare CR
    d = pd.read_csv(io.StringIO(text), header=None, names=COLUMNS, dtype=str, keep_default_na=False)
    d["row"] = d.index + 1
    d["month"] = pd.to_datetime(d["Date"], format="%m/%d/%Y")
    d = d[d["month"] >= "2010-01-01"].copy()                                             # placeholders before 2010
    d["date"] = [election_day(m.year, m.month) for m in d["month"]]
    for c in ("For", "Against", "Amount", "Mills"):
        d[c] = pd.to_numeric(d[c].str.replace(r"[$,% ]", "", regex=True), errors="coerce")
    d["Purpose"] = d["Purpose"].str.replace(r"\s+", " ", regex=True).str.strip()
    d["longest"] = (d["Years"] + " " + d["Years2"] + " " + d["Years3"]).map(
        lambda s: max([int(n) for n in re.findall(r"\d+", s)], default=0))
    return d


def clean_name(s: str) -> str:
    s = re.sub(r"\s+", " ", s).strip()
    s = NAMES.get(s, s)
    s = re.sub(r"\b(EV|Ex\.? Vill?(age)?|Exempted Vill|Exempt Village|E\.?V\.?)$", "Exempted Village", s)
    return s.replace("Hts.", "Heights")


def mechanism(r) -> str:
    p = r.Purpose.lower()
    if re.search(r"^(repeal|reduction|millage reduction)|be repealed", p) or r.tax_cut:
        return "other"                                   # asks voters to lower or end a tax
    if "bond" in p or (r.Amount > 0 and r.longest > 10) or r.longest == 23 or re.match("combo.*(construct|renovat|building|facilit|field house)", p):
        return "bond"                                    # only bonds run longer than ten years; the upkeep levy of a state-aided building bond runs 23
    if "%" in r.FinalMillsPercent or 4228 <= r.row <= 4241 or r.share or r.row in (5347, 5353):
        return "income_tax"                              # August 2016, no rate: Sebring (Mahoning County: "1 per cent income tax") and Mississinawa Valley (asked again in November)
    return "income_tax" if "income tax" in p and not r.Mills > 3 else "property_tax"


def expected_ratio(d: pd.DataFrame) -> pd.Series:
    """Total votes over what the district's and the election day's other questions lead one to expect."""
    logt = np.log((d["For"] + d["Against"]).clip(lower=1)).mask(d["wrong"] != "")
    fit = pd.Series(logt.median(), index=d.index)
    for _ in range(25):                                  # median polish: robust to the very slips it looks for
        for by in ("place", "date"):
            fit += (logt - fit).groupby(d[by]).transform("median")
    return np.exp(logt - fit)


def load() -> pd.DataFrame:
    d = read()
    d["name"] = d["District"].map(clean_name)
    # In November 2020 Mason City asked nine times to lower a levy; the file calls these "Renew/Decrease".
    stated = pd.to_numeric(d["FinalMillsPercent"], errors="coerce")
    d["share"] = stated.between(0.001, 0.03) & d["month"].ge("2016-01-01")                   # .0075 stands for 0.75%, an income tax
    d["Mills"] = d["Mills"].where(d["Mills"] > 0, stated).mask(d["share"], (stated * 100).round(4))
    d["tax_cut"] = d["name"].eq("Mason City") & d["date"].eq("2020-11-03") & d["NewRenewal"].eq("Renew/Decrease")
    d["mech"] = [mechanism(r) for r in d.itertuples()]
    kind = d["NewRenewal"].str.lower().str.strip().map(KIND)
    again = d["Purpose"].str.contains(r"renewal|replacement|substitute", case=False) & (d["mech"] != "bond")
    kind = kind.mask(again, "renewal")
    kind = kind.where(d["mech"] != "bond", kind.fillna("new")).fillna("unknown")
    kind[d["mech"] == "other"] = "unknown"
    dollars, rate = d["Amount"].where(d["Amount"] > 0), d["Mills"].where(d["Mills"] > 0)
    fixed_sum = d["mech"].eq("property_tax") & dollars.notna()       # emergency levies raise a set sum each year
    bond, income = d["mech"].eq("bond"), d["mech"].eq("income_tax")
    unit = np.where(income | d["share"], "percent", "mills")
    title = d["Purpose"] + " (" + d["NewRenewal"].replace("", "not stated") + ")"
    title += dollars.map(lambda v: f", ${v:,.0f}" if pd.notna(v) else "")
    title += [f", {v:g} {u}" if pd.notna(v) else "" for v, u in zip(rate, unit)]
    title += d["Years"].map(lambda y: f", years: {y}" if y else "")

    county = d["County"].str.split(r"[/,;&]").str[0].str.strip().replace({"Lske": "Lake"})
    d["place"] = d["name"] + ", " + county                           # Ohio has several Perry, Green and Northwest Locals
    moved = d["date"].eq("2017-11-07") & (county + d["name"]).between("ShelbyF", "Wyandot~")
    copied = pd.Series([x in COPIED for x in zip(d["name"], pd.to_datetime(d["date"]).dt.strftime("%Y-%m-%d"))], d.index)
    d["wrong"] = np.select([moved, copied], ["belongs to the row before it", "is a copy of another row"], "")
    d["wrong"] = d["wrong"].mask(d["row"].isin(OFFICIAL), "is not the official count, " + d["row"].map(OFFICIAL).fillna(""))
    ratio = expected_ratio(d)
    odd = (ratio < 0.6) | (ratio > 2) | (d["wrong"] != "")
    ref = "levyresults.csv row " + d["row"].astype(str)
    typed = d["For"].map("{:.0f}".format) + "-" + d["Against"].map("{:.0f}".format)
    why = np.where(d["wrong"] != "", d["wrong"], "is " + ratio.map("{:.2f}".format) + " of the expected total")
    ref = ref.where(~odd, ref + ": typed count " + typed + " " + why)
    yes, no = d["For"].where(~odd), d["Against"].where(~odd)
    return pd.DataFrame({
        "source": "oh_osba", "source_ref": ref, "state": "OH", "date": d["date"], "gov_name": d["name"],
        "gov_type": "school_district", "county": county, "title": title,
        "mechanism": d["mech"],
        "purpose": np.where(d["Purpose"].str.contains(r"recre|cultural", case=False), "parks_culture", "schools"),
        "new_or_renewal": kind,
        "amount": dollars.where(bond | fixed_sum, rate),
        "amount_kind": np.select([bond & dollars.notna(), fixed_sum, income & rate.notna(), rate.notna() & ~bond],
                                 ["principal", "annual_levy", "rate_percent", "rate_mills"], "unknown"),
        "yes": yes, "no": no, "threshold": 50.0,
        "passed": computed_result(yes.fillna(0), no.fillna(0), pd.Series(50.0, index=d.index)), "passed_basis": "computed",
    })


if __name__ == "__main__":
    save("oh_osba", load(), public=False)
