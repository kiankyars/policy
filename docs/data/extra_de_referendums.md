# Delaware: school district referendums, 1987 to 2026

**What.** Votes on school taxes and school bonds in all 16 school districts of the state that hold them. Nearly every vote is on a day of its own. Appoquinimink's votes of 1998 and 2000 were held with the school board election.

**Where.** `src/closecalls/extra/de_referendums.py`. `de_referendums_votes.csv` beside it has one line per question, typed in by hand from the official result sheets of the Department of Elections, with the name of the sheet. The list is `data/extra/votes/de_referendums.csv.gz`.

**Threshold.** More than half of the votes, for taxes and for bonds, by the state's school law. There is no turnout rule.

**Result.** 162 votes, all kept. 156 are taxes (85) and bonds (71), and all 156 are linked to a school district. 52 of these are within five points of the line, 17 within two. 38% lost (60). The other six only move money from one tax account to another at the same rate. All taxes and bonds are new: a school tax in Delaware has no end date, so there is nothing to renew.

**Checks.**
- All votes were read twice, the second time from the sheets and, for 13 of the 16 districts, without having seen the table. All counts were the same. 39 votes stand on scanned sheets: the numbers of all polling places were typed in and add up to the totals, every time.
- The other 123 stand on sheets with text. All totals are printed there as typed. For 89 of them the polling places are listed and were added up: 88 agree. One sheet (Brandywine, May 2016) prints a total of 9,612 where its polling places give 9,632. The printed total is used; the share would move by less than 0.1 points. For the other 34 votes the sheet has totals only.
- The canvass of Appoquinimink's vote of May 1998 agrees with the table of older votes.
- The state's page has 420 links. Every sheet that it calls a referendum was opened. One of them, Appoquinimink's bonds of May 2000, stands on the sheet of a school board election and was missed at first. Ten other old sheets of board elections were opened as a test: none has a question.

**What is missing.**
- Kent County's districts (Caesar Rodney, Capital, Lake Forest, Milford, Smyrna) before 2010: the state's archive has five votes only. A newspaper says that Caesar Rodney passed a tax in 2002 and lost three times in 2005, 2006 and 2007. None of the four is in the archive.
- Sussex County's districts (Cape Henlopen, Delmar, Indian River, Laurel, Seaford, Woodbridge): nothing before 2008.
- New Castle County's districts (Appoquinimink, Brandywine, Christina, Colonial, Red Clay): complete since 1990 or earlier, wins and losses, as far as the tables show.
- Capital's vote of April 2019 (three questions, all won, as the radio reported): the state's page has no sheet for it. So the page is not complete for Kent County after 2010 either.
- Eight questions about which of two amounts the bonds should have, because they are not a yes or no to the bonds. Two more are left out for the same reason: Appoquinimink 2003 (local money above the state's formula, 3,087 for and 1,711 against) and the second section of Capital 2010, which may be such a question. Christina's bonds of December 1990 have no counts.

**What to watch.**
- A lost vote is often repeated within weeks, usually for a smaller amount, and then often passes. 26 of the 60 lost questions have a won one of the same district within the next 12 months. So a "loser" may get its tax soon after.
- A tax and bonds are often asked for on the same day. They are not independent of one another.
- For eight votes the sheet does not say what the question was (Brandywine 2002, Christina 2003, Capital 2010, Lake Forest 2014, Milford 2015, Caesar Rodney 2015). The kind is the most likely one. The column `note` of the table says why, but for Lake Forest 2014 (63% yes) it is a guess. All eight are taxes or bonds of the district in any case.
- Four votes have the day of the sheet, which may be a few days late (Lake Forest 2006 and 2014, Milford 2014).

**Terms.** The site's robots file closes only a test folder. No terms of use were found.
