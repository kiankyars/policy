# Deviations from the analysis plan

Anything done differently from [`analysis_plan.md`](analysis_plan.md), with the reason, and every rule that the plan left open.
Everything in the first part was decided **before** the real results were visible: until then, the sign of every vote margin was
scrambled in anything that touched an outcome. Independent reviewers (AI agents, each with their own code) rebuilt the study twice on
scrambled data; most of the later changes come from them.

**One slip in the blinding.** While looking for copied counts, one reviewer printed the real counts of 26 votes after having printed the
later home-value changes of the same votes, and so saw the true result of eight votes together with their outcome. The reviewer stopped,
reported it and changed nothing because of it. All eight are among the 32 votes that were then left out because two elections or two
places show the same counts.

**Smaller slips**, in which nothing was joined to anything or used. The agents that built the traits of places, road deaths and local budgets
printed the data cards of two vote lists (descriptions, totals and one named tie, Ripon 2006). The agent that built home values ran a word
search over folders that also held vote files. The agent that collected the votes of Wisconsin, Minnesota and the plains saw a few budget and
population figures while it looked for votes: a report of the Minnesota House, the debts of a handful of Kansas districts, the tax requests of
about 47 Nebraska districts and an Iowa table.

# Decided before unblinding

## Which votes count

| Rule | Reason |
|---|---|
| **A fairness screen for every vote list** (`screen.py`). A cell is one list, one kind of measure, school districts or other governments, new measures or renewals, cut into blocks of five years. A block is dropped when its votes within 3 points of the line split in a way that chance would produce less than once in 1,000 tries, or when its failures are under a third of the usual share in the cell's other years and chance would do that less than once in 1,000 tries. What is left of a cell is dropped if the number of votes jumps at the line (density test, p < 0.01). | Some officials record a measure only when it passes. The plan had a density check but no rule for a list that fails it. The screen looks at vote counts only. Cells with fewer than 30 votes on a side cannot be tested; that holds for the lists of Iowa, Georgia, Rhode Island and New York. |
| The expected split of close votes comes from a smooth curve, not from 50/50. | Popular measures win a little more than half of the close votes even on a perfect record. The first version of the screen dropped good data for that reason. |
| **Massachusetts town-election votes are left out** and appear only in a robustness row. State-election-day votes stay. | The state revenue department's list loses defeats. On state election days, where the state's own results site is complete, it holds 131 of 150 wins but only 56 of 131 defeats. Nothing completes it for spring town elections. |
| Texas city and county bonds before September 2002, and LandVote's Missouri measures, are left out. | Two failures in the first hundred Texas bonds on file, about one in five afterwards. All 25 Missouri measures on file passed. |
| **A vote that two lists hold counts once**: Ohio's three lists against each other, and LandVote against every other list. A copy is a question of the same place and kind in the same week whose yes share is within three points, or one with identical counts within 45 days; copies are paired one to one. The better list's copy stays, unless its years failed the screen. What it does not know (new or renewed, for what purpose) is taken from the other copy. | About 2,800 Ohio votes and 434 LandVote votes were on file twice. Where each Ohio list has a single question, the lists never disagree about the winner. |
| **A hundred and two hand repairs** (`repairs.csv`): counts that belong to another place, one question entered twice, a vote filed under a neighbor, a wrong label, a yes that lowers a tax. Each line gives its reason. | Found by checks on titles, counts, population and other lists, never on outcomes. |
| Where a place shows the same two counts at two elections, or two places show the same two counts on one day, both votes are left out (32 votes, among the repairs). | One of the two is a copying error in the list, and nothing on file says which. |
| Votes in which yes lowers or ends a tax, or only swaps old debt for new, are left out of "new or increased taxes and bonds". Votes in a named zone of a place count only if at least six ballots were cast per hundred residents of the whole place. | A yes to those does not mean more money, and a few dozen landowners do not speak for a city. |
| Special districts (fire, library, hospital and so on) are left out of the outcome analysis. They stay in the vote files. | They have no common id to link to outcomes. |
| School districts' questions all count as "schools". | A stadium or an arts center built by a school district was being filed under parks. |
| Every measure's purpose is read from its title by one rulebook, revised after checks on samples from all lists. Whether it renews an old tax comes from the source's own field, or from rules fitted to that state's wording. Votes whose label stays unknown count as new. | All revisions were made on titles alone. About half of the unknown county levies in Ohio are in fact renewals, which pulls estimates toward zero. A robustness row uses only measures known to be new. |
| Every vote's id is computed from its own content. | Row numbers changed whenever a list was parsed again. |

## How outcomes are measured

**What is taken off.** From every change we subtract the average change, over the same period, of all places of the same kind in the same
state. Townships are a kind of their own except in New England, where towns do what cities do elsewhere.

| Home values | Reason |
|---|---|
| Zillow's city index is used in a repaired form. | The published dollar series carries false jumps where Zillow changed its method or its set of cities. The repair uses the index alone and no votes. |
| The FHFA index is used only where it covers at least half of a government's homes. | Below that it describes the neighbors. |
| **A second version of the primary estimate also holds constant what the county's other places of the same kind did** over the same years. | It cuts the error bar by a fifth or more. It is not the headline: it is measured after the vote, so it would hide an effect that spills over to the neighbors. |
| Rows were added for places where at least 80% of the homes in the index are the government's own, where they are fewer, and without votes from February 2009 to August 2012. | An index that covers a wider area pulls estimates toward zero. The last row avoids a seam in Zillow's data in spring 2012. |

