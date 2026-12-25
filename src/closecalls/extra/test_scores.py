"""Test scores by school district, each compared with the other districts of its state in the same year.

    python -m closecalls.extra.test_scores fetch     the raw files, cut down to the rows for all pupils: data/raw/extra/edfacts
    python -m closecalls.extra.test_scores build     data/interim/extra_outcomes/test_scores.parquet

Source. Every state gives the federal government the share of pupils who reach the state's own standard in reading and in math (EDFacts).
We use the copies of the Urban Institute's Education Data Portal, which are free to use if the source is named (ODC-By 1.0). They hold
the school years 2009-10 to 2018-19 and 2020-21. No tests were given in spring 2020. Later years are only on the Department of Education's own
sites, and those turn programs away. A year is named by its autumn, as in the files. Enrollment by grade is from the same portal (Common Core of Data).

The measure (docs/extra_sources_plan.md, section 3). A share is turned into a normal score, with shares below 1 and above 99 percent set to 1 and 99.
The average of the state's districts that year is taken off, and the rest is divided by the spread between those districts. Average and spread
(a standard deviation) count each district by its pupils tested, so that small districts, whose shares jump about by chance, hardly move them.
Chance is still in the spread: 1 percent of its square in the middle state, 9 percent in Vermont, the most. We leave it in.
"score" is the average of reading and math, and is given only where both are there.

Which districts. The districts in the study's list of governments. Charter schools that count as districts of their own are neither in the table nor in
the averages. A share that is given only as a range counts by its middle. Ranges wider than 20 points are left out: that is every district with
15 pupils tested or fewer.

Left out, because districts cannot be compared:
- states and years in which fewer than 70 percent of the pupils in grades 3 to 8 have a result (counted per subject, see tested_by_state)
- states where one district has more than half of the pupils: Hawaii, Nevada and the District of Columbia. There is no spread to speak of
- the state-years in NOT_COMPARABLE

A second measure, score_same_grades, allows for the mix of grades. Some districts have only high schools, or none, and in some years high schools
took a much harder or easier test than the lower grades. It compares each district with what the state's shares, grade by grade, would give
for the grades it tested.

Coverage, checks and what could mislead: docs/data/extra_test_scores.md.
"""
from __future__ import annotations

import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy.stats import norm

from ..geo import FIPS_STATE, ROOT, load_govs
from . import web

DIR = web.DIR / "edfacts"
OUT = ROOT / "data" / "interim" / "extra_outcomes" / "test_scores.parquet"
PORTAL = "https://educationdata.urban.org/csv"
YEARS = [*range(2009, 2019), 2020]
SUBJECTS = ["read", "math"]
WIDEST, LEAST_TESTED, LARGEST = 20, 0.70, 0.50
ALL_GRADES = 99                                    # the files' code
EVERYONE = ["race", "sex", "lep", "homeless", "migrant", "disability", "econ_disadvantaged", "foster_care", "military_connected"]

NOT_COMPARABLE = {
    ("NE", 2009, "math"): "each district used its own math tests; the first state test was in spring 2011 (Nebraska's technical report of 2011, section 1.2)",
    ("VA", 2016, "math"): "the shares for grades 5 to 8 are too low (the portal's own warning)",
}


def _extract(name: str, sql: str, out: Path) -> None:
    """Download one of the portal's large files, keep the rows and columns that `sql` names, and delete it."""
    large = web.get(f"{PORTAL}/{name}", DIR / name.split("/")[-1], seconds=600, least=10**6)
    table = f"""read_csv('{large}', all_varchar=true, header=true, quote='"', escape='"')"""
    db = duckdb.connect()
    db.execute("set memory_limit='1GB'; set threads=2")
    db.execute(f"copy ({sql.format(file=table)}) to '{out}' (format parquet)")
    large.unlink()


def fetch() -> None:
    # In some years the codes are written as decimals (99.0) and the district ids without their leading zeros.
    code, district = "{}::double::int", "lpad(split_part(leaid, '.', 1), 7, '0') as leaid"
    every = " and ".join(f"{code.format(x)} = 99" for x in EVERYONE)
    shares = ", ".join(f"{s}_test_num_valid::double as {s}_n, {s}_test_pct_prof_low::double as {s}_low, {s}_test_pct_prof_high::double as {s}_high, "
                       f"{s}_test_pct_prof_midpt::double as {s}_mid" for s in SUBJECTS)
    for y in YEARS:
        if not (out := DIR / f"all_pupils_{y}.parquet").exists():
            _extract(f"edfacts/districts_edfacts_assessments_{y}.csv", f"select {district}, year::int as year, lea_name, {code.format('fips')} as fips, "
                     f"{code.format('grade_edfacts')} as grade, {shares} from {{file}} where {every} order by 1, 5", out)
        if not (out := DIR / f"enrollment_{y}.parquet").exists():
            _extract(f"ccd/schools_ccd_lea_enrollment_{y}.csv", f"select {district}, year::int as year, {code.format('fips')} as fips, {code.format('grade')} as grade, "
                     f"enrollment::double as enrollment from {{file}} where {code.format('race')} = 99 and {code.format('sex')} = 99 order by 1, 4", out)


