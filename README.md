# Close calls

**Natural experiments in American local government, from votes won or lost by a small margin.**

*This study was designed, coded, checked and written by Claude, an AI model. No human expert has reviewed it.*

We use 36,199 votes on new local taxes and bonds in 44 states. In 10,107 of them, in 39 states, the share of yes votes came within five points
of the share needed. Around that line we compare places that narrowly said yes with places that narrowly said no. When that was done, we went through
all the other sources we had found and collected 8,955 more such votes, which the study had never used.

- **On home prices, the two sets of votes disagree.** In the study's own votes a narrow yes makes no clear difference to home values three years
  later: +0.2% (95% interval −0.4% to +1.1%). In the votes collected afterwards they are 3.0% lower (−5.2% to −1.5%). We do not read that as an
  effect of the votes: all of it comes from votes within one point of the line, and measured against homes in the rest of the county there is no
  clear change. With all votes together the difference is 0.0% (−0.7% to +0.8%). [More](#what-the-extra-sources-say).
- **A yes to a school bond builds the school.** In the first two years after the vote the district spends 23% and 19% of a normal year's budget
  more on buildings than a district that narrowly failed. In the votes collected afterwards it is 13% in the first year (1% to 22%).
- **Most narrow school losses are followed by a win within three years.** Among school votes that fell less than two points short, it is 61%. In
  cities, towns and counties it is 30%.

## Why close votes

The United States has about 90,000 local governments, and they make different choices in public all the time. The trouble with
comparing them is that towns that choose differently are usually different towns: places that vote to raise their own taxes tend to be
richer or growing.

Close votes get around this. A bond that passes 748 to 747 and one that fails 525 to 526 are separated by who had time to vote that
day. Near the line, which side a town lands on is close to a coin toss, so what happens afterwards shows what the decision did.

Most votes used here are not that close. The main estimate uses 12,210 votes within nine points of the line. Closer votes count more, and the slope on
either side is taken into account. In the middle one, 124 people voting the other way would have changed the result.

## What we found

All estimates compare places that narrowly said yes with places that narrowly said no. Intervals are 95%. This section speaks of the study's own votes;
what the votes collected afterwards say comes [after it](#what-the-extra-sources-say). The main tables are in
[`docs/results.md`](docs/results.md), and all of them in [`data/results/real/`](data/results/real/).

**What did it buy?** In the year of the vote, a school district that narrowly passes a bond borrows 46% of a normal year's whole budget more than
one that narrowly fails (38 to 53). Then it builds: 23% of a budget more in the first year, 19% in the second. The 23% failed one of our own
tests. [Below](#how-far-to-trust-it) we say why we keep it. Local taxes are higher by 3% of the budget in the first year, which is about 12% of
the district's own taxes. Running costs, pupil numbers and pupils per teacher show no clear change. A new school tax raises the district's own
taxes by about 6% in the year after the vote (3% to 10%). Then the gap fades, because many losers get one later too. For cities, towns and
counties we can say nothing: near the line their accounts even show taxes falling after a bond, which makes no sense.

**Did home values change?** There is no clear effect of narrowly passing a new tax or bond on home values three years later: +0.2% (−0.4% to
+1.1%). No year from five before the vote to eight after it shows a clear gap. School bonds alone give −0.6% (−2.0% to +0.8%), votes in cities,
towns and villages alone +0.3% (−1.3% to +2.0%). With all votes together the study would have found a true effect of about 1.1% in four of five
tries (we had expected 1.3%), with school bonds alone one of about 2%. Many losers win a later vote, so a narrow yes adds only about half a
measure. Per extra measure won, the effect is +0.7% (−0.8% to +2.6%).

Of 42 other cuts of the data, two leave out zero, about as many as when a coin picks the winners: taxes alone (+1.1%, 0.1% to 2.4%) and Louisiana
alone (+5.0%, 1.6% to 9.4%). We count neither as a finding. Measured against places of the same kind in the same county, taxes alone give +0.2%
(−0.6% to +1.1%).

**Was it worth the money?** We cannot tell. The votes fit anything from a loss of $2.04 to a gain of $0.66 in home value per dollar of bonds,
with a loss of $0.69 in the middle. If buyers know about the new tax and price it in fully, pure waste would show as a loss of $0.40 to $0.60,
and a project worth what residents pay as zero. The interval holds both. Measured against places of the same kind in the same county it is −$0.17
(−$1.18 to +$0.84), and that cannot tell either. Home prices are a blunt tool here: a narrow yes brings new bonds worth only 1.2% of all homes,
so wasting every dollar would lower prices by about half a percent.

**Which services?** Schools, roads, police and fire, parks and libraries, general budgets: none stands out, on home values, new homes or
population (14 comparisons, smallest q-value 0.78). Water, sewer and health projects had too few votes to test.

**Does the town grow?** For cities, towns and counties we can also count new homes and people. Neither changes visibly: 0.4 fewer new homes a year per
1,000 people (−1.4 to +0.3, where 5 is usual), and 0.1% fewer people after five years (−1.3% to +1.2%). By the rule of our plan these two numbers
are not credible as effects of a yes, because the budgets of these places show no clear change after one.

**What happens after a narrow no?** Of the votes that fell less than two points short, half are followed by a win for the same purpose within
three years: 61% for school districts, 30% for cities, towns and counties. Within five points it is 57% and 25%. Renewals of old taxes do not
count. For a school district, every new school tax or bond counts as the same purpose. Counting only a bond after a bond and a tax after a tax,
its 57% become 53%. Of all votes that fell less than five points short, 63% are followed by another try within three years, half of those within
eight months, and 56% of these next tries win. These shares are not exact: our lists lack some later votes, and some that we count as new may be
renewals. Counting only later votes known to be new, the 57% and 25% become 54% and 21%.

For bonds, the same amount again wins 44% of the time, a smaller one 64%, a larger one 63%. Among similar first losses, a smaller bond still goes with
14 points more wins than the same amount (6 to 21). For a larger one the gap is not clear (−1 to +16), and for taxes the size makes no clear
difference. Places chose what to ask for, so even this does not show that asking for less helps.

**Can look-alike towns replace coin-flip towns?** We compared yes-towns with up to three towns of the same state and kind that voted no in the same
year and had a similar size, similar home values and similar trends. We found a close enough match for 58% of them. Three years later their home
values had grown 0.2% more (−0.1% to +0.5%), a gap of 0.1 points to the close votes (−0.9 to +0.9). One of the four versions, with more traits matched
and only votes within five points, says +0.9% (0.3% to 1.4%). But that test was easy. Towns compared without any matching came as close on the same
votes, and so would a method that always answers "no change". We had also planned to compare yes-towns with similar towns that had not asked for new
money. That says −0.1% (−0.4% to +0.2%), but the test is too imprecise to tell whether it agrees with the close votes.

A harder test, added later, asks what a school bond does to a district's budget. The comparison with look-alike districts shows the borrowing and the
building too, but comes out higher than the close votes on all eight things we measured. Part of that is because narrow losers win money in another
vote more often than the look-alikes do. Only one gap is clear either way: state aid.

**Land use, open space, alcohol and yearly school budgets** were marked as side questions before any result was visible: they can give
hints, not findings. None shows a clear effect. For
land use, open space and alcohol only a very large effect would have been visible. The school budget votes could have shown a change of 0.3
pupils per teacher, where 12.5 is usual.

## What the extra sources say

While we made the study we had found 530 sources of local votes and other public data, and used 88 of them. Afterwards we went through all the others.
[This table](docs/all_sources.md) says for each one what became of it: 76 more are used below, and 46 helped to check votes or labels. 155 are open
but not used, nearly all because they hold nothing that this study needs. 105 are closed to programs, 39 need a person who signs up, pays or asks for
permission, and 21 are gone.

What to compute, and what decides, was [written down first](docs/extra_sources_plan.md). The study's own results were known by then, and they are
unchanged. All tables are in [`docs/extra_sources.md`](docs/extra_sources.md).

**Votes that the study had never used.** 33 new lists hold 8,955 votes on new taxes and bonds that are not in the study, 2,116 of them within five
points of the line. On these votes alone, home values three years after a narrow yes are 3.0% lower (−5.2% to −1.5%). The gap to the study's own
number is −3.2 points (−5.7 to −1.7) and leaves out zero. By the rule of our plan that means that the two sets disagree.

We do not read this fall as an effect of the votes, for two reasons. *It sits right at the line.* Among the 289 votes within one point, winners did
3.0% worse than losers. Among the 1,129 votes from one to five points the difference is +0.5% (−0.4% to +1.5%). A tax that lowers prices should lower
them however close the vote was. *Homes next door.* By one of two indexes, homes in the rest of the county, where nobody had to pay the new tax, are
lower too. And measured against them the place that voted shows no clear change in either index (−0.6%, −2.1% to +0.5%, and −1.2%, −3.0% to +0.3%).

But we cannot explain the fall either. Two readers held the 60 votes that move the number most against their originals. In five something was wrong,
though never the winner, and in 19 something could not be settled. Ten more such votes turned up beside them. Without all of these the number is still
−2.0% (−3.8% to −0.8%). [A second program](replication/later_votes.py) that shares no code with ours gives the same number. Chance alone gives a
number this far from zero about once in 2,000 tries. Only new votes can settle it: the plan names about 1,100 close votes of 2023 and 2024 whose three
years are over at the end of 2027, and says what would count as a yes and as a no.

**Did children learn more?** Not that we can see. In the four years after a narrowly passed school bond test scores are lower, by 0.11 of the usual
spread between the districts of a state (−0.22 to −0.04). [Biasi, Lafortune and Schönholzer](https://docs.iza.org/dp16713.pdf) find them 0.04 higher.
We had not expected this, and it is not firm. It comes from small districts, and counted by pupils, as in their study, it is −0.03 (−0.13 to +0.05).
New passing marks in the states' tests do not explain it. Five to eight years after the vote there is no clear change (−0.02, −0.21 to +0.14).

**Are the study's own lists right?** Mostly. For 15,625 of its votes we found a second record, made by someone else. The winner is the same in all but
87, and of these the study was wrong in 19. We also looked up 268 close votes one by one. 23 votes in all are now known to name the wrong winner.
Seven of them lie in Connecticut, in two towns whose charters ask for more than a majority. Slips are most likely right at the line, where one missing
county or an early count is enough. The votes stay as they were, and [every mistake is listed](docs/deviations.md). With the second records put in,
the main number moves by less than 0.1 points.

**Police, alcohol, incomes and jobs.** After narrow votes on money for police we see no clear change in the number of officers (+1%, −7% to +8%), but
this number failed one of our own tests and counts for nothing. After a place narrowly allowed the sale of alcohol there are too few votes to say
anything on crime, and road crashes show no clear change. Neither do incomes, jobs and businesses after new taxes and bonds.

**Rules that places chose without a vote.** Here nothing works like a coin toss. We compared places that had chosen a rule with up to three similar
places of the same state that had not: cannabis shops, a refusal of small casinos, smoke-free bars, zoning for more homes, public internet networks
and a four-day school week. None shows a clear difference in home values, new homes or test scores, whichever the plan had named. For ending parking
requirements there were too few places. This is weaker evidence than a close vote.

**Not yet.** The data of the published study lie in an archive that is closed over the holidays and comes back [step by step in the week of 4 January
2027](https://support.dataverse.harvard.edu/status). Until then we cannot test on them whether [one district](#how-far-to-trust-it) makes their result
as it does on our votes. Texas's own test scores would be the best new test of the lower scores, but the state's education agency asks for written
permission first.

## How far to trust it

- **Votes that we collected afterwards do not repeat the main number.** They give −3.0% where the study has +0.2%.
  [Above](#what-the-extra-sources-say) stand two reasons not to read that as an effect. We looked for them only when the number was known, and
  neither says where it comes from. So trust the study's "no clear effect on home prices" less than its own interval suggests, until new votes are
  in.
- **The rules came first.** The [plan](docs/analysis_plan.md) was committed before any vote was linked to an outcome. Until the code was final,
  every result was computed with a coin picking the winners. The words for each kind of result were fixed in that phase too. The headlines were
  written afterwards, and one that the plan had announced was dropped, because the votes could not carry it.
- **Two things went wrong with that.** One reviewing agent saw eight real results too early. Those eight votes were then left out, because their
  counts turned out to be copies; putting them back does not change the result. And one rule of the plan, on new homes and population, was
  overlooked until the results were visible.
- **Five tests for five main numbers.** Home values pass four and get a warning on one: twelve traits of the places differ slightly more than
  chance usually allows (p = 0.049). New homes get three warnings, spending and local taxes of all places together one each, population none.
- **The school building figure was not on that list.** It faced the five tests only after the results were visible. It passes three and gets a
  warning on the traits (p = 0.02). It fails the one on missing data (p = 0.003), and by our rule that makes a number "not credible". We keep it,
  because nearly all the missing accounts are those of the oldest and the newest votes. For the votes of 1993 to 2021, 99.7% have their accounts.
  There the test passes, and the figure is the same, +23%.
- **Independent code.** Other AI agents rebuilt the estimates with code of their own from the written rules. They could read our code, but their
  scripts use none of it. 409 of 410 numbers agree ([`replication/`](replication/)). They start from our list of linked votes and our yearly
  tables, so they do not check how those were made.
- **An attempt to overturn it.** Another agent ran 382 versions of the main estimate ([`replication/versions/`](replication/versions/)). The
  middle one is +0.3%. Four leave out zero, fewer than when a coin picks the winners.
- **A published study finds a gain, and on our data one district makes it.** [Biasi, Lafortune and Schönholzer](https://docs.iza.org/dp16713.pdf)
  find home prices about 4% higher five to eight years after a narrow yes to a school bond, in 29 states (they write 7%, in percent of 1989
  prices). Our votes say −1.0% (−3.0% to +0.8%). Their full method gives +4.8% (+1.2% to +8.4%) on our votes, but all of that comes from Los
  Angeles, which holds a tenth of the weight because the method counts pupils. Without it the same method gives −1.0% (−2.9% to +0.9%). We have
  not tested this on their data.
- **We promised too much on value per dollar.** Trial runs with a coin picking the winners suggested that an effect of $0.63 would be visible.
  The real figure is about $1.90, because the coin had hidden how often losers win later.
- **What it does not cover.** Votes won or lost by a landslide, states without a usable list, and whatever home prices do not show. Five states
  (Ohio, California, Texas, Wisconsin and Michigan) hold 71% of the close votes, and school districts 65%. From eleven states the study has no close
  vote. The extra sources have some from six of these: Alabama, Delaware, Indiana, Kansas, Missouri and West Virginia.

[`docs/deviations.md`](docs/deviations.md) has every change to the plan and everything that was decided or learned after the results were visible.

## What is in this repository

| Where | What |
|---|---|
| [`docs/analysis_plan.md`](docs/analysis_plan.md) | The plan, committed before any vote was linked to an outcome |
| [`docs/deviations.md`](docs/deviations.md) | Every change to the plan, with the reason, and whether results were already visible |
| [`docs/results.md`](docs/results.md) | The main tables |
| [`docs/extra_sources_plan.md`](docs/extra_sources_plan.md) | The plan for the extra sources: what to compute and what decides. What was added after a result was seen stands at its end, with the time |
| [`docs/extra_sources.md`](docs/extra_sources.md) | What the extra sources show, with all tables |
| [`docs/all_sources.md`](docs/all_sources.md) | Every source we ever found, and what became of it |
| [`docs/power.md`](docs/power.md) | The smallest effects the study could have seen, worked out before the results with a coin picking the winners |
| [`docs/pairs.md`](docs/pairs.md) | 24 pairs of places, one narrow yes and one narrow no in each, traced in public records |
| [`docs/data/`](docs/data/) | A card for each source: where it comes from, what it covers, how it was checked, what could mislead |
| [`docs/conduct.md`](docs/conduct.md) | How the data was gathered, and where the agents slipped |
| [`data/votes/`](data/votes/) | Local votes from public lists, one format: place, date, question, yes, no, share needed, purpose, amount. [`schema.py`](src/closecalls/schema.py) explains most columns; `margin` is the yes share minus the share needed, in points. Files ending in `.rejected.csv.gz` hold the lines that were left out, each with the reason |
| [`data/extra/`](data/extra/) | The votes collected afterwards in the same format, second records of the study's votes, lists of places that chose a rule, and the table of all sources |
| [`data/results/`](data/results/) | All tables: `real`, `blind` (the same with a coin picking the winners), `design` (facts from before the vote) and `replication`. `calibration*.csv` test the error bars, and `fairness_screen.csv` shows which lists were set aside and why. `extra` has the same for the extra sources |
| [`src/closecalls/`](src/closecalls/) | The code: one reader per vote source, one builder per outcome, the estimates |
| [`replication/`](replication/) | The reviewers' own scripts, which rebuild the main numbers without our code |
| [`site/`](site/) | The interactive page. To see it on your own computer, run `python -m http.server -d site` and open http://localhost:8000 |

## Rebuild it

You need Python 3.11 or newer, `curl` and `pdftotext`. The lists of the two school boards associations also need Node with Playwright.

```bash
pip install -e ".[test]"
python -m closecalls.rebuild fetch
python -m closecalls.rebuild govs
python -m closecalls.rebuild votes
python -m closecalls.rebuild outcomes
python -m closecalls.rebuild results
python -m closecalls.rebuild extra
```

The downloads take about 11 GB on disk and a day or more, because the programs wait between requests. The other steps take about half an hour. A few
sources need a file fetched by hand or no longer exist at their old address; their data cards say which. The step `results` makes the tables on the real
votes, `docs/results.md`, `site/results.json` and `site/close_votes.csv`. The last step is for the extra sources and writes `docs/extra_sources.md`. It needs another
11 GB or so and takes longer. The tables with a coin picking the winners, the calibration and
`docs/power.md` have their own commands, named at the top of each file in `src/closecalls/`.

We used Python 3.13, pandas 3.0.5, numpy 2.5.3, scipy 1.18.1, statsmodels 0.15.0, pyarrow 27.0.0, duckdb 2.0.1, rdrobust 2.1.3 and rddensity 3.0.

**Without the downloads** you can run `pytest`, `python -m closecalls.report`, `python -m closecalls.power_note` and `python replication/compare.py`.
The tests check the estimator on made-up data with known answers, and the texts against the tables. Those that need the list of governments or
the downloaded data are skipped. For the list of governments alone, run `python -m closecalls.geo fetch` (three files, 260 MB) and then
`python -m closecalls.rebuild govs`.

## Using the votes

The vote files come from official or openly published lists, credited in their data cards. Check each source's own terms before you pass its
records on. The owner of this repository has not chosen a license for the code and the compiled files yet, so ask before you reuse them.

Three lists of places that chose a rule come from others and are used with credit: smoke-free laws from the
[American Nonsmokers' Rights Foundation](https://no-smoke.org/), parking rules from the [Parking Reform Network](https://parkingreform.org/resources/mandates-map/)
(downloaded on 25 December 2026), and zoning rules from the [Zoning Reform Tracker](https://belonging.berkeley.edu/zoning-reform-tracker) of the Othering &
Belonging Institute at UC Berkeley. Home values are those of [Zillow](https://www.zillow.com/research/data/) and the
[Federal Housing Finance Agency](https://www.fhfa.gov/data/hpi/datasets). The data cards name all others.

Six lists used in the analysis are not here, because their owners' terms do not clearly allow sharing (see [`docs/conduct.md`](docs/conduct.md)). They
hold 2,916 of the study's 10,107 close votes, and all close votes of 18 states. Five of the extra lists are not here for the same reason. So the files here alone do not
give our exact numbers.

## Who made this

Claude did the work at the request of the repository's owner, who set the question and left the method open. Treat it as a careful working paper,
not as settled science.
