# Oregon school bonds and local option levies (`or_osba`)

**What.** 767 bond, local option levy and county income tax questions put to voters by 184 Oregon school districts, community colleges and education service districts. 108 were decided within 2 points of the line, 267 within 5. 56% passed.

**Years.** 20 May 1997 to 3 November 2026.

**Where.** The Oregon School Boards Association's (OSBA) [public results table](https://osba.enviseams.com/MyResources/links/bond-elections). Parser: `src/closecalls/votes/or_osba.py`, with a small browser script because the table is drawn by the page.

**Result.** OSBA's own passed/failed. It contradicts the votes once (Willamina, May 2024, 895 to 612 marked failed); that row is left out.

**Threshold.** A simple majority. From 1997 to 2008 property-tax measures also needed half of all registered voters to turn out, except at general elections in even years (Oregon Constitution, article XI, section 11; ended for May and November elections by Measure 56 of November 2008). Where turnout fell short the measure failed whatever the vote, so there is no line at 50% to compare across. Those 53 questions, won or lost, carry no threshold and are left out.

**Amounts.** Bonds: the principal, rounded by OSBA (Hillsboro's $429,056,057 appears as $430 million). Levies: the rate per $1,000 of assessed value.

**Checks.** All 20 results that could be compared with Benton County's official index of measures agree. Six of the seven winning November 2026 bonds on the state's school-facility grant list are in the table as passed.

**What to watch.**
- The table is not complete. Two winners are known to be missing: Scappoose's $108.9 million bond of November 2026 and Linn-Benton Community College's bond of November 2000. No missing failure was found, but the check could only look where a list of winners or a county index existed.
- Bonds are marked "new". Whether a levy renews an older one is not stated, so levies are "unknown".
- The fairness screen drops nothing. Bonds in 2025-26 lean towards passing (6 of 6 close ones).

**Terms.** An association's data with no stated licence, so the output stays out of git (`data/interim/votes/`).
