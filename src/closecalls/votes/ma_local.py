"""Massachusetts: local ballot questions other than Proposition 2 1/2 votes, at state elections, 1970 to now.

Sources
  1972 to 2026  the state's election results site, https://electionstats.state.ma.us, every question labelled "Local
                Question" or "County Question" (one page each, with yes, no and blank votes by town). It has none for
                2016 and 2020 and lacks 1970 and 1974.
  1970, 1974    the state's printed "Election Statistics" (Public Document 43), scanned on archive.org:
                electionstatisti19691970mass pages 475-500 and electionstatisti19741975mass pages 543-551. Copied into
                ma_local_books.csv with page numbers. Every row was tested: yes + no + blanks must equal the ballots, and
                a town's ballots must be the same in every question of the day. 62 of the 1,404 town votes of 1970 failed
                as machine text and were read from the page image; 8 do not add up in print and are kept as printed.
Only questions on a November state election ballot are in these sources. Votes at spring town elections are not.

What is kept is written question by question in ma_local_labels.csv, with a reason for each one left out: questions
the state marks as not binding, opinion questions, Proposition 2 1/2 votes (see ma_dls), and two listed twice.

Threshold: more yes than no votes, blanks not counted, for every kind of question here.
  liquor licences      G.L. c.138 s.11: "a majority of the votes cast in a city or town in answer"
  horse and dog races  G.L. c.128A s.14, the same, but the county decides
  fluoride             G.L. c.111 s.8C
  Community Preservation Act (surcharge on property tax bills), its changes and its repeal: G.L. c.44B s.3 and s.16
  Cape Cod land fund, 1998: Acts of 1998 c.293 s.9, a majority in each town
  town and city charters G.L. c.43B s.11; county charters G.L. c.34A s.13; marijuana G.L. c.94G s.3
  city loan orders     G.L. c.44 s.8A; special acts carry their own clause, normally a majority (checked for Acts of
                       2002 c.243 and 2004 c.149 s.298; the acts of the 1970s to 1990s are not online)
All at https://malegislature.gov/Laws. The sources give votes, not a verdict, so results are computed.

Liquor questions are nested. Part A allows all alcoholic drinks. Once it passes, parts B (wine and beer), C (sale in
packages), D (hotels) and E (large restaurants, clubs) change nothing. Those rows carry a note at the end of the title.
"""
from __future__ import annotations

import re
import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup

from ..geo import RAW, load_govs, match_one
from .common import save

DIR = RAW / "ma_local"
HERE = Path(__file__).parent
SITE = "https://electionstats.state.ma.us/ballot_questions/"
LIST = SITE + "search/year_from:1972/year_to:2026/type:is_local"
DAYS = {1970: "11-03", 1972: "11-07", 1974: "11-05", 1976: "11-02", 1978: "11-07", 1980: "11-04", 1982: "11-02",
        1984: "11-06", 1986: "11-04", 1988: "11-08", 1990: "11-06", 1992: "11-03", 1994: "11-08", 1996: "11-05",
        1998: "11-03", 2000: "11-07", 2002: "11-05", 2004: "11-02", 2006: "11-07", 2008: "11-04", 2010: "11-02",
        2012: "11-06", 2014: "11-04", 2018: "11-06", 2022: "11-08", 2024: "11-05", 2026: "11-03"}
SHORT = {"N.": "North", "S.": "South", "E.": "East", "W.": "West", "Mt.": "Mount", "Gt.": "Great", "No.": "North",
         "So.": "South", "Gt": "Great"}
TODAY = {"Gay Head": "Aquinnah", "Manchester": "Manchester-by-the-Sea"}
COUNTIES_1986 = ["Barnstable", "Berkshire", "Essex", "Franklin", "Hampden", "Hampshire", "Middlesex", "Plymouth",
                 "Worcester"]
