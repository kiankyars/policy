# Pennsylvania cities, boroughs and townships: yearly accounts (`local_finance_pa`)

`data/interim/outcomes/local_finance_pa.parquet`: one row per government and year. 48,120 rows, 40 columns, 2,562 governments, 2006-2024.
Nominal dollars; divide by `cpi_u_fiscal_year` (1982-84 = 100). Counties are not included.

**Source.** Annual reports that municipalities must file with the Pennsylvania Department of Community and Economic Development, from its
[Municipal Statistics](https://apps.dced.pa.gov/Munstats-public/) site, "Statewide Municipal Annual Financial Reports", fetched 22
December 2026. The site says the figures are self-reported and states no licence. It lists years back to 1986, but the files to 2004
hold names and no amounts, and 2005 has only three reports. Rebuild with
`python -m closecalls.outcomes.local_finance_pa fetch|build|check`, after `local_finance`.

Column names mean the same as in `local_finance` where they are the same. The differences:

| Column | Meaning |
|---|---|
| `police_total` and other `*_total` by function | running and capital costs together; the reports do not separate them |
| `exp_total` | spending without debt service, which mixes interest and repayment and is in `debt_service` |
| `property_tax`, `per_capita_tax` | as Census has it, property tax includes the flat tax per head; subtract `per_capita_tax` for real estate tax alone |
| `income_tax`, `transfer_tax` | local earned income tax; tax on property sales |
| `rev_federal_aid`, `rev_local_aid` | aid from the federal government; from other local governments |
| `other_financing_sources`, `_uses` | loans and transfers between a town's own funds, left out of the totals |
| `status` | "reported, not yet approved" where the state had not approved the report |

**Coverage.** Of about 2,560 municipalities, 2,545 reported in 2006, 2,509 in 2022 and 2,470 in 2024.

**What could mislead**
- *Philadelphia's lines by function are erratic:* water is $361m, $0 and $366m in 2018-20, parks $81m, $510m, $515m and $70m in 2011-14.
  Its totals and property tax are steady, its income tax is not ($1.1bn, $1.6bn and $1.9bn in 2006-08).
- *Other financing sources* also hold some refunds and sales that Census counts as revenue. Without any such entry, 93% of reports agree
  with Census on revenue; with one, 59%.
- *Year end.* The reports do not give it. Philadelphia is set to June and all others to December, which is what Census has for all but
  seven places.
- *Administration, health and solid waste* are drawn differently from Census's; compare them only within this file.
- *Federal aid in 2021 and 2022* holds pandemic grants: two thirds of places go from none to some.
- Boroughs in two counties are listed twice; the empty second listing is dropped (Ellwood City, Tunnelhill, Shippensburg, Bethlehem).

**Checks.** The state's own lines add up to its totals in every report checked (2006, 2024). Against Census's reported records, within 1%:
property tax in 99-100%, state aid 98-100%, all taxes 89-96%, fire 95-97%, police 88%, revenue 61-66%. Shifted by a year either way,
property tax agrees in only 35-41%, so the years are right.
