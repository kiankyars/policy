# Results

*Written by `python -m closecalls.report` from the tables in `data/results/real`. The rules and the words were fixed in [`deviations.md`](deviations.md) before any result was seen. What was added later says so. An effect is the jump at the line between places that narrowly said yes and places that narrowly said no; intervals are 95%. The intervals allow for a bend in the trend near the line, so an estimate is not always in the middle of its interval. All tables, also those not shown here, are in `data/results/real`.*

## The one primary number

There is no clear effect of narrowly passing a new tax or bond on home values three years later: +0.2% (95% interval −0.4% to +1.1%).

**Votes collected afterwards disagree.** In votes that the study had never used, the same number is −3.0% (−5.2% to −1.5%). Old and new votes together: 0.0% (−0.7% to +0.8%). [What the extra sources show](extra_sources.md) says why we do not read the later number as an effect, and why this one deserves less trust than its interval suggests.

The sample is 36,199 votes on new or increased taxes and bonds in 9,347 governments of 44 states; 10,107 of them ended within 5 points of the line. The primary number uses the 12,210 votes with home values that lie within 9 points of the line, 7,190 of them within 5. They come from 40 states, and closer votes count more. In the middle one, 124 people voting the other way would have changed the result.

| Outcome | Version | Effect | 95% interval | p | Votes used |
| --- | --- | --- | --- | --- | --- |
| **Home values, 3 years** | adjusted for prior trend | +0.2% | −0.4% to +1.1% | 0.396 | 12,210 |
| **Home values, 3 years** | unadjusted | +0.4% | −0.4% to +1.3% | 0.274 | 10,375 |
| **Home values, 3 years** | also adjusted for neighboring places | −0.1% | −0.7% to +0.5% | 0.817 | 9,187 |
| Home values, 3 years before | should be zero | +0.1% | −0.4% to +0.7% | 0.610 | 10,237 |
| Home values, 3 years before | should be zero, adjusted for neighboring places | 0.0% | −0.5% to +0.4% | 0.831 | 10,352 |
| Home values, 2 years before | should be zero | +0.1% | −0.2% to +0.6% | 0.345 | 10,332 |
| Home values, 1 year | adjusted for prior trend | +0.3% | −0.1% to +0.9% | 0.139 | 10,906 |
| Home values, 5 years | adjusted for prior trend | −0.1% | −1.2% to +0.9% | 0.841 | 10,597 |
| Home values, 8 years | adjusted for prior trend | +0.3% | −1.0% to +1.5% | 0.722 | 8,961 |
| Housing permits per 1,000 people, years 1-3 | change from years -3 to -1 | −0.41 | −1.4 to +0.33 | 0.235 | 2,720 |
| Housing permits per 1,000 people, years 1-3 | the same, adjusted for the level before | −0.53 | −1.4 to +0.07 | 0.076 | 2,743 |
| Housing permits per 1,000 people, years 4-6 | change from years -3 to -1 | +0.66 | −0.58 to +2.2 | 0.259 | 2,142 |
| Housing permits per 1,000 people, years 4-6 | the same, adjusted for the level before | +0.40 | −0.44 to +1.3 | 0.330 | 2,897 |
| Housing permits, years 4-6 before | should be zero | +0.70 | +0.02 to +1.6 | 0.044 | 2,318 |
| Population, 5 years | unadjusted | −0.1% | −1.3% to +1.2% | 0.921 | 4,557 |
| Population, 5 years | adjusted for prior trend | 0.0% | −0.8% to +0.8% | 0.994 | 3,896 |
| Population, from the census before to the first one 5 or more years after | unadjusted | −0.2% | −3.0% to +2.4% | 0.844 | 4,557 |
| Population, 3 years before | should be zero | −0.1% | −0.6% to +0.3% | 0.449 | 5,609 |

These are effects of winning this vote. Many losers win a later one, so a win adds only 0.47 measures won within three years. Per extra measure won, the effect on home values after three years is +0.7% (−0.8% to +2.6%). With the divisor that the plan names it is +0.7% (−0.8% to +2.7%).

Permits are homes per 1,000 people and year. The usual level is about 5. The Census Bureau spreads what a census finds over the ten years before it. In a reviewer's simulations this hid 17 to 39% of a real effect on population, so the true range is wider than the interval.

On other home-value data and samples:

| Home values, 3 years | Effect | 95% interval | Votes used |
| --- | --- | --- | --- |
| As planned (Zillow city, else FHFA) | +0.2% | −0.4% to +1.1% | 12,210 |
| Zillow city only | +0.4% | −1.6% to +2.3% | 2,380 |
| FHFA tracts only | +0.3% | −0.5% to +1.3% | 9,342 |
| Zillow by ZIP | 0.0% | −0.7% to +1.1% | 8,125 |
| As planned, where 80%+ of the homes measured are the government's own | +0.2% | −0.8% to +1.4% | 6,757 |
| As planned, where the index covers a wider area | +0.6% | −0.5% to +2.0% | 3,574 |
| As planned, without votes whose window crosses Zillow's spring 2012 seam | +0.1% | −0.6% to +1.1% | 10,757 |
| As planned, measures known to be new | +0.5% | −0.2% to +1.5% | 9,301 |
| As planned, official results only | −0.5% | −1.8% to +0.8% | 3,556 |
| As planned, adding the lists set aside for missing defeats (Massachusetts town elections) | +0.1% | −0.5% to +0.9% | 14,704 |

*Added after the results were visible.* Smaller samples, and the vote lists whose websites turn away AI training crawlers (see [`conduct.md`](conduct.md)). In percent.

| Home values, 3 years | Effect and 95% interval | p | Votes used |
| --- | --- | --- | --- |
| school bonds alone | −0.6 (−2.0 to +0.8) | 0.397 | 3,945 |
| everything but school bonds | +0.9 (0.0 to +2.2) | 0.041 | 5,848 |
| without the results pages of Virginia, South Carolina and Connecticut | +0.2 (−0.4 to +1.1) | 0.405 | 11,907 |
| nor the lists of LandVote and the Ohio School Boards Association | +0.3 (−0.5 to +1.2) | 0.404 | 10,808 |
| taxes less bonds | +1.6 (−0.1 to +3.4) | 0.064 |  |

With what other places of the same kind in the county did held constant:

| Home values, 3 years, neighbors held constant | Effect and 95% interval | p | Votes used |
| --- | --- | --- | --- |
| taxes alone | +0.2 (−0.6 to +1.1) | 0.575 | 4,826 |
| bonds alone | −0.4 (−1.1 to +0.3) | 0.294 | 6,245 |
| Louisiana alone | +4.5 (+1.1 to +8.5) | 0.011 | 205 |

## Can the headline numbers be believed?

Five tests each. A p-value under 0.01 makes a number "not credible"; 0.01 to 0.05 is a warning.

- Home values, 3 years: passes, with a warning (same kind of places on both sides)
- Housing permits per 1,000 people, years 1-3: passes, with a warning (fake thresholds, no pile-up at the line, nothing before the vote)
- Local tax revenue, years 1-3: passes, with a warning (no pile-up at the line)
- Population, 5 years: passes all five
- Total spending, years 1-3: passes, with a warning (no pile-up at the line)

| Number | Test | p | Verdict |
| --- | --- | --- | --- |
| Home values, 3 years | chance of having data | 0.065 | passes |
| Home values, 3 years | fake thresholds | 0.591 | passes |
| Home values, 3 years | fake thresholds, one by one | 0.080 | not judged |
| Home values, 3 years | no pile-up at the line | 0.123 | passes |
| Home values, 3 years | nothing before the vote | 0.610 | passes |
| Home values, 3 years | same kind of places on both sides | 0.049 | warning |
| Housing permits per 1,000 people, years 1-3 | chance of having data | 0.538 | passes |
| Housing permits per 1,000 people, years 1-3 | fake thresholds | 0.021 | warning |
| Housing permits per 1,000 people, years 1-3 | fake thresholds, one by one | 0.132 | not judged |
| Housing permits per 1,000 people, years 1-3 | no pile-up at the line | 0.046 | warning |
| Housing permits per 1,000 people, years 1-3 | nothing before the vote | 0.044 | warning |
| Housing permits per 1,000 people, years 1-3 | same kind of places on both sides | 0.584 | passes |
| Local tax revenue, years 1-3 | chance of having data | 0.864 | passes |
| Local tax revenue, years 1-3 | fake thresholds | 0.569 | passes |
| Local tax revenue, years 1-3 | fake thresholds, one by one | 0.219 | not judged |
| Local tax revenue, years 1-3 | no pile-up at the line | 0.029 | warning |
| Local tax revenue, years 1-3 | nothing before the vote | 0.925 | passes |
| Local tax revenue, years 1-3 | same kind of places on both sides | 0.454 | passes |
| Population, 5 years | chance of having data | 0.944 | passes |
| Population, 5 years | fake thresholds | 0.244 | passes |
| Population, 5 years | fake thresholds, one by one | 0.587 | not judged |
| Population, 5 years | no pile-up at the line | 0.052 | passes |
| Population, 5 years | nothing before the vote | 0.449 | passes |
| Population, 5 years | same kind of places on both sides | 0.586 | passes |
| Total spending, years 1-3 | chance of having data | 0.900 | passes |
| Total spending, years 1-3 | fake thresholds | 0.221 | passes |
| Total spending, years 1-3 | fake thresholds, one by one | 0.078 | not judged |
| Total spending, years 1-3 | no pile-up at the line | 0.026 | warning |
| Total spending, years 1-3 | nothing before the vote | 0.363 | passes |
| Total spending, years 1-3 | same kind of places on both sides | 0.419 | passes |

