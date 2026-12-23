"""School districts: money (F-33 survey), pupils and teachers (Common Core of Data), test scores (Stanford SEDA).

python -m closecalls.outcomes.schools fetch|build|check      (PYTHONPATH=src, about 0.8 GB of downloads)

`year` is the autumn in which the school year starts: 2019 means 2019-20, which the finance files call fiscal 2020.
Stanford's files are free but only to people who accept a data use agreement, so fetch() does not download them.
"""
from __future__ import annotations

import csv
import re
import subprocess
import sys
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from rapidfuzz import fuzz

from closecalls import prices
from closecalls.geo import FIPS_STATE, GOVS, RAW, ROOT, school_key

EDU, SEDA = RAW / "edu", RAW / "seda"
OUT = ROOT / "data" / "interim" / "outcomes"
FETCH = Path(__file__).resolve().parents[1] / "fetch.sh"

NCES = "https://nces.ed.gov/ccd/"
F33 = {                                           # by fiscal year; 1991, 1993 and 1994 were never published by NCES
    1990: "data/txt/sdf901a.txt", 1992: "data/txt/sdf921a.txt", 1995: "data/txt/sdf95c1d.txt",
    1996: "data/txt/sdf96c1b.txt", 1997: "data/txt/sdf97d1a.txt", 1998: "data/txt/sdf981e.txt",
    1999: "data/txt/sdf991c.txt", 2000: "data/txt/sdf001d.txt", 2001: "data/txt/sdf011d.txt",
    2002: "data/zip/sdf021ctxt.zip", 2003: "data/zip/sdf031b.txt.zip", 2004: "data/zip/sdf041b.txt.zip",
    2005: "data/zip/sdf051c.txt.zip", 2006: "data/zip/sdf061a.txt.zip", 2007: "data/zip/sdf071a.txt.zip",
    2008: "data/zip/sdf081a_txt.zip", 2009: "data/zip/SDF091a_txt.zip", 2010: "data/zip/SDF101a_txt.zip",
    2011: "data/zip/sdf11_1a_txt.zip", 2012: "data/zip/sdf121a.zip", 2013: "data/zip/sdf13_1a.zip",
    2014: "data/zip/sdf14_1a_flat.zip", 2015: "data/zip/sdf15_1a.zip", 2016: "data/zip/Sdf16_1a.zip",
    2017: "data/zip/sdf17_1a.zip", 2018: "data/zip/sdf18_1a.zip", 2019: "Data/zip/sdf19_2a.zip",
    2020: "Data/zip/sdf20_2a_txt.zip", 2021: "Data/zip/sdf21_2a_txt.zip", 2022: "Data/zip/sdf22_2a_txt.zip",
    2023: "Data/zip/sdf23_2a.zip", 2024: "Data/txt/sdf24_1a.txt"}
LAYOUT_1992 = "data/txt/sdf921alay.txt"           # the 1992 file has no header row
CENSUS = "https://www2.census.gov/programs-surveys/school-finances/tables/{y}/secondary-education-finance/elsec{file}.txt"
CENSUS_FILL = (1993, 1994)                        # the only source for these years
CENSUS_CHECK = (2020, 2021, 2023, 2024)           # to compare definitions; the 2022 file is cut short on the server
URBAN = "https://educationdata.urban.org/csv/ccd/"

# panel column -> F-33 item
ITEMS = dict(
    enrollment="V33", enrollment_in_schools="MEMBERSCH",
    rev_total="TOTALREV", rev_federal="TFEDREV", rev_state="TSTREV", rev_local="TLOCREV",
    rev_property_tax="T06", rev_parent_government="T02", rev_local_or_state="C24",
    rev_sales_tax="T09", rev_utility_tax="T15", rev_income_tax="T40", rev_other_tax="T99",
    exp_total="TOTALEXP", exp_current="TCURELSC", exp_instruction="TCURINST",
    exp_capital="TCAPOUT", exp_construction="F12", exp_interest="I86", salaries_instruction="Z33",
    debt_start="_19H", debt_issued="_21F", debt_retired="_31F", debt_end="_41F")
STEADY = ["rev_total", "rev_state", "rev_local", "rev_property_tax", "exp_total", "exp_current", "exp_instruction",
          "salaries_instruction", "exp_interest", "debt_retired"]
TEACHERS = ["Z35", "Z36", "Z37", "Z38"]           # regular, special, vocational and other teachers; from fiscal 2004
OTHER = ["V80", "V91", "V92", "D11", "TNONELSE"]
FLAG = {**{c: "FL_" + i.strip("_") for c, i in ITEMS.items()}, "exp_instruction": "FL_E13", "salaries_teachers": "FL_Z35"}
NEEDED = {"LEAID", "NAME", "CENFILE", *ITEMS.values(), *TEACHERS, *OTHER, *FLAG.values(), "FL_V91", "FL_V92"}

# Faults that fill a whole state (first two digits of the id), found by comparing the NCES and Census Bureau files of every
# year with each other and with the years around them.
DEBT = ["debt_start", "debt_issued", "debt_retired", "debt_end"]
SPENDING = ["exp_total", "exp_current", "exp_instruction"]
FROM_CENSUS = {                                                # NCES has it wrong and the Census file right, by fiscal year
    1992: {"34": SPENDING},                                    # New Jersey: benefits paid by the state left out
    1995: {"29": ["rev_property_tax", "rev_local_or_state"]},  # Missouri: sales tax counted as property tax
    2011: {"21": DEBT},                                        # Kentucky: debts listed against the wrong districts
    2012: {"40": ["exp_total", "exp_current"]},                # Oklahoma, to 2014: part of support services missing
    2013: {"13": ["rev_property_tax"],                         # Georgia: none for 14 city districts
           # Massachusetts: no pensions paid by the state, no building, no debt
           "25": ["rev_total", "rev_state", "rev_local", "rev_parent_government", *SPENDING, "exp_capital",
                  "exp_construction", "exp_interest", *DEBT],
           "37": ["exp_total", "exp_interest"],                # North Carolina: no interest
           # Ohio: no debt, a third of the federal money missing. (Repayments are right in NCES, partly zero in the Census.)
           "39": ["rev_total", "rev_federal", "debt_start", "debt_issued", "debt_end"],
           "42": ["exp_total"],                                # Pennsylvania: payments to charter schools counted twice
           "47": ["rev_total", "rev_local", *SPENDING],        # Tennessee: part of instruction and school activities missing
           "40": ["exp_total", "exp_current"],
           "49": ["salaries_instruction"],                     # Utah: 29% too high
           # New Jersey: pensions paid by the state entered as interest earned; borrowing and repayment exchanged
           "34": ["rev_total", "rev_federal", "rev_state", "rev_local", *DEBT],
           # Debts that do not join up with the years on either side, for up to half of the districts
           **{s: DEBT for s in ("04", "21", "23", "26", "28", "33", "38", "50")}},
    2014: {"40": ["exp_total", "exp_current"]},
    2015: {"28": ["exp_total", "exp_capital"],                 # Mississippi: equipment ten times too high
           "39": ["rev_total", "rev_state"]},                  # Ohio: charter schools' money counted, unlike other years
    2016: {"34": ["enrollment"]},                              # New Jersey: other pupils counted in 42 districts
    2021: {"08": SPENDING}}                                    # Colorado: charter schools counted twice, it seems
