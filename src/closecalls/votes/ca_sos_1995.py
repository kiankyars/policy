"""California 1995, from the Secretary of State's own printed reports, for the one year that CEDA's library page leaves out.

Three PDFs (counties, cities, school districts), each with a table of counts (1.1) and the ballot questions (1.2):
https://www.sos.ca.gov/elections/county-city-school-district-ballot-measure-election-results
read() returns the columns of CEDA's yearly workbooks, so ca_ceda.py treats 1995 like any other year. The printed percentage
and result are used as a check on every row: a row that does not agree with them stops the program.
"""
from __future__ import annotations

import re
import subprocess

import pandas as pd

from ..geo import RAW

DIR = RAW / "ca_sos_1995"
URL = "https://elections.cdn.sos.ca.gov/county-city-school-district-election-results/{}_report_1995.pdf"
KINDS = {"county": 1, "city": 2, "school_district": 3}            # CEDA's code for the kind of government
TAIL = re.compile(r"^(?P<head>.*?)\s{2,}(?P<yes>[\d,]+)\s+(?P<total>[\d,]+)\s+(?P<pct>[\d.]+)\s*%\s+(?P<res>Pass|Fail)(?P<two>T?)\s*\d*\s*$")
DATE = r"\d{1,2}/\d{1,2}/95"
TEXT_HEAD = re.compile(r"^(?P<county>[A-Z][A-Z .]+?)\s{2,}(?P<date>\d{1,2}-\d{1,2}-95)\s+(?P<rest>\S.*?)\s{2,}(Pass|Fail)\b")
# The city report prints the no votes in the "total" column for this one: 5,056 of 10,421 is the 48.5% it gives.
MISPRINT = {("city", "POMONA", "Proposition A", 5056, 5365)}


def _lines(kind: str) -> list[str]:
    s = subprocess.run(["pdftotext", "-layout", str(DIR / f"{kind}_report_1995.pdf"), "-"], capture_output=True, check=True)
    return s.stdout.decode("utf8", "replace").replace("\f", "\n").split("\n")


def _table(kind: str) -> list[dict]:
    """Rows of table 1.1. County, place and date are printed once and left blank while they repeat."""
    rows, county, place, date, on = [], "", "", "", False
    for line in _lines(kind):
        if "TABLE 1.1" in line:
            on = True
        elif "TABLE 1.2" in line or "TABLE 2.1" in line:
            on = False
        if not on:
            continue
        first = re.match(r"^\s{0,2}([A-Za-z][A-Za-z .]+?)\s{2,}\S", line)
        if first and not re.match(r"(COUNTY|TABLE|PAGE|FAVOR)", first[1]):
            county = first[1].upper()
            line = " " * len(first[1]) + line[len(line) - len(line.lstrip()) + len(first[1]):]
        m = TAIL.match(line)
        if not m:
            continue
        cells = [c for c in re.split(r"\s{2,}", m["head"].strip()) if c]
        where = [i for i, c in enumerate(cells) if re.fullmatch(DATE, c)]
        if where:
            date = cells.pop(where[0])
            if where[0] == 1:
                place = cells.pop(0)
        if kind == "county":
            place = f"{county} COUNTY"
        elif len(cells) == 4:
            place = cells.pop(0)
        if len(cells) not in (2, 3):
            raise ValueError(f"{kind}: cannot read {line!r}")
        title, what = cells[0], cells[1]
        yes, total = (int(m[c].replace(",", "")) for c in ("yes", "total"))
        if (kind, place, title, yes, total) in MISPRINT:
            total += yes
        rows.append(dict(kind=kind, county=county, place=re.sub(r"(?<=[a-z])\d+$", "", place), date=pd.to_datetime(date, format="%m/%d/%y"),
                         title=title, type=what, topic=cells[2] if len(cells) == 3 else "", yes=yes, no=total - yes,
                         pct=float(m["pct"]), won=m["res"] == "Pass", two=bool(m["two"])))
    return rows


def _questions(kind: str) -> dict:
    out, key, on = {}, None, False
    for line in _lines(kind):
        if "TABLE 1.2" in line:
            on, key = True, key
            continue
        if "TABLE 2.1" in line:
            on = False
        if not on or "OFFICES AND BALLOT MEASURES" in line or "CALIFORNIA ELECTION OUTCOMES" in line:
            continue
        m = TEXT_HEAD.match(line.strip())
        if m:
            cells = re.split(r"\s{2,}", m["rest"].strip())
            place = "" if kind == "county" else cells[0]
            key = (m["county"].strip(), pd.to_datetime(m["date"], format="%m-%d-%y"), _key(place), _key(cells[-1]))
            key = key if key not in out else (*key, len(out))
            out[key] = ""
        elif key and line.strip():
            out[key] = (out[key] + " " + line.strip()).strip()
    return out


def _key(s: str) -> str:
    s = re.sub(r"(?<=[a-z])\d+$", "", str(s)).upper()             # a footnote mark
    return re.sub(r"[^A-Z0-9]", "", re.sub(r"\s+(SCHOOL|COMMUNITY COLLEGE) DISTRICT$", "", s))


def read(verbose: bool = False) -> pd.DataFrame:
    parts, lost = [], []
    for kind, code in KINDS.items():
        q = _questions(kind)
        for i, r in enumerate(_table(kind)):
            if abs(100 * r["yes"] / (r["yes"] + r["no"]) - r["pct"]) > 0.06:
                raise ValueError(f"counts and percentage disagree: {r}")
            share = r["yes"] / (r["yes"] + r["no"])
            if (share >= 2 / 3 if r["two"] else share > 0.5) != r["won"]:
                raise ValueError(f"counts and result disagree: {r}")
            place, title = "" if kind == "county" else _key(r["place"]), _key(r["title"])
            text = q.get((r["county"], r["date"], place, title), "")
            if not text:                                     # a mistyped date or county, or a name written two ways
                near = {t for k, t in q.items() if k[3] == title and (k[2] == place or (k[0] == r["county"] and k[1] == r["date"]
                                                                                       and (k[2] in place or place in k[2])))}
                text = near.pop() if len(near) == 1 else ""
            if not text:
                lost.append((kind, r["place"], r["title"]))
            letter = re.sub(r"^(Measure|Proposition|Prop\.?)\s+", "", r["title"], flags=re.I)
            parts.append({"CNTYNAME": r["county"], "DATE": r["date"], "PLACE": r["place"], "JUR": code, "LTR": letter,
                          "MEASTYPE": "R" if r["type"] == "Recall" else "M", "RECTYPENAME": r["type"], "RECTOPNAME": r["topic"], "BALQUEST": text,
                          "YES": r["yes"], "NO": r["no"], "REQ": "T" if r["two"] else "M", "FILE": f"{kind}_report_1995.pdf", "KEY": f"1995-{kind}-{i + 1}"})
    if verbose:
        print(f"{len(parts)} measures; no question text found for {len(lost)}: {lost[:12]}")
    return pd.DataFrame(parts)


def fetch() -> None:
    DIR.mkdir(parents=True, exist_ok=True)
    for kind in KINDS:
        out = DIR / f"{kind}_report_1995.pdf"
        if not out.exists():
            subprocess.run(["curl", "-fsSL", "--max-time", "90", "-A", "natural-experiments-research/0.1", "-o", str(out), URL.format(kind)], check=True)


if __name__ == "__main__":
    fetch()
    d = read(verbose=True)
    print(d.groupby(["JUR", "RECTYPENAME"]).size().to_string())
    print(d[["CNTYNAME", "DATE", "PLACE", "LTR", "RECTYPENAME", "YES", "NO", "REQ"]].to_string()[:6000])
