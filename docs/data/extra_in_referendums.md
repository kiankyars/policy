# Indiana: local referendums, 2009 to May 2026

**What.** Votes on school building projects and school tax levies, and some questions of towns, libraries and counties. The yes and no votes come from the files of the Indiana Election Division.

**Where.** `src/closecalls/extra/in_referendums.py`. `in_referendums_votes.csv` beside it lists all 324 entries for local questions in these files: whose vote it is, in which counties it was counted, and why an entry is left out. `in_referendums_files.csv` lists the 19 files with their addresses. The list is saved in `data/interim/extra/` and is not passed on (see Terms).

**Files.** For 2009 to 2017 the state's yearly summary, a PDF. From 2018 on the state's yearly export, a CSV. Five votes of 2018 come from the summary: Hamilton Community Schools, because the export has only one of its two counties; Goshen (two votes), because the export has the two questions the other way round; Cannelton and Hancock County, because the export has only part of the question.

**Threshold.** More than half of the votes, for every kind of question and every year. A tie fails. Levies: Indiana Code 20-46-1-17 and 20-46-9. Bonds and leases: 6-1.1-20-3.6(g). The law was read in the state's edition of 2024.

**Result.** 301 votes, 296 kept. 273 are taxes and bonds (92 bonds, 180 levies, one income tax). 269 are linked to a government. The other four belong to special districts (three) or to a name that fits two governments (Hobart 2025). 53 of the taxes and bonds are within five points of the line, 20 within two points. 34% of the taxes and bonds lost.

**Checks.**
- 40 rows, 22 of them within five points, were read again in the original in a second way. All 40 were right in place, day, votes, kind and new or renewal. Errors found before that and corrected: one bond read as a renewal, one county bond read as a levy, one hospital bond read as a school vote.
- A second reader later read all 301 votes again. One amount was wrong and is corrected: 41 million dollars for Anderson in May 2018, where the state's export prints "$41,000,00". One vote had been refused wrongly and is in the list now: West Clark in November 2017 (lost with 30% yes). That district has closed, and our program did not know which counties it lay in. The question itself names Clark County only.
- Indiana University's list of school referendums (percentages, 2008 to 2019) has 179 of the same votes. No result differs. 88% of the shares agree within 0.6 points; most of its shares have no decimals.
- The Department of Local Government Finance lists school votes with the result. 202 of the same votes were found there. All 202 results agree.
- Where a school corporation lies in more than one county, the export adds the counties up. This was tested on ten votes of seven corporations with the export for single counties.
- Defeats are not missing. The state lists every question asked, and the two other lists show no defeat that is absent for a reason linked to the result (see below).

**What is missing.** 18 school votes that the university's list or the finance department's list has are not in the state's files: five of November 2008, one of May 2010, ten of November 2010, one of November 2012, and one of the Randolph Central corporation in November 2011, where the state prints 391 votes in all, too few to be true. Six of the 18 passed. Also missing are a library vote of November 2016, which passed, and the votes of November 2025. The university has only rounded percentages for them, so they were not added. 23 entries of the files are left out by hand. Ten are mergers that each of two governments had to approve. Five are the export's versions of the 2018 votes taken from the summary. The other eight: a new transit district decided county by county; Bristol and Crothersville, for which the summary prints the same votes; the Randolph Central vote named above; a transfer from one township to another (Griffith); Atlanta, where one file prints 170 yes and the other 70; the 2019 vote of Hamilton Community Schools, where only one of two counties is in the file; and a question on Knightstown's park services that only the voters outside the town were asked. Five votes are refused because the file has only some of the counties. The votes of November 2026 are left out: they stand on a site of the state that we did not ask again.

**What to watch.**
- Since 2021 the ballot asks "increase property taxes paid to the school corporation" for building projects too. They are bonds here, because the question goes on to say that bonds or a lease will pay for the project.
- New or renewal: "continue to impose" and "replacing the existing referendum levy" are renewals. Where the ballot does not say, a levy is "unknown" if the same voters had approved one in the nine years before. There are 23 such votes. Building projects are new.
- The state's summaries have misprints. Seven printed totals do not fit the votes above them. For Barr-Reeve (May 2013) the state's counts give 93% yes and the university has 82.5%, which would fit if a digit of the no votes had been lost. For Knox (May 2013) the state has 45.2% and the university 41.3%. The results are the same.
- Elkhart, May 2014: the summary prints the bond question twice, with two different counts. The university's shares show which count belongs to the operating levy.
- Tri-County, May 2017: the export has more yes votes in two of the three counties alone than the summary has in all. Both give about 91%.
- The export gives 5 May 2025, a Monday. The elections were held on Tuesday, 6 May.

**Terms.** The terms of IN.gov forbid "excessive use of scripts" and allow the content for personal use, except as the state's law on public records allows more. They were read only after about 240 files had been downloaded. Since then nothing more was asked of the state's sites, and the list is kept private.