UNUSABLE = [                                                   # wrong in both files, by autumn
    ("05", (2019, 2020, 2021, 2022), DEBT[1:]),                # Arkansas: yearly repayments entered as borrowing
    ("05", (2020, 2021, 2022), DEBT[:1]),                      #   and carried into the next opening balance
    ("47", (2016,), DEBT[1:]),                                 # Tennessee: the same for one year
    ("47", (2021,), ["debt_end"]),                             # Tennessee: other districts' balances of the year before
    ("28", (2014,), ["debt_retired"]),                         # Mississippi: other districts' repayments
    ("47", (2012,), ["exp_interest"]),                         # Tennessee: a third of the usual sum in many districts,
    ("29", (2018,), ["exp_interest"]),                         #   Missouri: double in all of them,
    ("25", (2021,), ["exp_interest"]),                         #   Massachusetts: four times in many,
    ("36", (2022,), ["exp_interest"]),                         #   New York: up to twenty times in many,
    ("23", (1992,), ["exp_interest"]),                         #   Maine, Oregon: none for 4 in 10 districts that pay it in
    ("41", (1992,), ["exp_interest"]),                         #   the years around,
    ("02", (2012,), ["exp_interest"]),                         #   Alaska: guesses by survey staff, some in the wrong unit
    # Massachusetts: the state's aid, under another heading, spread over the districts like in no other year
    ("25", (1994,), ["rev_total", "rev_state", "rev_local", "rev_parent_government"]),
    ("54", (2011,), ["rev_total", "rev_local"]),               # West Virginia: pensions paid by the state counted twice
    ("21", (1989, 1991, 1992, 1993, 1994, 2000, 2001, 2002), ["exp_capital", "exp_construction"]),  # Kentucky: a part only
    ("49", (2012,), ["salaries_teachers"]),                    # Utah: as salaries_instruction above
    ("29", (1989,), ["rev_local_or_state"]),                   # Missouri, Nevada, Virginia: zero, though the tax existed
    ("32", (1989,), ["rev_local_or_state"]),
    ("51", (1989,), ["rev_local_or_state"])]


# ---------------------------------------------------------------------------------------------------- download
def sources() -> list[tuple[str, Path]]:
    s = [(NCES + p, EDU / "f33_nces" / Path(p).name.lower()) for p in F33.values()]
    s += [(NCES + LAYOUT_1992, EDU / "docs" / Path(LAYOUT_1992).name)]
    census = [(y, f"{y % 100:02d}") for y in (*CENSUS_FILL, *FROM_CENSUS, *CENSUS_CHECK)]
    census += [(y, f"{y % 100:02d}f") for y in FROM_CENSUS if y >= 2011]           # which answers were imputed or adjusted
    s += [(CENSUS.format(y=y, file=f), EDU / "f33_census" / f"elsec{f}.txt") for y, f in census]
    s += [(URBAN + "districts_ccd_finance.csv", EDU / "lea_finance.csv"),
          (URBAN + "school-districts_lea_directory.csv", EDU / "lea_directory.csv"),
          (URBAN + "schools_ccd_lea_enrollment_1986.csv", EDU / "lea_enrollment_1986.csv")]
    return s


def fetch() -> None:
    failed = []
    for url, out in sources():
        if out.exists() and out.stat().st_size > 0:
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        r = subprocess.run(["bash", str(FETCH), url, str(out)], capture_output=True, text=True)
        print(out.name, (r.stdout + r.stderr).strip(), flush=True)
        failed += [url] * (r.returncode != 0)
        time.sleep(1)
    print(f"{len(failed)} downloads failed", *failed, sep="\n  ")
    print("Test scores are not downloaded: a person has to accept the agreement at "
          "https://edopportunity.org/trends/data/ and put the district files in", SEDA)
    if failed:
        sys.exit(f"{len(failed)} downloads failed")


# ---------------------------------------------------------------------------------------------------- finance
def read_nces(fy: int) -> pd.DataFrame:
    """One fiscal year as NCES published it: every unit, whole dollars."""
    names = None
    if fy == 1992:
        layout = (EDU / "docs" / Path(LAYOUT_1992).name).read_text("cp1252")
        names = re.findall(r"(?m)^([A-Z_0-9]+)[ \t]+\d+[ \t]+(?:Character|Numeric)\b", layout)
    d = pd.read_csv(EDU / "f33_nces" / Path(F33[fy]).name.lower(), sep="\t", dtype=str, encoding="cp1252", quoting=3,
                    keep_default_na=False, header=None if names else 0, names=names,
                    usecols=lambda c: c.strip().upper() in NEEDED)
    d.columns = [c.strip().upper() for c in d.columns]
    d["LEAID"] = d["LEAID"].str.strip()
    for c in [*ITEMS.values(), *TEACHERS, *OTHER]:
        d[c] = pd.to_numeric(d[c], errors="coerce") if c in d else np.nan
    return d


