"""Morrow County, Ohio (Mount Gilead): local questions of November 2017 to November 2026.

Where the data come from
------------------------
The county's Board of Elections posts one official summary per election day on https://boe.morrowcountyohio.gov/new_page/index.php,
and for most days a second report by precinct. last_ohio_files.csv lists every file that is read, with its address. Two forms of
report are in use:

    2017 to 2020   two columns to a page. A question has a title, a line "Number of Precincts" and one line for each side.
    2021 to 2026   one column. A question has a title, a line "Vote For 1" and one line for each side. The report of November 2021
                   is printed by precinct: the parts are added up here.

The summaries of August 2022 and May 2023 are pictures of paper. Their questions were read by eye (last_ohio_typed.csv).

Two school votes also ran in Delaware County. Its official summaries hold the other part, which is added
(https://vote.delawarecountyohio.gov/data/pastresults/).

Labels
------
last_ohio_votes.csv has one line for every local question of these reports: whose vote it was, its kind, purpose, new or renewal, and
in the column "words" what the label rests on. The program stops if a question of a report is missing there, or the other way round.
A replacement, also one with an increase or a decrease, is a renewal, as everywhere in the study. The titles of November 2018 and
November 2021 do not say new or renewal. For these the label comes from the state's report of the same day (2018), or from older
reports in which the same tax was called a renewal or a replacement (2021). Where nothing older was found it is "unknown".

Needed share
------------
More than half of the votes, for every question here; a tie fails.
    taxes outside the ten-mill limit   Ohio Constitution, article XII, section 2; https://codes.ohio.gov/ohio-revised-code/section-5705.191
    school income tax                  https://codes.ohio.gov/ohio-revised-code/section-5748.03
    income tax of a village            https://codes.ohio.gov/ohio-revised-code/section-718.04
    bonds                              https://codes.ohio.gov/ohio-revised-code/section-133.18
    charge per parcel for 911          https://codes.ohio.gov/ohio-revised-code/section-128.35
    township zoning                    https://codes.ohio.gov/ohio-revised-code/section-519.11
    end of county zoning in a township https://codes.ohio.gov/ohio-revised-code/section-303.25
    sale of alcohol, by precinct       https://codes.ohio.gov/ohio-revised-code/section-4301.36

Known limits
------------
- A report of one county has only that county's voters. Votes of places that reach over the county line stay out of the list unless the
  other part was found too. They stand in the file of refused rows, with Morrow County's votes in source_ref, so that somebody
  who has the other part can add them.
- The fire tax of Canaan Township is not asked of the voters who live in the First Consolidated Fire District, two fifths to one half
  of the township. Its three votes are among the refused rows, too.
- The reports print no "passed" or "failed". The result is worked out from the counts.
"""
from __future__ import annotations

import re
import subprocess
import sys

import pandas as pd

from ..schema import RAW_COLUMNS, computed_result
from . import web
from .common import save_extra

DIR = web.DIR / "last_ohio"
HERE = __file__.removesuffix(".py")
RESULT = re.compile(r"\s{2,}[\d,]+(?:\s+[\d.]+ ?%)?\s*$")         # the end of a result line in the reports of 2017 to 2020
COUNT = re.compile(r"\s{2,}([\d,]+)(?=\s|$)")                     # the first number of a result line: all ways of voting together
SIDES = {"yes": ("FOR ", "YES "), "no": ("AGAINST ", "NO ")}


def table(name: str) -> pd.DataFrame:
    return pd.read_csv(f"{HERE}_{name}.csv", dtype=str, keep_default_na=False)


def fetch():
    for r in table("files").itertuples():
        web.get(r.url, DIR / r.file)


def text(path, *options) -> str:
    return subprocess.run(["pdftotext", "-layout", *options, path, "-"], capture_output=True, text=True, check=True).stdout


def side(lines: list[str], starts: tuple[str, ...]) -> int | None:
    """The count of the first line that begins with one of these words."""
    for line in lines:
        m = COUNT.search(line)
        if m and line.strip().upper().startswith(starts):
            return int(m[1].replace(",", ""))
    return None


def clean(title: str) -> str:
    """The title as printed, without the head of the page and without the names of people who asked for a liquor vote."""
    title = re.sub(r"^.*(?:Reporting \d+ +100\.00%|Cards Cast \d+ [\d.]+%|Registered Voters \d+|Num\. Report Precinct \d+)", "", title)
    title = re.sub(r"(SPEC ELECTION) - (?!BULLSEYE).*", r"\1", title)
    return re.sub(r"\s+", " ", re.sub(r"\bTotal\s*$", "", title)).strip()


