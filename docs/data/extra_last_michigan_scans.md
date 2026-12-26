# St. Clair, Oakland and Macomb counties, Michigan: votes read from scans and old reports, 1994 to 2026 (`last_michigan_scans`)

**What.** Local yes or no questions that the list `mi_counties` had left, because the reports are pictures of pages or stand on old pages of the county. 468 questions were read and 357 are kept: 293 taxes and bonds, 51 on charters and town rules, 7 on cannabis shops, 6 others.

**Where.**
- St. Clair County (Port Huron): 45 reports of the county clerk, February 2012 to November 2025, 3,749 pages, 40 of the reports without any text (134 votes kept), and the county's results site, November 2020 to November 2026 (99 votes).
- Oakland County: 14 printed files, November 2004 to August 2008 (83 votes).
- Macomb County: 14 scanned reports of the clerk, March 1992 to February 1998 (38 votes, all from August 1994 to November 1996). Three later votes of places on the edge of St. Clair County, which Macomb counted for both sides, come from Macomb's database.

The module is `src/closecalls/extra/last_michigan_scans.py`. Three tables stand beside it. `_votes.csv` has one line for each of the 338 questions typed by hand, with file, page and the reason if it was left out. `_site.csv` does the same for the 130 questions of the results site. `_files.csv` lists the addresses. The list is `data/extra/votes_last/last_michigan_scans.csv.gz`.

**How it was read.** The scans of St. Clair hold no text, and the text behind Macomb's scans is full of errors. So every count, every place and every printed result was read by eye from a picture of the page. A program's text recognition only helped to find the pages. Oakland's files hold their text. The counts of the results site come from its data files.

**Whose vote, and all of it?** 36 votes belong to places that lie in two or more counties. For 17 of them the counts of the counties were added. 19 stand whole in one county's report, because it lists the neighbour's towns too, or because all voters of the district voted at places in St. Clair County.