**A sixth test, from the plan.** "If a yes does not visibly change the budget, no later effect can be attributed to it", and an estimate without such a first stage is not credible. New homes and population come only from cities, towns and counties. Their accounts show no clear change after a yes (next section). So by the plan **the numbers on new homes and population are not credible as effects of a yes**, whatever the five tests say. We had left this rule out of the five tests and noticed it only after the results were visible.

All checks for the five numbers. Fake thresholds: the same comparison at a line that decides nothing. Density: is there a jump in the number of votes at the line?

| Check | Detail | Home values, 3 years | Housing permits per 1,000 people, years 1-3 | Population, 5 years | Total spending, years 1-3 | Local tax revenue, years 1-3 |
| --- | --- | --- | --- | --- | --- | --- |
| bandwidth | 0.5 x chosen | +0.3% (−0.6% to +1.4%) | −0.58 (−1.9 to +0.58) | 0.0% (−1.7% to +1.6%) | +4.5 (−1.5 to +9.3) | +0.66 (−1.2 to +2.3) |
| bandwidth | 0.75 x chosen | +0.3% (−0.4% to +1.3%) | −0.47 (−1.5 to +0.47) | −0.1% (−1.5% to +1.3%) | +4.8 (−0.42 to +8.5) | +0.84 (−0.73 to +2.1) |
| bandwidth | 1 x chosen | +0.2% (−0.4% to +1.1%) | −0.41 (−1.4 to +0.33) | −0.1% (−1.3% to +1.2%) | +6.0 (+1.4 to +9.2) | +1.0 (−0.46 to +2.0) |
| bandwidth | 1.5 x chosen | +0.1% (−0.6% to +0.7%) | −0.30 (−1.1 to +0.24) | −0.1% (−1.1% to +0.9%) | +7.5 (+3.7 to +10.0) | +1.3 (+0.09 to +2.1) |
| bandwidth | 2 x chosen | +0.1% (−0.6% to +0.6%) | −0.16 (−0.88 to +0.31) | −0.1% (−1.0% to +0.9%) | +8.5 (+5.1 to +10.7) | +1.6 (+0.58 to +2.4) |
| error bars | clustered by county | +0.2% (−0.5% to +1.2%) | −0.42 (−1.4 to +0.34) | −0.1% (−1.5% to +1.3%) | +6.1 (+0.96 to +9.6) | +1.0 (−0.65 to +2.2) |
| doughnut | drop votes within 0.25 points | +0.2% (−0.7% to +1.2%) | −0.20 (−1.1 to +0.56) | +0.2% (−1.0% to +1.5%) | +5.9 (+0.52 to +9.6) | +1.5 (−0.06 to +2.6) |
| fake threshold | -8 points | −1.1% (−2.7% to +0.2%) | +1.0 (−0.30 to +2.7) | +1.3% (−1.2% to +3.9%) | +1.0 (−4.7 to +7.9) | −1.6 (−4.4 to +0.35) |
| fake threshold | -5 points | +0.5% (−1.3% to +2.0%) | −1.3 (−2.9 to −0.23) | −0.7% (−3.1% to +1.3%) | −5.2 (−13.4 to +0.88) | +0.51 (−1.3 to +2.5) |
| fake threshold | -3 points | −0.7% (−3.4% to +1.6%) | −0.04 (−1.3 to +1.5) | +3.1% (+0.7% to +7.0%) | −5.2 (−14.0 to +5.0) | +0.35 (−2.1 to +3.8) |
| fake threshold | +3 points | +1.0% (−1.2% to +3.6%) | −0.54 (−2.2 to +0.88) | +0.4% (−2.8% to +3.3%) | +2.0 (−5.4 to +10.7) | +0.30 (−1.7 to +2.5) |
| fake threshold | +5 points | −2.4% (−4.5% to −0.9%) | −1.3 (−3.0 to +0.27) | −1.0% (−3.2% to +1.0%) | −3.7 (−10.9 to +4.5) | −1.7 (−3.9 to +0.16) |
| fake threshold | +8 points | +0.2% (−1.6% to +1.9%) | +1.0 (−0.16 to +2.6) | +0.3% (−1.7% to +2.4%) | −2.0 (−7.8 to +2.5) | −0.21 (−2.3 to +1.6) |
| kind of government | municipality | +0.3% (−1.3% to +2.0%) | −0.43 (−1.7 to +0.60) | −0.3% (−1.9% to +1.3%) | −6.4 (−19.4 to +2.5) | −1.6 (−6.5 to +2.0) |
| kind of government | school_district | 0.0% (−0.9% to +1.1%) |  |  | +10.4 (+6.4 to +13.2) | +1.8 (+0.86 to +2.6) |
| kind of government | county | +1.7% (−1.1% to +5.3%) | +0.28 (−0.57 to +1.2) | +0.6% (−1.4% to +2.9%) | −0.16 (−9.3 to +7.4) | −1.3 (−5.6 to +1.9) |
| kind of government | township | +0.5% (−1.7% to +3.2%) | −2.3 (−5.9 to +1.0) | −0.1% (−3.0% to +2.5%) | +11.4 (−10.2 to +34.9) | +7.2 (−4.2 to +17.4) |
| kind of measure | bonds | −0.5% (−1.7% to +0.9%) | −1.3 (−3.1 to +0.03) | −0.1% (−3.1% to +2.6%) | +13.0 (+8.0 to +16.7) | +1.4 (+0.15 to +2.2) |
| kind of measure | taxes | +1.1% (+0.1% to +2.4%) | −0.08 (−1.1 to +0.86) | −0.1% (−1.3% to +1.3%) | +0.64 (−5.3 to +4.8) | +0.96 (−1.3 to +2.6) |
| period | 1980-2002 | +1.3% (−0.5% to +3.7%) | +0.93 (−0.52 to +2.6) | −1.5% (−5.7% to +1.8%) | +0.70 (−9.3 to +7.7) | −0.43 (−4.0 to +2.2) |
| period | 2003-2009 | +0.3% (−1.4% to +2.3%) | −0.16 (−1.7 to +1.7) | −0.2% (−1.9% to +1.7%) | +6.0 (−0.01 to +11.2) | +0.95 (−1.0 to +2.5) |
| period | 2010-2016 | +0.6% (−0.7% to +2.0%) | −1.4 (−2.9 to −0.19) | −0.3% (−2.2% to +1.8%) | +10.2 (+3.9 to +14.9) | +2.4 (+0.83 to +4.0) |
| period | 2017-2023 | −0.6% (−2.2% to +1.0%) | −1.3 (−3.5 to +0.17) | +1.9% (−0.4% to +4.8%) | +10.0 (+0.39 to +17.2) | +1.6 (−1.0 to +3.4) |
| sample | no new-money vote in the three years before | +0.1% (−0.8% to +1.2%) | −0.01 (−0.97 to +0.96) | 0.0% (−1.4% to +1.2%) | +7.0 (+1.3 to +10.9) | +1.6 (+0.02 to +2.7) |
| sample | with every list and year on file, whether or not it passed the fairness screen | +0.2% (−0.5% to +1.0%) | −0.42 (−1.1 to +0.14) | 0.0% (−0.8% to +0.9%) | +5.8 (+2.1 to +8.5) | +1.3 (+0.02 to +2.1) |
| linking | chance of having data on this outcome | −3.4% (−8.6% to +0.3%) | +1.0% (−2.5% to +4.8%) | +0.5% (−4.1% to +4.5%) | −0.3% (−4.1% to +3.6%) | −0.4% (−4.2% to +3.5%) |
| density | all new taxes and bonds, one question per ballot | p = 0.058 | p = 0.058 | p = 0.058 | p = 0.058 | p = 0.058 |
| density | the same before the fairness screen | p = 0.007 | p = 0.007 | p = 0.007 | p = 0.007 | p = 0.007 |
| density | votes with this outcome | p = 0.123 | p = 0.046 | p = 0.052 | p = 0.026 | p = 0.029 |
| leave one state out | lowest and highest estimate | 0.0% to +0.5% | −0.60 to −0.23 | −0.2% to +0.3% | +4.6 to +8.1 | +0.80 to +1.3 |

**Home values, 3 years: cuts that stand out.** Of 42 other windows, periods, states and kinds, the interval leaves out zero in 2: Louisiana alone +5.0% (+1.6% to +9.4%), taxes alone +1.1% (+0.1% to +2.4%). Chance alone gives about 2, often in bunches, because the cuts overlap.

**Housing permits per 1,000 people, years 1-3: cuts that stand out.** Of 42 other windows, periods, states and kinds, the interval leaves out zero in 1: 2010-2016 −1.4 (−2.9 to −0.19). Chance alone gives about 2, often in bunches, because the cuts overlap.

**Population, 5 years: cuts that stand out.** Of 42 other windows, periods, states and kinds, the interval leaves out zero in 0. Chance alone gives about 2, often in bunches, because the cuts overlap.

**Total spending, years 1-3 depends on Texas.** Without it the estimate is +4.6 (−0.43 to +7.9), and zero is no longer ruled out.

**Total spending, years 1-3 depends on the window.** At the chosen window it is +6.0 (+1.4 to +9.2). At 0.5 times that window it is +4.5 (−1.5 to +9.3). At 0.75 times that window it is +4.8 (−0.42 to +8.5).

**Local tax revenue, years 1-3 depends on the window.** At the chosen window it is +1.0 (−0.46 to +2.0). At 1.5 times that window it is +1.3 (+0.09 to +2.1). At 2 times that window it is +1.6 (+0.58 to +2.4).

**Local tax revenue, years 1-3: cuts that stand out.** Of 42 other windows, periods, states and kinds, the interval leaves out zero in 8: Wisconsin alone +1.6 (+0.21 to +3.1), school districts alone +1.8 (+0.86 to +2.6), bonds alone +1.4 (+0.15 to +2.2), 2010-2016 +2.4 (+0.83 to +4.0), first asks +1.6 (+0.02 to +2.7), every list and year on file +1.3 (+0.02 to +2.1). Chance alone gives about 2, often in bunches, because the cuts overlap.

