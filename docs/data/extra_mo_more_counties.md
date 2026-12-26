# Jefferson and Cass counties, Missouri: local questions of 1997 to 2023

**What.** Local yes or no questions about money: bonds of schools, cities and fire districts, sales and use taxes, property taxes, city licence taxes.

**Where.** Two county clerks publish the results as PDF files.
- Jefferson County, south of St. Louis (https://www.jeffcomo.org/389/Election-Results): one summary for each election. Most summaries print the words
  of every question. Used: February 1997 to November 2023.
- Cass County, south of Kansas City (https://www.casscounty.com/2228/Past-Election-Results): the summaries print counts, shares and short names. The
  words come from the county's sample ballots, which start in November 2018. Used: November 2018 to November 2023.
Read by `src/closecalls/extra/mo_more_counties.py`. The list is `data/extra/votes/mo_more_counties.csv.gz`.

Many of the files are pictures, so the counts were typed in by hand. mo_more_counties_votes.csv has one line for each question,
mo_more_counties_files.csv one line for each election.

**Threshold.** More than half for taxes and levies, and for the revenue bonds of cities and water districts. General obligation bonds need four
sevenths (57.14%) at the April election and at the August and November elections of even years, and two thirds on all other days, with two exceptions (see "Second record"; Missouri
Constitution, Article VI, section 26, https://www.sos.mo.gov/CMSImages/Publications/CurrentMissouriConstitution.pdf). The election of 2 June 2020 was
the April election, put off because of the epidemic. Revenue bonds of a sewer district need four sevenths (section 250.070 of the state's laws). A
water district's bonds that are paid from the water bills alone need more than half (section 247.130,
https://revisor.mo.gov/main/OneSection.aspx?section=247.130). School levies above $6 per $100 need two thirds; none here is that high. For about 160
questions Jefferson's summary prints the majority needed. Where it differs from the law, the law is used if the result is the same either way. If not,
the question is left out. The result is computed. The summaries of April 2011 and April 2015 also print "passed" or "failed" for 14 local questions,
and all 14 agree.

**Result.** 405 votes kept, 351 in Jefferson and 54 in Cass, 4 February 1997 to 7 November 2023. 380 are taxes or bonds: 148 property taxes, 112
bonds, 94 sales and use taxes, 18 other taxes, 8 levy limits. 229 of them belong to counties, cities and school districts (186 in Jefferson, 43 in
Cass), and all 229 are linked to a government id (42 governments). The rest belong to fire, ambulance, water, sewer, library, health and college
districts, which have no id. 51 of the 229 came within five points of the line (21 within two), all but three of them in Jefferson. 43.4% of all taxes
and bonds lost, and 36.7% of the 229. Of the 229, 213 are new, 15 are renewals and 1 is not known.

**What was left out.**
- 33 votes of governments that reach into other counties, refused when the list was saved: the De Soto 73 schools (16), the Sunrise R-IX schools (8),
  the Sherwood Cass schools (4), the Archie schools (2), the city of Drexel (2) and its schools (1).
- About 80 more questions of such governments, not typed: about 48 in Jefferson (Rockwood and Meramec Valley schools, Eureka, Pacific and others) and
  about 32 in Cass (Kansas City, Lee's Summit, Holden, Kingsville, Lone Jack, Greenwood, the fire districts of Pleasant Hill and Drexel). Pleasant
  Hill's two may be whole votes after all: Jackson County's own reports of those days do not name the district (April 2019, 237 to 534; April 2021, 622
  to 549).
- 19 questions of which only a name was found: 18 in Jefferson (see "Defeats") and Garden City in November 2020 (726 to 110).
- 3 bonds or taxes with a doubtful majority on which the result hangs: the De Soto 73 schools in August 2003 (1,795 to 913) and the Hillsboro schools
  in November 2009 (974 to 699), which needed four sevenths, as we found later (see "Second record"), and Festus's hotel tax of November 2002 (1,751 to
  1,167), where the summary prints two thirds.
- 2 votes about a part of Jefferson County (April 2018 and April 2022).
- 1 vote in which a yes lowered the tax (Olympian Village, April 2006).
- 2 votes with fewer than 20 ballots (Kimmswick 2016, Lake Annette 2022).
- About 65 questions that are not about money: annexations, skipped elections, city charters, the sale of water or sewer works, the move of land
  between school districts, recalls, the founding or joining of fire districts, joining the college district of Kansas City.

**Checks.**
- All 431 lines that were first typed in were read again by a second reader, on their own, and then compared by a program. Every count was the same. The
  votes within one point of the line were read a third time.
- The second reading changed four things. Two bonds of April 2023 had been missed, of the Northwest and the Grandview schools; both passed. One bond had
  the wrong majority: water district 1 in June 1999 (250 to 215) needed half, not two thirds, so it passed. One ambulance district stood under two
  names. One title said that the debt levy stays the same, but it was to fall (Harrisonville schools, June 2020).
- The state auditor's register of bonds has the same counts wherever it has the vote (see "Second record").
- Cass: every pair of counts gives the printed share of yes votes, to a hundredth of a point. The module checks this each time it runs.
- Cass: each question on the sample ballots was set beside the list. This turned up one vote that had been missed, the park bonds of Peculiar
  (November 2020, 1,322 to 1,373), which lost.
- No question stands in the list twice.
- One vote is also in the study's list of park votes: Arnold's sales tax for parks of 5 August 1997. Both have 1,295 to 1,153. It must be counted
  once.

**Defeats.** The summaries list every contest of the day, whoever won, and 165 of the 380 taxes and bonds lost. 17 bonds with more than half of the
votes are marked as lost because they needed more. The gap is in the days for which Jefferson's summary prints only names: August and November 2018,
June and November 2020 and April 2021, 28 questions, and one more of August 2012. For 11 of these 29 the words were found elsewhere, and all 11 are in:
- Ten use taxes of 7 August 2018. Nine lost (the county and eight cities), one won (Kimmswick). A letter of the city of Festus prints the ballot
  (https://www.festusmo.gov/Archive.aspx?ADID=205). A newspaper and a trade site speak of the votes on internet sales in all ten places
  (https://www.myleaderpaper.com/news/jefferson-county-voters-no-to-prop-a-no-to-internet-use-taxes/article_65a8b190-9abc-11e8-86ea-779085605686.html,
  https://www.salestaxinstitute.com/resources/missouri-localities-vote-down-use-tax-on-remote-sales). Of these two only the extract in a web search was
  read.
- The bonds of the Dunklin schools of the same day, which won. The newspaper wrote about them before the vote
  (https://www.myleaderpaper.com/news/dunklin-r-5-asks-voters-to-approve-6-million-bond-issue/article_9c3b94da-96a6-11e8-9a1f-17e61675d672.html, read as
  an extract too), and the state auditor has the same counts.

The other 18 are left out, whoever won. 7 of them had fewer yes than no votes (39%). In the Jefferson list it is 139 of 351 (40%). So the missing words no
longer hide more defeats than wins.

**Second record.** Missouri's State Auditor keeps a [register](https://auditor.mo.gov/Bonds/Index) of the general obligation bonds that local governments have issued since 1999. It has no bonds that are paid from revenue, and no defeats. The page of a bond
names the day of the election and the votes, unless the bond only replaces an older one. We read the pages of 270 bonds, and 183 of them name a vote. They are the bonds that a government in our three Missouri lists registered within three years after one of its
bond votes, won or lost, and nine more that we looked up for single votes (`src/closecalls/extra/mo_auditor_bonds.py`). The [pairs](../../data/extra/second_source/mo_lists_vs_auditor.csv) and a [note](../../data/extra/second_source/mo_lists_vs_auditor_traced.csv)
on who was right where the counts differ are in the repository. In this list 64 bonds that needed more than half passed. The register has 57 of them,
all with the very same counts. Of the other seven, four are bonds of sewer districts, paid from fees, and three were voted before the register begins. 26 lost, and the register has none of them.

The register also shows two mistakes of ours. We left out the bonds of the Hillsboro schools of November 2009 and of the De Soto 73 schools of August 2003, because the majority they needed was in doubt. Both were issued, after 58.2% and 66.3% yes. The law explains it: for
2009 it made November a general election day for school bonds, and for 2003 August a primary election day for repairs after the storms of that spring. So four sevenths was enough ([section 115.121](https://house.mo.gov/billtracking/bills111/biltxt/intro/HB0694I.htm), as a bill of 2011 quotes it). Both votes stay
out, because no list was changed after the results were known.

It names the Fox schools' question of August 2012 (6,240 to 2,997) and that of the Rock Township ambulance district of November 2018 (22,896 to 12,509) as bonds too. Our list has only their names. They stay out as well: filling gaps from a list of bonds that passed
would add wins and no defeats.

For four bond votes of the De Soto 73 schools the register has the count of Jefferson County alone. So the 16 votes of these schools that we refused, because a few of their voters live across the county line, are probably whole. Five of them lie within five points of the line.
They stay out as well, for the same reason: the results were known by then.

**What is missing.**
- The 18 questions above. One would have been close as a bond: that of the Grandview schools in August 2018 (793 to 588, 57.4%). Most likely it was a tax, because no bond in the auditor's register rests on it. The Hillsboro fire
  district lost twice by a little (June 2020, 324 to 347; April 2021, 445 to 516).
- Cass County from November 2012 to August 2018: 12 reports with names only, and no sample ballots.
- One page of Jefferson's summary of November 1998, and the special election of June 2005 (the link leads to the results of April 2005).
- Both counties after 2023: open, but too late to be followed for three years.

**What to watch.**
- Very close votes of cities and schools: Herculaneum's sales tax for roads (August 2010, 248 to 247), two sales taxes of Byrnes Mill (April 2017, 276
  to 276 and 276 to 279; a tie does not pass), the Grandview school bonds (April 2012, 236 to 175; April 2019, 263 to 190), the Dunklin school bonds
  (August 2018, 1,392 to 1,014), the Hillsboro school bonds (August 2022, 2,756 to 2,108).
- Water district 1, June 1999: the summary prints no majority. It calls the bonds "special obligation bonds", the word of the law that asks for more than
  half. For the bonds of water districts 12 and 13 the summaries ask for more than half too.
- The college district has about 0.2% of its people in St. Francois County, whose votes are not in these counts. In November 2002 they were 15 to 39. No
  result hangs on them. No map here shows the fire, ambulance, water and sewer districts, so nobody tested whether some have a few voters in another
  county. The reports of St. Francois County name none of them.
- Festus's revenue bonds for water and sewers (November 2002, 1,459 to 1,472). The summary prints four sevenths for Festus and "simple majority" for
  the same kind of bonds of Crystal City on the same day. The law asks for more than half. The bonds lost either way, but they are a close vote only
  under the law.
- The county sales tax for children's services of November 2004 (45,969 to 30,191): the number 30,191 also stands beside a judge just above, so it may
  be a misprint of the file. The vote is far from the line.
- Jefferson R-VII, November 2013 (573 to 359): the summary prints only "2/3 majority". It is taken as a bond of unknown amount.
- The results of April 2005 carry the heading "April 4th 2005". The day was 5 April.
- A levy that goes up while the debt levy goes down by as much is marked as a renewal. The list has nine, five of them of schools: Festus (2015 and
  2017), Belton (2021), Hillsboro (2022) and Raymore-Peculiar (2023).
- 20 questions of the county, of cities and of fire and ambulance districts ask whether the sales tax stays on cars and boats bought elsewhere. They
  count as "other", not as taxes, as in mo_jackson.

**Terms.** Public election records. Both sites say "All rights reserved" at the foot of the page and nothing about programs. The robots file of Cass
County asks for a pause of ten seconds, and it was kept.
