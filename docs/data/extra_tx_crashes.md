# Texas: road crashes by city, 2003 to 2025

**What.** For each Texas city and year: all road crashes, those in which someone was killed or hurt, and those with a driver who had been drinking. The Texas Department of Transportation prints the numbers. They count the reports that police send to the state. Police report a crash if someone was hurt or killed, or if one person's property lost $1,000 or more. This limit is the same in all years.

**Where.** `src/closecalls/extra/tx_crashes.py` makes `data/interim/extra_outcomes/tx_crashes.parquet`. Beside it: `tx_crashes_files.csv`, the 108 files with their addresses; `tx_crashes_names.csv`, the names linked or left out by hand, and why; `tx_crashes_digicert.pem`, a public certificate that the state's older server forgets to send. The check of certificates stays on.

**Files.** Two tables a year: "Crashes and Injuries: Cities and Towns" and "DUI (Alcohol) Crashes and Injuries: Cities and Towns". For the checks also the same tables by county and, from 2010, the table by police agency.

| Column | Meaning |
|---|---|
| `gov_id`, `year` | the city, and the calendar year of the crash |
| `city` | the name as printed. Two names with a "+" between them were added up |
| `injury_crashes` | 2003 to 2009: Fatal + Serious Injury + Other Injury Crashes. From 2010: Fatal + Suspected Serious + Non-Incapacitating (from 2012 "Suspected Minor") + Possible Injury Crashes |
| `all_crashes` | Total Crashes. This also has crashes without injury, and those where the police did not say (3 to 5 in 100) |
| `killed` | Fatalities: people who died within 30 days |
| `drinking_crashes` | Total Crashes of the second table: a driver had any alcohol in the blood, or the officer wrote that a driver had been drinking. Drugs alone do not count |
| `drinking_injury_crashes` | the same sum as `injury_crashes`, from the second table |
| `population` | residents on 1 July, from the study's population table |
| `printed` | False: the city is not printed in that year, and we put zeros |
| `too_low` | True: far fewer crashes than in the years around, mostly because the city's police sent in few reports |

**Result.** 27,298 rows for 1,213 of the study's 1,226 Texas cities. 1,744 rows are zeros for years that are not printed. 897 rows are marked too low. 511 city-years are left out.

| Year | Rows | All crashes | With injury | With a drinking driver | Cities' share of all crashes in the state |
|---|---|---|---|---|---|
| 2003 | 1,158 | 365,744 | 153,860 | 19,057 | 80.0% |
| 2005 | 1,152 | 368,587 | 149,017 | 18,022 | 79.9% |
| 2006 | 1,176 | 346,997 | 140,562 | 17,648 | 79.6% |
| 2009 | 1,192 | 342,593 | 126,544 | 18,795 | 80.2% |
| 2010 | 1,189 | 307,149 | 114,353 | 17,347 | 78.4% |
| 2014 | 1,186 | 370,394 | 128,221 | 17,278 | 77.6% |
| 2015 | 1,196 | 412,286 | 135,456 | 18,016 | 78.9% |
| 2019 | 1,194 | 444,492 | 142,335 | 18,040 | 79.1% |
| 2020 | 1,193 | 368,332 | 114,398 | 16,565 | 77.5% |
| 2021 | 1,195 | 430,419 | 133,084 | 18,870 | 77.9% |
| 2025 | 1,207 | 409,993 | 131,227 | 16,098 | 76.1% |

**Checks.**
- 60 city-years drawn at random, ten of them zeros, were read again with another program, cell by cell. All 300 numbers agree. So do 36 rows typed from pictures of three pages.
- Later all 25,554 printed rows were read once more by a third program, which goes by the place of each number on the page. All five numbers agree in every row. 60 rows, 20 of them marked too low, were compared with pictures of the printed lines. The marks and the zeros were worked out again from the words of this card. The marks are the same in every row.
- In all 46 tables the places add up to the printed total. From 2010 on the table by police agency adds up to the state's total too. Cities and towns hold 76 to 81% of the state's crashes, 78 to 81% of those with an injury and 68 to 74% of those with a drinking driver.
- The ten largest jumps in cities of 5,000 or more are read rightly, but none looks like a real change in crashes: Pleasanton 2008, 2009 and 2010, Los Fresnos 2015, Mercedes 2008, 2012 and 2016, San Juan 2005, Round Rock 2013, Haltom City 2005. In the low year the police had sent in few reports or none. From 2010 on the table by agency shows it: the police of Round Rock sent 27 reports in 2012 and 1,003 in 2013. For earlier years it is our reading of the pattern. In Los Fresnos the new way of placing crashes (see 2015) played a part too. The low year is marked in all ten.
- 1,070 to 1,126 cities a year are printed and linked. No printed city of 5,000 or more is without a link. The rows hold 99.3% (2003) to 100.0% (2014 on) of the crashes that the tables give to places.
- In marked years since 2010 the city's own police sent in less than half of their usual reports in 91 of 100 cases, in other years in 19 of 100.

