# South Carolina local referendums (`sc_elect`)

**What.** County and school sales taxes, bonds of schools, counties and towns, Sunday alcohol, fire district taxes, forms of government, zoning. 419 questions of 179 places on the November election days of 2008, 2010, 2012, 2014, 2016, 2018 and 2020 to 2026; 35 within 2 points of the threshold, 90 within 5; 76% passed.

**Where.** Three public records of the State Election Commission: the [election history site](https://electionhistory.scvotes.gov) (votes and winner to 2024), the [county reports by precinct](https://www.enr-scvotes.org/SC) (2025 and 2026), and the [ballot texts](https://vrems.scvotes.sc.gov) (from 2012).

**Result.** The state marks the winner up to 2024, and the mark agrees with the counts every time. For 2025, 2026 and fourteen earlier questions that had to be added up over counties, turned around or read from a county report, the result is computed from the votes.

**Threshold.** More than half of the votes on the question; the laws are cited in `sc_elect.py`. Dissolving a watershed district may need two-thirds; both such votes passed with more than that.

**Checks.** The state's lists of local taxes agree with all 107 county and school tax votes old enough to test: a tax followed each of the 77 that passed and none of the 30 that failed. Of the 382 questions on the history site, 366 have the same votes in a county report. The school boards association's list (33 votes) and about 45 news or county reports show no different winner. 60 random titles: one wrong purpose, since corrected.

**What to watch.**
- Votes on any other day are missing: about 50 school bond votes and many town votes. So are November 2009, 2011, 2013, 2015, 2017 and 2019.
- Before 2012 the record holds no ballot text. The subject of those questions comes from news, tax lists and other lists; 15 remain unknown, one of them very close (Clarendon County 2008, 7,172 to 7,059), and for nine fire district votes it is unknown whether a tax or bonds were asked.
- Many sales taxes come with a second question on bonds to be repaid from them. The two are one decision.
- Whether a sales tax is a renewal was worked out from the tax lists where the ballot does not say.
- November 2026 is the county count, not the certified one.

**Terms.** Public election records. The history site's robots file is the same as that of New Mexico's statistics database: it turns away, by name, crawlers that gather text to train AI models, Anthropic's among them, and lets all other programs in. [`conduct.md`](../conduct.md) says why this list was kept. Our program opened about 500 pages there.
