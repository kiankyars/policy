# Nebraska: local votes from the counties' reports, 2002 to 2026

**What.** Votes on taxes, bonds and other local questions of Nebraska's cities, villages, townships, counties, school districts and special districts.
The yes and no votes come from the counties' own result reports.

**Where.** `src/closecalls/extra/ne_counties.py` builds the list. `ne_counties_votes.csv` beside it is a table made by reading the reports, one line for
each question and county: file, page, government, kind, counts, remarks. `ne_counties_files.csv` gives the addresses of the 36 files that are not in the
state's folder. Result: `data/extra/votes/ne_counties.csv.gz`.

**Reports.** 903 PDF files: 879 from the state's folder of county reports (https://countyelectionresults.nebraska.gov, 87 of 93 counties, the primaries in
May and the general elections in November of even years, few before 2012) and 24 from the counties' own sites. Platte's go back to 2002. Sarpy and Cass
come from the state's result site, Sarpy with its special elections. 370 of the files have a question that is in the list, from 79 counties. Nothing for
Arthur and Lincoln counties. Douglas and Lancaster, that is Omaha and the city of Lincoln, refuse programs.

**Threshold.** More than half of the votes on the question. 60% only for a school district that asks for more property tax than the state's cap allows
(section 79-3405, since 2023); the list has one such vote. No turnout rule. A tie fails. The sections of the law are named in the module.

**Result.** 637 votes, 603 kept. 447 are taxes and bonds: 217 levies above the legal limit, 149 sales taxes, 73 bonds, 5 property taxes, 3 other taxes. 363
of them count the whole government and are linked to a government number (178 of cities and villages, 126 of townships, 44 of school districts, 15 of
counties). The other 84 belong to special districts (fire, cemetery, fairs). 96 of the 363 are within five points of the line, 44 within two. 29% of
the taxes and bonds lost. 34 votes are refused: 20 have only some of the voters, 14 fewer than 20 votes. 40 votes are added up from the reports of
several counties.

**Checks.**
- The first list held only 227 votes, because the program knew one layout of the reports and left the others and all scans unread. Two readers then went
  through all 903 files, apart from each other. For the 677 county counts that both read, none differs. Every close vote was read at least twice.
- Of the finished list, 66 votes were opened again on the page: 25 taxes and bonds drawn by lot, all 20 within one point, 15 others, 10 refused ones.
  Counts, day, place, winner and share needed were right in all 66.
- Governments: all 287 linked names fit their number, and 40 drawn by lot were right. Labels: all close ones and 40 others were read beside the heading.
- Defeats are not missing. The reports list every contest of the day. 76% of the kept votes passed, and 41 of the 51 votes that were left out because
  place or kind is not known (80%).
- Ten votes had their kind or place from what happened after the vote (a later table of tax rates, a report on the defeat). They are out. One of them
  was close: Norfolk 2014, 3,178 to 2,896.

**What is missing.** The 51 questions without a known place or kind. About 20 votes of schools and districts that lack another county's part; the closest is
Arlington schools 2026 (716 to 747). Nearly all special elections. About 7 questions were probably missed by both readers.

**What to watch.**
- "Unknown" hides renewals. A levy above the limit runs for five years at most and is then asked for again, but the headings do not say so. Of 211 such
  levies marked unknown, 40 follow an approval of the same government within five years, 11 of them close.
- Many places are very small. 129 taxes and bonds have fewer than 100 votes, and 126 are votes of townships. 43 of the 106 close ones stand five votes or
  fewer from the line. Six are ties.
- 150 votes, 24 of them close, come from reports that call themselves unofficial. 11 of the 24 stand within four votes of the line and could turn in the
  final count. No county has both kinds of report on file, so nobody could measure how much the count still changes.
- On 13 days one government asked two money questions.
- Fire, cemetery and fair districts cannot be tested on a map. For the Pleasanton fire district (2016, 209 to 85) it is not known whether another county
  voted too.

**Terms.** Public election records of Nebraska's counties. The folder of county reports is run by the counties' software company and names no terms. The state's main site forbids
programs in its terms, and the tax department's page points to them. So 42 sales taxes that had been labeled new with the help of that department's table of tax rates now rest on
their ballot words alone: one is still new and 41 are unknown. So are seven others whose words do not say it either. The two counties that refuse programs were left alone.
