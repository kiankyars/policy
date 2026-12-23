"""Oregon: school and community-college bond and local option levy elections, May 1997 to November 2026.

Source: the Oregon School Boards Association's public results table (members of the association report to it):
https://osba.enviseams.com/MyResources/links/bond-elections. It gives votes for and against, the amount or rate, and
whether the measure passed. The source's word for the result is kept (passed_basis "official"), though OSBA is an
association, not an election office.

What a measure needs. A simple majority, always. But from 1997 to 2008 property-tax measures also needed half of the
district's registered voters to turn out, except at general elections in even-numbered years (Oregon Constitution,
Article XI, section 11, from Measure 47 of 1996 and Measure 50 of 1997). Measure 56, approved 4 November 2008, ended
that for May and November elections: https://ballotpedia.org/Oregon_Ballot_Measure_56_(2008) and
https://www.oregonlegislature.gov/bills_laws/Pages/OrConst.aspx. Where fewer than half turned out the measure failed
whatever the vote, so there was no line to cross at 50%. Those elections are given no threshold, which sends them, won
or lost, to the rejected file. The turnout is the source's own. After 2008 the test still applied to elections in March
and September; the table has four of those, and none fell short on turnout.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from ..geo import RAW
from .common import save

DIR = RAW / "or_osba"
GENERAL = {"1998-11-03", "2000-11-07", "2002-11-05", "2004-11-02", "2006-11-07", "2008-11-04"}      # no turnout test at these
KIND = {"GOB": ("General obligation bond", "bond"), "LOL": ("Local option levy", "property_tax"), "Other": ("City property tax for youth activities", "property_tax")}
NAMES = {  # the table's short names -> names the federal school list uses
    "Portland Public Schools": "Portland SD 1J", "Klamath Falls City Schools": "Klamath Falls City Schools", "Lebanon Community Schools": "Lebanon Community SD 9",
    "Lincoln County Schools": "Lincoln County SD", "Roseburg Public Schools": "Douglas County SD 4", "Three Rivers/Josephine CU": "Three Rivers/Josephine County SD",
    "Three Rivers Charter School": "Three Rivers/Josephine County SD",           # May 2024: same county measure series and sum as the district's November bond
    "Bend-La Pine 1": "Bend-LaPine Administrative SD 1", "Crow-Applegate 66": "Crow-Applegate-Lorane SD 66", "Forest Grove": "Forest Grove SD 15",
    "Molalla River": "Molalla River SD 35", "Ione 2": "Ione SD R2",
}


def fetch() -> None:
    """The table is drawn by a script, so the export needs a browser (Playwright): see or_osba_export.js."""
    pages, part = DIR / "pages", DIR / "pages.part"
    if pages.exists():
        return
    shutil.rmtree(part, ignore_errors=True)
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True, check=True).stdout.strip()
    subprocess.run(["node", str(Path(__file__).with_name("or_osba_export.js")), str(part)], check=True, env={**os.environ, "NODE_PATH": root})
    part.rename(pages)                                          # only a complete export gets this name


def read() -> pd.DataFrame:
    rows = []
    for f in sorted((DIR / "pages").glob("page_*.json"), key=lambda f: int(f.stem[5:])):
        j = json.load(open(f, encoding="utf-8"))
        for r in next(v for v in j.values() if isinstance(v, list)):
            rows.append({k.replace("ams_", "").split("_")[-1]: v for k, v in r.items()} | {"page": f.name})
    return pd.DataFrame(rows).drop_duplicates("id").reset_index(drop=True)


def government(name: str) -> tuple:
    """(type, district kind, name)"""
    if name.endswith(" CC"):
        return "special_district", "community_college", name[:-3] + " Community College"
    if name in ("Benton County", "County of Harney", "Multnomah County Sheriff"):                   # county income taxes, partly for schools
        return "county", None, {"County of Harney": "Harney County"}.get(name, name.replace(" Sheriff", ""))
    if name == "City of Ashland":
        return "municipality", None, "Ashland"
    s = NAMES.get(name) or re.sub(r" (\d+\w*)$", r" SD \1", name)
    return "school_district", None, s if re.search(r"\bSD\b|Schools", s) else s + " SD"


def amount(kind: str, words: str) -> tuple:
    """Bond principal in dollars, or a levy's rate in dollars per $1,000. Dollar totals of levies may be yearly or in all."""
    s = (words or "").replace(",", "").replace(" ", "")
    if kind == "GOB":
        m = re.fullmatch(r"\$?(\d+(?:\.\d+)?)", s)
        return (float(m.group(1)), "principal") if m else (np.nan, None)
    m = re.match(r"\$?(\d*\.\d+|\d)/(?:\$?1000)", s)
    if m:
        return float(m.group(1)), "rate_mills"
    m = re.match(r"\$?(\d{5,})", s)
    return (float(m.group(1)), "unknown") if m else (np.nan, None)


def load() -> pd.DataFrame:
    d = read()
    num = lambda c: pd.to_numeric(d[c].astype("string").str.replace(",", ""), errors="coerce").astype("Float64").to_numpy(float, na_value=np.nan)
    day = d["electiondate"].str[:10]
    share = num("turnoutpercentage")
    could_not_pass = (day < "2008-12-04") & ~day.isin(GENERAL) & (share < 0.5) & d["electiontype"].isin(["GOB", "LOL"])
    gov = [government(n.strip()) for n in d["districtid"]]
    amt = [amount(k, w) for k, w in zip(d["electiontype"], d["descriptionamount"])]
    income = d["notes"].astype("string").str.contains("Income Tax", na=False)
    words = [" ".join(str(x) for x in ("Income tax" if i else KIND[k][0], w, n) if isinstance(x, str) and x)
             for i, k, w, n in zip(income, d["electiontype"], d["descriptionamount"], d["notes"])]
    return pd.DataFrame({
        "source": "or_osba", "source_ref": d["page"] + " id " + d["id"], "state": "OR", "date": day,
        "gov_name": [g[2] for g in gov], "gov_type": [g[0] for g in gov], "district_kind": [g[1] for g in gov],
        "county": [str(n).split(",")[0].strip() if isinstance(n, str) and n.strip() else None for n in d["name"]],
        "title": words, "mechanism": np.where(income.to_numpy(bool), "income_tax", [KIND[k][1] for k in d["electiontype"]]), "purpose": "schools",
        "new_or_renewal": np.where(d["electiontype"].eq("GOB"), "new", "unknown"),
        "amount": [a for a, _ in amt], "amount_kind": [k for _, k in amt], "yes": num("yesvotes"), "no": num("novotes"),
        "threshold": np.where(could_not_pass, np.nan, 50.0), "passed": d["electionpassed"].map({"Yes": True, "No": False}), "passed_basis": "official",
    })


if __name__ == "__main__":
    if "fetch" in sys.argv:
        fetch()
    save("or_osba", load(), public=False)
