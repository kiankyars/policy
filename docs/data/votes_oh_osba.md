# Ohio school levies, bonds and income taxes (`oh_osba`)

**What.** Every school money question since 2010: operating and building levies, bond issues and school income taxes. 4,230 questions in 578 districts, 2 February 2010 to 3 November 2026; 580 within 2 points of the threshold, 1,432 within 5. 62% passed.

**Where.** The Ohio School Boards Association's [Levy Results database](https://fms.ohioschoolboards.org/fmi/webd/LevyResults), saved with the site's own export button.

**Result.** Worked out from the counts; the database does the same.

**Threshold.** More than half of the votes, for every kind and year: Ohio Constitution [article XII, section 2](https://codes.ohio.gov/ohio-constitution/section-12.2), Revised Code [5705.26](https://codes.ohio.gov/ohio-revised-code/section-5705.26) (levies), [133.18](https://codes.ohio.gov/ohio-revised-code/section-133.18) (bonds), [5748.03](https://codes.ohio.gov/ohio-revised-code/section-5748.03) (income tax).

**The counts are typed by hand, mostly on election night.** Set against the state's official counts for 2010-2012 and November 2018 (`oh_sos`, 990 questions), the total is a median 1.9% short and the margin a median 0.14 points off; one in twenty is off by 1.5 points or more. Nine had the wrong winner, four of them among the 153 decided by less than 2 points. We removed those nine and 14 others that were off by 3 points or more. For other years the only check is the official reports of twelve counties (`oh_counties`): the same winner in all 593 questions found in both, 72 of them within 2 points. A few wrong ones must remain in counties we could not check.

**Checks.** The yearly number of questions and of losses matches the [published state totals](https://www.oepiohio.org/wp-content/uploads/2026/04/School-Operating-Capital-Levy-Totals-By-Year-1984-2022.pdf) for 2010-2021 (3,610 here, 3,595 there), so losses are not missing.

**What is left out.**
- 2003-2009: 3,254 questions whose counts are only placeholders.
- 27 rows of November 2017 that hold the count of the row before them. The shift is proven, so they could be repaired; we did not.
- Four counts copied from another row, and about 210 whose total is under 60% or over twice what that district and day lead one to expect. The rule ignores who won. It drops a few more renewals than new levies (5.7% against 2.7%).

**What to watch.**
- Many of these votes are also in `oh_sos` and `oh_counties`, with official counts. Use those first and count each vote once.
- Ohio districts often go back to the voters every few months until they win.
- "Replacement" and "substitute" levies are marked as renewals, though a replacement can raise the tax.
- The list shows about 55 income taxes as plain levies (a per cent sign, a rate such as .0075, or the state's report gives them away); we put them right.

**Terms.** The site says "Copyright, all rights reserved", so the file stays out of the public repository. The robots file of the association's main site turns away crawlers that collect text for AI training, Anthropic's among them, and lets others in. We have no copy of a robots file of the database's own address.
