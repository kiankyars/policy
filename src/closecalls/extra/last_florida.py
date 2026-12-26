"""Florida: local questions from the election sites of thirteen counties, 1990 to 2026.

Manatee, Pasco, St. Johns, Bradford, Columbia, Franklin, Gilchrist, Hendry, Highlands, Indian River, Nassau, Putnam and St. Lucie. An earlier list (fl_counties.py) reads
the November elections since 2014 from the site that most counties share, and took these thirteen county sites for closed. They are open. This list holds what that one and
fl_taxwatch.py do not have: the older elections, the November elections that were missing, and primaries, city and special elections.

Where the counts come from
--------------------------
last_florida_files.csv lists every file with its address, its county and the day of the election.
  Reports on the county sites      St. Lucie since 1990, Pasco and Bradford since 1996, Hendry and Putnam since 2000, Manatee 2004 to 2007
  Pages of enr.electionsfl.org     one page per county and election. The county sites link to most of them. For some of the November elections of 2014
                                   to 2022 no link was found. There the free numbers beside known pages were tried (Franklin, Highlands, Columbia, Gilchrist, St. Johns,
                                   and without success Indian River).
last_florida_votes.csv has one line for every local question since 1990, and for 8 older ones of St. Lucie, also for those left out and why. The counts of the reports were
typed in from them, those of the pages are read from the page by load(). check() looks every typed count up again in the text of its report. last_florida_second.csv has the
official counts of votes that finished lists already hold, and second() compares them.

Labels
------
The column "words" says what each label rests on. Most reports give only a short title. The words come from
  St. Lucie     a document of the elections office that repeats the local questions since 1962 with their counts, won and lost alike
  Hendry, Gilchrist, Columbia, Pasco, Nassau     sample ballots, a public notice, and the question as the school district showed it before the vote
  Putnam and Hendry, 2002      TaxWatch's list of the local taxes on the ballot in 2002, won or lost (https://aif.com/information/2002/otr021002.html)
  Highlands, 2014              TaxWatch's list of 2010 to 2020 (see fl_taxwatch.py)
  November 2026                TaxWatch's list of every local tax and bond of the day, won or lost (https://floridataxwatch.org)
  November 2000                the state constitution. It had every county vote on whether its county judges are appointed instead of elected (article V, section 10)
A question whose words were not found is left out, whoever won.

New or renewal follows the rule of fl_counties.py: a tax that takes the place of one about to end is a renewal. A tax that is raised while the old one still runs is new.
The question of Hendry's schools of 2008 moved 0.75 mill from buildings to running costs. The total stayed the same, so it is a renewal here.
Port St. Lucie, December 1990: one question on a tax of 0.25 mill for ten years and on bonds to be paid from it. It is a bond here.
The kinds are those of fl_counties.py: freeing new firms from the property tax is "other", a charter is "governance", and so is the way the county judges are chosen. The same
question on circuit judges is left out: each circuit has several counties (26.021), so one county holds only a part of its voters.
Nassau's page of November 2026 names no town for two charter questions. It is Hilliard: 975 ballots were cast on them, as in the race for Hilliard's town council on that page.

Threshold
---------
More than half, for every question of this list. A tie fails.
  bonds           "a majority of the votes cast" (Florida Statutes 100.281 and 100.201; constitution, article VII, section 12)
  school millage  "a majority of the electors participating in the election vote in favor" (1011.73)
  sales tax       "a majority of the electors of the county voting in a referendum" (212.055)
  hotel tax       "a majority of the electors voting on the question" (125.0104(6)(c))
  children's services councils   "a majority vote of those electors voting on the question" (125.901(1))
  county judges   "a majority of those voting in the jurisdiction of that county" (constitution, article V, section 10(b)(2))
  https://www.flsenate.gov/Laws/Statutes/2024/100.281, .../1011.73, .../212.055, .../125.0104, .../125.901 and .../26.021
  https://www.flsenate.gov/Laws/Constitution
A charter may ask for more than half for its own changes. That was not checked and touches only the kind "governance".

Known limits
------------
- Columbia, Franklin and Indian River have no older files of their own. Gilchrist's 16 old files hold only a placeholder picture. The older reports of Nassau, St. Johns and
  Highlands lie on a host that refuses programs. Manatee has 2004 to 2007 only. Indian River's page of November 2014 was not found.
- St. Lucie's reports of 1960 to 1989 are online too (141 files). They have not been read. The document of the elections office has about 70 local questions of those years.
- The reports print no "passed" or "failed" for a question. The result is worked out from the counts.
- Longboat Key lies in Manatee and Sarasota County. Only Manatee's part is at hand, so its five questions are left out.
- The page of Franklin of November 2026 was last changed on election night.
"""
from __future__ import annotations

import gzip
import re
import subprocess
import sys

import pandas as pd

from ..panel import load_votes
from ..schema import computed_result
from . import web
from .common import PRIVATE, PUBLIC, compare, save_extra
from .fl_counties import NO, YES, read_enr

