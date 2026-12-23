# What this study could have seen

*Written by `python -m closecalls.power_note` from the scrambled data, before the real margins were switched on. In the scrambled
data the sign of every government's margin on every day was flipped by a coin, so there is no true effect in it. The distances from
the line, the sample sizes and the noise are the real ones.*

**The sample.** 36,232 votes on new or increased taxes and bonds, in 9,349 governments of 44 states,
from 1973 to 2026. 10,114 ended within 5 points of the line, 4,248 within 2 points and
2,106 within 1 point. Home values are known for 7,416 of the votes within 5 points, budgets for
7,607, population for 2,866 and permits for 2,046.

**How to read the tables.** "Smallest effect" is the true effect that this study would find (at the 5% level) in four of five tries.
A finding of "no effect" rules out effects larger than about this; it says nothing about smaller ones. Permits are homes per 1,000
people and year.

## Main results

| Outcome | Version | Smallest effect | Votes in the bandwidth |
| --- | --- | --- | --- |
| **Primary:** home values, 3 years | adjusted for prior trend | 1.2% | 9,850 |
| **Primary:** home values, 3 years | unadjusted | 1.1% | 10,750 |
| **Primary:** home values, 3 years | also adjusted for neighbouring places | 0.87% | 9,237 |
| Home values, 3 years before | should be zero | 0.82% | 10,120 |
| Home values, 3 years before | should be zero, adjusted for neighbouring places | 0.63% | 10,127 |
| Home values, 2 years before | should be zero | 0.56% | 10,528 |
| Home values, 1 year | adjusted for prior trend | 0.66% | 13,158 |
| Home values, 5 years | adjusted for prior trend | 1.5% | 9,796 |
| Home values, 8 years | adjusted for prior trend | 1.8% | 8,722 |
| Housing permits per 1,000 people, years 1-3 | change from years -3 to -1 | 1.2 homes | 2,659 |
| Housing permits per 1,000 people, years 1-3 | the same, adjusted for the level before | 0.96 homes | 3,463 |
| Housing permits per 1,000 people, years 4-6 | change from years -3 to -1 | 1.9 homes | 2,097 |
| Housing permits per 1,000 people, years 4-6 | the same, adjusted for the level before | 1.2 homes | 2,965 |
| Housing permits, years 4-6 before | should be zero | 1 homes | 2,704 |
| Population, 5 years | unadjusted | 1.8% | 3,909 |
| Population, 5 years | adjusted for prior trend | 1% | 4,392 |
| Population, from the census before to the first one 5 or more years after | unadjusted | 4.4% | 3,315 |
| Population, 3 years before | should be zero | 0.6% | 4,971 |

## Dollars of home value per dollar of bonds

| Bonds | Version | Smallest effect | Votes in the bandwidth |
| --- | --- | --- | --- |
| all bonds | using the size of each bond | $0.61 | 3,975 |
| all bonds | using size and also adjusted for neighbouring places | $0.45 | 3,975 |
| school bonds | using the size of each bond | $0.62 | 3,304 |
| school bonds | using size and also adjusted for neighbouring places | $0.47 | 3,304 |
| other bonds | using the size of each bond | $3.27 | 671 |
| other bonds | using size and also adjusted for neighbouring places | $2.99 | 671 |
| larger bonds | using the size of each bond | $0.57 | 1,881 |
| larger bonds | using size and also adjusted for neighbouring places | $0.43 | 1,881 |
| smaller bonds | using the size of each bond | $3.51 | 2,094 |
| smaller bonds | using size and also adjusted for neighbouring places | $2.13 | 2,094 |

## By purpose

| Purpose | Votes within 5 points | New homes permitted per 1,000 people, years 1-3 | Population, 5 years | Home values, 3 years |
| --- | --- | --- | --- | --- |
| **All purposes** | 2,866 | 1.2 homes | 1.8% | not tested |
| Schools | 4,600 | not tested | not tested | 1.4% |
| Roads | 327 | not tested | 3.8% | 4.9% |
| Police, fire, courts | 560 | 3.1 homes | 3.7% | 4% |
| Parks, libraries, culture | 720 | 2.2 homes | 3.7% | 3% |
| General budget | 542 | 2.8 homes | 3.5% | 4.5% |

"Not tested": fewer than 200 votes within 5 points have this outcome. Home values over all purposes are the primary estimate above.

