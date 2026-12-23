# tx_brb: Texas local bond elections

**What.** 6,269 bond questions put to voters by 1,478 Texas school districts, cities, counties and special districts, with votes, amount and purpose. 552 were decided by under 2 points, 1,311 by under 5.

**Years.** 1994 to November 2026, with only six questions before 1997. The election of 3 November 2026 is only partly entered (85 of 318 questions have votes).

**Source.** Texas Bond Review Board, dataset kbmc-qmvg on [data.texas.gov](https://data.texas.gov/resource/kbmc-qmvg.csv). Parser: `src/closecalls/votes/tx_brb.py`.

**Result and threshold.** More than half of the votes, except road bonds of utility and road districts, which need two thirds (Texas Constitution, article III, section 52). The Board labels every question above 50% "Carried", so for district road bonds the result is worked out from the votes and the two-thirds rule. Elsewhere the Board's label is used, but the Board derives it from its own typed counts, so it is not an independent record.

**Checks.** Propositions carried per year equal the Board's printed reports for 2021 to 2025. Against official results of Collin and Travis counties (289 questions), none falls on the other side of the line. Against four statewide lists of school results (764 questions), 77% are equal, two fell on the other side, and 5% were more than a tenth short, nearly always because one county of several had been entered. What the checks found is corrected or removed in `tx_brb_corrections.csv`, with a source per line.

**What is missing or weak.**
- City failures were hardly recorded before September 2002: 2 of 100 questions failed, then a quarter the year after. Leave those city rows out of comparisons (`gov_type` municipality, date before 2002-09-01). The shared screen does not catch this because it pools cities with schools.
- Outside the four dates checked, about one school count in twenty is probably still incomplete. That shifts a margin by a few points and seldom changes the side.
- Two school rows in five before 2012 have a result but no votes (44% of passed, 36% of failed) and are left out.
- Governments are not obliged to report. On the four dates, 3% of passed and 3% of failed school questions were absent.

**Terms.** Public domain, as stated by the portal.
