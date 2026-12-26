"""Michigan: readers for the counties' reports of last_michigan.py. Each gives one line per question with yes and no: (page, label, yes, no, printed total or None)."""
from __future__ import annotations

import html
import re
import subprocess
from pathlib import Path

from bs4 import BeautifulSoup

_ = re.IGNORECASE
Line = tuple[int, str, int, int, int | None]


def text(f: Path, *how: str) -> str:
    return subprocess.run(["pdftotext", *(how or ("-layout",)), str(f), "-"], capture_output=True, text=True).stdout


def one(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def number(s: str) -> int:
    return int(s.replace(",", ""))


# ---- Barry 2012-2017: a summary in two columns, printed by the older counting machines
def _words(f: Path):
    for page in text(f, "-bbox").split("<page ")[1:]:
        width = float(re.search(r'width="([\d.]+)"', page)[1])
        yield width, [(float(x), float(y), html.unescape(t)) for x, y, t in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)"[^>]*>(.*?)</word>', page)]


def _lines(words) -> list[list]:
    rows: dict[int, list] = {}
    for x, y, t in words:
        rows.setdefault(round(y / 4), []).append((x, y, t))
    out: list[list] = []
    for k in sorted(rows):
        if out and abs(out[-1][0][1] - rows[k][0][1]) < 3:
            out[-1] += rows[k]
        else:
            out.append(list(rows[k]))
    return [sorted(r) for r in out]


def gems(f: Path) -> list[Line]:
    out = []
    for page, (width, words) in enumerate(_words(f), 1):
        top = max([r[0][1] for r in _lines(words) if [t for _x, _y, t in r][:2] == ["Registered", "Voters"]] or [0])
        body = [w for w in words if w[1] > top + 3]                           # below the heading of the page
        for column in ([w for w in body if w[0] < width / 2 - 8], [w for w in body if w[0] >= width / 2 - 8]):
            before, label, votes, total = "", "", {}, None
            for r in _lines(column):
                s = " ".join(t for _x, _y, t in r)
                if m := re.match(r"(YES|NO) ([\d,]+)( |$)", s, _):
                    votes[m[1].upper()] = number(m[2])
                    if len(votes) == 2:
                        out.append((page, label, votes["YES"], votes["NO"], total))
                        votes, total = {}, None
                elif s == "Total":                                            # the line above it is the name of the question
                    label, votes, total = before, {}, None
                elif m := re.match(r"Total Votes ([\d,]+)", s):
                    total = number(m[1])
                before = s
    return out


# ---- Barry 2017-11: only the table of precincts of those machines, one question to a page
def gems_table(f: Path) -> list[Line]:
    out = []
    for page, s in enumerate(text(f).split("\f"), 1):
        m = re.search(r"\n +Total +\d+(?: +\d+)?(?: +-)? +(?:0 +)?\d+ +(\d+) +(\d+) +[\d.]+% +(\d+) +[\d.]+%", s)
        head = re.search(r"All Races\s*\n(.*)\n", s)
        if m and head:
            out.append((page, one(head[1]).replace("TURN OUT ", ""), int(m[2]), int(m[3]), int(m[1])))
    return out


# ---- Barry since 2018, Lapeer since 2021: "Election Summary Report"
def _last(s: str) -> int | None:
    """The last whole number of a line that is no percentage: the column Total."""
    n = re.findall(r"(?<![\d.,])\d[\d,]*(?![\d.,]*\s?%)(?!\.\d)(?!\d)", s)
    return number(n[-1]) if n else None


def summary(f: Path) -> list[Line]:
    out: list[list] = []
    run: list[str] = []                                                       # lines that may belong to the name of the next question
    page, label, votes = 0, None, {}
    for s in map(one, text(f).replace("\f", "\n").splitlines()):
        if m := re.match(r"Page: (\d+) of", s):
            page = int(m[1])
        elif not s:
            continue
        elif (m := re.match(r"(yes|no)\b[ .]*(?=\d)", s, _)) and label is not None:
            votes[m[1].lower()] = _last(s.split("*")[0])
            run = []
            if len(votes) == 2:
                out.append([page, label, votes["yes"], votes["no"], None])
        elif s.startswith("Total Votes"):
            if len(votes) == 2 and out[-1][4] is None:
                out[-1][4] = _last(s)
            run = []
        elif re.match(r"(Precincts Reported|Times Cast|Candidate\b|Total\b|Election Day|Absentee|AV Counting)", s):
            if "(Vote" in " ".join(run):
                label, votes = " ".join(run).split("(Vote")[0].strip(), {}
            run = []
        elif re.match(r"(Voters Cast|Registered Voters|Ballots Cast|Summary for|(UN)?OFFICIAL RESULTS)", s) or re.search(r"\d$", s) and "(Vote" not in s:
            run = []
        else:
            run.append(s)
    return [tuple(r) for r in out]


# ---- the table of precincts that belongs to it, "Statement of Votes Cast"
def table(f: Path) -> list[Line]:
    out: dict[str, Line] = {}
    label, first = None, None
    for page, s in enumerate(text(f).split("\f"), 1):
        lines = [x for x in map(one, s.splitlines()) if x]
        head = " ".join(lines[1:6])
        if "(Vote for" in head:
            label, first = head.split("(Vote for")[0].strip(), None
        if label and first is None:
            yes, no = re.search(r"\bYes\b", s, _), re.search(r"\bNo\b(?!\.)", s, _)
            first = None if not (yes and no) else "yes" if yes.start() < no.start() else "no"
        for x in lines if label and first else ():
            if m := re.search(r"County(?: -)? Total ([\d,]+) ([\d,]+) ([\d,]+)$", x):
                a, b, total = map(number, m.groups())
                out[label] = (page, label, *((a, b) if first == "yes" else (b, a)), total)       # the last such line is the whole county
    return list(out.values())


# ---- Calhoun: one page of the county's own site per election. The columns differ from year to year; the total is always the last number of an answer
def calhoun(f: Path) -> list[Line]:
    lines = [x for x in map(one, BeautifulSoup(f.read_bytes().decode("utf8", "replace"), "lxml").get_text("\n").splitlines()) if x]
    out, label = [], ""

    def votes(i: int) -> tuple[int | None, int]:
        n = None
        while i < len(lines) and re.fullmatch(r"[\d,]+|[\d.]+ ?%", lines[i]):
            n = n if "%" in lines[i] else number(lines[i])
            i += 1
        return n, i

    for i, s in enumerate(lines):
        if re.search(r"^\d+ out of \d+ reported|% Reported$", s):
            j = next((k for k in range(i, max(i - 5, 0), -1) if re.match(r"\d+ Positions?$", lines[k])), i)
            label = lines[j - 1]
        elif s == "Choice":
            label = lines[i - 1].removesuffix(" \u2014 vote results")
        elif s.lower() == "yes":
            yes, k = votes(i + 1)
            no = votes(k + 1)[0] if k < len(lines) and lines[k].lower() == "no" else None
            if yes is not None and no is not None:
                out.append((0, label, yes, no, None))
    return out


# ---- Montcalm since 2018: "Cumulative Results Report"
HEADING = re.compile(r"^(Cumulative Results|Montcalm County, M|Run (Time|Date)|Unoff\w+ |Unofficial$|Election Night|Results$|Precincts Reporting|Registered Voters|[\d,]+ of [\d,]+|\*\*\*)"
                     r"|\bPage \d+\b|Precincts Reporting|Registered Voters|= *\d+\.\d+ ?%|\bElection\b.*\d{4}$|\d{1,2}/\d{1,2}/\d{4}$", _)
ENDING = re.compile(r"( - (nonpartisan( party)?|no party declaration))?( polling places)?( voters)?( election day)?$", _)


def cumulative(f: Path) -> list[Line]:
    out, before, label, votes = [], [], "", {}
    for page, sheet in enumerate(text(f).split("\f"), 1):
        for s in filter(None, map(one, sheet.splitlines())):
            if s.startswith("Choice"):
                label = " ".join(b for b in before if not re.match(r"Precincts Voters|Counted Total|[\d,]+ [\d,]+ [\d.]+ ?%", b))
                before, votes = [], {}
            elif m := re.match(r"(Yes|No)\b.*?([\d,]+) [\d.]+ ?%$", s, _):
                votes[m[1].lower()] = number(m[2])
            elif m := re.match(r"Cast Votes:.*?([\d,]+) [\d.]+ ?%$", s):
                if len(votes) == 2:
                    out.append((page, ENDING.sub("", label).strip(), votes["yes"], votes["no"], number(m[1])))
                before, votes = [], {}
            elif re.match(r"Undervotes|Overvotes|Invalid Votes|Unresolved|Run Date", s) or re.search(r"\bPage \d", s):
                before = []
            elif not HEADING.search(s):
                before.append(s)
    return out


# ---- Montcalm 2004-2017: pages "Summary Report", printed by the older machines. They print no total, but the share of each answer, which must fit.
def summary_page(f: Path) -> list[Line]:
    soup = BeautifulSoup(f.read_text(encoding="utf8", errors="replace"), "lxml")
    lines = [one(s) for part in soup.find_all("div", class_=re.compile("fr-view")) for s in part.get_text("\n").splitlines()]
    out, before, label, votes = [], [], "", {}
    for s in filter(None, lines):
        dots = re.match(r"(.*?)(?:\. ?){2,}\s*([\d,]+)(?: +([\d.]+))?$", s)
        if s.lower().startswith("vote for"):
            label, before, votes = " ".join(before), [], {}
        elif dots or re.search(r"(\. ){3}", s):
            before = []
            if not dots:
                continue
            if dots[1].strip(" .").upper() in ("YES", "NO"):
                votes[dots[1].strip(" .").upper()] = (number(dots[2]), float(dots[3] or 0))
            if len(votes) == 2:
                (yes, share), (no, _rest) = votes["YES"], votes["NO"]
                if yes + no and abs(100 * yes / (yes + no) - share) > 0.006:
                    raise ValueError(f"{f}: {label}: {yes} to {no} is not {share}%")
                out.append((0, label, yes, no, None))
                votes = {}
        elif not s.startswith(("(WITH", "****")):
            before.append(s)
    return out


def grand_traverse(f: Path) -> list[Line]:
    """Grand Traverse, 2006 to 2014: a label, then "Total Votes", "YES" and "NO", each with its number.
    A page break prints the last lines of the page before once more; such a doubled count is dropped."""
    out, label, total, yes = [], "", None, None
    for page, sheet in enumerate(text(f).split("\f"), 1):
        for line in map(str.strip, sheet.splitlines()):
            if m := re.match(r"Total Votes\s+([\d,]+)$", line):
                total = number(m[1])
            elif m := re.match(r"YES\s+([\d,]+)\s+[\d.]+\s?%$", line):
                yes = number(m[1])
            elif m := re.match(r"NO\s+([\d,]+)\s+[\d.]+\s?%$", line):
                new = yes is not None and total == yes + number(m[1])
                if new and (not out or out[-1][2:] != (yes, number(m[1]), total)):
                    out.append((page, label, yes, number(m[1]), total))
                total = yes = None
            elif re.search(r"[A-Za-z]{3}", line) and not re.match(r"Total\b|Times Counted|Number of Prec|Precincts Rep|Page|Date|Time|.*\d\s?%$", line):
                label = line
    return out