LICENCES = "Shall licenses be granted in this city (or town) for the sale therein of "
BOOK = {  # the printed wording: (question, mechanism, purpose, new_or_renewal)
    "A": (LICENCES + "all alcoholic beverages (whisky, rum, gin, malt beverages, wines and all other alcoholic "
          "beverages)?", "alcohol", "other", "unknown"),
    "B": (LICENCES + "wines and malt beverages (wines and beer, ale and all other malt beverages)?", "alcohol", "other",
          "unknown"),
    "C": (LICENCES + "all alcoholic beverages in packages, so called, not to be drunk on the premises?", "alcohol",
          "other", "unknown"),
    "D": ("Shall licenses be granted in this city (or town) for the sale of all alcoholic beverages by hotels having a "
          "dining room capacity of not less than ninety-nine persons and lodging capacity of not less than fifty "
          "rooms?", "alcohol", "other", "unknown"),
    "E": (LICENCES + "alcoholic beverages by restaurants and function rooms having a seating capacity of not less than "
          "one hundred persons?", "alcohol", "other", "unknown"),
    "clubs": ("Shall licenses be granted in the town (or city) for the sale therein of all alcoholic beverages by clubs "
              "and war veterans' organizations?", "alcohol", "other", "unknown"),
    "clubs Melrose": ("Shall licenses be granted in the city of Melrose for the sale therein of all alcoholic beverages "
                      "by clubs as defined in Section 1 of Chapter 138 of the General Laws?", "alcohol", "other",
                      "unknown"),
    "clubs Medford": ("Shall licenses be granted in the City of Medford for the sale therein of all alcoholic beverages "
                      "by nationally chartered fraternal corporations, war veterans' organizations and clubs which are "
                      "not organized for commercial purposes?", "alcohol", "other", "unknown"),
    "clubs Reading": ("Shall the town of Reading grant licenses for the sale of alcoholic beverages to be consumed on "
                      "the premises to legally chartered clubs within the boundaries of said town?", "alcohol", "other",
                      "unknown"),
    "veterans Milton": ("Shall licenses be granted in the town of Milton for the sale therein of all alcoholic "
                        "beverages to be consumed on the premises by members and guests of war veterans' organizations "
                        "located within the boundaries of the Town?", "alcohol", "other", "unknown"),
    "golf clubs Milton": ("Shall licenses be granted in the town of Milton for the sale therein of all alcoholic "
                          "beverages to be consumed on the premises to nonprofit golf clubs having a dining room "
                          "capacity at the club house of not less than ninety-nine persons?", "alcohol", "other",
                          "unknown"),
    "apartments Milton": ("Shall licenses be granted in the town of Milton for the sale therein of all alcoholic "
                          "beverages to be consumed on the premises of apartment houses having a dining room capacity "
                          "of not less than ninety-nine persons?", "alcohol", "other", "unknown"),
    "golf club Boxford": ("Shall an annual, nontransferable license, be granted in the town of Boxford for the sale "
                          "therein of all alcoholic beverages by Far Corner Farm Golf Course, Inc., to its members and "
                          "to guests introduced by such members and to no others?", "alcohol", "other", "unknown"),
    "golf club Bolton": ("Shall an annual, nontransferable club license be granted in the town of Bolton for the sale "
                         "therein of all alcoholic beverages by The International Golf Club Inc. to its members and to "
                         "guests introduced by such members and to no others?", "alcohol", "other", "unknown"),
    "restaurant Bolton": ("Shall a restaurant license be granted in the town of Bolton for the sale of all alcoholic "
                          "beverages?", "alcohol", "other", "unknown"),
    "restaurants 99 Lexington": ("Shall licenses be granted in the town of Lexington for the sale therein of all "
                                 "alcoholic beverages by restaurants having a dining room capacity of not less than "
                                 "ninety-nine persons?", "alcohol", "other", "unknown"),
    "horse races": ("Shall the pari-mutuel system of betting on licensed horse races be permitted in this county?",
                    "other", "other", "unknown"),
    "dog races": ("Shall the pari-mutuel system of betting on licensed dog races be permitted in this county?", "other",
                  "other", "unknown"),
    "horse races at fairs": ("Shall the pari-mutuel system of betting on licensed horse races at county fairs be "
                             "permitted in this county?", "other", "other", "unknown"),
    "harness races": ("Shall the pari-mutuel system of betting on harness horse races be permitted in the county?",
                      "other", "other", "unknown"),
    "ground water": ("Shall an act passed by the general court in the current year entitled 'An Act providing for the "
                     "inventory, measuring and researching of the quality and quantity of the ground water of Barnstable "
                     "county, and authorizing the county commissioners of said county to borrow money therefor, be "
                     "accepted?", "bond", "water_sewer", "new"),
    "police Nantucket": ("Shall an act passed by the general court in the year nineteen hundred and seventy-four, "
                         "entitled 'An Act providing that members of the police department of the town of Nantucket be "
                         "exempted from the civil service law and rules ...', be accepted?", "governance", "other",
                         "unknown"),
    "fluoridation continued": ("Shall the Fluoridation of the public water supply for domestic use in this town be "
                               "continued?", "other", "health", "unknown"),
    "fluoridation Greenfield": ("Shall the water supply of the Town of Greenfield be fluoridated?", "other", "health",
                                "unknown"),
    "Old King's Highway": ("Shall an act passed by the general court in the year nineteen hundred and seventy-three, "
                           "entitled 'An Act establishing the Old Kings Highway Regional Historic District and the Old "
                           "Kings Highway Regional Historic District Commission in Barnstable County', be accepted?",
                           "land_use", "other", "unknown"),
}
# The results site has yes and no the wrong way round here. The state's own GIS list of adoptions (57% yes on 7 November
# 2006, surcharge 1%) and LandVote (3,730 to 2,824) both show that Pembroke accepted the act.
SWAPPED = {6701}
NO_EFFECT = " [no effect: the town already allowed all alcoholic beverages (part A)]"


