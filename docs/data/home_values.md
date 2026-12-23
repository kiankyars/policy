# Home values by government

Three panels in `data/interim/outcomes/`, one row per `gov_id` and period. Measure changes with `log_index`: 0.05 is about 5%.

| File | What it is | Governments | Period |
|---|---|---|---|
| `zhvi_city` | Zillow's index for a city or New England town; `zhvi` in dollars of the day | 16,062 | monthly, 2000-03 to 2026-11 |
| `zhvi_area` | Zillow's ZIP index averaged up to every kind of government | 49,861 | same |
| `hpi_area` | federal (FHFA) census-tract index averaged up the same way | 42,455 | yearly, 1975 to 2025 |

**Sources.** Zillow Home Value Index, middle tier, smoothed and seasonally adjusted ([files](https://www.zillow.com/research/data/), release of 16 December 2026). FHFA [annual tract index](https://www.fhfa.gov/data/hpi/datasets) ([method](https://www.fhfa.gov/research/papers/wp1601)). Census [LODES8](https://lehd.ces.census.gov/data/lodes/LODES8/) blocks and resident job-holders, 2019 (Alaska 2016).

**Method.** Zillow cities were matched by name and county. Where governments share a name, the row went to the one that holds most of the other's people or is five times its size; failing that, to the only one Zillow's population rank and ZIP areas fit. Of 24,213 rows, 16,062 matched, 1,392 were ambiguous and left out, 5,949 are not governments, and 810 are townships outside New England (129 in New Jersey, such as Edison: use `zhvi_area`). The averaged panels weight ZIPs and tracts by the job-holders living there and chain the average change, so an area that starts or stops moves nothing.

**Coverage.** Percent of municipalities / townships / counties / school districts at least half covered (`coverage`). Leave out rows under 0.5: thin Zillow averages agree far less with FHFA.

| | 2000 | 2010 | 2020 | 2025 |
|---|---|---|---|---|
| Zillow city (municipalities) | 29 | 47 | 65 | 74 |
| Zillow ZIPs | 38 / 30 / 33 / 45 | 62 / 55 / 64 / 69 | 82 / 83 / 94 / 88 | 91 / 90 / 97 / 92 |
| FHFA tracts | 52 / 50 / 48 / 56 | 74 / 77 / 73 / 75 | 75 / 78 / 74 / 76 | 58 / 61 / 57 / 62 |

Matched cities hold 97% of municipal residents. In 18 states, including New York and Pennsylvania, half the municipalities have no Zillow city value until 2016 or later (`home_values_by_state.csv`).

**What could mislead**

- **Spring 2012 is an unmarked seam in both Zillow panels.** FHFA confirms none of the local change Zillow shows from January to June 2012 (slope 0.02; 0.20 to 0.58 in every other year). It shifts a typical place by about 2%, up or down. With a three-year horizon it touches votes from February 2009 to August 2012, and the prior trend of votes up to August 2015: repeat results without them.
- **The area is often wider than the government.** Zillow draws many cities by mailing address: `area_ratio`, people in its area over people in the city, is above 2 for 43% of matches outside New England. In New England 9% are below 0.8 (Falmouth MA), as Zillow lists villages apart. `own_share` is how much of an averaged index comes from the government's own homes (ZIP medians: counties 0.94, school districts 0.83, municipalities 0.45, townships 0.21). At 0.2, a 10% effect shows up as 2%.
- **Breaks in Zillow's data.** About 6% of cities and ZIPs go blank for months and return at a level FHFA does not confirm. `log_index` puts the state's median change there and `run` goes up by one. Changes in `zhvi` dollars keep the false jumps, so never use them.
- **Zillow reacts late.** Each value blends about five months. Of 12 dated disasters, none moved it early; nine moved it clearly, three to five months on. A base three months before a vote is safe; the first half-year after shows little.
- **FHFA pools a whole year's sales** (use the year before the vote as the base), thins out after 2021 and is noisy in small places. Net of state averages, its three-year changes correlate with Zillow's at 0.27 under 1,000 people, 0.84 over 25,000. `bridged` is the share filled in across a tract's blank years.
- **School districts closed before 2020 are missing** (4,460 of 4,514). That matters if lost votes lead to mergers.
- Weights use 2019 residents and 2020 borders. Zillow rewrites its history monthly.

**Outside check** (not in the module). Three-year changes for counties correlate at 0.99 with the county indexes Zillow and FHFA publish, 0.96 net of the state.

**Terms.** Zillow: [free for public use with clear attribution](https://www.zillowgroup.com/developers/api/public-data/real-estate-metrics/). FHFA, Census: public.
