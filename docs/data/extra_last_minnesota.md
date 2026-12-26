# Minnesota: questions of Minneapolis, Duluth and their school districts, 1997 to 2014 (`last_minnesota`)

**What.** Votes on questions of two cities and of the two school districts around them, from before the study's own list for Minnesota begins (`mn_sos`, August 2016). It is a short list: 16 questions, 6 of them on taxes or bonds. The long search behind it is told below, so that nobody has to do it again.

**Where.** `src/closecalls/extra/last_minnesota.py` builds the list. Three tables stand beside it.
- `last_minnesota_votes.csv` has one line for each question that the two sites show for 1997 to 2015: 44 lines, also for the 28 that are left out, with the reason.
- `last_minnesota_files.csv` has the addresses of the 58 files.
- `last_minnesota_second.csv` has 35 counts from after August 2016, for the check of `mn_sos`.

The list is `data/extra/votes_last/last_minnesota.csv.gz`.

**Threshold.** More than half of those who vote on the question, for taxes, bonds and the school board. At least 51 percent for seven of the nine amendments of the city charter. The two others, 173 (2013) and 175 (2014), changed the charter's rules on liquor and wine. A change of such rules needs 55 percent if the charter forbids liquor or wine in some areas, and Minneapolis's did (Minnesota Statutes 410.121; the city's own page names 55 percent for the next change of these rules, in 2018). The two had 86 and 84 percent, so they won either way.

**Result.** 16 questions are kept, none was refused. 15 won, 1 lost.
- 6 are on taxes or bonds. All 6 won. 3 are new, 1 is a renewal, and for 2 it is not known. 1 of the 6 is within five points of the line: the second question of Duluth's schools of November 2013, 9,796 to 9,485 (50.8 percent). It is one of the two that are not known.
- The other 10 are the nine charter amendments and one question on how the school board is elected. One lost (Minneapolis, November 2009).

| Day | Place | Question | Yes | No | Kind |
|---|---|---|---|---|---|
| 7 Nov 2000 | Minneapolis | bonds of $140 million for libraries | 107,076 | 52,813 | new |
| 7 Nov 2000 | Minneapolis schools | operating levy that was about to end | 114,152 | 43,021 | renewal |
| 4 Nov 2008 | Minneapolis schools | operating levy, a larger one in place of the old one | 131,390 | 53,939 | new |
| 8 Nov 2011 | Duluth | property tax for parks and libraries | 11,691 | 8,812 | new |
| 5 Nov 2013 | Duluth schools | levy, question 1 | 12,696 | 6,662 | not known |
| 5 Nov 2013 | Duluth schools | levy, question 2 | 9,796 | 9,485 | not known |

**Defeats: some are missing. Do not use this list to count how many votes were lost.**
- Minneapolis: nothing says that one is missing. The pages of all 25 years that the site has were opened. They show each question with both counts and with "passed" or "failed". The canvass reports of 1993, 2001 and 2005, where the pages name no question, have none either.
- Duluth: the city clerk's reports show every question too, but most print only "Question 1". A question is kept only if a paper from before the vote says what was asked. That is so for 3 of 18 questions of the whole city or school district, and all 3 won. One more is left out because it was not binding; it won. Of the other 14, 10 won and 4 lost. So the lost ones are missing here, and it is not known which of the 14 were taxes.

**Labels.** Minneapolis's pages quote the words on the ballot, for lost questions as for won ones. For Duluth they come from two papers that are older than the count: Workday Magazine (6 November 2011) and the Duluth Reader (10 October 2013). The second says only that "a school levy" is on the ballot, not what each of the two questions asked. So these two are "unknown", not "new" (see "What to watch").

**Checks.**
- The program looks up both counts of each line in its file and stops if one is not there. Two lines are typed from pictures; neither is kept.
- All 16 kept rows were read a second time, all 16 were right. For the 13 of Minneapolis the printed percentages and the printed winner fit the counts, and the two of 1997 also stand in the scanned canvass report. For the 3 of Duluth the counts of all precincts add up to the total (36, 38 and 38 precincts).
- A second reader, who had not made the list, then read all 16 rows again in the originals. Place, day, both counts and the winner were right in all 16. The needed share was wrong for the two charter amendments on liquor and wine (51 instead of 55 percent). It is right now. The second reader also went through all pages and reports of the two cities for questions that are not in the table. None was missing.
- The count of Duluth's schools of 2013 is that of the whole district: the report by precinct names the five towns outside the city (Rice Lake, Gnesen, Lakewood, Normanna and North Star).
- Every row has a government number. No question is in the list twice. Only one other list of the project has Minnesota votes from before August 2016: the study's list of LandVote has 31, none of them of Duluth or Minneapolis.
- For days since August 2016 the same kind of page was laid beside `mn_sos`: Minneapolis (10 votes), Bloomington (6), Duluth (1), Bemidji (1), and the abstracts of Anoka County for five school districts (14). All 32 have the same counts, to the last vote. The second reader looked up all 32 as well. 9 of them are within five points of the line. In 8 pairs each record has one question of the place that day; in the other 24 the title or the number of the question names the partner. The abstracts of Anoka County seem to be printed from the state's own system, so for them this tests how the study read the state's file, not the state's count.
- Three more pairs count only a part of the place (Duluth schools, November 2018; the city's page leaves out the voters of the towns). They are in `mn_sos_vs_last_minnesota_parts.csv`, and why is told in `mn_sos_vs_last_minnesota_parts_traced.csv`. In one the city said yes (19,716 to 19,493) and the whole district no (21,387 to 22,575). The study's count is the right one.

**What is missing.** Nearly everything. For the ten years since August 2016 `mn_sos` has 905 votes on school levies and bonds. The years before must have had hundreds too; this list has four. 245 sites were tried on 26 December 2026: 78 of counties, 97 of cities, 70 of school districts. 140 answered, 96 turned our program away or did not answer, 9 were not read to the end for want of time (the counties of Big Stone, Lac qui Parle and Nicollet, and the cities of Anoka, Chaska, Hermantown, Hutchinson, Lino Lakes and Monticello). On most open sites a program read the menu, the site map and up to four pages on elections, and only what these link to was seen.
- Counties. Most point to the site of the Secretary of State, which is closed to us. A few have papers of their own, but only new ones: Anoka from 2016 ("Abstracts past 2015" only on request), Mower and Fillmore from 2020, Ramsey from 2022, Winona from 2023.
- Cities. Hopkins (2009 to 2019) and Bemidji (from 2014) show their own counts, but the only question in them is one of 2020, which `mn_sos` has. Bloomington's own reports begin in 2020.
- School districts. 53 of 70 turned our program away, Duluth and Minneapolis among them. None of the 17 others shows all its votes of a span of years.
- The School Boards Association has a list of all school levies and bonds since July 2000. Its main site turns our program away, so the list on its second site (testportal.mnmsba.org) was not opened. One would have to ask for it. It is the best source for Minnesota that is left.
- Counties that were not asked: Blue Earth, Carver, Chisago, Isanti, Kanabec, Rice and Scott (they had refused before), McLeod and Kandiyohi (read for another list).
- Minneapolis: the site has 1993, 1997 and every year with an election since 2000, but nothing of 1994 to 1996, 1998 and 1999.

The 28 questions that are left out:

| Reason | Questions | Won | Lost |
|---|---|---|---|
| Duluth, no words from before the count (1999 to 2009) | 11 | 8 | 3 |
| Duluth, November 2015: the words of the three questions are known (liquor in one part of town, ranked choice voting, pay of the council), but not which is which | 3 | 2 | 1 |
| Duluth, February 2006: half a cent more tax on restaurant bills for an arena (8,182 to 5,148). A blog of that month calls the vote non-binding: the state's legislature had to agree afterwards | 1 | 1 | 0 |
| Only a part of the place was counted: Proctor schools (5), Duluth schools 2008, 2010 and 2011 (7), one ward of Duluth (1) | 13 | 4 | 9 |

**What to watch.**
- Duluth's reports are headed "unofficial". The site has no official ones for these days, and each row says so. Twice it has two counts, one of election night and one of two days later: for the school vote of November 2001 (13,409 to 16,810, then 13,586 to 17,159) and for that of November 2003 (16,285 to 14,021, then 16,285 to 14,023). The table has the later ones. The one close tax of this list, question 2 of Duluth's schools of November 2013, has only the count of election night. It won by 311 votes, with all precincts in.
- Two of the questions without words are headed only "Referendum" and are on Duluth's schools: November 2001 (13,586 to 17,159) and November 2003 (16,285 to 14,023, or 53.7 percent, so within five points). They may be school levies, but the reports do not say so. A web search points to a radio story from the days before the vote of 2003 that calls it a school levy. The rules of that site keep programs out. A newspaper or the minutes of the school board from October of those years would settle it.
- The two school questions of November 2013 could be settled by hand. A web search suggests that the first renewed a levy that was about to end, and that the second added to it. What a search engine quotes is not enough for a label, so the table still says "unknown". A page from before the vote should have the words: "Duluth School District Ballot Questions", 29 September 2013, on perfectduluthday.com. That site refuses programs, so a person would have to look.
- A school count in Duluth's reports is whole in some years (1999, 2001, 2003, 2009, 2013) and not in others (2008, 2010, 2011, 2018). Look for the towns among the precincts.
- `mn_sos` keeps a question of Duluth like that of 2006: in November 2017 the city asked if it should request the state's leave for a sales tax for streets. If that one stays, the one of 2006 could come in too (empty its cell `left_out` and give it a kind).
- For Minneapolis's liquor question of November 2018 `mn_sos` gives a needed share of 51 percent, the city's page 55. It had 72 percent.

**Terms.** The terms of use of Minneapolis, Duluth, Bloomington and Anoka County say nothing against programs. For Bemidji, LetsGoDU, Workday Magazine, the Duluth Reader and Duluth's council database no link to terms was found; their rules for programs allow the pages.