def _files(name: str) -> pd.DataFrame:
    d = pd.concat([pd.read_parquet(DIR / f"{name}_{y}.parquet") for y in YEARS], ignore_index=True)
    d["state"] = d["fips"].map(lambda f: FIPS_STATE.get(f"{f:02d}"))
    return d[d["state"].notna()]                                             # the 50 states and D.C.


def shares() -> pd.DataFrame:
    """One row per district, year, grade and subject: pupils tested, share proficient, width of the range. Minus signs are codes for missing."""
    d, parts = _files("all_pupils"), []
    for s in SUBJECTS:
        x = d[["leaid", "state", "year", "grade"]].assign(subject=s, tested=d[f"{s}_n"], share=d[f"{s}_mid"], width=(d[f"{s}_high"] - d[f"{s}_low"]).fillna(0))
        parts.append(x[x["tested"] > 0])
    d = pd.concat(parts, ignore_index=True)
    d.loc[d["share"] < 0, ["share", "width"]] = np.nan
    return d


def tested_by_state(d: pd.DataFrame) -> pd.Series:
    """Pupils with a result over pupils enrolled, grades 3 to 8, by state, year and subject. High schools test once in four years, so they do not count."""
    enrolled = _files("enrollment").query("3 <= grade <= 8 and enrollment > 0").groupby(["state", "year"])["enrollment"].sum()
    every = pd.MultiIndex.from_tuples([(s, y, x) for s, y in enrolled.index for x in SUBJECTS], names=["state", "year", "subject"])
    tested = d[d["grade"].between(3, 8)].groupby(every.names)["tested"].sum().reindex(every, fill_value=0)
    return tested / enrolled.reindex(every.droplevel("subject")).to_numpy()


def normal(share: pd.Series) -> pd.Series:
    return pd.Series(norm.ppf(share.clip(1, 99) / 100), share.index)


def against_state(d: pd.DataFrame, z: pd.Series) -> pd.Series:
    """Distance from the average of the state's districts, in units of the spread between them; both count a district by its pupils tested."""
    groups = [d["state"], d["year"], d["subject"]]
    weight = d["tested"] / d["tested"].groupby(groups).transform("sum")
    z = z - (z * weight).groupby(groups).transform("sum")
    return z / np.sqrt((z**2 * weight).groupby(groups).transform("sum"))


def same_grades(d: pd.DataFrame, by_grade: pd.DataFrame) -> pd.Series:
    """The share a district would have if its pupils in each grade did as well as the state's."""
    key = ["state", "year", "subject", "grade"]
    known = by_grade[by_grade["share"].notna()]
    state = (known["share"] * known["tested"]).groupby([known[k] for k in key]).sum() / known.groupby(key)["tested"].sum()
    g = by_grade.join(state.rename("state_share"), on=key).dropna(subset=["state_share"])
    key = ["leaid", "year", "subject"]
    expected = (g["state_share"] * g["tested"]).groupby([g[k] for k in key]).sum() / g.groupby(key)["tested"].sum()
    return d.join(expected.rename("expected"), on=key)["expected"]


def build() -> pd.DataFrame:
    d = shares()
    part = tested_by_state(d)
    govs = load_govs()
    d = d[("S" + d["leaid"]).isin(set(govs.loc[govs["kind"].eq("school_district"), "gov_id"]))]
    total = d[d["grade"].eq(ALL_GRADES) & d["share"].notna() & d["width"].le(WIDEST)].reset_index(drop=True)
    groups = ["state", "year", "subject"]
    enough = total.join(part.rename("part"), on=groups)["part"].ge(LEAST_TESTED)
    one_giant = total["tested"].div(total.groupby(groups)["tested"].transform("sum")).groupby([total[g] for g in groups]).transform("max").gt(LARGEST)
    apart = pd.Series([k in NOT_COMPARABLE for k in zip(total["state"], total["year"], total["subject"])], total.index)
    total = total[enough & ~one_giant & ~apart].reset_index(drop=True)

    z = normal(total["share"])
    total["score"] = against_state(total, z)
    total["score_same_grades"] = against_state(total, z - normal(same_grades(total, d[d["grade"].ne(ALL_GRADES)])))

    w = total.pivot(index=["leaid", "state", "year"], columns="subject", values=["score", "score_same_grades", "share", "tested", "width"])
    both = lambda name: w[name][SUBJECTS].mean(axis=1, skipna=False)
    t = pd.DataFrame({"score": both("score"), "score_read": w["score"]["read"], "score_math": w["score"]["math"], "tested": w["tested"].mean(axis=1),
                      "width": w["width"].max(axis=1), "share_read": w["share"]["read"], "share_math": w["share"]["math"],
                      "score_same_grades": both("score_same_grades")}).reset_index()
    t.insert(0, "gov_id", "S" + t.pop("leaid"))
    t["year"] = t["year"].astype(int)
    t = t.sort_values(["gov_id", "year"], ignore_index=True)
    assert not t.duplicated(["gov_id", "year"]).any()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    t.to_parquet(OUT, index=False)

    print(f"{len(t):,} rows, {t['score'].notna().sum():,} with a score, {t['gov_id'].nunique():,} districts")
    print("too few pupils tested:", ", ".join(f"{s} {y} {x} {p:.0%}" for (s, y, x), p in part[part < LEAST_TESTED].items()))
    return t


if __name__ == "__main__":
    {"fetch": fetch, "build": build}[sys.argv[1]]()
