# New York counties, cities, towns and villages: yearly accounts (`local_finance_ny`)

`data/interim/outcomes/local_finance_ny.parquet`: one row per government and fiscal year. 48,927 rows, 55 columns, 1,606 governments,
1995-2025. Nominal dollars; divide by `cpi_u_fiscal_year` (1982-84 = 100). New York City is not in the source.

**Source.** The annual reports that governments file with the New York State Comptroller, by account code, from
https://wwe1.osc.state.ny.us/localgov/findata/financial-data-for-local-governments.cfm, fetched 22 December 2026. The page states no
license. Rebuild with `python -m closecalls.outcomes.local_finance_ny fetch|build|check`, after `local_finance`.

Column names and `fiscal_year` mean the same as in `local_finance`. Which account goes into which column is written out at the top of
the module; where Census's own rule was unclear, I kept the choice that agreed best with Census. Extra columns:

| Column | Meaning |
|---|---|
| `employee_benefits` | pensions and insurance for all staff; New York books them apart, so `police_current` and the rest leave them out |
| `sales_tax_from_county`, `mortgage_tax` | a town's share of county sales tax; mortgage tax (counted in `taxes_total`, not in state aid) |
| `sales_tax_passed_on` | county sales tax handed to towns, taken out of the county's revenue, sales tax and spending |
| `debt_principal_paid`, `notes_outstanding`, `notes_issued` | debt repaid; short-term notes, which are renewed yearly. `debt_issued` leaves notes out, `debt_outstanding` includes them |
| `months` | length of the fiscal year, from 2013 |

**Coverage.** Nearly everyone, every year: all 57 counties and 61 cities; 930 towns now exist and 929 reported in 1995, 916 in 2020, 902
in 2023. The last two years are incomplete: 885 and 846 towns, 505 and 479 of about 530 villages.

**What could mislead**
- The accounts are as filed by each government.
- *Counties and sales tax.* Until 2005 counties booked sales tax after handing towns their share, by 2007 most booked it before. The
  panel shows it after, in all years. Without this, county revenue would jump by $1.6bn.
- *Year ends.* The files up to 2012 give each government one fixed year end, so a change before 2013 cannot be seen.
- *Large counties swing* for reasons in their own reports: Nassau repaid $977m of debt in 2008 against $210m the year before, and
  Westchester's administration falls from $349m to $153m in 2011.
- *Debt* is listed only for governments that have some. A place with no entry and no payments is set to zero; with payments but no entry
  it is missing (254 rows).
- *Do not join to Census's figures for cities and counties.* Census adds the schools of Buffalo, Rochester, Syracuse and Yonkers and
  Jamestown's college (revenue here is 0.43 of Census's in those five; the middle ratio is 0.99 in the other 56), and the colleges and
  hospitals of counties (middle ratio for spending 0.79; 0.89 once those are added; the rest is unexplained).

**Changes to the source.** Left out: money held for others, funds that only recharge departments, transfers between funds, borrowing,
depreciation and other entries that are not payments; and three villages' seven-month stubs (Kiryas Joel and Middleburgh 2021, Schoharie
2020). Six governments have no id: the villages of Fillmore, Mooers and Schenevus (1995-96 only), and the towns of East Rochester, Mount
Kisco and Scarsdale, which are the same places as their villages.

**Checks.** Against Census's reported records, within 1%: property tax in 94% of towns and 96% of villages, revenue 79% and 82%, police
89% and 83%, highways 90% and 93%, administration 87% and 92%, capital spending 90% and 92%. Shifted by a year either way, property tax
agrees in only 21-29%, so the years are right. Spending agrees less (60% and 52%) because Census doubles interest here from 2013.
