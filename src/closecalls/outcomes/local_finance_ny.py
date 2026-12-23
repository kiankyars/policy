"""New York's own accounts of its counties, cities, towns and villages, every year from 1995.

    python -m closecalls.outcomes.local_finance_ny fetch|build|check

Census has most small towns only every fifth year; the State Comptroller has nearly all of them every year, in dollars,
one row per government, year and account code. New York City is not in these files.

Column names follow local_finance. `fiscal_year` is the calendar year in which the fiscal year ended, which is how the
Comptroller labels it; `year` is the Census survey year that the same fiscal year falls in. local_finance must be built
first: it supplies ids for villages that have since dissolved, and the figures the check compares with.
"""
from __future__ import annotations

import calendar
import io
import sys
import time
import zipfile

import duckdb
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.csv as pacsv

from closecalls.geo import RAW, load_govs, match_one, norm, place_keys
from closecalls.outcomes.local_finance import OUT, add_prices, download, suspect
from closecalls.outcomes.local_finance import PANEL as CENSUS

SRC, PANEL = RAW / "ny_osc", OUT / "local_finance_ny.parquet"
WEB = "https://wwe1.osc.state.ny.us/localgov/findata/level3zip"
YEARS = range(1995, 2026)
CLASS = {"County": "county", "City": "municipality", "Village": "municipality", "Town": "township"}
SAME_PLACE = {"250423201310": "M3620390", "470478005080": "M3677519"}      # De Ruyter, Village of the Branch


def fetch():
    download([(f"{WEB}/{y}_{f}", SRC / f"{y}_{f}") for y in YEARS for f in ("all_classes.zip", "debtdetail.csv")])


# ---- which account goes where ------------------------------------------------------------------------------------------
# l1 and l2 are the Comptroller's categories, `code` the four digits of the account, `object` what the money bought.

# Left out: money held for others (funds T*; from 2020 this alone is $10-15bn a year), funds that only recharge a town's
# own departments (M, MS, CS), and other payments between its own funds (2801).
OWN = "not (fund like 'T%' or fund in ('M', 'MS', 'CS')) and code <> '2801'"
# Left out of spending: entries that are not payments (balancing, bad debts, amortisation, depreciation, losses on sales)
# and old bonds repaid with new ones.
NOT_SPENDING = "('1888', '1988', '1993', '1994', '1995', '9991')"

REVENUE = {
    "rev_total": "true",
    # The rest comes from other governments. Census counts the county's sales tax share the same way.
    "rev_own": "l1 not in ('FEDERAL AID', 'STATE AID', 'CHARGES TO OTHER GOVERNMENTS') and l2 not in ('SALES TAX DISTRIBUTION',"
               " 'LIBRARY GRANTS FROM LOCAL GOVERNMENTS', 'MISCELLANEOUS GRANTS FROM LOCAL GOVERNMENTS')"
               " or l2 = 'MORTGAGE TAX'",
    "rev_state_aid": "l1 = 'STATE AID' and l2 <> 'MORTGAGE TAX'",
    "taxes_total": "l1 in ('SALES AND USE TAX', 'OTHER NON-PROPERTY TAXES') and l2 <> 'SALES TAX DISTRIBUTION'"
                   " or l2 in ('REAL PROPERTY TAXES', 'INTEREST & PENALTIES', 'INTEREST AND PENALTIES', 'MORTGAGE TAX')",
    "property_tax": "l2 in ('REAL PROPERTY TAXES', 'INTEREST & PENALTIES', 'INTEREST AND PENALTIES')",
    "sales_tax": "l2 = 'SALES TAX'",
    "sales_tax_from_county": "l2 = 'SALES TAX DISTRIBUTION'",
    "mortgage_tax": "l2 = 'MORTGAGE TAX'"}

SPENDING = {
    "exp_total": "object <> 'Debt Principal'",
    "exp_current": "object not in ('Debt Principal', 'Debt Interest', 'Equipment and Capital Outlay')",
    "exp_capital": "object = 'Equipment and Capital Outlay'",
    "exp_interest": "object = 'Debt Interest'",
    "debt_principal_paid": "object = 'Debt Principal'",
    "employee_benefits": "l1 = 'EMPLOYEE BENEFITS'"}

