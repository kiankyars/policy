# Housing permits (`permits`)

`data/interim/outcomes/permits.parquet`: one row per government and calendar year, 1980 to 2025. 870,339 rows for 15,023 cities, villages and
boroughs, 5,937 towns and townships and 2,013 counties. It counts new privately owned homes *authorised* by a permit, not homes started or finished.

**Source.** The Census Bureau's [Building Permits Survey](https://www.census.gov/construction/bps/): [yearly files by place](https://www2.census.gov/econ/bps/Place/),
[method](https://www.census.gov/construction/bps/methodology.html). Answering is voluntary. **Rebuild:** `python -m closecalls.outcomes.permits_population fetch|build|check`.

| Columns | Meaning |
|---|---|
| `units_total` = `units_1` + `units_2to4` + `units_5plus` | homes, by size of building, including the survey's estimates for months without a report |
| `imputed_units` | how many of them are estimates |
| `months_reported` | 0 to 12. With 0 the whole row is an estimate, even when it says zero (eight rows are exceptions). In 2019, 2021 and 2022 only 0 or 12, bar three rows |
| `value_dollars` | value of construction, in dollars of the year; a regional average where dollars were missing, as on 9-15% of reported rows since 2020 |
| `zero_years` | on rows with no homes: how many years in a row that lasted |
| `covers` | the land a county row covers; offices that count only small, or only large, buildings |
| `offices`, `link` | offices added up; how the office was matched to a government |

**Linking.** Federal place codes exist from 2007. They were carried back to 1992 by office number and, because the numbers changed that year, to 1980 by
name within the county. 99.7% of homes have a government. `permits_offices.parquet` lists every survey row with its match, or the reason for none.

**Counties and cities.** A county has a row only for its own office: the land outside its cities, often with small towns it serves (64,157 of 76,230 county rows), or a county-wide office (11,908).
A city served by the county has no row: Charlotte, Memphis and Colorado Springs since the 1980s. Never add a city to its county or township.

**Coverage.** In 2025, 66% of cities (home to 94% of city residents), 32% of townships (56%) and 58% of counties; in 1980, 58%, 22% and 41%. A quarter of places under 500 people have a row,
87% of those over 10,000. No townships in IL, IN, KS, NE and SD, few in MO, MN, ND and OH; few cities in AK, NM, NC, VA, DE and KY (21-33%). Offices join and leave in waves:
1,430 governments start in 1991, 322 end in 2014.

**What could mislead**
- *Estimates are often wrong.* A silent office gets last year's figure times the growth of its region: Duck Hill MS reported 38 homes in 1987 and has been given 27 to 141 in nearly every year
  since. Such rows are 11% of the 1980s and 18% of the 2020s. Of places with permits for 5 or more homes per 100 residents in 2010-19, those that reported had 19% more people in
  the 2020 census, those silent for 8 years or more 2%. **Drop rows with `months_reported` = 0 before comparing before with after.**
- *What is counted changes.* 679 governments counted only some sizes of building for years: Ohio 1990-2004 (468), Montana 1988-2012 (139), Wisconsin 1990-2013 (72). Gallatin County MT goes from
  69 homes in 2003 to 1,010 in 2004 because it began to count houses. Never compare across a change in `covers`.
- *Takeovers.* When a county takes over a city's permits, the city shows zeros, then disappears, and the county's row grows without a mark (Rome GA 1986, Shelbyville KY 1992). Distrust `zero_years` of
  3 or more in places over 10,000 people (3,090 rows, 409 places). It happens the other way round too (Valdosta GA 2016: 67 homes to 424).
- *Zeros* drop out of logs: 20-25% of city and town rows before 2008, 32-38% since 2009. Some stand for missing even with 12 months reported: Sherman TX has 395, 0 and 1,425 in 2020-22.
- *Repairs counted as homes.* 340 reported rows have at least three times the place's usual number of houses (15 or more) at under a quarter of the state's usual price (West New York NJ 2020-24).
  Some are real booms with bad dollars, so they were left in. Try results without them.
- *Wrong place.* Some forms went to a town of the same name, or an office sent in another's numbers. 670 rows (51,864 homes) were taken out, on the evidence of ZIP codes (known from 1999), repeated
  figures, or more homes than the place could hold; Newark OH 1993-2012 was all of Licking County. More will remain. Where the owner cannot be told, a figure still stands twice (Barton and
  Waverly NY 1982). Palm Tree NY and its village Kiryas Joel both report the same land from 2023.
- *Borders move.* Annexed land brings its permits along (Bainbridge Island WA 1991). Places that merged under a new code have no row before the merger; mergers that kept the name are not
  marked (St. Marys PA 1994, North Branch MN 1994, Forest Lake MN 2001, Wyoming MN 2008, Hermitage PA 2024).
- *Single years.* 1,314 reported rows have 50 or more homes and ten times the years on both sides, mostly one apartment block. Resorts permit more homes than they gain residents.

**Checks.** The survey's rows add up to within 0.7% of the published national total, but 2.5-3% over in 1991-93, when the files already list offices that joined the count in 1994. State totals are
within 1% in 95% of cases; Alabama 2003 is 10% over. A second reader rebuilt every row from the raw files with other code (no difference), traced 119 random rows by eye (none wrong) and matched the
published 2024 and 2025 figures of 36 places.

**Terms.** US government data, free to use. From February 2027 place data will come only in a new file layout.
