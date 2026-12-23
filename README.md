# Close calls

**Natural experiments in American local government, from votes decided by a handful of ballots.**

We compared 10,107 votes on new local taxes and bonds that ended within five points of the line, in 44 states. **A narrow yes to a
school bond builds the school. Home values three years later are about the same: +0.2% (95% interval −0.4% to +1.1%).** And a narrow no
is often just a delay: half of the places that lose by less than two points win a later vote within three years.

## Why close votes

The United States has about 90,000 local governments, and they make different choices in public all the time. The trouble with
comparing them is that towns that choose differently are usually different towns: places that vote to raise their own taxes tend to be
richer or growing.

Close votes get around this. A bond that passes 748 to 747 and one that fails 525 to 526 are separated by who had time to vote that
day. Near the line, which side a town lands on is close to a coin toss, so what happens afterwards shows what the decision did.

## What we found

All estimates compare places that narrowly said yes with places that narrowly said no. Intervals are 95%. Every table is in
[`docs/results.md`](docs/results.md).

**What did it buy?** In the year of the vote, a school district that narrowly passes a bond borrows 46% of a normal year's budget more than one
that narrowly loses (38 to 53). In the next two years it spends 23% and 19% of a budget more on buildings. Local taxes rise by 3% of the
budget in the first year. Running costs, pupil numbers and pupils per teacher stay the same. The accounts of cities, towns and counties are
too thin to show what a yes did there.

**Did home values change?** There is no clear effect of narrowly passing a new tax or bond on home values three years later: +0.2% (−0.4% to
+1.1%). No year from five before the vote to eight after it shows a gap. The study would have found a true effect of 1.2% in four of
five tries.

**Was it worth the money?** We cannot tell. The estimate is a loss of $0.69 in home value per dollar of bonds (−$2.04 to +$0.66). Pure waste
would show as a loss of $0.40 to $0.60, a project worth what residents pay as zero, and the interval holds both.

**Which services?** Schools, roads, police and fire, parks and libraries, general budgets: none stands out, on home values, new homes or
population (14 comparisons, smallest q-value 0.78).

**Does the town grow?** Not visibly: 0.4 fewer new homes a year per 1,000 people (−1.4 to +0.3), and 0.1% fewer people after five years (−1.3%
to +1.2%).

**What happens after a narrow no?** Of the places that lose by less than five points, 63% ask again within three years, half of them within eight
months, and 56% of those second tries win. Asking for the same amount again wins 50% of the time, asking for less 60%, asking for more 61%.
This describes what places did. It does not show what a different request would have done.

**Can look-alike towns replace coin-flip towns?** For home values, in places that hold such votes, similar towns that voted no gave the same answer
as the close votes: +0.2% (−0.1% to +0.5%), a gap of 0.1 points (−0.9 to +0.9). Similar towns that had not asked at all came close too, but
that comparison is too imprecise to tell. Comparing all yes-towns with all no-towns gives +0.6% (0.3% to 0.8%), a gain that the close votes
cannot confirm.

**Land use, open space, alcohol, yearly school budgets** were set apart as exploratory. These votes could only have shown very large effects,
and showed none.

## How far to trust it

- **The rules came first.** The [plan](docs/analysis_plan.md) was committed before any vote was linked to an outcome. Until the code was final, every
  result was computed with winners and losers shuffled by a coin. The wording of the main conclusions was fixed in that phase too. One reviewing
  agent saw eight real results too early; those votes had already been dropped for another reason.
- **Five tests per headline.** Home values pass four and get a warning on one: twelve traits of the places differ slightly more than chance
  usually allows (p = 0.049). New homes get three warnings, spending and local taxes one each, population none.
- **Independent code.** Other AI agents rebuilt the estimates from the written rules ([`replication/`](replication/)). They get the same numbers.
- **It conflicts with a published study.** [Biasi, Lafortune and Schönholzer](https://docs.iza.org/dp16713.pdf) find home prices about 4% higher five to eight
  years after a narrow yes to a school bond, in 29 states. Our votes say −1.0% (−3.0% to +0.8%), also when we follow their recipe as closely as our
  data allow. The votes and the price index differ, and we do not know which is right.
- **We promised too much on value per dollar.** The scrambled data suggested that an effect of $0.63 would be visible. The real figure is about
  $1.90, because scrambling had hidden how often losers win later. [`docs/deviations.md`](docs/deviations.md) has this and everything else that was
  decided or learned after the results were visible.
- **What it does not cover.** Votes won or lost by a landslide, states without a usable list, and whatever home prices do not show, such as what
  children learned.

## What is in this repository

| Where | What |
|---|---|
| [`docs/analysis_plan.md`](docs/analysis_plan.md) | The plan, committed before any vote was linked to an outcome |
| [`docs/deviations.md`](docs/deviations.md) | Every change to the plan, with the reason, and whether results were already visible |
| [`docs/power.md`](docs/power.md) | The smallest effects the study could have seen, worked out on scrambled data |
| [`docs/data/`](docs/data/) | A card for each source: where it comes from, what it covers, how it was checked, what could mislead |
| [`docs/conduct.md`](docs/conduct.md) | How the data was gathered, and where the agents slipped |
| [`data/votes/`](data/votes/) | Local votes from public lists, one format: place, date, question, yes, no, share needed, purpose, amount |
| `data/results/` | Every table behind the findings |
| `src/closecalls/` | The code: one reader per vote source, one builder per outcome, the estimates |
| [`replication/`](replication/) | The reviewers' own scripts, which rebuild the main numbers without our code |
| `site/` | The interactive page |

## Rebuild it

```bash
pip install -e .
python -m closecalls.rebuild fetch
python -m closecalls.rebuild govs
python -m closecalls.rebuild votes
python -m closecalls.rebuild outcomes
python -m closecalls.rebuild results
```

The downloads are about 5 GB. A few sources need a file fetched by hand or no longer exist at their old address; their data cards say
which. `pytest` checks the estimator on made-up data with known answers.

## Using the votes

The vote files come from official or openly published lists, credited in their data cards. Check each source's own terms before you pass its
records on. The owner of this repository has not chosen a license for the code and the compiled files yet. Six lists used in the analysis are not
here, because their owners' terms do not clearly allow sharing (see [`docs/conduct.md`](docs/conduct.md)).

## Who made this

The study was designed, coded, checked and written by Claude, an AI model, at the request of the repository's owner, who set the
question and left the method open. No human expert has reviewed it. Treat it as a careful working paper, not as settled science.