FUNCTION = {
    "police": "l2 = 'POLICE'",
    "fire": "l2 = 'FIRE PROTECTION'",
    # Census leaves out garages (5132) and brush clearing (5140), and counts street lights (5182) and sidewalks (5410).
    "highways": "l2 in ('HIGHWAYS', 'TRANSPORTATION FACILITIES', 'HIGHWAY SERVICES TO OTHER GOVTS') and code not in ('5132', '5140')"
                " or code in ('5182', '5410')",
    "parks": "l1 = 'CULTURE AND RECREATION' and l2 <> 'LIBRARY'",
    "libraries": "l2 = 'LIBRARY'",
    "sewerage": "l2 in ('SEWER', 'STORM SEWER')",
    "solid_waste": "l2 in ('REFUSE AND GARBAGE', 'LANDFILL CLOSURES') or code = '8170'",
    "water": "l2 = 'WATER'",
    "health_hospitals": "l1 = 'HEALTH' or code = '4540'",               # 4540 is ambulances
    # The codes Census counts: boards, courts, prosecutors, executive, finance, clerk, law, personnel, buildings, planning.
    # Not elections, records, engineers, data processing, insurance or judgments.
    "administration": "code in ('1010', '1110', '1130', '1165', '1170', '1185', '1210', '1220', '1230', '1310', '1315', '1320',"
                      " '1325', '1330', '1340', '1345', '1355', '1380', '1410', '1420', '1430', '1480', '1620', '1710', '8010',"
                      " '8020', '8025', '8097')",
    "education": "l1 = 'EDUCATION'"}

NOTES = "type like '%Anticip%' or type in ('Budget Note', 'Deficiency Note')"
DEBT = {
    "debt_outstanding": "ending", "debt_issued": f"case when {NOTES} then 0 else issued end",
    "notes_outstanding": f"case when {NOTES} then ending else 0 end", "notes_issued": f"case when {NOTES} then issued else 0 end"}


# ---- build -------------------------------------------------------------------------------------------------------------

def _load(con):
    """Table `acct`: every revenue and spending line. Table `debt`: one line per government, year and kind of debt."""
    con.execute("""create temp table acct (id varchar, name varchar, class varchar, county varchar, fiscal_year int, fye varchar,
        start varchar, section varchar, l1 varchar, l2 varchar, object varchar, fund varchar, code varchar, amt double)""")
    for y in YEARS:
        z = zipfile.ZipFile(SRC / f"{y}_all_classes.zip")
        for c in CLASS:
            raw = z.read(f"{y}_{c}.csv")
            cols = raw[:raw.index(b"\n")].decode().strip().split(",")
            t = pacsv.read_csv(io.BytesIO(raw), read_options=pacsv.ReadOptions(encoding="latin1"),
                               convert_options=pacsv.ConvertOptions(column_types={k: pa.string() for k in cols}))
            con.register("t", t)
            new = "PERIOD_END" in cols                                    # the layout changed with 2013
            section = "ACCOUNT_CODE_SECTION" if new else "FINANCIAL_STATEMENT_SEGMENT"
            con.execute(f"""insert into acct select MUNICIPAL_CODE, ENTITY_NAME, CLASS_DESCRIPTION, COUNTY, CALENDAR_YEAR::int,
                {"PERIOD_END, PERIOD_START" if new else "FISCAL_YEAR_END, null"}, left({section}, 3),
                upper(LEVEL_1_CATEGORY), upper(LEVEL_2_CATEGORY), OBJECT_OF_EXPENDITURE,
                regexp_extract(ACCOUNT_CODE, '^[A-Z]+'), regexp_extract(ACCOUNT_CODE, '^[A-Z]+([0-9]{{4}})', 1),
                cast(nullif(AMOUNT, '') as double)
                from t where upper({section}) in ('REVENUE', 'REVENUES', 'EXPENDITURE', 'EXPENDITURES')
                and upper(LEVEL_1_CATEGORY) not in ('OTHER SOURCES', 'OTHER USES', 'PROCEEDS OF DEBT')""")
            con.unregister("t")
        print(y, end=" ", flush=True)
    print()
    con.execute(f"""create temp table debt as select MUNICIPAL_CODE id, CALENDAR_YEAR::int fiscal_year,
        coalesce(PERIOD_END, FISCAL_YEAR_END) fye, DEBT_TYPE_DESC type,
        coalesce(cast(DEBT_ISSUED_IN_CURRENT_YEAR as double), 0) issued, coalesce(cast(ENDING_YEAR_BALANCE_SUM as double), 0) ending
        from read_csv('{SRC}/*_debtdetail.csv', all_varchar=true, union_by_name=true, header=true, encoding='latin-1')
        where SUB_GOVT_TYPE in {tuple(CLASS)}""")