| Permits and population | Reason |
|---|---|
| Permits are homes per 1,000 residents and year: the average of years 1 to 3 after the vote less the average of the three years before (at least two values in each). A year counts only if the permit office reported at least one month, and years are not compared across a change in the area an office covers. In places above 10,000 people, years inside a run of three or more years without a single permit are left out. | Silent offices are filled in with imputed homes, and false zeros look like a collapse in building. |
| For counties, all permit offices in the county are added up. Years in which offices with a quarter of the homes did not report are left out, and so are votes near which the county's own office changed the area it covers. | The county's own office covers only the unincorporated land, while a county vote binds everybody. |
| Changes in population, permits and budgets are pulled in to their 1st and 99th percentiles, taken over all votes and without regard to the result. | One flooded town would otherwise outweigh thousands of others. It hides a part of large effects: when a reviewer added known effects to scrambled data, about a tenth of what bonds do to a budget was lost. Rows that pull in only the outer 0.2% stand beside the results. |
| **The headline for population is the version without adjustment for the earlier trend**; the adjusted one stands beside it, and so does the change from the last census before the vote (census day is April 1) to the first one at least five years after it. | The Census Bureau spreads what a census finds over the whole decade before it. Part of a real effect therefore shows up *before* the vote, and adjusting for the earlier trend removes it. Even the unadjusted version misses 17 to 39% of a real effect in a reviewer's simulations. |
| Population after 2020 is left out where imputed permits had fed the estimate. | The estimate turns imputed homes into people. |

| Budgets | Reason |
|---|---|
| Effects are in percent of the government's own average spending before the vote, in constant dollars, averaged over years 1 to 3 (years 1 to 5 where there is only the federal count every five years). School borrowing is averaged over years 0 to 3. | The plan gave no unit. Most bonds are sold in the budget year of the vote. |
| School taxes include sales, utility, income and other local taxes. Budget years of towns and counties start in the month that the place's own record nearest to the vote gives; those of school districts and of Massachusetts start in July. | The first version missed Louisiana's school sales taxes and dated some years wrongly. In Texas and Washington, where many school years start in September, 43 votes held in July or August are dated a year late. |
| Records are left out where the amounts are likely errors, where the closing month is unsure, or where a school district's year is under a quarter of the years on either side (a district's first or last year is judged by its one neighbor). | A reviewer found estimates posing as reports, records dated a year off and part-years. |
| A tax figure is left out where it falls under a tenth of its usual share of spending, and under a quarter of its usual amount, and then returns. So is a school tax total that lacks an item worth a tenth of it in the years beside it. | An empty line in a survey form is not a tax cut. The first rule needs normal years on *both* sides, so it cannot remove a tax that a vote started. A tax that had lapsed and that a vote brings back can be lost; that touches about ten votes. |
| No budget outcome for votes that raise money for another body: Iowa's county-wide sales taxes for schools and New York's library votes. None from the state accounts for Massachusetts Community Preservation votes. | The budget on file cannot show the result. |

## Estimates, error bars and tests

| Rule | Reason |
|---|---|
| The real margins are switched on in two steps. Step one (`analysis --design`) compares them only with facts from before the vote: density at the line, 12 traits, earlier changes. Step two adds the outcomes. | If the coin is not fair somewhere, the sample can still be repaired while nobody has seen a result. |
| **Pass mark for step one.** The study goes on unless, for all votes, the density test or a joint test of the traits or of the earlier changes gives p < 0.01, or one of some fifty parts of the sample (a list, a state, a purpose, a period, school districts) gives p < 0.001. If one does, we look for a wrong record or a list that loses defeats, set that aside, say so, and run step one again. If nothing of the kind explains it, step two goes ahead and every result is called "not credible". | The rule must exist before the numbers do. The density figures on real votes were known when it was written, because the screen uses them (all votes: p = 0.18 at the last count). The comparisons of traits were not. |
| After step one only three things may still change: a wrong record, a list or years that turn out to lose defeats, and a trait that was measured wrongly. Each such change is listed at the end of this page with what it did to the tests of step one. | Otherwise step one would be a second chance to pick the sample. |
| Weights are worked out inside each sample. An estimate needs 40 votes on each side within 30 points of the line, and 30 on each side inside its bandwidth. | A renewal on the same ballot was halving the weight of the new tax beside it. Below 30, error bars were too small. |
| Error bars were tested on many scrambled versions of the real data (`calibration*.csv`): the plain scramble, and one in which all votes in a county on one day share the same coin. Error bars clustered by county are reported too. | To know that the 95% intervals are honest on data this lumpy, and that shared housing markets do not spoil them. |
| In the bandwidth check, the bandwidth for the bias correction moves with the main one. | Otherwise half and double the bandwidth test something else. |
| **Population estimates enter no test of the time before the vote**, except as printed rows. The trait is the population at the last census before the vote. | The yearly estimates spread what a census finds over the decade before it, so a real effect shows up in them before the vote. In a reviewer's simulation, a true gain of 4% would have failed or warned about itself half the time. |
| Three robustness rows were added: only votes of governments that had not asked for new money in three years, every list and year on file whether or not it passed the screen, and the density test before the screen. | 40% of the votes near the line come from places that had asked recently. The other two show what the screen does. |
| **Secondary family**: permits and population over all purposes, and each purpose on the three outcomes, wherever at least 200 votes within 5 points have that outcome. | The plan's 200-vote rule did not say that the votes must have the outcome. |
| **Per extra measure won**: the primary effect divided by the jump in the *number* of new-money measures won within three years. The plan's divisor (ever passing) is shown beside it. | Winning once does not stop a place from winning again, so the planned divisor overstates the effect. |
| All checks are run for each headline number: home values, permits, population, spending and local tax revenue. | As the plan says; the code first ran them for home values only. |

