# Massachusetts town budgets (`ma_finance`)

`data/interim/outcomes/ma_finance.parquet`: one row per town and fiscal year, all 351 cities and towns, 17,111 rows, 67 columns.
Fiscal year t runs from July of t-1 to June of t. Dollars are nominal; divide by `cpi_u` (1982-84 = 100) to compare years.

**Source.** Public Excel exports of the state's Division of Local Services, https://dlsgateway.dor.state.ma.us/reports/, fetched
22 December 2026. The pages state no licence. Prices: US city average CPI-U, in the OECD's copy, https://sdmx.oecd.org.
Rebuild with `python -m closecalls.outcomes.ma_finance fetch|build|check`; the code names every report.

| Columns | Meaning | Fiscal years |
|---|---|---|
| `levy_total`, `levy_<class>` | property tax charged; classes: residential, open space, commercial, industrial, personal | 2001-27, 338 towns so far in 2027; classes 1998-27 |
| `levy_limit`, `levy_limit_max` | legal limit on the levy; the limit plus voted debt and capital exclusions | 2000-27; 2002-27 |
| `levy_capacity`, `levy_ceiling` | room left under `levy_limit_max`; 2.5% of assessed value | 2002-27; 2001-27 |
| `new_growth`, `new_growth_value*` | tax added to the limit for new building; its assessed value | 2001-27 |
| `value_*`, `rate_*` | assessed value on 1 January of t-1; tax rate per $1,000 | 1998-27; total value 2001-27 |
| `sf_*` | single-family homes: value, number, average value, average tax bill | 1988-27 |
| `eqv` | the state's estimate of full market value, 1 January of t-1; its changes follow the assessments of FY t-1 | odd years 1971-2027 |
| `exp_*`, `rev_*` | General Fund spending and revenue, from year-end accounts, plus staff health claims paid by trust funds; `exp_health_insurance` is a separate report and overlaps `exp_fixed_costs` | 2001-25; 197 towns in 2026 |
| `budget_*` | revenue in the budget as adopted | 2003-27 |
| `debt_outstanding` | long-term debt, 30 June of t | 2003-25 |
| `stabilization_fund`, `stabilization_fund_general` | rainy-day funds, 30 June of t | 2000-22; 2023-25 |
| `free_cash` | spare cash certified as of 1 July of t-1 | 2003-27; 65% of towns in 2003 |
| `employees`, `wages` | full-time equivalents and W-2 pay for *calendar* year t-1, half of it before the fiscal year; noisy | 2001-25 |
| `population`, `income_per_head` | 1 July of t-1; tax returns for calendar year t-1 | 1991-2026 and a few earlier; 2004-25 |

**What could mislead**
- *The limits contain vote results.* `levy_limit` jumps when an override passes; `levy_limit_max` includes voted debt.
- *Schools.* A town in a regional district pays an assessment, filed under `exp_education` or, in some years, `exp_assessments`: use
  `exp_education_and_assessments`. When schools moved to a region, state aid and pay left the town's books: Ayer, Freetown,
  Lakeville, Shirley (FY2012), Chatham, Granville, Harwich (FY2013), Acton, Boxborough (FY2015), Lanesborough, Williamstown (FY2019),
  Berlin, Boylston (FY2020).
- *Health costs look double-counted until FY2006* in 36 self-insured towns (Newton, Quincy, Taunton): the payment into the health
  fund plus the claims paid from it. In FY2007 their `exp_total` falls 8% against other towns' and `exp_fixed_costs` by a third;
  `exp_total` minus `exp_fixed_costs` has no such break.
- *The two rainy-day columns do not join up.* From FY2017 towns moved special-purpose funds to a line these columns leave out: about
  95 towns in FY2023, when 29 fell by over half. Zeros are missing, because Mansfield, Hingham, Wilmington and others filed theirs
  elsewhere (https://pioneerinstitute.org/the-curious-case-of-the-missing-stabilization-funds/).
- *`population` jumps at each census.* FY1991, 2001, 2011 and 2021 are census counts, other years first estimates never revised:
  24-35% of towns move over 5% in the last three, 0-6% in most years. For growth or per-head figures use the `population` panel.
- *Single-family figures change in FY2022.* Before it, towns with a residential or means-tested senior exemption are missing (22 in
  FY2021, Boston among them); from it they appear, net of the exemption, so a town that adopts one later drops (Concord FY2024).
  There `levy_residential` is below rate x value. FY1988-92 has plain errors (Heath, Rowley).
- *Assessed values are not prices.* Many towns once revalued only every few years: 14-31% of average home values rose over 20% a year
  in FY2001-05. `levy_personal` jumps in FY2009 (median +25%), apparently as telephone lines over public ways were added.
- *The General Fund changes shape.* Grants and capital projects are outside it. Water and sewer leave it when a town gives them their
  own fund (Belmont FY2005, Everett FY2012), and `budget_enterprise` turns positive; but that column also holds Community
  Preservation money. Refinanced bonds make one-year spikes in the totals.
- *`rev_taxes` is cash received,* vehicle excise included; late bills shift it between years. `levy_total` avoids this.

**Changes to the state's figures.** All-zero accounts, negative debts, and zero homes, health costs, staff, pay or rainy-day funds are
set to missing. So are state aid, local receipts and other revenue in 36 town-years with the aid on another line (Gloucester
FY2004-06).
`rebuilt` marks FY1998-2001 rows where class values are levy / rate and the FY2001 levy is rate x value (the site's own is wrong in
about 100 towns; on FY2002-05 this is within 0.1% in 1,353 of 1,360 cases), and four later rows where rate x value replaces a wrong
levy.

**Checks.** Parts add to totals in all 8,963 accounts, and to the state's totals in all 26 years. All 55 figures from six towns' own
documents match, as do 5 state figures (3 seen only in search excerpts). Separate code re-read 147 random rows from the raw files and
found no difference. Towns file their accounts with this same office, so this tests the copying, not the accounts.
