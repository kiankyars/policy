"""Pennsylvania's own accounts of its cities, boroughs, towns and townships, every year from 2006.

    python -m closecalls.outcomes.local_finance_pa fetch|build|check

The Department of Community and Economic Development publishes one workbook a year with every municipality's annual
report, in dollars. It lists years back to 1986, but before 2006 the workbooks hold names and no amounts.

Column names follow local_finance where the meaning is the same. The reports do not separate running costs from
construction, so spending on a function is one figure, `police_total`. They do not separate interest from repayment
either, so debt service has its own column and is left out of `exp_total`. local_finance must be built first for the check.
"""
from __future__ import annotations

import contextlib
import io
import subprocess
import sys
import time

import duckdb
import numpy as np
import pandas as pd

from closecalls.geo import RAW, load_govs, match_one, norm, place_keys
from closecalls.outcomes.local_finance import OUT, add_prices, suspect
from closecalls.outcomes.local_finance import PANEL as CENSUS

SRC, PANEL = RAW / "pa_dced", OUT / "local_finance_pa.parquet"
WEB = "https://apps.dced.pa.gov/Munstats-public/ReportToPdf.aspx?report=StatewideMuniAfr&type=excel&paramList="
YEARS = range(2006, 2025)
# Spelled or classed differently in the list of governments; each was checked by county.
SAME_PLACE = {"MT LEBANON TWP": "M4251794", "OHARA TWP": "M4256384", "PENN HILLS TWP": "M4259040", "DUBOIS CITY": "M4220136",
              "LAPLUME TWP": "M4241504", "UPPER MAHANTANGO TWP": "M4279120", "UNIONDALE BORO": "M4278456",
              "OILCREEK TWP": "M4256480", "LATROBE BORO": "M4241680", "PHILADELPHIA CITY": "M4260000"}
KIND = {"City": "municipality", "Borough": "municipality", "Town": "municipality", "First Class Township": "township",
        "Second Class Township": "township"}

# Panel column: the state's columns, added or subtracted. Census counts Pennsylvania's flat tax per head as property tax,
# and licenses and cable fees as taxes, so both do so here. property_tax - per_capita_tax is the real estate tax alone.
COLUMNS = {
    "rev_total": "Total Revenues - Other Financing Sources Revenues",
    "rev_state_aid": "Intergovernmental Revenues-State Government",
    "rev_federal_aid": "Intergovernmental Revenues-Federal Government",
    "rev_local_aid": "Intergovernmental Revenues-Local Government",
    "taxes_total": "Total Taxes Revenues + Licenses and Permits Revenues + Cable TV Franchise Fees Revenues",
    "property_tax": "Real Estate Tax Revenues + Per Capita Tax Revenues",
    "per_capita_tax": "Per Capita Tax Revenues",
    "income_tax": "Earned Income Tax Revenues",
    "transfer_tax": "Realty Transfer Tax Revenues",
    "exp_total": "Total Expenditures - Other Financing Uses Expenditures - Debt Service Expenditures",
    "police_total": "Police Expenditures",
    "fire_total": "Fire Expenditures",
    "highways_total": "Public Works-Highways and Streets Expenditures",
    "parks_total": "Culture and Recreation Expenditures",
    "libraries_total": "Libraries Expenditures",
    "sewerage_total": "Sewer Expenditures",
    "solid_waste_total": "Solid Waste Expenditures",
    "water_total": "Water Expenditures",
    "health_hospitals_total": "Health and Human Services Expenditures",
    "administration_total": "General Government Expenditures",
    "debt_service": "Debt Service Expenditures",
    "debt_principal_paid": "Total Principal Paid",
    "debt_outstanding": "Total Debt",
    # Loans and transfers between a town's own funds, but also refunds and sales that Census would count as revenue.
    "other_financing_sources": "Other Financing Sources Revenues",
    "other_financing_uses": "Other Financing Uses Expenditures"}


