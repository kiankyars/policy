# What this study could have seen

*Written by `python -m closecalls.power_note` from the scrambled data, before the real margins were switched on. In the scrambled
data the sign of every government's margin on every day was flipped by a coin, so there is no true effect in it. The distances from
the line, the sample sizes and the noise are the real ones.*

*Added after the unblinding: the figures for dollars per dollar are about three times too good for all bonds, school bonds and larger
bonds, and up to 1.4 times too good for the rest. Scrambling also cut the link between losing and trying again. See the end of
[`deviations.md`](deviations.md). We also took out one sentence. It said that a finding of "no effect" rules out effects larger than the
smallest effect given here. That was wrong: the interval printed with each result shows what is ruled out.*

**The sample.** 36,199 votes on new or increased taxes and bonds, in 9,347 governments of 44 states,
from 1973 to 2026. 10,107 ended within 5 points of the line, 4,245 within 2 points and
2,103 within 1 point. Home values are known for 7,414 of the votes within 5 points, budgets for
7,600, population for 2,866 and permits for 2,030.

**How to read the tables.** "Smallest effect" is the true effect that this study would find (at the 5% level) in four of five tries.
Permits are homes per 1,000 people and year.

## Main results

| Outcome | Version | Smallest effect | Votes in the bandwidth |
| --- | --- | --- | --- |
| **Primary:** home values, 3 years | adjusted for prior trend | 1.3% | 9,415 |
| **Primary:** home values, 3 years | unadjusted | 1.1% | 10,665 |
| **Primary:** home values, 3 years | also adjusted for neighboring places | 0.89% | 9,054 |
| Home values, 3 years before | should be zero | 0.82% | 10,008 |
| Home values, 3 years before | should be zero, adjusted for neighboring places | 0.64% | 9,634 |
| Home values, 2 years before | should be zero | 0.57% | 10,597 |
| Home values, 1 year | adjusted for prior trend | 0.65% | 13,840 |
| Home values, 5 years | adjusted for prior trend | 1.5% | 10,235 |
| Home values, 8 years | adjusted for prior trend | 1.9% | 7,969 |
| Housing permits per 1,000 people, years 1-3 | change from years -3 to -1 | 1.2 homes | 2,598 |
| Housing permits per 1,000 people, years 1-3 | the same, adjusted for the level before | 1.0 homes | 3,264 |
| Housing permits per 1,000 people, years 4-6 | change from years -3 to -1 | 1.9 homes | 2,090 |
| Housing permits per 1,000 people, years 4-6 | the same, adjusted for the level before | 1.2 homes | 2,834 |
| Housing permits, years 4-6 before | should be zero | 1.0 homes | 2,710 |
| Population, 5 years | unadjusted | 1.8% | 3,909 |
| Population, 5 years | adjusted for prior trend | 1.0% | 4,392 |
| Population, from the census before to the first one 5 or more years after | unadjusted | 4.5% | 2,776 |
| Population, 3 years before | should be zero | 0.60% | 4,971 |

## Dollars of home value per dollar of bonds

| Bonds | Version | Smallest effect | Votes in the bandwidth |
| --- | --- | --- | --- |
| all bonds | using the size of each bond | $0.63 | 4,351 |
| all bonds | using size and also adjusted for neighboring places | $0.46 | 4,351 |
| school bonds | using the size of each bond | $0.64 | 3,625 |
| school bonds | using size and also adjusted for neighboring places | $0.47 | 3,625 |
| other bonds | using the size of each bond | $3.17 | 726 |
| other bonds | using size and also adjusted for neighboring places | $2.87 | 726 |
| larger bonds | using the size of each bond | $0.58 | 2,064 |
| larger bonds | using size and also adjusted for neighboring places | $0.44 | 2,064 |
| smaller bonds | using the size of each bond | $4.94 | 2,287 |
| smaller bonds | using size and also adjusted for neighboring places | $3.08 | 2,287 |

## By purpose

| Purpose | Votes within 5 points | New homes permitted per 1,000 people, years 1-3 | Population, 5 years | Home values, 3 years |
| --- | --- | --- | --- | --- |
| **All purposes** | 2,866 | 1.2 homes | 1.8% | not tested |
| Schools | 4,600 | not tested | not tested | 1.4% |
| Roads | 327 | not tested | 3.8% | 4.9% |
| Police, fire, courts | 560 | 3.1 homes | 3.7% | 4.0% |
| Parks, libraries, culture | 720 | 2.2 homes | 3.7% | 3.0% |
| General budget | 542 | 2.8 homes | 3.5% | 4.5% |

"Not tested": fewer than 200 votes within 5 points have this outcome. Home values over all purposes are the primary estimate above.

## Budgets

All governments with yearly or five-yearly accounts.

| Votes | Outcome | Smallest effect | Votes in the bandwidth |
| --- | --- | --- | --- |
| all | Local tax revenue | 1.5% of the budget | 9,379 |
| all | Total spending | 4.9% of the budget | 10,026 |
| all | Building and equipment | 3.4% of the budget | 11,645 |
| all | Debt outstanding | 7.8% of the budget | 13,814 |
| bonds | Local tax revenue | 1.5% of the budget | 5,949 |
| bonds | Total spending | 6.4% of the budget | 5,737 |
| bonds | Building and equipment | 5.5% of the budget | 5,685 |
| bonds | Debt outstanding | 14% of the budget | 5,652 |
| taxes | Local tax revenue | 2.7% of the budget | 4,174 |
| taxes | Total spending | 6.6% of the budget | 4,616 |
| taxes | Building and equipment | 3.4% of the budget | 6,512 |
| taxes | Debt outstanding | 9.7% of the budget | 5,026 |

