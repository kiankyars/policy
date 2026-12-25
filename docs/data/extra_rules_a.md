# Places that chose a rule, part one: cannabis shops, small casinos, the four-day school week

These lists say which places chose a rule and which did not. The study sets the two groups side by side. The lists were made without a look at home values, test scores or anything else that came afterwards.

Each file has one row for every place of the state. `adopted` is 1 or 0. `date` is the day from which the choice counts. `date_kind` says what day that is: the place's own, a deadline that was the same for the whole state, or the start of a school year. `ended` is the year in which a place gave its choice up. `detail` says what was allowed or refused and holds our notes. `gov_id` is empty where we could not say for certain which place a name means.

`src/closecalls/extra/rules_lists_a.py` downloads and builds all three files. Two small tables stand beside it. `rules_lists_a_names.csv` has the 34 names that we settled by hand, each with the reason. `rules_lists_a_ny_changes.csv` has twelve places in New York that changed their mind.

## Cannabis shops allowed or refused: New Jersey, New York, Michigan

**What.** Adults may buy cannabis in these three states, but a city, town or village could keep the shops out. `adopted` = 1 means that shops are allowed, 0 that the place refused them.

**Where.** `data/extra/rules/cannabis_shops.csv.gz` for New Jersey and New York, from three lists. Michigan's part is not shared (see Terms).
- New Jersey: [the state's table](https://www.nj.gov/cannabis/government-relations/) of the places that let in any of six classes of cannabis business. Class 5 is the shop. A place that is not in the table lets in none. The last day to refuse was 21 August 2021 ([law](https://law.justia.com/codes/new-jersey/title-24/section-24-6i-45/)).
- New York: [the state's list](https://cannabis.ny.gov/2026-local-opt-out-data) of the places that refused shops, places to consume cannabis, or both, made on 17 September 2026. The last day to refuse was 31 December 2021 ([law](https://www.nysenate.gov/legislation/laws/CAN/131)). We also used [the list before it](https://cannabis.ny.gov/ocm-local-opt-out-data), of 18 August 2026.
- Michigan: [a table](https://datawrapper.dwcdn.net/4gAw1/1/dataset.csv) that the Detroit TV station WDIV (ClickOnDetroit) made on 12 December 2023. It names the state's cannabis agency as its source. The state has taken its own list off the web. Here the common date is 1 November 2019, when the state began to take applications for licenses ([law](https://www.legislature.mi.gov/Laws/MCL?objectName=MCL-333-27956)).

**Result.**

| State | Rows | Shops allowed | Refused | With an id | Allowed, but date empty |
|---|---|---|---|---|---|
| New Jersey | 564 | 176 | 388 | 564 | 29 |
| New York | 1,526 | 817 | 709 | 1,524 | 2 |
| Michigan | 1,772 | 401 | 1,371 | 1,766 | 0 |

Of New Jersey's 388, 57 let in other cannabis businesses but no shops. Of New York's 817, 129 refuse only places to consume cannabis.

**Checks.**
- Totals. New Jersey: [a guide for customers](https://etsc.store/education/new-jersey-towns-that-allow-dispensaries) counted the state's table in October 2026. It has our two numbers, 176 places with shops and 331 with nothing. New York: [City & State](https://www.cityandstateny.com/policy/2026/12/ocm-eyes-more-staff-advocates-push-revisit-opt-out-window/417930/) wrote in December 2026 that 709 places refuse. Our file has the same number. Michigan: the table has 1,371 names, the state counted 1,370 at the end of 2023.
- In each state we drew 40 rows by lot and read them again in the raw file in a second way. All were right. In New York we did the same for every name on both lists.
- Then we picked names that are easy to get wrong. New Jersey: 31 names that several places share or that were changed, about 60 places. All were right. New York: ten names that two towns share, and 34 others. We found one mistake and repaired it: the Town of Green Island had no row. Michigan: 39 names, all as described below.
- New Jersey's table against [the state's own list of licensed businesses](https://www.nj.gov/cannabis/businesses/permitted/index.shtml). That list has shops in 128 towns whose name is clear. By the table 110 of them allow shops and 18 do not (see below).
- New York's twelve changes of mind come from the press. The state's list agrees with all twelve. It also agrees on Amenia, where the voters stopped the change.

**What is missing.**
- New Jersey: nothing.
- New York: two names have no id, the towns of Mount Kisco and Scarsdale. Each is one government with the village of the same name, and the village has its row. The State Comptroller counts 1,528 cities, towns and villages, the census list has 1,524.
- Michigan: six names have no id. "Blissfield", "Woodland" and "Iron" may each mean two places. One name is cut off ("Charter Township"). "Spring Lake" stands in the list once too often, and "Hart" in the wrong county. Seven places have no row, because one of these names may mean them: the village and the township of Blissfield, the village and the township of Woodland, the city and the township of Iron River, and Champion Township.

**What to watch.**
- The date is the common deadline, not the day on which a place made up its mind. All three lists show how things stood on the day they were made. A place that had changed its mind before that day looks as if it had always been so.
- New Jersey: a place that refused may open up at any time. [A trade paper](https://mjbizdaily.com/more-than-70-of-new-jersey-towns-ban-adult-use-marijuana-retail/) counted at the deadline: about 400 places banned everything, 98 allowed shops by law, 41 allowed only other businesses. That leaves about 25 that had done nothing, and there shops are open too. The state's first list, of 14 May 2024, has 156 places with shops, and today's has 176. So perhaps 25 of the 147 places with a date opened up after the deadline. Nothing says which.
- New Jersey: 29 places allow shops today but did not on the first list. They have changed since or were missed then. Their date is empty.
- New Jersey: nine places were open to everything on the first list and have left it since: Edgewater, Englewood Cliffs, Fairview, Ocean Gate, Oradell, Ramsey, Surf City, Tavistock and Union in Hunterdon County. Surf City had banned everything in May 2021, so the first list was probably wrong. The nine count as refused, with a note.
- New Jersey: 18 towns count as refused, but the state's list of licensed businesses has a shop there: Branchburg, Cape May, Cranbury, Hackettstown, Hammonton, Jamesburg, Little Falls, Millville, Mount Ephraim, Phillipsburg, Pleasantville, Princeton, Rahway, South Brunswick, South River, Wenonah, West Deptford and Winslow. For some this is only the postal address. For others the table is out of date. Rahway's council, for one, has given out a license for a shop. We kept what the table says and put a note in `detail` (search for "licences"). It is safer to leave these 18 out of a comparison.
- New York: a place may take its refusal back at any time, but it may not refuse later. The state does not publish who did so. City & State writes of nearly two dozen places. We know 16. Four show up between the two lists of 2026: Caroline, Stony Creek, Van Etten and the town of Geneseo. Twelve come from the press: Lake Placid, Guilderland, the village of Chatham, Gorham, Cairo, North Elba, Wilmington and Jay in 2022, Harrietstown and Niagara in 2024, the City of Watertown in 2025, and North East. All 16 count as places that allow shops, from their own date. For Niagara and North East the day is unknown and the date is empty. About eight more places probably stand in the file with the common date, which is too early for them.
- New York: a town's refusal holds only outside its villages.
- Michigan: a place need not tell the state what it decided. By its own report 138 places had told it that they let cannabis businesses in. The other 263 are only not on the list. Some of them may have refused without saying so, and some may let in other businesses but no shops.
- Michigan: 1,411 places were on the state's list on 22 November 2019, by a report of [Michigan Public](https://www.michiganpublic.org/post/4-out-5-michigan-communities-opt-out-recreational-marijuana-retail-market). At the end of 2023 there were 1,370. So at least 41 places opened up later, and their date in our file is too early.
- Michigan: the list calls every township a township, except one. So where a city and a township share a name and the list has the bare name, we took it for the city. This decided 16 names: Au Gres, DeWitt, Escanaba, Gladwin, Hancock, Hart, Manistique, Marlette, Norway, Novi, Pinconning, Saline, Saugatuck, Standish, West Branch and Zeeland. The townships of these names count as places that allow shops.

**Terms.** New Jersey: the state's legal pages turn programs away, so we could not read them. The table's own note says that it is for information only. The first list comes from [a copy on a news site](https://headynj.com/politics/crc-releases-list-of-pro-cannabis-new-jersey-towns/). We took only that one page. The site's terms page turns programs away. New York: the site's disclaimer says nothing about copying or programs. Michigan: the table is offered for download by its maker, but no license is printed. The station's terms page turns programs away, and we opened none of its stories. What we take from the press, among it the twelve changes in New York, was read in the extracts of a search engine, not on the papers' own pages. Nothing that we could read forbids sharing the lists of New Jersey and New York. Michigan's part stays with us, because we could not read the station's terms.

## Small casinos refused: Pennsylvania

**What.** In the autumn of 2017 Pennsylvania made room for a few small casinos. The law calls them category 4. A city, borough or township could refuse to have one. Its resolution had to reach the state's Gaming Control Board by 31 December 2017 ([law](https://law.justia.com/codes/pennsylvania/2022/title-4/chapter-13/section-1305-1/)). `adopted` = 1 means that the place refused, 0 that it did not.

**Where.** `data/extra/rules/casino_refused.csv.gz`, from two lists of the board: [the places that refused](https://pgcb.beta.pa.gov/files/legislation/cat4_opt-out_municipality.pdf), with the day of each resolution, as of 19 March 2018, and [the places that took it back](https://pgcb.beta.pa.gov/files/legislation/CAT4_reverse_opt-out.pdf), as of 22 August 2019.

**Result.** 2,559 rows: 1,018 places refused, 1,541 did not. All rows but one have an id. 1,015 places carry the day of their own resolution, between 1 November and 29 December 2017.

Five places took their refusal back: Coraopolis (7 February 2018), Springettsbury (8 February 2018), Bloomsburg (12 March 2018), Hellam (3 May 2018) and Sandy (19 August 2019). The first three were off the main list by then, so the day of their refusal is unknown. They carry the common deadline.

Five small casinos were opened:

| Casino | Place | County | Opened | Had the place refused? |
|---|---|---|---|---|
| Live! Casino Pittsburgh | Hempfield Township | Westmoreland | 16 November 2020 | no |
| Hollywood Casino York | Springettsbury Township | York | 12 August 2021 | yes, taken back on 8 February 2018 |
| Hollywood Casino Morgantown | Caernarvon Township | Berks | 22 December 2021 | no |
| Parx Casino Shippensburg | Shippensburg Township | Cumberland | 26 January 2023 | no |
| Happy Valley Casino | College Township | Centre | April 2026 | no |

The places and days come from the board's [Diversity Report 2024-2025](https://gamingcontrolboard.pa.gov/sites/default/files/2025-09/Diversity%20Report%20Content%202025%20FINAL.pdf), its [annual report 2024-2025](https://gamingcontrolboard.pa.gov/sites/default/files/2025-09/PGCB%20Annual%20Report%202024-2025%20FINAL.pdf) and its [release of 17 June 2026](https://gamingcontrolboard.pa.gov/sites/default/files/2026-06/061726_May%20Revenue.pdf). The Diversity Report puts the first casino in the City of Greensburg. The annual report has Hempfield Township. Greensburg is only the postal address.

**Checks.**
- The board publishes the main list twice, sorted by name and [sorted by county](https://pgcb.beta.pa.gov/files/legislation/cat4_opt-out_county.pdf). Both have the same 1,015 rows.
- 40 rows drawn by lot and read again in the other edition: all right. All 98 rows of two pages compared by eye with the picture of the page: all right.
- Names that are easy to get wrong: 20 of the 110 pairs of a borough or city and a township that share a name and a county, and 33 others (one name in several counties, misprints, places in two counties). All were right.

**What is missing.** East Keating Township refused, but the census list of governments does not have it, so it has no id. Places that have joined another place since 2017 have no row. Wheatland, a part of Hermitage since January 2024, is one. Counts of the state's municipalities run from 2,560 to 2,562, the census list has 2,558.

**What to watch.**
- 0 means only that a place did not refuse. It does not mean that it wanted a casino.
- The last list of places that took it back is of August 2019. If others followed, we do not know them.
- Hardly any place that did not refuse ever got a casino. Four of the 1,541 did.

**Terms.** Both lists lie in a folder that the site opens to programs. We found no terms in the files. The board's web pages turn programs away, so we could not look for terms there. Only its PDF files were used.

## School four days a week: Missouri

**What.** In Missouri a school board may choose a school week of four days ([law](https://law.justia.com/codes/missouri/2013/title-xi/chapter-171/section-171.029), in force since 2009). `adopted` = 1 means that a district reported a four-day week to the state for at least one school year since 2010-11. `date` is 1 July before the first of these years.

**Where.** `data/extra/rules/four_day_week.csv.gz`. The state's education department keeps the record, but its own pages turn programs away. The [Four-Day School Week Resource Center](https://fourdayweek.us/missouri) of Missouri State University publishes [the record](https://fourdayweek.us/assets/missouri-dese-district-history.csv) as the department supplied it on 14 December 2026. It runs to the school year 2026-27.

**Result.** 523 rows: 208 districts with a four-day week in some year, 315 without. All have an id, because the record and the federal list of school districts use the same state code.

| First school year | 2010 to 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|
| Districts | 36 | 28 | 45 | 17 | 27 | 22 | 12 | 8 | 13 |

Eight districts stopped. `ended` has the year in which their last four-day school year ended: Stet 2012, Lexington 2014, Gilman City 2021, Union Star 2022, Lutie 2023, Breckenridge 2025, Centerville 2025 and Sunrise 2026. Stet was merged into another district. Sunrise's voters have allowed a return for 2027-28.

**Checks.**
- The number of districts in each of the 17 school years equals the center's own count, from 1 in 2010-11 to 200 in 2026-27.
- [An older edition](https://docs.google.com/spreadsheets/d/1vpfMlSW9Rk2tu9JyuBP-TAplEfHvPETK) of the record ends with 2025-26 and has 195 districts. All their years are the same in both.
- 40 rows drawn by lot and 26 unusual ones (gaps, districts that stopped or closed, doubtful first years) read again in the raw lines: all right.
- Each of the 208 codes fits one district of the federal list, and the names agree.
- The center also keeps its own record of first years. 182 agree. Six differ: Forsyth (2018 here, 2020 there), Mansfield (2022, 2023), Madison (2023, 2022), Manes (2023, 2021), Sparta (2024, 2023) and Mountain View-Birch Tree (2026, 2023). For 20 districts it has no year. We kept the state's year and put the other one in `detail`.

**What is missing.** No district. Charter schools are left out. The record names none with a four-day week.

**What to watch.**
- Districts report this themselves. The center warns that some called their calendar "hybrid" and did not report it, although most weeks had four days. So a first year can be too late, and a few of the 315 may have had such a week.
- Nine districts have a gap of one or two years: Stoutland, Middle Grove and Newburg in 2024-25, Grundy County R-V and Sunrise in 2022-23 and 2023-24, Cooter, La Monte, Phelps County R-III and Higbee in 2022-23. A gap may be a year without a report. It is only noted in `detail`.
- Five districts of the file have closed since 2010-11: Wellston, Revere, Stet, Luray and Gorin. `detail` has the last school year in which the federal list names them.
- From 2026-27 on, districts in counties with a charter and in cities of more than 30,000 people need the consent of their voters for a four-day week (section 171.028 of the state's laws).

**Terms.** The center's site has no page with terms. Its footer reads "© 2026 Four-Day School Week Resource Center, Missouri State University". The record itself is the state's. From the center's own Google table we asked only for codes, names and first years, not for the columns with contact data. The center's page also has a part on test results. We did not read it.
