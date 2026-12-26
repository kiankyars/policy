# Places that chose a rule, part two: smoke-free bars, parking, room for more homes, public internet networks

These lists name places that did something. Each is kept by a group that is in favor of it. None of them names all the places that did not do it. The study sets places on a list beside similar places that are not on it. The lists were made without a look at home values, jobs, building permits or anything else that came afterwards.

`adopted` is 1 where the place has the rule. It is 0 where the place is on the list for less, or for something else. `date` is the day of the rule. `date_kind` says whether that is the place's own day or whether only the year is known. In that case the date is 1 July. A place that has the rule since an unknown day has `adopted` = 1 and an empty date. `ended` is the year in which the rule was given up. `detail` says in a few words what was adopted. `gov_id` is empty where we could not say for certain which government a name means, and `linked_by` says how we knew it or why we did not.

`src/closecalls/extra/rules_lists_b.py` downloads and builds all files. All sources were downloaded on 25 December 2026. Five small tables stand beside the module and hold what was settled by hand, with the reason: `rules_lists_b_names.csv` (65 names), `_parking.csv` (32 reforms), `_zoning.csv` (58 reforms), `_networks.csv` (64 networks) and `_sold.csv` (17 places that had a public network).

Names are linked by what the list itself prints: the word for the kind of place, the county, the point on the map, the number of residents. In 13 states a city and a township often share a name. There the lists write "Township" or "Town of" when they mean one, so a bare name is the city, village or borough.

Places with a date, by year of adoption:

| Years | Smoke-free | Parking, first dated reform | No parking required anywhere | More homes, first reform | Public network |
|---|---|---|---|---|---|
| before 1990 | 0 | 22 | 0 | 0 | 3 |
| 1990 to 1994 | 4 | 2 | 0 | 0 | 6 |
| 1995 to 1999 | 34 | 9 | 0 | 0 | 41 |
| 2000 to 2004 | 127 | 11 | 0 | 0 | 42 |
| 2005 to 2009 | 411 | 19 | 1 | 3 | 34 |
| 2010 to 2014 | 397 | 21 | 0 | 2 | 57 |
| 2015 to 2019 | 365 | 47 | 11 | 22 | 71 |
| 2020 to 2024 | 84 | 299 | 75 | 55 | 68 |
| 2025 and 2026 | 6 | 117 | 35 | 7 | 7 |
| All | 1,428 | 547 | 122 | 89 | 329 |

## Smoke-free bars and restaurants

**What.** Local laws against smoking in offices, restaurants and bars that have no exceptions for small places or separate rooms. `adopted` = 1 means that both restaurants and bars are covered. The date is the day from which both were.

**Where.** `data/extra/rules/smoke_free.csv.gz`, from two lists of the American Nonsmokers' Rights Foundation as of 1 July 2026. [One](https://no-smoke.org/wp-content/uploads/pdf/100ordlisttabs.pdf) is sorted by state and says what each law covers. [The other](https://no-smoke.org/wp-content/uploads/pdf/EffectivePopulationList.pdf) is sorted by year and has the days. It also has the states' own laws. Their days are in `smoke_free_states.csv`.

**Result.** 1,711 laws, one row each: 1,502 of cities, towns and villages and 209 of counties. All are linked. 1,434 cover restaurants and bars, and 1,428 of these have a date. The other 277 cover only offices (152), restaurants and offices (75), restaurants (43) or bars (7, two of them with offices). 35 states and Washington, D.C. have a law of their own for restaurants, 30 states and Washington for restaurants and bars. Nine more states have a law for restaurants with exceptions: Alabama, Alaska, Arkansas, Georgia, Missouri, Oklahoma, Pennsylvania, Tennessee and Virginia. Their days are left empty.