def read_census(fy: int) -> pd.DataFrame:
    """The Census Bureau's version of the same survey, turned into NCES units (dollars) and NCES definitions."""
    path = EDU / "f33_census" / f"elsec{fy % 100:02d}.txt"
    with open(path, encoding="cp1252", newline="") as lines:
        header, first = (next(csv.reader(lines)) for _ in range(2))
    names = header + ["spare"] * (len(first) - len(header))               # in later files every row ends in a comma
    d = pd.read_csv(path, dtype=str, encoding="cp1252", header=0, names=names, keep_default_na=False)
    d = d.apply(lambda s: s.str.strip()).rename(columns={"NCESID": "LEAID", "NONELSEC": "TNONELSE"})
    if fy in FROM_CENSUS and fy >= 2011:
        flags = pd.read_csv(path.with_name(path.stem + "f.txt"), dtype=str, encoding="cp1252", sep=None, engine="python")
        d = d.merge(flags.filter(regex="^IDCENSUS$|^FL_"), on="IDCENSUS", how="left", validate="one_to_one")
    asked = [c for c in ("YRDATIND", "YRDATDEP", "YRDAT", "YRDATA") if c in d]
    d = d[d[asked].isin([f"{fy % 100:02d}"]).any(axis=1)].copy()          # a few rows repeat an older year's answers
    for c in [*ITEMS.values(), *TEACHERS, *OTHER]:
        d[c] = pd.to_numeric(d[c], errors="coerce") * (1 if c == "V33" else 1000) if c in d else np.nan
    d["TSTREV"] -= d["C24"]                       # local taxes that the Census counts as state money and NCES as local
    d["TLOCREV"] += d["C24"]
    return d


def tidy(d: pd.DataFrame, fy: int, source: str) -> pd.DataFrame:
    """The columns we keep, with every kind of 'no answer' turned into a missing value."""
    def flagged(col: str, code: str) -> pd.Series:
        f = FLAG.get(col, "FL_" + col)
        return d[f].str.strip().eq(code) if f in d else pd.Series(False, index=d.index)

    o = pd.DataFrame({"gov_id": "S" + d["LEAID"], "name": d["NAME"], "year": fy - 1, "fiscal_year": fy, "source": source})
    for col, item in ITEMS.items():
        o[col] = d[item].where(d[item] >= 0).mask(flagged(col, "M") & (d[item] == 0))   # flag M: 0 means no answer
    paid = pd.DataFrame({c: d[c].where(d[c] >= 0).mask(flagged(c, "M") & (d[c] == 0)) for c in ("V91", "V92")})
    both = paid.sum(axis=1, min_count=1)
    o["payments_private_charter"] = both.mask((both == 0) & paid.isna().any(axis=1))         # 0 only if both answers are 0
    if source == "nces" and fy >= 2009:           # NCES left these payments out of current spending from 2009 on
        paid = o["payments_private_charter"].fillna(0)
        for col in ("exp_current", "exp_instruction"):
            o[col] += paid
        # Flag A: NCES judged that current spending never had them, and added them to the total only. In Georgia, Massachusetts
        # and Rhode Island it did have them, to go by the years around, so they were counted twice.
        twice = flagged("exp_instruction", "A") & d["LEAID"].str[:2].isin(["13", "25", "44"])
        for col in ("exp_total", "exp_current", "exp_instruction"):
            o[col] -= paid.where(twice, 0)
    if source == "nces" and 2009 <= fy <= 2012:   # Arkansas entered building work twice, as capital and as non-school spending
        o["exp_total"] -= d["V80"].clip(lower=0).fillna(0).where(d["LEAID"].str[:2] == "05", 0)
    pay = d[TEACHERS].where(d[TEACHERS] >= 0).sum(axis=1, min_count=4)
    unanswered = flagged("salaries_teachers", "M") | ((pay == 0) & (o["salaries_instruction"] > 0))
    o["salaries_teachers"] = pay.mask(unanswered)
    for name, code, since in (("imputed", "I", 2011), ("adjusted", "A", 1999)):
        listed = pd.Series("", index=d.index)
        for col in FLAG:
            listed += np.where(flagged(col, code), col + " ", "")
        o[name] = listed.str.strip() if fy >= since and FLAG["enrollment"] in d else None
    return o[(o["rev_total"] > 0) | (o["exp_total"] > 0)]


def mend(d: pd.DataFrame, fy: int) -> pd.DataFrame:
    """Put in the Census Bureau's figures listed in FROM_CENSUS. A district that its file lacks loses them."""
    census = tidy(read_census(fy), fy, "census").drop_duplicates("gov_id", keep=False).set_index("gov_id")
    for state, cols in FROM_CENSUS[fy].items():
        here = d["gov_id"].str[1:3] == state
        theirs = census.reindex(d.loc[here, "gov_id"])
        d.loc[here, cols] = theirs[cols].to_numpy()
        for note in ("imputed", "adjusted"):
            if theirs[note].notna().any():
                d.loc[here, note] = [
                    " ".join([c for c in ours.split() if c not in cols] + [c for c in new.split() if c in cols])
                    for ours, new in zip(d.loc[here, note], theirs[note].fillna(""))]
        d.loc[here, "source"] = "nces+census"
    return d


def false_zeros(d: pd.DataFrame) -> np.ndarray:
    """Opening and closing debts of zero that mean 'no answer' (one row per row of `d`, sorted by district and year).

    A balance cannot change overnight, so a zero next to more than $100,000 on the other side of the year end is false.
    So are all the zeros of a longer run, if one of its ends is false like that and the other end is too, or does not
    fit what the district borrowed and repaid in the year. A debt paid off in one year and a new one years later is real.
    """
    debt, gov, year = d[["debt_start", "debt_end"]].to_numpy(), d["gov_id"].to_numpy(), d["year"].to_numpy()
    next_year = (gov[1:] == gov[:-1]) & (np.diff(year) == 1)
    overnight = np.full(debt.shape, np.nan)
    overnight[1:, 0] = np.where(next_year, debt[:-1, 1], np.nan)
    overnight[:-1, 1] = np.where(next_year, debt[1:, 0], np.nan)
    borrowed = (d["debt_issued"].fillna(0) - d["debt_retired"].fillna(0)).to_numpy()
    by_the_books = np.column_stack([debt[:, 1] - borrowed, debt[:, 0] + borrowed])

    zero = (debt == 0).ravel()
    false = zero & (overnight > 1e5).ravel()
    doubt = false | (zero & (by_the_books > 1e5).ravel())
    new_district = np.zeros(debt.shape, bool)
    new_district[:, 0] = np.r_[True, gov[1:] != gov[:-1]]
    run = np.cumsum(~zero | new_district.ravel())
    r = pd.DataFrame({"run": run, "false": false, "doubt": doubt})[zero].groupby("run").agg(
        first=("doubt", "first"), last=("doubt", "last"), some=("false", "any"))
    whole = r.index[r["first"] & r["last"] & r["some"]]
    return (false | (zero & np.isin(run, whole))).reshape(debt.shape)


