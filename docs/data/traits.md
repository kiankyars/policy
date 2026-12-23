# Traits of places (`traits`)

`data/interim/outcomes/traits.parquet`: one row per government and vintage, 194,849 rows, 52,620 governments. A vintage is the
last year of the survey: 2000 is the April 2000 census, 2010 is the 2006-10 American Community Survey, 2016 is 2012-16, 2023 is
2019-23. As a "before" measure, use the latest vintage that ends before the vote.

**Source.** US Census Bureau bulk files: [2000 Summary File 3](https://www2.census.gov/census_2000/datasets/Summary_File_3/),
[five-year surveys](https://www2.census.gov/programs-surveys/acs/summary_file/),
[2026 Gazetteer](https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2026_Gazetteer/). US government work, free to use.
Rebuild with `python -m closecalls.outcomes.baseline fetch|build|check`.

| Columns | Meaning |
|---|---|
| `population`, `housing_units` | full counts in 2000, survey estimates after |
| `median_household_income`, `median_home_value`, `median_rent`, `median_year_built` | dollars of the vintage year (income in 2000: 1999 dollars); value is the owner's estimate, rent includes utilities |
| `<median>_moe` | 90% margin of error; none exists for 2000 |
| `<median>_coded` | `top` or `bottom` where the Census gives only a limit, such as "$2,000,000 or more" |
| `share_owner_occupied`, `vacancy_rate` | of occupied homes; of all homes |
| `share_bachelors`; `share_65plus`, `share_under18`, `share_white_nonhispanic` | of people 25 and over; of everyone |
| `share_commute_by_car`, `share_work_from_home` | of all workers 16 and over, including those at home |
| `land_area_sqmi`, `latitude`, `longitude` | 2026 boundaries, the same in every vintage; blank for closed school districts |
| `census_area`, `census_code` | the census area the figures come from; `unincorporated place` means the city was chartered later |

**Coverage.** Share of governments with a row. School districts count if operating that year; the 2000 file has none.

| | 2000 | 2010 | 2016 | 2023 |
|---|---|---|---|---|
| counties | 99.5% | 99.7% | 99.7% | 100% |
| cities and villages | 99.1% | 99.7% | 99.8% | 99.97% |
| towns and townships | 99.9% | 99.9% | 99.9% | 99.98% |
| school districts | - | 96.1% | 94.1% | 97.4% |

Connecticut's county rows start in 2023, when planning regions replaced its counties. A city chartered after a vintage has a row only
if the Census already listed a settlement under its code (125 rows, `census_area` says so; limits may differ). Most missing school
districts are offices or special schools without a territory of their own, such as New York City's 32 sub-districts. In the 2016
vintage the Census mapped Vermont by supervisory union, so 280 town districts there have no row. Medians are blank where too few
homes answered: rent in 7% of rows in 2000 and 19% in 2023, income in 0.1% and 5%.

Apart from school districts, the master list holds only governments that exist in 2026. The 485 cities and townships of 2000 that have
since merged or dissolved (1.3%, half with under 150 people) are missing.

**How.** Joined on Census codes. About 140 retired or changed codes go through lists in the code. Every match was also compared by
name. Eleven city governments that fill a county take the county's figures.

**Checks.** All 1,508 figures in 88 random rows equal the Census's [own tables](https://data.census.gov). County populations add to the
published US total in every vintage, apart from Connecticut, four Alaskan areas since split
and two Virginia cities since dissolved. For 24 large cities, 2000 rent equals the
[published figure](https://www.nyc.gov/assets/planning/download/pdf/planning-level/nyc-population/census2000/sf3top25.pdf) in all
and income in 23; Indianapolis differs because its row leaves out the small cities inside it. Shares for Massachusetts towns in 2000
are typically within 0.4 points of the full count. Home values and Zillow's index correlate at 0.94-0.97 in cities over 5,000.

**What could mislead**
- *Small places are noisy.* In 2023 the typical margin of error on income is 34% of the figure below 500 people, 19% at
  1,000-2,500 and 4% above 50,000. A change between vintages in a small town is mostly sampling error.
- *Vintages span five years.* The 2016 one mixes years before and after a vote in 2014. For votes in 2001-10 only 2000 is clean,
  and school districts have no 2000 row.
- *Boundaries are those of the time.* A township shrinks when a city splits off: Delaware Township, Ohio, went from 26,149 people to
  2,216. Between one vintage and the next, 140 cities and townships of 1,000 or more tripled or fell to a third.
- *Merged governments.* Nashville, Louisville and Athens are the whole merged area; Indianapolis and Augusta leave out the small
  cities inside; Baton Rouge, Lafayette and Houma are the old city only.
- *Overlap.* Many villages lie inside townships, and both have rows. Do not add them up.
- *Commuting by car* falls in 2023 because of work from home.
- *A population of 0* in a survey vintage (589 rows, nearly all tiny townships) usually means that the survey reached nobody: 568 of
  those rows are for places with residents in our master list. Do not take logs or shares of it.
- *Race.* The Census [changed its question](https://www.census.gov/programs-surveys/acs/technical-documentation/user-notes/2021-03.html)
  in 2020, so part of the fall in `share_white_nonhispanic` by 2023 may be a change of definition.
