# West Virginia: county, school and city levies, 2012 and 2018 to 2026

**What.** Local questions on the ballots of eleven statewide elections: extra property taxes ("excess levies") for schools, ambulances, fire departments, libraries, buses and health, school bonds, a few fee ordinances, city charters, cannabis and Sunday alcohol.

**Where.** `src/closecalls/extra/wv_counties.py`. Every county sends its results to the Secretary of State. One file per county and election has all contests with the votes for every choice. `wv_counties_votes.csv` beside the module has one line for each of the 428 local questions found: whose it is, what it was about, new or renewal, the sum, and why it was left out if it was. The list is `data/extra/votes/wv_counties.csv.gz`.

**Threshold.** Two rules, by state law (W. Va. Code 11-8-16 and 13-1-4). A levy or bond of a county or city needs 60%. A levy or bond of a school board needs more than half. Ordinances, charters, alcohol and cannabis need more than half.

**Result.** 398 votes, all kept. 385 are taxes and bonds (360 levies, 22 bonds, 3 fees), all linked, in 124 governments: 202 of counties, 116 of school boards, 67 of cities. 66 are within five points of the line, 25 within two. 61 lost (16%). 26 are known to be new (8 within five points, 13 lost), 167 are renewals (19 and 5), and for 192 we do not know (39 and 43).

**Whose levy it was.** It decides which share is needed. Most titles name the body or the service. For the others we used the state's sample ballots of 2024 to 2026, the orders that counties and school boards must print in a newspaper, and news reports. The ballots showed that four school boards (Calhoun, Clay, Kanawha, Ohio) lay a levy of their own for the public library. It needs a majority only. That is true of 8 votes here.

**New or renewal.** A levy is a renewal where the title, the ballot, the printed order or a newspaper says that the levy is renewed or continued. It is also one where the same government had won a levy for the same purpose in the six years before; 97 renewals rest on this rule. An earlier levy that lost does not count. A source counts only if it is older than the count of the votes. Newspapers do not report defeats and wins alike: "the first defeat of a renewal in 22 years" is only written when a renewal loses. So a later source would make the label depend on the result. For 16 votes the note in the table says what a later paper or title said; their label is "unknown".

**Sums.** 95 votes have a sum, as printed on the ballot, in the order or in a newspaper: 89 times the levy of one year, 6 times the principal of a bond. 83 of them are of 2024 and 2026. The others are not known.

**Checks.**
- All 398 rows were compared with the state's files by a second reader with its own program: the same votes, every joined city complete. Since 2018 all precincts are in, and all ten files are marked as official.
- The 122 taxes and bonds between 45% and 65% yes were read again with their titles to settle whose they were.
- The ballots of November 2026 were read for all 55 counties: every levy, bond and fee on them is in the results.
- For 99 votes the precinct files were added up: all the same. For one (Calhoun, May 2018) there is no precinct file. Nine close votes are of 2012: the state's own page shows the same numbers.
- Since 2018 every question of a county or school board stood in all precincts of the county (306 questions). The file of 2012 has no precinct numbers.
- No vote stands in the list twice. A yes is always a yes to the tax.
- The module stops if a file holds a yes or no question that the table does not name.

**What is missing.**
- Votes on days of their own. Several school boards, counties and cities held them, mostly before 2022 (Clay schools in January 2017 and January 2022, Preston schools in 2019, Monongalia schools and Wetzel County in 2021, South Charleston in 2020). All votes of the statewide days are here, won or lost. But we do not see whether a levy that lost was won on such a day later.
- Two questions that stood on a ballot but not in the state's files: the school levy of Calhoun County in November 2024 and the fire fee of Rowlesburg in May 2024.
- The elections of 2014 and 2016 and before 2012: the state's files hold no local questions for them. Wayne County's file of May 2018 is gone.
- 19 questions were left out. For 7 no source says whether the county or the school board asked: Barbour 2012 and 2018, Doddridge, Mason, Preston and Wirt 2012, Wayne 2018. At least 4 of these lost. Two of Berkeley County (cannabis 2020, the fire fee of 2024) were asked in part of the county only. For the others it is not known what a yes would do, or the town is not named.

**What to watch.**
- A levy ends after at most five years and is then voted on again. So most of the 192 "unknown" votes are renewals too, also most of the 39 close ones. A test on "all but renewals" is here mostly a test on renewals.
- The rows marked "new" are 22 bonds and only 4 levies. They say nothing about new levies.
- For nine close votes the government rests on the title or on reasoning only. Eight are taken for the county's: Hancock 2012 (sheltered workshop) and November 2024, Roane 2012 and 2024 (PATCH, an after-school program), Calhoun November 2022, and Cabell questions 1 and 2 and Wayne of May 2024. All eight won and would have won as school levies too, but ten points further from the line. One is taken for the school board's, Nicholas June 2020 (54.3%). As a county levy it would have lost.
- The same holds for some votes far from the line: Jackson May 2018, Putnam June 2020 and Mineral November 2024 (school board), Hancock May 2018 and November 2020, Gilmer November 2020, and library levies of Roane 2020 and Wayne 2012 and 2020 (county).
- The closest vote of all is Wayne County's levy of May 2024 (60.01%). What it paid for is not known.
- Counties often ask for several levies on one day: on 50 days one government has two to 6 votes. They are not independent.
- 10 of the 61 lost votes were followed by a win on the same question within 30 months.
- 14 of the levies with a known sum are below $10 a year per resident, 5 of them within five points.
- Wheeling, Huntington, Nitro and Montgomery lie in two counties. Both parts are added.
- No list of the study has a vote in West Virginia, so there is no second record to compare.

**Terms.** The Secretary of State's site allows these pages in its robots file, and its policies say nothing about programs. The results site has no robots file and shows no terms. The pages with printed notices (wvlegals.com) and the newspapers were open to programs by their robots files. The state's folder with the ballots of May 2024 does not show its list of files (it answers 403). The ballots in it are open; we took 30 of them by the addresses that a web search gave. For May 2026 we formed the addresses after the pattern of one known ballot.
