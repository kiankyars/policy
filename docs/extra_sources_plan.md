# The extra sources: what we will compute, and what decides

*Written on 25 December 2026, after the study's results were known and before any of the data below was collected or compared with an
outcome. The commit that adds this file is the timestamp. Anything done differently later is listed at the end of this file.*

The study used 31 lists of votes. The first search had found many more sources. Some were open but small, some were set aside, and some
could not be reached. This file says how they will be used now. **The study's main number, its votes and its rules stay as they are.**
Everything here is an addition, made after the fact, and is called that wherever it is reported.

What had been looked at when this was written: sample files of these sources, to see whether a program can read them, with vote counts
only. No vote in them had been compared with a home value, a test score or anything else that came after it.

## 1. Votes the study has never seen

**The question.** Does the main result hold on votes that played no part in it?

**The votes.** County and state records in Michigan, Illinois, Indiana, Iowa, Nebraska, Idaho, Utah, Arizona, South Dakota, Ohio, Alabama,
Kentucky, Mississippi, Florida, Georgia, Oklahoma, New Jersey, New Hampshire, Vermont, New York, Oregon, New Mexico, California and others
found on the way. They go through the same code as the study's lists: the same columns, the same checks, the same words for kinds and
purposes, the same linking to places, the same screen for lists that are missing defeats.

Four rules are new, because these sources differ from the study's:

- **A list enters only if it shows defeats as well as wins.**
- **Counts must cover the whole government.** A county's report leaves out voters across the county line. A question stays only if the
  counties counted hold at least 99.5% of the government's residents. Where this is not known, as for school districts that have closed, it is left out.
- **A question that the study may already have is left out.** That is any money question of the same government within seven days of a money
  question in the study's lists, and any question with the same counts within 45 days. This throws away a few votes that are truly new, and
  that is the safe side. If two extra lists hold the same vote, one copy stays: counts before percentages, the state's record before the county's.
- **Lists that print percentages without counts** enter if the percentages have at least one decimal.

**The numbers.** All with the study's own functions and settings.

1. Home values three years after the vote, adjusted for the trend before it, on the fresh votes alone.
2. The gap between that number and the study's, with an interval that allows for places that appear in both.
3. The same number on old and fresh votes together.
4. The same three for school bonds alone.
5. School bonds: spending on building in the first and second year, in percent of a year's budget.
6. Of the fresh taxes and bonds that lost by less than five points: the share followed by a win for the same purpose within three years.

**What decides.** Number 2. If its 95% interval holds zero, the fresh votes *agree*, and we say how large a gap could have gone unnoticed. If
it leaves out zero, they *disagree*, and that goes to the top of the README and of the page. The five tests of the study are run on the fresh votes as well, with the same bars: p < 0.01
in any of them makes a number "not credible", p < 0.05 is a warning.

**What we expect to be able to see.** Roughly 3,000 to 4,000 usable votes, so an interval about three times as wide as the study's. The
smallest effect that can be seen is worked out on scrambled votes and written down before the real ones are run.

## 2. Are the study's vote lists right?

**The question.** How often does a second, independent record of the same vote give the same winner and the same yes share?

**The pairs.** County canvass reports against state lists, state files against associations' lists, and so on. A pair counts where the place,
the day and the kind of question (money or not) single out one question in each record, or where the amounts do. The yes share is never used to find
a partner, because that would hide the errors we are looking for.

**The numbers.** For each list: votes with a second record, share with the same winner, share within 0.1 point and within 1 point. Of those that
differ by more than one point, a sample is traced to the official report to see which record is right.

**What decides.** The main number is computed twice more: with the second record's share put in wherever the two differ by more than 0.1
point, and without the votes on which they differ. If either moves it by more than half of its error bar (0.4 points), this goes next to
the main number everywhere. A list with more than 1 in 100 wrong winners is named in the README.

Two details were settled later, still before this was computed. Where a look at both originals showed that the study is right, or that the two rows are different questions, the study's
row stays. And some votes have the same share in both records and still another winner, because a law or a charter also asks for a minimum turnout. They are left out in both versions.

## 3. Test scores

**The question.** Do test scores change after a narrowly passed school bond? The study had planned to look at school taxes and test
scores but had no data that a program may use without accepting terms.

**The data.** The federal government's own files of the share of pupils who reach their state's standard in reading and in math, by
school district, school years 2009-10 to 2018-19 and 2020-21 (EDFacts, in the copies of the Urban Institute, whose license is open), and later years
if they are open too. The Stanford archive (SEDA) is better, but it asks its users to agree to terms, and that is a person's decision.

**The measure.** The share is turned into a normal score, so that a step means the same at the top and in the middle. The average of
the state's districts that year is subtracted (weighted by pupils tested), and the result is divided by the spread between
districts in that state and year. Reading and math are averaged. Where a small group's share is given only as a range, its middle is used;
ranges wider than 20 points are left out.

**The numbers.** The base is the average of the school year of the vote and the one before it. (Schools cannot build within a few months.) The school year
runs from July to June.

1. Years 1 to 4 after the school year of the vote, against the base. School bonds, old and fresh votes together.
2. Years 5 to 8, in the same way.
3. The same two for new or increased school taxes that are not bonds.
4. Years 3 to 2 before the vote against the base, which should show nothing.

**What decides.** Numbers 1 and 2. The published study by Biasi, Lafortune and Schönholzer finds +0.04 for years 1 to 4 and +0.09 for years 5 to 8, in the same unit,
with another method. We say whether our intervals hold zero and whether they hold those figures. The five tests apply.

## 4. Police

**The question.** What does a narrowly passed police tax buy? The plan names crime among the data and asks no question about it. This is the question that goes with it.

**The data.** The FBI's yearly counts of officers by agency (1960 to 2025) and its counts of reported crimes (1985 to 2025).

**The votes.** Taxes and bonds, new or increased, of cities, towns, townships and counties whose text names police, sheriff or law enforcement. Old and
fresh votes together. A second row adds renewals: a lost renewal takes money away, so there too a yes means more money than a no.

**The numbers.**

1. Full-time officers, average of years 1 to 3 after the vote against years 3 to 1 before it, in percent. **This one decides.**
2. The same for violent crimes and for property crimes, where the agency reported all twelve months of each year used.
3. Officers in years 6 to 4 before against years 3 to 1 before, which should show nothing.

## 4b. Alcohol sales and crime (added the same evening, before the table of crimes was built)

**The question.** Does crime change after a place narrowly allows the sale of alcohol, or more kinds of it? The study asked this about deaths on the road
and saw no change, but could have seen only a large one.

**The votes.** Votes on alcohol sales in cities, towns, townships and counties that pass the screen, old and fresh, turned so that a positive margin always means
the freer choice.

**The numbers.** Violent crimes, and property crimes, per 1,000 residents and year: years 1 to 3 after the vote against years 3 to 1 before it, less the state's average
change. Places count by their residents, 100,000 at most. Beside them stand the same for years 6 to 4 before against years 3 to 1 before, which should show nothing, and the
study's two numbers on road deaths with the fresh votes added.

**What decides.** Nothing. Like the study's own side questions these are hints. We say how small a change could have been seen.

