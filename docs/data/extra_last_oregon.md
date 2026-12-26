# Oregon: local questions in seven more counties, 1997 to 2026

**What.** Local yes or no questions with votes from the election archives of Coos, Deschutes, Hood River, Jackson, Polk, Umatilla and Union counties: Medford, Ashland, Bend, Coos Bay, Hood River, Pendleton, Hermiston, Dallas, La Grande and the small towns around them. The first two Oregon lists, `or_counties` and `or_more_counties`, hold eight other counties.

**Where.** `src/closecalls/extra/last_oregon.py`. `last_oregon_votes.csv` beside it holds all 731 measures that were read, with counts, printed share, turnout, where the words come from, and the reason if one is left out. `last_oregon_files.csv` lists the 908 files with their addresses; 252 of them hold the counts. The list is `data/extra/votes_last/last_oregon.csv.gz`.

**Files.**

| County | Read here | Days with local measures | Measures read | Used | Left out |
|---|---|---|---|---|---|
| Coos | November 2016 to November 2026 | 22 | 77 | 71 | 6 |
| Deschutes | May 2012 to November 2026 | 32 | 106 | 79 | 27 |
| Hood River | November 2000 to November 2026 | 30 | 65 | 33 | 32 |
| Jackson | November 2004 to November 2025 | 46 | 178 | 167 | 11 |
| Polk | March 1997 to November 2026 | 40 | 101 | 62 | 39 |
| Umatilla | March 2000 to November 2025 | 48 | 162 | 101 | 61 |
| Union | May 2012 to November 2024 | 18 | 42 | 24 | 18 |
| All | | | 731 | 537 | 194 |

Each archive was read from its first report to its last. The days that are missing are named below.

**Labels.** Kind, purpose and new or renewal come from the report of the result where it prints the words of the measures (186 measures), the voters' pamphlets (207), notices (49), sample ballots (10), the counties' lists of measures (24), the lists of all measures of a day by the League of Oregon Cities (53) and newspaper stories printed before the vote (8, all in Hood River). None come from a story about the result.
- A levy is a renewal where the words say that it renews, continues or replaces an earlier one, also at a higher rate. It is also a renewal where an earlier levy of the same place for the same purpose, of known length, ends just before it (five levies).
- A vote that lets a government borrow is a bond. A new district with a tax rate in its words is a property tax. A fee that every household pays is another tax. A fee that only users pay is "other".

