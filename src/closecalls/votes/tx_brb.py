"""Texas: local bond elections recorded by the Texas Bond Review Board (BRB), 1996 to now (and two older rows).

Source: open dataset kbmc-qmvg on data.texas.gov (public domain, updated daily). Cities, counties, school, college,
hospital, water and road districts; one row per proposition with amount, purpose, votes for and against, and
"Carried" or "Defeated". BRB collects them from the Municipal Advisory Council, newspapers and the governments
themselves, which are not obliged to report.

Votes needed to pass (law read at https://tcss.legis.texas.gov/resources/<code>/htm/<code>.<chapter>.htm)
  More than half: school districts, Education Code 45.003(a); counties, road bonds included, Constitution art. III
  s. 52(c), in force since 3 November 1970; cities, Government Code 1251.001 and .003 (general election law applies);
  utility districts, Water Code 54.505 and, for parks, 49.4645. No minimum turnout.
  Two thirds: ROAD bonds of utility and road districts, Constitution art. III s. 52(b)(3), Government Code 1471.019.
  Test: BRB calls every proposition above 50% "Carried", whatever the law asks, so its label is wrong for district road
  bonds between 50% and 66.7%. The state comptroller's list (HB103_URL: results, no votes, mostly since 2015) and local
  news record seven such questions as defeated. For those bonds the result is therefore worked out from the counts and
  the two-thirds rule. Two street questions stay out (UNCLEAR_THRESHOLD): Water Code 54.522 lets a district ten years
  old repair streets on a simple majority in November, and the wording does not say which rule applied.

How good the numbers are
  Checked against (1) Collin and Travis County official results, 289 questions: 42% equal, 88% within 1%, nobody on the
  other side; BRB mostly holds election-night counts. (2) Four statewide lists of school bond results with votes
  (LISTS), 764 questions: 77% equal, 86% within 1%, two on the other side, 5% more than a tenth short, nearly always
  because one county of several was entered. (3) The comptroller's list, about 1,630 election days of schools, cities
  and counties: 8 contradict it through BRB's fault.
  tx_brb_corrections.csv replaces or removes what these checks found, one source per line. On other dates about one
  school count in twenty must still be incomplete; that moves a margin by a few points and seldom changes its side.
  The "Carried/Defeated" column is worked out from the typed counts, so it cannot reveal a typing slip.
  "1-0", "0-1" and "2-0" stand for "result known, votes not": left out. So is a question whose votes differ by more than
  15% from the others on the same ballot.

What is missing
  Failures: none before 1996. City failures are hardly recorded before September 2002 (2 of 100 city questions with
  votes failed; a quarter did in the following year), so those city rows are winners only. They stay in the file, 5 of
  them within 5 points: leave out gov_type "municipality" before 2002-09-01 in any comparison. Schools and counties do
  not have this problem.
  Votes: until 2011 two school rows in five have a result but no counts (44% of the passed, 36% of the failed).
  The election of 3 November 2026 is only partly entered: 85 of 318 questions have votes, none a result yet.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from ..geo import RAW
from ..purpose import purpose_from_text
from ..schema import computed_result
from .common import save

DIR = RAW / "tx_brb"
FILE = "local_bond_elections.csv"
URL = "https://data.texas.gov/resource/kbmc-qmvg.csv?$limit=50000&$order=:id"
FIXES = Path(__file__).with_name("tx_brb_corrections.csv")
# Used for checking and corrections only.
HB103_URL = "https://assets.comptroller.texas.gov/bradi/HB103DataExport.csv"
LISTS_URL = "https://web.risd.org/home/wp-content/uploads/2024/10/"      # compiled by BOK Financial for Richardson ISD
LISTS = ["Texas-School-Districts-Bond-Election-Results-for-May-7-2022.pdf",
         "Texas-Public-School-District-Bond-Election-Results-May-6-2023.pdf",
         "Texas-Public-School-District-Bond-Election-Results-November-7-2023.pdf",
         "Texas-Public-School-District-Bond-Election-Results-May-4-2024.pdf"]

GOV_TYPE = {"ISD": "school_district", "CITY": "municipality", "COUNTY": "county"}      # the rest are special districts
KIND = {"WD": "water_sewer", "CCD": "community_college", "HHD": "hospital", "OSD": "other"}
KIND_BY_NAME = [(r"\bport\b|navigation|\bND\b", "port"), (r"road district", "road"), (r"transit", "transit"),
                (r"emergency|\bESD\b", "fire")]
FALLBACK = {"ISD": "schools", "CCD": "schools", "WD": "water_sewer", "HHD": "health"}
CATEGORIES = {"Building", "Other", "Programs", "Refund", "Renovations"}

# Words the shared rulebook does not know, or reads wrongly, in BRB's short labels. First match wins.
LOCAL_PURPOSE = [
    (r"^land purchase$|^infrastructure$|^(public )?improvements$|^renovations$|^complex$|^equipment$", "unknown"),
    (r"airport|animal|economic dev|housing|homeless|\bport\b|downtown|bayfront|neighborhood dev|power plant|renewable",
     "other"),
    (r"aquatic|natatorium|sports complex|athletic|hike and bike|water park|coliseum|\barena|auditorium|civic c|"
     r"convention|\bexpo|event center|entertainment|farmers market|discovery center|multi-?pu?r?pose center", "parks_culture"),
    (r"mobility|stree+t|alley", "roads"),
    (r"justice center|family law|public saf", "public_safety"),
    (r"waste ?water|erosion|creek|channel", "water_sewer"),
    (r"municipal|facilit|service center|fleet|\bbuilding|government complex|technolog|communication|fiber|computer|"
     r"admin", "general"),
]

UNCLEAR_THRESHOLD = {("Llano County MUD 1", "2014-11-04"), ("Fort Bend County MUD 023", "2019-11-05")}
DATES = {  # spreadsheet fill (one day later for each proposition); slips confirmed by the comptroller's list
    ("Corpus Christi", "2004-11-03"): "2004-11-02", ("Corpus Christi", "2004-11-04"): "2004-11-02",
    ("Corpus Christi", "2004-11-05"): "2004-11-02", ("Corpus Christi", "2004-11-06"): "2004-11-02",
    ("San Antonio", "2007-05-13"): "2007-05-12", ("San Antonio", "2007-05-14"): "2007-05-12",
    ("San Antonio", "2007-05-15"): "2007-05-12", ("San Antonio", "2007-05-16"): "2007-05-12",
    ("Bayview MUD", "2016-11-06"): "2016-11-08", ("Crosby ISD", "2017-12-07"): "2017-11-07",
    ("Grand Lakes MUD 1", "2019-05-20"): "2019-05-04",
    ("Corsicana", "2007-11-07"): "2007-11-06", ("Velasco DD", "2014-11-05"): "2014-11-04",    # the day after election day
}


def fetch() -> None:
    DIR.mkdir(parents=True, exist_ok=True)
    script = Path(__file__).resolve().parents[1] / "fetch.sh"
    for url, name in [(URL, FILE), (HB103_URL, "HB103DataExport.csv")] + [(LISTS_URL + f, f) for f in LISTS]:
        if (DIR / name).exists():
            continue
        subprocess.run(["bash", str(script), url, str(DIR / name)], check=True)


def _words(s) -> str:
    """'CriminalJusticeCenter' -> 'Criminal Justice Center'."""
    s = "" if pd.isna(s) else str(s)
    return re.sub(r"\s+", " ", re.sub(r"(?<=[a-z])(?=[A-Z])", " ", s)).strip()


def _purpose(kind: str, text: str) -> str:
    """Every school-district bond is a school measure, whatever it builds: a stadium, buses, a natatorium."""
    if kind in ("ISD", "CCD"):
        return "schools"
    for rx, p in LOCAL_PURPOSE:
        if re.search(rx, text, re.I) and not (p == "general" and purpose_from_text(text) != "unknown"):
            return p if p != "unknown" else FALLBACK.get(kind, "unknown")
    return purpose_from_text(text, FALLBACK.get(kind, "unknown"))


def _off_ballot(d: pd.DataFrame) -> pd.Series:
    """True where a question's votes are out of line with the other questions the same government put that day."""
    total = (d["votesfor"] + d["votesagainst"]).where(lambda t: t >= 20)
    day = total.groupby([d["governmentname"], d["date"]])
    ratio, n = total / day.transform("median"), day.transform("count")
    two = day.transform("max") / day.transform("min") > 1.15
    return ((n > 2) & ((ratio > 1.15) | (ratio < 1 / 1.15))) | ((n == 2) & two)


