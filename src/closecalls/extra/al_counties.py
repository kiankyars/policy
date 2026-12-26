"""Alabama: votes of single counties on taxes, bonds, alcohol, fees and local amendments, from the state's precinct files, 2000 to 2026.

Where from. The Secretary of State publishes the results of each statewide election by precinct, one workbook per county:
https://www.sos.alabama.gov/alabama-votes/voter/election-data. Local questions that were voted on the same day are in the same workbooks.
al_counties_files.csv lists the zips; al_counties_votes.csv says for each local question who votes, on what, and from which text the subject is known.

What the questions mean. The files give a short title only ("PROPOSED LOCAL AMENDMENT NUMBER ONE (1)"). The subject comes from the state's certified lists of
amendments, the sample ballots of the county, the Legislature's index of local laws and, in a few cases, a newspaper; the column `about` holds it in short.
Questions whose subject was not found are left out (column `leave_out`), and so are the questions that only voters outside the cities could answer, because then
the count is not one of the whole county.

What decides. More than half of those voting on the question, with one exception:
  a tax of up to one mill under section 269 of the constitution of 1901 (the countywide school tax) needs three fifths of those voting; an amendment that wanted a plain
  majority was rejected by the state's voters on 2 November 2010 (Act 2009-551)
  the taxes under Amendment 3 (sections 269.01 and 269.02), Amendment 202, Amendment 382, section 217(f), the hospital amendments 72 and 76 and all local amendments
  need a majority (their texts are quoted on the sample ballots)
A local amendment that touches a city can need a majority in the city and one in the rest of the county. The files count the two apart, and such questions are left out.

Whose vote. A tax for the schools is the school system's own where the county has one school system, or where a school tax district votes for itself. Where a countywide school tax
is shared by several school systems, the vote belongs to the county.
"""
from __future__ import annotations

import io
import re
import sys
import zipfile
from functools import lru_cache

import pandas as pd
from lxml import etree

from ..geo import load_govs
from ..schema import computed_result
from . import web
from .common import save_extra

DIR = web.DIR / "al_counties"
HERE = __file__.removesuffix(".py")
SS = "{urn:schemas-microsoft-com:office:spreadsheet}"
YES, NO = r"yes|for|favor", r"no|against|oppose|inst"


@lru_cache(maxsize=1)
def tables() -> tuple[pd.DataFrame, pd.DataFrame]:
    return tuple(pd.read_csv(f"{HERE}_{n}.csv", dtype=str, keep_default_na=False) for n in ("files", "votes"))


def fetch() -> None:
    """Downloads the zips that are missing."""
    for f in tables()[0].itertuples():
        if not (DIR / f.file).exists():
            web.get(f.url, DIR / f.file, seconds=300)


# ------------------------------------------------------------------ reading
def number(x) -> int:
    x = re.sub(r"[,\s]", "", str(x))
    return int(float(x)) if re.fullmatch(r"\d+(\.0+)?", x) else 0


def sheets(data: bytes, name: str) -> list[tuple[str, list[list[str]]]]:
    """Name and rows of every sheet of a workbook; the state uses Excel files, tables in XML and CSV files."""
    if b"<?xml" in data[:400]:
        tree = etree.fromstring(data, etree.XMLParser(recover=True, huge_tree=True, resolve_entities=False, no_network=True))
        out = []
        for sheet in tree.iter(SS + "Worksheet"):
            rows = []
            for r in sheet.iter(SS + "Row"):
                row = []
                for c in r.findall(SS + "Cell"):
                    d = c.find(SS + "Data")
                    row += [(d.text or "").strip() if d is not None else ""] + [""] * int(c.get(SS + "MergeAcross", 0))
                rows.append(row)
            out.append((sheet.get(SS + "Name"), rows))
        return out
    if name.lower().endswith(".csv"):
        return [("csv", pd.read_csv(io.BytesIO(data), header=None, dtype=str, encoding="latin1").fillna("").values.tolist())]
    return [(k, v.fillna("").values.tolist()) for k, v in pd.read_excel(io.BytesIO(data), sheet_name=None, header=None, dtype=str).items()]


def one_sheet_per_contest(book) -> dict[str, list[tuple[str, int, int]]]:
    """Workbooks of the counties whose results run on Clarity: contest, choices and kinds of votes stand in three rows above the precincts."""
    out: dict[str, list] = {}
    for name, rows in book:
        if name in ("Table of Contents", "Registered Voters") or len(rows) < 4:
            continue
        title = re.sub(r"\s*\(Vote For \d+\)\s*$", "", next((c for c in rows[0] if c), name))
        total = next((r for r in reversed(rows) if r and str(r[0]).strip().lower().startswith("total")), None)
        choice = ""
        for j, kind in enumerate(rows[2]):
            choice = rows[1][j] if j < len(rows[1]) and rows[1][j] else choice
            if kind.strip().lower() == "total votes" and choice:
                parts = sum(number(r[j]) for r in rows[3:] if r is not total and len(r) > j)
                out.setdefault(title, []).append((choice, number(total[j]) if total else parts, parts))
    return out


