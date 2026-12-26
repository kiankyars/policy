"""Reads the election reports that five Michigan counties (Clinton, Jackson, Lenawee, Muskegon, Saginaw) keep on their own pages, for mi_counties.py.

The counting programs of thirty years wrote these PDF files, in three forms:
  a line per answer      the label, then "Yes 1,234 56.7%" and "No 943 43.3%"; with several columns the last count is the total
  a line per precinct    the label, then the columns YES and NO, and a line TOTAL
  three lines per precinct (polling, absentee, both), with a line "Total" for all precincts at the end
A few files list every precinct by itself in the first form; there the precincts are added up by label.
Each question also carries a check: does the printed total equal what was read?
"""
from __future__ import annotations

import re
import subprocess
from functools import lru_cache
from pathlib import Path

_ = re.IGNORECASE
# lines that are never part of a label
NOISE = re.compile(r"(precincts? (report|count|complete|part)|precincts\b|times (cast|counted)|candidate\b|choice\b|(sub)?total|vote for|\(vote|registration|registered|reg\. voters|election day|av (poll|count)|"
                   r"early voting|absentee|spr host|run (time|date)|page\b|cumulative|summary (results |for )?|election summary|precinct report|official|unofficial|ballots\b|votes? percent|percent|vote count|undervotes|"
                   r"overvotes|under votes|over votes|cast votes|number of precincts|unresolved|rejected|write-?in|counted\b|voters?\b|county$|boards$|\d+\)$|with \d+ of|\d+ of \d+|\d{1,2}/\d{1,2}/\d{2,4}|"
                   r"[a-z]+ \d{1,2}, \d{4}|[-\d,. %/]+$)", _)


# a page's heading that ran into the label of its first question
HEAD = re.compile(r"^(num\. report precinct .*?100\.00%|[a-z]+ \d+ ?, \d{4} election - all results|.*\bno candidate filed)\s", _)


@lru_cache(maxsize=2)
def text(f: Path, *crop) -> list[str]:
    return subprocess.run(["pdftotext", "-layout", *map(str, crop), str(f), "-"], capture_output=True, text=True).stdout.replace("\f", "\n").splitlines()


def lines_of(f: Path) -> list[str]:
    lines = text(f)
    if any(re.search(r"Number of Precincts .*Number of Precincts", x) for x in lines):           # two columns on the page: read one after the other
        return [x for left in (0, 306) for x in text(f, "-x", left, "-y", 122, "-W", 306, "-H", 670)]    # below the page's heading
    return lines


def unofficial(f: Path) -> bool:
    return any("unofficial" in x.lower() for x in text(f))


def last_count(s: str) -> int | None:
    """The last whole number of a line that is not a percentage."""
    n = re.findall(r"(?<![\d.,])\d[\d,]*(?![\d.,]*\s?%)(?!\.\d)(?!\d)", s)
    return int(n[-1].replace(",", "")) if n else None


def tidy(run: list[str]) -> str:
    s = " ".join(re.sub(r"\s{3,}.*$", "", x) for x in run)                                       # precincts and percentages stand far to the right of a label
    s = re.sub(r"\s*-\s*non[- ]?partisan( party)?\b.*$|\(continued\.*\)|\s*-?\s*\(?vote for\b.*$", "", s, flags=_)
    return HEAD.sub("", re.sub(r"\s+", " ", s).replace("\ufb01", "fi").replace("\ufb03", "ffi")).strip(" .*-")


def by_answer(lines: list[str], one_line: bool = False) -> list[list]:
    """[label, yes, no, does the printed total agree? None if there is none]. A page can end between the label, Yes and No."""
    out, run, label, asked, got, total = [], [], "", "", {}, None
    for s in map(str.strip, lines):
        m = re.match(r"(yes|no)\b[\s.]*(?:NON\s+)?(?=\d)", s, _)
        if m:
            if not got and run:
                label, total = tidy(run[-1:] if one_line else run), None
            if not got:
                asked = label
            got[m[1].lower()] = last_count(s[m.end():])
            run = []
            if len(got) == 2:
                out.append([asked, got["yes"], got["no"], None if total is None else total == got["yes"] + got["no"]])
                got, label, total = {}, "", None
        elif not s or NOISE.match(s):
            if run:
                label, run, total = tidy(run[-1:] if one_line else run), [], None
            if re.match(r"(total( votes)?\b|cast votes)", s, _) and last_count(s) is not None:
                if label:
                    total = last_count(s)
                elif out and out[-1][3] is None:
                    out[-1][3] = last_count(s) == out[-1][1] + out[-1][2]
                got = {}                                                                         # one report leaves out a line of answers
        else:
            run.append(s)
    return out


