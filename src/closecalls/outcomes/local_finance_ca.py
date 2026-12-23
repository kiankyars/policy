"""California's own accounts of its cities, every year from 2003.

    python -m closecalls.outcomes.local_finance_ca fetch|build|check

The State Controller publishes the cities' annual reports as workbooks: one sheet per form, one column per line, in dollars.

The form was rewritten in 2017. Before that, a line covered all of a city's funds and split running costs, construction and
debt service. Since then utilities have statements of their own, which leave construction out, and other construction is
given by broad heading only. A column is therefore filled only for the years in which it means the same thing.

Column names follow local_finance where the meaning is the same. local_finance must be built first for the check.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from collections import defaultdict

import duckdb
import numpy as np
import openpyxl
import pandas as pd

from closecalls.geo import RAW, load_govs, match_one, norm
from closecalls.outcomes.local_finance import OUT, add_prices, suspect
from closecalls.outcomes.local_finance import PANEL as CENSUS

SRC, PANEL = RAW / "ca_sco", OUT / "local_finance_ca.parquet"
WEB = "https://bythenumbers.sco.ca.gov"
BOOKS = {"cities_2003_2016": "qqwc-cejz", "cities_2017": "kcfp-hz7x", "cities_2018_2020": "885w-tc2s", "cities_2021": "kyrq-f99p",
         "cities_2022": "vbm4-7c9z", "cities_2023_2024": "wjvf-fpdc", "cities_2025": "8pg7-23gy"}
NEW_FORM = 2017
# Books moved from September to June. These reports cover the nine months between, by the drop in spending and hotel tax in
# Huntington Beach, and in El Segundo by the pension bonds of May 2021.
NINE_MONTHS = {("Huntington Beach", 2018), ("El Segundo", 2021)}


def _curl(url: str, *more: str) -> bytes:
    return subprocess.run(["curl", "-fsSL", "-A", "natural-experiments-research/0.1", "--max-time", "600", *more, url],
                          check=True, capture_output=True).stdout


def fetch():
    """The site sends downloads on to signed links that answer GET only, so fetch.sh, which asks for the size first, fails."""
    SRC.mkdir(parents=True, exist_ok=True)
    for name, key in BOOKS.items():
        out = SRC / f"{name}.xlsx"
        if out.exists():
            continue
        size = int(json.loads(_curl(f"{WEB}/api/views/{key}.json"))["blobFileSize"])
        part = out.with_suffix(".part")
        _curl(f"{WEB}/download/{key}/application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "-o", str(part))
        if part.stat().st_size != size:
            sys.exit(f"{name}: {part.stat().st_size} bytes, the catalogue says {size}")
        part.rename(out)
        print(out.name, size, "bytes", flush=True)
        time.sleep(1)


# ---- which panel columns each line of the forms adds to ----------------------------------------------------------------

TAXES = {                                                   # the first pattern found in the line's name decides
    "property_tax": r"property tax|tax increment|delinquent tax",
    "sales_tax": r"sales and use tax",                      # with the state's in-lieu payments of 2005-2016
    "transport_tax": r"transportation tax",
    "hotel_tax": r"transient",
    "utility_tax": r"utility users",
    "business_tax": r"business license",
    "transfer_tax": r"property transfer",
    "other_taxes": r""}
PART_OF = {                                                 # also counted in the column above
    "property_tax_voted_debt": r"voter.approved indebtedness",
    "property_tax_vehicle_swap": r"in-lieu of vehicle",     # paid from 2005 in place of state aid
    "parcel_tax": r"parcel tax"}                            # inside "other" before 2017
FUNCTIONS = {
    "police": r"police$",
    "fire": r"fire$",
    "highways": r"streets/highways|street.*trees/landscaping|street lighting",
    "parks": r"parks and rec|marina|museum|golf|sports arena|community center|other culture",
    "libraries": r"libraries",
    "sewerage": r"sewers",
    "solid_waste": r"solid waste",
    "water": r"water$",
    "health_hospitals": r"(physical and mental|public|mental) health$|other health|emergency medical|animal regulation|hospitals",
    "administration": r"legislative|management and support|auditor|treasurer|assessor|county counsel|personnel|elections|planning$"}
FUND = {"WATER": "water", "SEWER": "sewerage", "SOLID_WASTE": "solid_waste", "HOSPITAL": "health_hospitals"}
RUN_AS_UTILITY = r"sewers|solid waste|airports|ports and harbor|public transit|hospitals"
BROAD = {                                                   # construction, in headings that both forms can fill
    "public_safety_capital": r"public safety|police$|fire$|emergency medical|animal reg|weed abat|street lighting|disaster",
    "transportation_capital": r"transportation|streets/highways|street.*trees/landscaping|parking facility",
    "culture_capital": r"culture and leisure|libraries|parks and rec|marina|museum|golf|sports arena|community center"}


def _first(patterns: dict, line: str) -> list[str]:
    return next(([c] for c, p in patterns.items() if re.search(p, line)), [])


def columns(sheet: str, label: str) -> dict[str, int]:
    """The panel columns that a line adds to, each with its sign. `sheet` is a form, `label` is "line_heading_group"."""
    line, kind, group = (label.split("_") + ["", ""])[:3]
    line = re.sub(r" ?\(specify\):?", "", line.lower())
    total = line.startswith(("total", "grand total"))
    add: list[str] = []

    if sheet.startswith("REV_") and kind in ("Functional Revenues", "General Revenues"):
        if sheet == "REV_OTHR_FIN_SOURCES":                 # loans and transfers, then the grand total that includes them
            return {"printed_revenue": 1} if line.startswith("grand") else {"printed_revenue": -1} if total else {}
        if total:
            return {"printed_revenue": 1} if line.startswith("grand") else {}
        add = ["rev_total", "revenue_lines"]
        if sheet == "REV_TAXES":
            add += ["taxes_total", *_first(TAXES, line), *(c for c, p in PART_OF.items() if re.search(p, line))]
        elif sheet == "REV_LICENSES_PERMITS":               # Census counts licences as taxes, so the total does too
            add += ["taxes_total"]
        elif sheet == "REV_STATE_AGENCIES":
            add += ["aid", "rev_state_aid"]
        elif sheet == "REV_FEDERAL_AGENCIES":               # and the counties
            add += ["aid"]

    elif sheet == "EXP_DEBT_SERV" and kind == "Current Expenditures" and not total:
        if group == "Capital Outlay" and line != "public utilities":
            add = ["exp_capital_general", *_first(BROAD, line)]
        elif group != "Capital Outlay":
            add = ["debt_service_general"]

    elif sheet.startswith("EXP_") and sheet not in ("EXP_DEBT_SERV", "EXP_MAJOR_OBJ") and not total:
        utility = sheet == "EXP_PUB_UTILITIES" and not line.startswith("other expend") or re.search(RUN_AS_UTILITY, line)
        what = _first(FUNCTIONS, line)
        if kind in ("Operating Expenditures", "Current Expenditures"):
            add = ["exp_current", *(f"{f}_current" for f in what)]
        elif kind == "Capital Outlay":
            add = ["exp_capital", *(f"{f}_capital" for f in what)]
            if not utility:
                add += ["exp_capital_general", *_first(BROAD, line)]
        elif kind == "Debt Service" and not utility:
            add = ["debt_service_general"]

    elif sheet.endswith("_ENTERP_FUND"):
        if line in ("total operating revenues", "total nonoperating revenues"):
            add = ["rev_total"]
        elif label.endswith("Nonoperating Revenues") and "Intergovernmental" in label:
            add = ["aid"] + ["rev_state_aid"] * ("- State" in label)
        elif line == "total operating expenses" or line.startswith("depreciation"):
            add = ["exp_current"] + [f"{FUND[k]}_current" for k in FUND if sheet == k + "_ENTERP_FUND"]
            return dict.fromkeys(add, 1 if total else -1)
    return dict.fromkeys(add, 1)


DEBT = {"BONDED_INDEBTEDNESS", "LONG_TERM_INDEBTEDNESS", "CONST_FIN_US_CALIFORNIA", "LT_DEBT", "OTHER_LT_DEBT", "CONST_FIN"}
BONDS = {"BONDED_INDEBTEDNESS", "LT_DEBT"}
# Bonds repaid by the owners in one district, and debt that is not the city's own.
DISTRICT = r"^19\d\d Act|Community Facility|Mello.Roos|Special Assessment|Improvement District"
NOT_OWN = r"not Going to the Balance Sheet|Nonagency"


def _debt_columns(sheet: str, kind: str) -> list[str]:
    if re.search(NOT_OWN, kind):
        return []
    if re.search(DISTRICT, kind):
        return ["district_debt_outstanding"]
    return ["debt_outstanding"] + ["go_debt_outstanding"] * kind.startswith("General Obligation")


# ---- build -------------------------------------------------------------------------------------------------------------

def _number(v) -> float:
    try:
        return float(v or 0)
    except ValueError:                                      # "NULL"
        return 0.0


def read(book: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """One row per city and year with the panel's columns, and the list of cities."""
    wb = openpyxl.load_workbook(SRC / f"{book}.xlsx", read_only=True, data_only=True)
    sums, cities = defaultdict(lambda: defaultdict(float)), None
    for name in wb.sheetnames:
        sheet = re.sub(r"^(\d+[ab]? )?(CIX?_)?", "", name)    # "33a CIX_CONST_FIN" in one book, "CI_CONST_FIN" in another
        if not (sheet == "ENTITIES" or sheet in DEBT or sheet.startswith(("REV_", "EXP_")) or sheet.endswith("_ENTERP_FUND")):
            continue
        rows = wb[name].iter_rows(values_only=True)
        head = [" ".join(str(h or "").replace("–", "-").split()) for h in next(rows)]
        if sheet == "ENTITIES":
            cities = pd.DataFrame([r for r in rows if r[0]], columns=head)
            continue
        city, label = head.index("Entity ID"), head.index("Fiscal Year")
        if sheet in DEBT:
            kind = next(i for i, h in enumerate(head) if h in ("Bond Type", "Loan Type", "Debt Type"))
            end = next(i for i, h in enumerate(head) if re.match(r"(Principal|Amount) (Outstanding|Payable),? .*End of Fiscal Year", h))
            new = next((i for i, h in enumerate(head) if sheet in BONDS and h.startswith("Principal Issued in Current")), None)
            for r in rows:
                if r[city]:
                    s, k = sums[int(float(r[city])), int(float(r[label]))], str(r[kind] or "").strip()
                    kinds = _debt_columns(sheet, k)
                    for c in kinds:
                        s[c] += _number(r[end])
                    if new is not None and "debt_outstanding" in kinds:
                        s["debt_issued"] += _number(r[new])
                        s["pension_bonds_issued"] += _number(r[new]) * k.startswith("Pension")
            continue
        use = [(i, c) for i, h in enumerate(head) if (c := columns(sheet, h))]
        if sheet.endswith("_ENTERP_FUND") and sum("total operating" in head[i].lower() for i, _ in use) != 2:
            raise ValueError(f"{book} {sheet}: expected one total each for operating revenue and expenses")
        seen = {}
        for r in rows:
            if not r[city]:
                continue
            key = int(float(r[city])), int(float(r[label]))
            if r in seen.setdefault(key, []):               # the airport form of 2017 lists two cities twice
                continue
            if seen[key] and sheet != "OTHR_ENTERP_FUND":   # which has a row for each fund
                raise ValueError(f"{book} {sheet}: two rows for {key}")
            seen[key].append(r)
            for i, cols in use:
                if v := _number(r[i]):
                    for c, sign in cols.items():
                        sums[key][c] += sign * v
    d = pd.DataFrame.from_dict(sums, orient="index").rename_axis(["state_id", "label"]).reset_index().fillna(0.0)
    cities = cities.assign(state_id=cities["Entity ID"].astype(float).astype(int),
                           ends=cities["Fiscal Year End"].astype(float).astype(int) // 100)
    return d, cities.rename(columns={"Entity Name": "name", "County Name": "county"})[["state_id", "name", "county", "ends"]]


def link(u: pd.DataFrame) -> pd.Series:
    """gov_id by name and county."""
    g = load_govs().set_index("gov_id")
    county = lambda s: norm(s).removesuffix(" COUNTY")
    out = []
    for r in u.itertuples():
        hit, _ = match_one("CA", "municipality", r.name, r.county)
        ok = hit and g.at[hit, "kind"] == "municipality" and county(g.at[hit, "county"]) == county(r.county)
        out.append(hit if ok else None)
    return pd.Series(out, index=u.index)


OLD_ONLY = ["exp_capital", *(f"{f}_capital" for f in FUNCTIONS)]
MONEY = ["rev_total", "rev_own", "rev_state_aid", "taxes_total", *TAXES, *PART_OF, "exp_total", "exp_current", "exp_capital",
         "exp_capital_general", "debt_service_general", *(f"{f}_{k}" for f in FUNCTIONS for k in ("current", "capital")), *BROAD,
         "debt_outstanding", "debt_issued", "pension_bonds_issued", "go_debt_outstanding", "district_debt_outstanding"]


def build():
    parts = []
    for book in BOOKS:
        d, cities = read(book)
        parts.append(d.merge(cities, on="state_id", how="left", validate="many_to_one"))
        print(book, "city-years", len(d), "without a name", int(parts[-1]["name"].isna().sum()), flush=True)
    d = pd.concat(parts, ignore_index=True)
    amounts = [c for c in d if c not in ("state_id", "label", "name", "county", "ends")]
    d[amounts] = d[amounts].fillna(0.0)                     # a form left empty; what a form never asked is blanked below

    # The state's year Y, like a Census survey year, holds the books that closed from July of Y-1 to June of Y.
    d["year"] = d["label"]
    d["fiscal_year"] = d["label"] - (d["ends"] > 6).astype(int)
    d["fy_end"] = pd.to_datetime(pd.DataFrame({"year": d["fiscal_year"], "month": d["ends"], "day": 1})) + pd.offsets.MonthEnd(0)
    d["months"] = [9 if k in NINE_MONTHS else 12 for k in zip(d["name"], d["label"])]
    d["rev_own"] = d["rev_total"] - d["aid"]
    old = d["label"] < NEW_FORM
    d["exp_total"] = (d["exp_current"] + d["exp_capital"]).where(old)
    d[OLD_ONLY] = d[OLD_ONLY].where(old)
    d.loc[old, "parcel_tax"] = np.nan

    gap = (d["revenue_lines"] / d["printed_revenue"] - 1).abs()
    print("revenue lines within 0.1% of the form's printed total:", (gap <= 0.001).groupby(d["label"]).mean().round(3).to_dict(),
          "largest gap", round(gap.max(), 3))

    empty = d["rev_total"].eq(0) & d["exp_current"].eq(0)
    print("city-years without revenue or spending, dropped:", int(empty.sum()))
    d = d[~empty]
    u = d.groupby("state_id", as_index=False).last()[["state_id", "name", "county"]]
    u["gov_id"] = link(u)
    print("cities", len(u), "linked", int(u["gov_id"].notna().sum()), "| not linked:", u.loc[u["gov_id"].isna(), "name"].tolist())
    d = d.merge(u[["state_id", "gov_id"]], on="state_id").dropna(subset=["gov_id"])

    d = add_prices(d.sort_values(["gov_id", "fiscal_year"], ignore_index=True))
    d["suspect"] = suspect(d.assign(exp_total=d["exp_current"]))
    d["form"] = np.where(d["label"] < NEW_FORM, "to 2016", "from 2017")
    d["status"], d["source"], d["census_type"] = "reported", "California State Controller", "municipality"
    d = d[["gov_id", "year", "fiscal_year", "fy_end", "months", "form", "status", "suspect", "cpi_u", "cpi_u_fiscal_year", *MONEY,
           "source", "census_type", "state_id", "name", "county"]]
    if d.duplicated(["gov_id", "fiscal_year"]).any():
        raise ValueError("two records for one city and year")
    d.to_parquet(PANEL, index=False)
    print("panel", d.shape, "cities", d["gov_id"].nunique())


# ---- check -------------------------------------------------------------------------------------------------------------

def check():
    pd.set_option("display.width", 230, "display.max_columns", 60, "display.max_rows", 500)
    q = lambda sql: duckdb.sql(sql.replace("STATE", f"'{PANEL}'").replace("CENSUS", f"'{CENSUS}'")).df()
    ca = q("select * from STATE")
    print("1. Keys\n", q("""select count(*) n, count(distinct (gov_id, fiscal_year)) keys, count(distinct gov_id) cities,
        sum(suspect::int) suspect, count(*) filter (months <> 12) not_12_months from STATE""").to_string(index=False))
    print("cities by the state's year", ca.groupby("year").size().to_dict())
    parts = ca[list(TAXES)].sum(axis=1)
    print("taxes_total less its parts is licences: never negative beyond $5 in", f"{(ca['taxes_total'] - parts >= -5).mean():.2%}")

    print("\n2. Against Census, records it marks as reported: share within 1% (or $1,000) and total as a ratio, by form")
    m = q("select * from CENSUS where gov_id[1:3] = 'M06' and status = 'reported' and year >= 2003")
    m["exp_total"] -= m["exp_interest"]
    m["sales_and_transport_tax"] = m["sales_tax"]
    ca["sales_and_transport_tax"] = ca["sales_tax"] + ca["transport_tax"]
    cols = [c for c in ca if c in m and (c in MONEY or c == "sales_and_transport_tax")]

    def agree(shift):
        j = m.merge(ca.assign(year=ca["year"] + shift), on=["gov_id", "year"], suffixes=("", "_ca"))
        rows = {}
        for c in cols:
            for k, x in j.groupby("form"):
                x = x[x[c].notna() & x[c + "_ca"].notna() & (x[c].ne(0) | x[c + "_ca"].ne(0))]
                near = (x[c] - x[c + "_ca"]).abs() <= 0.01 * x[c].abs() + 1000
                rows[c, k] = len(x), near.mean(), x[c + "_ca"].sum() / x[c].sum() if x[c].sum() else np.nan
        return pd.DataFrame(rows, index=["n", "within 1%", "ratio"]).T.unstack().round(2)
    print(agree(0).to_string())
    for s in (-1, 1):
        print(f"state's year moved by {s:+d}, within 1%:", agree(s)["within 1%"].loc[
            ["property_tax", "police_current", "fire_current", "highways_current"]].to_dict("index"))

    print("\n3. Does the new form of 2017 break a column? The median city's change on the year before, and the share of cities"
          " that moved by more than a quarter")
    s = ca[ca["months"] == 12].set_index(["gov_id", "year"])[MONEY]
    before = s.groupby("gov_id").shift().where(s.index.get_level_values("year").to_series(index=s.index)
                                               .groupby("gov_id").diff().eq(1))
    change = (s / before).where((s > 1e5) | (before > 1e5)).replace([np.inf, 0], np.nan)
    y = change.index.get_level_values("year")
    span = {"2004-2016": y <= 2016, "2017": y == 2017, "2018-2025": y > 2017}
    print(pd.concat({f"median {k}": change[w].median() - 1 for k, w in span.items()}
                    | {f"moved {k}": ((change[w] - 1).abs() > 0.25).sum() / change[w].notna().sum() for k, w in span.items()},
                    axis=1).round(3).to_string())

    print("\n4. State totals by year, $ million")
    print((ca.groupby("year")[MONEY].sum(min_count=1) / 1e6).round(0).loc[[2003, 2007, 2011, 2015, 2016, 2017, 2018, 2021, 2025]]
          .T.to_string())


if __name__ == "__main__":
    t0 = time.time()
    {"fetch": fetch, "build": build, "check": check}[sys.argv[1]]()
    print(f"{time.time() - t0:.0f} s")