def one_row_per_choice(book) -> dict[str, list[tuple[str, int, int]]]:
    """The other workbooks: one row per choice, one column per precinct."""
    out: dict[str, list] = {}
    for _, rows in book:
        plain = [[re.sub(r"\W", "", str(c)).lower() for c in r] for r in rows[:12]]
        head = next((i for i, r in enumerate(plain) if "contesttitle" in r), None)
        if head is None:
            continue
        names = plain[head]
        contest, choice = names.index("contesttitle"), next((names.index(x) for x in ("candidate", "candidatename") if x in names), None)
        if choice is None:
            continue
        total = next((i for i, x in enumerate(names) if x.startswith("totalof") or x in ("total", "totalvotes", "totalnumberofvotes")), None)
        if "precinctname" in names:                                              # two files of 2014 have a row per precinct, and the count stands under "Registered Voters"
            total = names.index("registeredvoters")
        for r in rows[head + 1:]:
            if len(r) > choice and str(r[contest]).strip():
                parts = number(r[total]) if "precinctname" in names else sum(number(c) for j, c in enumerate(r) if j > choice and j != total)
                out.setdefault(" ".join(str(r[contest]).split()), []).append((" ".join(str(r[choice]).split()), number(r[total]) if total is not None else parts, parts))
    return out


def one_column_per_choice(book) -> dict[str, list[tuple[str, int, int]]]:
    """Workbooks of 2000 and the state's table of 2004: the contest and the choice stand above each column, the total is in the last row."""
    out: dict[str, list] = {}
    for _, rows in book:
        total = next((r for r in reversed(rows) if "TOTAL" in [str(c).strip().upper() for c in r[:2]]), None)
        if total is None:
            continue
        choices = next((i for i, r in enumerate(rows[:5]) if {"Yes", "No"} <= set(r)), 1)
        contest = ""
        for j in range(1, len(rows[0])):
            contest = " ".join(str(rows[0][j]).split()) or contest
            parts = sum(number(r[j]) for r in rows[choices + 1:] if r is not total)
            out.setdefault(contest, []).append((re.sub(r"\s*\(\w*\)", "", str(rows[choices][j])), number(total[j]), parts))
    return out


@lru_cache(maxsize=None)
def contests(archive: str, name: str) -> dict[str, list[tuple[str, int, int]]]:
    """Every contest of a workbook: its choices, each with the printed total and the sum over the precincts."""
    if archive.lower().endswith("zip"):
        with zipfile.ZipFile(DIR / archive) as z:
            book = sheets(z.read(name), name)
    else:
        book = sheets((DIR / archive).read_bytes(), archive)
    if any(n == "Table of Contents" for n, _ in book):
        return one_sheet_per_contest(book)
    return one_row_per_choice(book) or one_column_per_choice(book)


def side(choice: str) -> str:
    """'yes' or 'no', from the last word of a choice or else from the first: 'Yes-Statewide Amendment 1', 'Amendment 1 - NO'."""
    m = re.search(rf"\b({YES}|{NO})\W*$", choice, re.I) or re.match(rf"\W*({YES}|{NO})\b", choice, re.I)
    return "" if not m else "yes" if re.fullmatch(YES, m[1], re.I) else "no"


def plain(county: str) -> str:
    return re.sub(r"COUNTY|OF |\W", "", county.upper().replace("SAINT ", "ST "))


def load() -> pd.DataFrame:
    files, votes = tables()
    q = votes.merge(files, on="election", suffixes=("", "_zip"))
    print("left out:", q["leave_out"].replace("", pd.NA).value_counts().to_dict())
    q = q[q["leave_out"].eq("")].copy()
    count = []
    for r in q.itertuples():
        got = {"yes": 0, "no": 0}
        for choice, total, parts in contests(r.file_zip, r.file)[r.title]:
            if total != parts:
                raise ValueError(f"{r.election} {r.county} {r.title}: precincts add up to {parts}, printed {total}")
            if side(choice):
                got[side(choice)] += total
        count.append(got)
    q["yes"], q["no"] = [c["yes"] for c in count], [c["no"] for c in count]
    g = load_govs().query("state == 'AL' and kind == 'county'")
    fips = {plain(n): c for n, c in zip(g["name"], g["county_fips"])}
    covers = [r.covers or ("all" if r.gov_type == "special_district" else fips[plain(r.county)]) for r in q.itertuples()]
    return pd.DataFrame({
        "source": "al_counties", "source_ref": q["election"] + " " + q["county"] + ": " + q["title"], "state": "AL", "date": q["date"], "gov_name": q["gov_name"], "gov_type": q["gov_type"],
        "district_kind": q["district_kind"].replace("", None), "county": q["county"], "title": [f"{t} ({a})" if a else t for t, a in zip(q["title"], q["about"])], "mechanism": q["mechanism"], "purpose": q["purpose"],
        "new_or_renewal": q["new_or_renewal"], "amount": pd.to_numeric(q["amount"], errors="coerce"), "amount_kind": q["amount_kind"].replace("", "unknown"), "yes": q["yes"], "no": q["no"],
        "threshold": q["threshold"].astype(float), "passed": computed_result(q["yes"], q["no"], q["threshold"].astype(float)), "passed_basis": "computed", "covers": covers})


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    else:
        save_extra("al_counties", load(), public=True)
