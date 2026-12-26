"""Readers for the result files behind oh_more_counties.py: the study's reader of running reports (oh_counties_readers.text) does the
work; this file turns web pages, plain texts, scans read by tesseract and the vendor's result files into the lines it expects."""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

from bs4 import BeautifulSoup

from ..votes import oh_counties_readers as read

SIDE = re.compile(r"\W*(for|against|yes|no)\b", re.I)


def placed(page: BeautifulSoup) -> list[str]:
    """a page whose words stand in boxes with fixed positions: boxes at the same height (5 dots apart at most) make one line"""
    out = []
    for sheet in page.find_all("div", style=re.compile("position: ?relative")):
        height, row = -99, []
        boxes = [(int(m[2]), int(m[1]), d) for d in sheet.find_all("div", recursive=False)
                 if (m := re.search(r"left:(-?\d+)px;top:(-?\d+)px", d.get("style", ""))) and not d.find("div")]
        for top, left, d in sorted(boxes, key=lambda b: b[:2]):
            if top > height + 5:
                out.append("   ".join(x for _, x in sorted(row)))
                height, row = top, []
            row.append((left, re.sub(r"\s+", " ", d.get_text(" ")).strip()))
        out.append("   ".join(x for _, x in sorted(row)))
    return out


def page_lines(f: Path) -> list[str]:
    """a web page as text: every row of a table on one line, everything else as it stands"""
    b = f.read_bytes()
    t = b.decode("cp1252", "replace") if b.count(b"\x92") and b"\xef\xbf\xbd" not in b else b.decode("utf-8", "replace")
    page = BeautifulSoup(t, "lxml")
    if b"JR_PAGE_ANCHOR" in b:
        return placed(page)
    for x in page(["script", "style"]):
        x.decompose()
    for x in page.find_all("br"):
        x.replace_with("\n")
    for r in page.find_all("tr"):
        if not r.find("tr"):
            r.replace_with("\n" + "   ".join(re.sub(r"\s+", " ", c.get_text(" ")).strip() for c in r.find_all(["td", "th"])) + "\n")
    return page.get_text().split("\n")


def scan(f: Path) -> None:
    """a report that is a picture: its text, read by tesseract, goes beside it as <name>.ocr.txt"""
    run = lambda *a: subprocess.run([str(x) for x in a], capture_output=True, text=True, errors="replace", env={**os.environ, "OMP_THREAD_LIMIT": "1"}).stdout
    pages = int(re.search(r"Pages:\s+(\d+)", run("pdfinfo", f))[1])
    if len(re.sub(r"\s", "", run("pdftotext", f, "-"))) > 150 * pages:
        return
    text, picture = [], f.with_name("page")
    for n in range(1, pages + 1):
        run("pdftoppm", "-r", 300, "-gray", "-png", "-singlefile", "-f", n, "-l", n, f, picture)
        text.append(run("tesseract", f"{picture}.png", "-", "--psm", 6))
        Path(f"{picture}.png").unlink()
    f.with_name(f.name + ".ocr.txt").write_text("\f".join(text))


def lines(f: Path) -> list[str]:
    scan = f.with_name(f.name + ".ocr.txt")
    if scan.exists():
        return scan.read_text(errors="replace").replace("\f", "\n").split("\n")
    if f.suffix.lower().startswith(".htm"):
        return page_lines(f)
    return read.pdf_lines(str(f)) if f.suffix.lower() == ".pdf" else f.read_text(errors="replace").split("\n")


def one_piece(rows: list[str]) -> list[str]:
    """a question that runs over the end of a page: the page heading, from 'Page: 5 of 5' down to 'Choice   Votes', is taken out"""
    out, i = [], 0
    while i < len(rows):
        heading = rows[i:i + 12] if re.search(r"\bPage: ?\d+", rows[i]) else []
        end = next((k for k, l in enumerate(heading) if re.match(r"\s*Choice\s+Votes\b", l)), None)
        if end is None:
            out.append(rows[i])
        i += 1 if end is None else end + 1
    return out


def straight(rows: list[str]) -> list[str]:
    """small repairs: misprints of AGAINST, a choice without its FOR, a count that touches its percentage ('717258.24%' is 7172 and 58.24%).
    Lines with the turnout ('5,920 / 21,704', '100.00%  455  1,543  29.49%') between a title and its choices would hide the title: taken out"""
    out, label = [], False
    for l in rows:
        l = re.sub(r"\b(AGAISNT|AGANIST|AGAINT|AGIANST|AGAINSTTHE)\b", "AGAINST", l, flags=re.I)
        l = re.sub(r"^(\W*)(Bond Issue and Levy\s)", r"\1For \2", l)
        l = re.sub(r"(?<=\s)(?!100\.00%)(\d+)([1-9]\d\.\d\d%)", r"\1   \2", l)
        if re.fullmatch(r"[\d\s,./%]*[%/][\d\s,./%]*", l) and not label:
            continue
        label = bool(SIDE.match(l)) if l.strip() else label
        out.append(l)
    return out


def one_total(rows: list[str]) -> list[str]:
    """'Yes  300  200  500  62.50%' prints the ways of voting before their total: only the total is kept"""
    out = []
    for l in rows:
        m = SIDE.match(l) and re.match(r"(\D+?)((?:\s+[\d,]+(?:\s+\d{1,3}\.\d+ ?%?)?){3,})\s*$", l)
        n = [int(x.replace(",", "")) for x in re.findall(r"(?<![\d.,])\d[\d,]*(?![\d.,%])", m[2])] if m else []
        if len(n) > 2 and n[-1] == sum(n[:-1]) and n[0] != sum(n[1:]):
            last = re.findall(r"\d{1,3}\.\d+ ?%?", m[2])
            l = f"{m[1]}   {n[-1]}   {last[-1] if last else ''}"
        out.append(l)
    return out


def rates(rows: list[str]) -> list[str]:
    """'Bowling Green SD 1% Income Tax' is a title: its percent sign must not look like a printed share of votes ('967   59.80%')"""
    share = re.compile(r"(?<![.\d])\d[\d,]*\s+\d{1,3}(\.\d+)? ?%|= ?\d")
    return [l if share.search(l) else re.sub(r"(?<![\d.])(?<!\d )([0-5]?\.\d+|[0-5]|\d/\d) ?%", r"\1 percent", l) for l in rows]


def vendor(f: Path) -> list[dict]:
    """the data file behind a county's page on the vendor's results site: one entry per contest, one option per choice"""
    english = lambda x: next((t["text"].strip() for t in x or [] if t["languageId"] == "en"), "")
    out = []
    for b in json.loads(f.read_text())["ballotItems"]:
        choice = {(read._side(english(o["name"])) or "?")[0]: o for o in b["summaryResults"]["ballotOptions"]}
        if set(choice) == {"y", "n"}:
            y, n = choice["y"], choice["n"]
            out.append(dict(title=re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", english(b["name"]))), ylab=english(y["name"]), yes=y["voteCount"],
                            nlab=english(n["name"]), no=n["voteCount"], tv=b["voteTotal"], pct=None))
    return out


def questions(f: Path) -> list[dict]:
    return vendor(f) if f.suffix == ".json" else read.text(one_total(rates(straight(one_piece(lines(f))))))
