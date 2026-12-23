# Results

*Written by `python -m closecalls.report` from the tables in `data/results/real`. The rules and the words were fixed in [`deviations.md`](deviations.md) before any result was seen. An effect is the jump at the line between places that narrowly said yes and places that narrowly said no; intervals are 95%.*

## The one primary number

There is no clear effect of narrowly passing a new tax or bond on home values three years later: +0.2% (95% interval −0.4% to +1.1%).

The sample is 36,199 votes on new or increased taxes and bonds in 9,347 governments of 44 states; 10,107 of them ended within 5 points of the line.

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

Permits are homes per 1,000 people and year.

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

## Second tries

Of places that lost by less than 2 points, 66% asked for new money again within three years and 50% won. Winning this vote rather than losing it adds 0.47 measures won within three years.

What places do after losing by less than 5 points (a description, not an experiment):

| Places | What | Value | Cases |
| --- | --- | --- | --- |
| all | share that ask again within 3 years | 63% | 3,657 |
| all | share that ask again within one year | 46% | 3,657 |
| all | share that win the next question within 3 years | 36% | 3,657 |
| all | months until the next question, median | 8.0 months | 2,315 |
| all | share of second tries that win | 56% | 2,315 |
| all | points gained at the second try, average | 3.9 points | 2,315 |
| all | request smaller: share of second tries | 22% | 503 |
| all | request smaller: share that win | 60% | 503 |
| all | request the same: share of second tries | 36% | 836 |
| all | request the same: share that win | 50% | 836 |
| all | request larger: share of second tries | 19% | 429 |
| all | request larger: share that win | 61% | 429 |
| all | request size not known: share of second tries | 24% | 547 |
| all | request size not known: share that win | 60% | 547 |
| all | second try within 6 months: share that win | 52% | 873 |
| all | second try 6 to 12 months: share that win | 57% | 802 |
| all | second try later: share that win | 62% | 640 |
| school districts | share that ask again within 3 years | 78% | 2,295 |
| school districts | share that ask again within one year | 59% | 2,295 |
| school districts | share that win the next question within 3 years | 43% | 2,295 |
| school districts | months until the next question, median | 6.9 months | 1,787 |
| school districts | share of second tries that win | 55% | 1,787 |
| school districts | points gained at the second try, average | 3.5 points | 1,787 |
| school districts | request smaller: share of second tries | 24% | 428 |
| school districts | request smaller: share that win | 61% | 428 |
| school districts | request the same: share of second tries | 35% | 623 |
| school districts | request the same: share that win | 48% | 623 |
| school districts | request larger: share of second tries | 21% | 378 |
| school districts | request larger: share that win | 62% | 378 |
| school districts | request size not known: share of second tries | 20% | 358 |
| school districts | request size not known: share that win | 56% | 358 |
| school districts | second try within 6 months: share that win | 51% | 747 |
| school districts | second try 6 to 12 months: share that win | 57% | 600 |
| school districts | second try later: share that win | 61% | 440 |

## Against two published studies

In percent of home values. The first study compares narrow winners with all narrow losers, as we do. The second leaves out every loser that passes a bond in the next ten years, so its figures are not like for like.

| Study | When | Published | Here | 95% interval | p of the gap |
| --- | --- | --- | --- | --- | --- |
| Cellini, Ferreira and Rothstein (2008), California, 1987-2006 | year 3 | +5.8 | +0.9 | −6.3 to +8.2 | 0.26 |
| Cellini, Ferreira and Rothstein (2008), California, 1987-2006 | years 1 to 6 | +4.1 | −1.0 | −8.0 to +5.3 | 0.22 |
| Biasi, Lafortune and Schoenholzer (2024), 29 states, 1990-2017 | years 1 to 4 | +1.4 | −0.5 | −1.9 to +0.8 | 0.07 |
| Biasi, Lafortune and Schoenholzer (2024), 29 states, 1990-2017 | years 5 to 8 | +4.2 | −1.0 | −3.0 to +0.8 | under 0.01 |

Added after the results were visible: the second study's recipe on our votes, changed one step at a time. Percent, unless index points are named.