def _correct(d: pd.DataFrame) -> pd.Series:
    """Apply tx_brb_corrections.csv in place; blank votes mean "drop". Returns the rows that got new votes."""
    fixed = pd.Series(False, index=d.index)
    for f in pd.read_csv(FIXES, dtype={"proposition": str}).itertuples():
        hit = (d["governmentname"] == f.government) & (d["date"] == f.date) & ((d["prop"] == f.proposition) | (f.proposition == "*"))
        if not hit.any():
            raise ValueError(f"correction matches nothing: {f.government} {f.date} {f.proposition}")
        d.loc[hit, ["votesfor", "votesagainst"]] = [f.yes, f.no]
        if pd.isna(f.yes):
            d.loc[hit, "text"] += " {dropped: " + f.why + "}"
        else:
            fixed |= hit
    return fixed


def load() -> pd.DataFrame:
    d = pd.read_csv(DIR / FILE, dtype={"propnumber": str})
    d["raw_date"] = d["electiondate"].str[:10]
    d["prop"] = d["propnumber"].fillna("NR").str.strip()
    d["date"] = [DATES.get(k, k[1]) for k in zip(d["governmentname"], d["raw_date"])]
    text = [_words(a) or _words(b) for a, b in zip(d["purposedescription"], d["purpose"])]
    d["text"] = text
    kind = d["governmenttype"]

    # Counts: placeholders out, corrections in, then whatever does not fit the rest of the ballot out.
    placeholder = (d["votesfor"] + d["votesagainst"] <= 2) & (kind != "WD")
    d.loc[placeholder, ["votesfor", "votesagainst"]] = np.nan
    fixed = _correct(d)
    off = _off_ballot(d)
    d.loc[off, ["votesfor", "votesagainst"]] = np.nan
    d.loc[off, "text"] += " {dropped: votes do not fit the rest of the ballot}"

    # Votes needed, and the result.
    road = kind.isin(["WD", "OSD"]) & d["text"].str.contains(r"\broads?\b|street", case=False) & ~d[
        "governmentname"].str.contains("Transit")
    threshold = pd.Series(np.where(road, 66.6667, 50.0), index=d.index)
    threshold[[k in UNCLEAR_THRESHOLD for k in zip(d["governmentname"], d["date"])]] = np.nan
    worked_out = computed_result(d["votesfor"], d["votesagainst"], threshold).astype("boolean")
    not_final = d["result"].isna() & d["votesfor"].notna()      # latest election, result not entered yet
    passed = d["result"].map({"Carried": True, "Defeated": False}).astype("boolean")
    passed[road | not_final | fixed] = worked_out[road | not_final | fixed]

    names = d["governmentname"].str.replace(r"(ISD)[ab]$", r"\1", regex=True)      # "Wylie ISDb": the county tells them apart
    special = ~kind.isin(GOV_TYPE)
    district = kind.map(KIND)
    for rx, k in KIND_BY_NAME:
        district[special & names.str.contains(rx, case=False)] = k
    refund = d["text"].str.contains(r"^(?:m&o )?(?:refund|refinanc)", case=False) | (      # old debt on new terms, and only that
        d["purpose"].eq("Refund") & d["text"].eq("Maintenance"))
    label = d["purpose"].where(d["purpose"].isin(CATEGORIES), "")
    out = pd.DataFrame({
        "source": "tx_brb",
        "source_ref": "kbmc-qmvg: " + d["governmentname"] + " | " + d["raw_date"] + " | prop " + d["prop"],
        "state": "TX", "date": d["date"], "gov_name": names, "gov_type": kind.map(GOV_TYPE).fillna("special_district"),
        "district_kind": district.where(special),
        "county": d["county"].str.split(r"\s*(?:[-,;+&]|\band\b)\s*", regex=True).str[0],   # the first of several
        "title": d["text"] + np.where(label != "", " [" + label.str.lower() + "]", "") + ", proposition " + d["prop"],
        "mechanism": "bond", "purpose": [_purpose(k, t) for k, t in zip(kind, d["text"])],
        "new_or_renewal": np.where(refund, "renewal", "new"),
        "amount": d["amount"].where(d["amount"] > 0), "amount_kind": "principal",
        "yes": d["votesfor"], "no": d["votesagainst"], "threshold": threshold, "passed": passed,
        "passed_basis": np.where(road | not_final | fixed, "computed", "official"),
    })
    return _merge_split(out, d["prop"])


def _merge_split(out: pd.DataFrame, prop: pd.Series) -> pd.DataFrame:
    """'1.1' and '1.2' with identical votes are one question listed twice: keep one row, and no amount."""
    base = prop.str.replace(r"\.\d+$", "", regex=True)
    key = [out["gov_name"], out["county"], out["date"], base, out["yes"], out["no"]]
    split = prop.str.contains(r"\.\d+$", regex=True) & out["yes"].notna() & (out["yes"] + out["no"] >= 20)
    size = split.groupby(key, dropna=False).transform("sum")
    many = split & (size > 1)
    titles = out["title"].groupby(key, dropna=False).transform(lambda s: " + ".join(dict.fromkeys(s)))
    out.loc[many, "title"] = titles[many]
    out.loc[many, ["amount", "amount_kind"]] = [np.nan, "unknown"]
    first = ~pd.concat([k.rename(i) for i, k in enumerate(key)], axis=1).duplicated()
    return out[~many | first].reset_index(drop=True)


if __name__ == "__main__":
    save("tx_brb", load(), public=True)
