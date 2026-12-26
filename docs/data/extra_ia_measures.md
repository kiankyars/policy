# Iowa: local measures on the state's result site, 2021 to 2026

**What.** All local questions of the city and school elections of November 2021, 2023 and 2025, and of the general elections of 2024 and 2026 (for these two
years without the questions of counties and townships). The state's site adds up all counties, so a school district in five counties has its whole vote in
one row.

**Where.** `src/closecalls/extra/ia_measures.py` builds the list from the files of the state's election night site (https://electionresults.iowa.gov). The site
names a question by a letter only, such as "Tipton School, Public Measure A". `ia_measures_labels.csv` says for each of its 644 entries what it asks and how
that is known. Result: `data/extra/votes/ia_measures.csv.gz`.

**Questions.** 637 measures. For 414 the question is known: 97 of 176 in 2021, 121 of 185 in 2023, 40 of 44 in 2024, 124 of 182 in 2025, 32 of 50 in 2026.
How it is known, for the 392 votes kept: the ballot of a county that took part (248), a county's web page (30), minutes (15), a result report (9), the law,
because at a general election a school may ask only for bonds or other debt (27), a row of letters for a county-wide sales tax vote (16), news and other web
pages (47).

**Threshold.** 60% for bonds and loans, for a school's debt levy above $2.70 and for a county's levy for emergency medical services. More than half for
everything else, also for two school bonds that are paid from the state's sales tax and were asked for by petition. A tie fails. The sections of the Iowa
Code are named in the module.

**Result.** 414 votes, 392 kept. 288 are taxes and bonds: 158 bonds, 65 property taxes (46 of them the schools' levy for buildings and equipment, 9 the
counties' levy for emergency medical services), 51 sales taxes, 10 debt levies of schools, 4 hotel taxes. 274 are linked to a government number (189 of school
districts, 67 of cities, 18 of counties). The other 14 belong to colleges, blocks of cities and unincorporated areas. 66 of the 274 are within five points
of the line, 29 within two. 38% of the taxes and bonds lost. 22 votes are refused: 14 have fewer than 20 votes, 8 only some of the voters.

**Checks.**
- A second program read the state's files on its own and has the same counts for all votes. The counties' own reports have the same counts for about 230
  votes; two counts of 2026 are off by one to three votes.
- For all 68 close votes the question was looked up again: 43 stand on the ballot of a county that took part, 3 on a county's page, 7 follow from the law,
  and 15 come from news texts and other web pages.
- Of 289 questions taken from ballots, four had the words of another question and one the wrong kind. All are mended, and none was a close tax or bond.
- Iowa Western Community College 2025: the state's site lists one county's votes under another college. With them it is 16,242 to 7,140.
- Three votes that were known only from texts about a later try after a defeat are out, and so is one named only in a list of what passed.
- LandVote has two of these votes (Dubuque and Polk counties, 2021), with the same counts.

**What is missing.**
- **School bonds of November 2025: some winners are missing, and no near losers.** A news site counted 43 districts: 18 passed, 15 had between 50% and 60%,
  10 had less than half (Iowa Capital Dispatch, 8 November 2025). The list has 12, 15 and 9. Up to six of the missing winners can be close. So for that year the list
  shows too few winners just above the line. The study cannot follow votes of 2025 yet, so its numbers do not use them.
- For 223 measures the question is not known, mostly because Linn, Scott, Clinton, Sioux and Plymouth counties refuse programs. 83% of them have more yes
  than no votes, against 70% passed in the list. Of the 19 that stand between 45% and 55%, 14 lost or tied.
- One question of the Decorah schools of 5 November 2024 is not on the state's site.

**What to watch.**
- The counts of 2021 are of 8 November, one day before the counties' final count. The three close ones are 11, 34 and 121 votes from the line.
- 47 votes, 15 of them close, have their question from a news text or a web page, most of them written after the vote. The column source_ref shows it.
- "Unknown" hides renewals: 83 levies and sales taxes.
- A bond and the levy that goes with it are often two questions on one ballot (19 days with two money questions of one government).

**Terms.** Public election records of the State of Iowa and its counties. Counties that refuse programs were left alone. 20 questions had been read on the sites of two TV
stations and a newspaper whose terms forbid programs. For 19 of them another source was found, mostly as a web search quotes it. The last one is left out (Howard-Winneshiek schools,
2023, 620 to 342).
