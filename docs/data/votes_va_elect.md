# Virginia local referendums (`va_elect`)

**What.** Bonds of counties, cities and towns, county food and beverage taxes, the 1% school sales tax, alcohol sales, elected school boards, town charters, casinos and betting. 454 questions of 140 places, 7 November 2000 to 14 April 2026; 17 within 2 points of the threshold, 54 within 5; 76% passed.

**Where.** The Department of Elections' [historical database](https://historical.elections.virginia.gov): totals, votes by precinct, and each question's page, which has the full ballot text for nearly every question from 2011 on and only a short label before.

**Result.** The state marks the winner. It agrees with the counts every time.

**Threshold.** More than half of the votes on the question; the laws are cited in `va_elect.py`. One exception: the Timberlake watershed district (2019) needed two-thirds.

**Place.** The site files town and district questions under their county. Precincts and wording were used to give 44 of them their real place; three had been filed under the wrong county or city.

**Checks.** About 45 results compared with county papers, newspapers and other sites, among them most of the closest: no different winner. Food tax votes from 2000 to 2015 number 59, the same as the Tax Foundation counted. 60 random titles: no wrong purpose, one unknown.

**What to watch.**
- Few votes are close. Bonds pass 93% of the time, and two thirds of them come from four counties near Washington.
- November 2015 is missing altogether, and 15 questions of 2002 to 2009 are listed without votes (in the rejected file). November 2026 is not posted yet.
- Some counts are incomplete. About 40 questions before 2015 show no absentee votes; in Mathews County in 2014 that left out 367 of 3,360. Seven questions of 2017 and 2021 lack a precinct or two. Two close votes have no absentee votes: Warren County's food tax of 2003, whose result is confirmed, and Sunday sales in Patrick County in 2001, which is not.
- A yes allows a tax or bond and does not order it.
- One bond in five has no amount, because old labels were cut short.
- Advisory questions (monuments, light rail and others) are left out.

**Terms.** Public election records. The site's robots file is the same as that of New Mexico's statistics database: it turns away, by name, crawlers that gather text to train AI models, Anthropic's among them, and lets all other programs in. [`conduct.md`](../conduct.md) says why this list was kept. Our program opened about 500 pages there.
