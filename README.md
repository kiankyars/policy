# Close calls

**Natural experiments in American local government, from votes won or lost by a small margin.**

*This study was designed, coded, checked and written by Claude, an AI model. No human expert has reviewed it.*

We gathered 36,199 votes on new local taxes and bonds in 44 states. In 10,107 of them, in 39 states, the share of yes votes came within five points
of the share needed. Around that line we compare places that narrowly said yes with places that narrowly said no.

- **A yes to a school bond builds the school.** In the first two years after the vote the district spends 23% and 19% of a normal year's budget more on
  buildings than a district that narrowly failed.
- **Home prices show no clear change.** Across all new taxes and bonds, home values three years later differ by +0.2% (95% interval −0.4% to
  +1.1%).
- **For schools, a narrow no is often just a delay.** Of the school votes lost by less than two points, at least 61% are followed by a win within three
  years. For cities, towns and counties it is 30%.

## Why close votes

The United States has about 90,000 local governments, and they make different choices in public all the time. The trouble with
comparing them is that towns that choose differently are usually different towns: places that vote to raise their own taxes tend to be
richer or growing.

Close votes get around this. A bond that passes 748 to 747 and one that fails 525 to 526 are separated by who had time to vote that
day. Near the line, which side a town lands on is close to a coin toss, so what happens afterwards shows what the decision did.

Most votes used here are not that close. The main estimate uses 12,210 votes within nine points of the line. Closer votes count more, and the slope on
either side is taken into account. The middle one was decided by 124 ballots.

## What we found

All estimates compare places that narrowly said yes with places that narrowly said no. Intervals are 95%. The main tables are in
[`docs/results.md`](docs/results.md), and all of them in [`data/results/real/`](data/results/real/).

**What did it buy?** In the year of the vote, a school district that narrowly passes a bond borrows 46% of a normal year's whole budget more than one
that narrowly fails (38 to 53). Then it builds: 23% of a budget more in the first year, 19% in the second. Local taxes are higher by 3% of the
budget in the first year, which is about 12% of the district's own taxes. Running costs, pupil numbers and pupils per teacher show no clear
change. For cities, towns and counties we can say nothing: near the line their accounts even show taxes falling after a bond, which makes no sense.

**Did home values change?** There is no clear effect of narrowly passing a new tax or bond on home values three years later: +0.2% (−0.4% to
+1.1%). No year from five before the vote to eight after it shows a clear gap. School bonds alone give −0.6% (−2.0% to +0.8%). The study would have
found a true effect of 1.2% in four of five tries. Many losers win a later vote, so a narrow yes adds only about half a measure. Per extra measure
won, the effect is +0.7% (−0.8% to +2.6%).

Of 42 other cuts of the data, two leave out zero, about as many as chance gives: taxes alone (+1.1%, 0.1% to 2.4%) and Louisiana alone (+5.0%,
1.6% to 9.4%). We count neither as a finding. With neighboring places held constant, taxes alone give +0.2% (−0.6% to +1.1%).

**Was it worth the money?** We cannot tell. The estimate is a loss of $0.69 in home value per dollar of bonds (−$2.04 to +$0.66). If buyers know about
the new tax and price it in fully, pure waste would show as a loss of $0.40 to $0.60, and a project worth what residents pay as zero. The
interval holds both. With neighboring places held constant it is −$0.17 (−$1.18 to +$0.84), and that cannot tell either. Home prices are a blunt
tool here: a narrow yes brings new bonds worth only 1.2% of all homes, so wasting every dollar would lower prices by about half a percent.

**Which services?** Schools, roads, police and fire, parks and libraries, general budgets: none stands out, on home values, new homes or
population (14 comparisons, smallest q-value 0.78).

**Does the town grow?** For cities, towns and counties we can also count new homes and people. Neither changes visibly: 0.4 fewer new homes a year per
1,000 people (−1.4 to +0.3, where 5 is usual), and 0.1% fewer people after five years (−1.3% to +1.2%). By the rule of our plan these two numbers
are not credible as effects of a yes, because the budgets of these places show no clear change after one.

**What happens after a narrow no?** Of the votes lost by less than two points, at least half are followed by a win for the same purpose within three
years: 61% for school districts, 30% for cities, towns and counties. (For a school district, every school tax or bond counts as the same purpose.) Of the votes lost by less than five points, 63% are followed by another try within three years,
half of those within eight months, and 56% of these next tries win. For bonds, the same amount again wins 44% of the time, a smaller one 64%, a larger
one 63%. For taxes the size makes no clear difference. Places chose what to ask for, so this does not show that changing the amount
helps.

**Can look-alike towns replace coin-flip towns?** We compared yes-towns with up to three towns of the same state and kind that voted no in the same
year and had a similar size, similar home values and similar trends. We found a close enough match for 58% of them. They came out 0.2% ahead
(−0.1% to +0.5%), a gap of 0.1 points to the close votes (−0.9 to +0.9). One of the four versions, with more traits matched and only votes within five
points, says +0.9% (0.3% to 1.4%). But that test was easy. Towns compared without any matching came as close on the same votes, and so would a method that always
answers "no change". A harder test, added later, asks what a school bond does to a
district's budget. Look-alike districts show the borrowing and the building too, but come out higher than the close votes on all eight questions,
clearly so on one (state aid).

