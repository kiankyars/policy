# New York: votes on dissolving a village, 2003 to 2021

**What.** 74 votes of village residents on ending their village as a government: 32 for, 42 against. These are not money questions, although taxes were what most campaigns were about.

**Where.** `src/closecalls/extra/ny_dissolutions.py`. The votes stand in the appendix (pages 33 to 36) of a [report by the Rockefeller Institute of Government](https://rockinst.org/wp-content/uploads/2022/01/OH-NY-Village-Dissolutions-001.pdf), part of the State University of New York, January 2022. The list is `data/extra/votes/ny_dissolutions.csv.gz`.

**Threshold.** More yes than no. Until 2010 Village Law article 19, since then [General Municipal Law article 17-A](https://www.nysenate.gov/legislation/laws/GMU/A17-A). After a first yes, voters can force a second vote on the finished plan. Six of the 74 are such second votes, and all six passed.

**Result.** 74 votes in 63 villages. 13 are within five points of the line, 6 within two. 57% lost.

**Checks.**
- Defeats are not missing: the report has a table of its own for them.
- Which side won: the state keeps a [list of dissolved villages](https://dos.ny.gov/restructure-local-government). Of the 26 villages whose last vote was a yes, 25 are on it. The other one, Barneveld, was also dissolved, according to the county. None of the 37 villages whose last vote was a no is on the list.
- Counts: 20 votes were looked up in local papers, village minutes and study sites, most of them in the extracts of a search engine. 17 agree. One is a misprint in the report: Port Henry 2015 had 190 to 171, not 190 to 71. It is corrected here. Two differ by a few votes and were left as printed: Macedon 2010 (294 or 295 against) and Macedon 2016 (181 or 187 against). The 20 hold 11 of the 12 votes that the report puts within five points. For the twelfth, Naples 2005, only the result was found: no.
- One year is wrong in the report: Harrisville voted on 15 May 2018, not in 2019. Corrected.
- A second program read the four pages again. All 74 votes agree in village, county, year, counts and winner, apart from the two corrections above.

**What is missing.** Votes after 2021 and before 2000.

**What to watch.**
- The report prints only the year. For 16 votes the day was found elsewhere (`ny_dissolutions_days.csv`). The other 58 carry 1 July as a stand-in, and `source_ref` says so.
- A village that dissolved is no longer on the list of governments. So all 37 villages that never voted yes are linked to a government, and none of the 26 that did. The names of 14 of the 26 led to the town around the village; these links were cut, because a town is another government. The two sides cannot be compared.
- The table prints the larger number first in some rows and the smaller in others. The winner is taken from the table a vote stands in.

**Terms.** The site states no terms on the report's figures. The counts are public election records.