## Budgets

All governments with yearly or five-yearly accounts.

| Votes | Outcome | Smallest effect | Votes in the bandwidth |
| --- | --- | --- | --- |
| all | Local tax revenue | 1.5% of the budget | 9,826 |
| all | Total spending | 5% of the budget | 9,879 |
| all | Building and equipment | 3.4% of the budget | 11,651 |
| all | Debt outstanding | 7.9% of the budget | 14,137 |
| bonds | Local tax revenue | 1.5% of the budget | 6,271 |
| bonds | Total spending | 6.4% of the budget | 5,964 |
| bonds | Building and equipment | 5.4% of the budget | 5,973 |
| bonds | Debt outstanding | 14% of the budget | 6,061 |
| taxes | Local tax revenue | 2.7% of the budget | 4,107 |
| taxes | Total spending | 6.7% of the budget | 4,309 |
| taxes | Building and equipment | 3.5% of the budget | 6,191 |
| taxes | Debt outstanding | 9.7% of the budget | 4,905 |

## Are the error bars honest?

The whole estimate was repeated on many different scramblings, where the truth is zero. Honest 95% intervals miss zero in about 5% of
them. The last column compares the error the method states with the spread it really has: above 1 is cautious. The smallest effect here
is the typical one over all scramblings; the tables above show a single one.

| Outcome | Scramblings | False alarms | Smallest effect | Stated error / true spread |
| --- | --- | --- | --- | --- |
| home values, 3 years | 200 | 6% | 1.2% | 1.13 |
| home values, 3 years, unadjusted | 200 | 7% | 1.1% | 1.07 |
| home values, 3 years, neighbours too | 200 | 5% | 0.89% | 1.07 |
| home values, 3 years, Zillow only | 200 | 7% | 3% | 1.12 |
| permits, years 1-3 | 200 | 6% | 1.2 homes | 1.16 |
| permits, years 1-3, adjusted | 200 | 6% | 0.98 homes | 1.12 |
| population, 5 years | 200 | 6% | 1.7% | 1.16 |
| population, 5 years, adjusted | 200 | 5% | 1.1% | 1.20 |
| population, census to census | 200 | 3% | 4.2% | 1.14 |
| local tax | 200 | 2% | 1.6% of the budget | 1.22 |
| total spending | 200 | 8% | 5.1% of the budget | 1.11 |
| building | 200 | 6% | 3.5% of the budget | 1.05 |
| debt | 200 | 5% | 8% of the budget | 1.18 |
| school borrowing | 200 | 8% | 4.2% of the budget | 1.11 |
| school spending | 200 | 4% | 5% of the budget | 1.19 |
| town spending | 200 | 6% | 10% of the budget | 1.12 |
| people per square mile (a trait) | 200 | 2% |  | 1.33 |

A harder test: every vote in a county on one day gets the same coin, as if neighbors, who share a housing market, always chose alike.

| Outcome | Error bars clustered by | Scramblings | False alarms | Stated error / true spread |
| --- | --- | --- | --- | --- |
| home values, 3 years | county | 100 | 7% | 1.12 |
| home values, 3 years | government | 100 | 9% | 1.02 |
| home values, 3 years, unadjusted | county | 100 | 3% | 1.15 |
| home values, 3 years, unadjusted | government | 100 | 5% | 1.03 |
| home values, 3 years, neighbours too | county | 100 | 6% | 1.04 |
| home values, 3 years, neighbours too | government | 100 | 6% | 1.05 |
| permits, years 1-3 | county | 100 | 5% | 1.21 |
| permits, years 1-3 | government | 100 | 5% | 1.17 |
| permits, years 1-3, adjusted | county | 100 | 6% | 1.16 |
| permits, years 1-3, adjusted | government | 100 | 7% | 1.13 |
| population, 5 years | county | 100 | 3% | 1.36 |
| population, 5 years | government | 100 | 4% | 1.13 |
| population, 5 years, adjusted | county | 100 | 2% | 1.19 |
| population, 5 years, adjusted | government | 100 | 4% | 1.08 |
| local tax | county | 100 | 4% | 1.32 |
| local tax | government | 100 | 6% | 1.21 |
| total spending | county | 100 | 4% | 1.30 |
| total spending | government | 100 | 4% | 1.20 |
