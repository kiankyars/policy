# Idaho: local ballot questions, 2014 to 2026

**What.** Votes on school levies and bonds, and questions of cities, counties, fire districts and other small districts. The counts are official. Only those of Shoshone County for November 2026 were still headed unofficial when we read them; this touches one vote, and its `source_ref` says so.

**Where.** `src/closecalls/extra/id_questions.py`. `id_questions_votes.csv` beside it lists all 569 local questions: whose vote it is, its kind, the share it needed, and why a question is left out. The list is saved in `data/extra/votes/id_questions.csv.gz`.

**Files.** Two sites of the Secretary of State. The archive (canvass.sos.idaho.gov) has May and November of even years, 2014 to 2024. The results site (results.voteidaho.gov) has November 2025, May 2026 and November 2026.

**Threshold.** Idaho has different lines for different questions. The laws were read on the site of the legislature.
- More than half: school supplemental levies (Idaho Code 33-802), levies above the yearly limit for one or two years (63-802(3)), bonds that water, sewer or power customers pay back (Constitution VIII 3), new districts, vehicle fees.
- 55%, 60% or two thirds: school levies for buildings, by the size of the levy and the debt (33-804). The ballot names the share.
- 60%: city sales and lodging taxes (50-1046), and lasting increases asked by cities with low tax rates (63-802(1)(g)).
- Two thirds: bonds paid from taxes (Constitution VIII 3, 33-1103, 50-1026), bonds for swimming pools and other places of recreation (Constitution VIII 3), and lasting increases for any district (63-802(1)(h)).

The results site prints the share needed next to most questions. For 162 taxes, bonds and new districts the law gives one line, and 161 times it is the printed one. The odd one is the Richfield cemetery district (November 2026): its levy runs for two years, which needs more than half, but the site prints two thirds. We use the printed share, so this vote (64.6% yes) counts as lost. One printed share was not used: next to the building levy of Vallivue (November 2026) the site prints 50%, while the question itself says 55%.

**Result.** 486 votes, 471 kept. 432 are taxes and bonds: 195 school levies, 104 bonds, 94 increases above the yearly limit, 25 sales taxes, 14 lodging taxes and vehicle fees. 329 are linked to a government. Of the rest, 99 belong to special districts, which our list of governments does not have for Idaho, and four to two school districts formed in 2026. 69 linked votes are within five points of the line, 28 within two points. 34% of the taxes and bonds lost.

**Checks.**
- All 471 rows were read a second time in another file or another way. The archive's list page agrees with the pages of the single questions in 271 of 272 rows. The one that differs is meant to: the list adds a vote of Custer County to that of the Whitepine school district. All 199 rows of the results site agree with a second reading of the raw files, and the counties add up to the state's totals.
- 80 rows were compared with the ballot text for kind and new or renewal, 22 of the first 40 within five points. The kinds were right. Seven labels were corrected: the purpose of four bonds, two school levies that replace an older one without saying "replaces", and the sales tax of Riggins (November 2026), which continues an older one.
- The results site marks the winner for 91 of the votes used. All 91 agree with the counts and the share needed. The archive marks only the answer with more votes. That mark is not used.
- Every tax or bond within two points was read. All were local, whole and of the right kind.
- One vote is also in the study (Boise, November 2025, from LandVote). It has the same counts.
- Defeats are not missing. Both sites list every question on the ballot. In every election some lost, from 12% to 59%.

**What is missing.** The archive has no elections of odd years, none of March or August, and none of May 2020 and May 2024. Many school levies were voted in March, so most of them are missing. 83 questions are left out by hand:
- 40 because the share needed is not known. The archive's short titles often do not say whether a levy runs for two years or for good, or what kind of bond it is. They were left out whatever their result.
- 20 because they only asked for an opinion, four because the whole state voted, three recalls.
- Six are the same vote listed twice. Two show only one of several counties. Eight have no usable counts, or do not say what was asked.

Fifteen more were refused by the common check: ten show only some of the government's counties, five have fewer than 20 votes.

**What to watch.**
- New or renewal is unknown for 262 of the taxes and bonds, 65 of them within five points of the line. The archive does not say it. Since November 2025 the ballot says when a levy replaces another one. Most school supplemental levies come back every two years, so most of the unknown ones are likely renewals. Two school levies (Mountain View, May 2014, and Cascade, November 2024) were first called renewals because news reports written after the count said so. Both had won. They are unknown now, like all others whose ballot does not say it.
- For some old questions of cities and districts the share came from newspapers or city papers found by web search. The hand list names the share.
- Sandpoint, November 2024: the archive shows the text of a sewer bond next to the counts of a 1% sales tax. The vote is used as the sales tax.

**Terms.** The archive's robots file lets readers in and closes only programs that train on the pages. The results site has no such file, and neither it nor its parent site shows terms of use. Official public records.
