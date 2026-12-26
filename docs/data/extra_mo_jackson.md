# Jackson County, Missouri (Kansas City and its suburbs): local questions of 2009 to 2026

**What.** Local yes or no questions: school, city and fire district bonds, sales taxes, use taxes, property tax increases, city and county charters.

**Where.** Two election boards count this county. The Jackson County board (https://jcebmo.org) publishes a summary for each election, legal notices
and, for August 2018 to August 2020, only its results pages. The Kansas City board (https://www.kceb.org) counts the part of the county inside Kansas
City and publishes summaries and sample ballots. For the county and for school districts that reach into Kansas City, both counts are added.
mo_jackson_votes.csv has one line for each question, with both counts.
Read by `src/closecalls/extra/mo_jackson.py`. The list is `data/extra/votes/mo_jackson.csv.gz`.

**Threshold.** More than half for taxes, levies, revenue bonds and charters. General obligation bonds need four sevenths (57.14%) at the April
election and at the August and November elections of even years, and two thirds on all other days, with one exception below (Missouri Constitution, Article VI, section 26,
https://www.sos.mo.gov/CMSImages/Publications/CurrentMissouriConstitution.pdf). The election of 2 June 2020 was the April election, put off because of
the epidemic. School levies above $6 per $100 need two thirds; the highest one asked for here is $5.76. The boards print no "passed" or "failed", only
a mark at the larger count, so the result is computed. Outside reports fit the bond rule: the Grain Valley schools lost with 65.1% yes in February
2012 and won with 69.1% in April 2012, and a street bond of Raytown lost with 56.7% in November 2022.

**Result.** 168 votes, none refused, 3 November 2009 to 7 April 2026. 118 are taxes or bonds: 49 bonds, 45 sales and use taxes, 21 property taxes, 3
other taxes. 99 of them belong to the county, cities and school districts, and all 99 are linked to a government id. The other 19 belong to fire,
water and library districts, which have no id. 18 of the 99 came within five points of the line (9 within two); with the right line for one bond of 2009 it is 17 (8), see "One needed share is wrong". 21.2% of the taxes and bonds lost, and
27.4% of all. New 91, renewal 16, not known 11.

**What was left out.** 222 of the 390 local questions in the two boards' files:
- 109 because no notice or sample ballot with the words was found, mostly before 2016 and for August 2018 to August 2019, April 2023 and April 2024.
- 79 because the governments reach into other counties (Lee's Summit, Oak Grove, the Lone Jack C-6 schools and others).
- 18 with fewer than 20 votes.
- 8 in which two fire districts voted on a merger.
- 8 for which the count of the Kansas City board was not found. Its page links the results since November 2024 on two file services, and these were
  not fetched. For April 2015 it links the wrong file.

Two votes on the recall of an officer (September 2025 and September 2026) are not counted here.

**Checks.**
- Every count from a summary fits the share that the summary prints.
- 74 of the 76 votes since November 2020 have the same counts on the board's results page. Two differ by one vote (Fort Osage schools, April 2021).
  The summary was kept.
- 33 votes are taken from the results pages, because the board has no summary of those days. They were read a second time in another way: all the same.
  For 11 of them the statement of votes counts one or two provisional ballots more. No result hangs on them.
- All 41 counts of the Kansas City board were found again in its files with the same share.
- The Internet Archive's older copies of the official summaries of six elections of 2011 to 2015 give the same counts.
- Whole votes: the Kansas City board's ballots name the school districts of Center, Grandview, Hickman Mills, Independence, Raytown, Lee's Summit and
  Kansas City. They never name the schools of Blue Springs, Fort Osage or Grain Valley, so those votes need no second part.
- A second reading on 26 December 2026 went through all 91 taxes and bonds of the county, cities and school districts that were in the list then, and
  through 15 other votes drawn at random. Counts, days, places, kinds, lines and results were right in all of them. Five labels were wrong and are
  corrected: the rate of the county's tax for children of November 2022 (1/4 percent, not 1/8) and the purpose of four votes in Grandview.
- The same reading set every local yes or no contest of the boards' files beside the list. 29 had no line. 11 are now in the list: ten changes of the
  charter of Blue Springs (April 2019) and Independence's proposition P (August 2019). A filter had taken their names for state questions. The other
  18, 16 of them from 2008, are left out for the reasons above.
- For 15 of the 118 taxes and bonds the words of the ballot are not in the files (see "What to watch").
- The study's list of park votes has no vote in common with this list.

**Second record.** Missouri's State Auditor keeps a [register](https://auditor.mo.gov/Bonds/Index) of the general obligation bonds that local governments have issued since 1999. It has no bonds that are paid from revenue, and no defeats. The page of a bond
names the day of the election and the votes, unless the bond only replaces an older one. We read the pages of 270 bonds, and 183 of them name a vote. They are the bonds that a government in our three Missouri lists registered within three years after one of its
bond votes, won or lost, and nine more that we looked up for single votes (`src/closecalls/extra/mo_auditor_bonds.py`). The [pairs](../../data/extra/second_source/mo_lists_vs_auditor.csv) and a [note](../../data/extra/second_source/mo_lists_vs_auditor_traced.csv)
on who was right where the counts differ are in the repository. In this list 37 bonds that needed more than half passed. The register has 33 of them, 29 with the very same
counts. In two more it has the count of one of the two boards only, and ours has both (Independence schools 2009, Hickman Mills schools 2016). Grandview's of April 2013 differs by one and two votes, and that of the Grain Valley schools of February 2011 by twelve and six (610
to 240 here). In these two we cannot tell who is right. The winner is the same either way, but by the register the Grain Valley vote lies 4.99 points above the line and by our list 5.10. The four without a page are two of the city of Grain Valley of April 2011 and two of 2025 and 2026. 10 lost, and the register has none of them. The closest one of all, Raytown's $7,200,000 for storm sewers of November 2022 (4,965 to
3,712, 0.08 points above the line), is there with the same counts. It was issued 40 months after the vote. We looked for it
because the vote was so close, so it is not among the pairs.

The register also names four bond questions that we leave out because their words were not found: three of the Grain Valley schools (February 2014, 445 to 121; April 2019, 878 to 272; April 2023, 1,609 to 663) and one of the Lone Jack fire district (April 2024, 1,147 to 510).
They stay out: filling gaps from a list of bonds that passed would add wins and no defeats.

**One needed share is wrong.** We take two thirds for bonds voted on 3 November 2009. But for 2009 a law made that day a general election day for school bonds, so four sevenths was enough ([section 115.121](https://house.mo.gov/billtracking/bills111/biltxt/intro/HB0694I.htm), as a bill of 2011
quotes it). The schools of Independence had [told their voters](https://www.slideserve.com/judah/presented-august-6-2009-powerpoint-ppt-presentation) so (as quoted by a web search). Their bonds (7,773 to 3,559, 68.6%) passed by 11.5 points and not by 1.9, so they are no close vote.
Those of the Center schools (77.1%) passed by 20 points and not by 10. The list was not changed after the results were known. The report shows the main number with and without the vote of Independence ([With and without the errors](../extra_sources.md)).

**Defeats.** The summaries list every contest of the day, and 25 of the 118 taxes and bonds lost. Of the 109 questions without words, 21 had fewer yes
than no votes (19%); of the 168 in the list, 39 had (23%), and one was a tie. So the missing words do not hide defeats.

**What is missing.** 21 questions of cities and school districts are within five points of half or of the bond line, but their words were not found.
The larger ones: the Raytown schools in April 2008 (3,957 to 3,053), Raytown in April 2009 (1,505 to 1,142) and April 2014 (question 3, 1,168 to 754),
Blue Springs in November 2013 (3,379 to 4,089), the Independence schools in August 2023 (3,480 to 1,480) and the Grain Valley schools in April 2024
(3,034 to 2,120). That last one was most likely a tax and not close: no bond in the auditor's register rests on it. The county's property tax for services to older people of November 2024 had 53.2% yes in the part of the Jackson County board; the
part of Kansas City is not known. Kansas City's own questions are not here, because the city lies in four counties: Clay County's pages turn programs
away, and Platte County's gave no answer.

**What to watch.**
- Two counts were printed on election night: the Grandview C-4 bond of April 2013 (marked "unofficial", 70.5% yes) and Greenwood's property tax of
  August 2015 (no mark, 88.8% yes). Both are far from the line.
- Raytown's two bonds of November 2022 were very close: one was 42 votes short, one had 6 votes more than needed. A local blog speaks of recounts. The
  counts here are those of the board's official print of 21 November 2022 and of its final results page.
- Buckner's sales tax of November 2019 ended in a tie (145 to 145), so it did not pass.
- For 11 taxes the words do not say whether the tax was new. Two of them are close: Independence, November 2015, 1/8 percent each for public safety
  buildings (49.6% yes) and for the fire department (53.5% yes).
- 21 votes were labelled from a web search and not from the ballot: ten charter changes (Blue Springs 2014, Independence 2024), three renewals of
  sales taxes (Raytown 2014, Grandview 2017), Buckner's sales tax of November 2020, three bonds of the Grain Valley schools (2012 and 2013), two bonds
  of Raytown (November 2022) and two sales taxes of Independence for the police (April 2016 and August 2024). The last searches were for the words of
  close votes, as long as searches were left. What they showed of other votes was used too. Who won played no part.
- Buckner voted three times on the same tax. It counts as new because the news called it an increase.
- Independence's proposition P of August 2019 is known from the board's notice of November 2021, which describes the tax that it brought.
- The bonds of the Center and Independence schools and the county tax of November 2009 are known only by their names in the Kansas City board's
  summary.
- One bond of Grain Valley (April 2011, $4,700,000) replaces older sewer bonds and counts as a renewal.
- Independence's bond votes of April 2025 needed 57.14%: 47.1% (lost), 60.6% (passed) and 55.4% (lost).

**Terms.** Public election records. Neither board's site has terms of use. Their robots files ask for no more than a pause of two seconds.