def _get(url: str, out: Path) -> None:
    if out.exists() and out.stat().st_size:
        return
    req = urllib.request.Request(url, headers={"User-Agent": "natural-experiments-research/0.1"})
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(urllib.request.urlopen(req, timeout=60).read())
    time.sleep(1)


def fetch() -> None:
    """The state's list and one page per question; the 1970 and 1974 votes are in ma_local_books.csv."""
    _get(LIST, DIR / "list.html")
    for i in pd.read_csv(HERE / "ma_local_labels.csv").id:
        _get(f"{SITE}view/{i}/", DIR / "view" / f"{i}.html")


def _tidy(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("Â", "").replace("\xad", "")).strip()


def read_page(path: Path) -> tuple[str, str, list[tuple[str, int, int, int, int]], tuple[int, ...]]:
    """Question, summary, the rows (place, yes, no, blanks, total) and the printed totals of one page."""
    page = BeautifulSoup(path.read_bytes().decode("utf8", errors="replace"), "lxml")
    title = _tidy(page.title.get_text(" "))
    question = title[re.search(r"Shall |Do you |Should ", title).start():]
    found = re.search(r"Summary of Question.*?(?=Actions Download this)", _tidy(page.get_text(" ")))
    table = [t for t in page.find_all("table") if "Blanks" in t.get_text()][-1]
    rows, totals = [], ()
    for tr in table.find_all("tr"):
        cells = [_tidy(c.get_text(" ")) for c in tr.find_all(["td", "th"])]
        numbers = [int(c.replace(",", "")) for c in cells if re.fullmatch(r"[\d,]+", c)]
        if len(numbers) < 4 or not cells[0]:
            continue
        name = cells[0].replace("More »", "").strip()
        if name.startswith("Totals"):
            totals = tuple(numbers[-4:])
        else:
            rows.append((name, *numbers[-4:]))
    return question, found.group(0) if found else "", rows, totals


def _place(name: str) -> str:
    first, _, rest = name.partition(" ")
    name = f"{SHORT[first]} {rest}" if first in SHORT else name
    return TODAY.get(name, name)


def _counties(towns: pd.Series) -> list[str]:
    """County of each town, from the project's own list of governments."""
    govs = load_govs().query("state == 'MA'").drop_duplicates("gov_id").set_index("gov_id").county
    return [govs[match_one("MA", "municipality", t)[0]].title() for t in towns]


