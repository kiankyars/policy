"""North Dakota: school district bond, building-fund and debt-limit votes, 1970 to 2022.

Two sources, both published by the North Dakota Legislative Council:
  school_bond_history.pdf   the appendix of S. Wegner, "The Story of North Dakota School Construction Finance", North
                            Dakota Law Review 98 (2023), handed to an interim committee as its Appendix H. A lawyer's list
                            put together from the state's forms, school board minutes, news reports and bond filings.
  nd_leg_state_record.csv   the Department of Public Instruction's "Record of School District Bond Elections" (form SFN
                            9150), 52 bond votes of 1999 to 2016 with the official result. Typed from page images 28 and
                            40 of hb1435.pdf, the file of a 2017 bill. All 52 are also in the appendix.

Thresholds (the appendix prints them at its head; the statutes agree):
  bonds           60%  N.D.C.C. 21-03-07, "a vote equal to sixty percent of all the qualified voters ... voting upon the
                       question". For school districts since 1969; before that two thirds for places under 5,000 people.
  building fund   60%  N.D.C.C. 57-15-16, to start a levy, to raise it, and to end it by vote
  debt limit      50%  majority: N.D. Constitution art. X s. 15 and N.D.C.C. 21-03-04
  https://ndlegis.gov/cencode/t21c03.pdf   https://ndlegis.gov/cencode/t57c15.pdf   https://ndlegis.gov/constit/a10.pdf
  Test: the state's 52 results all fit 60%, among them seven bonds that failed with 50% to 60% in favor.

Results: official for 51 of those 52 (Mott-Regent 2016 has a different amount in the two lists and is not matched), otherwise
worked out from the counts.

Known limits: the author calls the list "abridged", and a legislator quoted the state's record keeper as saying that failed
votes often go unreported. 126 questions have only a percentage, or just "passed" or "failed", and end up in the rejected
file. From 2010 on, all 23 such bond votes are failures, so the usable file holds too few failures for those years. A debt
limit question goes with many bonds; once (Surrey, June 2012) the bond passed and the debt limit did not.
"""
from __future__ import annotations

import re
import subprocess
import time
from pathlib import Path

import numpy as np
import pandas as pd

from ..geo import RAW
from ..schema import computed_result
from .common import save

DIR = RAW / "nd_leg"
FILES = {"school_bond_history.pdf": "https://ndlegis.gov/sites/default/files/committees/68-2023/25.5066.03000appendixh.pdf",
         "hb1435.pdf": "https://ndlegis.gov/files/resource/65-2017/library/hb1435.pdf"}
RECORD = Path(__file__).with_name("nd_leg_state_record.csv")
FIRST_PAGE = 54                                         # the appendix starts here

