"""Three Colorado associations publish what was on local ballots and whether it passed. The state's results site gives only
"CITY OF X BALLOT ISSUE 2A", so these lists are what tells a bond from a sales tax:
  school_lists()     Colorado School Finance Project, every district bond, mill levy override and other tax question, 2010 on (cosfp.org)
  county_lists()     Colorado Counties, Inc., every county question, 2012 on but for 2023 (ccionline.org)
  city_lists()       Colorado Municipal League, town and city taxes, debt, kept revenue, term limits, broadband and the way ordinances
                     are published, 1993 on, by year without the ballot's own label (cml.org)
Each returns one row per question: year, name (as printed), label, kind (the list's own words), text, won, share (percent yes), yes, no.
"""
from __future__ import annotations

import json
import re

import pandas as pd

from ..geo import RAW

DIR = RAW / "co_clarity" / "lists"
_ = re.IGNORECASE
clean = lambda x: re.sub(r"\s+", " ", str(x if x is not None else "").replace("\xa0", " ")).strip()
WON = re.compile(r"^(pass|fail|yes|no|approved|not approved|defeated)(ed|ing)?\*?$", _)
won = lambda x: None if not WON.match(x) else not re.match(r"fail|no|defeat", x, _)


def tables(f) -> list[list[str]]:
    """Every table row of a PDF, cell by cell; kept beside it because reading takes minutes."""
    keep = f.with_suffix(".rows.json")
    if keep.exists() and keep.stat().st_mtime >= f.stat().st_mtime:
        return json.load(open(keep, encoding="utf-8"))
    import pdfplumber
    out = []
    with pdfplumber.open(f) as p:
        for page in p.pages:
            for t in page.extract_tables():
                out += [[clean(c) for c in r] for r in t]
            page.close()
    json.dump(out, open(keep, "w", encoding="utf-8"), ensure_ascii=False)
    return out


def sheet(f, name=None) -> list[list]:
    import openpyxl
    w = openpyxl.load_workbook(f, data_only=True)
    return [[c for c in r] for r in (w[name] if name else w.worksheets[0]).iter_rows(values_only=True)]


number = lambda x: int(re.sub(r"\D", "", x)) if re.sub(r"\D", "", x) else None


# ---------------------------------------------------------------- schools
def school_lists() -> pd.DataFrame:
    out = []
    for f in sorted((DIR / "csfp").glob("20??.pdf")):
        year = int(f.stem)
        if year > 2021:
            continue
        for r in tables(f):
            i = next((k for k, c in enumerate(r) if WON.match(c)), None)
            if i is None or i == 0 or not any(r[:i]) or len(r) < 5:
                continue
            name = r[0] or next(c for c in r[:i] if c)
            left = [c for c in r[1:i] if c and c != name]                           # 2014 prints the kind before the result
            rest = [c for k, c in enumerate(r[i + 1:]) if k or not re.fullmatch(r"[\d,]+", c) or year == 2019]      # 2011 and 2012 put the number of pupils first
            kind = left[0] if left else next((c for c in rest if c), "")
            rest = rest if left else rest[rest.index(kind) + 1 if kind in rest else 0:]
            yes = no = None
            if year == 2019 and len(rest) > 4 and re.fullmatch(r"[\d,]+", rest[0]):
                yes, no, rest = number(rest[0]), number(rest[1]), rest[4:]
            money = rest[0] if rest and re.search(r"\$|mill|\d%|up to", rest[0], _) else ""
            words = [c for c in rest[1 if money else 0:] if c and not re.fullmatch(r"[\d, .$]+", c)]
            out.append((year, name, "", kind, money, " | ".join(words), won(r[i]), None, yes, no))
    for year in range(2022, 2027):
        head = None
        for r in sheet(DIR / "csfp" / f"{year}.xlsx", "Ballot" if year == 2023 else None):
            c = [clean(x) for x in r]
            if any(x == "Pass/Fail" for x in c):
                head = {re.sub(r"[ :(].*", "", x.lower()): i for i, x in reversed(list(enumerate(c))) if x}
                continue
            if not head or not WON.match(c[head["pass/fail"]]):
                continue
            v = re.search(r"([\d,]+) ?/ ?([\d,]+)\s*$", re.sub(r"[\d.]+ ?% ?/ ?[\d.]+ ?%", "", c[head["%"]]))
            yes, no = (number(v.group(1)), number(v.group(2))) if v else (None, None)
            text = c[head.get("ballot", head.get("purpose"))]
            out.append((year, c[head["district"]], "", c[head["election"]], c[head["dollar"]], text, won(c[head["pass/fail"]]), None, yes, no))
    d = pd.DataFrame(out, columns=["year", "name", "label", "kind", "money", "text", "won", "share", "yes", "no"])
    d["share"] = 100 * d["yes"] / (d["yes"] + d["no"])
    return d[~(d["year"].eq(2019) & d["yes"].isna())].reset_index(drop=True)           # two tables hold the same thirty questions of 2019