## Words fixed in advance

**Primary estimate.** If the 95% interval leaves out zero, there is an effect; if not, there is "no clear effect", and the interval says how
large an effect remains possible. If the version adjusted for neighbors disagrees, the same sentence says so.

**Secondary family.** A *finding* needs a false-discovery q-value under 0.10, a second version (with or without the adjustment) of the
same sign with p < 0.10, and nothing before the vote (p ≥ 0.05). With only the first it is a *lead*. Otherwise there is *no sign of an effect*.

**Credible or not.** Each headline number faces five tests: nothing before the vote; the same chance of having data; 12 traits tested
jointly; fake thresholds tested jointly; no pile-up at the line. Any p < 0.01 makes the number "not credible"; 0.01 to 0.05 is a
"warning" that is printed beside it. Two dozen single tests at the 5% level would fail somewhere two times in three on pure noise.
Four details:

- *Fake thresholds* (3, 5 and 8 points either side of the line) are judged by the sums of mirrored pairs: the jump at -5 plus the jump at
  +5, and so on. What winners and losers share cancels out in them, since it cannot be the work of a yes. This matters: in the data
  without the direction of the result, home values already drop by 1.15% (p = 0.007) at 5 points from the line. By chance, winners and
  losers alike. The six thresholds one by one would have raised a false warning about half the time. They are printed without a verdict.
- *Population before the vote*: an early jump in the same direction as the effect is a warning at most, for the reason given above. The
  change from census to census is then the figure to trust. In the secondary family such a result stays a *lead*.
- *Spending and local tax before the vote* are tested on school districts only, because only they have yearly accounts for enough votes.
- On scrambled data the joint test of traits gives slightly too many alarms (about 1 to 3 in 100 at p < 0.01). A verdict that hangs on it
  alone is compared with the scrambles before it is worded.

**Value for money** (dollars of home value per dollar of bonds, all bonds, using the size of each; see below).

| 95% interval | Words |
|---|---|
| above zero | worth more than residents paid |
| below zero | worth less than residents paid |
| between -0.4 and 0.4, zero inside | about what residents paid |
| above -0.4, zero inside, upper end above 0.4 | not wasted, perhaps worth more than residents paid |
| anything else | cannot tell |

Money that was simply burned would show as -0.4 to -0.6. Rows for single groups of bonds are exploratory. The interval is always printed
next to the words, because the words are blunt: in 250 scrambled runs, where the truth is zero, they came out as "cannot tell" 62 times in
100, "not wasted, perhaps worth more" 34 times, "worth more" and "worth less" twice each, and "about what residents paid" never. So
"cannot tell" is no sign of waste. The row that also adjusts for neighbors is sharper; its words are quoted after those of the deciding row.

**Look-alike towns** (question 5; see below). Two rows decide, both on home values with basic matching: twins that voted no (all margins,
every place), and twins that had not asked. The rest is support. The words follow from the interval of the gap between the method and the
close votes, and from the method's own test on the two years before the matched trend.

| The gap | The method's own test | Words |
|---|---|---|
| holds zero, and all of it lies within 1.2 points (the smallest effect the close votes can see) | either | agrees with the close votes |
| holds zero, but reaches further | either | too imprecise to tell |
| leaves out zero | leaves out zero | biased, and its own check gave it away |
| leaves out zero | holds zero, though a steady drift of that size would have shown | biased, and its own check did not notice |
| leaves out zero | holds zero, and could not have seen such a drift | biased, and its own check was too weak to tell |

Whatever comes out holds for one outcome, in places that hold such votes. It does not show that look-alikes work, or fail, in general.

## Analyses added, with what theory predicts