## Are the error bars honest?

The whole estimate was repeated on many different scramblings, where the truth is zero. Honest 95% intervals miss zero in about 5% of
them. The last column compares the error the method states with the spread it really has: above 1 is cautious. The smallest effect here
is the typical one over all scramblings; the tables above show a single one.

| Outcome | Scramblings | False alarms | Smallest effect | Stated error / true spread |
| --- | --- | --- | --- | --- |
| home values, 3 years | 200 | 4% | 1.2% | 1.16 |
| home values, 3 years, unadjusted | 200 | 5% | 1.1% | 1.12 |
| home values, 3 years, neighbors too | 200 | 4% | 0.89% | 1.11 |
| home values, 3 years, Zillow only | 200 | 7% | 3.0% | 1.12 |
| permits, years 1-3 | 200 | 4% | 1.2 homes | 1.11 |
| permits, years 1-3, adjusted | 200 | 4% | 1.0 homes | 1.13 |
| population, 5 years | 200 | 6% | 1.7% | 1.16 |
| population, 5 years, adjusted | 200 | 5% | 1.1% | 1.20 |
| population, census to census | 200 | 7% | 4.1% | 1.02 |
| local tax | 200 | 5% | 1.6% of the budget | 1.18 |
| total spending | 200 | 6% | 5.0% of the budget | 1.10 |
| building | 200 | 3% | 3.5% of the budget | 1.22 |
| debt | 200 | 2% | 8.0% of the budget | 1.12 |
| school borrowing | 200 | 4% | 4.1% of the budget | 1.11 |
| school spending | 200 | 6% | 4.9% of the budget | 1.16 |
| town spending | 200 | 6% | 10% of the budget | 1.12 |
| people per square mile (a trait) | 200 | 4% |  | 1.18 |

A harder test: every vote in a county on one day gets the same coin, as if neighbors, who share a housing market, always chose alike.

| Outcome | Error bars clustered by | Scramblings | False alarms | Stated error / true spread |
| --- | --- | --- | --- | --- |
| home values, 3 years | county | 200 | 2% | 1.24 |
| home values, 3 years | government | 200 | 6% | 1.07 |
| home values, 3 years, unadjusted | county | 200 | 4% | 1.22 |
| home values, 3 years, unadjusted | government | 200 | 8% | 1.06 |
| home values, 3 years, neighbors too | county | 200 | 6% | 1.09 |
| home values, 3 years, neighbors too | government | 200 | 5% | 1.10 |
| home values, 3 years, Zillow only | county | 200 | 4% | 1.13 |
| home values, 3 years, Zillow only | government | 200 | 4% | 1.07 |
| permits, years 1-3 | county | 200 | 7% | 1.10 |
| permits, years 1-3 | government | 200 | 8% | 1.06 |
| permits, years 1-3, adjusted | county | 200 | 6% | 1.11 |
| permits, years 1-3, adjusted | government | 200 | 6% | 1.08 |
| population, 5 years | county | 200 | 4% | 1.22 |
| population, 5 years | government | 200 | 8% | 1.01 |
| population, 5 years, adjusted | county | 200 | 4% | 1.11 |
| population, 5 years, adjusted | government | 200 | 9% | 1.00 |
| population, census to census | county | 200 | 0% | 1.49 |
| population, census to census | government | 200 | 2% | 1.25 |
| local tax | county | 200 | 2% | 1.26 |
| local tax | government | 200 | 5% | 1.09 |
| total spending | county | 200 | 4% | 1.21 |
| total spending | government | 200 | 6% | 1.08 |
| building | county | 200 | 2% | 1.37 |
| building | government | 200 | 3% | 1.18 |
| debt | county | 200 | 2% | 1.36 |
| debt | government | 200 | 4% | 1.22 |
| school borrowing | county | 200 | 5% | 1.20 |
| school borrowing | government | 200 | 5% | 1.13 |
| school spending | county | 200 | 4% | 1.22 |
| school spending | government | 200 | 5% | 1.08 |
| town spending | county | 200 | 6% | 1.11 |
| town spending | government | 200 | 8% | 1.03 |
| people per square mile (a trait) | county | 200 | 1% | 1.64 |
| people per square mile (a trait) | government | 200 | 7% | 1.07 |

The tests that look at many facts at once, and the dollars per dollar. A headline number is called "not credible" at the 1% level.

| Test | Scramblings | Alarms at the 5% level | Alarms at the 1% level |
| --- | --- | --- | --- |
| traits together: Home values, 3 years | 400 | 6% | 1.0% |
| mirrored fake thresholds: Home values, 3 years | 400 | 4% | 0.5% |
| traits together: Housing permits per 1,000 people, years 1-3 | 400 | 6% | 1.2% |
| mirrored fake thresholds: Housing permits per 1,000 people, years 1-3 | 400 | 6% | 0.5% |
| traits together: Population, 5 years | 400 | 6% | 1.0% |
| mirrored fake thresholds: Population, 5 years | 400 | 5% | 1.2% |
| traits together: Total spending, years 1-3 | 400 | 7% | 0.8% |
| mirrored fake thresholds: Total spending, years 1-3 | 400 | 7% | 1.8% |
| traits together: Local tax revenue, years 1-3 | 400 | 8% | 1.0% |
| mirrored fake thresholds: Local tax revenue, years 1-3 | 400 | 3% | 1.0% |
| dollars asked, by size | 400 | 8% | 1.2% |
| dollars asked, by size, neighbors too | 400 | 6% | 1.0% |