Two more comparisons. By the share of yes votes that a measure needs:

| Votes | Share needed | Home values, 3 years | 95% interval |
| --- | --- | --- | --- |
| all | simple majority | +0.3% | −0.4% to +1.2% |
| all | 55% to two thirds | +0.8% | −2.2% to +3.9% |
| school bonds | simple majority | −0.8% | −2.1% to +0.7% |
| school bonds | 55% to two thirds | +0.3% | −3.0% to +3.6% |
| all | difference | +0.5% | −2.7% to +3.7% |
| school bonds | difference | +1.2% | −2.4% to +4.8% |

And the three outcomes on the same votes, those that have all of them:

| Outcome | Effect | 95% interval | Votes used |
| --- | --- | --- | --- |
| Home values, 3 years | +0.8% | −0.9% to +3.0% | 2,161 |
| Housing permits per 1,000 people, years 1-3 | −0.41 | −1.5 to +0.45 | 2,217 |
| Population, 5 years | −0.1% | −1.9% to +1.5% | 2,455 |

## What a yes did to the budget

In percent of the government's yearly spending before the vote.

| Governments | Votes | Outcome | Effect | 95% interval | Votes used |
| --- | --- | --- | --- | --- | --- |
| All with yearly or five-yearly accounts | all | Local tax revenue | +1.0 | −0.46 to +2.0 | 7,429 |
| All with yearly or five-yearly accounts | all | Total spending | +6.0 | +1.4 to +9.2 | 7,019 |
| All with yearly or five-yearly accounts | all | Building and equipment | +5.6 | +2.7 to +7.6 | 9,645 |
| All with yearly or five-yearly accounts | all | Debt outstanding | +14.3 | +7.0 to +19.3 | 10,054 |
| All with yearly or five-yearly accounts | bonds | Local tax revenue | +1.4 | +0.15 to +2.2 | 5,563 |
| All with yearly or five-yearly accounts | bonds | Total spending | +13.0 | +8.0 to +16.7 | 5,508 |
| All with yearly or five-yearly accounts | bonds | Building and equipment | +11.5 | +7.4 to +14.7 | 5,806 |
| All with yearly or five-yearly accounts | bonds | Debt outstanding | +32.2 | +21.7 to +40.4 | 5,598 |
| All with yearly or five-yearly accounts | taxes | Local tax revenue | +0.96 | −1.3 to +2.6 | 4,068 |
| All with yearly or five-yearly accounts | taxes | Total spending | +0.64 | −5.3 to +4.8 | 3,562 |
| All with yearly or five-yearly accounts | taxes | Building and equipment | +0.35 | −2.5 to +2.5 | 5,760 |
| All with yearly or five-yearly accounts | taxes | Debt outstanding | −4.0 | −12.7 to +2.4 | 4,304 |
| School districts | all | Local tax revenue | +1.8 | +0.86 to +2.6 | 6,296 |
| School districts | all | Total spending | +10.4 | +6.4 to +13.2 | 7,430 |
| School districts | all | Running costs | +0.31 | −0.91 to +1.2 | 6,181 |
| School districts | all | Building and equipment | +8.2 | +4.8 to +10.6 | 7,188 |
| School districts | all | New borrowing | +5.9 | +2.5 to +8.5 | 6,424 |
| School districts | all | Debt outstanding | +22.4 | +14.2 to +28.2 | 7,654 |
| School districts | all | State aid | +0.30 | −1.2 to +1.4 | 6,544 |
| School districts | bonds | Local tax revenue | +2.3 | +1.2 to +3.2 | 5,256 |
| School districts | bonds | Total spending | +16.0 | +11.0 to +20.1 | 4,978 |
| School districts | bonds | Running costs | −0.42 | −1.8 to +0.74 | 4,992 |
| School districts | bonds | Building and equipment | +14.0 | +9.7 to +17.4 | 5,114 |
| School districts | bonds | New borrowing | +8.3 | +3.5 to +11.9 | 3,711 |
| School districts | bonds | Debt outstanding | +36.7 | +26.1 to +46.2 | 4,907 |
| School districts | bonds | State aid | +0.54 | −1.3 to +1.9 | 4,926 |
| School districts | taxes | Local tax revenue | +1.3 | −0.10 to +2.6 | 2,352 |
| School districts | taxes | Total spending | +1.5 | −2.9 to +5.1 | 2,889 |
| School districts | taxes | Running costs | +1.4 | −0.39 to +2.9 | 2,076 |
| School districts | taxes | Building and equipment | −0.97 | −4.7 to +2.0 | 2,394 |
| School districts | taxes | New borrowing | +1.4 | −1.9 to +5.1 | 2,553 |
| School districts | taxes | Debt outstanding | −3.4 | −12.0 to +3.4 | 2,241 |
| School districts | taxes | State aid | −0.16 | −2.0 to +1.8 | 2,324 |
| Cities, towns and counties | all | Local tax revenue | −0.53 | −4.3 to +2.1 | 2,840 |
| Cities, towns and counties | all | Total spending | −3.3 | −13.0 to +3.3 | 2,224 |
| Cities, towns and counties | all | Building and equipment | −0.45 | −4.9 to +2.9 | 3,149 |
| Cities, towns and counties | all | Debt outstanding | −2.1 | −14.4 to +6.9 | 3,357 |
| Cities, towns and counties | bonds | Local tax revenue | −5.6 | −11.4 to −1.7 | 592 |
| Cities, towns and counties | bonds | Total spending | −8.2 | −20.5 to +0.70 | 785 |
| Cities, towns and counties | bonds | Building and equipment | −5.4 | −12.0 to −0.19 | 928 |
| Cities, towns and counties | bonds | Debt outstanding | −0.47 | −25.1 to +17.1 | 789 |
| Cities, towns and counties | taxes | Local tax revenue | +0.68 | −3.8 to +4.0 | 2,113 |
| Cities, towns and counties | taxes | Total spending | −0.04 | −11.1 to +7.9 | 1,783 |
| Cities, towns and counties | taxes | Building and equipment | +1.0 | −4.2 to +5.2 | 2,359 |
| Cities, towns and counties | taxes | Debt outstanding | −3.3 | −16.5 to +7.2 | 2,711 |
| School districts | all | Pupils, 3 years | +0.5% | −1.0% to +1.8% | 7,205 |
| School districts | all | Pupils, 3 years before | +0.9% | −0.1% to +2.1% | 6,447 |
| School districts | all | Pupils per teacher | −0.01 | −0.17 to +0.15 | 7,285 |

After narrowly passed bonds of cities, towns and counties, local taxes and building go *down*. That makes no sense as an effect of a yes. We do not trust these accounts and draw no conclusion about these budgets.

*Added after the results were visible.* Leaving out any one state or period leaves most of the figure for taxes. The votes of 2003 to 2009 are behind the one for building: without them nothing is left. In percent of the budget.

| Local tax revenue, bonds of cities, towns and counties | Effect and 95% interval | p | Votes used |
| --- | --- | --- | --- |
| all | −5.6 (−11.4 to −1.7) | 0.009 | 592 |
| half the window | −5.6 (−12.5 to +1.1) | 0.102 | 298 |
| without the votes of 1980 to 2002 | −5.5 (−11.9 to −1.1) | 0.019 | 466 |
| without the votes of 2003 to 2009 | −4.1 (−10.9 to +0.8) | 0.091 | 507 |
| without the votes of 2010 to 2016 | −3.9 (−9.7 to 0.0) | 0.050 | 618 |
| without the votes of 2017 to 2023 | −6.3 (−12.8 to −2.0) | 0.007 | 498 |
| without TX | −5.2 (−11.1 to −1.2) | 0.014 | 588 |
| without CA | −4.6 (−10.8 to −0.5) | 0.033 | 550 |
| without MA | −6.0 (−12.3 to −1.7) | 0.009 | 550 |
| without CT | −6.0 (−12.3 to −1.8) | 0.008 | 555 |
| without RI | −5.7 (−11.7 to −1.7) | 0.009 | 563 |

| Building and equipment, bonds of cities, towns and counties | Effect and 95% interval | p | Votes used |
| --- | --- | --- | --- |
| all | −5.4 (−12.0 to −0.2) | 0.043 | 928 |
| half the window | −8.3 (−16.6 to −2.4) | 0.009 | 476 |
| without the votes of 1980 to 2002 | −11.9 (−20.6 to −5.8) | under 0.001 | 479 |
| without the votes of 2003 to 2009 | −0.4 (−6.8 to +6.1) | 0.912 | 877 |
| without the votes of 2010 to 2016 | −5.7 (−14.1 to +1.0) | 0.088 | 627 |
| without the votes of 2017 to 2023 | −4.8 (−12.2 to +1.0) | 0.098 | 714 |
| without TX | −4.2 (−10.9 to +1.7) | 0.153 | 687 |
| without CT | −5.3 (−12.8 to +0.8) | 0.083 | 768 |
| without MA | −5.2 (−12.3 to +0.6) | 0.076 | 879 |
| without CA | −7.4 (−15.1 to −1.6) | 0.015 | 700 |
| without RI | −5.6 (−12.3 to −0.2) | 0.041 | 870 |

And without school bonds, which hold 39% of the weight in the primary number, the accounts show no clear change:

| Everything but school bonds | Effect and 95% interval | p | Votes used |
| --- | --- | --- | --- |
| local tax revenue | +0.2 (−2.0 to +1.8) | 0.903 | 4,448 |
| total spending | −1.0 (−6.7 to +2.9) | 0.436 | 3,996 |
| building and equipment | −0.2 (−2.8 to +1.8) | 0.652 | 6,784 |

School bonds year by year. Year 0 is the budget year of the vote; the years before it should show nothing.

