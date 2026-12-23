"""Massachusetts city and town budgets: one row per town and fiscal year, from the state's public report site.

Fiscal year t runs from 1 July of year t-1 to 30 June of year t, and its property values are as of 1 January of year
t-1. Dollars are nominal. docs/data/ma_finance.md describes the columns.

    python -m closecalls.outcomes.ma_finance fetch|build|check
"""
from __future__ import annotations

import csv
import hashlib
import sys
import time
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import requests

from closecalls.geo import ROOT, load_govs, match_one

RAW = ROOT / "data" / "raw" / "ma_databank"
OUT = ROOT / "data" / "interim" / "outcomes" / "ma_finance.parquet"
SITE = "https://dlsgateway.dor.state.ma.us/reports/rdPage.aspx"
# US consumer prices (CPI-U, all items, city average, not seasonally adjusted) as republished by the OECD. The Bureau of
# Labor Statistics, which makes the index, limits requests per address and day and refused ours.
CPI = ("https://sdmx.oecd.org/public/rest/data/OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,1.0/USA.M.N.CPI.IX._T.N._Z"
       "?startPeriod=1969-07&format=csvfile")
AGENT = {"User-Agent": "natural-experiments-research/0.1"}
PAUSE = 4  # seconds between requests: each export runs a query on the state's server

# name: (report, table to export, the form field that holds the year)
REPORTS = {
    "population": ("Socioeconomic.Population.Population", "xtblPopulation", "iclYear"),
    "income": ("Socioeconomic.dor_incomepercap", "tbl_dor", "iclYear"),
    "eqv": ("PropertyTaxInformation.EQV.EQV", "xtEQV", "iclYear"),
    "single_family": ("AverageSingleTaxBill.SingleFamTaxBill_wRange", "tblSinglefamtaxbill", "iclYear"),
    "values": ("PropertyTaxInformation.AssessedValuesbyClass.assessedvaluesbyclass", "tblassessedvalues", "iclYear"),
    "rates": ("PropertyTaxInformation.taxratesbyclass.taxratesbyclass", "tbl_taxratesbyclass", "iclYear"),
    "levies": ("PropertyTaxInformation.TaxLevies.LeviesByClass", "tblTaxlevybyclass", "iclYear"),
    "levy_limits": ("Prop2.5.ExcessLevyCapandOverride_10_pres", "tblExcess", "iclYear"),
    "new_growth": ("NewGrowth.NewGrowth_dash_v2_test", "tblNewGrowth", "iclYear"),
    "budget": ("RevenueBySource.RBS.RevbySource2", "dtCurrent", "iclYear2"),
    "debt": ("Dashboard.Cat_6_Reports.LongTermDebt351", "tblLongTermDebt", "iclYear"),
    "stabilization": ("Dashboard.TrendAnalysisReports.StabFund", "tblStabilization", "iclYear"),
    "free_cash": ("Dashboard.Cat_1_Reports.CertifiedFreeCashBudget351", "TblCFC_PerBudg", "iclYear"),
    "health_insurance": ("ScheduleA.HealthInsurance.HealthInsExpenditures", "ctHealthExp", "iclYear"),
    "gf_expenditures": ("ScheduleA.GeneralFund", "xtGenFund", "islYear"),
    "gf_revenues": ("ScheduleA.GeneralFund", "xtGenFund", "islYear"),
    "personnel": ("ScheduleA.PesonnelExpenditures.PersonnelExpenditures", "ctPerExp", "islYear"),
}
# (name, first year, last year) of each request. The site's forms start in 2002, 2003 or 2007; it also answers for the
# earlier years given here and has nothing before them (tried on 22 December 2026). FY2000 of the spending, revenue and
# personnel reports exists but is on another basis: no school spending in any town, no school aid, triple the employees.
SPANS = [("population", 1970, 2026), ("income", 2003, 2025), ("eqv", 1970, 2026), ("single_family", 1988, 2027),
         ("values", 2002, 2027), ("rates", 1998, 2002), ("rates", 2003, 2027), ("levies", 1998, 1998),
         ("levies", 1999, 1999), ("levies", 2000, 2002), ("levies", 2003, 2027), ("levy_limits", 2001, 2001),
         ("levy_limits", 2002, 2002), ("levy_limits", 2003, 2027), ("new_growth", 2000, 2002),
         ("new_growth", 2003, 2027), *[("budget", y, y + 4) for y in range(2003, 2027, 5)], ("debt", 2003, 2026),
         ("stabilization", 2000, 2027), ("free_cash", 2002, 2027), ("health_insurance", 2000, 2026),
         *[(n, y, y) for y in range(2001, 2027) for n in ("gf_expenditures", "gf_revenues", "personnel")]]