DIR = web.DIR / "last_florida"
HERE = __file__.removesuffix(".py")
CODES = {"Bradford": "12007", "Columbia": "12023", "Franklin": "12037", "Gilchrist": "12041", "Hendry": "12051", "Highlands": "12055", "Indian River": "12061", "Manatee": "12081",
         "Nassau": "12089", "Pasco": "12101", "Putnam": "12107", "St. Johns": "12109", "St. Lucie": "12111"}


def tables() -> tuple[pd.DataFrame, pd.DataFrame]:
    return tuple(pd.read_csv(f"{HERE}_{n}.csv", dtype=str, keep_default_na=False) for n in ("files", "votes"))


def fetch() -> None:
    for r in tables()[0].itertuples():
        out = DIR / r.file
        if out.exists():
            continue
        try:
            if out.suffix != ".gz":
                web.get(r.url, out)
                continue
            page = web.get(r.url, out.with_suffix(""))
            out.write_bytes(gzip.compress(page.read_bytes(), mtime=0))
            page.unlink()
        except (web.Refused, ValueError) as e:
            print(r.file, "|", e)


def on_page(file: str, contest: str) -> tuple[int, int]:
    """Yes and no of a question on a page of enr.electionsfl.org. Two numbers joined by "+" are one question asked in two districts of a city: the parts are added."""
    found = {number: choices for number, _, choices in read_enr(DIR / file)}
    yes = no = 0
    for number in contest.split("+"):
        side = {k: [n for name, n in found[number] if rule.search(name)] for k, rule in (("yes", YES), ("no", NO))}
        if len(side["yes"]) != 1 or len(side["no"]) != 1:
            raise ValueError(f"{file} {number}: which choice is yes? {found[number]}")
        yes, no = yes + side["yes"][0], no + side["no"][0]
    return yes, no


def load() -> pd.DataFrame:
    votes = tables()[1]
    print("left out:", votes["leave_out"].replace("", pd.NA).value_counts().to_dict())
    q = votes[votes["leave_out"].eq("")].reset_index(drop=True)
    counts = [on_page(f, c) if c else (int(y), int(n)) for f, c, y, n in zip(q["file"], q["contest"], q["yes"], q["no"])]
    yes, no = (pd.Series(c, index=q.index) for c in zip(*counts))
    short = q["file"].str.replace(r"^enr/|\.html\.gz$", "", regex=True).str.replace("_20", " ").str[-70:]
    turn = (q.groupby(["county", "date"]).cumcount() + 1).astype(str)
    late = q["file"].eq("enr/FRA_4130.html.gz").map({True: " (page last changed on election night)", False: ""})
    ref = q["county"] + " " + q["date"] + " no. " + turn + ": " + short + q["contest"].map(lambda c: f" contest {c}" if c else "") + late
    return pd.DataFrame({
        "source": "last_florida", "source_ref": ref, "state": "FL", "date": q["date"], "gov_name": q["gov_name"], "gov_type": q["gov_type"], "district_kind": q["district_kind"].replace("", None),
        "county": q["county"], "title": q["title"], "mechanism": q["mechanism"], "purpose": q["purpose"], "new_or_renewal": q["new_or_renewal"], "amount": pd.to_numeric(q["amount"], errors="coerce"),
        "amount_kind": q["amount_kind"].replace("", "unknown"), "yes": yes, "no": no, "threshold": 50.0, "passed": computed_result(yes, no, 50.0), "passed_basis": "computed", "covers": q["county"].map(CODES)})


def check() -> None:
    """Are both counts of every typed question in the text of its report? Pictures of paper and old spreadsheets have no text and are listed."""
    typed = tables()[1][lambda d: d["contest"].eq("") & d["file"].ne("")]
    for r in pd.concat([typed, pd.read_csv(f"{HERE}_second.csv", dtype=str)]).itertuples():
        path = DIR / r.file
        if path.read_bytes()[:5] == b"%PDF-":
            text = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, errors="replace").stdout
        else:
            text = re.sub(r"<[^>]+>", " ", path.read_text(encoding="utf8", errors="replace"))
        numbers = set(re.findall(r"\d+", text.replace(",", "")))
        if not {r.yes, r.no} <= numbers:
            print("not in the text:", r.county, r.date, r.title[:60], r.yes, r.no, r.file[-60:])


def second() -> None:
    """The counties' own reports beside votes that finished lists have from elsewhere: last_florida_second.csv. Two of these lists are not passed on, so their pairs stay in data/interim."""
    t = pd.read_csv(f"{HERE}_second.csv", parse_dates=["date"])
    t = t.assign(state="FL", passed=t["yes"] > t["no"], source_ref=t["file"] + " : " + t["title"])
    lists = {n: pd.read_csv(f / f"{n}.csv.gz", parse_dates=["date"], dtype={"gov_id": str, "county": str}) for n, f in (("fl_counties", PUBLIC), ("fl_taxwatch", PRIVATE))}
    compare(lists["fl_counties"], t, "fl_counties_vs_last_florida")
    compare(lists["fl_taxwatch"], t, "fl_taxwatch_vs_last_florida", private=True)
    compare(load_votes(["landvote"]), t, "landvote_vs_last_florida")


if __name__ == "__main__":
    {"fetch": fetch, "build": lambda: save_extra("last_florida", load(), public=True), "check": check, "second": second}[sys.argv[1]]()