| Outcome | Year −3 | Year −2 | Year −1 | Year 0 | Year 1 | Year 2 | Year 3 | Year 4 | Year 5 | Year 6 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Local tax revenue | −0.02 (−0.38 to +0.30) | −0.01 (−0.20 to +0.19) | −0.05 (−0.39 to +0.29) | +0.51 (−0.09 to +1.2) | +3.1 (+2.2 to +3.9) | +1.9 (+0.60 to +2.8) | +1.7 (+0.35 to +2.9) | +0.51 (−1.3 to +1.9) | +0.10 (−1.9 to +1.6) | −0.22 (−2.6 to +1.6) |
| Total spending | +0.45 (−0.58 to +1.5) | −0.47 (−1.2 to +0.15) | +0.21 (−0.72 to +1.3) | +4.7 (+3.0 to +6.8) | +25.2 (+22.0 to +29.8) | +20.5 (+13.9 to +26.0) | +0.52 (−7.1 to +6.1) | −5.3 (−11.3 to −0.91) | −5.5 (−10.4 to −1.8) | −3.7 (−8.7 to +0.91) |
| Running costs | +0.10 (−0.29 to +0.48) | +0.03 (−0.22 to +0.32) | −0.13 (−0.50 to +0.31) | −0.15 (−0.84 to +0.61) | −0.35 (−1.4 to +0.70) | −0.63 (−2.1 to +0.59) | −0.10 (−1.9 to +1.3) | −0.68 (−3.0 to +1.0) | −0.25 (−2.7 to +1.8) | −0.30 (−3.1 to +1.9) |
| Building and equipment | +0.48 (−0.42 to +1.6) | −0.48 (−1.2 to +0.06) | +0.24 (−0.64 to +1.2) | +4.4 (+2.9 to +6.2) | +22.6 (+19.3 to +26.8) | +19.0 (+13.2 to +23.9) | −1.3 (−8.0 to +3.6) | −5.2 (−9.7 to −1.8) | −6.0 (−9.3 to −3.3) | −4.4 (−7.8 to −1.2) |
| New borrowing | +0.36 (−1.6 to +2.6) | +0.65 (−0.97 to +2.7) | −1.7 (−4.1 to +0.07) | +46.1 (+37.9 to +52.6) | +0.77 (−7.2 to +7.4) | −9.8 (−15.6 to −5.2) | −1.7 (−7.1 to +3.3) | −5.3 (−11.0 to −0.59) | −3.1 (−7.6 to +2.2) | −1.5 (−6.4 to +4.9) |
| Debt outstanding | −0.17 (−1.8 to +1.4) | +0.32 (−0.73 to +1.4) | −0.39 (−2.1 to +1.0) | +44.6 (+36.1 to +51.4) | +45.1 (+34.9 to +53.1) | +34.4 (+22.6 to +44.2) | +28.8 (+15.7 to +39.9) | +16.2 (+0.71 to +27.5) | +12.6 (−3.5 to +25.0) | +11.1 (−3.7 to +24.4) |
| State aid | 0.00 (−0.63 to +0.46) | −0.05 (−0.42 to +0.28) | −0.09 (−0.54 to +0.41) | +0.16 (−0.71 to +0.89) | +0.77 (−0.61 to +1.9) | +0.54 (−1.6 to +2.1) | +0.40 (−1.9 to +2.1) | −0.19 (−2.4 to +1.7) | +0.23 (−2.0 to +2.5) | +0.25 (−2.4 to +2.7) |

*Added after the results were visible.* All figures above are in percent of the whole budget. Local taxes pay for a third of it, so for a taxpayer the change is larger. Added up over years 0 to 6, the winners spend 26 (8 to 40) percent of a year's budget more on buildings.

| Local taxes, in percent of the district's own local taxes | After a bond | After a tax |
| --- | --- | --- |
| year 0 | +2.2 (+0.3 to +4.0) | +2.4 (+0.4 to +4.6) |
| year 1 | +11.6 (+8.8 to +14.4) | +6.4 (+3.4 to +10.0) |
| year 2 | +8.6 (+5.3 to +11.8) | +3.5 (−0.6 to +7.5) |
| year 3 | +6.0 (+1.8 to +9.8) | +1.0 (−4.0 to +6.1) |

*Added after the results were visible.* The plan's list of main numbers left these figures out, so they faced the five tests only now.

- Building and equipment, year 1: **not credible** (chance of having data)
- Building and equipment, year 2: passes, with a warning (same kind of places on both sides, chance of having data)
- New borrowing, year of the vote: passes all five

| School bonds | Test | p | Verdict |
| --- | --- | --- | --- |
| Building and equipment, year 1 | nothing before the vote | 0.261 | passes |
| Building and equipment, year 1 | same kind of places on both sides | 0.021 | warning |
| Building and equipment, year 1 | fake thresholds | 0.429 | passes |
| Building and equipment, year 1 | no pile-up at the line | 0.278 | passes |
| Building and equipment, year 1 | chance of having data | 0.003 | fails |
| Building and equipment, year 2 | nothing before the vote | 0.261 | passes |
| Building and equipment, year 2 | same kind of places on both sides | 0.040 | warning |
| Building and equipment, year 2 | fake thresholds | 0.858 | passes |
| Building and equipment, year 2 | no pile-up at the line | 0.585 | passes |
| Building and equipment, year 2 | chance of having data | 0.011 | warning |
| New borrowing, year of the vote | nothing before the vote | 0.279 | passes |
| New borrowing, year of the vote | same kind of places on both sides | 0.092 | passes |
| New borrowing, year of the vote | fake thresholds | 0.458 | passes |
| New borrowing, year of the vote | no pile-up at the line | 0.754 | passes |
| New borrowing, year of the vote | chance of having data | 0.117 | passes |

By our rule a failed test makes a number "not credible". We keep the building figure, because the test on missing data fails for a plain reason: there are no accounts for the oldest votes and none yet for the newest, and winners and losers are not spread evenly over those years. Of the votes of 1993 to 2021, 99.7% have the accounts of year 1, and there the test passes (p = 0.11). The figures hardly change:

| In percent of the budget | All votes | Votes of 1993 to 2021 |
| --- | --- | --- |
| Building and equipment, year 1 | +22.6 (+19.3 to +26.8) | +22.7 (+19.4 to +26.9) |
| Building and equipment, year 2 | +19.0 (+13.2 to +23.9) | +19.1 (+13.4 to +24.5) |
| New borrowing, year of the vote | +46.1 (+37.9 to +52.6) | +47.4 (+38.4 to +54.8) |

## Dollars of home value per dollar of bonds

Zero: buyers think the projects are worth their taxes and no more. Money that was burned would show as −0.4 to −0.6. The row for all bonds that uses the size of each decides; it speaks mostly for large bonds. "Cannot tell" is no sign of waste.

| Bonds | Version | Dollars | 95% interval | In words |
| --- | --- | --- | --- | --- |
| all bonds | dollars of home value per dollar approved | −0.30 | −1.74 to +1.46 | cannot tell |
| all bonds | using the size of each bond | −0.69 | −2.04 to +0.66 | cannot tell |
| all bonds | using size and also adjusted for neighboring places | −0.17 | −1.18 to +0.84 | cannot tell |
| school bonds | dollars of home value per dollar approved | −0.35 | −2.04 to +1.60 | cannot tell |
| school bonds | using the size of each bond | −0.76 | −2.18 to +0.66 | cannot tell |
| school bonds | using size and also adjusted for neighboring places | −0.19 | −1.27 to +0.90 | cannot tell |
| other bonds | dollars of home value per dollar approved | +1.76 | −3.38 to +8.32 | cannot tell |
| other bonds | using the size of each bond | −0.06 | −2.65 to +2.52 | cannot tell |
| other bonds | using size and also adjusted for neighboring places | −0.13 | −2.37 to +2.11 | cannot tell |
| larger bonds | dollars of home value per dollar approved | −0.09 | −1.19 to +1.06 | cannot tell |
| larger bonds | using the size of each bond | −0.55 | −1.88 to +0.79 | cannot tell |
| larger bonds | using size and also adjusted for neighboring places | −0.05 | −1.05 to +0.96 | cannot tell |
| smaller bonds | dollars of home value per dollar approved | −1.57 | −5.64 to +3.05 | cannot tell |
| smaller bonds | using the size of each bond | −1.45 | −6.07 to +3.18 | cannot tell |
| smaller bonds | using size and also adjusted for neighboring places | −1.63 | −4.66 to +1.40 | cannot tell |

## By purpose

The secondary family. q is the false-discovery rate over all lines.

| Purpose | Outcome | Effect | 95% interval | Second version | q | In words |
| --- | --- | --- | --- | --- | --- | --- |
| All purposes | New homes permitted per 1,000 people, years 1-3 | −0.41 | −1.4 to +0.33 | −0.53 | 0.78 | no sign of an effect |
| All purposes | Population, 5 years | −0.1% | −1.3% to +1.2% | 0.0% | 0.92 | no sign of an effect |
| Schools | Home values, 3 years | 0.0% | −0.9% to +1.1% | +0.1% | 0.92 | no sign of an effect |
| Roads | Home values, 3 years | −0.3% | −4.4% to +2.8% | −0.6% | 0.92 | no sign of an effect |
| Roads | Population, 5 years | −1.5% | −4.2% to +1.2% | +0.2% | 0.78 | no sign of an effect |
| Police, fire, courts | Home values, 3 years | +0.8% | −1.6% to +4.0% | +0.9% | 0.79 | no sign of an effect |
| Police, fire, courts | New homes permitted per 1,000 people, years 1-3 | −1.1 | −3.3 to +0.79 | −1.2 | 0.78 | no sign of an effect |
| Police, fire, courts | Population, 5 years | −1.2% | −4.2% to +1.7% | −0.4% | 0.79 | no sign of an effect |
| Parks, libraries, culture | Home values, 3 years | −0.5% | −2.9% to +1.9% | −0.2% | 0.92 | no sign of an effect |
| Parks, libraries, culture | New homes permitted per 1,000 people, years 1-3 | +0.14 | −1.5 to +1.9 | −0.21 | 0.92 | no sign of an effect |
| Parks, libraries, culture | Population, 5 years | −0.4% | −4.1% to +2.3% | −0.7% | 0.92 | no sign of an effect |
| General budget | Home values, 3 years | +1.5% | −1.3% to +4.9% | +1.3% | 0.78 | no sign of an effect |
| General budget | New homes permitted per 1,000 people, years 1-3 | −1.2 | −2.9 to +0.42 | −0.92 | 0.78 | no sign of an effect |
| General budget | Population, 5 years | +0.1% | −2.2% to +2.7% | −0.1% | 0.92 | no sign of an effect |