# The levy reports print percentages, and one town with a zero total makes the whole state-wide query fail.
LEAVE_OUT = {("levies", 1998): ["Abington", "Erving", "New Bedford"],
             ("levies", 1999): ["Abington", "Avon", "Lawrence", "New Bedford", "Winthrop"],
             ("levy_limits", 2002): ["Ashby"]}

CLASSES = {"residential": "Residential", "open_space": "Open Space", "commercial": "Commercial",
           "industrial": "Industrial", "personal": "Personal Property"}
# Our column: the site's column, or a list of them to add up.
COLUMNS = {
    "levy_limits": {"levy_total": "Total Tax Levy", "levy_limit": "Levy Limit w/o Debt & Capital Exclusions",
                    "levy_limit_max": "Maximum Levy Limit", "levy_ceiling": "Levy Ceiling",
                    "value_total": "Total Assessed Value"},
    "new_growth": {"new_growth": "Total New Growth Applied to Levy Limit", "new_growth_value": "Total New Growth Value",
                   "new_growth_value_residential": "Residential New Growth Value",
                   "last_limit": "Prior Year's Levy Limit"},
    "levies": {**{f"levy_{k}": f"{v} Levy" for k, v in CLASSES.items()}, "levy_by_class": "Total Levy"},
    "values": {**{f"value_{k}": v for k, v in CLASSES.items()}, "value_by_class": "Total"},
    "rates": {f"rate_{k}": v for k, v in CLASSES.items()},
    "single_family": {"sf_value": "Single-Family Values", "sf_parcels": "Single-Family Parcels",
                      "sf_average_value": "Average Single-Family Value", "sf_average_bill": "Single-Family Tax Bill"},
    "gf_expenditures": {"exp_general_government": "General Government", "exp_public_safety": "Public Safety",
                        "exp_education": "Education", "exp_public_works": "Public Works",
                        "exp_human_services": "Human Services", "exp_culture_recreation": "Culture and Recreation",
                        "exp_fixed_costs": "Fixed Costs", "exp_assessments": "Intergov Assessments",
                        "exp_other": "Other Expenditures", "exp_debt_service": "Debt Service",
                        "exp_total": "Total Expenditures",
                        "exp_education_and_assessments": ["Education", "Intergov Assessments"]},
    "gf_revenues": {"rev_taxes": "Taxes", "rev_state_aid": "State Revenue",
                    "rev_local_receipts": ["Service Charges", "Licenses and Permits", "Special Assessments",
                                           "Fines and Forfeitures", "Miscellaneous"],
                    "rev_other": ["Federal Revenue", "Revenue from Other Governments", "Other Financing Sources",
                                  "Transfers"],
                    "rev_total": "Total Revenues"},
    "budget": {"budget_state_aid": "State Aid", "budget_local_receipts": "Local Receipts", "budget_other": "All Other",
               "budget_total": "Total Receipts", "budget_enterprise": "Enterprise & CPA Funds"},
    "debt": {"debt_outstanding": "Total Outstanding Debt (Schedule A Part 10)"},
    "stabilization": {"stabilization_fund": "Stabilization Fund Amount"},
    "free_cash": {"free_cash": "Certified Free Cash as of 7/1"},
    "personnel": {"employees": "Total Employees", "wages": "Total Salaries & Wages"},
}
# Reports with one column per year: our column, and what to add to the site's year to get the fiscal year. Population is
# the first estimate for 1 July, the first day of fiscal year t+1, but the census count of 1 April in 1990, 2000, 2010
# and 2020; full market value is as of 1 January, like the assessments.
WIDE = {"health_insurance": ("exp_health_insurance", 0), "population": ("population", 1),
        "income": ("income_per_head", 1), "eqv": ("eqv", 1)}
NAN = float("nan")


def _path(name, first, last):
    return RAW / (f"{name}_{first}.xlsx" if first == last else f"{name}_{first}_{last}.xlsx")


