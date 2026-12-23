# Population (`population`)

`data/interim/outcomes/population.parquet`: residents on 1 July of each year, 1990 to 2025. 1,392,270 rows for 19,482 cities, villages and boroughs, 16,172 towns and
townships and 3,144 counties.

**Source.** One Census Bureau file per decade: [1990s](https://www2.census.gov/programs-surveys/popest/tables/1990-2000/2000-subcounties-evaluation-estimates/),
[2000-2010](https://www2.census.gov/programs-surveys/popest/datasets/2000-2010/intercensal/cities/) and
[2010-2020](https://www2.census.gov/programs-surveys/popest/datasets/2010-2020/intercensal/cities/) (both fitted to the census at each end) and
[2020-2025](https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/). Counties in the 1990s come from a
[series that was fitted](https://www2.census.gov/programs-surveys/popest/tables/1990-2000/intercensal/st-co/). **Rebuild:**
`python -m closecalls.outcomes.permits_population fetch|build|check`.

| Columns | Meaning |
|---|---|
| `population` | the published figure. Use it for levels |
| `population_linked` | the four files joined up: today's borders throughout, and the 1990s corrected to meet the 2000 census. **Use it for change over time.** Not a whole number |
| `seam` | on the 2000, 2010 and 2020 rows: new file divided by old file, for the same census day. 1 means no jump |
| `revised` | False for 1990s figures that were never fitted to the 2000 census |
| `source` | which file; also "whole county", "parts added up", "listed under code ..." where the file has the place under another code, or "its 2000 count replaced" (see below) |

**Coverage.** Nearly everyone: 98.8% of cities in the 1990s, 99.6% in the 2000s, 99.9% since 2020; 99.8-100% of townships; 99.5-100% of counties. 38,495 governments have all
36 years. Missing: Connecticut's planning regions before 2020 (its towns are complete), Broomfield CO and seven areas of Alaska in their early years, townships of Harlan County NE since 2020, and
cities founded since 2000. A city founded in 2003 has figures from 2000, because each file uses the borders of its last year.

**What could mislead**
- *The 1990s.* City and town estimates for 1990-1999 were never corrected after the 2000 census. On census day they are off by more than 5% in 63% of places and by more than 20% in
  15%; the smaller the place, the worse. Boston is 6% too low, Austin 11%. `population_linked` spreads each miss evenly over the decade, so the total change is right but its timing is a
  guess. Counties, and cities that are a whole county, are fine.
- *Wrong 2000 counts.* In 628 places the 2000 census count printed in the 1990s file is wrong or on other borders, often because of a prison: Soledad CA would have shrunk from 30,282 to 25,149
  people in 1990-2000 where it really grew. There `population_linked` uses the next file's count for the same day instead.
- *Seams.* Comparing the year before a vote with five years after crosses 2000, 2010 or 2020 for six vote years in ten. With `population` that adds false jumps: over 5% in 3-4% of places in 2010
  and 2020, and in most places in 2000. Mergers are the largest (Princeton NJ, x2.3 in 2010).
- *Smoothing.* The files fitted to two censuses spread the correction over the whole decade. Growth that came after a vote therefore leaks into the years before it, and an effect looks
  smaller and earlier than it was.
- *These are estimates, and permits go into them.* Between censuses, a county's people are shared among its places by their number of homes, which is updated with building
  permits. Permits and population are not two independent results, and a change in people per home shows up only at the next census.
- *False growth since 2020.* Where a place sends in no permits, the permit survey makes them up, and here they seem to become people. Duck Hill MS goes from 656 to 1,414 and Newport town VT from
  1,581 to 2,583 in 2020-25, while nearly all their homes were made up. In 112 such places (silent in 3 or more of the years 2020-24, 5 or more made-up homes per 100 residents) the median growth is
  17%, against 0.1% for all. Leave out years after 2020 where `permits` has `months_reported` = 0 that often. 2020-2025 is revised every year, and will be fitted again after the 2030 census.
- *Borders.* Each file uses the borders of its last year, `permits` those of the day. Land annexed in 1995 counts here from 1990, and its permits only from 1995.
- *Overlap.* A county includes its cities, and a township includes the villages inside it. Never add them. County rows here cover the whole county; in `permits` they mostly do not.
- *Merged governments.* Twelve cities merged with their county (Nashville, Louisville, Macon, Athens and others) have the county's figures in every year.

**School districts are left out.** The only yearly source ([SAIPE](https://www.census.gov/programs-surveys/saipe.html)) divides each county's estimate by shares fixed at the last census. A district of 5,000
or more people grows within 0.1% of its county's typical district in about 9 cases of 10, so the file cannot show what happened to one district.

**Checks.** County figures add up to the published total of every state and year from 2000 to 2025, to the person (Connecticut checked through its towns; Alaska before 2010 left out, as one area is
missing), and to the published national total in every year of the 1990s. A second reader compared every figure with the files (only the cases named in `source` differ), worked out
`population_linked` again with other code for 1.19 million rows (no difference) and traced 24 random rows by eye (none wrong).

**Terms.** US government data, free to use.