def fetch():
    """The site writes each workbook when asked, which takes some 10 seconds, so fetch.sh would give up and ask again."""
    SRC.mkdir(parents=True, exist_ok=True)
    for y in YEARS:
        out = SRC / f"muni_{y}.xls"
        if out.exists():
            continue
        part = out.with_suffix(".part")
        subprocess.run(["curl", "-fsS", "-A", "natural-experiments-research/0.1", "--max-time", "300", "-o", str(part),
                        WEB + str(y)], check=True)
        if part.read_bytes()[:4] != b"\xd0\xcf\x11\xe0" or len(_read(part)) < 2500:
            sys.exit(f"{y}: not a complete workbook")
        part.rename(out)
        print(out.name, out.stat().st_size, "bytes", flush=True)
        time.sleep(2)


def _read(path) -> pd.DataFrame:
    with contextlib.redirect_stdout(io.StringIO()):         # xlrd remarks on the file's padding, which does no harm
        d = pd.read_excel(path, dtype={"Municipality ID": str}, engine="xlrd")
    return d.rename(columns=lambda c: " ".join(c.split()))


def link(u: pd.DataFrame) -> pd.Series:
    """gov_id for each municipality, by name and county. Boroughs in two counties are listed twice; the listing in the
    second county has amounts of $0 or $1, and stays without an id."""
    g = load_govs().set_index("gov_id")
    gone = duckdb.sql(f"select distinct gov_id, name from '{CENSUS}' where gov_id like 'M42%' and linked_by = 'not_in_list'").df()
    dissolved = {place_keys(r.name)[0]: r.gov_id for r in gone.itertuples()}
    county = lambda s: norm(s).removesuffix(" COUNTY")
    out = []
    for r in u.itertuples():
        kind = KIND[r.type]
        hit, _ = match_one("PA", kind, r.name, r.county)
        if hit and (g.at[hit, "kind"] != kind or county(g.at[hit, "county"]) != county(r.county)):
            hit = None                                      # the wrong kind, or a namesake in another county
        out.append(hit or SAME_PLACE.get(r.name) or dissolved.get(place_keys(r.name)[0]))
    return pd.Series(out, index=u.index)


def build():
    parts = []
    for y in YEARS:
        x = _read(SRC / f"muni_{y}.xls")
        filed = x["Pending/ Approved"].notna()
        d = pd.DataFrame({"state_id": x["Municipality ID"], "name": x["Municipality Name"], "type": x["Municipality Type"],
                          "county": x["County Name"], "fiscal_year": y, "report": x["Pending/ Approved"],
                          "population": pd.to_numeric(x["Population"], errors="coerce")})
        for c, formula in COLUMNS.items():
            d[c] = sum((-1.0 if term.startswith("- ") else 1.0) * pd.to_numeric(x[term.removeprefix("- ")], errors="coerce").fillna(0)
                       for term in formula.replace(" - ", " + - ").split(" + "))
        parts.append(d[filed])
        print(y, "listed", len(x), "with a report", int(filed.sum()))
    d = pd.concat(parts, ignore_index=True)
    d["rev_own"] = d["rev_total"] - d[["rev_state_aid", "rev_federal_aid", "rev_local_aid"]].sum(axis=1)
    empty = d["rev_total"].eq(0) & d["exp_total"].eq(0)
    print("reports without revenue or spending, dropped:", int(empty.sum()))
    d = d[~empty]

    u = d.groupby("state_id", as_index=False).last()[["state_id", "name", "type", "county"]]
    u["gov_id"] = link(u)
    print("governments", len(u), "linked", int(u["gov_id"].notna().sum()), "| not linked:",
          u.loc[u["gov_id"].isna(), ["name", "county"]].agg(", ".join, axis=1).tolist())
    d = d.merge(u[["state_id", "gov_id"]], on="state_id").dropna(subset=["gov_id"])

    june = d["name"].eq("PHILADELPHIA CITY")                # every other municipality keeps calendar-year books
    d["fy_end"] = pd.to_datetime(d["fiscal_year"].astype(str) + np.where(june, "-06-30", "-12-31"))
    d["year"] = d["fiscal_year"] + (~june).astype(int)
    d = add_prices(d.sort_values(["gov_id", "fiscal_year"], ignore_index=True))
    d["suspect"] = suspect(d)
    d["status"] = d["report"].map({"A": "reported", "P": "reported, not yet approved"})
    d["census_type"], d["source"] = d["type"].map(KIND), "Pennsylvania DCED"
    money = ["rev_total", "rev_own", *[c for c in COLUMNS if c != "rev_total"]]
    d = d[["gov_id", "year", "fiscal_year", "fy_end", "status", "suspect", "population", "cpi_u", "cpi_u_fiscal_year", *money,
           "source", "census_type", "state_id", "name", "county"]]
    if d.duplicated(["gov_id", "fiscal_year"]).any():
        raise ValueError("two records for one government and year")
    d.to_parquet(PANEL, index=False)
    print("panel", d.shape, "governments", d["gov_id"].nunique())


