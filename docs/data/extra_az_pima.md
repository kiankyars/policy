# Arizona, Pima County: local ballot questions, 2010 to 2026

**What.** Votes on school budget overrides and bonds, city and county taxes and bonds, spending limits, general plans and franchises in the county of Tucson. The counts are official.

**Where.** `src/closecalls/extra/az_pima.py`. `az_pima_files.csv` beside it lists the 39 files of results, one for each election, from the county's page https://www.pima.gov/election-results. `az_pima_votes.csv` lists all 163 local questions: whose vote it is, what was asked, and why a question is left out. The list is saved in `data/extra/votes/az_pima.csv.gz`.

**Threshold.** More than half for every question. The laws are listed in `az_stifel.py`. The county prints no result, so the result is worked out from the counts.

**What was asked.** The county's files often show only the number of a question. For 104 questions the text of the ballot was read, mostly in the county's official canvasses. For 59 questions of 2010 to 2020 the content comes from local newspapers and broadcasters found by web search. The column `known_from` says which.

**Result.** 163 local questions, 158 kept. 111 are taxes and bonds: 65 school and fire budget overrides, 40 bonds, 6 sales taxes. 103 are linked to a government. The other eight belong to fire districts, the community college and the regional transportation authority, which our list of governments does not have. 33 linked votes are within five points of the line, 22 within two points. 32% of the taxes and bonds lost.

**Checks.**
- 148 of the 158 rows were read a second time in another document or in another way: the official canvass, the table by precinct, a newspaper's count. All are the same but two. The county's summary of November 2020 shows 422 votes for an override of the Continental school district and 4,013 for a bond of the Green Valley fire district. The official canvass shows 19,991 and 23,223. The canvass is used for these two. The other ten rows rest on one file each.
- In the tables by precinct the precincts add up to the county's totals.
- Where the county's files print the words of the answers ("bond approval", "budget override continuation", "budget increase"), they agree with the kinds given here.
- Every tax or bond within two points was read again: local, whole and of the right kind.
- Four votes are also in the study (LandVote). They have the same counts.
- 31 votes of 2022 to 2025 are also in `az_stifel`, which has percentages only. No winner differs. The largest gap is 0.9 points, because those reports were printed before the last ballots were counted.
- Defeats are not missing. Each file shows every question on the ballot of that day.

**What is missing.**
- Elections that the City of Tucson runs itself, in most odd years and in May. Among them are sales tax votes of May 2017, May 2022 and March 2025.
- Five questions are left out because the district reaches into another county: three of the Avra Valley fire district, one of the Golder Ranch fire district, and the bonds of the vocational school district in November 2026.

**What to watch.**
- `az_pima` and `az_stifel` hold 31 votes twice. The ones here are the better ones.
- The zoo tax of Tucson in November 2017 was asked in two questions, and both had to pass. The second one decided: 41,642 to 41,009.
- New or renewal is unknown for 9 overrides, 4 of them within five points, because the ballot text was not found. For six others the ballot text was not found either, but the district or a local newspaper or broadcaster says that they renew an older one. One of the nine is Sahuarita 422 of 2014 (3,162 to 3,235). Only pages from after the vote say that it was a renewal, and they say so because it lost. A label must not depend on who won, so it stays unknown.
- The Sunnyside school district asked for a budget override six times from 2011 to 2019 and lost each time. In 2023 it won two.
- November 2021 (Vail) is a summary printed six days after the vote, marked "unofficial". The county's table by precinct has the same counts.

**Terms.** The county's disclaimer restricts only the use of its seal. The robots file asks for 20 seconds between requests on the main site, which was kept. Official public records.
