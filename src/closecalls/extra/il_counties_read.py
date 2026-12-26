"""Readers for the files of il_counties. Each gives one tuple per question with a yes and a no:

(item, words, yes, no)   item: how the question is found again in its file (line, contest number, row); words: all that the file prints about it
"""
from __future__ import annotations

import csv
import html
import io
import json
import re
import subprocess
import zipfile

import openpyxl
from bs4 import BeautifulSoup

_ = re.IGNORECASE
YES, NO = re.compile(r"\W*(yes|for|si|s\S)\b", _), re.compile(r"\W*(no|against)\b(?! candidate)", _)
JUDGE = re.compile(r"\bretain(ed)?\b|retention|\bjudge\b|be continued in office", _)


def squeeze(e) -> str:
    return re.sub(r"\s+", " ", e.get_text(" ")).strip() if e is not None else ""


def number(s) -> int:
    return int(re.sub(r"\D", "", str(s).split(".")[0]) or 0)


def lines_of(path) -> list[str]:
    """The lines of a PDF (as its text stands on the page) or of a web page that holds plain text."""
    if path.suffix == ".pdf":
        text = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, check=True).stdout.decode("utf8", "replace")
    else:
        text = html.unescape(re.sub(r"<[^>]+>", "", path.read_text("utf8", "replace")))
    return [x.replace("\xa0", " ").rstrip() for x in text.replace("\f", "\n").split("\n")]


def clarity(path) -> list[tuple]:
    """Clarity election sites: summary.csv in a zip, one line per answer. One name can stand over several questions; then yes and no alternate.
    Some of Sangamon County's elections have no such file; there the site's own summary.json is read. Item: line, or key of the contest."""
    if path.suffix == ".json":
        rows = [(c["K"], c["C"], dict(zip([str(x).strip().upper() for x in c["CH"]], c["V"]))) for c in json.loads(path.read_bytes())]
        return [(k, name, v["YES"], v["NO"]) for k, name, v in rows if set(v) == {"YES", "NO"}]
    z = zipfile.ZipFile(path)
    raw = z.read(z.namelist()[0])
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252")
    contests: dict[str, list[dict]] = {}
    for r in csv.DictReader(io.StringIO(text)):
        r = {k.strip().lower(): v for k, v in r.items() if k}
        contests.setdefault(r["contest name"].strip(), []).append(r)
    out = []
    for name, rows in contests.items():
        yes, no = ([r for r in rows if rx.match(r["choice name"])] for rx in (YES, NO))
        if yes and len(yes) == len(no) and len(rows) == 2 * len(yes):
            out += [(y["line number"], name, number(y["total votes"]), number(n["total votes"])) for y, n in zip(yes, no)]
    return out


def kane(path) -> list[tuple]:
    """Kane County: one page per election, one block per contest. In a primary the last block of a question holds the ballots of all parties."""
    out = []
    for c in BeautifulSoup(path.read_bytes(), "lxml").select("div.c"):
        cells = [[squeeze(x) for x in tr.find_all(["td", "th"])] for tr in c.select("table.results tr")]
        votes = {r[0].upper(): number(r[1]) for r in cells if len(r) > 1 and r[0].upper() in ("YES", "NO")}
        if set(votes) == {"YES", "NO"}:
            out.append((c.get("c"), squeeze(c.find("h2")), votes["YES"], votes["NO"]))
    return out


_Y = re.compile(r"^\s*\W{0,3}(YES|FOR|Yes|For)\b[ .\d]*?[ .]{2,}\s*([\d,]+)(\s|$)")
_N = re.compile(r"^\s*\W{0,3}(NO|AGAINST|No|Against)\b[ .]*?[ .]{2,}\s*([\d,]+)(\s|$)")
_SKIP = re.compile(r"^\s*(\(?WITH \d+ OF|\(?VOTE FOR|VOTES?\s+PERCENT|\(?\d+ OF \d+|$)|PRECINCTS? COUNTED|Vote For", _)
_STOP = re.compile(r"(\. ){3,}|\.{4,}|Over ?Votes|Under ?Votes|^\s*Total|\d+\.\d\d\s*$|PAGE\s*\d|RUN DATE|REPORT-EL|%\s*$", _)