def link(u: pd.DataFrame) -> pd.Series:
    """gov_id for each of the Comptroller's governments, by name and county."""
    g = load_govs().set_index("gov_id")
    county = lambda s: norm(s).removesuffix(" COUNTY")
    gone = duckdb.sql(f"""select distinct gov_id, name from '{CENSUS}'
        where gov_id like 'M36%' and linked_by = 'not_in_list' and census_type = 'municipality'""").df()
    dissolved = {k: r.gov_id for r in gone.itertuples() for k in place_keys(r.name)}
    out = []
    for r in u.itertuples():
        kind = CLASS[r.class_]
        hit, how = match_one("NY", kind, r.name, r.county)
        # A dissolved village must not become the town of the same name, and a loose match needs the right county.
        if hit and (g.at[hit, "kind"] != kind or how.startswith("fuzzy") and county(g.at[hit, "county"]) != county(r.county)):
            hit = None
        if hit is None and r.class_ == "Village":
            hit = SAME_PLACE.get(r.id) or dissolved.get(place_keys(r.name)[0])
        out.append(hit)
    return pd.Series(out, index=u.index)


def build():
    con = duckdb.connect(config={"threads": 2, "memory_limit": "1500MB"})
    _load(con)
    each = [f"sum(amt) filter (section = 'REV' and {OWN} and ({w})) {c}" for c, w in REVENUE.items()]
    spend = f"section = 'EXP' and {OWN} and code not in {NOT_SPENDING} and code <> '1985'"
    each += [f"sum(amt) filter ({spend} and ({w})) {c}" for c, w in SPENDING.items()]
    for f, w in FUNCTION.items():
        for part in ("current", "capital"):
            each.append(f"sum(amt) filter ({spend} and ({w}) and {SPENDING['exp_' + part]} and l1 <> 'EMPLOYEE BENEFITS') {f}_{part}")
    d = con.sql(f"""select id, fiscal_year, fye, any_value(name) as name, any_value(class) class_, any_value(county) county,
        min(start) as start, sum(amt) filter (section = 'EXP' and code = '1985') sales_tax_passed_on, {", ".join(each)}
        from acct group by id, fiscal_year, fye order by id, fiscal_year, fye""").df()
    stub = d.duplicated(["id", "fiscal_year"])
    print("months left out, after a full year that ended in the same calendar year:",
          d.loc[stub, ["name", "start", "fye"]].agg(" ".join, axis=1).tolist())
    d = d[~stub]
    money = ["sales_tax_passed_on", *REVENUE, *SPENDING, *(f"{f}_{p}" for f in FUNCTION for p in ("current", "capital"))]
    d[money] = d[money].fillna(0.0)                                       # a filed report without the account: nothing spent
    # Until 2005 counties booked sales tax net of the share they pass to towns, by 2007 most booked it gross. Net throughout.
    for c in ("rev_total", "rev_own", "taxes_total", "sales_tax"):
        d[c] -= d["sales_tax_passed_on"]
    empty = d["rev_total"].eq(0) & d["exp_total"].eq(0)
    print("reports without revenue or spending, dropped:", int(empty.sum()))
    d = d[~empty]

    owed = con.sql(f"""select id, fiscal_year, fye, {", ".join(f"sum({w}) {c}" for c, w in DEBT.items())}
        from debt group by all""").df()
    d = d.merge(owed, on=["id", "fiscal_year", "fye"], how="left", validate="1:1")
    # Only governments with debt are in the debt files. No line and no debt service means none; otherwise it is unknown.
    none = d["debt_outstanding"].isna() & d["exp_interest"].eq(0) & d["debt_principal_paid"].eq(0)
    d.loc[none, list(DEBT)] = 0.0

    u = d.sort_values("fiscal_year").groupby("id", as_index=False).last()[["id", "name", "class_", "county"]]
    u["gov_id"] = link(u)
    print("governments", len(u), "linked", int(u["gov_id"].notna().sum()), "| not linked:",
          u.loc[u["gov_id"].isna(), "name"].tolist())
    d = d.merge(u[["id", "gov_id"]], on="id").dropna(subset=["gov_id"])

    month = np.where(d["fye"].str.len() == 5, d["fye"].str[:2], d["fye"].str[5:7]).astype(int)
    last = [calendar.monthrange(y, m)[1] for y, m in zip(d["fiscal_year"], month)]
    d["fy_end"] = pd.to_datetime(pd.DataFrame({"year": d["fiscal_year"], "month": month, "day": last}))
    d["months"] = ((d["fy_end"] - pd.to_datetime(d["start"])).dt.days / 30.44).round().astype("Int16")
    d["year"] = d["fiscal_year"] + (month >= 7)
    d = add_prices(d.sort_values(["gov_id", "fiscal_year"], ignore_index=True))
    d["suspect"] = suspect(d)
    d["census_type"], d["source"], d["status"] = d["class_"].map(CLASS), "New York State Comptroller", "reported"
    lead = ["gov_id", "year", "fiscal_year", "fy_end", "months", "status", "suspect", "cpi_u", "cpi_u_fiscal_year"]
    d = d[[*lead, *REVENUE, "sales_tax_passed_on", *SPENDING, *money[1 + len(REVENUE) + len(SPENDING):], *DEBT,
           "source", "census_type", "id", "name", "county"]].rename(columns={"id": "state_id"})
    if d.duplicated(["gov_id", "fiscal_year"]).any():
        raise ValueError("two records for one government and fiscal year")
    d.to_parquet(PANEL, index=False)
    print("panel", d.shape, "governments", d["gov_id"].nunique())


