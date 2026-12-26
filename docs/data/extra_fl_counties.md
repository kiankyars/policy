# Florida: local questions from the counties' own results pages, 2006 to 2026

**What.** Questions that counties, cities, school districts and special districts put to their voters: taxes, bonds, charters, land and a few on alcohol. The counts are those of the county supervisors of elections.

**Where.** `src/closecalls/extra/fl_counties.py`. `fl_counties_files.csv` beside it lists the 967 elections that were read. `fl_counties_votes.csv` gives, for 433 questions, whose vote it is, what it was about, and new or renewal, all entered by hand. The list is `data/extra/votes/fl_counties.csv.gz`.

**Files.** 939 elections come from enr.electionsfl.org, where most counties publish their results on one page per election. 28 elections of Martin County come from Clarity.

**Threshold.** More than half of the votes for bonds, school taxes, county sales taxes, hotel taxes and children's services councils (Florida Statutes 100.281, 1011.73, 212.055, 125.0104, 125.901). The law of 2026 still says so. A tie fails. The three fifths that Florida asks for are for the state constitution only. A city or county charter may ask for more than half for its own changes. Brevard County has asked for 60% since 2022, which changes no result here. The other charters were not checked. This touches only the kind "governance": 121 of these 690 votes got between 50% and 60%.

**Result.** 1,166 votes, 1,158 kept, from 57 of the 67 counties. 343 are taxes and bonds, 320 of them linked to a government. 48 of these are within five points of the line, 18 within two. 19% of the taxes and bonds lost.

**Checks.**
- A second program read all 939 pages of the first site again. The day, the yes and no votes and which side is yes are the same for every vote.
- 51 rows, 30 of them within five points, were read again on another page of the same site, which prints the votes of every precinct. For 44 rows this page could be read, and the precincts add up exactly to the list every time. The other seven pages are too large to be shown whole, or gone.
- A second reader drew 25 taxes and bonds at random and took all ten within one point. Place, kind, day, counts and new or renewal were right in all 35. Of 15 other votes two were wrong: a city with nearly the same name, and an annexation. Both kinds of error were then looked for in the whole list and mended.
- Every tax and bond vote within five points was looked up by itself in the state's history of sales taxes, in TaxWatch's reports or in the news.
- The state's lists have the 82 sales taxes of counties and school districts in this list that passed, with the same rate. They agree. The 25 that lost are not in them.
- At least 70% of all voters of the day answered each question of a county or school district. So none of them was held in only a part of it.
- TaxWatch's list of local tax and bond votes of 2010 to 2020 has 161 votes that these pages have too. No winner differs. For 147 the counts are equal, for eight they differ by a few votes, for six TaxWatch is wrong (see `extra_fl_taxwatch.md`).
- LandVote has 26 of the same votes. No winner differs, and 25 counts are equal. For Brevard 2022 its number of yes votes is another one than the county's. The share that the county prints fits the county's own count.
- The state's precinct files agree for five votes of Palm Beach and Indian River (2014 and 2016) and differ by a few votes for four of Lake Worth, Delray Beach, South Bay and Polk.
- Defeats are not missing within an election: a page lists every contest with both counts.

**What is missing.**
- Elections. Nobody publishes a list of the pages. Of the 67 counties the list has 5 for November 2010, 6 for 2012, 43 for 2014, 54 for 2016, 53 for 2018, 57 for 2020, 55 for 2022, 62 for 2024 and 38 for 2026. Whether a page was found does not depend on the result of a vote. Osceola, Pinellas and Seminole do not use the site at all. Many county sites forbid automated reading or refused, and were left alone.
- 784 questions whose title does not say what was asked ("Question 3", or only the number of an ordinance), and 483 whose title does not say whose vote it was. Most of the latter are judges listed by name only. None of the 784 is known to be a tax or a bond, but some may be.
- 71 votes of districts of a few streets, 33 votes that were not binding, 14 on annexing land (the people on the land vote, not only the city), three in which only a part of the voters had a say (the two beach districts of Longboat Key in 2020 and the hotel tax for the north of Walton County), and single cases that the module lists.
- Three elections that we know of, each on the sale of liquor: Calhoun, Holmes (2022) and Washington (January 2022).

**What to watch.**
- The pages give a short title, never the question. The kinds and "new or renewal" of the 433 hand entries rest on the names of the choices, the state's history of county sales taxes, earlier votes and TaxWatch's reports. Two are uncertain: North Bay Village 2016 (going on with burying the power lines, with bonds that voters had allowed in 2006) and the hotel tax of Gulf County 2024 (new or renewed is not known).
- New or renewal follows one rule. A tax that takes the place of one about to end is a renewal, also at a higher rate: Broward and Miami-Dade schools in 2022, Palm Beach schools in 2018. A tax that is raised while the old one still has years to run is new: Alachua 2022, Santa Rosa 2019. So is one that comes back after it had ended: Alachua 2016, Collier 2020.
- A yes that lets a city or county free new firms from the property tax lowers a tax. These votes have the kind "other".
- Miami Beach 2017: a yes ends the sale of alcohol earlier at night. The title says `yes=prohibits`.
- Broward, November 2016: the half cent for transport got 51.1% but did not take effect, because it was tied to a second tax that lost. It is left out.
- Eight pages with votes in this list are headed "unofficial" (Citrus 2014, Clay 2016, Columbia 2020, DeSoto 2014, Indian River 2016, Liberty 2016, St. Lucie 2022, Sumter 2018): 20 votes, six of them taxes. `source_ref` says so.
- The study has 26 of these votes from LandVote (see Checks).

**Terms.** Neither site has a robots file or terms of use. The state's site (dos.fl.gov) allows personal, non-commercial use only: its files served as a check and are not passed on.
