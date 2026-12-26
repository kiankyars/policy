# Utah: local questions of November 2023 to 2026

**What.** Every local yes or no question on Utah's November ballots of 2023, 2024, 2025 and 2026: school, city and county bonds, small sales taxes for
recreation and arts, sales taxes for ambulances and health care, two votes on a property tax increase, new cities, new school districts, and a few others.

**Where.** The state's results site, https://electionresults.utah.gov/results/public/utah. It offers one file for each election with every county's
counts. The primaries in the same place hold no local question. The site's list begins in September 2023.
Read by `src/closecalls/extra/ut_questions.py`. The list is `data/extra/votes/ut_questions.csv.gz`.

**Threshold.** More than half, for every kind. Bonds: https://le.utah.gov/xcode/Title11/Chapter14/11-14-S201.html. Taxes for recreation and arts:
59-12-703 (counties) and 59-12-1402 (cities) in the same place. Rural health care tax: 59-12-802. The page on resort towns (59-12-402) asks for the
voters' approval and names no higher share. The site prints no "passed" or "failed", so the result is computed from the counts.

**Result.** 86 votes, none refused, 21 November 2023 to 3 November 2026. 69 are taxes or bonds: 43 sales taxes, 24 bonds, 2 property taxes. 68 of them
are linked to a government id, and 12 of these came within five points of the line (6 within two). 24.6% of the taxes and bonds lost, and 24.4% of all.

**What was asked.** The state's files often give only a number, such as "Proposition 7". The table ut_questions_votes.csv says what each one was and where
that comes from: the ballot, the government's own notice, or the press. 13 questions were left out by hand: Providence's question of 2026 was not
binding, Ivins' of 2025 has no counts in the file, one was a candidate, the rest were judges.

**Checks.**
- 20 votes are also in the counties' own official reports (Salt Lake, Weber, Washington): all 20 have the same counts. The bond of the Iron County
  schools in 2024 adds up to the same counts in the county's report by precinct.
- For 2023, 2024 and 2025 the file has counts by precinct, except for Cedar City and Parowan in 2023. They add up exactly to the printed total in 53
  votes. In the others they are a few votes short (at most 2%), because very small precincts are hidden.
- Four city questions of 2023 in Salt Lake County (Brighton, Bluffdale, Sandy, Midvale) are marked as candidates in the state's file. They are in the
  list; their words were read on the county's official ballot.
- One vote is also in the study's list of land votes (Midway, 2024): same counts.
- The seven taxes and bonds within two points of the line were read again: kind, place and counties are right.

**Defeats.** Each file lists every question of the day, so defeats cannot be missing.

**What is missing.** Everything before September 2023. The state keeps older results on vote.utah.gov, whose pages turn programs away; they were not
read. Salt Lake, Weber and Washington counties keep their own older reports.

**What to watch.**
- Votes to repeal a tax (Brigham City, Perry and Willard 2023, Uintah County 2024, Perry 2026) are "other": yes ends the tax.
- In Pleasant Grove and Bluffdale (2023) yes is for the city council's increase of the property tax. Both lost.
- New cities and new school districts have no government id.
- A county's vote on the recreation and arts tax leaves out the residents of cities that have such a tax of their own. The counts are those of the
  whole question.
- Green River also has a few residents across the county line in Grand County; the state's file shows only its Emery County votes.

**Terms.** Public election records. The state's disclaimer (https://www.utah.gov/support/disclaimer.html) lets anyone view, copy or distribute the
information. No robots rules on the results site.