| Recipe | Three years before | Years 1 to 4 | Years 5 to 8 |
| --- | --- | --- | --- |
| theirs, as near as our data allow | +0.4 (−0.8 to +1.7) | −0.6 (−2.4 to +1.3) | −2.8 (−5.6 to 0.0) |
| theirs, in all our states | +0.4 (−0.8 to +1.7) | −0.6 (−2.4 to +1.3) | −2.8 (−5.5 to 0.0) |
| theirs, with prices in index points (1995 = 100) | −0.1 (−3.5 to +3.2) | −0.8 (−5.5 to +4.0) | −6.7 (−14.4 to +1.1) |
| theirs, every vote counting alike | +0.5 (−0.2 to +1.1) | −0.2 (−1.2 to +0.8) | −0.7 (−2.2 to +0.8) |
| theirs, with a line on each side | +0.4 (−1.0 to +1.8) | +1.2 (−1.0 to +3.5) | −0.8 (−4.4 to +2.7) |
| theirs, with all losers | +0.4 (−0.4 to +1.2) | −1.0 (−2.0 to +0.1) | −1.1 (−2.7 to +0.5) |
| ours (votes within 10 points), but only losers that pass no bond in ten years | +0.8 (−0.6 to +2.2) | −0.1 (−2.0 to +1.9) | −1.2 (−3.8 to +1.3) |
| ours (votes within 10 points), but weighted by enrollment | +1.0 (0.0 to +2.0) | −1.7 (−3.5 to 0.0) | −2.6 (−5.0 to −0.2) |
| ours (votes within 10 points) | +0.4 (−0.2 to +1.1) | −0.5 (−1.4 to +0.4) | −0.8 (−2.1 to +0.4) |

## Can look-alike towns replace close votes?

The same question answered without vote counts. The gap is the method's answer less the close-vote answer on the same votes. The fair gap allows for the money that losing towns get from other votes. Two rows decide: on home values with basic matching, the twins who voted no (every place) and the twins who had not asked (yes-towns).