def two_columns(path):
    """Reports of 2017 to 2020: (page, title, yes, no) for every question."""
    pages = text(path).count("\f")
    for page in range(1, pages + 1):
        for left in ("0", "306"):
            box = ("-f", str(page), "-l", str(page), "-x", left, "-y", "130", "-W", "306", "-H", "662")
            lines = [line for line in text(path, *box).splitlines() if line.strip()]
            starts = [i for i, line in enumerate(lines) if line.strip().startswith("Number of Precincts")]
            for start, end in zip(starts, starts[1:] + [len(lines)]):
                first = start
                while first and not RESULT.search(lines[first - 1]):
                    first -= 1
                yes, no = (side(lines[start:end], SIDES[s]) for s in ("yes", "no"))
                if yes is not None and no is not None:
                    yield page, clean(" ".join(lines[first:start])), yes, no


def one_column(path):
    """Reports of 2021 to 2026: (page, title, yes, no) for every question on every page where it stands."""
    for page, sheet in enumerate(text(path).split("\f"), 1):
        lines = [line.rstrip() for line in sheet.splitlines()]
        starts = [i for i, line in enumerate(lines) if re.match(r"\s*Vote For \d+$", line)]
        for start, end in zip(starts, starts[1:] + [len(lines)]):
            first = start
            while first and re.match(r" {2,5}\S", lines[first - 1]):
                first -= 1
            yes, no = (side(lines[start:end], SIDES[s]) for s in ("yes", "no"))
            if yes is not None and no is not None:
                yield page, clean(" ".join(lines[first:start])), yes, no


def questions() -> pd.DataFrame:
    """Every yes or no question of every summary, with its counts."""
    typed = table("typed")
    rows = [(r.date, r.file, int(r.page), r.printed, int(r.yes), int(r.no)) for r in typed.itertuples()]
    for r in table("files").itertuples():
        if r.county == "Morrow" and r.kind == "summary" and r.file not in set(typed["file"]):
            read = two_columns if r.date < "2021" else one_column
            rows += [(r.date, r.file, *q) for q in read(DIR / r.file)]
    d = pd.DataFrame(rows, columns=["date", "file", "page", "printed", "yes", "no"])
    d = d[~d["printed"].str.contains(r"^(?:\d+\. )?(?:State )?Issue \d", regex=True)]        # statewide questions
    return d.groupby(["date", "file", "printed"], sort=False).agg(page=("page", "min"), yes=("yes", "sum"), no=("no", "sum")).reset_index()


def load() -> pd.DataFrame:
    """The questions with their labels, in the study's columns."""
    d = questions().merge(table("votes"), on=["date", "printed"], how="outer", indicator=True, validate="1:1")
    if (d["_merge"] != "both").any():
        raise ValueError(f"no counterpart in the reports or in last_ohio_votes.csv: {d.loc[d['_merge'] != 'both', ['date', 'printed']].values.tolist()}")
    d = d[d["use"] != "out"].copy()
    d["source_ref"] = d["file"] + " p. " + d["page"].astype(int).astype(str) + ": " + d["printed"]
    part = d["use"] == "part"
    who = d["gov_name"].eq("Canaan Township").map({True: "the voters outside the fire district", False: "Morrow County's votes"})
    d.loc[part, "source_ref"] += "; partial: only " + who + " (" + d["yes"].astype(str) + "-" + d["no"].astype(str) + ")"
    for side_, more in (("yes", "more_yes"), ("no", "more_no")):
        d[side_] = (d[side_] + pd.to_numeric(d[more]).fillna(0)).mask(part)
    out = d.assign(
        source="last_ohio", state="OH", county="Morrow", threshold=50.0, title=d["printed"].str.replace(r"^\d+\s*(?:\.+|-)\s*", "", regex=True),
        district_kind=d["district_kind"].replace("", None), amount=pd.to_numeric(d["amount"]),
        passed=computed_result(d["yes"], d["no"], pd.Series(50.0, index=d.index)).astype("boolean").mask(part), passed_basis="computed")
    return out[[*RAW_COLUMNS, "covers"]].reset_index(drop=True)


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    elif sys.argv[1] == "build":
        save_extra("last_ohio", load(), public=True)