def by_precinct(lines: list[str]) -> list[list]:
    """The same for tables with the columns YES and NO. A table that runs on to the next page repeats its columns, not its label. A question asked in a
    single precinct has no line of totals: then only the lines right below the columns count, for the ballot's words can follow, with numbers in them."""
    out, run, first, label, add, top = [], [], None, "", [0, 0], None

    def close(pair, good):
        out.append([label, *(pair if first == "yes" else pair[::-1]), good])

    for s in map(str.strip, lines):
        columns = re.fullmatch(r"(?:(?:jurisdiction|precinct|\s)*\s{2,})?(?:(yes)\s+no|(no)\s+yes)", s, _)
        numbers = re.match(r"(.*?)\s*\b(\d[\d,]*)\s+(\d[\d,]*)(?=$|\s+[^\s\d])", s) if not re.match(r"[a-z]+ \d+, \d{4}", s, _) else None
        if columns:
            if first and run and add != [0, 0]:
                close(top or add, None)
                add, top = [0, 0], None
            if first is None or run:
                label = tidy(run)
            first, run = (columns[1] or columns[2]).lower(), []
        elif first and numbers:
            pair = [int(numbers[i].replace(",", "")) for i in (2, 3)]
            if re.match("totals?", s, _):
                close(pair, add == pair)
                first, run, add, top = None, [], [0, 0], None
            else:
                add, run = [a + b for a, b in zip(add, pair)], []
        elif first and re.match("votes percent|percent", s, _) and add != [0, 0]:
            close(add, None)
            first, run, add, top = None, [], [0, 0], None
        elif re.match(r"percent|page \d+|((un)?official )?(results|canvass)\b|official|clinton county$|\w+ \d+, \d{4}|total", s, _):
            run = []
        elif s and not re.fullmatch(r"[-\s]+", s) and not re.match(r"votes? (percent|for)", s, _):
            run.append(s)
            if first and add != [0, 0]:
                top = top or add
    if first and add != [0, 0]:
        close(top or add, None)
    return out


def by_page(lines: list[str]) -> list[list]:
    """One question per page, its answers written upright above the columns: "Totals 1,175 472 1,647" is yes, no and both together. The label seldom says
    who asked, so the town is given too where only one voted. A long table runs over several pages. A school question can also have two tables, each with
    the voters of another ballot; these are added up."""
    out, voted, before = [], set(), ""
    for page in re.split(r"^\s*Run Date.*$", "\n".join(lines), flags=re.MULTILINE)[1:]:
        rows = [x.strip() for x in page.splitlines() if x.strip()]
        label, town = tidy(rows[:1]), ""
        voted, before = (voted if label == before else set()), label
        for x in rows:
            m = re.match(r"((?:City|Village) of [A-Za-z. ]+?|[A-Za-z. ]+? Township)(?:,| Precinct)", x)
            town = m[1] if m else town
            voted |= {(town, n) for n in re.findall(r"Precinct (\d+)", x) if town}
        answers = [x for x in rows if x in ("Yes", "No")]
        total = [re.findall(r"[\d,]+", x) for x in rows if re.match(r"Totals\s", x)]
        if answers == ["Yes", "No"] and total:
            yes, no, both = (int(x.replace(",", "")) for x in total[-1][:3])
            old = next((q for q in out if q[0] == label and q[4] and voted and not q[4] & voted), None)
            if old:
                old[1:] = old[1] + yes, old[2] + no, old[3] and both == yes + no, old[4] | voted
            else:
                out.append([label, yes, no, both == yes + no, voted])
            voted = set()
    towns = [{town for town, _n in q[4]} for q in out]
    return [[*q[:4], min(t) if len(t) == 1 else ""] for q, t in zip(out, towns)]


def questions(f: Path) -> list[list]:
    """[label, yes, no, does the printed total agree, the only town that voted] for each question of a report."""
    lines = lines_of(f)
    if any(re.match(r"\s*(Canvass Results|Official Canvass for Posting)", x) for x in lines[:6]):
        return by_page(lines)
    if any(re.fullmatch(r"\s*(jurisdiction|precinct|\s)*(yes\s+no|no\s+yes)\s*", x, _) for x in lines):
        return [[*q, ""] for q in by_precinct(lines)]
    by_place = any("Precinct Report" in x for x in lines[:12])
    read = by_answer(lines, one_line=by_place)
    if not by_place:
        return [[*q, ""] for q in read]
    added: dict[str, list] = {}
    for label, yes, no, good in read:                                                            # one block per precinct
        t = added.setdefault(label, [label, 0, 0, True, ""])
        t[1:4] = t[1] + yes, t[2] + no, t[3] and good
    return list(added.values())