def blank_holes(d: pd.DataFrame) -> pd.DataFrame:
    """Turn zeros, and state-wide near-zeros, that cannot be true into missing values. `blanked` names the items removed."""
    d = d.sort_values(["gov_id", "year"], ignore_index=True)
    state, listed = d["gov_id"].str[1:3], {}

    def blank(col: str, where) -> None:
        gone = where & d[col].notna()
        listed[col] = listed.get(col, False) | gone
        d[col] = d[col].mask(gone)

    for wrong, years, cols in UNUSABLE:
        for col in cols:
            blank(col, (state == wrong) & d["year"].isin(years))
    # Virginia from 2014: missing answers filled with Albemarle County's interest and opening debt, up to 28 times. The debt
    # is then carried on for years.
    others = (state == "51") & (d["year"] >= 2014) & (d["gov_id"] != "S5100090")
    filler = others & (d["exp_interest"] == 4_269_000)
    blank("exp_interest", filler)
    blank("exp_total", filler)
    joined = (d["gov_id"] == d["gov_id"].shift()) & ((d["debt_start"] / d["debt_end"].shift() - 1).abs() <= 0.01)
    chain = (~joined).cumsum()
    carried = others & chain.isin(chain[others & (d["debt_start"] == 85_373_000)])
    blank("debt_start", carried)
    blank("debt_end", carried)
    # Illinois 2012: payments to private schools stand in other districts' rows, and are part of these three totals.
    paid = d["payments_private_charter"] > 0
    paid |= paid.groupby(d["gov_id"]).shift(fill_value=False) | paid.groupby(d["gov_id"]).shift(-1, fill_value=False)
    for col in ("exp_total", "exp_current", "exp_instruction", "payments_private_charter"):
        blank(col, (state == "17") & (d["year"] == 2012) & paid)
    # Nobody spends a million dollars on no pupils: the count is missing, or belongs to other districts.
    blank("enrollment", (d["enrollment"] == 0) & (d["exp_current"] > 1e6))
    # Borrowing and repayment that only add up when exchanged.
    grew, net = d["debt_end"] - d["debt_start"], d["debt_issued"] - d["debt_retired"]
    exchanged = ((grew + net).abs() <= 1000) & ((grew - net).abs() > 1000) & (d["debt_start"] > 0) & (d["debt_end"] > 0)
    blank("debt_issued", exchanged)
    blank("debt_retired", exchanged)

    # One district, one year: totals, debts, and money that flows every year.
    for total, other in (("rev_total", "exp_total"), ("exp_total", "rev_total")):
        none = (d[total] == 0) & (d[other] > 1e6)         # nobody spends a million dollars out of nothing, or the reverse
        for col in [c for c in ITEMS if c.startswith(total[:4])]:
            blank(col, none)
    opening, closing = false_zeros(d).T
    sums = d["debt_start"].fillna(0) + d["debt_issued"].fillna(0) - d["debt_retired"].fillna(0) - d["debt_end"].fillna(0)
    adds_up = sums.abs() <= 1000                  # with a false zero in the sum, another figure must be false too
    for col, false in (("debt_start", opening), ("debt_end", closing), ("debt_issued", False), ("debt_retired", False)):
        blank(col, false | ((opening | closing) & adds_up))
    for col in STEADY:                            # zero, or in the wrong unit: under a hundredth of the years on both sides
        by = d.groupby("gov_id")[col]
        least = np.minimum(by.shift(), by.shift(-1))
        blank(col, (least > 1e6) & (d[col] < least / 100))

    # A whole state: most of the districts with money both before and after show none.
    in_state = lambda s: pd.MultiIndex.from_arrays([state, d["year"]]).isin(s)
    for col in ("exp_capital", "exp_construction", "debt_retired", "payments_private_charter"):
        known = d[d[col].notna()]
        by = known.groupby("gov_id")[col]
        both = known[(by.shift() > 0) & (by.shift(-1) > 0)]
        s = (both[col] == 0).groupby([state, both["year"]]).agg(["mean", "size"])
        blank(col, in_state(s.index[(s["mean"] > 0.5) & (s["size"] >= 15)]))

    # A whole state: under a quarter of the years on both sides (of the one next to it, in the first and last year).
    # Maryland 2016 has no debt in the source, for example.
    for col in ("debt_start", "debt_end", "exp_construction", "exp_interest"):
        m = d.groupby([state, "year"])[col].mean().unstack("year")
        many = d.groupby([state, "year"]).size().unstack("year") >= 15
        before, after = m.ffill(axis=1).shift(1, axis=1), m.bfill(axis=1).shift(-1, axis=1)
        first, last = m.columns == m.columns.min(), m.columns == m.columns.max()
        hole = many & ((m < before / 4) | first) & ((m < after / 4) | last)
        gone = in_state(hole.stack()[lambda h: h].index)
        for c in ([col, "debt_issued"] if col.startswith("debt") else [col]):
            blank(c, gone)
    d["blanked"] = sum((pd.Series(np.where(w, c + " ", ""), index=d.index) for c, w in listed.items()),
                       pd.Series("", index=d.index)).str.strip()
    return d


