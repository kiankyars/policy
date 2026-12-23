# Local government finances, all states (`local_finance`)

`data/interim/outcomes/local_finance.parquet`: one row per government and survey year. 902,467 rows, 57 columns, 39,222 counties,
cities, towns and townships, 1967 and 1970-2024. Dollars are nominal; divide by `cpi_u_fiscal_year` (1982-84 = 100).

**Source.** US Census Bureau, Census of Governments and Annual Survey of State and Local Government Finances: the [historical
database](https://www2.census.gov/programs-surveys/gov-finances/datasets/historical/_IndFin_1967-2012.zip) to 2011, then the [yearly
unit files](https://www2.census.gov/programs-surveys/gov-finances/tables/). US government work, public domain. Prices: US city average
CPI-U, in the OECD's copy (https://sdmx.oecd.org, see `prices.py`). Rebuild with `python -m closecalls.outcomes.local_finance
fetch|build|check`.

**For before and after, use `fiscal_year`,** the calendar year in which the books closed, and leave out rows where `suspect` is true or
`fy_end_sure` is false. `year` is Census's survey year, which holds books closed from July of the year before to June. For a town that
closes in December, survey year 2012 is calendar 2011.

| Columns | Meaning |
|---|---|
| `rev_total`, `rev_own`, `rev_state_aid` | revenue with utilities, without pension funds; the part raised locally; aid from the state |
| `taxes_total`, `property_tax`, `sales_tax` | taxes and licences; property tax; general sales tax |
| `exp_total` and its parts | spending without debt repaid: `exp_current`, `exp_capital`, `exp_interest`, `exp_to_governments` |
| `<function>_current`, `_capital` | running and capital costs of police, fire, highways, parks, libraries, sewerage, solid waste, water, health and hospitals, administration, education |
| `debt_outstanding`, `debt_issued` | all debt at year end; long-term debt issued. Debt for private users is apart (`private_*`, 1982-2021) |
| `status`, `imputed_share_*` | reported, partly imputed, or not usable (amounts blank); share of dollars imputed, from 2012 |
| `census_year`, `fy_end_sure`, `suspect` | full count; month of year end confirmed; likely error in the source (6,159 rows) |

**Coverage:** share of today's governments with usable revenue and spending. Full counts come only in years ending in 2 and 7.

| | 1977 | 1982 | 1987 | 1992 | 1997 | 2002 | 2007 | 2012 | 2017 | 2022 | other years since 1993 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Counties | .96 | .95 | .93 | .77 | .88 | .86 | .85 | .88 | .71 | .76 | .36-.54 |
| Cities, boroughs, villages | .82 | .88 | .84 | .78 | .85 | .79 | .85 | .84 | .76 | .75 | .05-.17 |
| Towns, townships | .88 | .94 | .90 | .84 | .87 | .83 | .91 | .90 | .83 | .77 | .04-.12 |

1979, 1981 and 1984-86 are nearly complete too. Between counts, large places are covered and small ones are not: in 2010, 88% of cities
over 50,000 people and 5% of those under 2,500. For small places use the states' own yearly accounts (`local_finance_ny`,
`local_finance_pa`, `local_finance_ca`, `ma_finance`).

**What could mislead: records**
- *Imputed figures* follow other places' growth or repeat an old year, so they hide real change. They are blank here; the full versions
  of those rows are in `local_finance_imputed.parquet`. In 2022 Census imputed 20-23% of governments outright; in 2012, 8-15%.
- *Estimates that Census did not mark* are blanked too: 5,308 records of 1970-76 that are the year before plus exactly 5%, and 532 that
  repeat an older year. Below $40,000 of revenue the 5% cannot be told from chance, so some remain. For 2007-11 Census marked a record
  only if all of it was imputed, so `reported` promises less there.
- *Zero or missing?* To 1980 small places got short forms, and the source has 0 for what was not asked. Such zeros are missing here if
  few of the places known to have the service show any. Also missing: 581 debts of zero that the same record contradicts (interest paid,
  too little repaid), and all but the debt of 294 records where Census knew nothing else, most since 2017 and nearly half in North
  Carolina. False zeros remain for libraries in 1979, for debt (of places that owed over $100,000 in 2017, 30% in Utah and 6% elsewhere
  show none in 2022), and for single items in one year (highways in a quarter of Michigan's townships in 2002).
- *`suspect`* marks: half or part of the form missing; revenue or spending ten times, or a tenth of, the records on both sides (five
  times if the other side of the budget disagrees); taxes ten times or a fifth of both, as in Harris County, Texas, in 2023; a fall
  below a fifth of both the place's own past and similar places (1,000 people or more); and 24 pairs of places with one and the same
  form. Building projects that the record accounts for are not marked, nor is a fivefold rise of revenue alone, often a real grant or
  sale. A first or last record has one neighbour only, so a small place may be marked because that one was unusual. Sudden rises that
  last are not marked.
- *Year-end months* were refreshed only in 1972, 1977, 1987, 1991-92, 2000-02 and 2012. 12% of rows have `fy_end_sure` false. 4,013
  rows, mostly 1986, have no `fiscal_year`. Books closed on 1-15 January count as December's.
- *A few places are dated a year off.* Against the states' own accounts in New York, Pennsylvania and California, 15 of 3,883 places had
  a wrong date for years on end, among them Philadelphia, Syracuse and Long Beach. They are corrected here; the module's `dates` command
  repeats the test. Elsewhere expect about one in 250, uncorrected.
- *`population`* is what Census printed beside the accounts, with some gross one-year errors. For amounts per head use
  `population.parquet`. Some 30 totals are negative in the source, nearly all from 2022 on.

**What could mislead: definitions**
- *Merged city-counties* carry the city's id, so they jump from the old city's figures at the merger or some years later: Lexington
  (1975), Anchorage (1976), Terrebonne LA (1983), Athens GA (1992), Augusta (1996), Kansas City KS (2000), Hartsville TN (2002),
  Louisville (2003), Macon (2014-18), a few small ones in Georgia. Towns that lost their centre to a new village drop: Weston (2000),
  Hallie (2005) and Somers (2017) in Wisconsin. So do places whose hospital or utility leaves the books. Few of these are marked.
- *Early totals:* in 1972 those of cities under 2,500 people leave out most utilities; in 1970-71 and 1973-76 town liquor stores
  (Minnesota, North Carolina, South Dakota) are mostly missing. Before 1982 debt for private users is included.
- *Census changed definitions* in 1979 (bonds already refunded leave the debt), 1988 (highways, debt, miscellaneous revenue), 2005 (many
  codes) and 2022: payments into a city's own pension fund now count as running costs (New York City's administration jumps from $2.3 to
  $12.2bn), and debt for private users is no longer apart.
- *2012, where the sources join:* a small step in places that run schools and in Wisconsin (4% of property tax becomes state aid), which
  turns round in 2013 (state aid -30%, property tax +11%).
- *A state can change its reports in one step,* such as Montana counties' property tax in 1991 or Kentucky counties' police in 2007.
  Comparing places within a state removes steps that all share. These reach only some places: New Hampshire towns' property tax takes in
  school and county taxes in more and more places from 2014 (median per head, in 2022 dollars, $1,000 in 2012 and $2,600 in 2017), and
  small Nebraska places' spending doubles in 2017 (neighbouring states: +3%).
- *Pension bonds look like spending.* A city that borrows to pay off pension debt books it as police and fire costs that year. In
  California 60 cities have done so since 2019 (see `local_finance_ca`).
- *New York interest is doubled* from survey year 2013 (and in 1995-98), which also inflates `exp_total` for its towns and villages.
- *Same name, wider meaning:* property tax includes vehicle tax in Massachusetts (6% above the levy) and head tax in Pennsylvania.
  Schools, hospitals and colleges run by a place are in its totals.
- Census itself says unit data "should not be viewed as an accurate time series for any individual unit".

**Checks.** All records, imputed ones included, add up to the published totals for counties, cities and townships in 2007, 2012 and 2017
on 23 of 24 lines (ratio 1.000; the published water line adds interest) and in 2022 to 0.999-1.000 (township debt issued 0.992). For
2012 both sources give the same revenue and spending, within 1%, for 98% of governments. Survey years do hold the months stated above:
federal revenue sharing, first paid in December 1972, is missing in survey year 1973 from 94% of places that close in September, but
from only 16-21% of those that close in June or December. 1,020 vanished governments could not be linked (`local_finance_unlinked.csv`);
only one has records after 2011.

*Second reader.* Every record was read again from the source files by separate code: no usable amount differs, apart from rounding
before 1977 and one 1999 record that contradicts itself. Totals by state for 2002, and national ones for 1987, 1992 and 1997, match the
published tables within 0.5%.
