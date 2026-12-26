"""West Virginia: county, school, and city levies, bonds and other local questions on the ballots of eleven statewide elections, 2012 and 2018 to 2026.

Votes. Every county reports to the Secretary of State's results site. For the ten primaries and general elections since May 2018 the state's page (https://sos.wv.gov/elections/
election-data/historical-election-results-and-turnout) links to results.enr.clarityelections.com, where each of the 55 counties has a file with all contests of its
ballot and the votes for every choice. For November 2012 the state's own database has them (https://apps.sos.wv.gov/elections/results/, file "county totals"; the
official counts are used). The same database has the elections of 2008 to 2017, but local questions only for November 2012. Every question in
the files has both counts, lost or won. Two questions that stood on a sample ballot are not in the files: the school levy of Calhoun County of November 2024 and the fire fee of
Rowlesburg of May 2024. May 2018 has no file for Wayne County (404).

Labels. The titles are the counties' own short names ("BOE LEVY", "Levy Question 1", "Brunch Bill"). wv_counties_votes.csv has one line per question with the
government, the kind, the purpose and the threshold, checked by hand; load() stops if a file holds a yes/no question without a line there. Whose levy it was, what for and how
much a year comes from the state's sample ballots of 2024 to 2026 (https://apps.sos.wv.gov/elections/, SampleBallots), from the orders that counties and school boards must print
in a newspaper (https://wvlegals.com) and from newspapers. Four school boards (Calhoun, Clay, Kanawha, Ohio) lay a levy of their own for the public library: it needs a majority
only. Questions are left out where no such source says whether the county or the school board asked, because the threshold depends on it, or what a yes would do, and where only
part of the county was asked. Column `amount` has the yearly sum of a levy or the principal of a bond where one of these sources prints it.

Threshold. W. Va. Code section 11-8-16 (https://code.wvlegislature.gov/11-8-16/): "If at least 60 percent of the voters cast their ballots in favor of the additional levy, the county
commission or municipality may impose the additional levy. If at least a majority of voters cast their ballot in favor of the additional levy, the county board of education may
impose the additional levy". Bonds need three fifths, but a county board of education needs a majority only (section 13-1-4, https://code.wvlegislature.gov/13-1-4/).
Charters, ordinances with fees, alcohol and cannabis are decided by a majority.

New or renewal. A levy ends after at most five years (section 11-8-16) and is then voted on again, and most titles do not say so. "Renewal" stands (1) where the title, the
choices, the ballot, the printed order or a newspaper says that the levy is renewed or continued, and (2) where the same government had won a levy for the same purpose in the six
years before, in this list or in a named newspaper (note "renewal by rule"). "New" stands where such a source says so, and for bonds. The source must be older than the count of
the votes. Papers do not report defeats and wins alike ("the first defeat of a renewal in 22 years"), so a later one would make the label depend on how the vote ended. Labels that
rest on a later paper only are unknown, and the note keeps what it said ("later paper"). An earlier levy that lost does not count. The rest is unknown, and most of these are
renewals too.

Whole governments. A school district is its county. Wheeling, Huntington, Nitro and Montgomery lie in two counties: column `joint` names the parts to be added.
"""
from __future__ import annotations

import csv
import io
import json
import sys
import zipfile

import pandas as pd

from ..geo import load_govs
from ..schema import computed_result
from . import web
from .common import save_extra

DIR = web.DIR / "wv_counties"
CLARITY = "https://results.enr.clarityelections.com/WV"
STATE = "https://apps.sos.wv.gov/elections/results/readfile.aspx?eid=13&type=StateCountyTotals&format=csv"
ELECTIONS = {"2018-05-08": 74487, "2018-11-06": 92360, "2020-06-09": 103231, "2020-11-03": 106210, "2022-05-10": 112674, "2022-11-08": 115844,
             "2024-05-14": 120641, "2024-11-05": 122766, "2026-05-12": 126209, "2026-11-03": 127496}
YES, NO = r"(?i)(?:for|yes|in favor)\b", r"(?i)(?:against|aganst|no)\b"
STATEWIDE = 20                                      # a title in more counties than this is a question of the whole state


def fetch() -> None:
    web.get(STATE, DIR / "totals_13.csv")
    for number in ELECTIONS.values():
        version = web.get(f"{CLARITY}/{number}/current_ver.txt", DIR / "clarity" / f"{number}_ver.txt").read_text().strip()
        settings = web.get(f"{CLARITY}/{number}/{version}/json/en/electionsettings.json", DIR / "clarity" / f"{number}_settings.json")
        for line in json.loads(settings.read_text(encoding="utf-8-sig"))["settings"]["electiondetails"]["participatingcounties"]:
            county, own, own_version = line.split("|")[:3]
            try:
                web.get(f"{CLARITY}/{county}/{own}/{own_version}/reports/summary.zip", DIR / "clarity" / f"{number}_{county}_{own}.zip")
            except ValueError as e:
                print(e)                            # one file is not there (Wayne, May 2018)


