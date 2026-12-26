# Christian, Cole and St. Francois counties, Missouri, and Douglas County, Kansas: taxes and bonds from reports with short names

**What.** Local yes or no votes on taxes and bonds. The three Missouri counties print only a short name for each question, such as "OZARK R6 BOND
QUESTION" or "PROPOSITION A". That is why nobody had used them.

**Where.**
- Christian County, south of Springfield: https://www.christiancountymo.gov/offices/county-clerk/election-information/. 50 files, April 2007 to
  November 2026.
- Cole County, with the state's capital Jefferson City: https://www.colecounty.org/443/Election-Results and
  https://www.colecounty.org/750/Archived-Election-Results. 53 files, February 2008 to November 2026.
- St. Francois County, south of St. Louis: https://www.sfcgov.org/county-elections/election-results/. 77 files, August 2000 to November 2026.
- Douglas County, Kansas, with the city of Lawrence: https://www.dgcoks.gov/county-clerk/voting-and-elections/results-and-archive leads to eleven
  elections of 2021 to 2024 at https://www.livevoterturnout.com.
Read by `src/closecalls/extra/last_short_names.py`. The list is `data/extra/votes_last/last_short_names.csv.gz`. Most reports are pictures or badly
read pictures, so the counts were typed in by hand. Beside the module, last_short_names_files.csv has one line for each of the 54 reports from which a question was typed,
last_short_names_votes.csv one line for each question, and last_short_names_words.csv the pages from which words were taken.

**Which votes are in.** A question is in the list, whoever won, if one of two things tells what it was:
- Its own name says bond, levy or tax. That holds for 26 of the 69 votes in the list. What the name does not say is marked "unknown".
- An older page has the words: a local newspaper, a local station, the city itself or a sample ballot. That holds for 43 votes. Every one of these pages
  is from before the count. No page about a result was used for a label.

**Threshold.** Taxes: more than half. General bonds in Missouri: four sevenths (57.14%) at the April election and at the August and November elections
of even years, two thirds on other days (Missouri Constitution, Article VI, section 26). The election of 2 June 2020 was the April election, put off
because of the epidemic. Bonds paid from the sewer bills need more than half. Tax levies of fire, road and library districts and of schools: more than half.
Kansas: more than half. The result is computed. Only one report prints the majority itself, that of a recount in Nixa (May 2014, a vote that is not in the
list), and it agrees.

**Result.** 69 votes kept, 64 in Missouri (Christian 33, Cole 20, St. Francois 11) and 5 in Kansas, 7 November 2000 to 3 November 2026. All are taxes or
bonds: 38 sales and use taxes, 16 property taxes, 11 bonds, 4 other taxes. 54 of them belong to counties, cities and school districts, and all 54 are
linked to a government id (21 governments). The other 15 belong to fire, road and library districts, which have no id. Of the 54, 26 are new, 19 unknown
and 9 renewals. Of the 45 that are new or unknown, 11 came within five points of the line and 3 within two. 39 of the 45 were held before 2024, and so
were all 11 close ones.

**Defeats.** 21 of the 69 lost (30%), and 13 of the 45. The reports list every question of the day, whoever won. One bond with more than half of the
votes is marked as lost because it needed four sevenths: that of the Chadwick schools.

**What was left out.**
- 230 questions whose name says nothing and for which no older page was found: 86 in Christian, 67 in Cole, 77 in St. Francois. We have the counts of 202
  of them. 49 of these (24%) had no more yes than no votes. In the list 30% lost. So the missing words do not hide more defeats than wins. All 230
  stand in the work notes of the two readers, which are not kept here.
- One of the 230 was very close: Nixa's question of 8 April 2014, 1,740 to 1,316 after a recount (56.94%). The report on the recount calls it a bond, which
  needed 57.14%. A radio page of 8 May 2014 calls it a sales tax. Both are younger than the count, so the vote is out.
- 15 votes of governments that reach into another county, refused when the list was saved: the Clever schools (5), the Nixa schools (3), the Cole County
  R-V schools (2), the village of Saddlebrooke (2), the Billings schools (1), the Bismarck schools (1) and the Spokane schools (1).
- About 95 more questions of which these reports have only a part, not typed: about 50 in Christian (Republic, a college district and others), about 15 in
  Cole (the Jefferson City schools, the library levy of August 2012 and others), about 25 in St. Francois (a college district, the De Soto schools and
  others) and 1 in Kansas (USD 343, November 2023).
- 5 taxes whose name does not tell which majority was needed. Four got more than half but less than two thirds, so the result hangs on it: Sparta's city tax
  (August 2007, 93 to 70), the tax levy of St. Francois County (August 2004, 6,876 to 5,266), Desloge's city tax (the same day, 603 to 544) and
  Farmington's tax levy (August 2009, 223 to 186). One was a tie: Highlandville's city tax (April 2010, 89 to 89). It lost in any case, but whether it
  was close hangs on the majority.
