# Close Calls: analysis plan

*Written 22 December 2026, before any vote was linked to any outcome. The commit that adds this file is
the timestamp. Anything done differently later is listed in [`deviations.md`](deviations.md).*

**What had been looked at when this was written:** vote counts, dates, amounts and descriptions from
Massachusetts, Texas, Wisconsin, Washington, Louisiana, Ohio and LandVote. **What had not:** any outcome
(home values, permits, population, budgets, test scores, crashes) compared across places that passed and
rejected a measure.

## The idea

The United States has about 90,000 local governments. They make different choices, in public, all the time.
If two similar towns choose differently, the difference in what follows tells us what the choice did.

The hard part is the word *similar*. Towns that choose differently usually differ in other ways too: a
town that votes to raise its own taxes is often richer, growing, or more optimistic than one that refuses.

Close votes solve this. A measure that passes 50.4 to 49.6 and one that fails 49.6 to 50.4 are separated by
a handful of ballots: the weather, a school play, one family on holiday. Near the threshold, which side a
town lands on is close to a coin toss. That is an experiment nobody had to run.

## Questions

1. **What did it buy?** When voters narrowly approve a local tax or bond rather than narrowly reject it, how
   much more does the government actually raise and spend?
2. **Was it worth it?** What happens to home values? In standard theory this one number sums up the bargain.
   Buyers pay more for better services and less for higher taxes, so if values *rise* after a narrow yes, the
   people who live there valued the spending above its cost; if they *fall*, below it.
3. **Which services?** Does the answer differ for schools, roads, police and fire, parks and libraries, water
   and sewers, and general budgets?
4. **Does the town grow?** New housing permits and population.
5. **Can look-alike towns replace coin-flip towns?** Close votes exist only for questions put to voters. Most
   local choices are not. So: if we ignore the vote counts and just match each town that said yes to its most
   similar town that said no, do we recover the coin-flip answer? This tests the original idea itself.

## Data

**Votes.** Every local ballot measure with vote counts we can lawfully obtain in bulk, put into one format:
place, date, yes, no, the share needed to pass, purpose, type (tax, bond, levy-limit override, other), new or
renewal, amount where given.

Excluded: candidate races, recalls, statewide and advisory questions, measures without counts, measures with
fewer than 20 votes, exact duplicates, and any measure whose recorded result contradicts its own counts and
threshold and cannot be resolved from the source.

**Outcomes.** Home values (Zillow Home Value Index by city, monthly from 2000; FHFA tract index for school
districts and earlier years), housing units permitted (Census Building Permits Survey), population (Census
estimates), and public finances (Massachusetts Division of Local Services; NCES F-33 for school districts;
Census of Governments elsewhere). Test scores, crashes and crime are used only in the exploratory section.

## Design

For each measure the **margin** is the yes share minus the share required, in percentage points. A measure at
+0.4 barely passed; at -0.4, barely failed.

**Outcome.** The change in the log outcome from just before the vote to *k* years after it, minus the average
change over the same months for all places of that kind in the same state. For home values the baseline is
three months before the vote, so that smoothing in the index cannot leak later information into it.

**Estimate.** The jump in that change at a margin of zero: local linear regression on each side, triangular
weights, mean-squared-error-optimal bandwidth, and robust bias-corrected 95% confidence intervals
(Calonico, Cattaneo and Titiunik), clustered by government. Where one government asks several questions on one day, its
questions share a total weight of one. The regression adjusts for the place's own trend in the three years
before the vote, which sharpens the estimate; the unadjusted version is always reported beside it.

**Primary estimate (one number).** Effect of narrowly passing, on home values three years later, pooled over
all new or increased local taxes and bonds.

**Secondary family.** Home values (3 years), permits (total over years 1 to 3) and population (5 years), for each
purpose with at least 200 measures within 5 points of the threshold. Reported with false-discovery-rate
q-values across the whole family; "credible" means q < 0.10.

**First stage.** Revenue and spending in the years after the vote, wherever annual finance data exist. If a yes
does not visibly change the budget, no later effect can be attributed to it.

**Second tries.** A town that narrowly says no often asks again. We report how often, and the share that pass
within three years. Main estimates are the effect of *winning this vote*. We also scale them by the difference
in ever passing within three years.

## Checks that could sink a result

Each is run for every headline number and reported whether or not it passes.

1. **Before the vote, nothing.** The same estimate for the years *before* the vote must be near zero.
2. **No sorting at the line.** The number of measures must not jump at the threshold (a density test). Results
   that pass suspiciously often by a hair would mean the coin was not fair.
3. **Same towns on both sides.** Population, income, home values and prior trend must not jump at zero.
4. **Fake thresholds.** The estimate at false cut-offs (3, 5 and 8 points either side) should be near zero.
5. **Bandwidth.** Half and double the chosen bandwidth.
6. **Doughnut.** Drop votes within 0.25 points, in case recounts matter.
7. **Leave one state out.** No headline may depend on one state without saying so.
8. **Linking.** The chance that a measure is matched to outcome data must not jump at zero.

## Blinding

All pipeline debugging, coverage counts and power calculations are done on **scrambled** data, in which the
sign of each government-day's margin is flipped at random. The real sign is switched on only after the code
passes its tests on simulated data with known effects and the smallest detectable effects have been written down.
A result of "no effect" is only worth reporting with the size of effect we could have seen.

## Testing the look-alike method (question 5)

On the same measures, and the same outcome, compare the close-vote estimate with what an analyst would get who
did not have the vote counts:

- **Naive:** places that passed against places that failed, any margin.
- **Twins who also voted:** each yes-town against its most similar no-town, matched on state, year, population,
  home value and prior trends.
- **Twins who never voted:** each yes-town against its most similar town with no measure in that window. This is
  what most real policy comparisons have to rely on.

The gap between each and the close-vote estimate is that method's bias. Both the size of the gap and whether the
twin comparison passes its *own* pre-vote test are reported, because the second is all a real analyst can see.

## Exploratory, and labelled as such

School taxes and test scores; alcohol sales votes and fatal crashes; open-space measures; growth limits and
permits. These did not get a power calculation in advance and are leads, not findings.

## What would change our minds

If the first stage is missing, or the density or pre-vote checks fail, the affected estimate is reported as
**not credible**, whatever its p-value. If the pooled home-value effect is indistinguishable from zero with a tight
interval, that is the headline: voters at the margin were getting about what they paid for.