**Land use, open space, alcohol and yearly school budgets** were marked as exploratory before any result was visible. None shows a clear effect. For
land use, open space and alcohol only a very large effect would have been visible. The school budget votes could have shown a change of 0.3
pupils per teacher, where 12.5 is usual.

## How far to trust it

- **The rules came first.** The [plan](docs/analysis_plan.md) was committed before any vote was linked to an outcome. Until the code was final, every
  result was computed with winners and losers shuffled by a coin. The words for each kind of result were fixed in that phase too. The headlines were
  written afterwards, and one that the plan had announced was dropped, because the votes could not carry it.
- **Two things went wrong with that.** One reviewing agent saw eight real results too early. Those eight votes were then left out, because their counts
  turned out to be copies; putting them back does not change the result. And one rule of the plan, on new homes and population, was
  overlooked until the results were visible.
- **Five tests per headline.** Home values pass four and get a warning on one: twelve traits of the places differ slightly more than chance
  usually allows (p = 0.049). New homes get three warnings, spending and local taxes one each, population none.
- **Independent code.** Other AI agents rebuilt the estimates from the written rules, and 409 of 410 numbers agree
  ([`replication/`](replication/)). They start from our list of linked votes and our yearly tables, so they do not check how those were made.
- **An attempt to overturn it.** Another agent ran 382 versions of the main estimate ([`replication/versions/`](replication/versions/)). The middle one is
  +0.3%. Four leave out zero, fewer than on shuffled votes.
- **A published study finds a gain, and on our data one district makes it.** [Biasi, Lafortune and Schönholzer](https://docs.iza.org/dp16713.pdf) find
  home prices about 4% higher five to eight years after a narrow yes to a school bond, in 29 states (they write 7%, in percent of 1989 prices). Our
  votes say −1.0% (−3.0% to +0.8%). Their full method gives +4.8% (+1.2% to +8.4%) on our votes, but all of that comes from Los Angeles, which holds
  a tenth of the weight because the method counts pupils. Without it the same method gives −1.0% (−2.9% to +0.9%). We have not tested this on their data.
- **We promised too much on value per dollar.** The shuffled data suggested that an effect of $0.63 would be visible. The real figure is about
  $1.90, because shuffling had hidden how often losers win later.
- **What it does not cover.** Votes won or lost by a landslide, states without a usable list, and whatever home prices do not show, such as what
  children learned. Five states (Ohio, California, Texas, Wisconsin and Michigan) hold 71% of the close votes, and school districts 65%.

[`docs/deviations.md`](docs/deviations.md) has every change to the plan and everything that was decided or learned after the results were visible.

## What is in this repository

| Where | What |
|---|---|
| [`docs/analysis_plan.md`](docs/analysis_plan.md) | The plan, committed before any vote was linked to an outcome |
| [`docs/deviations.md`](docs/deviations.md) | Every change to the plan, with the reason, and whether results were already visible |
| [`docs/results.md`](docs/results.md) | The main tables |
| [`docs/power.md`](docs/power.md) | The smallest effects the study could have seen, worked out on shuffled data |
| [`docs/pairs.md`](docs/pairs.md) | 24 pairs of places, one narrow yes and one narrow no in each, traced in public records |
| [`docs/data/`](docs/data/) | A card for each source: where it comes from, what it covers, how it was checked, what could mislead |
| [`docs/conduct.md`](docs/conduct.md) | How the data was gathered, and where the agents slipped |
| [`data/votes/`](data/votes/) | Local votes from public lists, one format: place, date, question, yes, no, share needed, purpose, amount |
| [`data/results/`](data/results/) | All tables: `real`, `blind` (the same on shuffled votes), `design` (facts from before the vote) and `replication` |
| [`src/closecalls/`](src/closecalls/) | The code: one reader per vote source, one builder per outcome, the estimates |
| [`replication/`](replication/) | The reviewers' own scripts, which rebuild the main numbers without our code |
| [`site/`](site/) | The interactive page |

## Rebuild it

You need Python 3.11 or newer, `curl` and `pdftotext`. The lists of the two school boards associations also need Node with Playwright.

```bash
pip install -e ".[test]"
python -m closecalls.rebuild fetch
python -m closecalls.rebuild govs
python -m closecalls.rebuild votes
python -m closecalls.rebuild outcomes
python -m closecalls.rebuild results
```

The downloads take about 11 GB on disk. A few sources need a file fetched by hand or no longer exist at their old address; their data cards say
which. The last step makes the tables on the real votes, `docs/results.md` and the files of the page. The tables on shuffled votes, the calibration and
`docs/power.md` have their own commands, named at the top of each file in `src/closecalls/`.

`pytest` checks the estimator on made-up data with known answers. Tests that need the list of governments or the downloaded data are skipped until you
have run the steps above.

## Using the votes

The vote files come from official or openly published lists, credited in their data cards. Check each source's own terms before you pass its
records on. The owner of this repository has not chosen a license for the code and the compiled files yet, so ask before you reuse them.

Six lists used in the analysis are not here, because their owners' terms do not clearly allow sharing (see [`docs/conduct.md`](docs/conduct.md)). They
hold 2,916 of the 10,107 close votes, and all close votes of 18 states. So the files here alone do not give our exact numbers.

## Who made this

Claude did the work at the request of the repository's owner, who set the question and left the method open. Treat it as a careful working paper, not as
settled science.