# ---------------------------------------------------------------- counties
PLACES = ("Adams Alamosa Arapahoe Archuleta Baca Bent Boulder Broomfield Chaffee Cheyenne Clear_Creek Conejos Costilla Crowley Custer Delta Denver Dolores "
          "Douglas Eagle El_Paso Elbert Fremont Garfield Gilpin Grand Gunnison Hinsdale Huerfano Jackson Jefferson Kiowa Kit_Carson La_Plata Lake Larimer "
          "Las_Animas Lincoln Logan Mesa Mineral Moffat Montezuma Montrose Morgan Otero Ouray Park Phillips Pitkin Prowers Pueblo Rio_Blanco Rio_Grande "
          "Routt Saguache San_Juan San_Miguel Sedgwick Summit Teller Washington Weld Yuma").split()
PLACES = [x.replace("_", " ") for x in PLACES]
PLACE = re.compile(r"^(?:city (?:and|&) county of )?(%s)( city ?(/|and|&)? ?county| county)?( -.*| \(.*\)| n/?a)?$" % "|".join(PLACES), _)
LABEL = re.compile(r"^(?:(?:county )?(?:ballot|referred|initiated|intiated)? ?(?:issue|question|measure|ordinance)s? )?(?:no\.? ?)?([1-9]\d\d|[1-9][A-Z]{0,2})\b[ .:-]*", _)


def _share(x: str):
    m = re.search(r"(\d{1,3}(?:\.\d+)?)\.? ?%", x.replace(",", ".")) or re.search(r"(?:pass|fail)\w*\D{0,3}(\d\d\.\d+)", x, _)
    return float(m.group(1)) if m else None


def county_lists() -> pd.DataFrame:
    out = []
    add = lambda year, place, cells, share, result=None, yes=None, no=None: out.append((year, place, LABEL.sub("", cells[0]) if cells[0] else "", cells, share, result, yes, no))
    for year in range(2012, 2023):
        if year < 2020:
            f = next((DIR / "cci").glob(f"{year}*.pdf"))
            body = [r[1:] if year > 2017 else r for r in tables(f)]
        else:
            body = [[clean(c) for c in r] for r in sheet(next((DIR / "cci").glob(f"{year}*.xlsx")))]
        place = last = None
        for r in body:
            r = [c for c in r] + [""] * 9
            if PLACE.match(r[0]) and not any(r[1:8]):
                place, last = PLACE.match(r[0]).group(1).title(), None
                continue
            if re.search(r"commissioner races|^county$", r[0], _) or not place:
                last = None
                continue
            if year == 2021:
                words, result, share = r[1:7], r[8], r[7]
                if not words[0]:
                    continue
                share = 100 * float(share) if re.fullmatch(r"[01]?\.\d+|1", share) else None
                out.append((year, place, words, won(result), share, None, None))
                continue
            if r[0]:                                                                      # a candidate, or a heading over candidates
                last = None
                continue
            words, result = r[1:8], r[8]
            if not re.search(r"\d ?%|\d\d\.\d", result) and re.search(r"\d ?%", r[7]):
                words, result = r[1:7], r[7]
            if re.search(r"\d ?\.?%|\d\d\.\d", result) and any(words):
                share = _share(result)
                passed = False if re.search("fail", result, _) else True if re.search("pass", result, _) else None if share is None else share > 50
                last = (year, place, words, passed, share, None, None)
                out.append(last)
            elif last and any(words):                                                     # the row goes on over the page
                last[2][:] = [f"{a} {b}".strip() for a, b in zip(last[2], words)]
    for r in sheet(DIR / "cci" / "2024_sheet.xlsx")[1:]:
        place, _kind, label, text, result = [clean(c) for c in r[:5]]
        if place in PLACES:
            m = re.search(r"([\d.]+)% in fav", result)
            out.append((2024, place, [label, text], not result.lower().startswith("fail"), float(m.group(1)) if m else None, None, None))
    for r in sheet(DIR / "cci" / "2025-election-results-1.xlsx")[1:]:
        c = [clean(x) for x in r] + [""] * 4
        if c[0] in PLACES and WON.match(c[8]):
            yes, no = number(c[9]), number(c[10])
            out.append((2025, c[0], [c[2], c[3], c[4], c[5], c[6], c[7]], won(c[8]), 100 * yes / (yes + no) if yes and no else None, yes, no))
    full = {(clean(r[0]), clean(r[1])): clean(r[2]) for r in sheet(DIR / "cci" / "2026_sheet.xlsx", "Text of Measures")[1:]}
    for r in sheet(DIR / "cci" / "2026_sheet.xlsx", "Ballot Measures")[1:]:
        c = [clean(x) for x in r]
        if c[0] in PLACES and c[3][:1] in ("Y", "N"):
            share = 100 * float(c[4]) if re.fullmatch(r"0?\.\d+", c[4]) else None
            out.append((2026, c[0], [re.sub(r"\.0$", "", c[1]), c[2], full.get((c[0], c[1]), "")], c[3][:1] == "Y", share, None, None))
    d = pd.DataFrame(out, columns=["year", "name", "cells", "won", "share", "yes", "no"])
    first = [next((c for c in x if c), "") for x in d["cells"]]
    lab = [LABEL.match(re.sub(r"^.*?\b((?:ballot|referred) (?:issue|question|measure)|proposed charter amendment)", r"\1", x, flags=_).replace("Proposed Charter Amendment", "")) for x in first]
    d["label"] = [m.group(1).upper() if m else "" for m in lab]
    only = re.compile(r"^(?:.{0,40}?\b(?:ballot |referred |reffered |initiated |intiated )?(?:issue|question|measure|ordinance|referendum) (?:[1-9]\d\d|[1-9][A-Z])|[1-9][A-Z](?: Part \w+)?)\b[ .:|-]*(?:\| )?", _)
    d["text"] = [only.sub("", " | ".join(c for c in x if c and c.lower() != "x" and c.upper() != l)) for x, l in zip(d.pop("cells"), d["label"])]
    d["kind"], d["money"] = "", ""
    return d


