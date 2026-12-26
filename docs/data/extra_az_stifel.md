# Arizona: local ballot questions, 2022 to 2025, percentages only

**What.** Every local question in Arizona on each election day from August 2022 to November 2025: school budget overrides and bonds, city taxes and bonds, spending limits, general plans, franchises. The source gives the share of yes with one decimal and "pass" or "fail". It gives no counts.

**Where.** `src/closecalls/extra/az_stifel.py`. The source is six reports of Stifel, an investment bank that advises school districts and cities on bonds. The list is saved in `data/interim/extra/az_stifel.csv.gz` and not passed on.

**Threshold.** More than half for every question. The laws are listed in the module. All printed results agree. The 60% that voters set in 2022 for new taxes holds for statewide questions only.

**Result.** 493 local questions, 423 kept. 244 are taxes and bonds: 120 bonds, 106 budget overrides, 11 sales taxes, 5 property taxes, 2 other taxes. 223 are linked to a government, 82 of them within five points of the line and 36 within two points. 26% of the taxes and bonds lost.

**New or renewal.** The reports do not say whether an override follows an earlier one. `az_stifel_labels.csv` beside the module says it for 45 of the 106 overrides, with the kind of source: ballot texts, voters' pamphlets, the districts, the press. 39 are renewals and 6 are new. For two more, Gila Bend and Miami in 2023, only papers from after the vote say it. Whether such papers exist can depend on who won, so these two count as unknown. For 2022 and 2023 we made sure that each source is from before the vote or names the kind of all questions alike. The votes of 2024 and 2025 have no outcomes yet. Whoever uses them later should check this for the ones known from the press or the district. All 39 overrides within five points were looked up, whoever won. 28 of them are renewals, 2 are new, and 9 stay unknown. An override that continues or replaces an earlier one counts as a renewal, also if it is larger.

**Checks.**
- All rows were read a second time with another program, and a third time by eye by a second reader. They agree with the print. What was changed on purpose: five misprinted names, one date (November 4 for November 5, 2024) and one sum. The report prints $217,000,000 for the Dysart bond of 2025. The voters' pamphlet and the district say $127,000,000.
- The second reader found six questions of Maricopa County with whole percents in the list. They had been missed because the state spells the names of these districts in another way. They are out now. None was within five points.
- All printed results agree with the printed share and the line at one half.
- The kinds of all money questions that are not about schools were read, and all wordings used for school questions. One purpose was corrected.
- 19 taxes and bonds are within one point. Later sources (counties, districts, the press) name the winner of 18. All 18 are the same as here. For Avondale's safety bond of 2025 (49.9%, behind by 33 votes) the later source is not the final count. For Antelope Union 2024 (49.6%) no second source was found.
- 31 votes of Pima County have official counts in `az_pima`. No winner differs. 14 of 31 shares are within 0.1 points, all are within 1 point, the largest gap is 0.9 points.
- No vote is in the study already.
- Defeats are not missing. The reports list every question on the ballot of the day, with those that failed.

**What is missing.**
- 50 questions with shares in whole percents: Maricopa County in the reports for August to November 2022 and for May 2023. 30 of them are taxes and bonds, 8 of these within five points.
- 18 questions reported county by county, which show only a part of the vote.
- Two votes of November 2023 in school districts that lie in two counties, where the report does not say that both are counted.
- Elections before August 2022, and 2026. The bank's site turned our program away from the page that lists the reports.

**What to watch.**
- The reports are called "final unofficial results". Those of November were printed 6 to 13 days after the vote, before the last ballots were counted. The official share can differ by up to about one point. So the winner of a vote closer than one point needs a second source (see above).
- There are no counts, so these votes cannot be weighted by size.
- New or renewal is unknown for 52 of the 67 overrides that are more than five points from the line. Most overrides follow an earlier one.
- 31 votes are also in `az_pima`. The ones there are the better ones.

**Terms.** The site's terms do not speak of automatic reading. They reserve all rights, so the list stays private.