def _save(path, r):
    """Keep the answer and note when and how it was asked for: the site is live, and its latest years change daily."""
    path.write_bytes(r.content)
    log = RAW / "manifest.csv"
    new = not log.exists()
    with open(log, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["file", "bytes", "sha256", "fetched_utc", "asked"])
        w.writerow([path.name, len(r.content), hashlib.sha256(r.content).hexdigest(),
                    datetime.now(timezone.utc).isoformat(timespec="seconds"), r.url])
    print(path.name, len(r.content), "bytes", flush=True)


def _export(name, first, last):
    """One spreadsheet. The shared fetch.sh does not fit here: it asks for the size first and drops slow starts, and
    each of those would run the query again on the state's server. Errors come back as a web page with status 200."""
    report, table, field = REPORTS[name]
    q = {"rdReport": report, "rdReportFormat": "NativeExcel", "rdExportTableID": table, "rdExportFilename": name,
         "rdShowGridlines": "True", "rdExcelOutputFormat": "Excel2007",
         field: ",".join(str(y) for y in range(first, last + 1))}
    if name.startswith("gf_"):
        q["islAmountType"] = name[3:].capitalize()
    skip = LEAVE_OUT.get((name, first))
    if skip:
        towns = [t for t in _read("population")["Municipality"] if t not in skip]
        r = requests.post(SITE, params=q, data=[("iclMuni", t) for t in towns], headers=AGENT, timeout=180)
    else:
        r = requests.get(SITE, params=q, headers=AGENT, timeout=180)
    time.sleep(PAUSE)
    if r.status_code in (401, 403, 429):
        raise SystemExit(f"the site refused (http {r.status_code}); stopping")
    r.raise_for_status()
    if r.content[:2] != b"PK":
        raise RuntimeError(f"{name} {first}-{last}: not a spreadsheet: {r.text[:200]!r}")
    _save(_path(name, first, last), r)


def fetch():
    RAW.mkdir(parents=True, exist_ok=True)
    for span in SPANS:
        if not _path(*span).exists():
            _export(*span)
    if not (RAW / "cpi_oecd.csv").exists():
        r = requests.get(CPI, headers=AGENT, timeout=60)
        r.raise_for_status()
        _save(RAW / "cpi_oecd.csv", r)


def _read(name, towns_only=True):
    """All files of one report, as text. Some end with a row of state totals, and some include Devens (code 840)."""
    header = 1 if name == "budget" else 0  # that report has a row of group titles above the column names
    files = []
    for span in SPANS:
        if span[0] == name:
            f = pd.read_excel(_path(*span), dtype=str, header=header).rename(columns=lambda c: str(c).strip())
            files.append(f.loc[:, ~f.columns.duplicated()].assign(file_year=span[1]))
    d = pd.concat(files, ignore_index=True)
    return d[d["DOR Code"].between("001", "351")] if towns_only else d


def _panel(name):
    d = _read(name)
    d = d.set_index([d["DOR Code"].rename("dor_code"),
                     pd.to_numeric(d["Fiscal Year"]).astype(int).rename("fiscal_year")])
    out = {}
    for ours, theirs in COLUMNS[name].items():
        theirs = theirs if isinstance(theirs, list) else [theirs]
        out[ours] = d[theirs].apply(pd.to_numeric).sum(axis=1, skipna=False)
    return pd.DataFrame(out)


def _wide(name):
    column, shift = WIDE[name]
    d = _read(name).set_index("DOR Code")
    d = d[[c for c in d if c.isdigit()]].apply(pd.to_numeric)
    d.columns = d.columns.astype(int) + shift
    return d.stack().rename(column).rename_axis(["dor_code", "fiscal_year"])


def _prices():
    """Average price index from July to June, 1982-84 = 100. October 2025 was never published: FY2026 has 11 months."""
    d = pd.read_csv(RAW / "cpi_oecd.csv")
    month = pd.PeriodIndex(d["TIME_PERIOD"], freq="M")
    g = d["OBS_VALUE"].groupby(month.year + (month.month > 6))
    return (g.mean() * 237.017 / 100)[g.count() >= 11]  # 2015 is 100 at the OECD and averaged 237.017 in the original