**Checks.**
- All numbers that the foundation prints fit: 1,711 laws in 43 states and Washington, 1,457 for offices, 1,552 for restaurants, 1,426 for bars, 1,303 for offices and restaurants, 1,419 for restaurants and bars, 1,228 for all three. The last number counts 15 places where the law knows no bars. We count them too.
- The two lists name the same laws but for one: Fridley, Minnesota, has no day.
- 40 rows drawn by lot and 23 that are easy to get wrong were read on the printed pages. All were right.
- The days of all states were read on the page and compared with a third list of the foundation. All agree. A table of the states without days leaves the cell for restaurants in Indiana blank. We took this for a slip, because two lists have the day.

**What is missing.**
- Laws that were given up before July 2026, and laws with exceptions. Nothing says how many there are.
- Six laws have no full date: Alamosa (Colorado), Fridley (Minnesota), Oak Lawn and Sesser (Illinois), Howards Grove and Two Rivers (Wisconsin).
- The foundation says that it has not read every law.

**What to watch.**
- 142 county laws also hold inside the cities of the county (`whole_county` = 1), and 100 of them cover restaurants and bars. Those cities are not on the list themselves, but they are not places without the rule. In states without a law of their own this concerns about 350 cities, towns and townships: 135 in West Virginia, about 100 in Indiana, 93 in Kentucky (81 of them around Louisville) and 20 elsewhere. Some of these laws leave out a few cities, which are named in `name`. A county law without the mark holds only outside the cities.
- 716 of the 1,428 laws came after the law of the state or less than three years before it. The other 712 (634 of them of cities, towns and villages) can tell something about a local law.
- 47 laws follow an earlier one that was taken back, weakened or put off (`earlier_law` = 1). The days are those of the present law.
- The date is the day on which the law began to hold, not the day of the vote. In 70 places bars followed later than restaurants.

**Terms.** The lists say: "May be reprinted with appropriate credit to the American Nonsmokers' Rights Foundation." Copyright 1998 to 2026, American Nonsmokers' Rights Foundation, all rights reserved. The foundation licenses its larger data on request. We took only the printed lists.

## Parking

**What.** Cities tell builders how many parking spaces a new building needs. The list has places that removed this rule (`reform` = removed) or cut the number (cut), for some areas and uses or for all. `full` = 1 means that no parking is required any more in the whole place and for all uses.

