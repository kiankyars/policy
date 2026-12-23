# Ohio, all counties, 2003-2012 and November 2018 (`oh_sos`)

**What.** Local questions of all kinds in all 88 counties: levies, bonds, income taxes, charters, zoning, energy buying groups, liquor options. 16,571 questions, 6 May 2003 to 6 November 2018; 1,511 within 2 points of the threshold, 3,702 within 5 (without the 3,844 liquor options: 1,174 and 2,853). 75% passed.

**Where.** The Secretary of State's own result lists. **How we got them needs a decision:** the state's site turns programs away, so we asked it for nothing. The files are copies in the public web archive Common Crawl, found by our access audit. The table stays out of the public repository until a person approves this. `oh_sos_files.csv` gives every original address.

**Result.** 2018: the state's own "passed" or "failed". Earlier years: worked out from the counts.

**Threshold.** More than half of the votes. The lists say "majority vote required for passage unless otherwise noted" and note otherwise once (Barberton, May 2003, two thirds). All 1,648 outcomes printed for 2018 fit.

**Checks.**
- Eight counties publish the same questions: 917 of 939 counts are identical, the other 22 differ by a few votes, none in the winner.
- The school boards' file (`oh_osba`) has the same winner in all 732 school questions of 2010-2018 that both hold.
- The lists are typed by hand. We found 63 wrong or doubtful counts and list each with its evidence (`oh_sos_corrections.csv`): 15 could be put right, 48 are left out. About 1 count in 100 was wrong, and 1 winner in 250. Others that no second source shows will remain, mostly outside school questions.

**What is missing.** All elections but 25: above all November 2008 and 2009, 2013 to May 2018, and everything after 2018. Within the 25: the tax lists of November 2004 and 2005, part of two others, and some lists of May 2006 and February 2011. None of this depends on who won. The state's index names workbooks for 2014-2017, 2019 and 2020 that a person could save in a browser; the module would read them.

**What to watch.** Most questions of 2010-2018 for schools are also in `oh_osba`, and those of nine counties in `oh_counties`: count each vote once. A liquor option is decided by one precinct and is never linked to the city. About 100 questions of November 2004 only ask whether a city may go on taxing the profits of S corporations.

**Terms.** Official election results of the state; Common Crawl's own terms of use apply to its copies.