def _tidy(p):
    year = p.index.get_level_values("fiscal_year")

    # A town whose Schedule A is not in shows zero on every line of it.
    p.loc[p["exp_total"] == 0, [c for c in p if c.startswith(("exp_", "rev_"))]] = NAN
    # Other zeros that mean "not reported". Zero debt or industrial property can be true and stay. A zero stabilization
    # fund often is not: Mansfield, Hingham and Wilmington, among others, filed theirs under special revenue.
    for c in [*COLUMNS["single_family"], "exp_health_insurance", "employees", "wages", "stabilization_fund"]:
        p[c] = p[c].where(p[c] > 0)
    p["debt_outstanding"] = p["debt_outstanding"].where(p["debt_outstanding"] >= 0)

    # Towns moved special-purpose stabilization funds to a line of their own, outside this figure, from FY2017 on, about
    # 95 of them in FY2023 alone. The state's own form for this report stops at FY2022. FY2027 holds two drafts.
    general = p["stabilization_fund"].where((year >= 2023) & (year < 2027))
    p.insert(p.columns.get_loc("stabilization_fund") + 1, "stabilization_fund_general", general)
    p["stabilization_fund"] = p["stabilization_fund"].where(year < 2023)

    # In some years a town's accounts have its state aid on another revenue line (Gloucester FY2004-06, Plymouth
    # FY2001-03). Its budget shows the aid; budgets start in FY2003, and that one stands in for the two years before.
    aid = p.groupby(level=0)["budget_state_aid"].bfill()
    astray = (p["rev_state_aid"] < .3 * aid) & (aid - p["rev_state_aid"] > .01 * p["rev_total"])
    p.loc[astray, ["rev_state_aid", "rev_local_receipts", "rev_other"]] = NAN

    # FY2001 of the levy-limit report is partly wrong. The levy differs from rate x value in about 100 towns, 9 of them
    # with a negative levy, and the maximum limit leaves out voted exclusions in at least 49. Its limit agrees with the
    # next year's report, and its total value with levies and rates in the other towns.
    p.loc[year == 2001, ["levy_total", "levy_limit_max"]] = NAN
    # Errors in the levy of Gill, Hanover, Tyngsborough and West Boylston: it breaks the legal maximum or the total of
    # the budget it is part of, and rate x value does not.
    wrong = [("106", 2015), ("122", 2007), ("301", 2005), ("321", 2006)]
    p.loc[wrong, "levy_total"] = p.loc[wrong, "levy_by_class"]
    p["levy_total"] = p["levy_total"].fillna(p["levy_by_class"].where(year > 2001))
    p["value_total"] = p["value_total"].fillna(p["value_by_class"])
    # Every growth report repeats the limit of the year before, always the same figure, so it reaches back a year more.
    p["levy_limit"] = p["levy_limit"].fillna(p.groupby(level=0)["last_limit"].shift(-1))
    p["levy_capacity"] = p["levy_limit_max"] - p["levy_total"]

    # FY1998-2001 have levies and rates by class but no values, and no commercial levy. A levy is its rate times its
    # value, so the rest follows, except where a residential exemption lowers the levy; the state kept those towns out
    # of the single-family report until FY2022.
    old = year <= 2001
    for k in ["residential", "commercial", "industrial", "personal"]:
        p.loc[old & ~(p[f"rate_{k}"] > 0), [f"levy_{k}", f"rate_{k}"]] = NAN
    p.loc[old & p["levy_residential"].isna(), ["levy_open_space", "rate_open_space"]] = NAN
    p["rebuilt"] = old & p["sf_average_value"].notna() & p["levy_residential"].notna()
    known = ["residential", "open_space", "industrial", "personal"]
    for k in known:
        value = (1000 * p[f"levy_{k}"] / p[f"rate_{k}"]).where(p[f"levy_{k}"] != 0, 0)
        p.loc[p["rebuilt"], f"value_{k}"] = value
    rest = (p["value_total"] - p[[f"value_{k}" for k in known]].sum(axis=1, min_count=4)).where(p["rebuilt"])
    p.loc[p["rebuilt"], "value_commercial"] = rest
    p["levy_commercial"] = p["levy_commercial"].fillna(rest * p["rate_commercial"] / 1000)
    p.loc[year == 2001, "levy_total"] = p[[f"levy_{k}" for k in CLASSES]].sum(axis=1, min_count=5)
    p.loc[wrong, "rebuilt"] = True
    return p.drop(columns=["levy_by_class", "value_by_class", "last_limit"])