**Where.** `data/extra/rules/parking.csv.gz`, from [the file](https://parkingreform.org/mandates-map/data/mandates-map-data.zip) behind the map of the Parking Reform Network, made on 21 December 2026.

**Result.** 7,036 rows for 6,123 places. A place has one row for each reform.

| | Rows | Places | Rows with a date |
|---|---|---|---|
| Rule removed, somewhere or everywhere | 3,835 | 3,772 | 383 |
| of these: removed everywhere and for all uses | 310 | 309 | 123 |
| Number cut | 2,710 | 2,649 | 248 |
| Only a ceiling on parking (`adopted` = 0) | 490 | 490 | 0 |
| Only a proposal: Greenfield, Massachusetts (`adopted` = 0) | 1 | 1 | 0 |

6,112 places are linked. Nine are states. Two names stay open: Harrison (New York) is a town and a village on the same ground, and Liberty (Pennsylvania) may be either of two boroughs. Eleven reforms were given up, two of them only in part (Miami and Mount Airy). For ten of them `ended` has the year. For Crown Point (Indiana) the year is not known. 82 proposals and three places in the territories (Saipan, San Juan, U.S. Virgin Islands) were left out.

**Checks.**
- The network gives the same data a second time as plain tables. We compared every row with them: place, day, area, uses, conditions. The only differences are 17 of our corrections by hand and the three places in the territories.
- 40 rows drawn by lot and 22 places that are easy to get wrong were read beside the network's own description. All were right but for one thing. Yukon (Oklahoma) gave its reform up in 2017, and we had missed that. It is in now.
- The network marks 126 places as having no parking rule left. 125 of them have `full` = 1. The last one, Washington County in Oregon, ended the rule only near the cities. Another 184 places have `full` = 1 without the network's mark. For 181 of them the list says that no parking is required, but not that it ever was. Two never had the rule (Ward in Arkansas and Muir in Michigan). In Central Falls the rules came back.
- All 126 full removals that had a day were read a second time beside the network's texts and sources. For 34 of them these do not name the month. We looked up 23 of these in city codes and in the news. The other 11 are well-known reforms, such as those of Buffalo, San Francisco and Minneapolis, and we kept their days. Seven days were wrong. Four are put right: Dover (New Hampshire, 17 November 2015, not January 2020), Hudson (New York, 18 June 2019), Gastonia (North Carolina, 18 May 2021) and Portsmouth (Ohio, 12 December 2022). Three places have no day any more. For Gilman (Wisconsin) and Chattahoochee Hills (Georgia) nobody says since when they go without the rule. For Emeryville (California) the day in the list was one on which the city only talked about it, and we found the true one only on a site whose terms keep programs out. For three we found nothing that backs the day: Thompson (Connecticut), Jackson (Tennessee) and Northfield (Minnesota).
- The zoning tracker below has the day of 18 of the same removals. Ten days are the same, five differ by one to eleven days. Three differ by five months to a year: South Bend, Canandaigua and Gainesville. For South Bend and Gainesville the day in this list is right by reports of the time. For Canandaigua we kept the day of this list.
- For each link we compared the point on the map and the residents. 32 places lie far from their point and 22 have other numbers of residents. In no case both.

**What is missing.**
- The date of 5,914 of the 6,545 reforms. These places stay in with an empty date, so that nobody takes them for places without the rule.
- 187 of the 310 full rows have no date. Most are small places that may never have had such a rule. Half have fewer than 1,200 residents, and at least 53 have no zoning at all.

**What to watch.**
- Who is missing. The map names 85% of the cities above 100,000 residents, 61 to 66% of those from 10,000 to 100,000, 26% of those from 1,000 to 2,500 and 7% of the smaller ones. Nobody says why a place is missing. So a city that is not on the list is not a sure example of one that kept the rule.
- States push. The list has rows for nine states with a law of their own on parking (`kind` = state). Oregon told 61 cities in 2022 to drop such rules near public transport, and more later. 25 of the 122 places with a dated full removal are in Oregon.
- 88 dated cuts only let chargers for electric cars count as parking spaces. 86 of them are in New Jersey, where a law of 2021 asked this of every town, as far as we know. `detail` says "only for chargers of electric cars". For 85 of the 547 places in the table above this is the first dated reform. They say little about a choice of the town.
- Four places had a smaller reform with a date before the full one: Champaign, Granite Quarry, Port Townsend and Toledo. 122 places have both a reform with a date and one without, so the dated one may not be the first.
- Most days are those of a vote: seven in ten fall on a Monday or a Tuesday. The days of smaller reforms may be wrong. Without the chargers there are 420 of them with a date, and for 243 neither the text nor the source names the month or the year. It may be the day of the last change of the code, so the reform may be older.
- For 17 rows only the year is known. Four of them are printed with 1 January, which we took for a year only. For seven rows only the month is known, and we took the 15th.
- In four places the table says the whole place and all uses, but the text names exceptions. So `full` is 0 for Albemarle and Chapel Hill (North Carolina), Kingston (New York) and Windham (Maine).
- Central Falls (Rhode Island) had no parking rules from October 2022 to December 2025.
- A place with `adopted` = 0 limits how much parking may be built. That is another rule, but not a sign that it kept the first one.

**Terms.** The network offers the file to everyone on its map page. A note in the file asks for this credit: Parking Reform Network, https://parkingreform.org/resources/mandates-map/, downloaded on 25 December 2026. Neither the page nor the file names a license. An earlier check of this source noted that the network's code has the MIT license, which allows sharing. We did not see that ourselves.

## Room for more homes

**What.** Changes of zoning, the rules on what may be built where. `adopted` = 1 means that a rule was approved that allows more homes: a second, smaller home on a lot, several homes where only single houses were allowed, more homes near public transport, or something similar.

**Where.** `data/extra/rules/zoning_reform.csv.gz`, from [the Zoning Reform Tracker](https://belonging.berkeley.edu/zoning-reform-tracker) of the Othering and Belonging Institute in Berkeley, table of 1 October 2026, page of 16 November 2026.

**Result.** 179 reforms in 116 places, all linked. `answer` says how each stands:

| `answer` | Rows | |
|---|---|---|
| yes | 125 | in 89 places, all with a date |
| a plan | 11 | a general plan was approved, not yet a rule |
| another reform | 30 | approved, but about parking alone (23), the form of buildings (5), cheaper homes (1) or the steps for a change (1) |
| refused | 7 | |
| not decided | 6 | |

Two ended in 2023. Austin's rule on homes in business areas was declared invalid, and Gainesville took back its rule on small apartment houses. `effective` has the day on which the rule began, where the text gives it (six rows).

**Checks.**
- All numbers that the institute gives fit: 179 reforms, 116 places, 165 approved, 90 with second homes on a lot, 124 made by ordinance, and the numbers for five states and ten counties.
- 40 rows drawn by lot and the 54 settled by hand at first were read against the full text. All agree.
- Later all 179 rows were read a second time, and the days of the 125 rules were compared with the sources and ordinance numbers that the tracker names. Four days were wrong and are put right: Ashland (June 2018, not June 2021), Seattle (2 November 2009, not August 2010; the ordinance that the tracker names is about hens and greenhouses), Bellingham (7 May 2018, not 15 March) and Raleigh (6 July 2021, not 6 June).

**What is missing.** The tracker is a collection, not a count of all reforms. It has no place that did nothing.

**What to watch.**
- The institute's day is the one on which a reform was registered as approved. That can be the day of the vote or a later one. In five rows the text gives an earlier day of approval, or the only one, and we took it: Austin (1 December 2022), San Antonio, Grand Rapids (2024), Albuquerque (2026) and Pittsburgh. The table still calls Pittsburgh's reform undecided, but its text says that it was approved on 27 October 2026.
- In a few cases the day is the one on which the rule began: Washington (6 September 2016), Durham, Charlottesville, Salt Lake City (2024) and Tacoma (2025).
- Many rules widen an older one. The tracker's own words say so for at least 20 of the 89 places. St. Paul, for example, has its first row in 2022, but allowed second homes in a part of the city in 2016 and everywhere in 2018. So the first row is not always the first step.
- States acted too. California let every owner of a house add a small second home from 2017. Oregon made cities of 10,000 or more allow two homes on a lot by 30 June 2021, and more by 30 June 2022 in cities above 25,000 and around Portland. Washington has asked cities above 20,000 since 1993 for rules that allow second homes. In these three states a city that is not on the list may well have a like rule. 18 of the 60 places with a first rule until 2022 are there.
- Plans count as 0. Where a rule followed, it often has a row of its own, as in Minneapolis, Charlotte, Charlottesville and Oakland.
- Only `answer` = refused or not decided is a no. A place with a plan or another reform should not serve as an example of one that did nothing.
- Some rules cover the whole place, others a small part of it. Spokane's (2022) was for one year at first. Tucson's (2021) ends in late 2026 unless it is extended.

**Terms.** The institute writes: "We fully support and consent that the data in our tracker be used for research". It allows free sharing and asks to be cited: Ipso Cantong, Stephen Menendian, and Samir Gambhir, "Zoning Reform Tracker" (Berkeley, CA: Othering & Belonging Institute, 2023), Database Last Updated: November 16, 2026, https://belonging.berkeley.edu/zoning-reform-tracker.

## Public internet networks

**What.** Communities with a public network for fast internet. `adopted` = 1 means that the network belongs to the place itself, or to several places that set it up together. The date is 1 July of the year in which the network connected its first resident.

**Where.** `data/interim/extra/rules/public_broadband.csv.gz`, not shared (see Terms). From the file behind [the map](https://communitynetworks.org/content/community-network-map) of the Institute for Local Self-Reliance, last updated on 27 November 2026.

**Result.** 955 rows. 849 are communities on the map, eight are owners that the map does not name, 81 are networks of tribes, and 17 are places that had a network which is not on the map. Seven Canadian communities were left out.

| `owner` | Rows | `adopted` | With a year |
|---|---|---|---|
| own | 352 | 1 | 283 |
| shared with other places | 46 | 1 | 46 |
| joined later | 10 | 1 | 0 |
| other | 547 | 0 | |

Of the 547, 530 are served by the network of another place or body (224), a utility district (74), a union of towns (71), a non-profit (51), a cooperative (29) or belong to a tribe (81). 784 rows are linked. The map gives no state for the tribes. 87 communities have no government of their own. Three names stay open: "Clearview" in Utah (probably Clearfield, which has its own row), "Lancaster" in Virginia (the network is probably that of Lancaster, Pennsylvania) and "Springfield" in Ohio.

**Checks.**
- The institute speaks of 400 municipal networks, more than 700 communities and more than 200 that are fully covered. With Canada the file has 404, 705 and 217.
- 40 rows drawn by lot and 30 that are easy to get wrong were read in the raw file. We found two mistakes. `detail` had a wrong name for every tribe, so we took these names out. And Port of Skagit County (Washington) was called a county. Then we drew 40 new rows. All were right.
- The file prints a census code for the place. 472 codes are the same as ours. 296 are damaged or empty. 44 are others: most mean the village inside a New England town, the rest are slips.
- For each link we compared the point on the map and the residents. 19 places lie far from their point and 41 have other numbers of residents. In no case both.

**What is missing.** 79 of the 408 rows with `adopted` = 1 have no year. For 60 the file has none, for nine it prints only "########", and ten cities joined Utah's network UTOPIA after its first years, we do not know when. The map says nothing about networks that were sold or closed. We know of 17 such places from news reports and the like, among them Provo (Utah), Alameda (California), Opelika (Alabama) and Bristol (Virginia). They are on the list with `adopted` = 0, so that nobody takes them for places without a network. There must be more.

**What to watch.**
- The map shows who is served, not who owns. We settled 64 networks one by one: by the name, by the network's own page, by a report of Utah's auditor, or because only one place on it has an electric company of its own. For 16 networks we found no page that says it and went by what we know. `detail` then says "as far as we know". This concerns 16 rows with `adopted` = 1.
- A network of one place counts as its own if the map calls it municipal. The one in Bozeman (Montana) may belong to a non-profit.
- For 124 of the 408 the map names no service to homes (`serves_homes` = 0). They link public buildings, serve businesses or lease lines to companies. 91 of them have a year all the same.
- The year is that of the whole network. A part of the town, or a partner, may have waited longer.
- The year is that of the first home connected, not that of the decision. At least 17 hill towns in Massachusetts voted the money in 2015 to 2019 and have a year from 2018 to 2021 here. So a part of what the decision did, if it did anything, lies before our date.
- The year may also be that of the founding. In all 331 rows that have both years, "first resident connected" and "established" are the same. For old cable companies it is the start of cable television, as in Williamstown (1984) and Glasgow (1988) in Kentucky.
- The map has only networks that are there today. So a comparison speaks about networks that lasted, not about all that were built.

**Terms.** The institute's page of terms turned our program away, so we could not read it. We saw no license on its other pages. So the list is not shared. The server asks for 20 seconds between requests. One request gave the whole file. We made it before we tried the page of terms.

## Homes sold or rented below the market price: not collected

**What.** The plan was to use the list of the Grounded Solutions Network: local programs that make builders offer some new homes below the market price.

**Where.** A map layer at services7.arcgis.com.

**Result.** No list. The host answers "forbidden" when a program asks for its rules, and our way of downloading takes that as a no. The network's own page of terms turned us away too.

**Checks.** None.

**What is missing.** Everything.

**What to watch.** The module still asks for the layer and reports the refusal. If the answer changes, a reader has to be written.

**Terms.** Not read.