**Threshold.** More yes than no. A tie fails, but there was none. Taxes: [Mich. Const. art. IX, sec. 6](https://www.legislature.mi.gov/Laws/MCL?objectName=mcl-Article-IX-6). School bonds: [MCL 380.1351a](https://www.legislature.mi.gov/Laws/MCL?objectName=mcl-380-1351a). Town bonds: [141.2517](https://www.legislature.mi.gov/Laws/MCL?objectName=mcl-141-2517). City charters: [117.21](https://www.legislature.mi.gov/Laws/MCL?objectName=mcl-117-21). A city needs 60% for a lasting franchise, a township does not ([art. VII, sec. 19](https://www.legislature.mi.gov/Laws/MCL?objectName=mcl-Article-VII-19)). Both franchise votes here are of townships. 159 votes have a printed "passed" or "defeated". It is the same as "more yes than no" in all 159.

**Result.** 357 votes, 2 August 1994 to 3 November 2026. Of the 293 taxes and bonds, 281 are linked to 76 cities, townships, counties and school districts, with the whole vote. 59 of the 281 are within five points of the line and 27 within two. The other 12 belong to two community colleges, a school service district, a library district and a zoo authority, which our list of governments does not have.
- New money or not known to be a renewal: 116 of the 281. 48 are within five points, 23 within two. 84 of the 116 are of 1997 to 2023 (33 within five), 18 are older, 14 younger.
- Lost: 62 of all 357 (17.4%), 50 of the 293 taxes and bonds (17.1%), 42 of the 116 with new money (36.2%), 5 of 170 renewals (2.9%).

**Are lost votes missing?** The reports list every question of the day with both counts (eight exceptions stand below), and all local ones were typed before anything was left out. Of the 111 that were left out 43 lost. 19 of these 43 stand in the study's list of school votes already. All days since 2012 on which that list has a vote of a St. Clair district are among the reports.

**Checks.**
- 44 rows were drawn by chance, 22 of them within five points, and read again in the original. All 44 were right. 17 more of the closest votes were read again, all right. With these every one of the 27 taxes and bonds within two points has been read twice.
- A second reader then read all 61 taxes and bonds within five points and 25 other votes, drawn by chance, again in the original. All 86 were right in place, day, both counts and winner. The same check put one other count and ten labels right (see "What to watch").
- All 42 votes typed from Macomb's scans were compared with the text behind the scans. 37 are the same. In the other five the text has a digit wrong or no total, and the precincts add up to the typed number.
- Towns and precincts add up to the total wherever a report of St. Clair prints both.
- The results site was compared with the clerk's own reports of seven days. 36 of 37 questions have the same counts. The sinking fund of the East China schools of November 2024 differs by four yes and two no votes, with the same winner.
- No vote is in the list twice. No vote is in `mi_counties` or `last_michigan`. Four stand on the same day as a school bond in the study's list `mi_treasury`, but are other questions.
- Four votes stand in the study's list `landvote` too, with the same day, counts and winner: Sterling Heights Proposal P of 1996, and of November 2004 the open space tax of Rochester Hills, the park tax of Commerce and the trail tax of Milford. They stay here as a second record. The shared code takes no tax or bond of a place that voted within a week of one that the study has, so none of them counts twice. That sets 12 votes of this list aside, nine of them with new money.
- The 30 bonds that were left out because `mi_treasury` has them were set beside that list. 28 could be compared whole. The winner is the same in all 28, the counts are the same in 18. In five of the others the state's list holds only a part of the voters, for example Algonac schools of November 2016 (937-970, the clerk has 3334-3935).

**What was left out (111).**
- 34 because the vote stands elsewhere: 30 in `mi_treasury`, 2 in `mi_counties`, and 2 are St. Clair's part of votes that are kept here from Macomb's whole count.
- 41 because the report has no words that say what was asked, only "City Proposal 1" or the like. 11 of them lost. The closest are the Birmingham schools of May 2005 (5971-6003) and Royal Oak's Proposal 08-02 of 2008 (4811-4878). No older paper with the words was found that programs may read.
- 26 because the district reaches into a county whose count is missing: 13 in Oakland, 13 in St. Clair (mostly Sanilac County, for example Croswell-Lexington and Brown City schools).
- 4 renewals of Bruce and Washington townships of 1996. They needed a majority in both.
- 3 that were asked in a part of a township only, 2 whose place is not printed, 1 with fewer than 20 votes.

**What is missing.**
- Eight questions stand in the reports without their counts. May 2012: the bus taxes of Fort Gratiot and Port Huron, the Marysville operating tax, a bond of Memphis (all passed). August 2012: a road renewal of Columbus Township. Macomb: the community college bond of November 1992 (passed), and two questions of Chesterfield Township of November 1996, a police assessment (passed) and a waste contract (defeated), whose pages were not scanned.
- Oakland: the county's page has two dead links for August and November 2006 and no report of August 2004 or of May and August 2007.
- Macomb's reports of 1980 to 1990 were not read. Those of 1992, 1993, March 1994, 1997 and February 1998 hold no other local question.
- Two questions that only asked for advice (Lyon Township 2004, Sterling Heights 1996) were not taken.

**What to watch.**
- 71 of the 116 are "unknown": "Shall the limit be increased by 1 mill" stands on every ballot, for old taxes too. Bonds count as new. A replacement counts as a renewal, also at a higher rate: Fort Gratiot police 2015 (1.5 to 2 mills), Almont schools 2024 (1 to 2 mills), the county library 2022, the Romeo library 1996 (1 to 1.35 mills).
- Ten taxes count as renewals though the ballot does not say so. For seven an earlier vote had set the years of the same tax, and these were about to end or had just ended: Algonac schools 2017 and 2023, Burtchville bus 2020, Port Huron Township fire 2022, Almont schools 2024, St. Clair city roads 2026, Ira police 2026. For three the school district wrote before the vote that the tax was an old one: Armada 2022 and 2023, Anchor Bay 2023. The words of the districts, and the years of Almont's old tax, were only read through a web search. Where years lay between the old tax and the vote, the tax stays "unknown": East China schools 2024, Almont schools 2026, China Township roads 2026.
- For three taxes of August 2024 (Clyde, Fort Gratiot, Mussey) the kind comes from the regional council's list of all tax questions of that day.
- In ten taxes, all in Oakland, the title names only what the money is for, without the word tax. They count as taxes by the rule of `mi_names.py`. Two of them are within two points: Commerce library 2004 (9590-9359) and Oakland Township paths 2004 (4215-4480).
- Yale, November 2017: the table and the certificate give the counts 181-141 and 173-150 to opposite questions. The certificate was used: fire 181-141, medical 173-150. Both passed.
- Almont schools, August 2026: Macomb's database puts a star in place of a small count and leaves it out of its total. The 17 early votes that it hides come from the county's results site.
- Pontiac, January 2008: the report prints only names. "Fireman Tax" (2899-4818) and "Police Tax" (3739-3782) count as taxes, "Youth Recreation" (3382-4106) as a charter question. No ballot words were found.
- Ira police May 2019: the certificate prints 144-135, the votes of the day itself. With the absent voters it is 348-272, which stands here.
- Armada schools, November 2013: Macomb's count does not list Riley Township. St. Clair's report does not list it either, and in November 2015, with the same towns, Macomb's count was equal to the state's. So the count was taken as whole.
- For seven questions of six townships of Oakland in November 2004 the place is not printed. The questions stand in the order of the alphabet, and the number of precincts fits only one township each. Milford has as many as Highland and Oakland, and there the order decides. The list `landvote` has the votes of Commerce and Milford under the same names. One of the seven is the closest vote of the list, the safety paths of West Bloomfield (16704-16698), the only township with 31 precincts.
- The Royal Oak schools vote of November 2005 is headed unofficial, and `source_ref` says so.
- In 1996 one precinct each of Chesterfield, Shelby and Washington shows no votes on the special questions. The official totals leave them out, and none of these votes was close.

**Terms.** St. Clair's clerk: the robots file allows programs and there are no terms of use, only the line that the website is the property of the county. The county's site and the results site have neither a robots file nor terms. Oakland lets its papers be used for information if the county's copyright note stays. Macomb's host of papers allows programs and shows no terms. Two local news sites that might hold old ballot words, thecitizenonline.com and bluewaterhealthyliving.com, keep programs out. Nothing was taken from them.