*Dollars of home value per dollar raised* (`value_per_dollar`). For bonds with an amount on file, the effect on home values is
divided by the extra money that a narrow yes brings: all bonds that voters of the same government approve from this vote until three
years later, in percent of the value of all homes there. A losing place that wins on its second try is thus counted as having the
money. The version that decides the wording uses the size of each bond (a bond of 5% of home values says more than one of 0.5%), and
scales by the share of homes in the index that are the government's own. The prediction: **zero** if buyers think the projects are worth
their taxes and no more; **about -0.4 to -0.6** if the money were wasted; above zero if the projects are worth more than residents pay
for them. The middle figure is the share of property tax that falls on homes:
[44% in 2010](https://taxfoundation.org/research/all/state/state-and-local-property-taxes-target-commercial-and-industrial-property/)
by one count, [52% in 1981 and 64% in 2004](https://www.urban.org/sites/default/files/publication/24216/412959-Residential-Property-Taxes-in-the-United-States.PDF)
by another, which covers only the states that report it. A gain says that buyers valued the spending above what *homes* pay, not above its full cost: businesses and the state pay a
part. And at the line the deciding voter is indifferent, so a value near zero is what theory expects.

Details of that estimate, all fixed in advance: bonds of 30% or more of the value of all homes are left out as wrong amounts or wrong places
(137 bonds), and money approved within three years is capped at 30% (119 votes; 73 on the scrambled data). Where the government's own share of the
homes in the index is unknown, the average share is used (916 of 18,095 bonds). It uses straight lines inside the bandwidth of the plain estimate,
without the correction for curvature. **It mostly describes large bonds.** A bond counts by the square of its size, so the largest tenth holds
half of the weight, and Texas and Michigan a quarter each. It speaks for bonds of about 6% of all home values, where the typical one is
1.4%.

*Published studies* (`benchmarks`). Several studies used close school bond votes before us. We compare with two that looked at home prices. Their numbers were written into the code
before ours could be seen, with the votes and years nearest to theirs. [Cellini, Ferreira and Rothstein](https://www.nber.org/papers/w14516)
(California, 1987 to 2006, mostly votes needing two thirds): home prices up 5.8% (standard error 2.2) three years after a narrow yes.
[Biasi, Lafortune and Schönholzer](https://docs.iza.org/dp16713.pdf) (29 states, 1990 to 2017): up 2.4 index points after one to four
years and 7.1 after five to eight. Their index is 100 in 1989 and averages 169, so that is about 1.4% (0.8) and 4.2% (1.2) of a
home's current value.

*The share of votes needed* (`share_needed`). Where 55%, 60% or two thirds must agree, a measure that just wins pleases more people
than one that just wins a simple majority. If votes and home values reflect the same benefits, a narrow yes should do **more** for home
values under the stricter rules. These votes are nearly all in California, Washington and North Dakota, so the comparison is also one
between states.

*The same places* (`same_places`). Home values rest mostly on school districts, permits and population only on cities, towns and counties.
This table repeats all three on the votes that have all three.

*Exploratory questions* (`explore.py`). The plan lists alcohol votes and land-use votes as exploratory. Whatever this table shows is a
lead, not a finding: it had no power calculation in advance, and it holds dozens of lines.

- **Every line stands beside the same thing measured before the vote and beside the smallest effect it could have seen.**
- Questions in which yes forbids something are turned around, so that a positive margin always means the freer choice.
- What a yes does in a land-use question (more homes or fewer) was read from the titles alone, by an agent that saw no counts and
  no outcomes, for the 791 questions within 15 points of the line. The labels are in `land_use_labels.csv`: 202 more, 165 less, 278 not
  about homes, 146 unclear. On scrambled data the smallest detectable effect is 5.5 homes per 1,000 residents a year, where 4.3 is
  usual, and 22% for home values. So this study cannot answer the land-use question with the votes it has.
- Road deaths are counted per 100,000 residents and year, five years after against five before, with places weighted by residents
  (100,000 at most). On scrambled data the smallest detectable effect on deaths in crashes with a drinker is 5.3, where 5.9 is
  usual. So it cannot answer the alcohol question either, whatever the line says.
- **Added:** the yearly votes on whole school budgets in New York and New Jersey. A no there means a second try or a cut, not a
  missed tax, so these votes stay out of the main sample.

*After a narrow loss* (`after_a_loss.py`). How soon places ask again, for how much, and how the second try ends. This describes votes and
is not an experiment: a place that comes back with a smaller request may differ from one that repeats the old one.

## The look-alike test (question 5)

| Change | Reason |
|---|---|
| Every matching run is repeated on close votes only, and narrow *no*-towns are compared with twins that had not asked for new money within three years, where the right answer is nearly zero. | Landslide towns may truly respond differently from close ones. The second test has a known answer, so it measures the method's bias directly. |
| **Losing a vote does not mean getting no money.** On scrambled data about a third of narrow losers win another question, on the same ballot or within three years, while their twins that had not asked get nothing. So a perfect method would seem biased next to the close votes. Each row now counts how much more often one group got new money than the other (`dose`), and a second gap (`fair_gap`) compares the method with the close-vote answer scaled by that count. Twins that had not asked are called biased only if both gaps leave out zero. | A reviewer added a known effect to scrambled data and measured the false gap. |
| A second, richer set of traits is matched as well (income, education, home ownership, age, race, density). | To give the look-alike method its best chance. |
| Twins are up to three different towns, and the error bars count a town as often as it serves as a twin. | The first version treated the twins as fixed. A reviewer measured 8 to 14 false alarms in 100 instead of 5. |
| The method's own test before the vote uses the two years *before* the matched trend begins. | The first version used a window that overlapped the trend it had matched on, so it could not fail. |
| The close-vote estimate is repeated on the votes that have the data the matching needs, and the gap between the two methods gets its own error bar. The number of towns that found a twin stands beside it. | Otherwise a gap could come from different towns. |
| Twins that had not asked are pulled in at the same limits as the votes, and need home values only for the comparison of home values. | The first version trimmed each state's pool at its own limits, which bent the population rows. |

## Pairs of places, for the reader

Twenty-four pairs of the closest votes were traced in public records to show what a coin flip did in real places. They illustrate;
they are not evidence, and no estimate uses them. `pairs.py` picks them by a fixed rule on votes and on traits known before the vote:
same state, kind of government, purpose and kind of measure, similar population, at most two years apart, closest first, at most two
pairs per state among school districts and two among cities, towns and counties. The list was fixed on 23 December 2026, before any outcome
was seen, and all 24 pairs are reported whatever happened in them. The votes were repaired after the list was drawn up. On the final votes
the same rule picks 18 of the 24 pairs. Five of the other six lose a tie in closeness. Evergreen and Rootstown would no longer be picked.

## Data sources

| Change | Reason |
|---|---|
| Consumer prices come from the OECD's copy of the US index, and California's 1995 votes from the Secretary of State's own reports. | The first copies came from other people's repositories. They were replaced by the original sources and compared. |
| New Mexico's votes start in November 2014. | An older table came from a site that turns away the crawlers that gather text to train AI models, so it was left out. Five other lists from sites or hosts with such a rule were kept: see [`conduct.md`](conduct.md). |
| Home values from the federal index (FHFA) start from the calendar year before the vote, not three months before it. | That index is yearly. It stands behind 10,057 of the 12,210 votes in the primary number. |
| The planned question on school taxes and test scores was not analyzed. What school taxes do to budgets is reported. | The test-score files require accepting terms of use, which only a person can do. |
| Crime, which the plan names among the data, was not used. | The plan asks no question about it. |

# Decided after unblinding

**The order of things** (23 December 2026, UTC; each step is a commit). 03:26: code, scrambled tables and smallest detectable effects
frozen (`8946e72`). 03:28: step one, real margins against facts from before the vote only (`ece11fc`). The pass mark said go on: for all
votes the density test gives p = 0.058, the joint test of 12 traits 0.19, the joint test of changes before the vote 0.13. 03:28 to 03:32:
step two, all outcomes.

**Nothing in the estimates was changed after either step**: no vote, list, trait or rule. One planned sentence was dropped and one overlooked
rule was applied late, as explained below. Mistakes in the data that were found since then are listed here and left as they are, except
that the yearly tables of road deaths and building permits were made again (last section). Five
reviewers' scripts that share no code with the study ([`replication/`](../replication/)) give the same numbers on the real votes: 409 of 410 agree to
within a twentieth of their error bar. The scripts start from our linked votes and yearly tables, so they do not check how those were made.
The headlines of the page and the README were written after the results were visible. The words for each kind of result were not.

## Rules of the plan

- **One rule of the plan had been overlooked.** "If a yes does not visibly change the budget, no later effect can be attributed to it", and
  such an estimate is called not credible. Our list of five tests left this out, and we noticed only after the results were visible. New
  homes and population come from cities, towns and counties alone, and the accounts of those places show no clear change after a yes. So
  by the plan **the numbers on new homes and population are not credible as effects of a yes**, whatever the five tests say. For
  school districts, and for all places taken together, the change in the budget is plain.
- **One sentence of the plan is not used.** For a home-value effect near zero with a tight interval, the plan announced the headline "voters at
  the margin were getting about what they paid for". The interval is tight, but so little extra money stands behind a narrow yes that wasting all
  of it would lower home values by only about half a percent. For bonds alone the interval runs from -1.7% to +0.9%, so it cannot tell waste
  from no waste. The direct test, dollars per dollar, says "cannot tell", and so do we.

## What we found out about the results

- **The slip in the blinding made no difference.** With the 32 votes with copied counts put back, the primary estimate moves from +0.239% to
  +0.240%.
- **The study can say far less about dollars per dollar than it promised.** `docs/power.md` gives $0.63 as the smallest effect it could
  see. The scrambled data were wrong for this one number. Scrambling also cut the link between losing and trying again, so on them a
  narrow yes brought new bond money worth 2.6% of home values. In truth half of the narrow losers win within three years, and a narrow yes
  brings only 1.2% more. The error bar is three times as wide: the smallest effect that the study could see is about $1.90. (An earlier
  version of this page gave 2.0% and 0.9%. Those figures were scaled down for homes that the price index covers but that lie outside the
  place.)
- **The clearest figure of the study was not on our list of main numbers.** What a school bond builds is in the headline, but the five tests were
  planned for home values, new homes, population, and the spending and taxes of all places together. A reviewer noticed. We then ran the tests on
  the school bond figures (`school_tests.py`). Building in the first year passes three of them, gets a warning on the traits (p = 0.02) and fails
  the one on missing data (p = 0.003). By our rule that makes it "not credible". We keep it, because the reason is plain: there are no accounts
  for the oldest votes and none yet for the newest, and winners and losers are not spread evenly over those years. Of the votes of 1993 to 2021,
  99.7% have their accounts. There the test passes (p = 0.11), and the figure is the same: +22.7% of the budget instead of +22.6%. Building in the
  second year gets two warnings, borrowing in the year of the vote none.
- **The shares after a narrow no are not lower limits.** We had written "at least" before them, because our lists lack some later votes. But later
  votes of unknown kind count as new, and some of those are renewals. Counting only later votes known to be new, 54% instead of 57% of the school
  losses within five points were followed by a win within three years, and 21% instead of 25% of the others (`after_a_loss.csv`).
- **City, town and county accounts cannot be trusted near the line.** After narrowly passed bonds the estimates for local taxes and for building
  have the wrong sign: -5.6% of the budget (p = 0.009) and -5.4% (p = 0.043). A yes to a bond should not lower either. Leaving out any one state
  or period leaves most of the figure for taxes. The votes of 2003 to 2009 are behind the one for building: without them it is -0.4%
  (p = 0.91). We draw no conclusion about these budgets.
- **Two answers on budgets depend on choices.** Total spending of all places is +6.0% of the budget (1.4 to 9.2), but without Texas, or in half
  the window, zero is no longer ruled out. Local tax revenue is +1.0% (-0.5 to 2.0) in the chosen window and +1.6% (0.6 to 2.4) in one twice as
  wide. The figures for school bonds, on which the text rests, do not have this problem.
- **Another agent tried to overturn the main result** ([`replication/versions/`](../replication/versions/)). It ran 382 versions: other windows,
  curves, weights, years, price indexes and parts of the votes. The middle one is +0.3%, the extremes are -2.0% and +2.2%. In four of them the interval leaves out zero. On scrambled votes the same
  versions give 20 on average and 6 in the middle run. Two of our own 42 cuts leave out zero as well: taxes alone (+1.1%, 0.1 to 2.4) and
  Louisiana alone (+5.0%, 1.6 to 9.4). Chance gives about two. Measured against places of the same kind in the same county, taxes alone come to +0.2% (-0.6 to 1.1).
- **On scrambled votes the interval of the primary estimate was honest there too**: 3,000 scrambles by the same agent gave 4.9% false alarms.

## Added, and exploratory

- **The method of a published study on our votes** (`published_recipe.py`). Our result for school bonds contradicts
  [Biasi, Lafortune and Schönholzer](https://docs.iza.org/dp16713.pdf), who find home prices 4.2% higher after five to eight years. (They write 7%, in
  percent of 1989 prices.) They compare winners with those losers that pass no bond in the next ten years; the table fixed in advance compares with
  all losers, so it is not like for like. With a method that keeps those losers their own gain is smaller, and every yearly interval holds zero
  (their Figure A16).
  - We first copied parts of their method and found no gain: -2.7% (-5.6 to 0.3). A reviewer then showed that we had left out the heart of their
    equation, the terms for every other bond vote of the same district. With them our votes show a gain much like theirs: +4.8% (1.2 to 8.4).
  - **All of that gain comes from one district, Los Angeles.** The method counts pupils, so this district holds a tenth of the weight. It passed four
    bonds from 2002 to 2008, by 9 to 14 points, and its home prices rose 40% from 2002 to 2010, against about 14% in the other districts of
    California. Without it the same equation gives -1.0% (-2.9 to 0.9), and with every district counting alike -0.9% (-2.1 to 0.2). Leaving out any
    other of the 25 largest districts changes little (4.4 to 5.1).
  - The interval around +4.8% is also too narrow. The reviewer swapped the price histories of similar districts, so that there was nothing to find: 44
    of 54 results looked significant with Los Angeles in, and 3 of 60 without.
  - The authors write that their own estimates "remain robust when we do not use weights" (footnote 27). On our votes the gain is gone when every
    district counts alike.
  - The paper names a school year by its spring and groups votes by district and year, but does not say into which year a November vote falls. We date votes
    by calendar year. By school year the same equation gives +2.8% (-0.2 to 5.9), and -2.7% (-4.6 to -0.7) without Los Angeles.
  - So on our data the gain does not come from close votes but from one large district. We have not seen the authors' data and cannot say whether the
    same holds there.
- **Numbers that reviewers asked for** (`added.py`): school bonds alone, everything but school bonds, taxes against bonds, budgets without school
  bonds, the wrong-signed accounts cut by period and state, local taxes in percent of those taxes, and the main result without the lists whose
  websites turn away AI training crawlers. They explain the results and decide nothing. One of them leaves out zero: everything but school bonds gives
  +0.9% (0.05 to 2.2, p = 0.04) on home values. Those are for the most part the same votes as "taxes alone".
- **What goes with a win at the next try** (`after_a_loss.py`): the same table by kind of place, and a comparison among similar first losses.
- **The look-alike test turned out to be easy.** Its two deciding rows compare matched towns with the close votes. We had not planned
  to compare *unmatched* towns on the same votes. Doing so shows that they come as close as the matched ones (+0.1% against +0.2%, where the
  close votes say +0.1%). With an answer near zero, even a method that always says "nothing" would have agreed. So the test does not show that
  matching helps. For population it does: compared with all places that had not asked, yes-towns seem to gain 2.3%, which the close
  votes contradict, and matching takes the gain away.
- **One of the four versions with twins that voted no leaves out zero.** With more traits matched and only votes within five points, home values come
  out 0.9% higher after a yes (0.3 to 1.4). The other three say 0.1% to 0.2%, and all of those hold zero. The close votes cannot tell whether that one
  is off: the gap is 0.8 points (-0.3 to 1.6).
- **A harder test, on school bonds** (`look_alike_schools.py`). There the right answer is large for some outcomes and near zero for others. The
  order of things: a reviewer first tried 14 school outcomes with code of their own and reported that the look-alikes came out higher than the close
  votes in all 14, clearly so in 5. We then wrote down our outcomes, the rows that decide and the words, tried the code on scrambled votes,
  committed all of it (`33c45b2`), and only then ran it on the real votes. So the rules came before our numbers but not before that first look.

## Mistakes left as they are

- The sales tax of Placerville, California, of November 2016 is labeled a renewal, though it was new. It is therefore missing from the sample.
- A bond of the Miami Valley Career Technology Center in Ohio has an amount of 3.46 quadrillion dollars on file. Bonds that large are left out of
  every table that uses amounts.
- **The side question on alcohol and road deaths** (found on 25 December 2026, while the extra sources were being checked). In two Louisiana votes a yes
  *forbids* sales, and we counted it as allowing them: Mer Rouge, 4 October 2003 (89 to 139), and Red River Parish, 1 May 2010 (707 to 634). Five
  Minnesota votes were about closing or keeping the town's own liquor store and are neither freer nor stricter. (Four are left out in the later checks. The fifth, Spring Grove in 2022, is still in and changes no number after the votes.) With the two turned around, deaths in crashes with a drinker
  come out at -0.13 per 100,000 instead of -0.14 (-4.05 to +4.71), and all road deaths at -1.85 instead of -1.80 (-7.90 to +5.46).
- **The intervals of that side question are too narrow.** Places count by their residents there, 100,000 at most, so a few large places carry the
  result. In 200 trials in which chance picked the winners, the intervals left out zero in 10.0% (deaths with a drinker) and 11.5% (all road deaths), where 5% is
  right. The answer "no clear change" stands, since wider intervals hold zero all the more. The other results do not use these weights.

### Found while the extra sources were read

On 25 and 26 December 2026, about 16,100 votes of the study were held against a second record, made by someone else. The results were known by then, so no vote was changed.
[`extra_sources.md`](extra_sources.md) computes the main number again with the second records in place. Counts from lists that may not be passed on are not repeated here.

- **Twenty-three wrong winners.** For four votes in Connecticut (the sewer question of Mansfield in 2011 and the three of East Hartford) the rule and the numbers show that they failed, but no paper says so.
  - *A rule that we had missed, seven votes in Connecticut.* For bonds above 1% of the town's yearly budget, Mansfield's charter asks for yes votes from 15% of all registered voters. So two bond votes of 3 November 2009 and two of 8 November 2011 failed, though most
    voters said yes. East Hartford's charter asked until 2022 that a fifth of the registered voters take part. On 3 November 2015 fewer did, so its three questions failed.
  - *Only a part of the votes, seven.* The list has one county where the place lies in two or three. Waelder schools, Texas, twice (6 May 2023): 146 to 59 and 139 to 62 in the list, really 155 to 185 and 149 to 187
    ([Gonzales Inquirer](https://gonzalesinquirer.com/stories/waelder-isd-voters-reject-bond-measures-for-third-time,62794)). Baytown, Texas, a golf course bond (3 November 2015): 1,602 to 1,550 in one county, 1,764 to 1,819 in both,
    ["Failed"](https://www.baytown.org/DocumentCenter/View/20469/City-of-Baytown-Election-History-2026-PDF) in the city's register. Four in Ohio: Logan Elm schools (5 November 2013) passed in the list and lost by
    [1,742 to 1,992](https://www.logandaily.com/news/logan-elm-construction-levy-fails/article_f26cfad7-c998-5813-b356-bcf494a9a807.html) in both counties. Riverdale schools (7 November 2023) passed in the list and lost by six votes when its three counties are counted together, as a web search quotes a local TV station.
    Licking Heights schools (7 May 2013) lost in the list, which lacks the other county's 1,110 to 495. The board [charged the levy](https://www.lhschools.org/Downloads/January%2017,%202017%20Regular%20Meeting%20Minutes.pdf). Alexander schools (7 May 2019) lost in the list and
    [passed by one vote](https://www.bricker.com/compliance-connections/One-vote-claims-victory-for-Athens-County-school-district) after the recount.
  - *Yes and no exchanged, five, all in Ohio.* Genoa schools (4 November 2014) lost by 1,365 to 1,671. Cloverleaf schools (5 November 2013) lost with 44.5% yes in the county's own report. The income tax of the Pleasant schools and a levy of the River Valley schools, both in Marion County
    (4 May 2010), [both failed](https://www.mariononline.com/news/2010/05/pleasant-rv-school-levies-fail-pleasant-fire-passes/). A levy of the Clyde-Green Springs schools (2 August 2011) was defeated too: after a vote in May 2013 the newspaper The Courier (Findlay) wrote of the fifth defeat in a row, as a web search quotes it.
    The district had asked again three months after the vote. We found no final count.
    All five passed in the list.
  - *The count of election night, four.* Amity schools, Oregon (17 May 2022), lost in the list and won by 781 to 757 in the end. Three in Ohio: Huber Heights schools (6 May 2025) passed in the list, lost by three votes in the end, and
    [a recount confirmed it](https://www.whio.com/news/local/local-school-levy-fails-by-3-votes-after-recount/WGAW2KFUZ5E2BKSL5ETMBASQBU/). Buckeye Valley schools (3 November 2015) lost in the list, had a tie of 3,312 to 3,312 in the official count, and passed by
    [3,312 to 3,310 after the recount](https://www.bricker.com/insights/publications/Buckeye-Valley-School-District-bond-issue-passes-after-recount). The income tax of the Ridgedale schools (17 March 2020) lost in the list and passed by 538 to 536
    in the official count, as a web search quotes the radio station [WMRN](https://wmrn.iheart.com/content/2020-05-18-ridgedale-levy-passes-recount-ordered-next-week/). The state charges the tax since January 2021.
- **Seven that we could not settle.** Two are votes of Mansfield, Connecticut (8 November 2005). They failed if the rule on registered voters held then, which is likely. Five are bonds in Texas that do not fit the state's table of debts. Commerce and the Sweetwater schools (7 May 2016),
  the Sabine Pass schools (7 November 2017) and Haltom City (3 November 2020) said yes in the list, but the table has no bond of the next two years that fits (Haltom City asked again in May 2021 and sold bonds after that). Ivanhoe (5 May 2018) said no, and yet a bond much like it was sold in 2019. A town need not sell a bond that has passed, so most of the five are probably right.
  Four others were open at first and turned out as the study has them: Clovis schools and a service area in Marin County,
  California (both 2001), the Central Point schools, Oregon (1998), and a sales tax of Cedaredge, Colorado (2015).
- **Early counts.** The school boards associations of Ohio and Oregon often print the count of election night. In about half of their votes the share of yes votes differs from the official one by more than
  0.1 points, and in one of twenty by more than one point. California's archive has such counts too, for example for Sonoma County in November 2014.
- **One county missing.** Michigan's treasury, the Texas Bond Review Board and the two associations sometimes have the votes of one county only. In Michigan we know of more than 50 school votes that lack a county. The winner is the same wherever the whole count is known,
  but for 25 of them we have not found it. Buckley schools (8 November 2011) are probably one more: they have 136 to 171 in the list, and Grand Traverse County alone counted 62 to 169. About ten more lack votes of their own county: Harper Creek schools (7 May 2024) have 470 to 805 in the list and 885 to 1,325 in the county's table, Algonac schools (8 November 2016) 937 to 970 and 3,334 to 3,935. In Texas it is so for Northwest schools (1 May 2021, four questions), Friendswood (2013) and Austin (2012, seven questions). In
  Ohio we know of more than 20 such votes.
- **Counts of another question, or with a slip,** all with the same winner:
  - LandVote: Fremont Township, Illinois (2002), Glen Ellyn Park District, Illinois (2022), Verona and Tinton Falls, New Jersey (2019 and 2005), North Whitehall, Pennsylvania (2026), Rye, New Hampshire (2014),
    Brevard County, Florida (2022), St. Lucie County and Pasco County, Florida (2002 and March 2004, by 70 and 15 votes), Laguna Beach, California (1990), and West Jordan, Utah (2004). The count for Draper, Utah (2004), lacks its few voters in a second county.
  - California: Patterson (2004), West Sonoma schools (2010) and Amador County (2012).
  - Texas: Elgin schools (2 November 2021: 1,466 to 808, not 1,143 to 1,118), El Paso (6 November 2012: 109,256 to 36,013, not 59,548 to 22,563) and San Antonio (12 May 2007: 48,057 to 22,025, not 19,477 to 8,501).
  - Ohio: Tecumseh schools (2013: about 1,000 yes votes are missing, so a close loss looks like a clear one), Ayersville schools (2021: two questions exchanged), Van Buren schools (2020), and Richmond Township (2011: the no votes and the total stand in place of yes and no).
  - Oregon: Gervais schools (May 2022), Gladstone (May 2025) and Cascade schools (May 2026, the count of another question).
  - Michigan: Galesburg-Augusta schools (2021: 1,176 to 594 in the list, 1,176 to 1,032 in the county's report, so 3 points from the line and not 16). Three votes of the Port Huron and Marysville schools (2016 and 2024) are off by at most ten votes.
  - Elsewhere: the two questions of Berkeley County, South Carolina (2014), which are exchanged, three votes of Bethlehem and Newburgh, New York, by 1 to 93 ballots, and five votes in Wisconsin:
    two of the Elkhorn schools (2023 and 2024), one of the North Lakeland schools (2 April 2024, without the 109 no votes of one town), Shorewood schools (4 April 2023: 4,540 to 1,804, not 2,620 to 924) and Whitnall schools (5 November 2024: 7,160 to 3,944, not 7,160 to 3,844).
- **Amounts.** Mansfield, Connecticut (2006): $200,000, not $2,000,000. New London, Connecticut (2014): $1,100,000, not $11,000,000. Morrow schools, Oregon (2025): the bond was $204.4 million, the list has only the part that the state would add.
- **Labels and days.** The bonds of Sarasota County, Florida, for the Legacy Trail (6 November 2018) are labeled a renewal, though they were new. Of 856 votes that stand in both lists of Ohio, the school boards association calls 15 new that the state calls renewals, and 9 the other way round. The study uses the state's label for all of them. But 2,669 votes stand in the
  association's list only, and a few in a hundred of these may have a wrong label too. 79 income taxes of Ohio's schools passed as "new" where the district already had such a tax, and after 29 of these votes the rate did not rise: they only kept an old tax. Nobody can say this for votes that lost, so the labels stay.
  An income tax of the village of Genoa, Ohio (2005), counts as new and only moved the money of an old one. At least 45 levies in Ohio, 20 of them of townships, renew an old tax and lower it at the same time and are not marked as lower. They enter only where renewals are kept in.
  45 votes in Oregon's list stand one day late, one of 2011 stands on a Monday, and a vote of Stookey Township, Illinois (2004), stands on 1 June and was on 16 March. The bond vote of Mascoutah, Illinois, stands on 2 April 2001 and was a day later. One of the Gillett schools, Wisconsin, stands on 9 November 2022 and was a day earlier.
  A park tax of Port St. Lucie, Florida (July 1995), was a vote that did not bind the city. For a question on liquor in Minneapolis (6 November 2018) the list asks for 51%, and the city's page says 55%. It had 72%.
- **Votes given to another place of the same name.** Smithfield, a former village in Ohio (five questions), and LaMoure and Willow, two cities in North Dakota (four), were linked to townships. None of the nine has a home
  value on file and none came within five points, so no number changes. The bond vote of Mascoutah was held by the city and is linked to the township.
- **A win that had no effect.** Barling, Arkansas, voted 1,082 to 546 on 6 November 2012 to allow alcohol, and a court [threw the vote out](https://talkbusiness.net/2014/02/barling-board-seeks-support-to-change-arkansas-liquor-law/). The list has it as passed. It was far from the line.

The files in [`data/extra/second_source/`](../data/extra/second_source/) name most differences in lists that we may share, and who was right where that could be found out. Votes that were looked up one by one have no note there.

## Changes to published files that leave every number alone, or nearly

- The yearly tables of road deaths and building permits had been made with an older version of the program that matches names, and were made again.
  In the table of side questions, 4 of 38 rows moved, by less than 0.05 each: road deaths after votes on alcohol. No other number changed.
- The names of private people were cut out of about 90 question titles, after the ids of the votes had been worked out from the full titles.
- One sentence in `power.md` was wrong and was taken out. The page says so itself.
- The part on published studies above used to say that two studies had used this design before us. There are more, and the text now says so.