def choices() -> pd.DataFrame:
    """Every choice of every contest: date, county, title, choice, votes."""
    rows = []
    for date, number in ELECTIONS.items():
        for f in sorted((DIR / "clarity").glob(f"{number}_*_*.zip")):
            z = zipfile.ZipFile(f)
            for r in csv.DictReader(io.StringIO(z.read(z.namelist()[0]).decode("utf-8", "replace"))):
                rows.append((date, f.name.split("_")[1], r["contest name"], r["choice name"], r["total votes"]))
    d = pd.DataFrame(rows, columns=["date", "county", "title", "choice", "votes"])
    s = pd.read_csv(DIR / "totals_13.csv", dtype=str, keep_default_na=False)
    s = s[s["OfficialResults"].eq("Yes") & s["Type"].eq("County") & s["OfficeCode"].str.startswith("Z")]
    s = pd.DataFrame({"date": "2012-11-06", "county": s["CountyName"], "title": s["OfficeDescription"], "choice": s["Name"], "votes": s["Votes"].str.replace(",", "")})
    d = pd.concat([d, s], ignore_index=True)
    d["title"] = d["title"].str.replace(r"\s+", " ", regex=True).str.replace("(Vote For 1)", "", regex=False).str.strip()
    return d.assign(votes=d["votes"].astype(int), choice=d["choice"].str.strip())


def questions() -> pd.DataFrame:
    """Contests with one yes and one no, one line each, without the questions of the whole state."""
    d = choices()
    d = d.assign(yes=d["votes"].where(d["choice"].str.match(YES)), no=d["votes"].where(d["choice"].str.match(NO)))
    q = d.groupby(["date", "county", "title"], sort=False).agg(n=("votes", "size"), y=("yes", "count"), x=("no", "count"), yes=("yes", "sum"), no=("no", "sum")).reset_index()
    q = q[q["n"].eq(2) & q["y"].eq(1) & q["x"].eq(1)]
    return q[q.groupby(["date", "title"])["county"].transform("size") <= STATEWIDE]


def load() -> pd.DataFrame:
    labels = pd.read_csv(__file__.replace(".py", "_votes.csv"), sep="|", dtype=str, keep_default_na=False)
    q = questions().merge(labels, on=["date", "county", "title"], how="outer", indicator=True)
    odd = q[q["_merge"].ne("both")]
    if len(odd):
        raise ValueError(f"questions without a label, or labels without a question:\n{odd[['date', 'county', 'title', '_merge']].to_string()}")
    q = q[q["leave_out"].eq("")]
    g = load_govs()
    g = g[g["state"].eq("WV") & g["kind"].eq("school_district")]
    fips = {n.replace(" County Schools", ""): c for n, c in zip(g["name"], g["county_fips"])}
    q = q.assign(covers=q["county"].map(fips), ref=q["county"] + " County: " + q["title"], part=q["joint"].where(q["joint"].ne(""), q["county"] + q["title"]))
    how = {c: "first" for c in ("title", "county", "gov_type", "gov_name", "kind", "purpose", "new_or_renewal", "threshold", "amount")}
    q = q.groupby(["date", "part"], sort=False).agg(**{c: (c, h) for c, h in how.items()}, yes=("yes", "sum"), no=("no", "sum"), covers=("covers", "|".join), ref=("ref", " + ".join)).reset_index()
    need, amount = q["threshold"].astype(float), pd.to_numeric(q["amount"])
    return pd.DataFrame({
        "source": "wv_counties", "source_ref": q["date"] + " " + q["ref"], "state": "WV", "date": q["date"], "gov_name": q["gov_name"], "gov_type": q["gov_type"], "district_kind": None,
        "county": q["county"], "title": q["title"], "mechanism": q["kind"], "purpose": q["purpose"], "new_or_renewal": q["new_or_renewal"], "amount": amount,
        "amount_kind": q["kind"].map({"bond": "principal"}).fillna("annual_levy").where(amount.notna(), "unknown"),
        "yes": q["yes"].astype(int), "no": q["no"].astype(int), "threshold": need, "passed": computed_result(q["yes"], q["no"], need), "passed_basis": "computed", "covers": q["covers"]})


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    else:
        save_extra("wv_counties", load(), public=True)
