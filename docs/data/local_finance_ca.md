# California cities: yearly accounts (`local_finance_ca`)

`data/interim/outcomes/local_finance_ca.parquet`: one row per city and year. 10,998 rows, 63 columns, 483 cities, fiscal years ending
September 2002 to June 2025. Nominal dollars; divide by `cpi_u_fiscal_year` (1982-84 = 100). Counties are not included.

**Source.** Annual reports that cities file with the State Controller, from [By the Numbers](https://bythenumbers.sco.ca.gov/), seven
workbooks called "Cities Raw Data", fetched 22 December 2026. The catalogue marks them public domain. Rebuild with
`python -m closecalls.outcomes.local_finance_ca fetch|build|check`, after `local_finance`.

**The state rewrote its form in 2017** (`form`). A column is filled only for the years in which it means the same thing. Names are
those of `local_finance` where the meaning is the same. The differences:

| Column | Years | Meaning |
|---|---|---|
| `hotel_tax`, `utility_tax`, `business_tax`, `transfer_tax`, `transport_tax`, `other_taxes` | all | one tax each. `transport_tax` is the city's share of county-wide sales taxes for roads and transit |
| `parcel_tax` | from 2017 | also inside `other_taxes`, where it cannot be told apart before 2017 |
| `property_tax_voted_debt` | all | levied to repay voter-approved debt; inside `property_tax` |
| `property_tax_vehicle_swap` | all | paid from 2005 in place of state aid, about a quarter of `property_tax`; subtract it for a series without that step |
| `exp_current`, `<function>_current` | all | running costs with utilities, without depreciation |
| `exp_capital`, `<function>_capital`, `exp_total` | to 2016 | construction with utilities. `exp_total` leaves out debt service |
| `exp_capital_general`, `debt_service_general` | all | construction and debt service outside utilities; also `public_safety_`, `transportation_` and `culture_capital` |
| `debt_outstanding`, `debt_issued` | all | without debt that is repaid by one district's owners (`district_debt_outstanding`); `debt_issued` counts bonds only |
| `go_debt_outstanding`, `pension_bonds_issued` | all | general obligation bonds, the kind voters approve; bonds sold to pay off pension debt |

**Coverage.** Nearly every city every year: 469-474 a year in 2003-10, 480-483 since. All 483 were linked by name and county.

**What could mislead**
- *Pension bonds look like spending.* Since 2019, 60 cities borrowed $5.4bn to pay off pension debt and booked it as running costs. El
  Segundo's police went from $24m to $77m and back. Leave out years with `pension_bonds_issued`, or use other columns.
- *Debt breaks in 2017:* 36% of cities moved by more than a quarter that year, against 19% in other years, because the new form asks for
  more. General obligation debt does not break.
- *Some large cities moved items in 2017.* San Francisco's administration falls from $1,265m to $479m, Long Beach's parks from $107m to
  $24m. Taxes, police, fire, libraries, water and sewers show no unusual jump.
- *State aid* swings by more than a quarter in half of all cities every year and agrees poorly with Census.
- *Year labels.* `year` is the state's, for books that closed from July of the year before to June. In five cities that close in September
  `fiscal_year` is a year less. Two reports cover nine months (`months`): Huntington Beach 2018 and El Segundo 2021.
- Reports are the cities' own. A few lines are negative, where a city corrected an earlier year.

**Checks.** Each report's revenue lines add up to its printed total, except for a small gap (at most 4%) in 14% of reports for 2015 and
2016. Against records that Census marks as reported, within 1%: fire 87-93%, highways 91-95%, libraries 93-96%, health 89-94%, police
80-82%; moved by a year either way, 4-9%. Property tax agrees in 91% from 2017 but 3% before, when Census's figure is half as large again.
The likely reason is that it counted redevelopment agencies, closed in 2012, with their city. Total revenue is 91-92% of Census's, debt
56% before 2017 and 81% after.