# District names with the state's number, which is part of the name and tells old districts from their successors.
NAMES = """Alexander 2; Ashley 9; Barnes County North 7; Beach 3; Belfield 13; Berthold 54; Beulah 27; Bismarck 1; Bottineau 1;
Bowbells 14; Cavalier 6; Center-Stanton 1; Central Cass 17; Central Valley 3; Cooperstown 18; Dakota Prairie 1; Devils Lake 1;
Dickinson 1; Divide County 1; Drayton 19; Dunseith 1; Edgeley 3; Edmore 2; Eight Mile 6; Ellendale 40; Emerado 127; Fairmount 18;
Fargo 1; Fessenden-Bowdon 25; Finley-Sharon 19; Flasher 39; Gackle 14; Garrison 51; Glen Ullin 48; Glenburn 26; Grafton 3;
Grand Forks 1; Grenora 99; Griggs County Central 18; Hankinson 8; Hazen 3; Hebron 13; Hettinger 13; Hillsboro 9; Hope 10;
Jamestown 1; Kenmare 28; Killdeer 16; Kindred 2; Kulm 7; Lakota 66; LaMoure 8; Langdon Area 23; Larimore 44; Lewis & Clark 161;
Lidgerwood 28; Lisbon 19; Litchville-Marion 46; Mandan 1; Maple Valley 4; Mapleton 7; Max 50; McKenzie County 1; Menoken 33;
Midkota 7; Milnor 2; Minot 1; Minto 20; Mott-Regent 1; Mount Pleasant 4; Napoleon 2; Nedrose 4; Nesson 2; New England 9;
New Rockford-Sheyenne 2; New Town 1; North Border 100; Northern Cass 97; Northwood 129; Oakes 41; Parshall 3; Pembina 1;
Pingree-Buchanan 10; Powers Lake 27; Richardton-Taylor 34; Richland 44; Rolette 29; Rugby 5; Sargent Central 6; Scranton 33;
South Heart 9; South Prairie 70; St. John 3; Stanley 2; Sterling 35; Strasburg 15; Surrey 41; TGU 60; Thompson 61; Tioga 15;
Turtle Lake-Mercer 72; Underwood 8; United 7; Unity 80; Valley City 2; Velva 1; Wahpeton 37; Washburn 4; West Fargo 6;
Westhope 17; Wilton 1; Wishek 19; Wyndmere 42; Yellowstone 14"""
# The appendix files a vote under today's district. Where that district is younger than the vote: (from year, name).
SUCCESSION = {
    "CARRINGTON": [(0, "Carrington 10"), (2005, "Carrington 49")],
    "ENDERLIN": [(0, "Enderlin 22"), (2007, "Enderlin Area 24")],
    "HATTON EIELSON": [(0, "Hatton 7"), (2012, "Hatton Eielson 7")],
    "HAZELTON MOFFIT": [(0, "Hazelton-Moffit-Braddock 6")],
    "KIDDER COUNTY": [(0, "Steele-Dawson 26"), (2007, "Kidder County 1")],
    "MAYVILLE PORTLAND": [(0, "May-Port CG 14")],
    "MCCLUSKLY": [(0, "McClusky 19")],
    "NEW SALEM ALMONT": [(0, "New Salem 7"), (2008, "New Salem-Almont 49")],
    "PARK RIVER AREA": [(0, "Park River 78"), (2012, "Park River Area 8")],
    "NEW": [(0, "Williston 1")],                        # see RURAL_WILLISTON
}
# One list serves Williston 1 and the rural district around it (New 8, later Williams County 8). These are the rural
# district's. The state's record names it for the first two. The next two drew 211 and 562 voters when Williston drew 2,000
# to 3,700; the first asked for a building fund, which Williston had held since 1952, and the second came a month after a
# Williston bond had failed, when the law makes a district wait three months.
RURAL_WILLISTON = {"2015-06-09", "2016-02-09", "2016-06-07", "2019-05-14", "2020-02-25"}
# Dates the state's record puts right: Hope voted on the June 2000 primary day, New 8 on Tuesday 9 June 2015.
REDATED = {("Hope", "2001-06-13"): "2000-06-13", ("New", "2015-09-06"): "2015-06-09"}
# Bismarck and Mandan carry the same vote: 26 November 1985, $9.8 million, 4,704 to 2,899. One is a slip, and the list
# does not say which, so both are left out.
UNSURE = {("Bismarck 1", "1985-11-26"), ("Mandan 1", "1985-11-26")}
# Entries whose printed percentage does not follow from the printed counts. The result is the same by either.
MISPRINTS = {("Ashley 9", 1959), ("Beulah 27", 2019), ("Grafton 3", 2013), ("Sargent Central 6", 2009), ("Wilton 1", 2021)}
_MONTH = "January|February|March|April|May|June|July|August|September|October|November|December"


def fetch() -> None:
    DIR.mkdir(parents=True, exist_ok=True)
    for name, url in FILES.items():
        if (DIR / name).exists():
            continue
        subprocess.run(["curl", "-fsSL", "-m", "180", "--retry", "4", "--retry-all-errors", "-A",
                        "natural-experiments-research/0.1", "-o", str(DIR / name), url], check=True)
        time.sleep(1)