## 4c. Who lives and works there, and road crashes in Texas (added the same evening, before any of these data were downloaded)

The first search had set these sources aside, because no question of the study needed them. Here are the questions that go with them. They decide nothing. Like the study's
own side questions they are hints.

**Incomes, jobs, businesses and rents.** Do richer people move in after a yes? Do jobs, shops or rents change? The data are open and come by ZIP area: income tax returns
(IRS, 1998 to 2023 without 1999, 2000 and 2003), jobs and businesses (Census Bureau, ZIP Code Business Patterns, from 1994), and asking rents (Zillow, from 2015).
A place gets the average of its ZIP areas, weighted by where its residents live, as with home values. The five numbers are income per tax return, the
number of tax returns (which stands for households), jobs, businesses and rents. Years without a file are filled in by a straight line between their neighbors.

- The change from the year before the vote to three years after it, in percent, less the average change of the state's places of the same kind, adjusted for the change
  over the three years before the vote. New taxes and bonds, old and fresh votes together, and school bonds alone.
- The same for the three years before the vote without the adjustment, which should show nothing.
- Ten comparisons, so the smallest q-value (the share of false alarms to expect among such findings) is given beside them.

**Road crashes in Texas.** The study asked whether deaths on the road change after a place allows alcohol, and could have seen only a very large change, because deaths
are rare. The Texas Department of Transportation counts all crashes, and those with a driver who had been drinking, by city, from 2003. Texas holds a large part of the votes on alcohol.

- Crashes with a drinking driver, and all crashes with an injury, per 1,000 residents and year: years 1 to 3 after the vote against years 3 to 1 before it, positive margin = the freer
  choice, less the average change of the state's cities. Cities count by their residents, 100,000 at most.
- The same for years 6 to 4 before, which should show nothing.

## 4d. Rules that places chose without a vote we could use (added the same evening, before any of these lists was collected or set beside an outcome)

**The question.** The idea behind this study was to compare similar places that made different choices. Close votes can answer only for choices that were put
to voters and counted. About thirty of the sources set aside are lists of places that adopted a rule. Most have no dates. Eight rules have a date
or a common deadline, enough places and at least three years behind them. How did these places do, compared with look-alikes that did not adopt the rule?

| Rule | List | Who says no | Deciding number | Also shown |
|---|---|---|---|---|
| Cannabis shops allowed | the states' lists of New Jersey (deadline 21 August 2021) and New York (31 December 2021); for Michigan a newspaper's list (first licenses 1 November 2019) | every other place of the state | home values, 3 years | 5 years; each state alone |
| A small casino refused | Pennsylvania's gaming board (deadline 31 December 2017) | every other place of the state | home values, 3 years | 5 years |
| Bars and restaurants smoke-free | American Nonsmokers' Rights Foundation, with dates | places not on the list, in states without such a law at the time | home values, 3 years | businesses, 3 years |
| No parking spaces required, in the whole place and for all uses | Parking Reform Network, with dates | places not on the list | new homes, years 1 to 3 | home values, 3 years; the same for smaller reforms |
| Zoning opened for more homes | Othering and Belonging Institute, Berkeley, with dates | places not on the list | new homes, years 1 to 3 | home values, 3 years |
| Some new homes must be sold or rented below market price | Grounded Solutions Network, with years | places not on the list | new homes, years 1 to 3 | home values, 3 years |
| A public broadband network | Institute for Local Self-Reliance, with years | places not on the list | home values, 3 years | jobs, 3 years |
| School four days a week | Missouri's districts, by school year | every other district of the state | test scores, years 1 to 4 | home values, 3 years |

**How.** With the study's own look-alike method and its basic matching: same state, same kind of government, same date, up to three look-alikes that are close in size, home values
and the trend of the three years before. For new homes, jobs and test scores their own level or trend before the rule takes the place of the trend in home values. A place that adopts
the rule within the years counted is nobody's look-alike. Where a list names only places that said yes, some of the others may have the rule without being listed.
That pulls a result toward zero.

**Checks.** Every number comes with the same comparison over the two years before the matched trend begins (for new homes: years 6 to 4 before), which should show nothing. The casinos test
the method itself: over a thousand places refused them, but hardly any were ever built, so refusing should make no difference to home values.

**What decides.** Nothing. In this study look-alikes gave the same answer as close votes only on an easy test, and here there are no close votes to hold them against. A number is
called *a hint* if its q-value among the eight deciding numbers is below 0.05 and its own check shows nothing (p above 0.05). Otherwise we say that no clear difference
shows, and how large a difference could have been seen. Fewer than 30 matched places: too few to say.

## 5. The data of the published study