## After a narrow no

Of the 1,771 votes lost by less than 2 points, 66% were followed within three years by another question about new money for the same purpose, and 50% by a win: 61% in school districts, 30% in cities, towns and counties. For a school district, every new school tax or bond counts as the same purpose. Some later votes are missing from our lists or are filed as renewals, which makes these shares too low. Some that we count as new may be renewals, which makes the shares too high.

Winning a vote rather than losing it adds 0.47 measures won within three years. The table below describes what places do after they lose by less than 5 points. One case is one day on which a place lost. The next try is the next question about new money for the same purpose. Of the same kind means a bond after a bond or a tax after a tax.

|  | All | School districts | Cities, towns and counties | All, bonds | All, taxes | Ohio | All but Ohio |
| --- | --- | --- | --- | --- | --- | --- | --- |
| cases | 3,657 | 2,295 | 1,362 | 1,685 | 1,972 | 1,182 | 2,475 |
| share that ask again within 3 years | 63% | 78% | 39% | 70% | 57% | 68% | 61% |
| share that ask again within one year | 46% | 59% | 24% | 50% | 42% | 58% | 40% |
| share that win the next question within 3 years | 36% | 43% | 23% | 39% | 33% | 34% | 37% |
| share that win any later question within 3 years | 45% | 57% | 25% | 51% | 40% | 47% | 45% |
| share that win any later question of the same kind within 3 years | 42% | 53% | 24% | 47% | 38% | 43% | 42% |
| share that win any later question known to be new within 3 years | 42% | 54% | 21% | 50% | 35% | 43% | 41% |
| months until the next question, median | 8.0 months | 6.9 months | 12.0 months | 8.0 months | 8.0 months | 6.0 months | 11.0 months |
| share of next tries that win | 56% (2,315) | 55% (1,787) | 59% (528) | 56% (1,182) | 57% (1,133) | 49% (808) | 60% (1,507) |
| points gained at the next try, average | 3.9 points | 3.5 points | 5.3 points | 3.7 points | 4.1 points | 2.5 points | 4.7 points |
| request smaller: share of next tries | 22% | 24% | 14% | 30% | 13% | 11% | 28% |
| request smaller: share that win | 60% (503) | 61% (428) | 56% (75) | 64% (357) | 51% (146) | 39% (87) | 64% (416) |
| request the same: share of next tries | 36% | 35% | 40% | 33% | 39% | 44% | 32% |
| request the same: share that win | 50% (836) | 48% (623) | 55% (213) | 44% (392) | 54% (444) | 49% (353) | 50% (483) |
| request larger: share of next tries | 19% | 21% | 10% | 24% | 12% | 13% | 21% |
| request larger: share that win | 61% (429) | 62% (378) | 51% (51) | 63% (288) | 57% (141) | 49% (105) | 65% (324) |
| request size not known: share of next tries | 24% | 20% | 36% | 12% | 35% | 33% | 19% |
| request size not known: share that win | 60% (547) | 56% (358) | 67% (189) | 54% (145) | 61% (402) | 53% (263) | 65% (284) |
| next try within 6 months: share that win | 52% (873) | 51% (747) | 56% (126) | 46% (401) | 57% (472) | 52% (465) | 51% (408) |
| next try 6 to 12 months: share that win | 57% (802) | 57% (600) | 57% (202) | 57% (442) | 57% (360) | 50% (218) | 59% (584) |
| next try later: share that win | 62% (640) | 61% (440) | 64% (200) | 67% (339) | 56% (301) | 38% (125) | 68% (515) |

In brackets: the number of next tries behind a share.

Added after the results were visible: does another amount go with a better chance? Difference in the share of next tries that win, in points, against asking for the same amount again. "Similar" holds constant how close the first vote was, the months in between, the state, the kind of place and tax, and the period.

| Votes on | New request | Comparison | Difference | 95% interval | Next tries |
| --- | --- | --- | --- | --- | --- |
| bonds | smaller | as it stands | +19 | +12 to +26 | 749 |
| bonds | larger | as it stands | +18 | +11 to +25 | 680 |
| bonds | smaller | among similar first losses | +14 | +6 to +21 | 749 |
| bonds | larger | among similar first losses | +7 | −1 to +16 | 680 |
| taxes | smaller | as it stands | −3 | −13 to +6 | 590 |
| taxes | larger | as it stands | +3 | −6 to +13 | 585 |
| taxes | smaller | among similar first losses | −2 | −12 to +8 | 590 |
| taxes | larger | among similar first losses | +5 | −5 to +15 | 585 |

## Against two published studies

In percent of home values. The first study compares narrow winners with all narrow losers, as we do. The second leaves out every loser that passes a bond in the next ten years, so its figures are not like for like. With a method that keeps those losers its authors find a smaller gain, and every yearly interval holds zero (their Figure A16). These notes were added after the results were visible.

| Study | When | Published | Here | 95% interval | p of the gap |
| --- | --- | --- | --- | --- | --- |
| Cellini, Ferreira and Rothstein (2008), California, 1987-2006 | year 3 | +5.8 | +0.9 | −6.3 to +8.2 | 0.26 |
| Cellini, Ferreira and Rothstein (2008), California, 1987-2006 | years 1 to 6 | +4.1 | −1.0 | −8.0 to +5.3 | 0.22 |
| Biasi, Lafortune and Schoenholzer (2024), 29 states, 1990-2017 | years 1 to 4 | +1.4 | −0.5 | −1.9 to +0.8 | not like for like |
| Biasi, Lafortune and Schoenholzer (2024), 29 states, 1990-2017 | years 5 to 8 | +4.2 | −1.0 | −3.0 to +0.8 | not like for like |

The figure for years 1 to 6 is our average of the first study's six yearly figures. The second study gives 2.4 and 7.1 points of an index that is 100 in 1989 and averages 169. We turn them into percent of current value; the authors write 7%. Our California votes start in 1995, the first study's in 1987. Our votes come from 13 of the second study's 29 states. 63 of them lie outside its states or years; without them the figure for years 5 to 8 is the same.

Added after the results were visible: the second study's method on our votes. First parts of it, changed one step at a time, then its full equation, which also has terms for every other bond vote of the same district. Percent, unless index points are named.

The full equation finds the published gain on our votes too, but all of it hangs on Los Angeles. The method counts pupils, so this one district holds a tenth of the weight. It passed four bonds from 2002 to 2008, none of them close, and its home prices rose 40% from 2002 to 2010, against about 14% in the other districts of California. Without it the gain is gone. The intervals with Los Angeles in are too narrow: when a reviewer swapped the price histories of similar districts, so that there was nothing to find, 44 of 54 results looked significant with Los Angeles in and 3 of 60 without. The authors write that their own estimates also hold without weights; on our votes the gain does not. We have not tested this on the study's own data.

| Recipe | Three years before | Years 1 to 4 | Years 5 to 8 |
| --- | --- | --- | --- |
| theirs, but without the terms for a district's other votes | +0.6 (−0.7 to +1.9) | −0.4 (−2.3 to +1.6) | −2.7 (−5.6 to +0.3) |
| the same, with prices in index points (1995 = 100) | +0.1 (−3.4 to +3.5) | −0.5 (−5.4 to +4.4) | −6.4 (−14.4 to +1.7) |
| the same, every vote counting alike | +0.5 (−0.2 to +1.2) | −0.2 (−1.2 to +0.8) | −0.7 (−2.2 to +0.9) |
| the same, with a line on each side | +0.7 (−0.8 to +2.2) | +1.7 (−0.7 to +4.1) | −0.4 (−4.3 to +3.4) |
| the same, with all losers | +0.4 (−0.4 to +1.2) | −0.9 (−2.0 to +0.1) | −1.1 (−2.7 to +0.5) |
| ours (votes within 10 points), but only losers that pass no bond in ten years | +1.0 (−0.5 to +2.6) | +0.2 (−2.0 to +2.3) | −0.9 (−3.7 to +1.8) |
| ours (votes within 10 points), but weighted by enrollment | +1.0 (0.0 to +2.0) | −1.7 (−3.5 to 0.0) | −2.6 (−5.0 to −0.2) |
| ours (votes within 10 points) | +0.4 (−0.2 to +1.0) | −0.5 (−1.4 to +0.4) | −0.8 (−2.1 to +0.4) |
| their full equation | +0.5 (−1.2 to +2.2) | +2.3 (0.0 to +4.6) | +4.8 (+1.2 to +8.4) |
| their full equation, without Los Angeles | −0.3 (−2.0 to +1.4) | −0.7 (−2.2 to +0.7) | −1.0 (−2.9 to +0.9) |
| their full equation, every district counting alike | −0.5 (−1.4 to +0.5) | −0.3 (−1.1 to +0.6) | −0.9 (−2.1 to +0.2) |
| their full equation, without any one of the 25 next largest districts: lowest |  |  | +4.4 |
| their full equation, without any one of the 25 next largest districts: highest |  |  | +5.1 |
| their full equation, votes dated by school year | −1.0 (−2.6 to +0.6) | +1.4 (−0.6 to +3.4) | +2.8 (−0.2 to +5.9) |
| their full equation, without Los Angeles, votes dated by school year | −1.1 (−2.7 to +0.5) | −1.4 (−2.8 to +0.1) | −2.7 (−4.6 to −0.7) |
| their full equation, every district counting alike, votes dated by school year | −0.5 (−1.4 to +0.5) | −0.5 (−1.4 to +0.4) | −1.4 (−2.5 to −0.2) |

