# Road deaths (`road_deaths`)

`data/interim/outcomes/road_deaths.parquet`: one row per government and calendar year, 1982-2024, 1,051,449 rows, 38,774
governments. A covered place with no fatal crash has zeros. A place and year that cannot be counted has no row.

**Source.** [FARS](https://static.nhtsa.gov/nhtsa/downloads/FARS/), the federal census of crashes in which someone died within 30
days, and NHTSA's imputed alcohol files ([manual](https://nber.org/fars/ftp.nhtsa.dot.gov/FARS/FARS-DOC/USERGUIDE-2010.pdf));
[2020 Census boundaries](https://www2.census.gov/geo/tiger/TIGER2020/);
[GSA city codes](https://www.gsa.gov/reference/geographic-locator-codes). US government work, free to use. Rebuild with
`python -m closecalls.outcomes.crashes fetch|build|check`.

| Columns | Meaning |
|---|---|
| `fatal_crashes`, `deaths` | crashes and people killed inside the area, on every road, interstates included |
| `alcohol_related_deaths` | expected deaths in crashes where anyone involved had been drinking (mean of NHTSA's ten imputations) |
| `alcohol_impaired_deaths` | the same where a driver was at 0.08 or more |
| `alcohol_imputed_share` | share of deaths where the alcohol result was filled in, not measured (at least) |
| `deaths_on_local_roads` | on roads without an interstate, US or state highway sign: mostly county roads and city streets |
| `deaths_on_locally_owned_roads`, `deaths_owner_unknown` | by who owns the road, 2015 on. The first is blank where a state gives no owner for over a fifth of its deaths: always in Texas, to 2017 in Michigan, some years in CA, FL, ID and NC |
| `method` | how the row was counted, see below |
| `located_share` | share of the state's crashes that year with usable coordinates (0 before 2001); for counties, with a county code |

**Coverage.** Share of governments with a row, and in brackets of their residents.

| | 1982 | 1990 | 2000 | 2001 | 2003 | 2005 | 2008 on |
|---|---|---|---|---|---|---|---|
| counties | 99% | 99% | 99% | 100% | 100% | 100% | 100% |
| cities and villages | 16% (67%) | 15% (66%) | 16% (68%) | 77% (89%) | 91% (95%) | 97% (99%) | 99.9% |
| towns and townships | 5% (15%) | 6% (17%) | 10% (25%) | 78% (86%) | 91% (85%) | 100% | 100% |

Before 2001 the towns are almost only those of New England, New Jersey and, from 1997, New York. Alaska's boroughs start in 1993,
Connecticut's planning regions in 2001. 32 governments that are not on the 2020 map have no row. The master list holds only
governments that exist in 2026: 485 cities and townships of 2000, half with under 150 people, have since gone and are missing.

**How.** Counties use the county code on each crash. From 2001 a city or town gets the crashes whose coordinates fall inside its
2020 limits. Before 2001, and where under 80% of a state's crashes have coordinates (14 states in 2001, 7 in 2002, 5 or fewer in
2003-07), there is only a city code. It is used where later crashes that carry both show that code and map agree at least 80% both
ways: for places of that kind and size in that state (`city code`), or for that place alone (`city code, own record`). A place is
left out if its own later crashes fail the test, or show that the code stands for a neighbour, such as the township of the same name.
A place's rows start the year after its code was first seen, looking back to 1975 (one code in seven first appears after 1982).

**Checks.** A recount of 220 random rows from the raw files found no error. US deaths equal NHTSA's totals in all nine years tested, and
state sums equal [its table](https://crashstats.nhtsa.dot.gov/Api/Public/ViewPublication/813743.pdf) for 2014 and 2022 but for five
deaths without a county. The 37 [largest cities](https://crashstats.nhtsa.dot.gov/Api/Public/ViewPublication/813458.pdf) had 4,802
deaths in 2021 here and 4,738 there, but NHTSA goes by the police city code, so single cities differ: Houston is 25% higher here, Las
Vegas 68% higher, Albuquerque 30% lower. 99.96% of crashes placed by city code lie in that government's county.

**What could mislead**
- *Few deaths.* 80% of city rows since 2001 are zero. Pool years, or use counties.
- *The method changes in 2001.* Places on city codes before then gain 3% on their state by 2005-09, where a loss of 5% is normal over
  such a gap. Texas gains 8%, Colorado and Arkansas about 20%; New Jersey and Illinois lose 7%. Compare within a state.
- *Alcohol results are often filled in* (27% of deaths in 2010, 50% in 2024), partly from
  [what the police wrote](https://nces.ed.gov/FCSM/pdf/2003FCSM_Subramanian.pdf). When a state's police turn from "not drinking" to
  "unknown", its alcohol deaths rise while test results hardly change: from 34% to 43% of deaths in South Carolina in 2022, from 22% to
  29% in New York in 2002-04. `check` lists 20 jumps, not all for this reason. Compare places in the same state and year.
- *North Carolina's cities under 50,000 are too high in 2014-17*: 24% of the state's crashes, against 16% before and 14% after. Police
  city codes show no such rise.
- *`own record` rows were picked because they had crashes later.* Leave them out of before-and-after comparisons.
- *False early zeros.* About 60 places on city codes have empty runs that chance does not explain. Some were not cities yet (Elk Grove,
  California, until 2000).
- *Boundaries are those of 2020*, also for years before land was annexed or a city founded.
- *Border roads.* In Ohio, Texas and Wisconsin one city crash in eight is within 50 metres of the limit.
- *Undercounts.* In 6% of city and town rows since 2001, 5-20% of the state's crashes could not be placed (`located_share`).
- *Road signs.* A state's local-road share jumps by over 20 points in DC (1983), SC (1988, 2012), UT (1990), NV (1991) and AK (1996,
  2023); `check` lists nine smaller breaks. "Secondary route", new in 2023, counts as a state highway in MT, PA and SC, as before.
- *Deaths count where the crash was*, not where people lived. Villages inside townships both have rows: do not add them.
- *2024 is a first release.* For 2021-23 the final files had up to 0.7% more deaths and moved a state's alcohol share by up to 6.5 points.
