# Morrow County, Ohio: every local question from November 2017 to November 2026 (`last_ohio`)

**What.** The local yes/no questions in the official reports of Morrow County's election board (Mount Gilead): taxes and one bond of the county, its villages, townships, school districts and special districts, the sale of alcohol by precinct, and zoning. 256 local questions stand in the reports. 199 are kept, 167 of them taxes and bonds, 28 on alcohol and 4 on zoning.

**Where.** The board posts one official summary per election day on https://boe.morrowcountyohio.gov/new_page/index.php, and for most days a second report by precinct. The first one is of November 2017. The module is `src/closecalls/extra/last_ohio.py`. Three tables stand beside it. `last_ohio_files.csv` lists all files with their addresses. `last_ohio_votes.csv` has one line for each of the 256 questions, also for those left out: whose vote it was, its kind, its purpose, new or renewal, and what the label rests on. `last_ohio_typed.csv` holds eight questions of August 2022 and May 2023, whose summaries are pictures of paper and were read by eye. The list is `data/extra/votes_last/last_ohio.csv.gz`.

**Threshold.** More than half of the votes on the question, for every question here. A tie fails, but there was none. The laws are cited in the module.

**Result.** Worked out from the counts, as the reports print no outcome. 30 of the 167 taxes and bonds lost (18.0%), and 34 of all 199 questions (17.1%). Of the 21 taxes and bonds that were new, 14 lost. Of the 142 renewals, 15 lost. For 4 it is not known whether they were new, and 1 of them lost. Defeats are not missing:
- Each report lists every question on the ballot of that day, with both counts.
- On the days when the questions have numbers, the numbers run without a gap.
- The state's own report of 6 November 2018 has 19 questions of the county. All 19 are in the list, 4 of them defeats.

**Taxes and bonds.** 156 of the 167 are linked to a government: the county, 7 villages, 14 townships and 3 school districts. Of these, 47 are within five points of the line and 17 within two. 24 are new or not known to be a renewal, and 12 of those are within five points. The other 11 belong to two fire districts, a library and the health district, which our list of governments does not have.

**Labels.** Most come from the printed title. Where the title does not say enough, the column `words` in `last_ohio_votes.csv` says what else was used:
- The titles of November 2018 do not say whether a tax is new or a renewal, but for the 911 charge, which is called an increase. The state's report of that day says it for every question.
- Of the 20 questions kept from November 2021, 15 titles do not say it either. For 13 of them an older report calls the same tax a renewal or a replacement. The taxes of the village of Fulton for roads and for sewage stay "unknown".
- Two income taxes of the village of Mount Gilead (August 2021, and May 2022 for the fire department) stay "unknown", too. No page that programs may read says whether they were new.
- The income tax of the Mount Gilead schools of May 2019 is new. The request of November 2018 had been turned down, and the school boards' list calls the one of May 2019 additional.
- Seven taxes have no known purpose, because the title does not name one.

**Checks.**
- All 199 kept questions were read a second time on a picture of the page and compared with the list. All counts, places and days were right. This includes a sample of 46 drawn by chance, 26 of them within five points, whose numbers were typed from the pictures and compared by a program.
- The report of November 2021 is printed by precinct. The parts of its 11 questions with more than one precinct were read by eye and added up. All 11 sums are the same as in the list. A second program gave the same sums for all 28 questions of that day.
- The summaries were compared with the reports by precinct where these can be read by a program (15 election days). All 211 questions have the same counts in both.
- In the reports of 2017 to 2020 the printed total equals yes plus no for every question.
- 24 questions are also in the study's own lists. The state's report of November 2018 has 19 of them, all with exactly the same counts. It also says for each whether it passed, and that is as in the list for all 19. The school boards' list has 6, one of them also in the state's report. No winner differs in either list. The largest gap is 0.23 points. The school boards mostly wrote down the count of election night.
- The number of ballots was compared with that of the whole township or village, to find questions that were asked in a part of a place only. The fire tax of Canaan Township was found this way.
- No vote is in the list twice. The other finished Ohio lists have no question of the county since 2017, so nothing was left out for that reason.

**What is missing.**
- 48 questions of districts that reach into other counties, whose votes are not in the reports of Morrow County. Most belong to River Valley schools (7), First Consolidated Fire District (7), Cardington-Lincoln schools (5), Lexington schools (5), Galion schools (4) and Fredericktown Recreation District (4). They stand in `last_ohio.rejected.csv.gz` with the votes of Morrow County, so that the other part can be added. The results of Marion County, which holds most of the River Valley district, are posted only on a site of the state that is closed to programs.
- Three votes on the fire tax of Canaan Township. Voters who live in the First Consolidated Fire District were not asked. They cast 47% of the township's ballots in 2020 and 39% in 2025.
- Five questions whose title does not say what was asked: four "special elections" of November 2021 and one on electricity of May 2022.
- One question with fewer than 20 votes (Sparta, November 2019).
- Elections before November 2017. The board's page does not go back further.

**What to watch.**
- Two votes needed a second county. The school votes of Highland (November 2019) and Buckeye Valley (November 2024) are sums of the official counts of Morrow and Delaware counties. For Highland, Morrow County had 1,090 to 1,063 and Delaware County 33 to 43. About 0.1% of the people of the Buckeye Valley district live in Union County, whose few votes are not in the sum. The question lost by 2,759 votes.
- About 0.2% of the people of the Mount Gilead school district live in Marion County. The state's report of November 2018 has the same counts for this district as Morrow County's report.
- Many votes are small. 31 of the 167 taxes and bonds had fewer than 100 votes, all of them in villages.
- A replacement counts as a renewal, as in the whole study, also where the title says "replacement and increase".
- Ohio law orders a recount where the two sides are less than half a percent of the votes apart. No vote in the list is that close. The nearest is a county tax of November 2018 with 0.53%.
- Taxes for a township's roads or fire service can leave out the villages in it. They are put to the township.
- Alcohol questions belong to a precinct or to a single business area, not to a town. All 28 passed.
- In Washington Township (May 2018) a yes meant that county zoning ends there.
- A one-page list of the board for May 2026 calls Canaan Township's fire tax additional. The ballot text calls it a renewal.
- The two questions of the village of Edison of 4 November 2025 with 44 to 33 votes are two different questions. Both counts are printed so.

**Two other counties.** On Licking County's own site (https://lickingcounty.gov) a program finds no page of the election board and no link to one. Neither the front page, the list of offices, the list of officials nor the site map names it. The results are at www.boe.ohio.gov/licking. The address belmontcountyohio.org belongs to the tourist office of Belmont County. The results of that county are at www.boe.ohio.gov/belmont. This site of the state is closed to programs, so nothing was taken for either county.

**Terms.** Public election records. The site of Morrow County's election board has neither a robots file nor terms of use, and its pages ask search engines to list them. Delaware County's two sites allow programs and have only a privacy policy.
