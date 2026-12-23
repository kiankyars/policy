# Deviations from the analysis plan

Anything done differently from [`analysis_plan.md`](analysis_plan.md), with the reason. Every entry says whether it was
decided **before** or **after** the real results were visible. Until unblinding, the sign of every vote margin was scrambled
in anything that touched an outcome.

## Decided before unblinding

**Which votes count**

| Change | Reason |
|---|---|
| A fairness screen for every vote source (`src/closecalls/screen.py`). Five-year blocks are dropped when their close votes split in a way chance would rarely produce, or when failures are far rarer than in the source's other years. What is left must pass a density test at the line. | The plan had a density check but no rule for what to do when a source fails it. The screen looks at vote counts only. |
| The expected split of close votes comes from a smooth curve, not from 50/50. | Popular measures win a little more than half of the close votes even on a perfect record. The first version of the screen dropped good data for that reason. |
| **Massachusetts town-election votes are left out of the main sample** and appear only in a robustness row. State-election-day votes stay. | The state revenue department's list loses defeats. On state election days, where the state's own results site is complete, it holds 131 of 150 wins but only 56 of 131 defeats. Nothing completes it for spring town elections. The density test flags its later debt votes too (p = 0.0003). |
| Texas city and county bonds before September 2002 are left out. | Two failures in the first hundred bonds on file, about one in five afterwards. |
| School districts' questions all count as "schools". | A stadium or an arts centre built by a school district was being filed under parks. |
| Special districts (fire, library, hospital and so on) are left out of the outcome analysis. | They have no common id to link to outcomes. They stay in the vote files. |

**How outcomes are measured**

| Change | Reason |
|---|---|
| Home values use a repaired version of Zillow's city index. | The published dollar series carries false jumps where Zillow changed its method or its set of cities; a checker found them. The repair uses the index alone and no votes. |
| The FHFA index is used only where it covers at least half of a government's homes. | Below that it describes the neighbours. |
| Two robustness rows were added: places where at least 80% of the homes in the index are the government's own, and a version without votes from February 2009 to August 2012. | Indexes often cover a wider area than the government, which pulls estimates towards zero. The second row avoids a seam in Zillow's data in spring 2012. |
| Permits count only where the permit office reported at least one month of the year, and are not compared across a change in the area that an office covers. Places above 10,000 people with three or more years of zero permits are left out. | Silent offices are filled in with imputed homes, and false zeros look like a collapse in building. |
| Population after 2020 is left out where imputed permits had fed the estimate. | The estimate turns imputed homes into people. |
| Budget effects are in percent of the government's own average budget in the three years before the vote, in constant dollars, net of the state average for the same kind of government, averaged over years 1 to 3. | The plan said "revenue and spending in the years after the vote" without a unit. |

**Estimates and checks added**

| Change | Reason |
|---|---|
| Weights are worked out inside each sample. | A renewal on the same ballot was halving the weight of the new tax beside it. |
| Error bars were tested on 100 scrambled versions of the real data (`data/results/calibration.csv`). | To know that the 95% intervals are honest on data this lumpy. Home values raised a false alarm in 6 of 100. |
| Question 5 gets two more tests: every matching run is repeated on close votes only, and narrow *no*-towns are compared with twins that never voted, where the right answer is about zero. | Landslide towns may truly respond differently from close ones. The second test has a known answer, so it measures the method's bias directly. |
| Matching uses a second, richer set of traits as well (income, education, home ownership, age, race, density). | To give the look-alike method its best chance. |

## Decided after unblinding

*Nothing yet.*