def build():
    towns = _read("population").set_index("DOR Code")[["Municipality", "County"]].rename_axis("dor_code")
    towns.columns = ["town", "county"]
    towns["county"] = towns["county"].str.title()
    found = [match_one("MA", "municipality", t, c) for t, c in towns.itertuples(index=False)]
    towns.insert(0, "gov_id", [f[0] for f in found])
    how = pd.Series([f[1] for f in found]).value_counts().to_dict()
    print(f"towns matched to an id: {towns['gov_id'].notna().sum()} of {len(towns)} {how}")
    assert towns["gov_id"].notna().all() and towns["gov_id"].is_unique

    p = _tidy(pd.concat([_panel(n) for n in COLUMNS] + [_wide(n) for n in WIDE], axis=1).sort_index())
    p = p[p.drop(columns="rebuilt").notna().any(axis=1)].reset_index()
    p["cpi_u"] = p["fiscal_year"].map(_prices()).round(3)
    money = [c for c in p if c.startswith(("levy_", "value_"))]
    p[money] = p[money].round(2)
    p = towns.reset_index().merge(p, on="dor_code")
    p = p[["gov_id", "fiscal_year", *[c for c in p if c not in ("gov_id", "fiscal_year")]]]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    p.to_parquet(OUT, index=False)
    print(f"{OUT}: {len(p):,} rows, {p.shape[1]} columns, fiscal years {p.fiscal_year.min()}-{p.fiscal_year.max()}")


# Figures published elsewhere. State: the Department of Revenue's annual report for FY2024. Boston: its page on FY2023
# property taxes. Cambridge: its FY2024 tax rate summary. The others: the Schedule A filings they post themselves, with
# spending by function added up from the department totals.
PUBLISHED = {
    (None, 2024): {"levies_by_class": 21_753_354_235, "free_cash": 2_758_210_481},
    ("Boston", 2023): {"rate_residential": 10.74, "rate_commercial": 24.68},
    ("Cambridge", 2024): {"value_residential": 39_460_679_997, "value_commercial": 16_032_578_283,
                          "value_industrial": 17_951_401_249, "value_personal": 2_438_935_270,
                          "value_total": 75_883_594_799},
    ("Gill", 2024): {"exp_general_government": 369_037, "exp_public_safety": 411_994, "exp_education": 1_916_704,
                     "exp_public_works": 805_557, "exp_human_services": 27_782, "exp_culture_recreation": 36_690,
                     "exp_debt_service": 63_264, "rev_taxes": 3_648_056, "rev_state_aid": 163_832,
                     "rev_total": 4_312_008, "debt_outstanding": 150_520, "stabilization_fund_general": 300_826},
    ("Plymouth", 2024): {"exp_general_government": 13_361_112, "exp_public_safety": 33_860_482,
                         "exp_education": 114_931_425, "exp_public_works": 11_029_469, "exp_human_services": 1_618_554,
                         "exp_culture_recreation": 4_067_338, "exp_debt_service": 15_849_719, "rev_taxes": 228_712_803,
                         "rev_state_aid": 35_804_286, "rev_total": 287_106_663, "debt_outstanding": 212_762_731,
                         "stabilization_fund_general": 13_563_892},
    ("Topsfield", 2022): {"exp_general_government": 1_591_878, "exp_public_safety": 2_832_234,
                          "exp_education": 18_218_788, "exp_public_works": 1_831_072, "exp_human_services": 263_975,
                          "exp_culture_recreation": 668_110, "exp_debt_service": 1_309_563, "rev_taxes": 28_313_670,
                          "rev_state_aid": 2_122_740, "rev_total": 31_820_589, "debt_outstanding": 24_313_100,
                          "stabilization_fund": 2_496_596},
    ("Lowell", 2017): {"exp_general_government": 12_188_451, "exp_public_safety": 44_898_360,
                       "exp_education": 170_432_002, "exp_public_works": 12_743_639, "exp_human_services": 3_443_883,
                       "exp_culture_recreation": 4_014_212, "exp_debt_service": 9_742_713, "rev_taxes": 137_089_569,
                       "rev_state_aid": 170_432_371, "rev_total": 332_512_358, "debt_outstanding": 239_289_694,
                       "stabilization_fund": 12_540_522},
}
# Large and small, coast and hills, with and without their own schools, high and low in value.
DOZEN = ["Boston", "Springfield", "Newton", "Brockton", "Arlington", "Acton", "Barnstable", "Nantucket", "Abington",
         "Great Barrington", "Gill", "Mount Washington"]


