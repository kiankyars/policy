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
| LandVote's Missouri measures are left out. | All 25 on file passed, eight of them by less than five points. Elsewhere LandVote has one defeat in four. |
| A vote that two lists hold counts once: Ohio's three lists against each other, and LandVote against the states' lists. The better list's copy stays. | About 2,300 Ohio votes and 500 LandVote votes were on file twice, which would have given them double weight. Copies are paired one to one: same place and kind, same week, yes shares within three points. Where each Ohio list has one question, the lists never disagree about the winner. |
| Votes in which yes lowers or ends a tax are left out of "new or increased taxes and bonds". | In these 18 votes a yes means less money, not more. |
| Every measure's purpose is read from its title by one rulebook, revised after checks on samples from all lists. Whether it renews an old tax comes from the source's own field, or from rules fitted to that state's wording. | The first purpose rules read "a new school on the old school site" as the sale of a school. All revisions were made on titles alone, blind to outcomes. |

**How outcomes are measured**

| Change | Reason |
|---|---|
| Home values use a repaired version of Zillow's city index. | The published dollar series carries false jumps where Zillow changed its method or its set of cities; a checker found them. The repair uses the index alone and no votes. |
| The FHFA index is used only where it covers at least half of a government's homes. | Below that it describes the neighbours. |
| Two robustness rows were added: places where at least 80% of the homes in the index are the government's own, and a version without votes from February 2009 to August 2012. | Indexes often cover a wider area than the government, which pulls estimates towards zero. The second row avoids a seam in Zillow's data in spring 2012. |
| Permits count only where the permit office reported at least one month of the year, and are not compared across a change in the area that an office covers. Places above 10,000 people with three or more years of zero permits are left out. | Silent offices are filled in with imputed homes, and false zeros look like a collapse in building. |
| Population after 2020 is left out where imputed permits had fed the estimate. | The estimate turns imputed homes into people. |
| Budget effects are in percent of the government's own average budget in the three years before the vote, in constant dollars, net of the state average for the same kind of government, averaged over years 1 to 3. | The plan said "revenue and spending in the years after the vote" without a unit. |
| Budget records are left out where the amounts are likely errors (`suspect`), or where the month in which the books closed is unsure. | A checker found 5,308 estimates in the Census files that posed as reports, and records dated a year off. |

**Data sources and links**

| Change | Reason |
|---|---|
| The list of governments now keeps every county on record for a place, and comes out the same on every run. | The old build picked one county at random for places that lie in several. No link of a vote to a place changed. |
| Consumer prices come from the OECD's copy of the US index, and California's 1995 votes from the Secretary of State's own reports. | The first copies came from other people's repositories. They were replaced by the original sources and compared. |

**Estimates and checks added**

| Change | Reason |
|---|---|
| Weights are worked out inside each sample. | A renewal on the same ballot was halving the weight of the new tax beside it. |
| The real margins are switched on in two steps. Step one (`analysis --design`) compares them only with facts from before the vote: density at the line, balance, earlier trends. Step two adds the outcomes. | If the coin is not fair somewhere, the sample can still be repaired while nobody has seen a result. |
| Error bars clustered by county are reported beside the planned ones, which are clustered by government. | Neighbours share a housing market. In a harsher test, where all votes in a county on one day got the same coin, the planned error bars still held: 7 false alarms in 100 for home values (`data/results/calibration_neighbours.csv`). |
| Error bars were tested on 100 scrambled versions of the real data (`data/results/calibration.csv`). | To know that the 95% intervals are honest on data this lumpy. Home values raised a false alarm in 6 of 100. |
| Question 5 gets two more tests: every matching run is repeated on close votes only, and narrow *no*-towns are compared with twins that never voted, where the right answer is about zero. | Landslide towns may truly respond differently from close ones. The second test has a known answer, so it measures the method's bias directly. |
| The effect per *lasting* yes is reported beside the primary estimate: the jump in home values divided by the jump in having passed such a measure within three years. | The plan promised this scaling without a formula. |
| All eight checks are run for each headline number: home values, permits, population, spending and local tax revenue. | As the plan says; the code first ran them for home values only. |
| Matching uses a second, richer set of traits as well (income, education, home ownership, age, race, density). | To give the look-alike method its best chance. |

**Pairs of places, for the reader**

Twenty-four pairs of the closest votes were traced in public records to show what a coin flip did in real places. They illustrate;
they are not evidence, and no estimate uses them. `src/closecalls/pairs.py` picks them by a fixed rule on votes and on traits known
before the vote: same state, kind of government, purpose and kind of measure, similar population, at most two years apart, closest
first, at most two pairs per state. The list was fixed on 23 December 2026, before any outcome was seen, and all 24 pairs are
reported whatever happened in them.

**Two analyses added, with what theory predicts**

*Dollars of home value per dollar raised* (`value_per_dollar`). For bonds with an amount on file, the effect on home values is
divided by the extra money that a narrow yes brings: all bonds that voters of the same government approve from this vote until three
years later, in percent of the value of all homes there. A losing place that wins on its second try is thus counted as having the
money. The prediction: **zero** if buyers think the projects are worth their taxes and no more; **about -0.4 to -0.6** if the money were
wasted; above zero if the projects are worth more than residents pay for them. The middle figure is the share of property tax that
falls on homes: [44% in 2010](https://taxfoundation.org/research/all/state/state-and-local-property-taxes-target-commercial-and-industrial-property/)
by one count, [52 to 64% between 1981 and 2004](https://www.brookings.edu/articles/residential-property-taxes-in-the-united-states)
by another. Where a state pays part of a school building, a project can be worth more to residents than they pay without being worth
its full cost. On scrambled data the standard error is 0.32 for all bonds and 0.24 for the larger half.

*Published studies* (`benchmarks`). Two studies used close school bond votes before us. Their numbers were written into the code
before ours could be seen, with the votes and years nearest to theirs. [Cellini, Ferreira and Rothstein](https://www.nber.org/papers/w14516)
(California, 1987 to 2006, mostly votes needing two thirds): home prices up 5.8% (standard error 2.2) three years after a narrow yes.
[Biasi, Lafortune and Schönholzer](https://docs.iza.org/dp16713.pdf) (29 states, 1990 to 2017): up 2.4 index points after one to four
years and 7.1 after five to eight. Their index is 100 in 1989 and averages 169, so that is about 1.4% (0.8) and 4.2% (1.2) of a
home's current value.

*The share of votes needed* (`share_needed`). Where 55%, 60% or two thirds must agree, a measure that just wins pleases more people
than one that just wins a simple majority. If votes and home values reflect the same benefits, a narrow yes should do **more** for home
values under the stricter rules. The smallest difference this can detect is 4.5%. These votes are all in California, Washington, North
Dakota and a few in Iowa, so the comparison is also one between states.

## Decided after unblinding

*Nothing yet.*
