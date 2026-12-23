# Ohio local questions from twelve county boards of elections (`oh_counties`)

**What.** Every local yes/no question in the official reports of twelve counties: Franklin (Columbus), Hamilton (Cincinnati), Mahoning (Youngstown), Butler, Clermont, Delaware, Lake, Lorain, Lucas, Stark, Summit and Trumbull. 8,726 questions, of which 4,511 are taxes or bonds: 414 of those within 2 points of the line and 1,019 within 5. 77% of the taxes and bonds passed. The rest are mostly alcohol questions by precinct (2,879) and charters.

**Years.** 7 November 1989 to 3 November 2026. Only Franklin and Delaware reach back before 2000, and Lucas (2017-2020) and Summit (May 2018) are short. The addresses are in `src/closecalls/votes/oh_counties.py`, and each report is a line of `oh_counties_files.csv`.

**Why counties.** Ohio has no open statewide file of local questions with votes. The Secretary of State's older reports (`oh_sos`) and the school boards' list (`oh_osba`) fill in part of the rest. A question that appears in two lists is counted once.

**Threshold.** More than half of the votes on the question, for every kind of question and the whole period. The laws are cited in the module.

**Result.** Worked out from the counts, as most reports print no outcome. Delaware prints one: 431 of 434 agree with the counts, and two of the other three are left out.

**Checks.** Reports that are pictures were read by eye (1,547 questions) and agree with the percentage printed beside them, where there is one. Hamilton's turnout equals its certified reports of three elections to the vote. Wherever the state's report holds the same question of a government that reaches into a second county, the count is the same (24 of 24).

**What to watch.**
- A county's report shows that county's votes. Where a government has voters in a second county and only one part is known, the question is left out. For 34 questions both parts were found and added.
- A replacement levy counts as a renewal, although it can raise the tax by updating old property values. 1,256 taxes and bonds do not say whether they are new.
- Alcohol questions belong to a precinct, not to its town.
- 707 questions without counts and 15 with fewer than 20 votes are left out.
- Clermont County's site let our program download its 27 reports and now checks for browsers, so they must be saved by hand; `python -m closecalls.rebuild fetch` prints their addresses.
- 77 titles named the person who filed a petition for alcohol sales. The names were cut after the ids were made, so an id no longer follows from its title there.

**Terms.** Public election records; no restrictions stated.