def read_site() -> pd.DataFrame:
    out = []
    for r in pd.read_csv(HERE / "ma_local_labels.csv").query("use == 'yes'").itertuples():
        question, summary, rows, totals = read_page(DIR / "view" / f"{r.id}.html")
        if r.id in SWAPPED:
            rows = [(n, no, yes, b, t) for n, yes, no, b, t in rows]
        county = re.search(r" - ([A-Z][a-z]+) County", _tidy(BeautifulSoup(
            (DIR / "view" / f"{r.id}.html").read_bytes().decode("utf8", "replace"), "lxml").title.get_text(" ")))
        if r.unit == "town":
            units = [("municipality", _place(n), None, y, no) for n, y, no, _, _ in rows]
        elif r.unit == "county":
            name = {5344: "Berkshire", 5345: "Hampden"}.get(r.id) or county.group(1)
            units = [("county", f"{name} County", name, sum(x[1] for x in rows), sum(x[2] for x in rows))]
        else:  # one question put to several counties
            t = pd.DataFrame(rows, columns=["town", "yes", "no", "blanks", "total"])
            t["county"] = _counties(t.town.map(_place))
            t = t.groupby("county")[["yes", "no"]].sum()
            assert sorted(t.index) == COUNTIES_1986, t
            units = [("county", f"{c} County", c, int(v.yes), int(v.no)) for c, v in t.iterrows()]
        for gov_type, name, cty, yes, no in units:
            out.append({"source_ref": f"{SITE}view/{r.id}/", "year": r.year, "gov_type": gov_type, "gov_name": name,
                        "county": cty, "question": question, "summary": summary, "mechanism": r.mechanism,
                        "purpose": r.purpose, "new_or_renewal": r.new_or_renewal, "amount": r.amount,
                        "amount_kind": r.amount_kind, "yes": yes, "no": no, "note": r.note})
    return pd.DataFrame(out)


def read_books() -> pd.DataFrame:
    b = pd.read_csv(HERE / "ma_local_books.csv")
    book = {1970: "electionstatisti19691970mass", 1974: "electionstatisti19741975mass",
            1976: "electionstatisti19761977mass"}
    label = pd.DataFrame([BOOK[q] for q in b.question], columns=["q", "mechanism", "purpose", "new_or_renewal"])
    county = b.unit.eq("county")
    return pd.DataFrame({
        "source_ref": [f"https://archive.org/details/{book[y]} printed page {p}" for y, p in zip(b.year, b.page)],
        "year": b.year, "gov_type": county.map({True: "county", False: "municipality"}),
        "gov_name": [f"{n} County" if c else _place(n) for n, c in zip(b.place, county)],
        "county": b.place.where(county), "question": label.q, "summary": "", "mechanism": label.mechanism,
        "purpose": label.purpose, "new_or_renewal": label.new_or_renewal, "amount": None, "amount_kind": None,
        "yes": b.yes, "no": b.no, "note": None})


def liquor_part(question: str) -> str:
    q = question.lower()
    if "act passed by the general court" in q:
        return "special act"
    return "A" if re.search(r"for the sale therein of all alcoholic beverages \(whiske?y", q) else "other"


def load() -> pd.DataFrame:
    d = pd.concat([read_books(), read_site()], ignore_index=True)
    d["date"] = [f"{y}-{DAYS[y]}" for y in d.year]
    d["title"] = (d.question + d.note.map(lambda s: f" [{s}]" if isinstance(s, str) else "")
                  + d.summary.map(lambda s: " | " + s if s else ""))
    # was part A already in force? the latest vote on part A that we have, up to and including the same day
    alcohol = d.mechanism.eq("alcohol")
    part = d.question.map(liquor_part).where(alcohol)
    won = {(r.gov_name, r.year): r.yes > r.no for r in d[part.eq("A")].itertuples()}
    years = sorted({y for _, y in won})
    def in_force(town: str, year: int) -> bool:
        past = [won[town, y] for y in years if y <= year and (town, y) in won]
        return bool(past and past[-1])
    moot = [p == "other" and in_force(n, y) for p, n, y in zip(part, d.gov_name, d.year)]
    d["title"] = [t + (NO_EFFECT if m else "") for t, m in zip(d.title, moot)]
    return pd.DataFrame({
        "source": "ma_local", "source_ref": d.source_ref, "state": "MA", "date": pd.to_datetime(d.date),
        "gov_name": d.gov_name, "gov_type": d.gov_type, "county": d.county, "title": d.title, "mechanism": d.mechanism,
        "purpose": d.purpose, "new_or_renewal": d.new_or_renewal, "amount": pd.to_numeric(d.amount, errors="coerce"),
        "amount_kind": d.amount_kind.where(d.amount.notna()), "yes": d.yes, "no": d.no, "threshold": 50.0,
        "passed": d.yes > d.no, "passed_basis": "computed"})


if __name__ == "__main__":
    if "fetch" in sys.argv:
        fetch()
    save("ma_local", load(), public=True)