def mark_jumps(d: pd.DataFrame) -> pd.DataFrame:
    """Flag the years in which a district's pupil count stops being comparable with the year before.

    enroll_jump  'spike'      moved by more than about 20% (and 30 pupils) and was back the next time
                 'shift'      moved by that much and stayed there. After a gap in the data, by more than 10% a year
                 'statewide'  over a tenth of the state's districts (and three times its usual share) moved like that at
                              once, or its typical district moved 5% more or less than the nation's, or in over 15% of
                              its districts the count moved 5% more or less than the pupils in the district's own
                              schools (known from 2009): nearly always a change in who is counted, not in the
                              children. Set on every district in the state
    segment      goes up by one at each 'shift' and 'statewide': compare two years only if they have the same segment
    """
    d = d.sort_values(["gov_id", "year"], ignore_index=True)
    x = d.loc[d["enrollment"] > 0, ["gov_id", "year", "enrollment", "enrollment_in_schools"]].copy()
    by = x.groupby("gov_id")
    before, after = by["enrollment"].shift(), by["enrollment"].shift(-1)
    gap, change = x["year"] - by["year"].shift(), np.log(x["enrollment"] / before)
    moved = (change.abs() > (0.1 * gap).clip(lower=0.2)) & ((x["enrollment"] - before).abs() >= 30)
    spike = moved & (np.log(after / before).abs() < 0.1)
    way_back = spike.groupby(x["gov_id"]).shift(fill_value=False)
    x["jump"] = np.select([spike, moved & ~way_back], ["spike", "shift"], "")

    own = x["enrollment_in_schools"].where(x["enrollment_in_schools"] > 0)
    drift = (change - np.log(own / own.groupby(x["gov_id"]).shift())).abs()
    big = x.assign(state=x["gov_id"].str[1:3], moved=moved, change=change, drift=(drift > 0.05).where(drift.notna()))
    s = big[(gap <= 2) & (before >= 200)].groupby(["state", "year"]).agg(
        n=("moved", "size"), share=("moved", "mean"), typical=("change", "median"),
        known=("drift", "count"), drift=("drift", lambda b: b.astype(float).mean()))
    usual = s.groupby("state")["share"].transform("median")
    apart = (s["typical"] - s.groupby("year")["typical"].transform("median")).abs()
    odd = s.index[((s["n"] >= 15) & (((s["share"] > 0.1) & (s["share"] > 3 * usual)) | (apart > 0.05)))
                  | ((s["known"] >= 15) & (s["drift"] > 0.15))]
    statewide = pd.MultiIndex.from_arrays([d["gov_id"].str[1:3], d["year"]]).isin(odd)

    jump = x["jump"].reindex(d.index).fillna("")
    d["enroll_jump"] = np.where((jump == "") & statewide, "statewide", jump)
    d["segment"] = ((jump == "shift") | statewide).groupby(d["gov_id"]).cumsum().astype("int16")
    return d


def renumbered(d: pd.DataFrame) -> pd.DataFrame:
    """Districts that went on under a new id: one id stops, another starts within two years, same state, same name,
    size within 25%. Pairs that are not one-to-one are left out."""
    x = d[d["enrollment"] > 0].sort_values(["gov_id", "year"])
    s = x.groupby("gov_id").agg(first=("year", "min"), last=("year", "max"), name0=("name", "first"),
                                name1=("name", "last"), n0=("enrollment", "first"), n1=("enrollment", "last")).reset_index()
    s["state"] = s["gov_id"].str[1:3]
    p = s[s["last"] < s["last"].max()].merge(s[s["first"] > s["first"].min() + 1], on="state", suffixes=("_old", "_new"))
    p = p[(p["first_new"] - p["last_old"]).between(1, 2) & (p["n0_new"] / p["n1_old"]).between(0.8, 1.25)]
    same = [fuzz.ratio(school_key(a)[0], school_key(b)[0]) >= 85 for a, b in zip(p["name1_old"], p["name0_new"])]
    p = p[same]
    return p.drop_duplicates("gov_id_old", keep=False).drop_duplicates("gov_id_new", keep=False)


def add_new_ids(d: pd.DataFrame) -> pd.DataFrame:
    pairs = renumbered(d)
    d["renumbered_to"] = d["gov_id"].map(pairs.set_index("gov_id_old")["gov_id_new"])
    d["renumbered_from"] = d["gov_id"].map(pairs.set_index("gov_id_new")["gov_id_old"])
    return d.drop(columns="name")


def cpi_school_year() -> pd.Series:
    """Average CPI-U from July of `year` to the June after, the fiscal year of most districts (1982-84 = 100)."""
    m = prices.monthly()
    y = m.groupby(np.where(m.index.month >= 7, m.index.year, m.index.year - 1)).agg(["mean", "size"])
    return y.loc[y["size"] == 12, "mean"].round(3)


def school_ids() -> set:
    g = pd.read_parquet(GOVS, columns=["gov_id", "kind"])
    return set(g.loc[g["kind"] == "school_district", "gov_id"])


def save(d: pd.DataFrame, name: str) -> None:
    if d.duplicated([c for c in ("gov_id", "year", "subject") if c in d]).any():
        raise ValueError(f"{name}: more than one row per government and period")
    OUT.mkdir(parents=True, exist_ok=True)
    d.to_parquet(OUT / f"{name}.parquet", index=False, compression="zstd")
    print(f"{name}: {len(d):,} rows, {d['gov_id'].nunique():,} districts, {d['year'].min()}-{d['year'].max()}", flush=True)


def charters(directory: pd.DataFrame, finance: pd.DataFrame) -> set:
    """Charter school operators, which can neither tax nor hold a vote. The master list has them because NCES first coded
    them as ordinary districts. It also codes some real districts in Oregon and California as charters: those levy a tax."""
    last = directory.dropna(subset=["agency_type"]).sort_values("year").groupby("leaid")["agency_type"].last()
    return set("S" + last.index[last == 7]) - set(finance.loc[finance["rev_property_tax"] > 0, "gov_id"])


def build_finance(directory: pd.DataFrame) -> pd.DataFrame:
    ids, parts = school_ids(), []
    for fy in sorted([*F33, *CENSUS_FILL]):
        d = tidy(read_census(fy), fy, "census") if fy in CENSUS_FILL else tidy(read_nces(fy), fy, "nces")
        d = mend(d, fy) if fy in FROM_CENSUS else d
        d = d[d["gov_id"].isin(ids)]
        parts.append(d.drop_duplicates("gov_id", keep=False) if fy in CENSUS_FILL else d)     # 1993: five ids used twice
    d = add_new_ids(mark_jumps(blank_holes(pd.concat(parts, ignore_index=True))))
    d["cpi_u"] = d["year"].map(cpi_school_year())
    kind = directory.assign(gov_id="S" + directory["leaid"])[["gov_id", "year", "agency_type"]]
    d = d.merge(kind, how="left", on=["gov_id", "year"], validate="one_to_one")
    d["charter"] = d["gov_id"].isin(charters(directory, d))
    first = ["gov_id", "year", "fiscal_year", "agency_type", "charter", "enrollment", "enrollment_in_schools"]
    last = ["cpi_u", "imputed", "adjusted", "blanked", "enroll_jump", "segment", "renumbered_to", "renumbered_from", "source"]
    d = d[first + [c for c in d if c not in first + last] + last]
    save(d, "school_finance")
    return d


