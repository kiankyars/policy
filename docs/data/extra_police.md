# Police officers and crimes by agency (`police`)

`data/interim/extra_outcomes/police.parquet`: one row per police agency and year, 252,888 rows, 15,474 governments (12,459 cities, towns and townships, 3,015 counties).
Outside California the years are 1995 to 2003 and 2010 to 2019. In California they are 1985 to 2025, for officers from 1991. An agency that did not report has no row.

**Source.**
- The FBI's yearly book *Crime in the United States* ([ucr.fbi.gov](https://ucr.fbi.gov/crime-in-the-u.s)): its lists of crimes and of police staff, by city and by county. For 1995 to 2003 these are PDF
  files of the printed book, and from 2001 also spreadsheets for small places. From 2010 all are spreadsheets. The FBI says its information "may be distributed or copied" ([notice](https://www.fbi.gov/legalnotices)).
- California's Department of Justice ([OpenJustice](https://openjustice.doj.ca.gov/data)): crimes by agency, the same by month, and police staff. In the public domain ([terms](https://oag.ca.gov/conditions)).

Rebuild with `python -m closecalls.extra.police fetch|build`. Beside the module: `police_files.csv` with all addresses, and `police_names.csv` with the 755 decisions made by hand and their reasons.

**The FBI's bulk files were not used.** The plan names them: one file of police staff (1960 to 2025) and yearly files of the monthly crime reports (1985 to 2025). They are on cde.ucr.cjis.gov, and that site turns programs
away. So we took the printed tables, which are open. The editions of 2004 to 2009 are on www2.fbi.gov, which is closed to programs too. **So six years are missing outside California.**

| Column | Meaning |
|---|---|
| `gov_id`, `state`, `year` | the government that the agency works for, and the calendar year |
| `agency` | `police` (city, town or township), `county` (the sheriff), `county police`, or a name where one place had two forces one after the other (Louisville, Savannah, Princeton, Augusta) |
| `name` | the agency's name as printed |
| `population` | the FBI's number of residents. Only for places, never for sheriffs. In California only for years with an FBI table |
| `residents` | the Census Bureau's number for the whole government, from the study's population table |
| `officers`, `civilians` | full-time staff on 31 October. Officers are sworn officers. In California they include those in jails, as in the FBI's table |
| `officers_reported` | True if there is a number of officers |
| `violent` | murder, rape, robbery and aggravated assault in the calendar year |
| `property` | burglary, theft and car theft (no arson) |
| `months_reported` | months with crime reports. Always 12 for the FBI's tables, because they print only full years. Blank without crime figures |
| `origin` | `fbi_table`, `ca_doj` (California's file, which goes first where both have an agency), or `ca_doj+fbi_table` (crimes from the first, officers from the second, 21 rows) |

**Which votes it can serve.** A comparison needs two of the three years before the vote and two of the three after it.

| | Outside California | California |
|---|---|---|
| Officers | votes of 1997 to 2001 (9,983 to 10,917 agencies a year) and 2012 to 2017 (9,305 to 10,643) | 1993 to 2023 (381 to 392) |
| Property crimes | 1997 to 2001 (2,309 to 2,900) and 2012 to 2017 (8,206 to 10,627) | 1987 to 2023 (449 to 512) |
| Years 6 to 4 before the vote as well (the check) | 2000, 2001, 2015, 2016 and 2017 | 1996 to 2023 for officers, 1990 to 2023 for crimes |

The check alone, without the years after the vote, is also possible for votes of 2002 to 2005 and 2018 to 2021. So it may rest on other votes than the main number.
In Ohio 289 to 472 forces have their officers for votes of 1997 to 2001, but only 128 to 220 for votes of 2012 to 2017.

**Coverage.** Rows a year, on average.

| | 1985-90 | 1991-94 | 1995-2000 | 2001-03 | 2004-09 | 2010-19 | 2020-25 |
|---|---|---|---|---|---|---|---|
| Officers, outside California | | | 11,192 | 12,041 | 0 | 11,275 | 0 |
| Crimes, outside California | | | 2,944 | 9,195 | 0 | 11,100 | 0 |
| Officers, California | 0 | 397 | 392 | 391 | 390 | 385 | 386 |
| Crimes, California | 467 | 488 | 500 | 508 | 511 | 513 | 510 |

- *The set of places changes in 2001.* Until 2000 the FBI printed crimes only for cities of 10,000 and more people, for suburban counties, and for rural counties of 25,000 and more. From 2001 the small ones are there too.
- *Places with officers on file* hold 87% of the residents of all cities in 2012, places with crimes 89%. For counties it is 81% and 80%.
- *Thin years for crimes* (under 60% of the state's usual number of agencies). 1995: PA. 1996: FL, MT, VT. 1997: NH, PA, VT. 1998: AL, WI. 1999: AL, ME, SC, WV. 2000: SC, VA, WV. 2001: AR, KS, KY, MO, MT, NM, PA, SC, SD.
  2002: AR, KY. 2003: AR, KY, ND, NM. 2017: NE, SD. 2018: IA (none), MS, NC. 2019: AL (one agency), GA, IN, MO, MS, PA, WV. Illinois has seven cities at most until 2003.
- *Thin years for officers.* 1995: NH, TN. 1996: SD, TN. 1997: MT, SD, TN. 1998: MT, SD. 1999: MT. 2001: MO. 2011: NV. 2012 on: MS. 2013 on: IL, IN and OH in nearly all years, and in some AL, KY, LA, NM and TX.
  None at all: WV 2014, AK 2015.

**Which agencies.** City, town and township police, sheriffs, and county police. A sheriff belongs to the county. A name is linked where the study's list of governments leaves no doubt. The rest was decided by hand, with the FBI's number of
people as a guide where names repeat (Pennsylvania has many a Washington Township). Left out are state police, campus, park, port, transit, tribal and private police, prosecutors, and 154 joint or regional
forces that several places share, half of them in Pennsylvania. Nothing in the FBI's tables is left without a decision: 3,151 of 392,438 rows are left out by hand, beside the state police.
California's staff file has two agencies whose codes are not in the state's own list. They are left out. One, with 58 officers in 2020, is most likely Menifee's police in its first year.

*Different from the task.* It says that a city without police of its own is not in the table. 97 of California's 469 cities have crimes here but never officers, nearly all because the sheriff or a neighbor's police works for them under contract.
352 places elsewhere also have crimes but never officers, and for them we cannot tell why. We kept both, with officers blank and `officers_reported` False, because the crimes are the city's own.

**Missing is not zero.** How we tell:
- The FBI prints no line for an agency that did not report. In none of its 223,390 staff rows is the number of all employees zero. In three the officers are zero and there are civilians. They stay as printed
  (Clio, Michigan, 1995; Santa Fe Springs, California, 1996; Carmichaels, Pennsylvania, 1998).
- California writes zero where an agency had closed or merged, or where nothing was sent in, as its notes say. Its 26 zeros for officers are blank here.
- A year without a single property crime is possible in a village, but not where ten or more a year are usual. By chance that would happen less than once in 20,000 years. It is in the tables in 5% of the years of agencies with 10 to 12 a year, and in 0.05% above 100.
  So we made a zero blank where the agency's usual year (the middle of its years above zero) has ten or more. This took out 536 zeros for property and 240 for violent crimes. 2,817 and 14,196 zeros are left, in small places.
- In California a month counts as reported if it has a number that is not under a tenth of that year's middle month (this second test only where the middle month has ten crimes or more).
  Few months can hide a full year: Hercules put all crimes of 2000 into December.
- Violent crimes are blank where a part is missing. The FBI left out rapes that were not counted by its own rules: Illinois and Delaware in the older books, nearly all of Minnesota until 2012, North Carolina in 2017 and 2018.

**2021.** Many agencies moved to a new reporting system then. The table has no FBI numbers after 2019, so nothing outside California is in it for 2020 to 2025, and the change touches only California. There the number of agencies with all twelve
months falls from 509 of 512 in 2020 to 493 of 508 in 2021, 489 of 507 in 2022 and 469 of 507 in 2023. It is 490 of 511 in 2024 and 495 of 512 in 2025. Among those with fewer months are San Jose (10 months in 2023), Santa Ana (5 in 2022) and the sheriff of San Bernardino
with the cities that pay for the sheriff's service (6 in 2023). Even with twelve months a system change can move the numbers: 12 agencies with 100 and more property crimes a year fall by more than half from one year to the next since 2019 (Imperial's sheriff in 2025).

**Checks**
- *National totals 2010 to 2019.* Together with the FBI's lists for campus and other police, the city and county lists give 99.6 to 101.0% of the FBI's national property crimes and 97.8 to 100.7% of its violent crimes. For officers it is 99.8% in 2016.
  In other years it is 101 to 104%, because some state agencies are in two lists.
- *National totals 1995 to 2003.* Property crimes of cities are 99.0 to 101.9% of the FBI's total for cities, violent crimes without rape 99.8 to 102.0% (seven years tested). Officers of cities are 93 to 96% and of counties 69 to 74%, because the FBI counts campus and state police in these groups.
- *The table* holds 99.2 to 100.0% of the officers in the printed city and county lists, and 99.3 to 100.7% of the property crimes.
- *California's files against the FBI's tables.* Officers are equal in 99.8% of 6,247 city-years and 98.8% of 1,076 sheriff-years. Violent crimes are equal in 95.5 to 100% of the cities a year, property crimes in 97.4 to 100%, for sheriffs both in 90 to 100%.
  We set each difference beside the same agency's numbers in the two years before and after. Officers differ 25 times. California's number fits better 9 times, the FBI's 9 times, and 7 are open.
  Crimes differ 106 times, 70 times by 5% or less. In the other 36 the FBI's number fits better 23 times and California's 13 times. Many of these are small numbers, so this is a guide and no proof.
- *Read a second way.* 40 random rows, 63 comparisons: all equal. 3,000 more random rows: all equal, 23 of them looked up by hand. 31 agencies, from Chicago to Meridian Township (Michigan), were set beside the printed page or the raw cells by hand: all equal.
- *Sums.* Officers and civilians add up to the printed number of employees in all but 4 of 223,390 rows, and crimes to their printed totals in all but 7. Those are misprints.
- *Links.* For 12,061 linked cities we compared the FBI's number of people with the Census Bureau's. For 98.3% one is 0.8 to 1.25 times the other. We read all others one by one.
- *Checked once more by someone who did not build the table* (26 December 2026), with programs written before looking at ours. Every row was found again in the printed tables or in California's files, and every number was equal.
  In six rows the book has two forces under each other's name (Montgomery County, Maryland, 1995; Hamilton Township, New Jersey, 2000 and 2001). The table has them the right way round.
  Two workbooks were also read with LibreOffice: 16,860 rows, all equal. The links were tested by name, by kind of place, and against places of the same name. Four rows had the right numbers but the wrong government,
  and are now mended: DeKalb, Illinois, stood under the township in 2018 and 2019, and Broomfield, Colorado, under the county in 2002 and 2003. Nothing else had to change.

**What could mislead**
- *A force that leaves the table has not closed.* Of 1,460 forces that are missing for three years in a row after 2010, 2011 or 2012, 47% come back in the list of officers by 2019, and 70% in that list or in the one of crimes. Many of the others
  are in states where few agencies report (Ohio, Mississippi, Illinois, Indiana), so they too may just be silent. Do not put zero officers where a row is missing. A real end must be looked up (Camden, New Jersey, 2013; San Carlos, California, 2010).
- *Sheriffs' officers are noisy.* It seems that some years count the deputies who work in the jail and others do not. 75 of 772 sheriffs with 60 and more officers change their level by more than double (Cook County, Illinois: 538, then 2,620 in 2000). The usual change in a year is 3% in cities and 5% in counties. One in twenty
  is above 15% and 32%.
- *Single wrong years are left as printed.* 213 times an agency of ten officers or more has nearly double or half of its number for one year only: Flagler Beach, Florida, has 14, 130 and 15 officers in 2010 to 2012, Rio Rancho, New Mexico, 126, 251 and 135 in 2014 to 2016. For crimes there are 108 such
  years in property and 207 in violent crimes. Cap extreme changes or look at them.
- *Small forces.* 40% of the rows have fewer than ten officers. One officer more is then over 10%.
- *A sheriff's crimes are those outside the cities*, not of the whole county. `residents` counts the whole county. So do not divide one by the other.
- *Towns are counted without their villages* where the village has its own police (New York, Ohio, Michigan).
- *Per resident* use `population`. It rests on the 2000 census until 2010 and on the 2010 census from 2011, so it can jump there. Mobile, Alabama, includes people outside the city. For California outside the FBI's years use `residents`.
- *Rape* has a wider meaning from 2013 in the FBI's tables and from 2014 in California. Agencies that still used the old one have no violent total from 2017 on.
- *The day of the count.* Officers are counted on 31 October. A vote in November comes after the count of its year.
- *Merged forces.* When a city and a county join their police, one row ends and another grows: Macon and Bibb County in Georgia (2014), St. Charles County in Missouri (2015), Salt Lake County (2010). Compare such places by hand.
- *Contract cities.* Where the sheriff works for a city, the officers stand under the county and the crimes under the city.