Its authors find that home prices are 4.2% higher five to eight years after a school bond. With their method, our votes show a like gain, and all of it
comes from one district, Los Angeles. Whether the same is true of their own data can only be seen there. The data are at the Harvard
Dataverse ([doi:10.7910/DVN/HCRJYJ](https://doi.org/10.7910/DVN/HCRJYJ)). The archive is closed for its winter break and expects to be back
[in the week of 4 January 2027](https://support.dataverse.harvard.edu/status).

**The numbers,** once it is back, with the authors' own files and their own weights:

1. Their estimate for years 5 to 8, reproduced.
2. The same without Los Angeles.
3. The same without each of the other 24 largest districts, one at a time.
4. The same with every district counting alike.

**What decides.** If number 2 is less than half of number 1 while no row of number 3 is, their gain rests on Los Angeles too. Otherwise it does not, and we say so in the same place where
we now say that ours does.

## 6. Every source, and what became of it

A table will list every source that was ever tried: used in the study, used in one of the checks above, not needed for any question we ask, or out of
reach, and why.

## Rules for collecting

- The site's robots file is read before the first request and kept. Its rules for every program and for Claude-User are followed, and so is the pause it asks
  for. **A correction to what we wrote before:** several sites name only crawlers that gather text for training models. We had read that as "AI stay
  away" and left some of them out. The newer version of the same file says it in words: AI search and answer bots may read, crawlers for model
  training may not. Nothing here trains a model, so these sites are used, with the same care as all others.
- No logins, no accounts, no accepting of terms, no way around checks for browsers. A source that is closed stays closed and is listed as such.
- Whoever collects the votes does not see any outcome. The code is tried on scrambled votes and committed before the real ones are run.

## Done differently, and choices the plan left open

Fixed on 25 December 2026, before any of the new lists was complete and before any of them was compared with an outcome. The code that
goes with them is in the same commit.

- **Special districts are left out of the fresh votes.** Fire, library and park districts have no home values, budgets or test scores of their own in our data.
- **The interval of the gap** uses the error bars of the two numbers and how much they lean on the same places. In 400 simulations without any gap it raised
  a false alarm in 5% of them, as it should.
- **Test scores:** a window counts if at least two of its four years are on file, and the base if one of its two is.
- **Officers and crimes after votes on police money** are in percent of the average of before and after. A police force that is founded or closed then counts
  as 200 percent and not as infinity. As in the study, the average change of the state's places of the same kind is taken off. A window counts if two
  of its three years are on file. A place with several police agencies gets the one with the most officers.
- **Officers and crimes come from the FBI's printed yearly tables** and from California's own files, not from the FBI's bulk files as section 4 says. The FBI's data
  site refuses to show its robots file, and our rule takes that as a no. The printed tables stand on another site of the FBI, which lets programs in. They hold fewer
  years and only agencies with a full year of reports.
- **A site that answers its robots file with an error of the 400 kind,** other than "not allowed" or "too many requests", is taken to have none, as the
  [standard for these files](https://www.rfc-editor.org/rfc/rfc9309.html) says. Before, only "not found" counted that way.
- **Road crashes in Texas (4c):** 897 of 27,298 city-years are marked in the table, because the city's police clearly sent in too few reports. The marks
  come from the counts alone. The numbers leave these years out, and the ones with every year stand beside them.
- **Rules that places chose (4d):** only cities, towns, townships and villages count, and school districts for the school week. A county's rule often holds only outside its
  cities. A place that has the rule already, takes it up within the years counted, or is listed without a date is nobody's look-alike. A smoke-free law
  counts from the day on which both restaurants and bars were smoke-free, and only if the state had no such law of its own within the three years that follow. The
  last school year with five days is the base, so the first one with four days is year 1. The code was tried on made-up lists in which chance
  decided who had a rule: nothing showed, as it should.
- **Error bars for the rules (4d):** the study's error bars treat every town as independent. Places that chose a rule often lie close together, and neighbors share a housing
  market. We tried this out on real home values with made-up lists in which whole counties leaned one way by lot. The study's error bars raised a
  false alarm in 30% to 50% of the tries. Error bars that let all places of a county move together did so in 4% to 10%, where 5% is right. So the rules get those. The
  study's own look-alike comparison does not change with them: +0.2% (−0.1% to +0.5%).
- **The words of the report** were written before the results. `src/closecalls/extra/report.py` picks them by the rules above and below.

**Changed on the same evening after a review of the code.** An independent reviewer had read it and tried it on votes whose winners were drawn by lot. No result had been seen by then.

- **"Agree" now asks for more.** Section 1 says: the fresh votes agree if the interval of the gap holds zero. With few fresh votes that interval is wide and nearly always holds zero.
  In the reviewer's trials a true gap of 3% would have been called agreement seven times in ten. So the word is kept for the case in which the
  whole interval also lies within 1.2 points of zero, the study's own bar for "agrees". If it holds zero and is wider, the fresh votes "do not contradict the study, but they are
  too few to confirm it". "Disagree" stays as it was. If the fresh votes fail one of the five tests, they decide nothing, and that is said first; the numbers and a disagreement are
  still shown at the top.
- **The test that looks at some fifteen facts about the places at once** raises false alarms in small samples. On votes with winners by lot, at least one of the tests
  had p < 0.01 in 34% of the tries with 500 questions, 19% with 1,000 and 10% with 2,000, and nearly all of these came from this one test. So wherever its p is
  below 0.05, the winners are drawn by lot 500 times, and p is the share of draws that look at least as uneven. The first p is kept beside it.
- **"A list enters only if it shows defeats"** had no code yet. Now each county within a list is held against its list, and then each list against the study's usable votes with the same mix of
  taxes, renewals and other questions. It is set aside if it has less than a third of the usual share of defeats and chance would do that less than once in a hundred, or if its votes within five points
  split between wins and defeats in a way that chance would give less than once in a hundred. The counts of what was set aside are in the report. Where two
  lists hold the same vote, the copy from a list that passes stays.
- **Very small sums are left out:** taxes and bonds of less than $10 per resident (for school districts 6.5 residents per pupil). The study's lists have few of
  them: 1% of the bonds and 4% of the yearly taxes. In New Hampshire's town reports they are 70% of the yearly sums, and the middle one is under $4 per resident. A vote on such a sum cannot move home values and
  would pull the result toward zero.
- **What follows a narrow loss** (number 6) needs a list that would show a second try. That is now asked county by county, and in New Hampshire town by town, where mostly one report per town is on file.
- **Turnout rules.** Where a law asks for a minimum turnout, a question can win its majority and fail. All questions under such a rule with too low or unknown turnout are left
  out, whoever won. The code stops if a list has questions with enough yes votes that are marked as lost. So far none has.
- **Percentages without a decimal** are refused by the code.
- **Police:** in Louisiana the "Police Jury" governs a parish. Those votes are no longer taken for police money (395 of 1,920). A force that closes leaves the FBI's
  tables, and so does one that only stops reporting. The number that decides uses the places whose force is still in the tables. Beside it stands a row that counts every force that left for good as closed.
- **Crimes and road crashes after votes on alcohol:** places count by their residents, 3,000 at most, not 100,000. With the higher cap a few large cities carry the result: on votes with
  winners by lot the interval left out zero in 15% of the tries. With 3,000 it is 5% to 7%, and the intervals are no wider.
- **Which way an alcohol vote points.** Two Louisiana votes that forbid sales are turned around here, and four Minnesota votes on closing a town's own liquor store are left out (`docs/deviations.md`).
- **Crash rates** use the study's joined population series, which has no jumps where a new census begins.
- **Error bars of the fresh number.** With winners by lot they left out zero in 6.8% to 7.0% of the tries instead of 5%. They are the study's own and stay; the report says so.
- **A list is named for wrong winners** only from 30 second records on.

**Settled when the tables of test scores and police were ready** (3 and 4), before any vote was set beside them.

- **Test scores:** in some states the high school test got much harder or easier. Then districts that have only high schools jump. So beside each number stands the same with a score that
  allows for the grades a district has. The plain score decides, as planned.
- **Closed police forces:** of about 2,300 forces that leave the list of officers for good, about 1,000 are still in the list of crimes. They have not closed. The row that counts closed forces now takes only
  those that are gone from both.
- **The FBI's books of 2004 to 2009** stand on a server that is closed to programs. So outside California only votes of 1997 to 2001 and of 2012 to 2017 can tell something about officers.
  The check on the years before a vote stays as planned. It also takes in votes of other years, for which only the years before are on file.

**Settled when the lists of rules arrived** (4d), before any of them was set beside an outcome.

- **Cannabis shops in New Jersey:** 18 towns refuse shops according to one list of the state, while its list of licensed businesses has a shop there. They are left out, on both sides.
- **A part of a rule.** The lists also name places that have only a part of the rule: smoke-free offices, a network that belongs to a union of towns, a mere ceiling on parking. Such a place is
  nobody's look-alike. The list on zoning is different. It also names places that turned a reform down or have not decided yet, and these may be look-alikes. A place that only
  passed a plan, or a reform of another kind, is on neither side.
- **First a small step, then the full rule.** Then the day of the full rule counts.
- **A county's smoke-free law** often holds in the cities of the county too. Such a city has the rule from that day. It is nobody's look-alike, and its own later law is not new. Cities
  that the list names as exceptions are free of it.
- **Rules that were given up later** count from their day like any other. Gainesville's zoning reform lasted six months, for example.
- **Public networks:** the ones that serve homes decide. A third of the owners' networks reach only public buildings or businesses. They are shown apart.
- **Parking cuts that only let car chargers count as parking spaces** are not a reform of parking. New Jersey asked them of every town. They are left out, on both sides.
- **Homes below market price: no list.** The host of the network's map does not let programs read its rules, and we take that as a no. So seven rules remain, and seven deciding numbers.
- **The trial without real answers was not blind.** The code can be tried with the rule dealt out by lot. A second reviewer found, on made-up data, that a part of the real
  difference showed in that trial: places that took up the rule soon afterwards were dropped only if the lot had not picked them. This was repaired before the code was run on
  any of the lists. A made-up difference of 5% no longer shows in the trial and is found in the real mode.

**Changed after a second review of the code,** which used made-up data and winners drawn by lot. No result had been seen by then.

- **Second records (2).** Some votes stand in two or three lists of the study, and the study kept one copy. The code looked for that copy only under the first list's number and so passed over most of the votes on which two
  lists differ. Now each pair starts from the copy that the study kept, and a vote with several second records counts once in the total.
- **Closed police forces (4).** Large forces were still counted as closed, such as the sheriff of Denver, because they had stopped reporting. Now a force counts as closed only if it had fewer than
  ten officers, left both tables for good, and at least nine in ten of its state's forces stayed in the list that year. That leaves 737 forces. Some of them may only have stopped reporting. So the plan's
  thought that the truth lies between the two rows is dropped, and the row is only a rough check.
- **The rules (4d)** were tried again on made-up lists, with the repaired code. It found a made-up difference and nothing where there was none. The error bars leave out zero in 7 or 8 of 100 tries, and in 13 for
  New Jersey alone, which has only 21 counties.
- **The words of the report** could contradict their own tables in a few cases: a rule with a clear difference that its own check does not support, a change after a vote that was there before it,
  casinos for which there is no number. These cases now have words of their own.
- **The five tests notice only gross faults** when votes are few. With 700 votes they catch a jump as large as the whole spread between places in 3 of 10 tries. The report says so.

**Settled after a second agent had read every list of rules again** (4d), still before any of them was set beside an outcome.

- **Two places that the lists miss** are nobody's look-alike: St. Paul, Minnesota, opened a part of the city to second homes in 2016, and Upton, Kentucky, lies in a county with a smoke-free law.
- **Seventeen places that once had a public network** and sold it, or are missing from the map for another reason, are on neither side.
- **Zoning is shown once more without California, Oregon and Washington,** whose own laws opened zoning in all their cities.
- **What nothing is drawn from:** the smaller parking reforms. For 243 of the 420 with a day, no text backs that day.

**Settled while the new vote lists were read a second time** (1 and 2), before any of them was set beside an outcome.

- **The same vote under another name or day.** Two votes from Illinois looked new and were not: the study has one of them under the township of the same name, and the other on a day eleven weeks later. So a vote with exactly
  the same two counts as one of the study's now counts as known if at least 1,000 people voted, in the same state and within 100 days, whatever the name.
- **Counts of election night** (2). The school boards associations of Ohio and Oregon often print the count of election night. Close to the line such a count can name the wrong winner. 91 of their votes in the sample
  came within half a point, and so far only 15 of these have a second record. So the main number is also shown without the ones that have none. This row decides nothing.
- **The nearest votes, looked up one by one** (2). Huber Heights schools in Ohio, May 2025: the association and the county's web page both have the count of election night, 2,714 to 2,705. In the official count the levy
  [lost by three votes](https://www.whio.com/news/local/local-school-levy-fails-recount-scheduled/B62TZO34TRGNZEUEFGPXY36UEM/), and [a recount confirmed it](https://www.whio.com/news/local/local-school-levy-fails-by-3-votes-after-recount/WGAW2KFUZ5E2BKSL5ETMBASQBU/). Right at the line such an error matters most. So the official count is looked up for every vote of the sample within half a point of the line that nobody but the two associations or LandVote counts:
  51 in Ohio, 30 in Oregon and 48 of LandVote's, whichever side won. Sources are the counties' own papers, newspapers and the districts' minutes. What is found goes into the main number with the other second records. These votes
  were picked because they are close. So they are counted apart, and they say nothing on how often a list is wrong.
- **Places in several counties** (2). The first of these searches showed a second weakness. For school districts that lie in several counties, a list can lack the votes of one county. Riverdale schools in Ohio, November 2023: passed by less than one point in the
  association's list, but lost by six votes in the official count, as a web search quotes the local TV station. The two wrong winners found in Texas (Waelder schools, 2023) come from the same gap. It can turn a winner farther from the line than half a point. So the official count is also looked up for votes
  up to three points from the line, if more than 5% of the place's residents live in a second county, no second record exists and the vote enters the main number, whichever side won: 29 more in Ohio's and 14 more in Oregon's list, 36 in Texas, 52 in the list of Michigan's
  treasury, 3 of LandVote's, 4 from the article on North Dakota, and 2 from California's archive that have a row for one county only. For Michigan these are the votes since 2005. A comparison with the counties' own counts had shown by then that the treasury's list, too,
  sometimes lacks a county. Before 2005 the school districts of Michigan [ran these elections themselves](https://legislature.mi.gov/documents/2003-2004/billanalysis/House/htm/2003-HLA-4820-A.htm), so the count covers all their voters. They are counted apart like the others, and what is found goes into the main number. The other lists add up the counties themselves, or come from the district that counted.
  The main number is also shown without those of these votes that nobody confirms in the end. This row decides nothing.
- **Old taxes kept in** (1). Renewals are left out, as in the study. But the ballot does not always say that a tax renews an old one, and papers write it above all when a renewal fails. So a label counts only if its source is older than the count of the votes, whoever won. About
  40 labels rested on something younger, such as a paper printed after the count or a later ballot, and went back to "unknown". In a test on the votes alone, narrow losses are still called renewals more often than narrow wins, by 4.6 points in the new lists (0.3 to 10.8) and by 2.8 in the
  study's own (-0.1 to 7.3). That may be chance, and we found no cause. So the number is also shown for all taxes and bonds with the renewals kept in, where no label matters. This row decides nothing. If it says something else than the main number, it deserves more trust.
- **A tax that came or did not come** (2). A tax that voters allow shows up in the state's yearly tax tables, and one that they refuse does not. So Ohio's table of school income taxes and Oregon's tables of property taxes say who won, without any count. A fixed rule says when a
  table speaks for one vote alone. Oregon's rule was written down before the first winner was set beside a table, and mended five times after that, for all votes at once. Winners found this way go into the main number like the other second records.
- **Sites that keep programs out** (1, 5). On 26 December we looked for the terms of every site that had given us a page. What we knew only from a site that forbids programs is out, whoever won. This touches some labels in Nebraska (46 sales taxes went from new to unknown, which
  the main number treats alike) and Michigan, and one rule. For the cannabis shops of New Jersey an older list had shown which 29 places allowed them later than the common deadline. Without it all 176 places count from the deadline, which makes any difference look smaller.
- **Counts that call themselves unofficial** (1). 12 fresh votes within half a point of the line rest on such reports. We looked for a later source on each. Five were confirmed. For three more, what the district asked next fits the result. Four are open, and none was changed.
- **Votes asked in a part of a place** (1). Many townships in Ohio ask a levy only of the voters outside their villages. A county's report shows it where it also has the race for the township's board: in 14 of 77 such fresh votes, fewer precincts voted on the levy than in that race.
  Home values cover the whole township. That can hide a part of a difference. It cannot make one.
- **All lists together** (1). Two agents who had made none of the lists read all 33 side by side. No vote stands in the main sample twice. 1,283 votes stand both in a new list and in the study, and the winner is the same in all of them. Six rows were wrong and were repaired, one of
  them close to the line: a school vote in Carlinville, Illinois. The two agents also proposed three changes to our rules, for example to spare a few counties that rule 1 sets aside although their defeats seem complete. We left the rules as they are, since they were written first.
- **The smallest effect that the fresh votes could show** (1) is 2.5% of home values after three years, and 4.7% for school bonds alone. A gap to the study must be 2.7 points to be noticed. The study itself can see 1.1%. These numbers come from the last trial with winners drawn by lot, on
  the final lists: 8,955 fresh taxes and bonds, 2,116 of them within five points of the line, 5,919 with home values.
- **The smallest effects that the other tests could show,** from the same trial. Test scores after school bonds (3): 0.12 of the spread between districts in years 1 to 4, and 0.30 in years 5 to 8. After taxes for police (4): 11% more or fewer officers, 27% in violent crimes, 21% in property crimes.
  In Texas, 0.4 crashes with a drinking driver per 1,000 residents, where 0.8 are usual. Incomes 0.9%, tax returns 0.6%, jobs 1.8%, businesses 0.9%, asking rents 5%. Home values after cannabis shops or a refused casino (4d) 0.9%, after smoke-free laws 1.4%, after public networks 1.8%.
  New homes after zoning reforms 2.9 per 1,000 residents and year, and test scores after a school week of four days 0.25 of the spread. For violent crimes after votes on alcohol, and for parking reforms, there are too few places to say anything.

**After the new votes had disagreed** (26 December 2026, 04:52 UTC). The first real number was opened at 04:50 UTC. In the fresh votes home values are 3.0% lower three years after a narrow yes (−5.2 to −1.5, 5,893 votes). The gap to the study is −3.2 points (−5.7 to −1.7). All five tests pass. So section 1 decides: the
fresh votes *disagree*, and this goes to the top of the README and of the page, whatever we find below.

The checks below ask how firm this number is and where it comes from. They are the first thing here that was chosen after a result was seen, so the list was written down before any of it was computed. Seen by then: the numbers by list, state, kind of place, kind of measure and label, which
belong to the plan. Most of them lie closer to zero than the whole. And the window around the line, which the program chooses, is 5.0 points wide here and 9.0 in the study. The results of sections 3 to 5 had not been opened.

1. **The study's own checks** (`analysis.checks`), all of them, on the fresh votes: half the window to twice the window, error bars by county, without the votes within 0.25 points, false lines, without each large state, periods, places that had not voted in the three years before, all lists with those
   that the screen sets aside.
2. **The same window for both.** The fresh votes with the study's 9.0 points, and the study's with 5.0.
3. **Without one list at a time,** and without the ten places that move the number most.
4. **Other yardsticks.** The study's three other measures of home values, and the same comparison with the change in the county's other places taken into account.
5. **Winners drawn by lot,** 2,000 times: how often is a number this far from zero, and how often is an interval this far from it?
6. **Year by year,** from five years before the vote to eight years after it: when does the gap open?
7. **Is it the kind of vote?** The study's votes weighted so that they have the same mix of states, kinds of places, bonds and taxes, years and sizes as the fresh ones. If the study's number falls as well, the two sets differ because they hold other votes. If it does not, the mix is not the reason.
8. **Is it an error in the lists?** The votes that move the number most, on both sides of the line, are held against their originals once more, by readers who are not told what they are looking for.

**What we call it.** *Firm*, if in every run of 1 to 4 that uses the fresh votes (false lines, single states, single kinds and single periods aside) the number is below zero and its interval leaves out zero, and if the lot gives such a number less than once in 100 times. If not, we say on what it hangs. Either way it
stays at the top. Nothing found here changes a list, a label or a rule. If an error turns up, it is reported, and the number is shown with and without it.

**The test scores after school bonds** (26 December 2026, 04:55 UTC, after sections 3 to 5 had been opened). In years 1 to 4 after a narrow yes, scores are lower by 0.11 of the spread between districts (−0.22 to −0.04, 3,510 votes, old and fresh together). In years 5 to 8 the number is −0.02 (−0.21 to +0.14; first written here as −0.03).
The interval for years 1 to 4 holds neither zero nor the +0.04 of the published study. One of the five tests gives a warning: near the line there are a few more wins than losses (p = 0.049). Because this too was not expected, it gets the same kind of checks, written down before they were run:

1. The study's own checks, as in point 1 above.
2. Old and fresh votes apart.
3. Reading and math apart, and with the scores of years 3 to 2 before the vote held constant.
4. Winners drawn by lot, 2,000 times.
5. Year by year, from four years before the vote to nine after it.
6. Does a yes change who is tested? The number of pupils tested, in percent, after a narrow yes.

It is called *firm* by the same bar: below zero with an interval that leaves out zero in every run of 1 to 3 on both sets together (false lines, single states and single periods aside), and less than once in 100 draws by lot. Old and fresh votes apart are too few for that bar. For them we only say whether they point the same way.

**The rest of the county** (26 December 2026, 05:19 UTC). Two readers had been asked to break the two numbers. They were still at work when this was written, but we had seen their notes. With their own code they got the same numbers. They had also looked at things that our checks do not cover:

- In the fresh votes, home values in the *other* places of the county are lower too after a narrow yes: −1.6% (−3.0 to −0.5) for all its places, −1.0% (−2.4 to +0.1) for its places of the same kind. These places had not voted on the question. In the study's votes it is +0.6% (−0.1 to +1.5).
- The gap in the fresh votes sits within one point of the line. From one to five points away, winners did a little better than losers.
- The lower test scores come from small districts: −0.19 with fewer than some 1,100 pupils tested, 0.00 above that.

So three checks are added. They are run with our own code, and we had computed none of them before this was written.

1. **Homes in the rest of the county.** For every vote (those of whole counties aside) we take the homes of its county that lie outside the place that voted: the census tracts, or ZIP codes, that have at most 1% of their homes in the place, in every county that holds at least a tenth of the place's homes. What did
   their prices do in the three years after the vote, less the state average that is taken off the place itself, and with their own trend before the vote held constant? A tax in one place can hardly lower the prices next door. So this number should be zero. Three rows for each index (FHFA by tract, Zillow by
   ZIP code): the place itself, the rest of its county, and the place less the rest. For the fresh votes, the study's votes, and both together.
2. **Where the gap sits.** The average change in home values by distance from the line, in steps of one point, for the fresh votes and for the study's.
3. **Test scores.** The same question for the county's other districts, where at least two have scores. And the number for districts below and above the middle size.

**What we say.** If homes in the rest of the county are lower too and the interval leaves out zero, we write that a part of the fall was not made by the votes. If the interval holds zero, we write that this check gives no clear sign of that. How large the part is we do not say, since the intervals are wide. The place less the
rest of its county is shown next to the main number, whatever it says. The same holds for the test scores. Nothing here takes back what section 1 decides: the fresh votes disagree, and that stays at the top.

**Counted by pupils** (26 December 2026, 05:23 UTC). The first of these readers has reported, on the test scores. The arithmetic held. Two things in this plan were wrong. The published study's figure for years 5 to 8 is +0.08; the +0.09 written above is its figure for the eighth year alone. And its numbers are not quite in our unit: it
counts districts by the number of pupils tested, in the spread between the districts of the whole country, while here every vote counts alike, in the spread between the districts of a state. Counted by pupils, the reader finds −0.03 (−0.14 to +0.05) for years 1 to 4. We repeat that with our own code, for both spans of
years, and show it next to the planned number. The planned number stays the one that decides.

**The same window in every row** (26 December 2026, 05:32 UTC). The check on the rest of the county has been run and stands in the report. The reader who tries to break the number on home values points to two weak spots in it, both in their notes. Every row of our table chose its own window, from 5.5 to 10.3 points, and the
fresh number depends on the window more than on anything else. And neither of the two indexes is quite the one of the main number, which takes Zillow's city index where there is one and FHFA's elsewhere. With their own code, the window of the main number in every row, and its index, the reader finds −2.6% (−4.8 to −1.0) for the
place, −1.6% (−3.3 to −0.3) for the rest of its county, and −1.0% (−2.5 to +0.3) for the place less the rest. We repeat both with our code: a third index, "as in the main number" (where the place has Zillow's city index, the rest of its county is measured by Zillow's ZIP codes), and a second table with the window of the
main number in every row. The words fixed above still follow the first table and its two indexes. The new rows stand beside them, and we say in words where they differ.

**With and without the errors, and where the number sits** (26 December 2026, 05:53 UTC). All readers of the home-value number have reported. The number itself, its home values, its lists and its error bars came out the same from their own code. What follows is what they asked for, or what this plan had promised. We
say for each point which numbers we had already seen from them.

*Point 8 of the first list is done.* Two readers held the 60 votes that move the fresh number most (35 of them downward) against their originals. In all 60 the place and the needed share are right, and no winner is shown to be wrong. Something else is wrong in five of them. Fremont, Iowa, 3 May 2016: not a new tax,
the town had it since 1997. Rosalie, Nebraska, 2010: the index speaks of other places, 5% of its homes are in the village. San Mateo County 2018, Ocean Township's schools (New Jersey) 2022 and Milton Township (Ohio) 2020: the federal index lies 11 to 21 points from Zillow's. In 19 more something could not be settled.
Beside the 60 they found eight more wrong labels, the same tax as Fremont's in seven other towns of its county on the same day and a renewal of Genoa's schools (Ohio, 2006) marked as unknown, and two more open cases (Blackbird Township, Nebraska, 2010: the count seems to lack the absentee ballots; Waterford, California,
2005: the state's two records name a different needed share). Every one of these votes, with what is wrong or open, stands in `data/extra/readers_votes.csv`. (Corrected at 05:55 UTC, still before any of this was run: Genoa's renewal of 2006 is no fresh vote. The study's own list has it, rightly as a renewal. So something is wrong in 12 fresh votes, not 13, and "the 13 votes" below are 12.) No list and no label is changed. The number is shown with and without them:

1. without the 13 votes in which something is wrong; also without the 21 open ones;
2. Fremont's flaw looked for in all votes, whoever won: without every vote on a local sales tax in Iowa that is not known to be new, in a place that took in such a tax in an earlier year. Iowa allows only one such tax, so the question cannot have brought a new one;
3. without all of these.

Each time also the gap to the study. Of these we had seen only the number without the open vote that pulls most (Oak Park, Michigan, 2012), −2.7%. *How to read it.* The 60 were picked because they move the number most, and more of them pull it down than up. So leaving some of them out brings it nearer to zero almost by
itself, and nobody knows how many such flaws the votes hold that were not read. Rows that treat all votes alike are in the report already: questions known to be new, places whose own homes make up most of the index, lists that name the official winner, renewals kept in.

*Where the number sits.* Our table by distance showed it, and two readers worked it out: the whole difference comes from the votes within one point of the line. We repeat with our own code, all of it already seen from them:

4. without the votes within 0.5, 0.75 and 1 point (−1.4 to −1.5%, +0.9%, +0.8%);
5. the plain difference between winners and losers, with the trend before the vote held constant, within one point (−3.0%) and from one to five points (+0.5%);
6. the table by list, state, kind and label once more with one window, that of the main number, in all rows. Until now every row chose its own, and small groups get wide windows. So bonds said −1.6% and taxes −1.8%, and both together −3.0% (seen: −2.6% and −2.9%);
7. votes compared only with votes of the same state and year (seen: −1.3%, −2.6 to 0.0). The number is a change less the state's average, so it can also move because the winners happened to lie in other states and years than the losers;
8. only the counties in which both the fresh lists and the study have votes near the line (seen: −3.4% and +1.0%). This is the direct form of point 7 of the first list.

**What we say.** Section 1 still decides, and its sentence stays at the top: the fresh votes disagree. Right after it the report says where the difference sits, what homes in the rest of the county did, and that we therefore do not read it as an effect of the votes. If the number without the 13 votes, or its gap to the study,
holds zero, that is said there too. We do not say that it *is* chance: drawn by lot, such a number comes up less than once in a thousand times.

**What would settle it: a test for votes that nobody can have seen yet.** Written down now, for whoever comes next. *Votes:* new taxes and bonds from 1 February 2023 to 31 December 2024 within five points of the line, from the study's lists and the fresh ones, about 1,100 on file. Their three years are over at the end of 2027.
*Number:* the change in home values of the place less that of the rest of its county, as in "The rest of the county", index as in the main number, windows of 5 and of 9 points. *It confirms a fall* if the interval lies below zero in both windows, and still does without the votes within one point. *It speaks against one* if the interval
in either window leaves out −3%. With as many close votes as now it would see falls of about 1.8% and more.

*Corrected on 26 December, 08:15 UTC, after a reader had held this test against the data. Nobody has run it.*

- *Votes.* 56 of the votes of 2023 had a number three years later already, and it stands in the results. For 352 more, Zillow's index by ZIP code showed it. So the votes start on 1 December 2023: no index on file knows their third year. 724 of them up to the end of 2024
  lie within five points of the line, and 1,610 up to November 2026.
- *When.* The test is run at the end of 2027 with the votes up to the end of 2024. If it gives no answer then, it is run once more at the end of 2029 with all of them.
- *What speaks against a fall.* An interval that lies below −3% "leaves out −3%" too, so a larger fall would have counted against a fall. It must read: the interval in either window lies wholly above −3%.
- *How much it sees.* "Falls of about 1.8% and more" was far too hopeful. Only 449 of the 724 votes, and 1,011 of the 1,610, have home values for the place and for the rest of its county. [`settle.py`](../src/closecalls/extra/settle.py) tries the test on home values that are lent from older votes. If
  there is no fall, it speaks against one of 3% in 79 of 100 tries at the end of 2027 and in 98 at the end of 2029. A true fall of 3% passes all conditions in 21 and in 42 of 100. The interval also needs a second, wider window. It is as many times the first as in the main numbers: 10.2 and 15.7 points.

**Two facts on the rules** (05:54 UTC). The reader of section 5 got the same numbers and found two sentences that are not quite true. Only California opened zoning in all its cities; the laws of Oregon and Washington reach their larger ones. And Michigan's list of cannabis shops names the places that told the state they refuse.
All others count as open to shops, though some refused without saying so, and at least 40 of the 401 opened only later. Both make a difference look smaller, if there is one. No number changes.

**Texas's own test scores** (26 December 2026, 06:02 UTC, before any of these files was opened for this). The last reader judged our reasons for leaving sources out, and found some wrong ones. One matters here. We had written that the federal files hold the same results as those of Texas's education agency. That is
true for 2009-10 to 2018-19 only. The agency has published, by district, the share of pupils who passed since the 1990s, and it still does. Texas has more close school bonds than any other state. For years 1 to 4 the federal files serve 195 of its votes within five points of the line. The state's own files could serve up to
about 400 more, and nobody here has seen what followed these votes. So this is the one fresh test of the lower scores that can be made today.

- *Table:* the share of all pupils who passed reading (or language arts) and math, all grades together, by the lowest passing mark of the year. The measure is that of section 3: the share becomes a normal score, the average of the state's districts is taken off, the rest is divided by their spread, and reading and math are averaged.
  Average and spread count each district by its pupils tested or, where the files do not give these, by the pupils in the tested grades. There were no tests in spring 2020. Whoever builds the table does not look at any vote.
- *Votes:* school bonds of Texas districts, the study's and the fresh ones, picked as in section 3.
- *The number that decides:* years 1 to 4 less the base, only for votes for which the federal files have no such number. It confirms the lower scores if its 95% interval lies below zero. It speaks against them if the interval leaves out −0.11, the number found with the federal files. (Corrected on 26 December, 08:26 UTC: it speaks against a fall as large as 0.11 if the interval lies wholly above −0.11. As first written, a larger fall would have counted against a fall.) If neither, it is too small to say, and we write that.
- *Beside it:* years 5 to 8; the years before the vote; counted by pupils; all votes of Texas with the state's own scores; the votes that both sources serve, with each, as a check of the table; and the number for all states, with Texas's own scores put in where the federal files have none.
- The code is tried with winners drawn by lot first. The smallest effect that it could find is written here before the real run.

**Second records for lists that had none** (06:02 UTC). Missouri's auditor keeps a register of local bonds with a scanned page for each, many with the count of votes. Texas and Arkansas list the places in which alcohol may be sold. The first is set beside our Missouri lists, the others beside the votes on alcohol of both states.
The rules are those of section 2. No list is changed. *What came of it* (07:10 UTC): 106 of the Missouri votes have a pair. The lists of places with alcohol sales name no single vote, so those votes are told apart from the second records. A sheet of the Texas commission of 2009 was used at first. It had
come from a web archive that now turns programs away, so it was dropped after the comparison, and the rest of the rule was kept.

**Texas's own test scores: not run** (06:12 UTC). The agency's [site policies](https://tea.texas.gov/about-tea/welcome-and-overview/site-policies) say that everything on its site "is copyrighted by the Texas Education Agency and cannot be used without the express written permission
of TEA", with exceptions for the state's public schools and for the personal use of its residents. Another page of the agency invites readers to download the whole set. A person has to settle that, for example by writing to the agency. So no score was read, no table was made and nothing was computed.
The block above stays as it is, for whoever gets the permission. A list that links the agency's district numbers to our places was made from federal files alone and found right in 40 of 40 districts drawn by lot.

**The test scores and new passing marks** (06:33 UTC, after the results). A reader who looked into Texas's scores also worked out our table of test scores again. All 142,284 rows were equal. But the reader pointed at something that we had not thought of.
The score is zero on average when districts are counted by pupils. The number of section 3 counts each vote alike, so in effect each district once. When a state sets a new passing mark, the typical district then moves even if nothing happened in its schools: in Texas, for made-up
votes of 2013-14 to 2016-17, by −0.13 to −0.26. The reader thinks that this can move our number by about 0.02. For officers and crimes the state's average change is taken off, for the scores it is not. So these rows are added, for school bonds and years 1 to 4, each with its own window:
1. the district less the average change of its state's districts over the same years, each district counted once, at least eight of them (as for officers and crimes). The same for years 3 to 2 before the vote, which should be zero;
2. the same, but only against districts of about its size: below or above the middle number of pupils tested in the state in the years of the base;
3. without districts with 200 or fewer pupils tested in the years of the base. Their shares are published only as ranges;
4. without votes with a year, from that of the vote to the fourth after it, in which the district's enrollment differs by more than a quarter from the year before (mergers, online schools).

The number that was planned stays the main number, and the bar for "firm" keeps its 12 rows. If row 1 holds zero, the report says: "Less the average change of the state's districts the number is (…), which holds zero. So a part of the fall may come from new passing marks." If it leaves
out zero: "New passing marks do not explain it: less the average change of the state's districts the number is (…)." Rows 2 to 4 are shown beside it, whatever they say.

*Two corrections to the blocks above on Texas.* The federal files do not use the lowest passing mark in every year: in 2017-18 the shares fell by about 30 points in every larger district of Texas, which is a higher mark and not worse pupils. So each vote's years should come from one of the
two sources and never from both. And "no score was read" is true of 26 December only. On 22 December three data files of the agency had been downloaded before its terms were read. Nothing was computed with them, and they are deleted ([conduct.md](conduct.md)).

**An error that Missouri's register of bonds shows** (06:44 UTC, after the results, before the number is computed again). The auditor's site is open after all: our own program had taken its complete pages for a check for browsers ([conduct.md](conduct.md)). So the pages of 273 bonds were read. In
all 90 votes that stand in both records with one question that day, the winner is the same. But the register shows that the rule for the needed share was not what we took it to be. Our lists ask for two thirds in August and November of odd years, as the constitution says for days that are not general or
primary elections. On 3 November 2009 four sevenths was enough: Hillsboro's schools sold bonds after 58.2% yes that day, and the school district of Independence had [told its voters](https://www.slideserve.com/judah/presented-august-6-2009-powerpoint-ppt-presentation) beforehand that it needed
four sevenths. So the bond vote of Independence 30 (`mo_jackson-f491c2968c`, 68.6% yes) was won by 11.5 points and not by 1.9. It belongs among the votes in which something is wrong. No list is changed. It joins [`readers_votes.csv`](../data/extra/readers_votes.csv), and the table "With and
without the errors" is computed again, by the same rules, whatever it says. The other votes on such days in our lists are more than eight points from the line under either rule, or the county itself printed two thirds (Jefferson County R-VII, 2013).

**The last votes** (07:11 UTC, after the results, before any of these votes was read). While the table of all sources was put in order, we found open archives of counties that nobody had read. Some had been left for lack of time. Others our own program had taken for closed by mistake. They are read now:
Butler, Grundy and seven more counties in Iowa, and what was left over in six others; Barry, Bay, Calhoun, Lapeer, Grand Traverse, Montcalm, Wexford and St. Clair in Michigan; Adams in Illinois; Riley in Kansas; Callaway in Missouri; Gloucester in New Jersey; and seven counties in Oregon.

- *Rules:* those of section 1. Whoever collects the votes does not look at what followed them, and is told not to open our results. A second reader checks each list before it is set beside home values.
- *A set of their own.* These votes do not join the fresh ones. The fresh number and its gap to the study stay as they are, and so does what they decide.
- *Numbers:* the main number for (1) the last votes alone, (2) the last votes less the study, (3) the fresh and the last votes together, and their gap to the study, (4) all three sets together. Votes that the study or a fresh list may already have are left out first. All of this is shown, whatever it says.
- *How to read it.* We expect about 500 new taxes and bonds, one in twelve of the fresh ones. Alone they could see only a change of about ten percent. So number 1 decides nothing: if its interval holds zero, we write that the votes are too few to say. If it leaves out zero, we write on which side.
  The sentence at the top changes in one case only: if the gap of number 3 holds zero, it adds that with the last votes the two sets no longer clearly disagree.
- *What stays unread.* 606 volumes of New Hampshire's town reports: in the 714 that were read, about 1,900 counts had to be typed or mended by hand. Most of their taxes are very small: of 5,410 taxes and bonds in our list the main number
  uses 1,176, and 269 of these are within five points. So the 606 volumes would add about 50 close votes, by a guess. And 325 files of Ohio's counties in a web archive that lets a program have about five of them every twelve minutes.
- *Added at 07:21 UTC, when none of these votes had been set beside what followed:* 13 counties in Florida whose own sites our program had also taken for closed by mistake (Manatee, Pasco, St. Johns, Bradford, Columbia, Franklin, Gilchrist, Hendry, Highlands, Indian River, Nassau, Putnam, St. Lucie);
  the yearly reports of the commission that watches over budgets and taxes in Multnomah County, Oregon (Portland); and questions of towns, villages, cities and counties in the open county reports of Wisconsin, with McLeod and Kandiyohi counties in Minnesota. At 07:23 UTC Morrow County in Ohio was added, for the same reason. The rules and the four numbers stay the same.
- *Added at 07:45 UTC, before the real winner of any of these votes was used:* with so few votes the usual interval can be too narrow. We tried the program on unfinished lists and let a coin pick the winners 300 times. The interval of number 1 left out zero in 8 of 100 draws, not in 5.
  So the program also draws the winners by lot 2,000 times. If more than 5 in 100 draws give a number as far from zero as the real one, we write that the votes are too few to say, even where the interval leaves out zero.
  The five tests are shown for these votes too, but they decide nothing: in the first draw one of them failed although a coin had picked the winners.
- *Added at 08:06 UTC, before the real winner of any of these votes was used:* the reader of St. Clair County in Michigan also read what was left over of two counties beside it, which this plan had not named: Oakland County's printed reports of
  November 2004 to August 2008 and Macomb County's reports of August 1994 to November 1996. The rules and the four numbers stay the same. A second reader checked the program before this run and found no fault in how it picks votes or
  works out the numbers. Four small things were mended: this line, the words for the case that so few votes give no number at all, a test that could never fail, and the same rule for too few votes in the second program.
- *Added at 08:10 UTC, before any of these pages was read and before the real winner of any last vote was used:* three more small sources. (a) Cole, Christian and St. Francois counties in Missouri, whose reports print short names only: the
  questions whose name says that they are a bond or a tax, or whose words stand on an open page that is older than the count; with them Douglas County in Kansas, 2021 to 2024. (b) The own sites of about 16 counties in Minnesota, for
  votes that the study's list lacks. (c) The own sites of the 32 school districts in New Hampshire that vote by ballot and are not in our list. The same rules hold. If one of them is not read and checked by 10:30 UTC, the run is made
  without it, and the table of sources says so.
- *Second records.* Wisconsin's county reports are set beside the study's close votes there, and tables of taxes in force in Iowa, Missouri and Minnesota beside votes on such taxes, by the rules of section 2.

**An error that the last votes show** (09:33 UTC, after the results, before the number is computed again). The schools of South Hampton, New Hampshire, are among the last votes. Their yearly reports say that a pay agreement there holds only if all school districts around Hampton say yes. Hampton Falls
is one of these districts, and its pay agreements are in our list `nh_sb2`. Three of them stand there as won, and yet the money was never raised. In March 2001 Seabrook said no to both agreements of that year. Hampton Falls' own report says: "the contracts were defeated". In March 2008 South Hampton said
no to the third. Two of the three raise too little to count. The other is among the fresh votes (`nh_sb2-e11a2a51da`, 446 to 340, 6.7 points from the line). No list is changed. It joins [`readers_votes.csv`](../data/extra/readers_votes.csv) as a wrong winner, and the table "With and without the errors" is computed again, by the
same rules, whatever it says. We searched the 937 report texts of New Hampshire that we have for the same rule elsewhere and found it nowhere else.

### After readers had held the report against this plan

*Written down on 26 December, 08:26 UTC, before our own code had computed any of it. The readers' numbers are named here, so all of this decides nothing.*

- *Votes of the same state and year.* This row takes some 280 averages off some 1,400 votes near the line. A reader found the usual interval too narrow for that: with winners drawn by lot it left out zero in 16 of 100 draws, and a number as far from zero as the real one came up in 13. So we draw the winners 1,000 times
  ourselves. If the interval leaves out zero in more than 8 of 100 draws, the report says that it is too narrow and gives both shares. If more than 5 of 100 draws give a number as far from zero as the real one, it says that votes of the same state and year show no clear difference.
- *Violent crimes after money for police.* The number is high (+20.5 percent) and was never meant to decide anything. The report gave weak reasons for not reading it as an effect. Four rows are computed again that readers had found: only places with at least 30 violent crimes a year before the vote (+9.3, −8.0 to +23.2);
  crimes per 1,000 residents in cities and townships (+0.46, −0.39 to +1.33); without the five places that push the number up most (+7.9) and without the five that pull it down most (+30.8); and the same jump at 13 made-up lines. The report shows them whatever they say.

**Four checks that nobody had planned** (10:17 UTC, after the numbers of the last votes were known). Readers of the final texts computed them before anybody had written them down here. So they are no test, and they decide nothing. But they show how much the numbers hang on a few votes,
so they join the tables, and the report says what they show:

- *The last votes less the fresh ones.* The plan compares the last votes with the study only. The last votes lie 9.1 points above the fresh ones (2.3 to 18.2), so the two sets of later votes do not agree with each other.
- *The fresh and the last votes together, without the votes in which a reader had found a mistake.* This was done for the fresh votes alone. Together they then say −1.1% (−3.1% to +0.4%), and the gap to the study holds zero.
- *The same two sets with the window of the study.* Within nine points of the line, as in the study, they say −0.7% (−2.6% to +0.5%).
- *The last votes without the one that moves their number most.* It is the police tax of Pontiac, Michigan, of January 2008.

**Two corrections** (10:17 UTC, found by a reader). *Second records.* The study's bonds in Texas were also held against the state's table of debts. That was done at about 09:00 UTC today, by the rules of section 2, and no block above names it. *All lists together* (04:45 UTC) says that 1,283 votes stand both in a new list and in the study with the same winner.
Three of them had another winner: Genoa and Cloverleaf schools in Ohio and Amity schools in Oregon. In all three the new list is right.