def _lines():
    """(page, text) of the appendix in reading order: down the left column, then down the right."""
    from bs4 import BeautifulSoup
    html = subprocess.run(["pdftotext", "-bbox-layout", "-f", str(FIRST_PAGE), str(DIR / "school_bond_history.pdf"), "-"],
                          check=True, capture_output=True, text=True).stdout
    for no, page in enumerate(BeautifulSoup(html, "xml").find_all("page"), FIRST_PAGE):
        words = [((float(w["yMin"]) + float(w["yMax"])) / 2, float(w["xMin"]), w.get_text()) for w in page.find_all("word")]
        top = 215 if no == FIRST_PAGE else 95           # below the running head, and below the title on the first page
        for right in (False, True):
            rows: list[list] = []
            for y, x, text in sorted(w for w in words if w[0] > top and (w[1] >= 340) == right):
                if rows and y - rows[-1][0] < 5:
                    rows[-1][1].append((x, text))
                else:
                    rows.append([y, [(x, text)]])
            for _, row in rows:
                yield no, " ".join(t for _, t in sorted(row))


def _entries() -> pd.DataFrame:
    """One row per question as printed: heading, date, question, counts, stated result."""
    out, odd, heading, date = [], [], None, None
    for page, t in _lines():
        joined = re.sub(r"\b([A-Z]) (?=[A-Z])", r"\1", t)       # small capitals come out as "B ISMARCK"
        if joined == "NEW ROCKFORD":
            continue                                             # its heading runs on: "-SHEYENNE PSD"
        if re.search(r"\bPSD$", joined):
            heading, date = re.sub(r"[^A-Z]+", " ", joined.removesuffix("PSD")).strip(), None
            heading = "NEW ROCKFORD SHEYENNE" if heading == "SHEYENNE" else heading
        elif re.fullmatch(rf"(({_MONTH}),? )?(\d{{1,2}}, )?(19|20)\d\d", t):
            date = t
        elif re.match(r"(GO\b|Build(ing)? Fund|Debt [Ll]imit)", t):
            out.append([page, heading, date, re.sub(r"^Build ", "Building ", t).replace("limit", "Limit"), None, None, ""])
        elif m := re.fullmatch(r"([\d,]+) yes, ([\d,]+) no\s*[–-]\s*([\d.]+)%", t):
            out[-1][4:] = [int(m[1].replace(",", "")), int(m[2].replace(",", "")), m[3] + "%"]
        elif re.fullmatch(r"passed|failed|[\d.]+%", t):
            out[-1][6] = t
        else:
            odd.append(t)
    if odd != ["(plus 15 mills, for total", "of 26.4 mills)", "Reorganization Plan"]:
        raise ValueError(f"lines of the appendix that no rule reads: {odd}")
    return pd.DataFrame(out, columns=["page", "heading", "printed", "question", "yes", "no", "stated"])


def _names() -> dict:
    listed = [n.strip() for n in NAMES.replace("\n", " ").split(";")]
    return {re.sub(r"[^A-Z]+", " ", n.upper()).strip(): n for n in listed}


def _question(q: str) -> dict:
    n = re.search(r"#(\d)", q)
    head = f"Question {n[1]}: " if n else ""
    if q.startswith("GO"):
        a = re.search(r"\$([\d,]+)", q)
        return dict(title=f"{head}General obligation school bonds" + (f", ${a[1]}" if a else ""), mechanism="bond", threshold=60.0,
                    amount=float(a[1].replace(",", "")) if a else np.nan, amount_kind="principal" if a else "unknown",
                    new_or_renewal="new")
    if q.startswith("Debt"):
        return dict(title="Debt limit increase: let the school district owe more than the usual limit", mechanism="other",
                    threshold=50.0, amount=np.nan, amount_kind="unknown", new_or_renewal="new")
    mills = [float(x) for x in re.findall(r"[\d.]+", q)]
    if "discontinue" in q:
        return dict(title="Discontinue the school building fund levy (a yes ends it)", mechanism="property_tax", threshold=60.0,
                    amount=np.nan, amount_kind="unknown", new_or_renewal="unknown")
    words = f"raised from {mills[0]:g} to {mills[1]:g} mills" if len(mills) == 2 else f"{mills[0]:g} mills" if mills else ""
    return dict(title=f"School building fund levy {words}".strip(), mechanism="property_tax", threshold=60.0,
                amount=(mills[1] - mills[0] if len(mills) == 2 else mills[0]) if mills else np.nan,
                amount_kind="rate_mills" if mills else "unknown", new_or_renewal="new")