| Outcome | Method | Votes | Answer | 95% interval | Its own test before the vote | Gap | Fair gap | In words | Towns used |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Home values, 3 years | close votes (the benchmark) | every place | +0.2% | −0.4% to +1.1% |  |  |  |  |  |
| Home values, 3 years | naive: yes against no | every place | +0.6% | +0.3% to +0.8% |  |  |  |  | 25,657 |
| Home values, 3 years | close votes, on the votes that basic matching can use | every place | +0.1% | −0.7% to +1.1% |  |  |  |  |  |
| Home values, 3 years | twins who voted no, basic matching | every place | +0.2% | −0.1% to +0.5% | −0.1% to +0.4% | +0.1% (−0.9% to +0.9%) | +0.1% (−1.1% to +1.1%) | agrees with the close votes | 5,761 |
| Home values, 3 years | twins who voted no, basic matching, close votes only | every place | +0.1% | −0.5% to +0.6% | −0.5% to +0.3% | 0.0% (−1.0% to +0.8%) | 0.0% (−1.0% to +0.8%) | agrees with the close votes | 1,168 |
| Home values, 3 years | close votes, on the votes that rich matching can use | every place | +0.1% | −0.7% to +1.1% |  |  |  |  |  |
| Home values, 3 years | twins who voted no, rich matching | every place | +0.2% | −0.2% to +0.5% | −0.3% to +0.1% | +0.1% (−1.0% to +0.9%) | +0.1% (−1.1% to +1.0%) | agrees with the close votes | 3,673 |
| Home values, 3 years | twins who voted no, rich matching, close votes only | every place | +0.9% | +0.3% to +1.4% | −0.6% to +0.2% | +0.8% (−0.3% to +1.6%) | +0.8% (−0.2% to +1.6%) | too imprecise to tell | 801 |
| Home values, 3 years | close votes (the benchmark) | places where the list of votes is complete | +0.3% | −0.9% to +1.6% |  |  |  |  |  |
| Home values, 3 years | naive: yes against no | places where the list of votes is complete | +0.2% | −0.1% to +0.6% |  |  |  |  | 14,226 |
| Home values, 3 years | close votes, on the votes that basic matching can use | places where the list of votes is complete | −0.1% | −1.3% to +1.3% |  |  |  |  |  |
| Home values, 3 years | twins who voted no, basic matching | places where the list of votes is complete | +0.2% | −0.2% to +0.7% | −0.1% to +0.7% | +0.4% (−1.1% to +1.5%) | +0.4% (−1.5% to +2.0%) | too imprecise to tell | 3,567 |
| Home values, 3 years | twins who voted no, basic matching, close votes only | places where the list of votes is complete | −0.2% | −0.9% to +0.5% | −0.7% to +0.3% | 0.0% (−1.4% to +1.1%) | 0.0% (−1.5% to +1.1%) | too imprecise to tell | 783 |
| Home values, 3 years | close votes, on the votes that rich matching can use | places where the list of votes is complete | −0.1% | −1.3% to +1.3% |  |  |  |  |  |
| Home values, 3 years | twins who voted no, rich matching | places where the list of votes is complete | +0.1% | −0.3% to +0.6% | −0.4% to +0.3% | +0.3% (−1.2% to +1.5%) | +0.3% (−1.5% to +1.8%) | too imprecise to tell | 2,223 |
| Home values, 3 years | twins who voted no, rich matching, close votes only | places where the list of votes is complete | +0.5% | −0.1% to +1.2% | −0.7% to +0.1% | +0.7% (−0.8% to +1.9%) | +0.7% (−0.8% to +1.8%) | too imprecise to tell | 526 |
| Home values, 3 years | twins who had not asked, basic matching: yes-towns | places where the list of votes is complete | −0.1% | −0.4% to +0.2% | −0.1% to +0.3% | +0.1% (−1.4% to +1.2%) | +0.3% (−3.4% to +3.2%) | too imprecise to tell | 5,159 |
| Home values, 3 years | twins who had not asked, basic matching: narrow yes-towns | places where the list of votes is complete | −0.3% | −0.7% to +0.1% | −0.3% to +0.4% | −0.1% (−1.6% to +1.0%) | +0.1% (−3.6% to +3.0%) | too imprecise to tell | 1,323 |
| Home values, 3 years | twins who had not asked, basic matching: narrow no-towns (right answer: `expected`, what their other wins bring) | places where the list of votes is complete | −0.1% | −0.6% to +0.4% | −0.2% to +0.5% |  | +0.1% (−2.0% to +1.9%) | too imprecise to tell | 1,196 |
| Home values, 3 years | twins who had not asked, basic matching: all no-towns (right answer: `expected`, what their other wins bring) | places where the list of votes is complete | −0.1% | −0.5% to +0.3% | −0.2% to +0.3% |  | 0.0% (−1.6% to +1.3%) | too imprecise to tell | 2,999 |
| Home values, 3 years | twins who had not asked, rich matching: yes-towns | places where the list of votes is complete | +0.1% | −0.2% to +0.3% | −0.3% to +0.2% | +0.2% (−1.3% to +1.4%) | +0.4% (−3.3% to +3.4%) | too imprecise to tell | 4,629 |
| Home values, 3 years | twins who had not asked, rich matching: narrow yes-towns | places where the list of votes is complete | −0.1% | −0.6% to +0.3% | −0.4% to +0.3% | 0.0% (−1.4% to +1.2%) | +0.2% (−3.4% to +3.1%) | too imprecise to tell | 1,216 |
| Home values, 3 years | twins who had not asked, rich matching: narrow no-towns (right answer: `expected`, what their other wins bring) | places where the list of votes is complete | −0.1% | −0.6% to +0.3% | −0.2% to +0.5% |  | +0.1% (−2.0% to +1.8%) | too imprecise to tell | 1,123 |
| Home values, 3 years | twins who had not asked, rich matching: all no-towns (right answer: `expected`, what their other wins bring) | places where the list of votes is complete | −0.1% | −0.4% to +0.3% | −0.3% to +0.2% |  | +0.1% (−1.5% to +1.4%) | too imprecise to tell | 2,811 |
| Population, 5 years | close votes (the benchmark) | every place | 0.0% | −0.8% to +0.8% |  |  |  |  |  |
| Population, 5 years | naive: yes against no | every place | 0.0% | −0.4% to +0.3% |  |  |  |  | 11,988 |
| Population, 5 years | close votes, on the votes that basic matching can use | every place | 0.0% | −0.8% to +0.7% |  |  |  |  |  |
| Population, 5 years | twins who voted no, basic matching | every place | 0.0% | −0.2% to +0.2% | 0.0% to +0.2% | +0.1% (−0.7% to +0.9%) | +0.1% (−0.7% to +0.9%) | agrees with the close votes | 3,790 |
| Population, 5 years | twins who voted no, basic matching, close votes only | every place | +0.1% | −0.3% to +0.5% | −0.1% to +0.2% | +0.1% (−0.6% to +0.9%) | +0.1% (−0.6% to +0.9%) | agrees with the close votes | 614 |
| Population, 5 years | close votes, on the votes that rich matching can use | every place | 0.0% | −0.8% to +0.7% |  |  |  |  |  |
| Population, 5 years | twins who voted no, rich matching | every place | +0.1% | −0.1% to +0.3% | 0.0% to +0.1% | +0.1% (−0.6% to +1.0%) | +0.1% (−0.7% to +1.0%) | agrees with the close votes | 2,468 |
| Population, 5 years | twins who voted no, rich matching, close votes only | every place | +0.2% | −0.2% to +0.6% | −0.3% to +0.1% | +0.2% (−0.5% to +1.1%) | +0.2% (−0.6% to +1.1%) | agrees with the close votes | 408 |
| Population, 5 years | close votes (the benchmark) | places where the list of votes is complete | −0.7% | −2.1% to +0.6% |  |  |  |  |  |
| Population, 5 years | naive: yes against no | places where the list of votes is complete | 0.0% | −0.6% to +0.6% |  |  |  |  | 4,021 |
| Population, 5 years | close votes, on the votes that basic matching can use | places where the list of votes is complete | −0.8% | −2.3% to +0.6% |  |  |  |  |  |
| Population, 5 years | twins who voted no, basic matching | places where the list of votes is complete | −0.1% | −0.5% to +0.4% | −0.1% to +0.3% | +0.7% (−0.6% to +2.2%) | +0.8% (−0.7% to +2.5%) | too imprecise to tell | 1,461 |
| Population, 5 years | twins who voted no, basic matching, close votes only | places where the list of votes is complete | 0.0% | −0.9% to +0.9% | −0.4% to +0.4% | +0.8% (−0.6% to +2.3%) | +0.6% (−0.6% to +2.0%) | too imprecise to tell | 190 |
| Population, 5 years | close votes, on the votes that rich matching can use | places where the list of votes is complete | −0.8% | −2.3% to +0.6% |  |  |  |  |  |
| Population, 5 years | twins who voted no, rich matching | places where the list of votes is complete | +0.1% | −0.4% to +0.6% | 0.0% to +0.3% | +0.9% (−0.5% to +2.4%) | +1.0% (−0.5% to +2.6%) | too imprecise to tell | 853 |
| Population, 5 years | twins who voted no, rich matching, close votes only | places where the list of votes is complete | 0.0% | −1.3% to +1.3% | −0.4% to +0.4% | +0.8% (−0.8% to +2.6%) | +0.7% (−0.8% to +2.3%) | too imprecise to tell | 90 |
| Population, 5 years | twins who had not asked, basic matching: yes-towns | places where the list of votes is complete | +0.2% | −0.2% to +0.7% | −0.2% to 0.0% | +1.0% (−0.4% to +2.5%) | +1.9% (−1.0% to +5.0%) | too imprecise to tell | 2,240 |
| Population, 5 years | twins who had not asked, basic matching: narrow yes-towns | places where the list of votes is complete | +0.2% | −0.4% to +0.8% | −0.1% to +0.3% | +1.0% (−0.3% to +2.5%) | +1.9% (−0.9% to +4.9%) | too imprecise to tell | 399 |
| Population, 5 years | twins who had not asked, basic matching: narrow no-towns (right answer: `expected`, what their other wins bring) | places where the list of votes is complete | +0.4% | −0.3% to +1.2% | −0.3% to +0.1% |  | +1.3% (−0.6% to +3.3%) | too imprecise to tell | 347 |
| Population, 5 years | twins who had not asked, basic matching: all no-towns (right answer: `expected`, what their other wins bring) | places where the list of votes is complete | +0.2% | −0.3% to +0.7% | −0.4% to −0.1% |  | +0.9% (−0.5% to +2.4%) | too imprecise to tell | 997 |
| Population, 5 years | twins who had not asked, rich matching: yes-towns | places where the list of votes is complete | +0.3% | 0.0% to +0.7% | 0.0% to +0.2% | +1.1% (−0.3% to +2.6%) | +2.0% (−0.9% to +5.0%) | too imprecise to tell | 1,956 |
| Population, 5 years | twins who had not asked, rich matching: narrow yes-towns | places where the list of votes is complete | +0.2% | −0.4% to +0.8% | +0.1% to +0.4% | +0.9% (−0.4% to +2.4%) | +1.8% (−1.0% to +4.9%) | too imprecise to tell | 353 |
| Population, 5 years | twins who had not asked, rich matching: narrow no-towns (right answer: `expected`, what their other wins bring) | places where the list of votes is complete | −0.2% | −0.8% to +0.3% | −0.3% to +0.1% |  | +0.6% (−1.1% to +2.3%) | too imprecise to tell | 319 |
| Population, 5 years | twins who had not asked, rich matching: all no-towns (right answer: `expected`, what their other wins bring) | places where the list of votes is complete | 0.0% | −0.4% to +0.4% | −0.3% to 0.0% |  | +0.6% (−0.6% to +1.9%) | too imprecise to tell | 908 |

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
| alcohol | Deaths in crashes with a drinker, per 100,000 people a year | years 1 to 5 | −0.14 | −4.01 to +4.67 | 0.882 | 6.2 | 5.9 |
| alcohol | All road deaths, per 100,000 people a year | years 1 to 5 | −1.81 | −7.87 to +5.50 | 0.729 | 9.5 | 14.4 |
| alcohol | Deaths in crashes with a drinker, per 100,000 people a year | before the vote | +0.26 | −3.09 to +3.50 | 0.903 | 4.7 | 5.9 |
| alcohol | All road deaths, per 100,000 people a year | before the vote | +0.75 | −6.41 to +7.06 | 0.924 | 9.6 | 14.4 |

