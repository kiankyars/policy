"""Rhode Island: the wording of local questions, read from PDFs into two small tables beside this file.

ri_local_wording.csv    2020-2026 general elections, from the state's sample ballots (three columns a page, English and
                        Spanish side by side; only the English is kept)
ri_local_westerly.csv   Westerly 1990-2021, from the town clerk's "Referenda Questions 1990 to 2024", with its counts
Needs pdftotext. ri_local.py reads the two tables, so this only has to run again if the PDFs change.
    PYTHONPATH=src python3 -m closecalls.votes.ri_local_text
"""
from __future__ import annotations

import csv
import html
import re
import subprocess
from pathlib import Path

from ..geo import RAW

DIR = RAW / "ri_local"
HERE = Path(__file__).parent
FIRST = {2020: 2, 2022: 4, 2024: 6, 2026: 6}        # the first local question number; lower numbers are statewide
TOWNS = ("Barrington|Bristol|Burrillville|Central Falls|Charlestown|Coventry|Cranston|Cumberland|East Greenwich|East Providence|"
         "Exeter|Foster|Glocester|Hopkinton|Jamestown|Johnston|Lincoln|Little Compton|Middletown|Narragansett|New Shoreham|Newport|"
         "North Kingstown|North Providence|North Smithfield|Pawtucket|Portsmouth|Providence|Richmond|Scituate|Smithfield|"
         "South Kingstown|Tiverton|Warren|Warwick|West Greenwich|West Warwick|Westerly|Woonsocket").split("|")
_TOWN = re.compile(r"^\s*(" + "|".join(sorted(TOWNS, key=len, reverse=True)) + r")(?: \d+| Page| -|\s*$)", re.M)
_SPANISH = re.compile(r"¿|ción|Leyes|\bdel\b|\blos\b|\blas\b|\bpara\b")
_NOISE = re.compile(r"^(Local Questions?|Preguntas? Locales?|Approve|Aprobar|Reject|Rechazar|Yes|No|S[ií]|Continued.*|Continuaci[oó]n.*|"
                    r"Previous Column|Columna anterior|Vote (both|all) sides.*|Vote (por|en) ambos lados.*|[A-Z]{1,3})$")


def _pdf(*args) -> str:
    return subprocess.run(["pdftotext", *map(str, args), "-"], capture_output=True, text=True, check=True).stdout


def _column_lines(pdf: Path, page: int) -> list[str]:
    """The page's text lines, read down each of its three columns."""
    x = _pdf("-bbox-layout", "-f", page, "-l", page, pdf)
    out = []
    for b in re.finditer(r'<block xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</block>', x, re.S):
        left = float(b[1])
        column = 0 if left < 215 else 1 if left < 398 else 2
        for y, body in re.findall(r'<line xMin="[\d.]+" yMin="([\d.]+)"[^>]*>(.*?)</line>', b[5], re.S):
            words = " ".join(html.unescape(w) for w in re.findall(r"<word [^>]*>(.*?)</word>", body, re.S))
            out.append((column, float(y), left, words))
    return [t for *_, t in sorted(out, key=lambda r: r[:3])]


def _drop_spanish_heading(s: str) -> str:
    """The Spanish heading that follows the English question sometimes sticks to its end: '... City? GERENTES DE LOS ...'."""
    m = re.search(r"(?<=[?.)\]\"”])\s+([^a-z]{8,})$", s)
    return s[:m.start()] if m and re.search(r"[ÁÉÍÓÚÑ]|\b(DE|DEL|LA|LAS|LOS|EL|PARA|POR|EN|CON|SOBRE|DIRECTOR|JUNTA)\b", m[1]) else s