**Threshold.** More than half (Oregon Constitution, Article II section 1, Article IV section 1). From 5 December 1996 to 3 December 2008 a new property tax, or a bond paid from it, also needed half of the registered voters to vote, except at the general election of an even year. Since then that holds only outside May and November (Article XI sections 11(8) and 11k, https://www.oregonlegislature.gov/bills_laws/Pages/OrConst.aspx).
- Under that rule 36 votes were checked. In 19 enough people voted, in 14 too few, in 3 it is not known. The last two groups (17 votes) have no result here, won or lost, because there the majority did not decide. In 11 of the 17 more people said yes than no.
- North Bend asked for more from May 2020 to May 2025: a higher fee needed the yes of a majority of all registered voters. The notice of measure 6-221, which ended this, says so. Five fee votes of that time have no result here either. In one of them (6-225, 1,432 to 1,240) more people said yes than no.

**Result.** 537 votes, 515 kept, 154 governments, 1997-11-04 to 2026-11-03: Jackson 167, Umatilla 90, Deschutes 77, Coos 66, Polk 58, Hood River 33, Union 24. 389 of the 390 votes of cities, counties and school districts are linked; the other is White City, a town that was never founded.
- 309 are taxes and bonds: 155 property taxes, 104 bonds, 50 other taxes. 203 of these are votes of whole, linked cities, counties and school districts. 51 of the 203 are within five points of the line, 18 within two.
- 181 of the 203 are not marked as renewals: Jackson 50, Umatilla 38, Coos 31, Polk 31, Deschutes 13, Hood River 12, Union 6. 47 of the 181 are within five points, 16 within two. 156 of the 181 are from 1997 to 2023 (40 within five points).
- 68 of the 181 are school votes that the study's list `or_osba` has too. The other 113 stand in no list of the study: 22 within five points, 7 within two. 94 of the 113 are from 1997 to 2023 (15 within five points).
- 33% of all votes lost, 38% of the taxes and bonds, 40% of the 203 and 45% of the 181.

**Checks.**
- Where a report prints the share of yes or the sum of yes and no, the module stops if they do not fit the counts. That covers 720 of the 731 measures. The other 11 were read twice.
- 40 rows drawn by chance, 22 of them within five points, were compared with the reports a second time: place, day, counts and kind are right in all 40. So are 22 more rows of Jackson County of November 2016.
- All 24 taxes and bonds within two points of the line, those of fire, park and other districts included, were read again: all are right. One is an exact tie, the bond of the Echo schools of 21 May 2002 (130 to 130), which lost.
- A second reader compared all 70 taxes and bonds within five points of the line and 25 others drawn by chance with the reports. Place, day and counts were right in all 95. But one of them, the fire levy of Redmond of November 2023, was only a part of the vote: the district reaches into two other counties. It is left out now, like the district's levy of May 2020. Six labels "new or renewal", eight purposes and five missing amounts were also put right.
- Deschutes heads all its pages of results "Unofficial", also those last updated weeks after the vote. The official canvass of six days is open on the county's site. All 24 counts of these days are the same there.
- Defeats are not missing. The reports print every question of the day with yes and no. 236 of the 731 measures read lost (32%), and 181 of the 537 used (34%). Of the 138 without words 28% lost.
- School votes against `or_osba`: all 78 school taxes and bonds of this list stand there too, and the winner is the same in all 78. 74 pairs could be set side by side by a program (the other four are two days with two questions each). The counts are the same in 15. In 59 the study has fewer votes, as an early count would. The share of yes differs by at most 0.1 points in 47 of the 74 and by at most one point in 72. The two largest gaps are the Ashland levy of November 2010 (2.4 points) and the Willamina levy of November 2000 (1.2 points). The 25 largest gaps were read again in the counties' papers: the counts here are right each time.
- `or_osba` puts three election days one day too late: 3 November 2020, 21 May 2024 and 5 November 2024. Seven votes of this list fall on these days.

**What is missing.**
- Left out because the list `or_cities` has them: 6 votes (Coos Bay 6-196, Coos County 6-204, Redmond 9-145, Ashland 15-211, and one each in Cascade Locks and Falls City, all of 2022).
- 138 measures have official counts but no words: Umatilla 51, Polk 36, Hood River 21, Union 17, Deschutes 11, Jackson 2. They are left out, whoever won: 100 passed, 38 lost. 90 are votes of cities, counties or schools, 26 of them lost. The counts stand in the table, so a source for the words would bring them back.
- 25 of those 90 are within five points. Eight are school votes that `or_osba` has. The others: Rogue River (November 2005, 263 to 240); Cascade Locks 14-32 and 14-33 (November 2008, 242 to 234 and 256 to 222); Hood River 14-34 (November 2008, 1,446 to 1,350); Dallas 27-89 (November 2008, 3,121 to 3,721); Hood River (September 2009, 812 to 809); Hood River County 14-37 (May 2010, 2,944 to 3,437) and 14-39 (November 2010, 4,492 to 3,994); Elgin 31-85 (May 2014, 162 to 166); Falls City 27-113 (November 2014, 199 to 187); Hermiston 30-56 (May 2015, 825 to 943) and 30-119 (November 2016, 2,786 to 2,344); Milton-Freewater 30-058 (November 2016, 911 to 847) and 30-127 (May 2018, 413 to 347); Polk County 27-124 (May 2017, 7,420 to 7,954) and 27-127 (May 2018, 9,068 to 9,517); Union County (November 2020, 7,435 to 6,753).
- Also left out: 31 votes of places that reach into a county whose votes the report does not have, among them the two fire levies of Redmond (May 2020, 8,414 to 4,400, and November 2023, 5,639 to 5,498 in Deschutes County); 10 advisory votes; 4 votes of a small area; 3 measures where the kind of tax is not said and 2 where the kind of question is not said. One more, 27-81 of the Willamina schools (May 2006), has no whole count and is not in the table.
- Measures of other counties that reach into one of the seven are not in the table, for example those of Rogue Community College and of the Three Rivers, Sheridan and Amity schools.
- Days without a readable paper: Umatilla May 2022 is not on the county's site; Polk's papers of 6 November 2001 and 17 May 2011 are empty pictures; Hood River has no papers for 2001, 2003, 2005 and 2007, nor for May 2002, May 2004 and May 2006. So the levy of the Hood River schools of 18 May 2004, which lost by less than one point, is missing here.
- Not read: 18 measures of 2026 in Jackson (4), Umatilla (8) and Union (6), and recalls.
- Measure numbers that never appear in the reports read: Deschutes 9-91, 9-99, 9-131; Jackson 15-63, 15-97, 15-105, 15-124 to 15-127, 15-172 to 15-174, 15-183, 15-194, 15-195; Hood River 14-15 to 14-23, 14-27, 14-28, 14-35, 14-38, 14-42 to 14-47, 14-50, 14-56, 14-57, 14-60; Union 31-101; Coos 6-210, 6-215, 6-220; Polk 27-40 to 27-42, 27-48 to 27-52, 27-63 to 27-66, 27-76, 27-81, 27-85, 27-88, 27-97, 27-103, 27-104, 27-106 to 27-108, 27-110. Umatilla's early reports print few numbers; of the later ones 30-114, 30-139, 30-150 and 30-151 are missing. Two votes stand in the reports without their number: Hood River (September 2009, probably 14-35) and Union County (November 2020, probably 31-101).

**What to watch.**
- For 26 days of Deschutes only the page headed "Unofficial" could be read (82 measures). `source_ref` says so. These pages were last updated 14 to 29 days after the vote, with two exceptions: the fire levy of Black Butte Ranch of 17 September 2019 (176 to 17) was last updated on the evening of the vote, and the new sanitary district of Terrebonne of 14 March 2023 (24 to 16) a week after it.
- Two more votes rest on a report printed on the evening of the vote or the day after: the tax rate of Ukiah of 15 May 2001 (55 to 6) and the Shady Cove water district of 20 September 2005 (567 to 114). No later report is on the site.
- Umatilla's report of 3 November 2020 is headed unofficial. It was printed 16 days after the vote (30-145).
- Jackson 15-128 and 15-129 (November 2014): the certified page was changed by hand. The changed counts are used.
- Central schools 27-82 (November 2006): the No votes from Marion County are doubtful. The paper prints 0, but its sum fits 11, and 11 is used. The winner does not depend on it (3,222 to 2,784).
- Hood River 14-40 and 14-41 (two fire districts that joined): the paper does not say which count belongs to which district.
- Hood River schools 14-29 and 14-30 (May 2008): the turnout, 65%, was worked out with the voters registered in November 2008.
- The papers often do not say whether a levy was new. 45 of the 309 taxes and bonds are "unknown". An amount or a rate is known for 185 of the 309, and the purpose of 32 of the 203 is not known.
- The bus and taxi levy of Milton-Freewater of November 2004 (894 to 846) counts as a renewal. Its words say that it continues programs "previously supported by voters". The earlier vote is not in the papers.
- The tax on lodging in Charleston (Coos County 6-185 and 6-194) was voted on by the whole county.
- Two votes stand in the study's list `landvote` too, with the same counts: the Ashland meals tax of November 2009 (15-95) and the bond of the Bend parks district of November 2012.
- The counts of `or_cities` for the six votes named above are early ones, a little below the final ones. The winners are the same.

**Terms.** Public election records on the counties' own sites. The terms of Coos, Deschutes, Hood River, Jackson, Umatilla and Polk counties say nothing against programs. Union's site, and the servers that hold the results of Deschutes and Polk, link to no terms. The robots files let our program read everything that was read. Those of Hood River and Union shut out some robots by name, among them ClaudeBot, which collects pages to train models; our program goes under its own name. The lists of the League of Oregon Cities may not be passed on, so only the kind of a measure and a title in our own short words come from them. The newspaper of Polk County forbids copying, so nothing of it is used. The newspaper of Hood River has a link to terms, but the page behind it does not exist.
