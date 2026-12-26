# Sedgwick County, Kansas (Wichita): local questions of 2000 to 2026

**What.** Local yes or no questions in Sedgwick County: school bonds, city sales taxes, a county sales tax for an arena, liquor votes, casino votes,
votes on how a city or school board is elected, and a few township questions.

**Where.** The county election office has a page for each election since 2000, https://www.sedgwickcounty.org/elections/election-results/. Until 2019
the counts are in the page itself. Since then the page links to the official summary. The county's notices of election give the words of the questions
of 2024 to 2026.
Read by `src/closecalls/extra/ks_sedgwick.py`. The list is `data/extra/votes/ks_sedgwick.csv.gz`.

**Threshold.** More than half. For sales taxes the law asks for "a majority of the electors of the city voting thereon" (K.S.A. 12-187, as a web
search quotes it from [a bill of 2021](https://www.kslegislature.gov/li_2022/b2021_22/measures/documents/sb21_enrolled.pdf)). The state's site for its laws turns
programs away, so the law on school bonds was not read. The state's yearly list of school bond elections marks two close ones as passed (Wichita 2008 with 51.1% yes, Maize 2015 with 53.2%),
which fits more than half. So does its list of bonds that passed: the closest win there is 800 to 789 (Hesston, August 2022). The county prints no
"passed" or "failed", so the result is computed from the counts.

**Result.** 72 votes, none refused, 7 November 2000 to 3 November 2026. 54 are taxes or bonds: 27 bonds, 23 sales taxes, 2 school budget limits, 2
property taxes. All 54 are linked to a government id. 17 of them came within five points of the line (8 within two). 38.9% of the taxes and bonds lost,
and 37.5% of all. They belong to 23 governments.

**What was asked.** The county's own title says it for most votes. Where the title does not say it ("Wichita Question", "Payne"), the vote was left
out, unless the county's notice of the election tells it. The state's list of tax rates was not used to fill such gaps, for it shows only taxes that
passed. We looked further for the four unnamed votes within five points of the line, and took only what does not depend on who won. That brought in two.
A news agency's report of the next day calls "Haysville Question" of April 2014 a sales tax of 1%. And a vote on a school district's historical museum
(Derby, April 2001) is by law a vote on a tax of at most one mill (K.S.A. 12-1684). ks_sedgwick_votes.csv has one line for each of the 140 local
questions, with the reason for each of the 68 that were left out: 50 because the page shows only Sedgwick County's part of a vote that reaches into other
counties, 16 because the words do not say what was asked, 2 because they changed the state constitution.

**Checks.**
- A second reader wrote another program and went through all 11,092 contests on the saved pages and all papers. No local yes or no question is missing from
  the table, and the counts of all 72 votes are right.
- 71 of the 72 votes were read a second time in another way (the sum of the precincts for the pages, another way of reading for the PDF files); one
  page has no precinct counts. 70 have the same counts. The one that differs is the Wichita school bond of 2008: the precincts add up to 58,620 and
  56,157, the county's total says 58,561 and 56,093. The total was kept.
- All taxes and bonds within five points of the line were read again: kind and place are right.
- The state's list of school bonds that passed since 2016 has five of these votes (Goddard 2017, Derby 2018, Renwick and Maize 2019, Valley Center
  2024). It agrees that all five passed. Its counts are the same for Derby and for Sedgwick County's part of Renwick, and 1% to 7% lower than the
  county's official ones for the other three.
- Haysville's sales tax of November 2023 lost by one vote (472 to 473). A recount by hand gave the same counts.
- The county's report of November 2023 also holds the returns of Cowley, Harvey, Kingman, Reno and Sumner counties. Of the school districts kept here they
  name two: Renwick, and Valley Center with 4 registered voters in Harvey County.

**Defeats.** Each page lists every contest of the day, and 21 of the 54 taxes and bonds lost, so defeats are not missing.

**What is missing.** School districts that reach into other counties (Clearwater, Mulvane, Cheney, Andover and others) and the cities of Mulvane and
Sedgwick. The county's list shows no special elections before 2007. If there were any, they are missing. Two close votes are left out because their words
are unknown: Derby's aquatic park in November 2002 (3,142 to 3,078) and Payne in November 2012 (251 to 249). Later reports say that Derby's was a sales
tax of half a cent. They were written because the park was built, so the vote stays out.

**What to watch.**
- For 3 taxes it is not known whether the tax was new or a renewal (Goddard 2014 and two school budget votes in Haysville).
- 4 sales taxes are renewals. Haysville's own page says that its 1% ran from July 2014 to June 2024, so its votes of 2023 and 2024 were about going on with
  it. The city of Derby [says](https://www.derbyks.gov/611/History) that its half cent ran out in 2009, 2014 and 2024, so its votes of 2007 and 2013 are renewals. Its vote of 2023 counts as new,
  for it asked for twice the rate.
- The other sales taxes count as new. The county's pages show no earlier one that passed in the same city, and the state's list of tax rates shows none
  today or one that began after the vote. Valley Center has had 1% since 2021. Its notice of 2026 asks for 1% and names no tax that ends.
- The arena tax of November 2004 needed one more step after the vote: the legislature declared the result valid (K.S.A. 12-187).
- The museum tax of 2001 is very small, at most one mill, and the county's title for it is cut off ("OPERATION OF A HISTORICAL M").
- The state's list gives one sum, $108.2 million, for Maize's two bonds of August 2019. How it was split is not known, so no amount is given.
- Renwick's bond of April 2019 is the sum of two counties (907 to 416 in Sedgwick County, 15 to 49 in Reno County).

**Terms.** Public election records. The county's robots file asks for a pause of two seconds. Its disclaimer sets no limits on copying results.