**What is missing.**
- *A city that is not printed.* The state prints only places with at least one report, and never a zero.
  - Second table: it means no crash with a drinking driver. About as many cities are missing as chance gives. Where three to four such crashes a year are usual, 60 of 1,152 years are missing, and chance gives 40.
  - First table: it means no crash only in small places. Where one to two crashes a year are usual, 447 of 1,548 years are missing since 2006, and chance gives 391. Where seven or more are usual, 55 of 15,782 are missing, and chance gives one at most. Then the reports are missing: in 107 of 112 left-out years that we could test, the city's own police sent in none at all. In ordinary years that is so in 6 of 100.
  - So an empty year gets zeros only if chance could explain it (odds of 1 in 100 or more, given the five years on each side). If not, there is no row. 146 of the 511 left-out years are in 2003 to 2005, when an older list of places was in use. Eight of the 511 are in cities of 5,000 or more: Childress 2019 and 2020, Crystal City 2006, 2010, 2013 and 2014, San Elizario 2014, Sansom Park 2018.
  - About 60 of the zeros are more than chance gives, so they are probably missing reports too (Nocona 2025).
- *Cities without any row.* Bloomington, Corral City, Dennis, Double Horn, Harwood, Lakeview, Los Ybanez, Mustang, Road Runner, South Frydek, Starbase, Stockton Bend, Sun Valley. All are small.
- *Doubtful names.* The tables of 2003 to 2005 do not say which Reno, Oak Ridge or Lakeside they mean. St. Paul and Pinehurst can also be another place, and so can Ivanhoe until 2009. Meadows Place seems to stand under two other names. These cities have no rows in those years.
- *Places that are not cities*, such as The Woodlands, New Caney or Canutillo. The study has no government for them.

**What to watch.**
- *Missing reports are the largest fault of the source.* Mercedes goes from 190 crashes to 7, and later from 209 to 10 to 250. Of the 897 marked years 253 are in cities of 5,000 or more. A marked year has about a third of the city's usual crashes, two fifths of those with an injury, half of those with a drinking driver and two thirds of the deaths. So the share of crashes with a drinking driver goes up when reports are missing. Using that share does not help.
- *Use the mark.* Leave out every vote with a marked or missing year among the years compared, and show the result with those votes beside it. Of all stretches of seven years, 81 in 100 are complete and without a mark, in cities of 5,000 or more 86 in 100.
- *What the mark is.* Less than half of the city's usual crashes, and too few for chance (odds under 1 in 1,000). "Usual" is a high year among the ten years around (the upper quarter), as a number or per resident, whichever is less. The mark cannot tell missing reports from a real fall by more than half.
- *What the mark gets wrong.* If a city's level falls for good, up to three years after it can be marked (Victoria 2014, Grapevine 2022). If it rises for good, the years just before can be (Corinth 2006 to 2008). A silence of many years is not marked: Kennedale and Everman until 2010, Crystal City and Progreso in most years. Nor is a year with a little more than half of the usual number: El Paso 2006, with 6,846 crashes after 12,160.
- *2005 to 2006* (votes of 2003 to 2008). The first three years use an older list of places. In 2006 places under 500 residents gain 33% in all crashes and 52% in those with a drinking driver. Larger places do not.
- *2009 to 2010* (votes of 2007 to 2012). New report form, first map coordinates. In cities all crashes fall by 10%, those with an injury by 10%, those with a drinking driver by 7%. Outside cities all crashes stay the same. The fall in all crashes is alike in cities of every size. With a drinking driver it is 15% in cities of 5,000 to 25,000 and 5% above 100,000. So compare with cities of like size, not with counties or other states. New forms also came in 2015, 2017, 2018 and April 2023. Only 2010 and 2015 show a step.
- *The words for injuries* changed in 2010 too. The old "serious" was split in two, and "other" became "possible". The sum of all crashes with an injury kept its meaning.
- *2014 to 2015* (votes of 2012 to 2017). From 2015 the state seems to place crashes by newer city limits. In cities all crashes rise by 12%, those with an injury by 6%, those with a drinking driver by 4%. Large cities gain more than small ones: 13% above 100,000 residents, 5.5% from 1,000 to 5,000, where crashes with an injury fall by 6%. Single cities move much more: Spring Valley from 215 crashes to 14.
- *2020.* With Covid all crashes in cities fall by 17%, those with an injury by 20%, those with a drinking driver by 8%. In 2021 they rise by 17%, 16% and 14%. The fall is 19% above 100,000 residents, but 9% from 1,000 to 5,000.
- *2024 and 2025 are first editions.* For 2024 the state counted 4,150 deaths at first and 4,159 a year later.
- *Small numbers.* The middle city of 5,000 to 25,000 residents has 7 crashes a year with a drinking driver. The middle city of 1,000 to 5,000 has one. In cities of 5,000 to 100,000 there are about 18 crashes a year per 1,000 residents, 5 to 6 with an injury and 0.8 with a drinking driver.
- *Residents.* `population` jumps by more than 5% in 94 cities in 2010 and in 44 in 2020, only because the Census Bureau starts a new file. For crashes per resident over time take `population_linked` from `data/interim/outcomes/population.parquet`.
- *Where a crash counts.* Where it happened, highways through the city included, not where the driver lives.

**Terms.** The site's terms (the page "Disclaimer") and its privacy page were read before the download. They do not forbid reading by a program or further use. Neither of the state's two servers has a robots file. The footer says "Copyright 2026, Texas Department of Transportation". The state's query tool and its files of single crashes were not used: the first asks for consent to a disclaimer, the second for an account.