def ballot_wording(year: int) -> dict[tuple[str, int], str]:
    pdf = DIR / "ballots" / f"{year}.pdf"
    pages: dict[str, set[int]] = {}
    wanted: dict[str, set[int]] = {}
    for i, p in enumerate(_pdf("-raw", pdf).split("\f"), 1):
        names = _TOWN.findall(p)
        if not names:
            continue
        town = max(set(names), key=names.count)
        for m in re.finditer(r"^(\d{1,2})\. ?[A-Z¿]", p, re.M):
            if FIRST[year] <= int(m[1]) < 60:
                if int(m[1]) not in wanted.get(town, set()):
                    wanted.setdefault(town, set()).add(int(m[1]))
                    pages.setdefault(town, set()).add(i)
    out: dict[tuple[str, int], list[str]] = {}
    for town, pp in pages.items():
        cur = None
        for page in sorted(pp):
            for line in _column_lines(pdf, page):
                m = re.match(r"^(\d{1,2})\. ?(.*)$", line)
                if m and int(m[1]) in wanted[town]:
                    n = int(m[1])
                    cur = n if (town, n) not in out else None       # the second time round is the Spanish version
                    if cur is not None:
                        out[town, n] = [line]
                    continue
                if cur is None or _NOISE.match(line.strip()):
                    continue
                if _SPANISH.search(line):
                    cur = None
                    continue
                out[town, cur].append(line)
    return {k: _drop_spanish_heading(re.sub(r"\s+", " ", " ".join(v)).strip()) for k, v in out.items()}


_DATE = re.compile(r"^\s*(\d{1,2})/(\d{1,2})/(\d{4})\b|^\s*(NOVEMBER|OCTOBER|MAY) (\d{1,2}), (\d{4})\b")
_MONTH = {"NOVEMBER": 11, "OCTOBER": 10, "MAY": 5}
_COUNT = re.compile(r"^(.*?)\b(approve|reject)\s*[–-]*\s*([\d,]+)\s*$", re.I)


def westerly() -> list[dict]:
    """Every measure in the town's history up to 2021 (later ones are on the state's sample ballots)."""
    rows, text, date, first = [], [], None, None
    for line in _pdf("-layout", DIR / "town" / "westerly_1990_2024.pdf").replace("\f", "\n").split("\n"):
        d = _DATE.match(line)
        if d:
            date = f"{d[3]}-{int(d[1]):02d}-{int(d[2]):02d}" if d[1] else f"{d[6]}-{_MONTH[d[4]]:02d}-{int(d[5]):02d}"
            text, first = [], None
            if date > "2021-12-31":
                break
            continue
        c = _COUNT.match(line)
        if c:
            if c[1].strip():
                text.append(c[1].strip())
            count = (c[2].lower(), int(c[3].replace(",", "")))
            if first is None:
                first = count
            else:                                                    # in 1992 one pair is printed as two "Approve": the second is the "no"
                yes, no = (count, first) if (first[0], count[0]) == ("reject", "approve") else (first, count)
                rows.append(dict(date=date, text=re.sub(r"\s+", " ", " ".join(text)).strip(), yes=yes[1], no=no[1]))
                text, first = [], None
            continue
        s = line.strip()
        if s and not re.fullmatch(r"\d{1,2}|-{5,}.*", s) and not re.search(r"Registered Voters|ELIGIBLE VOTERS|^\(?Questions? \d", s, re.I):
            text.append(s)
    for a, b in zip(rows, rows[1:]):                                 # question 3 of 2008: the counts stand before the wording
        if a["date"] == "2008-11-04" and a["text"].endswith("August 4, 2008)") and (m := re.search(r"\s4\. AMENDMENT", b["text"])):
            a["text"], b["text"] = f'{a["text"]} {b["text"][:m.start()]}', b["text"][m.start():].strip()
    return rows


if __name__ == "__main__":
    with open(HERE / "ri_local_wording.csv", "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["year", "town", "question", "text"])
        for y in FIRST:
            q = ballot_wording(y)
            print(y, len(q), "questions")
            w.writerows([y, t, n, s[:900]] for (t, n), s in sorted(q.items()))
    r = westerly()
    print("Westerly", len(r), "measures")
    with open(HERE / "ri_local_westerly.csv", "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, ["date", "text", "yes", "no"])
        w.writeheader()
        w.writerows(r)
