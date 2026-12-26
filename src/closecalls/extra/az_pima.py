"""Pima County, Arizona: local questions, 2010 to 2026, with official counts.

Votes. The county's elections office lists every election since 2010 at https://www.pima.gov/election-results. az_pima_files.csv holds one file of results
for each election (39 files; the presidential preference elections and the special elections for Congress have no local questions). The county changed its
programs often, so there are four readers: web pages (2010 to 2013), summary reports as PDF (2013 to 2014 and 2016 to 2026), tables by precinct with a
line of totals (2015 to 2017), and a list by precinct, question and way of voting (November 2014).

Coverage. Only voters of Pima County are in the counts. Questions of districts that reach into another county are left out (column left_out): the fire
districts of Avra Valley and Golder Ranch, and the vocational school district.

Threshold. More than half for every kind of question (the laws are listed in az_stifel.py). The county prints no result.

Kinds. As in az_stifel.py. A school budget override lets the district spend, and tax, above the state's limit for up to seven years:
levy_limit_override. The county's files name only the number of a question and mostly the place. az_pima_votes.csv says what was asked. The column
known_from tells where that comes from: "ballot" is the text on the ballot (in the county's official canvasses; for 2010 as printed by a local
broadcaster), "press" is a local newspaper or broadcaster, or the district's own site. An override that continues, extends or replaces an existing one is
a renewal; one whose ballot text names no existing one is new; if the text was not seen and the press does not say, it is unknown. Six renewals were
found with a second web search: Altar Valley 2012 to 2014 (the district writes that its 10% override was approved in 2002 and again in 2008, 2014 and
2019), Catalina Foothills 2013 (both last approved in 2008, says the Arizona Daily Star) and Continental 2015 (its 15% override of 2011
ran for seven years, so it was still in force). Sahuarita 422 of 2014 stays unknown: only pages from after the vote say that it was to renew an override, and because it lost.

Corrections (columns right_yes and right_no). The summary of November 2020 shows a few hundred votes for Propositions 484 and 485, where the official
canvass shows 19,991 and 23,223. The canvass is used for these two:
https://oldcms.pima.gov/UserFiles/Servers/Server_6/File/Government/elections/Election%20Results%20and%20Information/OFFICIAL%20CANVASS_GENERAL.pdf
"""
from __future__ import annotations

import csv
import html
import re
import subprocess
import sys

import pandas as pd

from ..schema import computed_result
from . import web
from .common import save_extra

DIR = web.DIR / "az_pima"
HERE = __file__.removesuffix(".py")
YES = re.compile(r"\b(yes|for)\b", re.I)
NO = re.compile(r"\b(no|against)\b", re.I)
QUESTION = re.compile(r"PROP|PORP|QUESTION|SCHOOL DISTRICT", re.I)          # not the judges
STATEWIDE = re.compile(r"PROPOSITION ?[1-3]\d\d", re.I)              # a number alone, with no place


def fetch():
    for r in pd.read_csv(f"{HERE}_files.csv").itertuples():
        web.get(r.url, DIR / r.file)


def _number(text: str) -> int:
    return int(text.replace(",", ""))


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def _web_page(file) -> dict[str, dict[str, int]]:
    """2010 to 2013: a table row for each answer, with the total next to last and the percent last."""
    out, title = {}, None
    for row in re.findall(r"(?is)<tr[^>]*>(.*?)</tr>", file.read_text(encoding="cp1252", errors="replace")):
        cells = [c for c in (_clean(re.sub(r"<[^>]+>", " ", c)) for c in re.findall(r"(?is)<t[dh][^>]*>(.*?)</t[dh]>", row)) if c]
        if len(cells) == 1:
            title = cells[0]
        elif cells and re.fullmatch(r"[\d.]+ ?%", cells[-1]) and title:
            out.setdefault(title, {})[cells[0]] = _number(cells[-2])
    return out