## Can look-alike towns replace close votes?

The same question answered without vote counts. The gap is the method's answer less the close-vote answer on the same votes. The fair gap allows for the money that losing towns get from other votes. Two rows decide: on home values with basic matching, the twins who voted no (every place) and the twins who had not asked (yes-towns).

| Outcome | Method | Votes | Answer | 95% interval | Its own test before the vote | Gap | Fair gap | In words | Votes used |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Home values, 3 years | close votes (the benchmark) | every place | +0.2% | −0.4% to +1.1% |  |  |  |  |  |
| Home values, 3 years | naive: yes against no | every place | +0.6% | +0.3% to +0.8% | −0.3% to +0.1% | +0.3% (−0.5% to +1.0%) | +0.2% (−0.9% to +1.1%) | agrees with the close votes | 25,657 |
| Home values, 3 years | close votes, on the votes that basic matching can use | every place | +0.1% | −0.7% to +1.1% |  |  |  |  |  |
| Home values, 3 years | naive, on the votes that basic matching can use | every place | +0.1% | −0.2% to +0.4% | −0.1% to +0.3% | 0.0% (−1.0% to +0.8%) | 0.0% (−1.3% to +1.0%) | agrees with the close votes | 15,585 |
| Home values, 3 years | twins who voted no, basic matching | every place | +0.2% | −0.1% to +0.5% | −0.1% to +0.4% | +0.1% (−0.9% to +0.9%) | +0.1% (−1.1% to +1.1%) | agrees with the close votes | 5,761 |
| Home values, 3 years | twins who voted no, basic matching, close votes only | every place | +0.1% | −0.5% to +0.6% | −0.5% to +0.3% | 0.0% (−1.0% to +0.8%) | 0.0% (−1.0% to +0.8%) | agrees with the close votes | 1,168 |
| Home values, 3 years | close votes, on the votes that rich matching can use | every place | +0.1% | −0.7% to +1.1% |  |  |  |  |  |
| Home values, 3 years | twins who voted no, rich matching | every place | +0.2% | −0.2% to +0.5% | −0.3% to +0.1% | +0.1% (−1.0% to +0.9%) | +0.1% (−1.1% to +1.0%) | agrees with the close votes | 3,673 |
| Home values, 3 years | twins who voted no, rich matching, close votes only | every place | +0.9% | +0.3% to +1.4% | −0.6% to +0.2% | +0.8% (−0.3% to +1.6%) | +0.8% (−0.2% to +1.6%) | too imprecise to tell | 801 |
| Home values, 3 years | close votes (the benchmark) | places where the list of votes is complete | +0.3% | −0.9% to +1.6% |  |  |  |  |  |
| Home values, 3 years | naive: yes against no | places where the list of votes is complete | +0.2% | −0.1% to +0.6% | −0.2% to +0.2% | −0.1% (−1.4% to +1.1%) | −0.2% (−2.2% to +1.5%) | too imprecise to tell | 14,226 |
| Home values, 3 years | close votes, on the votes that basic matching can use | places where the list of votes is complete | −0.1% | −1.3% to +1.3% |  |  |  |  |  |
| Home values, 3 years | naive, on the votes that basic matching can use | places where the list of votes is complete | 0.0% | −0.4% to +0.4% | −0.1% to +0.6% | +0.1% (−1.3% to +1.3%) | +0.2% (−1.9% to +1.9%) | too imprecise to tell | 8,579 |
| Home values, 3 years | twins who voted no, basic matching | places where the list of votes is complete | +0.2% | −0.2% to +0.7% | −0.1% to +0.7% | +0.4% (−1.1% to +1.5%) | +0.4% (−1.5% to +2.0%) | too imprecise to tell | 3,567 |
| Home values, 3 years | twins who voted no, basic matching, close votes only | places where the list of votes is complete | −0.2% | −0.9% to +0.5% | −0.7% to +0.3% | 0.0% (−1.4% to +1.1%) | 0.0% (−1.5% to +1.1%) | too imprecise to tell | 783 |
| Home values, 3 years | close votes, on the votes that rich matching can use | places where the list of votes is complete | −0.1% | −1.3% to +1.3% |  |  |  |  |  |
| Home values, 3 years | twins who voted no, rich matching | places where the list of votes is complete | +0.1% | −0.3% to +0.6% | −0.4% to +0.3% | +0.3% (−1.2% to +1.5%) | +0.3% (−1.5% to +1.8%) | too imprecise to tell | 2,223 |
| Home values, 3 years | twins who voted no, rich matching, close votes only | places where the list of votes is complete | +0.5% | −0.1% to +1.2% | −0.7% to +0.1% | +0.7% (−0.8% to +1.9%) | +0.7% (−0.8% to +1.8%) | too imprecise to tell | 526 |
| Home values, 3 years | everybody who had not asked, no matching: yes-towns | places where the list of votes is complete | +0.5% | +0.2% to +0.9% | +0.2% to +0.7% | +0.7% (−0.8% to +1.8%) | +0.9% (−2.8% to +3.9%) | too imprecise to tell | 121,023 |
| Home values, 3 years | twins who had not asked, basic matching: yes-towns | places where the list of votes is complete | −0.1% | −0.4% to +0.2% | −0.1% to +0.3% | +0.1% (−1.4% to +1.2%) | +0.3% (−3.4% to +3.2%) | too imprecise to tell | 5,159 |
| Home values, 3 years | twins who had not asked, basic matching: narrow yes-towns | places where the list of votes is complete | −0.3% | −0.7% to +0.1% | −0.3% to +0.4% | −0.1% (−1.6% to +1.0%) | +0.1% (−3.6% to +3.0%) | too imprecise to tell | 1,323 |
| Home values, 3 years | twins who had not asked, basic matching: narrow no-towns (right answer: what their other wins bring) | places where the list of votes is complete | −0.1% | −0.6% to +0.4% | −0.2% to +0.5% |  | +0.1% (−2.0% to +1.9%) | too imprecise to tell | 1,196 |
| Home values, 3 years | twins who had not asked, basic matching: all no-towns (right answer: what their other wins bring) | places where the list of votes is complete | −0.1% | −0.5% to +0.3% | −0.2% to +0.3% |  | 0.0% (−1.6% to +1.3%) | too imprecise to tell | 2,999 |
| Home values, 3 years | twins who had not asked, rich matching: yes-towns | places where the list of votes is complete | +0.1% | −0.2% to +0.3% | −0.3% to +0.2% | +0.2% (−1.3% to +1.4%) | +0.4% (−3.3% to +3.4%) | too imprecise to tell | 4,629 |
| Home values, 3 years | twins who had not asked, rich matching: narrow yes-towns | places where the list of votes is complete | −0.1% | −0.6% to +0.3% | −0.4% to +0.3% | 0.0% (−1.4% to +1.2%) | +0.2% (−3.4% to +3.1%) | too imprecise to tell | 1,216 |
| Home values, 3 years | twins who had not asked, rich matching: narrow no-towns (right answer: what their other wins bring) | places where the list of votes is complete | −0.1% | −0.6% to +0.3% | −0.2% to +0.5% |  | +0.1% (−2.0% to +1.8%) | too imprecise to tell | 1,123 |
| Home values, 3 years | twins who had not asked, rich matching: all no-towns (right answer: what their other wins bring) | places where the list of votes is complete | −0.1% | −0.4% to +0.3% | −0.3% to +0.2% |  | +0.1% (−1.5% to +1.4%) | too imprecise to tell | 2,811 |
| Population, 5 years | close votes (the benchmark) | every place | 0.0% | −0.8% to +0.8% |  |  |  |  |  |
| Population, 5 years | naive: yes against no | every place | 0.0% | −0.4% to +0.3% | −0.1% to +0.2% | 0.0% (−0.8% to +0.8%) | 0.0% (−1.0% to +0.9%) | agrees with the close votes | 11,988 |
| Population, 5 years | close votes, on the votes that basic matching can use | every place | 0.0% | −0.8% to +0.7% |  |  |  |  |  |
| Population, 5 years | naive, on the votes that basic matching can use | every place | +0.1% | −0.3% to +0.5% | −0.1% to +0.2% | +0.1% (−0.7% to +1.0%) | +0.1% (−0.8% to +1.1%) | agrees with the close votes | 10,033 |
| Population, 5 years | twins who voted no, basic matching | every place | 0.0% | −0.2% to +0.2% | 0.0% to +0.2% | +0.1% (−0.7% to +0.9%) | +0.1% (−0.7% to +0.9%) | agrees with the close votes | 3,790 |
| Population, 5 years | twins who voted no, basic matching, close votes only | every place | +0.1% | −0.3% to +0.5% | −0.1% to +0.2% | +0.1% (−0.6% to +0.9%) | +0.1% (−0.6% to +0.9%) | agrees with the close votes | 614 |
| Population, 5 years | close votes, on the votes that rich matching can use | every place | 0.0% | −0.8% to +0.7% |  |  |  |  |  |
| Population, 5 years | twins who voted no, rich matching | every place | +0.1% | −0.1% to +0.3% | 0.0% to +0.1% | +0.1% (−0.6% to +1.0%) | +0.1% (−0.7% to +1.0%) | agrees with the close votes | 2,468 |
| Population, 5 years | twins who voted no, rich matching, close votes only | every place | +0.2% | −0.2% to +0.6% | −0.3% to +0.1% | +0.2% (−0.5% to +1.1%) | +0.2% (−0.6% to +1.1%) | agrees with the close votes | 408 |
| Population, 5 years | close votes (the benchmark) | places where the list of votes is complete | −0.7% | −2.1% to +0.6% |  |  |  |  |  |
| Population, 5 years | naive: yes against no | places where the list of votes is complete | 0.0% | −0.6% to +0.6% | −0.1% to +0.4% | +0.7% (−0.6% to +2.1%) | +0.8% (−0.7% to +2.5%) | too imprecise to tell | 4,021 |
| Population, 5 years | close votes, on the votes that basic matching can use | places where the list of votes is complete | −0.8% | −2.3% to +0.6% |  |  |  |  |  |
| Population, 5 years | naive, on the votes that basic matching can use | places where the list of votes is complete | −0.1% | −0.8% to +0.6% | −0.1% to +0.4% | +0.7% (−0.7% to +2.2%) | +0.8% (−0.8% to +2.7%) | too imprecise to tell | 3,394 |
| Population, 5 years | twins who voted no, basic matching | places where the list of votes is complete | −0.1% | −0.5% to +0.4% | −0.1% to +0.3% | +0.7% (−0.6% to +2.2%) | +0.8% (−0.7% to +2.5%) | too imprecise to tell | 1,461 |
| Population, 5 years | twins who voted no, basic matching, close votes only | places where the list of votes is complete | 0.0% | −0.9% to +0.9% | −0.4% to +0.4% | +0.8% (−0.6% to +2.3%) | +0.6% (−0.6% to +2.0%) | too imprecise to tell | 190 |
| Population, 5 years | close votes, on the votes that rich matching can use | places where the list of votes is complete | −0.8% | −2.3% to +0.6% |  |  |  |  |  |
| Population, 5 years | twins who voted no, rich matching | places where the list of votes is complete | +0.1% | −0.4% to +0.6% | 0.0% to +0.3% | +0.9% (−0.5% to +2.4%) | +1.0% (−0.5% to +2.6%) | too imprecise to tell | 853 |
| Population, 5 years | twins who voted no, rich matching, close votes only | places where the list of votes is complete | 0.0% | −1.3% to +1.3% | −0.4% to +0.4% | +0.8% (−0.8% to +2.6%) | +0.7% (−0.8% to +2.3%) | too imprecise to tell | 90 |
| Population, 5 years | everybody who had not asked, no matching: yes-towns | places where the list of votes is complete | +2.3% | +1.6% to +3.0% | +0.5% to +1.0% | +3.1% (+1.6% to +4.7%) | +4.0% (+1.0% to +7.3%) | biased, and its own check gave it away | 87,136 |
| Population, 5 years | twins who had not asked, basic matching: yes-towns | places where the list of votes is complete | +0.2% | −0.2% to +0.7% | −0.2% to 0.0% | +1.0% (−0.4% to +2.5%) | +1.9% (−1.0% to +5.0%) | too imprecise to tell | 2,240 |
| Population, 5 years | twins who had not asked, basic matching: narrow yes-towns | places where the list of votes is complete | +0.2% | −0.4% to +0.8% | −0.1% to +0.3% | +1.0% (−0.3% to +2.5%) | +1.9% (−0.9% to +4.9%) | too imprecise to tell | 399 |
| Population, 5 years | twins who had not asked, basic matching: narrow no-towns (right answer: what their other wins bring) | places where the list of votes is complete | +0.4% | −0.3% to +1.2% | −0.3% to +0.1% |  | +1.3% (−0.6% to +3.3%) | too imprecise to tell | 347 |
| Population, 5 years | twins who had not asked, basic matching: all no-towns (right answer: what their other wins bring) | places where the list of votes is complete | +0.2% | −0.3% to +0.7% | −0.4% to −0.1% |  | +0.9% (−0.5% to +2.4%) | too imprecise to tell | 997 |
| Population, 5 years | twins who had not asked, rich matching: yes-towns | places where the list of votes is complete | +0.3% | 0.0% to +0.7% | 0.0% to +0.2% | +1.1% (−0.3% to +2.6%) | +2.0% (−0.9% to +5.0%) | too imprecise to tell | 1,956 |
| Population, 5 years | twins who had not asked, rich matching: narrow yes-towns | places where the list of votes is complete | +0.2% | −0.4% to +0.8% | +0.1% to +0.4% | +0.9% (−0.4% to +2.4%) | +1.8% (−1.0% to +4.9%) | too imprecise to tell | 353 |
| Population, 5 years | twins who had not asked, rich matching: narrow no-towns (right answer: what their other wins bring) | places where the list of votes is complete | −0.2% | −0.8% to +0.3% | −0.3% to +0.1% |  | +0.6% (−1.1% to +2.3%) | too imprecise to tell | 319 |
| Population, 5 years | twins who had not asked, rich matching: all no-towns (right answer: what their other wins bring) | places where the list of votes is complete | 0.0% | −0.4% to +0.4% | −0.3% to 0.0% |  | +0.6% (−0.6% to +1.9%) | too imprecise to tell | 908 |

