# Colorado ballot questions (`co_clarity`)

**What.** 3,731 local questions of 987 governments: 1,793 of towns and cities, 982 of special districts, 542 of school districts, 414 of counties. 331 were decided within 2 points of the line, 851 within 5. 70% passed.

**Years.** November elections only, 6 November 2012 to 3 November 2026. Towns that vote in April and districts that vote in May are missing for those votes.

**Where.** One file per county and year from the state's [results site](https://results.enr.clarityelections.com/CO/), added up over counties by the label printed on the ballot. They are the final counts: for 2012-2016 the state measures in these files equal the state's published totals in all 1,216 county comparisons.

**Threshold.** More than half of the votes for every kind of question ([C.R.S. 1-11-102.5](https://content.leg.colorado.gov/sites/default/files/images/olls/crs2024-title-01.pdf)).

**Result.** Computed. Where an association lists the result too, 1,088 of 1,099 agree (89 of 92 within 2 points). The other eleven are errors or early counts in the lists as far as can be told; the count is kept.

**What was asked.** The county files say only "City of X Ballot Issue 2A". The words come from lists of the [school finance project](https://cosfp.org/), [the counties' association](https://ccionline.org/elections/) and the [municipal league](https://www.cml.org/). They cover 90% of school and of county questions, but only 23% of town questions and 1% of special districts. All others are marked "other" with a note, so most town taxes and debts cannot be used by kind. Near the line, passed and failed questions are named equally often.

**What to watch.**
- 86 school questions are called levy or bond by their order on the ballot, right in 24 of the 28 cases that could be checked. Their titles say so.
- 74 town questions share words with another question of the same town and day.
- Of 60 random titles one had a wrong label (an extension called new, since fixed).
- The fairness screen drops nothing. Close bonds lean toward passing (35 of 57 days, p = 0.11), though every contest on the ballot is in the files.

**Download.** `python -m closecalls.votes.co_fetch` gets the state's files.

**Terms.** The counts are public records. The associations' lists state no license, so the output stays out of git (`data/interim/votes/`).