def _report(file) -> dict[str, dict[str, int]]:
    """A summary report as PDF. The name of the question stands above "Vote For 1" or, until 2014, above "Number of Precincts". The two answers follow, yes
    first, each with its total first or, until 2014, last. Long answers are broken around their count, so the counts are taken by their order."""
    lines = subprocess.run(["pdftotext", "-layout", file, "-"], capture_output=True, text=True, check=True).stdout.splitlines()
    out: dict[str, dict[str, int]] = {}
    title, above, words, counts = None, [], "", []
    for line in map(_clean, [*lines, ""]):
        if re.fullmatch(r"\(?vote for\)? \d+", line, re.I):
            start = next((i for i, x in enumerate(above) if QUESTION.search(x)), len(above) - 1)
            title, above, words, counts = " ".join(above[start:]), [], "", []
        elif line.startswith("Number of Precincts") and above:
            title, above, words, counts = re.sub(r" *\(Vote for 1\)$", "", above[-2] if len(above) > 1 else above[-1]), [], "", []
        elif title and (not line and counts or re.match(r"Total Votes? ?Cast|Total \.|Over ?votes|RESULTS FINAL", line, re.I)):
            if len(counts) == 2 and (yes := YES.search(words)) and (no := NO.search(words)) and yes.start() < no.start():
                out.setdefault(title, dict(yes=counts[0], no=counts[1]))
            title = None
        elif title and re.match(r"(Precincts Reporting|Vote For|Times|Total Votes|Number Of Under|RUN DATE.*|file:.*|.*Page) ", line):
            continue
        elif title and (m := re.match(r"(.*?)[ .]*\b(\d[\d,]*)((?: [\d,.]+)*)( ?%)?$", line)):
            words += f" {m[1]}"
            counts.append(_number(m[3].split()[-2] if m[4] and len(m[3].split()) > 1 else m[2]))
        elif title:
            words += f" {line}"
        else:
            above = [*above, line] if line else []
    return out


def _table(file) -> dict[str, dict[str, int]]:
    """2015 to 2017: a line for each precinct and one with the totals, a column for each answer. The question is in the first line, the answer above the
    first precinct.
    In 2017 the first line has only the place, so the place's second question is called "... (2)", and so on."""
    with open(file, encoding="utf-8-sig", errors="replace", newline="") as f:
        rows = [r for r in csv.reader(f) if len(r) > 6 and any(c.strip() for c in r)]
    start = next(i for i, r in enumerate(rows) if r[3].strip() == "VOTERS")
    total = next(r for r in rows if r[2].strip() == "COUNTY TOTALS")
    out: dict[str, dict[str, int]] = {}
    for i in range(6, len(total)):
        if not rows[0][i] or not total[i].strip():
            continue
        if sum(_number(r[i]) for r in rows[start + 1:] if r is not total and r[i].strip()) != _number(total[i]):
            raise ValueError(f"{file}: the precincts do not add up for {rows[0][i]}")
        title, answer = _clean(rows[0][i]), _clean(rows[start][i])
        names = [title, *(f"{title} ({n})" for n in range(2, 9))]
        out.setdefault(next(n for n in names if answer not in out.get(n, {})), {})[answer] = _number(total[i])
    return out


def _lines(file) -> dict[str, dict[str, int]]:
    """November 2014: a line for each precinct, question, answer and way of voting. The totals stand under "Election Total"."""
    out: dict[str, dict[str, int]] = {}
    with open(file, encoding="cp1252", errors="replace", newline="") as f:
        for r in csv.reader(f):
            if len(r) >= 8 and r[0] == "Election Total" and r[6] == "Total":
                out.setdefault(_clean(r[1]), {})[_clean(r[4])] = int(r[7] or 0)
    return out


READERS = {"htm": _web_page, "pdf": _report, "csv": _table, "txt": _lines}


def questions(file: str) -> dict[str, tuple[int, int]]:
    """Every question of a file that has one yes and one no, but those about judges."""
    out = {}
    for title, votes in READERS[file.rsplit(".", 1)[1]](DIR / file).items():
        yes, no = ([n for a, n in votes.items() if rx.search(a)] for rx in (YES, NO))
        if len(yes) == len(no) == 1 and (QUESTION.search(title) or file.startswith("2017")):
            out[title] = (yes[0], no[0])
    return out


def load() -> pd.DataFrame:
    found = [dict(file=r.file, date=r.date, question=q, yes=yes, no=no)
             for r in pd.read_csv(f"{HERE}_files.csv").itertuples() for q, (yes, no) in questions(r.file).items() if not STATEWIDE.fullmatch(q)]
    d = pd.DataFrame(found).merge(pd.read_csv(f"{HERE}_votes.csv"), on=["file", "question"], how="outer", indicator="where")
    if (d["where"] != "both").any():
        raise ValueError(f"not in both the county's files and the list of questions:\n{d.loc[d['where'] != 'both', ['file', 'question', 'where']]}")
    d = d[d.left_out.isna()].copy()
    for side in ("yes", "no"):
        d[side] = d[f"right_{side}"].fillna(d[side]).astype(int)
    d["amount_kind"] = d.mechanism.map({"bond": "principal", "sales_tax": "rate_percent"}).fillna("annual_levy").where(d.amount.notna())
    return d.assign(source="az_pima", source_ref=d.file + ": " + d.question, state="AZ", county="Pima", covers="04019", threshold=50.0,
                    passed=computed_result(d.yes, d.no, 50.0), passed_basis="computed")


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    else:
        save_extra("az_pima", load(), public=True)