The rows without matching on the votes that matching can use, and all gaps of rows without matching, were added after the results were visible. For home values the comparison without any matching comes as close as the one with matching, so this test cannot tell a careful method from a careless one.

### A harder test: what a school bond does

*Added after the results were visible.* Exploratory. Home values were an easy test, because the right answer is near zero. Here the right answer is large for some outcomes and near zero for others. The rules stand in `src/closecalls/look_alike_schools.py` and were committed before the first run on real votes, but after a reviewer had looked at similar outcomes. In percent of the budget; pupils in percent.

Every state:

| Outcome | Close votes | All districts that voted no | Twins that voted no | Twins that voted no, votes within 5 points |
| --- | --- | --- | --- | --- |
| New borrowing, years 0 to 3 | +8.0 (+3.1 to +11.7) | +12.4 (+11.4 to +13.4) | +12.2 (+10.8 to +13.6) | +11.9 (+9.4 to +14.4) |
| Building and equipment, years 1 to 3 | +13.9 (+9.6 to +17.4) | +17.7 (+16.7 to +18.7) | +17.1 (+15.8 to +18.4) | +17.2 (+14.8 to +19.6) |
| Debt outstanding, years 1 to 3 | +36.4 (+25.9 to +46.1) | +47.2 (+44.6 to +49.9) | +45.0 (+41.6 to +48.5) | +44.4 (+38.3 to +50.6) |
| Total spending, years 1 to 3 | +15.8 (+10.8 to +20.1) | +21.6 (+20.4 to +22.8) | +20.5 (+19.0 to +22.0) | +19.8 (+17.1 to +22.5) |
| Local tax revenue, years 1 to 3 | +2.2 (+1.1 to +3.1) | +3.1 (+2.8 to +3.4) | +2.6 (+2.2 to +3.0) | +2.8 (+2.2 to +3.3) |
| State aid, years 1 to 3 | +0.4 (−1.5 to +1.8) | +2.7 (+2.2 to +3.2) | +2.2 (+1.7 to +2.7) | +2.6 (+1.6 to +3.6) |
| Running costs, years 1 to 3 | −0.4 (−1.8 to +0.7) | +1.4 (+1.1 to +1.8) | +1.1 (+0.8 to +1.5) | +0.5 (−0.1 to +1.1) |
| Pupils, 3 years | −0.2 (−1.9 to +1.1) | +1.9 (+1.4 to +2.3) | +1.3 (+0.9 to +1.7) | +1.1 (+0.4 to +1.8) |

States with complete lists:

| Outcome | Close votes | All districts that voted no | Twins that voted no | Twins that voted no, votes within 5 points | All districts that had not asked | Twins that had not asked | Twins that had not asked, votes within 5 points |
| --- | --- | --- | --- | --- | --- | --- | --- |
| New borrowing, years 0 to 3 | +8.5 (+2.7 to +12.8) | +12.9 (+11.8 to +14.1) | +12.6 (+11.0 to +14.2) | +13.5 (+10.5 to +16.5) | +22.7 (+21.9 to +23.5) | +23.5 (+22.5 to +24.5) | +25.8 (+24.1 to +27.5) |
| Building and equipment, years 1 to 3 | +14.4 (+9.7 to +18.8) | +17.6 (+16.5 to +18.7) | +17.3 (+15.9 to +18.8) | +18.4 (+15.5 to +21.3) | +24.6 (+23.8 to +25.5) | +25.8 (+24.7 to +27.0) | +29.7 (+28.0 to +31.4) |
| Debt outstanding, years 1 to 3 | +36.6 (+24.3 to +46.2) | +47.6 (+44.6 to +50.7) | +45.3 (+41.3 to +49.2) | +46.4 (+39.1 to +53.7) | +73.4 (+71.2 to +75.7) | +73.6 (+70.6 to +76.6) | +84.9 (+80.4 to +89.4) |
| Total spending, years 1 to 3 | +16.3 (+10.9 to +21.1) | +21.3 (+20.0 to +22.6) | +20.6 (+18.9 to +22.3) | +20.9 (+17.7 to +24.1) | +30.0 (+28.9 to +31.0) | +30.2 (+28.9 to +31.5) | +34.2 (+32.2 to +36.1) |
| Local tax revenue, years 1 to 3 | +2.2 (+1.0 to +3.2) | +2.9 (+2.6 to +3.3) | +2.5 (+2.0 to +2.9) | +2.8 (+2.1 to +3.4) | +4.7 (+4.4 to +5.0) | +4.5 (+4.2 to +4.8) | +4.7 (+4.3 to +5.1) |
| State aid, years 1 to 3 | +0.3 (−1.9 to +1.9) | +2.5 (+2.0 to +3.0) | +2.0 (+1.5 to +2.6) | +2.7 (+1.6 to +3.9) | +2.6 (+2.2 to +3.0) | +2.0 (+1.6 to +2.4) | +2.9 (+2.2 to +3.6) |
| Running costs, years 1 to 3 | −0.3 (−1.8 to +1.0) | +1.4 (+1.0 to +1.8) | +1.2 (+0.8 to +1.6) | +0.5 (−0.2 to +1.2) | +2.8 (+2.4 to +3.1) | +1.4 (+1.1 to +1.7) | +1.3 (+0.9 to +1.8) |
| Pupils, 3 years | 0.0 (−1.9 to +1.5) | +1.7 (+1.3 to +2.2) | +1.2 (+0.7 to +1.7) | +1.2 (+0.4 to +2.0) | +3.3 (+2.9 to +3.8) | +1.9 (+1.6 to +2.2) | +2.0 (+1.5 to +2.6) |