def summary(path) -> list[tuple]:
    """Printed totals of ES&S machines: some lines of title, then "YES . . . 123" and "NO . . . 456". Item: the line of the yes."""
    lines, out = lines_of(path), []
    for i, line in enumerate(lines):
        yes = _Y.match(line)
        j = next((k for k in range(i + 1, min(i + 4, len(lines))) if lines[k].strip()), None)
        no = _N.match(lines[j]) if yes and j else None
        if not no:
            continue
        k, words = i - 1, []
        while k >= 0 and _SKIP.search(lines[k]):
            k -= 1
        while k >= 0 and lines[k].strip() and not _STOP.search(lines[k]) and len(words) < 14:
            if not _SKIP.search(lines[k]):
                words.append(lines[k].strip())
            k -= 1
        out.append((i + 1, " ".join(reversed(words)), number(yes[2]), number(no[2])))
    return out


def platinum(path) -> list[tuple]:
    """platinumelectionresults.com: government, election, then one card per question. Item: the card."""
    out, gov = [], ""
    for e in BeautifulSoup(path.read_bytes(), "lxml").find_all(["h1", "div"]):
        if e.name == "h1":
            gov = squeeze(e)
        elif "card" in (e.get("class") or []) and e.find("h3"):
            votes = {}
            for d in e.select("div.d-flex"):
                c = [squeeze(x) for x in d.find_all("div", class_="can-line", recursive=False)]
                if len(c) >= 3 and c[1].upper() in ("YES", "NO"):
                    votes[c[1].upper()] = number(c[2])
            if set(votes) == {"YES", "NO"}:
                out.append((len(out) + 1, f"{gov} | {squeeze(e.find('h3'))}", votes["YES"], votes["NO"]))
    return out


def election_stats(path) -> list[tuple]:
    """The databases of Peoria, Macoupin and Hancock Counties: one list of questions for all years. Item: the number of the question."""
    out = []
    for tr in BeautifulSoup(path.read_bytes(), "lxml").select("tr.election_item"):
        yes, no = (tr.select_one(f"tr.{k} td.number") for k in ("Yes", "No"))
        q = tr.select_one(".display_question")
        words = f"{tr.select_one('td.year')['data-sort']} | {squeeze(tr.select_one('.bq_location'))} | {squeeze(tr.select_one('.bq_types'))} | {squeeze(q)}"
        out.append((re.sub(r"\D", "", q.find("a")["href"]), words, number(squeeze(yes)), number(squeeze(no))))
    return out


def cook(path) -> list[tuple]:
    """The Cook County Treasurer's workbook of referendums. Item: the row of the sheet."""
    rows = list(openpyxl.load_workbook(path, data_only=True, read_only=True).worksheets[0].iter_rows(values_only=True))
    at = {str(name).strip(): i for i, name in enumerate(rows[0])}
    parts = ["Taxing District", "Question Type", "Election Date", "Passed?", "Affected Areas", "Brief Description", "Full Question"]
    return [(n, " | ".join(re.sub(r"\s+", " ", str(r[at[p]])).strip() for p in parts), number(r[at["Yes"]]), number(r[at["No"]]))
            for n, r in enumerate(rows[1:], 2) if r[at["Yes"]] is not None]


_YES = re.compile(r"^\s*YES\b(\s*-?\s*\(\w[\w -]*\))?[ .]*\s([\d,]+)(\s+[\d.]+%?)?\s*$", _)
_NO = re.compile(r"^\s*N[O0]\b(\s*-?\s*\(\w[\w -]*\))?[ .]*\s([\d,]+)(\s+[\d.]+%?)?\s*$", _)
_ABOVE = re.compile(r"Ballots Cast:|^\s*N[O0]\b[^a-z]*[\d,]+\s*$|^[^a-z]{4,}\s[\d,]{1,9}\s*$|\((REP|DEM|IND|NON|GRN|LIB|NP)\)\s+[\d,]+$")