## Whose votes these are

Share of the weight inside the primary estimate.

| By | Group | Share | Votes |
| --- | --- | --- | --- |
| state | OH | 32% | 3,407 |
| state | CA | 18% | 2,093 |
| state | WI | 10% | 1,441 |
| state | MI | 8% | 1,041 |
| state | WA | 7% | 766 |
| state | TX | 5% | 874 |
| state | OR | 3% | 375 |
| state | CO | 3% | 395 |
| state | MA | 2% | 302 |
| state | NJ | 2% | 212 |
| state | MN | 2% | 276 |
| state | LA | 2% | 226 |
| gov_type | school_district | 63% | 7,551 |
| gov_type | municipality | 23% | 2,976 |
| gov_type | township | 8% | 854 |
| gov_type | county | 7% | 829 |
| hv_source | fhfa tract | 84% | 10,057 |
| hv_source | zillow city | 16% | 2,153 |
| purpose | schools | 64% | 7,705 |
| purpose | parks_culture | 10% | 1,247 |
| purpose | public_safety | 8% | 945 |
| purpose | general | 8% | 935 |
| purpose | roads | 4% | 566 |
| purpose | unknown | 3% | 412 |
| purpose | health | 1% | 134 |
| purpose | other | 1% | 168 |
| mechanism | bond | 46% | 5,941 |
| mechanism | property_tax | 32% | 3,553 |
| mechanism | sales_tax | 7% | 805 |
| mechanism | levy_limit_override | 6% | 829 |
| mechanism | income_tax | 5% | 530 |
| mechanism | other_tax | 4% | 460 |
| threshold | 50.0 | 81% | 10,141 |
| threshold | 66.7 | 9% | 960 |
| threshold | 55.0 | 6% | 641 |
| threshold | 60.0 | 4% | 468 |
| how often | places with new-money votes on three or more days on file | 82% | 10,011 |
| how often | no new-money vote in the three years before | 60% | 7,321 |