- 2 questions of the Ozark schools of April 2022 (2,165 to 1,213 and 1,900 to 1,485). An older page says that one was a bond of $19 million, but not which.
- 2 questions of Highlandville of August 2017 (29 to 41 and 26 to 44). An older page says that one was a use tax and one was about the tax on cars bought
  elsewhere, but not which.
- 3 votes in which a yes would have ended or lowered a tax: Nixa's tax on cars bought elsewhere (April 2017, 187 to 586), Christian County's tax on the same
  (August 2017, 2,200 to 3,817) and Christian County's limit on property taxes (April 2026, 4,868 to 5,288).
- 15 questions that are not about money, by their name or an older page: city charters (7), recalls (2), a smoking ban, rubbish collection, a building
  code, liquor, the term of a mayor and the form of government of Lawrence.
- 2 questions of Douglas County whose words nobody looked up: the county's question 1 (November 2022) and one of Kanwaka Township (November 2021).
- 0 repeats. No other list has a vote of these places.

**Checks.**
- Two readers, one after the other, read every vote in the original: in the picture of the page or, for Kansas and for one plain text file, in the page.
  All counts of the first reader were right.
- The second reader changed two votes. Nixa's question of April 2014 is out, because its words came from a page younger than the count. Lawrence's question
  2 of November 2024 is a renewal now, because the ballot says that it replaces a tax.
- The second reader also went through the reports for names that the first had missed. There were seven, all in Christian County, of April 2008, 2009 and
  2010. Three are in the list now: the levy of the Ozark schools (772 to 534), the county's sales tax for the emergency number 911 (4,993 to 2,680) and
  the levy of the Billings road district (278 to 303). Three are among the refused ones, and one is Highlandville's tie.
- Where the report prints a share for the whole count, the two counts give it to a hundredth of a point. The module checks this for 62 votes each time.
- April 2007 has no total for the county. The counts were added up over the polling places. Their registered voters add up to the printed number.
- The parts add up to the total for the use tax of St. Francois County (April 2022), both Kansas school bonds and Lawrence's sales tax.
- The five Cole County votes of 2010 to 2012 agree with a second file of the county, which lists every polling place.
- The five votes within two points of the line were read a third time.
- The state auditor's register of bonds (https://auditor.mo.gov/Bonds/Index) prints the vote behind each general bond. It has the very same counts for five of
  the six in Missouri that passed: Leadwood 2006 (bond 5376), the Ozark schools 2007 and 2020 (5365 and 7727), the Blair Oaks schools 2024 (8346) and the
  Ozark fire district 2021 (7925), which won by a tenth of a point. The sixth, Jefferson City's sewer bonds of 2010, is not in it.

**What is missing.** The words of the 230 questions. The three counties' sites list no old sample ballots. Some ballots of 2022 to 2026 still lie on Christian
County's site and turn up in a web search. St. Francois County has no open newspaper that goes back far enough. Douglas County's results of 2002 to 2020
are listed at https://apps.dgcoks.gov/WebArchives/elections/results, but none of the links works.

**What to watch.**
- Very close votes of cities and schools: the Chadwick school bonds (November 2008, 420 to 317, 56.99% where 57.14% was needed), Nixa's use tax
  (April 2018, 686 to 666) and Baldwin City's sales tax (November 2022, 902 to 839). Also two votes of the Ozark fire district: the bonds (April 2021,
  1,110 to 829, 57.25%) and the levy (April 2013, 1,246 to 1,158).
- Chadwick's report has 420 to 316 in print and one more no typed beside it. The bonds lost either way.
- Four Cole County counts are headed "unofficial" and were printed on election night or the morning after: November 2010, February and August 2011 and
  February 2012. The county shows no later count. The source line of each says so. None is within five points of the line.
- Bonne Terre's tax levy (April 2019, 355 to 155, 69.6%) counts as a tax that needs half. If it needed two thirds, it would have been close.
- Jefferson City's sewer bonds of 2010 (78.7%) count as general bonds. The older page does not say, and the state's
  register of general bonds does not have them. Paid from the sewer bills they would have needed only half. Those of 2022 were.
- Lawrence's question 2 (November 2024) put a sales tax of 0.1 percent in place of one of 0.05 percent. It counts as a renewal, because the ballot says that
  the old tax ends and the new one replaces it. Jefferson City's of November 2026 raised a tax from 1/4 to 1/2 percent. That counts as new.
- For Jefferson City's tax of August 2011 only the headline of the older page is left ("Jefferson City Works to Renew Sales Tax").
- Clever's tax question of April 2007 has the choices "for maintaining" and "no". It may be a tax for upkeep or a tax that goes on.
- The dates here are those printed in the reports. Two file names are wrong: "November 2003" of Christian County is 3 November 2009, and "August 4 2004"
  of St. Francois County is 3 August 2004.
- The two Kansas school districts reach into other counties. The page counts those places too ("Franklin 348", "Johnson 491", "Leavenworth 491").

**Terms.** Public election records. No site here forbids programs. Cole County's robots file asks for a pause of ten seconds, and it was kept. The older
pages are articles and stay out of the repository: the table has only their links.