# ---------------------------------------------------------------------------------------------------- enrolment
def read_directory() -> pd.DataFrame:
    """Every education agency and year in the Common Core of Data, with 'no answer' codes turned into missing."""
    con = duckdb.connect()
    con.execute("SET threads=2; SET memory_limit='1500MB'")
    d = con.execute(f"""
        SELECT leaid, year::INT AS year, lea_name AS name, agency_type, boundary_change_indicator AS boundary_change,
               enrollment, teachers_total_fte AS teachers_fte
        FROM read_csv('{EDU / 'lea_directory.csv'}', all_varchar=true, header=true)""").df()
    for c in ("agency_type", "boundary_change", "enrollment", "teachers_fte"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
        d[c] = d[c].where(d[c] >= 0)
    old = pd.read_csv(EDU / "lea_enrollment_1986.csv", dtype={"leaid": str}).query("grade == 99 and enrollment >= 0")
    old = old.set_index("leaid")["enrollment"]    # 1986 counts are in a file of their own
    in86 = d["year"] == 1986
    d.loc[in86, "enrollment"] = d.loc[in86, "leaid"].map(old)
    # A district with pupils has teachers. Whole states are recorded as zero in some years.
    d["teachers_fte"] = d["teachers_fte"].mask((d["teachers_fte"] == 0) & ~(d["enrollment"] == 0))
    return d


def build_enrollment(directory: pd.DataFrame, finance: pd.DataFrame) -> pd.DataFrame:
    d = directory.assign(gov_id="S" + directory["leaid"])
    d = d[d["gov_id"].isin(school_ids())]
    d = d[d["enrollment"].notna() | d["teachers_fte"].notna()].drop(columns="leaid")
    d = d.merge(finance[["gov_id", "year", "enrollment_in_schools"]], how="left", on=["gov_id", "year"])
    d = add_new_ids(mark_jumps(d))
    d["charter"] = d["gov_id"].isin(charters(directory, finance))
    d = d[["gov_id", "year", "enrollment", "teachers_fte", "enrollment_in_schools", "agency_type", "charter",
           "boundary_change", "enroll_jump", "segment", "renumbered_to", "renumbered_from"]]
    save(d, "school_enrollment")
    return d


# ---------------------------------------------------------------------------------------------------- test scores
def build_scores() -> None:
    """Long table of district scores by year and subject, averaged over grades 3 to 8, all pupils.

    Reads whatever SEDA administrative-district 'annual ... gcs' files a person has put in data/raw/seda (if two hold the
    same district and year, the last by file name counts). On the GCS scale one unit is one school grade, and SEDA
    describes it as comparable across states, grades and years.
    Never run on real files: tested only on a made-up file with SEDA's column names.
    """
    parts = []
    for f in sorted(SEDA.glob("*.csv")):
        d = pd.read_csv(f, dtype={"sedaadmin": str}, low_memory=False)
        if not {"sedaadmin", "year", "subgroup"} <= set(d.columns):
            continue
        d = d[d["subgroup"] == "all"]
        for col in d.columns:
            m = re.fullmatch(r"gcs_mn_(avg|mth|rla)_ol", col)
            if m:
                parts.append(pd.DataFrame({
                    "gov_id": "S" + d["sedaadmin"].str.zfill(7), "year": d["year"] - 1,       # SEDA counts by spring
                    "subject": {"avg": "pooled", "mth": "math", "rla": "reading"}[m[1]], "score": d[col],
                    "score_se": d[col + "_se"], "tests": d["tot_asmts"], "file": f.name}))
    if not parts:
        print("test_scores: not built. No SEDA file in", SEDA, "(a person has to accept the data use agreement)")
        return
    d = pd.concat(parts).dropna(subset=["score"]).sort_values(["gov_id", "year", "subject", "file"])
    save(d.drop_duplicates(["gov_id", "year", "subject"], keep="last"), "test_scores")


def build() -> None:
    directory = read_directory()
    build_enrollment(directory, build_finance(directory))
    build_scores()


# ---------------------------------------------------------------------------------------------------- checks
# "United States" rows of the Census Bureau's published summaries, in thousands of dollars: tables 1, 4, 9 and 10 of
# elsec02_sttables.xls, elsec10_sttables.xls, elsec20_sumtables.xls and elsec24_sumtables.xlsx, in the CENSUS folders.
PUBLISHED_MONEY = pd.DataFrame(
    [(2002, 419797506, 32703469, 207374637, 179719400, 116056749, 370533900, 52921115, 39700570, 40805921, 219303738),
     (2010, 592895329, 73967088, 257746984, 261181257, 169185532, 523282718, 59356069, 46950951, 48163010, 399000528),
     (2020, 771243767, 57778738, 362376969, 351088060, 229821757, 668193672, 83959605, 68510655, 76162615, 505568725),
     (2024, 994922042, 115084579, 450044318, 429793145, 272092819, 842343346, 113087706, 90159192, 64151726, 571571050)],
    columns=["fiscal_year", "revenue", "federal", "state", "local", "property tax", "current spending", "capital",
             "construction", "debt issued", "debt at end"]).set_index("fiscal_year")
# NCES Digest of Education Statistics tables 203.20 (2024 edition) and 208.30 (2023 edition), 50 states and DC.
PUBLISHED_PUPILS = {1990: 41216683, 2000: 47203539, 2011: 49521669, 2019: 50796445, 2023: 49516361}
PUBLISHED_TEACHERS = {2000: 2941461, 2012: 3109101, 2018: 3169762, 2020: 3195800, 2022: 3228895}
URBAN_NAME = dict(
    rev_total="rev_total", rev_federal="rev_fed_total", rev_state="rev_state_total", rev_local="rev_local_total",
    rev_property_tax="rev_local_prop_tax", exp_total="exp_total", exp_current="exp_current_elsec_total",
    exp_instruction="exp_current_instruction_total", exp_capital="outlay_capital_total",
    exp_construction="outlay_capital_construction", salaries_instruction="salaries_instruction",
    debt_issued="debt_longterm_issued_FY", debt_end="debt_longterm_outstand_end_FY",
    enrollment="enrollment_fall_responsible")
DOZEN = {"2502790": "Boston MA", "2508610": "Newton MA", "3302610": "Derry NH", "3620580": "New York City NY",
         "3904380": "Columbus OH", "5508520": "Madison WI", "1709930": "Chicago IL", "4823640": "Houston TX",
         "4820010": "Frisco TX", "2200840": "Jefferson LA", "5307710": "Seattle WA", "0622710": "Los Angeles CA"}


def check_published_totals() -> None:
    """Every unit in the Census survey (not only the panel's districts) against the published national figures."""
    rows = []
    for fy, pub in PUBLISHED_MONEY.iterrows():
        d = read_nces(fy)
        d = d[d["CENFILE"] == "1"].select_dtypes("number").clip(lower=0).fillna(0).sum() / 1000
        paid = d["V91"] + d["V92"] if fy >= 2009 else 0
        ours = dict(zip(pub.index, [            # published revenue leaves out money passed between districts (D11)
            d["TOTALREV"] - d["D11"], d["TFEDREV"], d["TSTREV"] + d["C24"], d["TLOCREV"] - d["C24"] - d["D11"],
            d["T06"], d["TCURELSC"] + d["TNONELSE"] + paid, d["TCAPOUT"], d["F12"], d["_21F"], d["_41F"]]))
        rows.append((pd.Series(ours) / pub - 1).mul(100).round(2).rename(fy))
    print("Finance: our national sum against the published one, % difference", pd.DataFrame(rows).to_string(), sep="\n")
    d = duckdb.sql(f"""SELECT year::INT AS year, sum(greatest(enrollment::DOUBLE, 0)) AS pupils,
                              sum(greatest(teachers_total_fte::DOUBLE, 0)) AS teachers
                       FROM read_csv('{EDU / 'lea_directory.csv'}', all_varchar=true, header=true)
                       WHERE fips::INT <= 56 AND NOT (year::INT < 1991 AND fips::INT IN (3, 14, 43, 52))
                       GROUP BY 1""").df().set_index("year")       # 3, 14, 43, 52 were codes for territories
    for name, pub in (("pupils", PUBLISHED_PUPILS), ("teachers", PUBLISHED_TEACHERS)):
        print(f"All agencies, {name}, % off the published total:",
              {y: round(float(100 * (d.loc[y, name] / v - 1)), 2) for y, v in pub.items()})


def check_versions(f: pd.DataFrame) -> None:
    """The same years as published by two other hands: the Urban Institute's compilation and the Census Bureau."""
    ours = f.assign(leaid=f["gov_id"].str[1:], paid=f["payments_private_charter"].fillna(0).where(f["year"] >= 2008, 0))
    ours["exp_current"] -= ours["paid"]
    ours["exp_instruction"] -= ours["paid"]
    same = ", ".join(f"avg((o.{a} = u.{b}::DOUBLE)::INT) AS {a}" for a, b in URBAN_NAME.items())
    con = duckdb.connect()
    con.execute("SET threads=2; SET memory_limit='1500MB'")
    con.register("ours", ours)
    u = con.execute(f"""SELECT o.year, count(*) AS n, {same}
                        FROM ours o JOIN read_csv('{EDU / 'lea_finance.csv'}', all_varchar=true, header=true) u
                          ON o.leaid = u.leaid AND o.year = u.year::INT
                        GROUP BY 1 ORDER BY 1""").df().set_index("year")
    print("Share of districts where the Urban Institute file has the same value", u.round(3).to_string(), sep="\n")
    rows = []
    for fy in CENSUS_CHECK:
        m = f[f["fiscal_year"] == fy].merge(tidy(read_census(fy), fy, "census"), on="gov_id", suffixes=("", "_c"))
        rows.append(pd.Series({"n": len(m)} | {
            c: ((m[c].fillna(0) - m[c + "_c"].fillna(0)).abs() <= 1000).mean().round(3)
            for c in URBAN_NAME if c != "enrollment"}, name=fy))
    print("Share within $1,000 of the Census Bureau file, after the same conversions", pd.DataFrame(rows).to_string(), sep="\n")


def check_coverage(f: pd.DataFrame, e: pd.DataFrame) -> None:
    ids = school_ids()
    d = read_directory()
    d["gov_id"] = "S" + d["leaid"]
    d = d[d["gov_id"].isin(ids) & d["agency_type"].isin([1, 2]) & (d["enrollment"] > 0)]
    d = d.merge(f.loc[f["rev_total"] > 0, ["gov_id", "year", "rev_total"]], how="left", on=["gov_id", "year"])
    d["has"] = d["rev_total"].notna()
    by = d.groupby("year").agg(districts=("has", "size"), with_finance=("has", "mean"))
    by["teachers"] = e[e["enrollment"] > 0].groupby("year")["teachers_fte"].apply(lambda s: s.notna().mean())
    print("Regular districts with pupils: share with finance and teacher figures", by.round(3).T.to_string(), sep="\n")
    s = d[d["year"].between(1989, 2023) & (d["year"] != 1990)].groupby([d["gov_id"].str[1:3], "year"])["has"].mean()
    low = s[s < 0.9]
    print("State-years with finance for under 90% of them:",
          ", ".join(f"{FIPS_STATE[a]} {y}: {v:.0%}" for (a, y), v in low.items()))


def check_breaks(f: pd.DataFrame) -> None:
    """State-years in which the typical district's figure moved very differently from the typical state's."""
    limit = dict(rev_total=.12, rev_local=.25, rev_state=.25, rev_property_tax=.25, exp_total=.15, exp_current=.1,
                 exp_instruction=.12, salaries_instruction=.12, salaries_teachers=.15, debt_end=.35)
    d = f.sort_values(["gov_id", "year"])
    state, step = d["gov_id"].str[1:3], d.groupby("gov_id")["year"].diff()
    for col, far in limit.items():
        x = np.log(d[col].where(d[col] > 0))
        g = x.groupby(d["gov_id"]).diff()[step <= 2].dropna()
        s = g.groupby([state, d["year"]]).agg(["size", "median"])
        s = s[s["size"] >= 10]["median"]
        odd = s[(s - s.groupby(level=1).transform("median")).abs() > far]
        print(f"{col}, typical change off by more than {far}:",
              " ".join(f"{FIPS_STATE[a]}{y}:{v:+.2f}" for (a, y), v in odd.items()) or "none")


def check_misplaced(f: pd.DataFrame) -> None:
    """Figures that seem to belong to other districts: a state's districts line up in another order than in the years
    before and after, which agree with each other, or many of them have the same odd amount."""
    d = f[~f["charter"]]
    for col in [*STEADY, "debt_start", "debt_end"]:
        w, found = d.pivot(index="gov_id", columns="year", values=col).where(lambda v: v > 0), []
        for state, x in w.groupby(w.index.str[1:3]):
            for years in zip(w, w.columns[1:], w.columns[2:]):
                r = x[list(years)].dropna()
                c = r.rank().corr().to_numpy()
                if len(r) >= 15 and c[0, 2] - max(c[0, 1], c[1, 2]) > 0.12:
                    found.append(f"{FIPS_STATE[state]}{years[1]}")
        odd = d[(d[col] >= 1e6) & (d[col] % 1e5 != 0)].groupby([d["gov_id"].str[1:3], "year", col]).size()
        same = [f"{FIPS_STATE[a]}{y} {n} times {v:,.0f}" for (a, y, v), n in odd[odd >= 6].items()]
        print(f"{col}, in another order for one year:", " ".join(found) or "none", "| repeated:", ", ".join(same) or "none")


def check() -> None:
    f, e = pd.read_parquet(OUT / "school_finance.parquet"), pd.read_parquet(OUT / "school_enrollment.parquet")
    for name, d in (("school_finance", f), ("school_enrollment", e)):
        print(f"{name}: {len(d):,} rows, {d['gov_id'].nunique():,} districts, {d['year'].min()}-{d['year'].max()}, repeated "
              f"rows {d.duplicated(['gov_id', 'year']).sum()}, ids not in govs {(~d['gov_id'].isin(school_ids())).sum()}")
        print("  jumps", d.loc[d["enroll_jump"] != "", "enroll_jump"].value_counts().to_dict(), "statewide:",
              " ".join(f"{FIPS_STATE[a]}{y}" for a, y in d[d["enroll_jump"] == "statewide"].groupby(
                  [d["gov_id"].str[1:3], "year"]).size().index))
        print("  districts that go on under a new id:", d.loc[d["renumbered_to"].notna(), "gov_id"].nunique(),
              "| charter operators:", d.loc[d["charter"], "gov_id"].nunique(), "in", d["charter"].sum(), "rows")
    gone = f["blanked"].str.get_dummies(" ").drop(columns="", errors="ignore")
    print(f"Impossible figures removed in {(f['blanked'] != '').sum():,} rows:", gone.sum().to_dict())
    share = gone.groupby([f["gov_id"].str[1:3], f["year"]]).mean()
    whole = [f"{FIPS_STATE[a]} {y} {c}" for c in share for (a, y), v in share[c].items() if v > 0.8]
    print("  in a whole state:", ", ".join(w for w in whole if w[:2] not in ("HI", "DC")))
    by = f.groupby("gov_id")
    last, opening = by["debt_end"].shift().where(f["year"] - by["year"].shift() == 1), f["debt_start"]
    both = (opening > 1e5) & (last > 1e5)
    off = np.log(opening[both] / last[both]).abs()
    print(f"Opening debt is last year's closing debt within 1%: {(off < 0.01).mean():.1%}; off by over a quarter: "
          f"{(off > 0.25).mean():.1%}, of {len(off):,} pairs of years")
    debt = f[["debt_start", "debt_issued", "debt_retired", "debt_end"]].dropna()
    debt = debt[debt.max(axis=1) > 1e5]
    left = (debt["debt_start"] + debt["debt_issued"] - debt["debt_retired"] - debt["debt_end"]).abs()
    fits = (left <= (0.01 * debt.max(axis=1)).clip(lower=1000)).groupby([f["gov_id"].str[1:3], f["year"]]).agg(["mean", "size"])
    low, usual = fits[(fits["mean"] < 0.7) & (fits["size"] >= 30)]["mean"], np.average(fits["mean"], weights=fits["size"])
    print(f"Opening + issued - repaid = closing in {usual:.1%} of rows; under 70% in",
          " ".join(f"{FIPS_STATE[a]}{y}:{v:.0%}" for (a, y), v in low.items()))
    reached = by["debt_start"].shift(-1).where(by["year"].shift(-1) - f["year"] == 1) - f["debt_start"]
    net = f["debt_issued"] - f["debt_retired"]
    turned = ((reached + net).abs() <= 0.02 * net.abs() + 1000)[(net.abs() > 1e5) & reached.notna()]
    turned = turned.groupby([f["gov_id"].str[1:3], f["year"]]).agg(["mean", "size"])
    turned = turned[(turned["mean"] > 0.3) & (turned["size"] >= 15)].index
    print("Next year's opening debt fits only with borrowing and repayment exchanged:",
          " ".join(f"{FIPS_STATE[a]}{y}" for a, y in turned) or "none")
    print("CPI-U, July to June:", f.groupby("year")["cpi_u"].first().iloc[[0, 10, 20, 30, -1]].to_dict())
    check_published_totals()
    check_versions(f)
    check_coverage(f, e)
    check_breaks(f)
    check_misplaced(f)
    t = f[f["gov_id"].isin(["S" + i for i in DOZEN]) & f["year"].isin([1991, 2001, 2011, 2019, 2023])].copy()
    t["district"] = t["gov_id"].str[1:].map(DOZEN)
    for c in ("rev_total", "exp_current"):
        t[c + "_per_pupil"] = (t[c] / t["enrollment"]).round()
    for c in ("rev_total", "rev_property_tax", "exp_construction", "debt_end"):
        t[c + "_m"] = (t[c] / 1e6).round(1)
    print(t.sort_values(["district", "year"])[["district", "year", "enrollment", "enrollment_in_schools", "rev_total_m",
          "rev_property_tax_m", "exp_construction_m", "debt_end_m", "rev_total_per_pupil", "exp_current_per_pupil",
          "enroll_jump", "segment"]].to_string(index=False))


if __name__ == "__main__":
    {"fetch": fetch, "build": build, "check": check}[sys.argv[1]]()
