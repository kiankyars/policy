# North Carolina local referendums (`nc_sbe`)

**What.** Every county, town and district referendum that the State Board of Elections has posted: alcohol sales (431), bonds (324), quarter-cent county sales taxes (189), changes of government (66), property tax questions (39), and a few others. 1,065 questions of 344 governments, 6 May 2008 to 3 November 2026; 83 within 2 points of the threshold, 202 within 5; 71% passed.

**Where.** The Board's [results files](https://www.ncsbe.gov/results-data/election-results/historical-election-results-data) for the names and its [results site](https://er.ncsbe.gov) for the counts, joined with its lists of ballot questions, which give the full wording. The older files (from 1996) hold no local questions before May 2008.

**Result.** Worked out from the counts. The site's counts are used because some files were made before the official count; the two differ in 60 of 1,145 county lines and in one result (Bald Head Island 2015, a tie, which fails).

**Threshold.** More than half of the votes on the question, for every kind; no turnout rule. The laws are cited in `nc_sbe.py`.

**Amounts.** Bond principal and tax rates from the ballot wording, a few from the State Treasurer's list.

**Checks.** No different winner in any outside list: the county association's table of sales tax votes (53 counties identical), the legislature's count since 2016 (19 passed and 70 failed; here 19 and 71), the state alcohol commission (200 agree), UNC's list of 213 bond votes, news reports for 2009 to 2020. Two news reports with swapped results were themselves wrong. 60 random titles: no wrong purpose.

**What to watch.**
- Votes held on a date of their own before 2012 and in May 2013 were never posted. Those known from other lists (about 45 on alcohol, 5 on sales tax) all passed, so wins are slightly undercounted in those years.
- A yes to the sales tax allows, but does not force, the county to levy it. Counties often ask again two or four years later.
- A yes on alcohol ALLOWS sales. Several alcohol questions share one ballot; if "on and off premises" passes, the narrower ones do not matter.
- Bonds nearly always pass (90%) and sales taxes rarely (23%), so close votes are few in both.
- Alcohol votes in county townships, which are not governments here, are stored as special districts and have no id.

**Terms.** Public election records, no restrictions stated.