The rows that decide, twins against close votes. The fair gap allows for losers that get money from another vote; the truth lies between the two.

| Outcome | Gap | Fair gap | Gap it could see | In words: the look-alike answer is |
| --- | --- | --- | --- | --- |
| New borrowing, years 0 to 3 | +3.9 (+0.1 to +8.9) | +1.4 (−3.3 to +7.8) | 7.9 | no clear difference |
| Building and equipment, years 1 to 3 | +3.3 (−0.3 to +7.7) | +0.1 (−4.3 to +5.3) | 6.8 | no clear difference |
| Debt outstanding, years 1 to 3 | +8.0 (−1.5 to +18.4) | −0.9 (−12.4 to +11.6) | 17.2 | no clear difference |
| Total spending, years 1 to 3 | +4.0 (−0.3 to +9.1) | +0.2 (−5.0 to +6.3) | 8.1 | no clear difference |
| Local tax revenue, years 1 to 3 | +0.6 (−0.3 to +1.7) | +0.1 (−1.1 to +1.4) | 1.8 | no clear difference |
| State aid, years 1 to 3 | +2.2 (+0.7 to +4.2) | +2.1 (+0.3 to +4.5) | 2.9 | too high |
| Running costs, years 1 to 3 | +1.0 (−0.2 to +2.4) | +1.1 (−0.3 to +2.8) | 2.2 | no clear difference |
| Pupils, 3 years | +1.4 (0.0 to +3.0) | +1.4 (−0.2 to +3.5) | 2.7 | no clear difference |

## Exploratory

Leads at most, never findings. Of the 21 lines about the years after the vote, 0 have p < 0.05; luck alone would give about 1.

| Question | Outcome | When | Effect | 95% interval | p | Smallest effect it could see | Usual level |
| --- | --- | --- | --- | --- | --- | --- | --- |
| open space | Home values, percent | year 3 | −0.35 | −3.37 to +3.70 | 0.927 | 5.1 |  |
| open space | Home values, percent | year 5 | −1.11 | −4.85 to +3.69 | 0.790 | 6.1 |  |
| open space | Home values, percent | before the vote | −0.58 | −2.89 to +1.56 | 0.557 | 3.2 |  |
| open space | Homes permitted per 1,000 people a year | years 1 to 3 | +0.36 | −1.85 to +2.90 | 0.665 | 3.4 | 7.7 |
| open space | Homes permitted per 1,000 people a year | years 4 to 6 | +0.96 | −1.95 to +4.81 | 0.407 | 4.8 | 7.7 |
| open space | Homes permitted per 1,000 people a year | before the vote | +2.25 | +0.36 to +4.89 | 0.023 | 3.2 | 7.7 |
| open space | Population, percent | year 5 | −2.47 | −7.46 to +0.82 | 0.116 | 5.9 |  |
| open space | Population, percent | before the vote | −0.22 | −1.42 to +1.16 | 0.847 | 1.8 |  |
| school budget | Home values, percent | year 3 | +1.31 | −0.86 to +4.31 | 0.191 | 3.7 |  |
| school budget | Home values, percent | year 5 | +0.50 | −1.95 to +3.55 | 0.568 | 3.9 |  |
| school budget | Home values, percent | before the vote | −0.77 | −2.87 to +0.90 | 0.306 | 2.7 |  |
| school budget | School spending, percent of the budget | years 1 to 3 | +0.89 | −2.82 to +4.80 | 0.610 | 5.4 |  |
| school budget | School spending, percent of the budget | before the vote | −1.67 | −4.64 to +0.44 | 0.105 | 3.6 |  |
| school budget | School taxes, percent of the budget | years 1 to 3 | +0.49 | −0.95 to +1.62 | 0.611 | 1.8 |  |
| school budget | School taxes, percent of the budget | before the vote | −0.24 | −0.64 to +0.19 | 0.292 | 0.6 |  |
| school budget | Pupils per teacher | years 1 to 3 | −0.02 | −0.25 to +0.20 | 0.825 | 0.3 |  |
| school budget | Pupils, percent | year 3 | +1.41 | −1.00 to +4.03 | 0.237 | 3.6 |  |
| school budget | Pupils, percent | before the vote | +0.31 | −0.94 to +1.89 | 0.514 | 2.0 |  |
| land use | Homes permitted per 1,000 people a year | years 1 to 3 | −1.41 | −4.85 to +1.84 | 0.377 | 4.8 | 4.3 |
| land use | Homes permitted per 1,000 people a year | years 4 to 6 | −1.50 | −6.47 to +3.80 | 0.611 | 7.3 | 4.3 |
| land use | Homes permitted per 1,000 people a year | before the vote | +0.70 | −1.41 to +2.96 | 0.487 | 3.1 | 4.3 |
| land use | Home values, percent | year 3 | +4.94 | −7.79 to +24.68 | 0.308 | 23.2 |  |
| land use | Home values, percent | year 5 | +2.70 | −13.09 to +27.11 | 0.494 | 28.7 |  |
| land use | Home values, percent | before the vote | −6.16 | −16.25 to +1.67 | 0.111 | 12.8 |  |
| land use | Population, percent | year 5 | +1.72 | −6.16 to +10.01 | 0.641 | 11.5 |  |
| land use | Population, percent | before the vote | −0.78 | −3.37 to +1.77 | 0.542 | 3.7 |  |
| land use, rules for the whole place | Homes permitted per 1,000 people a year | years 1 to 3 | −1.55 | −5.85 to +2.03 | 0.342 | 5.6 | 5.0 |
| land use, rules for the whole place | Homes permitted per 1,000 people a year | years 4 to 6 | −2.46 | −8.87 to +3.55 | 0.401 | 8.9 | 5.0 |
| land use, rules for the whole place | Homes permitted per 1,000 people a year | before the vote | +0.59 | −1.91 to +2.92 | 0.680 | 3.4 | 5.0 |
| land use, rules for the whole place | Population, percent | year 5 | +3.90 | −4.31 to +12.62 | 0.336 | 12.1 |  |
| land use, rules for the whole place | Population, percent | before the vote | −1.44 | −4.87 to +1.32 | 0.261 | 4.4 |  |
| alcohol | Deaths in crashes with a drinker, per 100,000 people a year | years 1 to 5 | −0.14 | −4.01 to +4.66 | 0.883 | 6.2 | 5.9 |
| alcohol | All road deaths, per 100,000 people a year | years 1 to 5 | −1.80 | −7.84 to +5.51 | 0.733 | 9.5 | 14.4 |
| alcohol | Deaths in crashes with a drinker, per 100,000 people a year | before the vote | +0.26 | −3.09 to +3.50 | 0.903 | 4.7 | 5.9 |
| alcohol | All road deaths, per 100,000 people a year | before the vote | +0.71 | −6.45 to +7.02 | 0.934 | 9.6 | 14.4 |

## Whose votes these are

Share of the weight inside the primary estimate.

| By | Group | Share | Votes |
| --- | --- | --- | --- |
| State | Ohio | 32% | 3,407 |
| State | California | 18% | 2,093 |
| State | Wisconsin | 10% | 1,441 |
| State | Michigan | 8% | 1,041 |
| State | Washington | 7% | 766 |
| State | Texas | 5% | 874 |
| State | Oregon | 3% | 375 |
| State | Colorado | 3% | 395 |
| State | Massachusetts | 2% | 302 |
| State | New Jersey | 2% | 212 |
| State | Minnesota | 2% | 276 |
| State | Louisiana | 2% | 226 |
| Government | school district | 63% | 7,551 |
| Government | municipality | 23% | 2,976 |
| Government | township | 8% | 854 |
| Government | county | 7% | 829 |
| Home value index | federal index by census tract | 84% | 10,057 |
| Home value index | Zillow by city | 16% | 2,153 |
| Purpose | schools | 64% | 7,705 |
| Purpose | parks culture | 10% | 1,247 |
| Purpose | public safety | 8% | 945 |
| Purpose | general | 8% | 935 |
| Purpose | roads | 4% | 566 |
| Purpose | unknown | 3% | 412 |
| Purpose | health | 1% | 134 |
| Purpose | other | 1% | 168 |
| Kind of measure | bond | 46% | 5,941 |
| Kind of measure | property tax | 32% | 3,553 |
| Kind of measure | sales tax | 7% | 805 |
| Kind of measure | levy limit override | 6% | 829 |
| Kind of measure | income tax | 5% | 530 |
| Kind of measure | other tax | 4% | 460 |
| Percent needed | 50.0 | 81% | 10,141 |
| Percent needed | 66.7 | 9% | 960 |
| Percent needed | 55.0 | 6% | 641 |
| Percent needed | 60.0 | 4% | 468 |
| How often | places with new-money votes on three or more days on file | 82% | 10,011 |
| How often | no new-money vote in the three years before | 60% | 7,321 |