def check():
    pd.set_option("display.width", 220, "display.max_columns", 60, "display.max_rows", 500)
    q = lambda sql: duckdb.sql(sql.replace("STATE", f"'{PANEL}'").replace("CENSUS", f"'{CENSUS}'")).df()
    print("1. Do the state's own parts add up to its totals (within $5)?")
    for y in (YEARS[0], YEARS[-1]):
        x = _read(SRC / f"muni_{y}.xls")
        x = x[x["Pending/ Approved"].notna()]
        c = list(x.columns)
        for total, a, b in (("Total Revenues", "Revenues", "Expenditures"), ("Total Expenditures", "Expenditures", "Population")):
            lines = [k for k in c[c.index(a) + 1:c.index(b)] if "Tax" not in k or k == "Total Taxes Revenues"]
            gap = x[lines].apply(pd.to_numeric, errors="coerce").fillna(0).sum(axis=1) - x[total]
            print("  ", y, total, f"{(gap.abs() <= 5).mean():.1%} of {len(x)} reports")

    print("\n2. Keys and reports by year (the state has 2,560 municipalities)\n", q("""select count(*) n,
        count(distinct (gov_id, fiscal_year)) keys, count(distinct gov_id) governments, sum(suspect::int) suspect from STATE""")
          .to_string(index=False))
    print(q("select fiscal_year, census_type, count(*) n from STATE group by all").pivot(
        index="census_type", columns="fiscal_year", values="n").to_string())

    print("\n3. Against Census, records it marks as reported: share within 1% (or $1,000), and total as a ratio to Census")
    m = q("select * from CENSUS where gov_id[2:3] = '42' and status = 'reported' and fiscal_year >= 2005")
    m["exp_total"] -= m["exp_interest"]
    for f in ("police", "fire", "highways", "parks", "libraries", "sewerage", "solid_waste", "water", "health_hospitals",
              "administration"):
        m[f + "_total"] = m[f + "_current"] + m[f + "_capital"]
    pa = q("select * from STATE")
    cols = [c for c in pa.columns if c in m.columns and c.startswith(("rev_", "tax", "prop", "exp_", "debt_out"))
            or c.endswith("_total") and c in m.columns]

    def agree(shift):
        j = m.merge(pa.assign(fiscal_year=pa["fiscal_year"] + shift), on=["gov_id", "fiscal_year"], suffixes=("", "_pa"))
        rows = {}
        for c in dict.fromkeys(cols):
            for k, x in j.groupby("census_type"):
                x = x[x[c].notna() & (x[c].ne(0) | x[c + "_pa"].ne(0))]
                near = (x[c] - x[c + "_pa"]).abs() <= 0.01 * x[c].abs() + 1000
                rows[c, k] = len(x), near.mean(), x[c + "_pa"].sum() / x[c].sum()
        return pd.DataFrame(rows, index=["n", "within 1%", "ratio"]).T.unstack().round(2)
    print(agree(0).to_string())
    print("The same with the state's year moved by one:")
    for s in (-1, 1):
        print(f"shift {s:+d}", agree(s)["within 1%"].loc[["rev_total", "property_tax"]].to_dict("index"))

    print("\n4. State totals by year, $ million, without Philadelphia")
    c = ["rev_total", "property_tax", "income_tax", "exp_total", "police_total", "highways_total", "debt_service", "debt_outstanding"]
    print((pa[pa["name"] != "PHILADELPHIA CITY"].groupby("fiscal_year")[c].sum() / 1e6).round(0).astype(int).to_string())


if __name__ == "__main__":
    {"fetch": fetch, "build": build, "check": check}[sys.argv[1]]()