def check():
    d = pd.read_parquet(OUT)
    p = d.set_index(["town", "fiscal_year"])
    numbers = [c for c in p.columns if c not in ("gov_id", "dor_code", "county", "rebuilt")]
    twice = d.duplicated(["gov_id", "fiscal_year"]).sum()
    print(f"{len(d):,} rows, {d.gov_id.nunique()} towns, FY{d.fiscal_year.min()}-{d.fiscal_year.max()}, "
          f"{twice} duplicate keys, {np.isinf(p[numbers]).sum().sum()} infinite")
    print("negative figures:", (p[numbers] < 0).sum()[lambda n: n > 0].to_dict())

    def agree(what, a, b, within=1.0, relative=False):
        gap = ((a - b) / (b if relative else 1)).dropna()
        off = gap[gap.abs() > within].sort_values(key=abs, ascending=False)
        worst = "; largest " + ", ".join(f"{t} {y} {g:,.3g}" for (t, y), g in off.head(5).items()) if len(off) else ""
        print(f"  {what}: {len(gap) - len(off):,} of {len(gap):,}{worst}")

    def total(prefix, parts):
        return p[[prefix + k for k in parts]].sum(axis=1, min_count=len(parts))

    print("\nadding up, to $1 unless noted")
    lines = [c[4:] for c in COLUMNS["gf_expenditures"] if c not in ("exp_total", "exp_education_and_assessments")]
    agree("spending lines = total", total("exp_", lines), p.exp_total)
    agree("revenue groups = total", total("rev_", ["taxes", "state_aid", "local_receipts", "other"]), p.rev_total)
    agree("budget: levy + aid + receipts + other = total",
          p.levy_total + total("budget_", ["state_aid", "local_receipts", "other"]), p.budget_total)
    agree("class values = total value", total("value_", CLASSES), p.value_total)
    agree("class levies = levy, 0.1%", total("levy_", CLASSES), p.levy_total, .001, True)
    for k in CLASSES:
        agree(f"{k} levy = rate x value, 0.1%", p[f"levy_{k}"].where(p[f"levy_{k}"] > 0),
              (p[f"rate_{k}"] * p[f"value_{k}"] / 1000).where(p[f"levy_{k}"] > 0), .001, True)
    agree("average bill = average value x rate", p.sf_average_bill, p.sf_average_value * p.rate_residential / 1000)
    agree("levy ceiling = 2.5% of value", p.levy_ceiling, p.value_total * .025)
    # The FY2001 method tried where the answer is known, in the towns it is used for.
    known = ["residential", "open_space", "industrial", "personal"]
    worth = sum((1000 * p[f"levy_{k}"] / p[f"rate_{k}"]).where(p[f"levy_{k}"] != 0, 0) for k in known)
    again = total("levy_", known) + (p.value_total - worth) * p.rate_commercial / 1000
    later = p.index.get_level_values("fiscal_year").isin(range(2002, 2006)) & p.sf_average_value.notna()
    agree("FY2001 method on FY2002-2005 levies, 0.1%", again[later], p.levy_total[later], .001, True)
    ratio = (p.levy_total / p.rev_taxes)[p.sf_average_value.notna()].groupby(level="fiscal_year").median()
    print("  levy / all taxes collected, median town: " + ", ".join(f"FY{y} {ratio[y]:.3f}" for y in range(2001, 2006)))
    over = (p.levy_total / p.levy_limit_max - 1).dropna()
    print(f"  levy above the legal maximum by over 0.1%: {(over > .001).sum()} of {len(over):,}")
    last = p.levy_limit.unstack("fiscal_year").shift(1, axis=1).stack().reindex(p.index)
    gap = (p.levy_limit - 1.025 * last - p.new_growth).dropna()
    print(f"  limit = 1.025 x last year's + new growth, to $2: {(gap.abs() <= 2).mean():.1%} of {len(gap):,}; "
          "the rest are votes and corrections, and were not looked at")

    print("\nagainst the state's own total rows (Schedule A), by year")
    for name, column in (("gf_expenditures", "exp_total"), ("gf_revenues", "rev_total"), ("personnel", "wages")):
        raw = _read(name, towns_only=False)
        state = pd.to_numeric(raw[raw["DOR Code"] == "Totals:"].set_index("file_year")[COLUMNS[name][column]])
        gap = (p[column].groupby(level="fiscal_year").sum().reindex(state.index) - state).abs()
        print(f"  {column}: {(gap < 1).sum()} of {len(gap)} years equal, largest gap ${gap.max():,.0f}")

    print("\nagainst figures published elsewhere")
    p["levies_by_class"] = total("levy_", CLASSES)
    for (town, y), figures in PUBLISHED.items():
        ours = p.xs(y, level="fiscal_year")[list(figures)].sum() if town is None else p.loc[(town, y), list(figures)]
        gaps = {c: f"{ours[c]:,.2f} against {v:,}" for c, v in figures.items()
                if round(ours[c], 2 if v < 1000 else 0) != v}
        print(f"  {town or 'state'} FY{y}: {len(figures) - len(gaps)} of {len(figures)} equal {gaps or ''}")
    fy = {y: d[d.fiscal_year == y].set_index("gov_id") for y in (2024, 2025, 2026, 2027)}
    people, homes = fy[2026].population, fy[2024].sf_parcels
    print(f"  state average single-family bill FY2024: {(fy[2024].sf_average_bill * homes).sum() / homes.sum():,.0f} "
          f"against 7,399; full market value per head: {fy[2027].eqv.sum() / people.sum():,.0f} against 302,314; "
          f"income per head: {(fy[2025].income_per_head * people).sum() / people.sum():,.0f} against 62,943")

    print("\nshare of the 351 towns with a figure (%)")
    show = [1971, 1981, 1988, 1992, 1998, 2000, 2001, 2002, 2003, 2008, 2012, 2016, 2020, 2022, 2024, 2025, 2026, 2027]
    cover = (p[numbers].notna().groupby(level="fiscal_year").sum() / 351 * 100).round().astype(int)
    print(cover.reindex(show).T.to_string())
    kind = d.gov_id.map(load_govs().query("state == 'MA' and kind != 'school_district'").set_index("gov_id").kind)
    print("\nby kind, FY2002-2025 (%)")
    main = ["levy_total", "levy_limit", "value_total", "sf_average_bill", "exp_total", "debt_outstanding", "free_cash"]
    recent = d.fiscal_year.between(2002, 2025)
    print((d.loc[recent, main].notna().groupby(kind[recent]).mean() * 100).round(1).to_string())

    print("\nchanges of over 20% that reverse the next year (a mark of typing errors or one-off items)")
    for c in ["levy_total", "levy_limit", "value_total", "sf_average_value", "sf_average_bill", "rev_taxes", "wages",
              "exp_education", "exp_education_and_assessments", "exp_public_safety", "exp_total", "population"]:
        w = np.log(p[c].where(p[c] > 0)).unstack("fiscal_year").reindex(columns=range(1988, 2028)).diff(axis=1)
        turn = (w.abs() > np.log(1.2)) & (w.shift(-1, axis=1).abs() > np.log(1.2)) & (w * w.shift(-1, axis=1) < 0)
        big = turn[p.population.groupby(level="town").last() > 5000].stack()
        print(f"  {c}: {turn.sum().sum()} of {w.notna().sum().sum():,}; in towns over 5,000 people {big.sum()}: "
              + ", ".join(f"{t} {y}" for t, y in big[big].index[:6]))

    print("\na dozen towns")
    look = ["levy_total", "levy_limit", "rate_residential", "sf_average_value", "sf_average_bill", "exp_total",
            "exp_education", "exp_public_safety", "debt_outstanding", "free_cash", "population"]
    for t in DOZEN:
        print(f"\n{t}\n" + p.loc[t].reindex([1988, 1995, 2001, 2005, 2010, 2015, 2020, 2025, 2027])[look].T.to_string(
            float_format=lambda x: f"{x:,.2f}" if abs(x) < 100 else f"{x:,.0f}", na_rep="-"))


if __name__ == "__main__":
    dict(fetch=fetch, build=build, check=check)[sys.argv[1]]()
