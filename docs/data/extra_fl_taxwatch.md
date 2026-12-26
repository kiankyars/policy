# Florida: tax and bond votes of 2010 to 2020 from Florida TaxWatch, where the counties' pages are missing

**What.** Local votes on school taxes, county sales taxes, hotel taxes and bonds, mostly of 2010 and 2012, for which no official page was found (see `extra_fl_counties.md`). TaxWatch, a private institute, collected them from the county supervisors of elections.

**Where.** `src/closecalls/extra/fl_taxwatch.py`. The source is the report "A Decade of Self-Taxing" (February 2021), https://floridataxwatch.org/ftw-document/3144/. Its two tables hold 275 votes with counts. `fl_taxwatch_rows.csv` beside the module names the 120 votes that the official pages lack and gives the day, the government and the kind, or why a vote is left out. The list is saved in `data/interim/extra/` and is not passed on (see Terms).

**Threshold.** More than half, as in `extra_fl_counties.md`.

**Result.** 95 votes, all taxes and bonds, 93 linked to a government. 19 are within five points of the line, nine within two. 37% lost. 40 are of 2010, 18 of 2012.

**Checks.**
- 155 other votes of the report were found on official pages. No winner differs. 147 have the same counts, eight differ by a few votes.
- Six more votes of the report have wrong counts: Highlands (August 2014), Monroe (2014), Marion (August 2018), two rows of Manatee (2020) and Highland Beach (2019). The official pages are used instead. For Hillsborough 2018 the report has the counts of two taxes the wrong way round.
- Three more have too few votes to be a whole county: Bay (August 2010), Highlands (November 2010 and November 2014). They are left out. The votes per resident of the others fit the elections of the same day.
- All 95 rows were read again beside the report's own lines, by a second program and by eye: year, place, kind, rate or sum, and counts are the report's.
- Four close counts were found elsewhere too: Volusia 2012 (recount), Brevard 2010 and 2012 on the counties' own pages, Seminole 2014 in the news.
- LandVote has six of these votes, with the same counts. For one of them, New Smyrna Beach's bond for land along a creek, the report prints 2020. The vote was on 6 November 2018, as LandVote and the city say, and the list has that day.
- Two later editions were not used: they print percentages only.

**What is missing.** 25 of the 120 votes: the nine above, three small districts, three whose day was not found (Gulf 2013, Jackson 2014, Hamilton 2017), two printed twice, four that were not binding or did not take effect (two of them of Hernando 2012), one without counts, one of which only a part is printed, and the two beach districts of Longboat Key in 2011, each a part of the town. The report covers school taxes, sales taxes, hotel taxes and bonds, and lacks votes that its authors did not hear of. Defeats are not missing much more often than wins: of the 167 votes of 2010 to 2020 that official pages have for counties, cities and school districts, the report has 28 of 33 defeats and 119 of 134 wins.

**What to watch.**
- The report has six wrong counts in 161 that could be checked. So about four in a hundred of these 95 may be wrong too. One is in doubt: Marion schools 2014, 53.9% yes in the report, "nearly 52%" in the local paper. The tax passed in both.
- It prints the year and the type of election. The days of 14 votes, on 12 special election days, come from news reports and county sites.
- Most school votes of November 2010 asked for a quarter mill that the boards had been allowed to raise for two years without a vote. They are renewals, as the report says.
- Five labels of the report were changed, by the rule in `extra_fl_counties.md`. Hamilton and Taylor 2010, Citrus and Volusia 2012 are renewals: the quarter mill was in force. Marion 2014 is new: it was the first such tax there.
- Seminole schools 2010 stays new. A local paper called the half cent a continuation of the county's cent, but that was another government's tax.
- A city's vote sometimes stands under the name of its county. The label sheet says whose vote it was: 1 mill for land in Brevard 2012 is the town of Malabar.

**Terms.** "Copyright 2021 Florida TaxWatch Research Institute, Inc. All Rights Reserved." The robots file is open to programs that read a page for a person. No terms of use were linked from the front page. The table stays in `data/raw/extra/fl_taxwatch/`, which is not passed on.