# ---------------------------------------------------------------- towns and cities
CITY_LISTS = {"election-tracking--taxes": "tax", "election-tracking---debt": "debt", "election-tracking---revenue-spending": "revenue",
              "election-tracking---term-limits": "term limits", "election-tracking--publication-requirements": "publication", "sb152_nov22": "broadband"}


HALVES = {"Colorado": "Colorado Springs", "Mountain": "Mountain View", "Snowmass": "Snowmass Village", "Steamboat": "Steamboat Springs", "Woodland": "Woodland Park",      # first rows of broken names
          "Glenwood": "Glenwood Springs", "Cherry Hills": "Cherry Hills Village", "Commerce": "Commerce City", "Poncha": "Poncha Springs", "Manitou": "Manitou Springs",
          "Cañon City": "Canon City", "DeBeque": "De Beque", "Bromfield": "Broomfield", "RIDGEWAY": "Ridgway"}


def city_lists() -> pd.DataFrame:
    """The league's six lists. The first four have a column for each year since 1993, the last two a heading for each season."""
    out = []
    for f, kind in CITY_LISTS.items():
        place, years, season = "", None, None
        for r in tables(DIR / "cml" / f"{f}.pdf"):
            if r[0] == "Municipality":
                years = {i: "2011" if c == "###" else c for i, c in enumerate(r) if re.fullmatch(r"(19|20)\d\d|###", c)}
                continue
            if re.match(r"(Spring|Fall|Summer|Winter) 20\d\d$", r[0]):
                season = r[0]
                continue
            if re.match(r"Municipal (Tax|Elec|Debt|Rev|Term|Pub|Broad)", r[0]):                # the page's title
                continue
            name = re.sub(r" ?\(.*", "", r[0])
            if name in ("Springs", "Village", "View", "Park", "City"):                       # a name broken over two rows
                name = place if place.endswith(name) else f"{place} {name}"
            place = name or place
            if len(r) > 5:
                out += [(int(years[i]), place, kind, r[1], won(c), "") for i, c in enumerate(r) if years and i in years and WON.match(c)]
            elif season and WON.match(r[-1]):
                out.append((int(season[-4:]), place, kind, r[1], won(r[-1]), season[:-5]))
    d = pd.DataFrame(out, columns=["year", "name", "kind", "text", "won", "season"]).drop_duplicates(["year", "name", "text", "won"])
    d["name"] = d["name"].replace(HALVES)
    d["label"] = [m.group(1).upper() if (m := re.search(r"\b(?:question|issue)? ?(?:no\.? ?)?([1-9][A-Z])\b[ :-]", x, _)) else "" for x in d["text"]]
    d["money"], d["share"] = "", None
    return d.reset_index(drop=True)


if __name__ == "__main__":
    s = school_lists()
    print(s.groupby("year").agg(n=("won", "size"), won=("won", "sum"), votes=("yes", "count")).T.to_string())
    print(s.kind.str.lower().value_counts().to_string())