def st_clair(path) -> list[tuple]:
    """St. Clair County's abstracts: a line with the place, the question in full, YES and NO. Item: the line of the yes."""
    lines, out, place = lines_of(path), [], ""
    for i, line in enumerate(lines):
        if re.match(r"\s*Precincts Reporting", line):
            place = next((x.strip() for x in reversed(lines[:i]) if x.strip()), "")
        yes = _YES.match(line)
        j = next((k for k in range(i + 1, len(lines)) if lines[k].strip()), None)
        no = _NO.match(lines[j]) if yes and j else None
        if not no:
            continue
        k, words = i - 1, []
        while k >= 0 and len(words) < 16 and not _ABOVE.search(lines[k]):
            if lines[k].strip():
                words.append(lines[k].strip())
            k -= 1
        out.append((i + 1, f"{place} | {' '.join(reversed(words))}", number(yes[2]), number(no[2])))
    return out


def rock_island(path) -> list[tuple]:
    """Rock Island County: one table of precincts per contest, YES and NO in the last two columns, a line "Total". Item: the page."""
    out = []
    text = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, check=True).stdout.decode("utf8", "replace")
    for p, page in enumerate(text.split("\f"), 1):
        lines = page.split("\n")
        head = next((i for i, x in enumerate(lines) if re.search(r"\bReg\.?\s.*\bYES\b", x, _)), None)
        total = [x for x in lines[head or 0:] if re.match(r"\s*total\b", x, _)]
        if head is None or not total:
            continue
        n = [number(x) for x in re.findall(r"(?<![\d.])\d[\d,]*(?![\d.]*%)(?![\d.])", total[-1])]
        words = [re.sub(r"\s+", " ", re.sub(r"(Date|Time|Page):\S+( of \d+)?", "", x)).strip() for x in lines[:head]]
        if len(n) > 1:
            out.append((p, " ".join(w for w in words if w), n[-2], n[-1]))
    return out


def _title(lines, left, right) -> str:
    """The words above a pair of columns. Two contests can stand side by side, so a line is cut where it has wide gaps."""
    out = []
    for x in lines:
        parts = [(m.start(), m.end(), m[0]) for m in re.finditer(r"\S+(?: \S+)*", x)]
        out += [w for a, b, w in parts if left <= (a + b) / 2 <= right]
    return " ".join(out)


def tazewell(path) -> list[tuple]:
    """Tazewell County's statements of votes: one table of precincts per contest over several pages, a line "Total" on the last.
    Up to two contests stand side by side. Item: the page, and the position of the YES column when a page has two questions."""
    text = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, check=True).stdout.decode("utf8", "replace")
    out = {}
    for p, page in enumerate(text.split("\f"), 1):
        lines = page.split("\n")
        head = next((i for i, x in enumerate(lines) if re.search(r"\bYES\b.*\bNO\b", x, _) and not re.search(r"\d", x)), None)
        total = [x for x in lines[head or 0:] if re.match(r"\s*Total\s+\d", x)]
        if head is None or not total:
            continue
        numbers = [((m.start() + m.end()) / 2, number(m[1])) for m in re.finditer(r"(\d[\d,]*)\s+(?:[\d.]+%|-)(?=\s|$)", total[-1])]   # a count and its share
        pairs = [(m.start(1), m.start(2)) for m in re.finditer(r"\b(YES)\b.*?\b(NO)\b", lines[head], _)]
        words = [x for x in lines[:head] if not re.search(r"Date:|Time:|Page|SOVC|RESULTS|Statement of Votes|, ILLINOIS|\d, (19|20)\d\d|^\s*(Reg|Voters|Counted)\b", x)]
        for yes, no in pairs:
            i = min(range(len(numbers) - 1), key=lambda k: abs(numbers[k][0] - yes - 1))
            y, n = numbers[i][1], numbers[i + 1][1]
            title = _title(words, yes - 60, no + 25) if len(pairs) > 1 or re.search(r"[A-Z]\. ", lines[head]) else _title(words, 0, 999)
            out[title] = (f"{p}" if len(pairs) == 1 else f"{p}/{yes}", title, y, n)   # a later page of the same contest replaces the earlier one
    return list(out.values())


READERS = {f.__name__: f for f in (clarity, kane, summary, platinum, election_stats, cook, st_clair, rock_island, tazewell)}