def load() -> pd.DataFrame:
    d = _entries()
    d["day"] = pd.to_datetime(d["printed"], format="%B %d, %Y", errors="coerce")
    month = pd.to_datetime(d["printed"].str.replace(",", ""), format="%B %Y", errors="coerce")
    d["date"] = d["day"].fillna(month)                  # three entries give only the month: the first of it is used
    for (heading, was), now in REDATED.items():
        hit = (d["heading"] == heading.upper()) & (d["date"] == was)
        if not hit.any():
            raise ValueError(f"{heading} {was} is no longer in the list")
        d.loc[hit, "date"] = pd.Timestamp(now)
    names = _names()

    def name(r):
        if r.heading not in SUCCESSION:
            return names[r.heading]
        year = r.date.year if pd.notna(r.date) else int(r.printed[-4:]) if r.printed else 0
        if r.heading == "NEW" and pd.notna(r.date) and f"{r.date:%Y-%m-%d}" in RURAL_WILLISTON:
            return "New 8" if year < 2017 else "Williams County 8"
        return [n for start, n in SUCCESSION[r.heading] if start <= year][-1]

    d["gov_name"] = [name(r) for r in d.itertuples()]
    d = d[[(n, f"{t:%Y-%m-%d}" if pd.notna(t) else "") not in UNSURE for n, t in zip(d["gov_name"], d["date"])]].copy()
    d = pd.concat([d.reset_index(drop=True), pd.DataFrame([_question(q) for q in d["question"]])], axis=1)

    share = pd.to_numeric(d["stated"].str.extract(r"([\d.]+)%")[0])
    counted = d["yes"].notna()
    off = counted & ((100 * d["yes"].astype(float) / (d["yes"] + d["no"]).astype(float) - share).abs() > 0.05)
    found = {(r.gov_name, r.date.year) for r in d[off].itertuples()}
    if found != MISPRINTS:
        raise ValueError(f"counts and percentages disagree in other entries than known: {found ^ MISPRINTS}")

    d["passed"] = computed_result(d["yes"].astype(float), d["no"].astype(float), d["threshold"]).astype(object)
    for i in d.index[~counted]:                         # no counts: keep the stated result, for the rejected file
        s = d.at[i, "stated"]
        d.at[i, "passed"] = s == "passed" if s in ("passed", "failed") else bool(share[i] >= d.at[i, "threshold"]) if s else None

    # The state's results, matched on day and amount.
    rec = pd.read_csv(RECORD, dtype=str)
    rec["key"] = rec["date"] + "|" + rec["amount"] + "|" + rec["district"].str[:3]
    official = dict(zip(rec["key"], rec["result"] == "Passed"))
    key = d["date"].dt.strftime("%Y-%m-%d") + "|" + d["amount"].map(lambda a: f"{a:.0f}" if a == a else "") + "|" + d["gov_name"].str[:3]
    hit = key.isin(official) & (d["mechanism"] == "bond")
    if (key[hit].map(official) != d.loc[hit, "passed"]).any():
        raise ValueError("a state result disagrees with the counts")
    d["basis"] = np.where(hit, "official", "computed")

    return pd.DataFrame({
        "source": "nd_leg", "state": "ND", "date": d["date"], "gov_name": d["gov_name"], "gov_type": "school_district",
        "source_ref": "school_bond_history.pdf p. " + d["page"].astype(str) + ", " + d["heading"].str.title() + ", "
                      + d["printed"].fillna("undated") + ": " + d["question"] + np.where(hit, "; state record", ""),
        "title": d["title"], "mechanism": d["mechanism"], "purpose": "schools", "new_or_renewal": d["new_or_renewal"],
        "amount": d["amount"], "amount_kind": d["amount_kind"], "yes": d["yes"], "no": d["no"], "threshold": d["threshold"],
        "passed": d["passed"], "passed_basis": d["basis"]})


if __name__ == "__main__":
    save("nd_leg", load(), public=False)                # a law journal's list, with no terms stated