# ---- check -------------------------------------------------------------------------------------------------------------

def check():
    pd.set_option("display.width", 220, "display.max_columns", 60, "display.max_rows", 500)
    q = lambda sql: duckdb.sql(sql.replace("NY", f"'{PANEL}'").replace("CENSUS", f"'{CENSUS}'")).df()
    print("1. Keys\n", q("""select count(*) n, count(distinct (gov_id, fiscal_year)) keys, count(distinct gov_id) governments,
        min(fiscal_year) y0, max(fiscal_year) y1, sum(suspect::int) suspect, count(*) filter (months <> 12) not_12_months,
        count(*) filter (debt_outstanding is null) debt_unknown from NY""").to_string(index=False))

    print("\n2. Governments reporting, and the share of those now existing (57 counties, 61 cities, 533 villages, 930 towns)")
    kind = "case when name like 'City%' then 'city' when name like 'Village%' then 'village' else census_type end"
    print(q(f"select fiscal_year, {kind} kind, count(*) n from NY group by all").pivot(
        index="fiscal_year", columns="kind", values="n").to_string())

    print("\n3. Against Census, records it marks as reported: share within 1% (or $1,000), and total as a ratio to Census")
    m = q("select * from CENSUS where gov_id[2:3] = '36' and status = 'reported' and fiscal_year >= 1994")
    ny = q("select * from NY")
    ny["kind"] = np.where(ny["name"].str.startswith("City"), "city",
                          np.where(ny["name"].str.startswith("Village"), "village", ny["census_type"]))
    cols = [c for c in m.columns if c in ny.columns and c.startswith(("rev_", "tax", "prop", "sales", "exp_", "debt_"))
            or c.endswith(("_current", "_capital"))]

    def agree(shift):
        j = m.merge(ny.assign(fiscal_year=ny["fiscal_year"] + shift), on=["gov_id", "fiscal_year"], suffixes=("", "_ny"))
        rows = {}
        for c in cols:
            for k, x in j.groupby("kind"):
                x = x[x[c].notna() & x[c + "_ny"].notna() & (x[c].ne(0) | x[c + "_ny"].ne(0))]
                near = (x[c] - x[c + "_ny"]).abs() <= 0.01 * x[c].abs() + 1000
                rows[c, k] = near.mean(), x[c + "_ny"].sum() / x[c].sum() if x[c].sum() else np.nan
        return pd.DataFrame(rows, index=["within 1%", "ratio"]).T.unstack().round(2)
    print(agree(0).to_string())
    print("\nThe same with New York's year moved by one: agreement should collapse, and does")
    for s in (-1, 1):
        print(f"shift {s:+d}", agree(s)["within 1%"].loc[["rev_total", "property_tax", "exp_total"]].to_dict("index"))

    print("\n4. Interest paid, Census as a ratio to New York: median town or village by Census year")
    j = m[m["exp_interest"] >= 20000].merge(ny[ny["exp_interest"] > 0], on=["gov_id", "fiscal_year"], suffixes=("", "_ny"))
    j = j[j["kind"].isin(["township", "village"])]
    print((j["exp_interest"] / j["exp_interest_ny"]).groupby(j["year"]).median().round(2).to_dict())

    print("\n5. State totals by year, $ million")
    c = ["rev_total", "property_tax", "sales_tax", "exp_total", "exp_capital", "police_current", "highways_current",
         "administration_current", "health_hospitals_current", "debt_outstanding", "debt_issued"]
    print((ny.groupby("fiscal_year")[c].sum() / 1e6).round(0).astype(int).to_string())


if __name__ == "__main__":
    t0 = time.time()
    {"fetch": fetch, "build": build, "check": check}[sys.argv[1]]()
    print(f"{time.time() - t0:.0f} s")
