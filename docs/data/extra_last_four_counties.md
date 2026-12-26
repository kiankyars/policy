# Four counties in Kansas, Illinois, Missouri and New Jersey: local questions, 1970 to 2026

**What.** Local questions with yes and no votes from four counties: Riley in Kansas (Manhattan), Adams in Illinois (Quincy), Callaway in Missouri (Fulton) and Gloucester in New Jersey. Most are school bonds and school taxes, road taxes of townships, and sales taxes. The list is one of the "last votes".

**Where.** `src/closecalls/extra/last_four_counties.py`. `last_four_counties_votes.csv` beside it has one line for each of the 456 questions that were found: the votes, the label, the file, the page, and the reason if the question is left out. `last_four_counties_files.csv` has the addresses of the 215 files. The list is `data/extra/votes_last/last_four_counties.csv.gz`.

**Files.**
- Riley: one document of the county clerk with the words and the votes of the questions since 1966. Two votes of Manhattan are not in it (November 2007 and November 2026). They come from the reports of the county's canvassers.
- Adams: 47 reports of 2003 to 2026 and a scanned book for 1970 to 2003. A second book ends in 1969. The study starts in 1970, so nobody read it.
- Callaway: the clerk's summaries of 2008 to 2026. Most of them are pictures.
- Gloucester: the clerk's sheets with the printed questions, her result files, and the county's database of old elections.

**Labels.** Riley and Gloucester print the words of the question. Adams prints a heading. For 11 of its rows the heading does not say what was asked. There the kind comes from the state board of education's list of school votes (5), from the Quincy Herald-Whig of the days before the vote (4) and from the school boards' association before the vote (2). Callaway prints names only. The words come from KOMU television (16) and KBIA radio (2) before the votes and from the clerk's sample ballots of April 2026 (3). In 4 rows the clerk's own heading says what was asked. The titles name these sources. A question whose words were not found is left out, whoever won.

**Threshold.** More yes than no, except for bonds in Missouri. Those need four sevenths in April and at the August and November elections of even years, and two thirds on other days (Constitution, Article VI, section 26; the rule is in `mo_more_counties.py`). Kansas: K.S.A. 12-187 and the printed ballots. Riley's document marks the winner in 128 of the 133 rows, and all 128 agree. Illinois: 105 ILCS 5/17-3 and 5/19-3 for schools, 55 ILCS 5/5-1006.5 and 5/5-1006.7 for county sales taxes, and the laws named in `il_counties.py`. New Jersey: N.J.S.A. 18A:24-23 for school bonds and 18A:7F-39 for school taxes above the cap.

**Result.** 245 votes, 24 February 1970 to 3 November 2026, 73 governments. 192 are taxes and bonds: 78 property taxes, 66 bonds, 38 sales taxes, 9 budgets above the cap (8 of schools, 1 of the city of Manhattan) and 1 surcharge on telephone lines. 154 of them are new and 34 are renewals. For 4 this is not known. 45 votes are within five points of the line, 18 within two. 83 lost (33.9%). 234 rows have a government id. Lake Mykee has none, and neither have the ten questions of special districts.

| | Riley | Adams | Callaway | Gloucester | All |
|---|---|---|---|---|---|
| Rows | 133 | 66 | 25 | 21 | 245 |
| Lost | 34 | 35 | 6 | 8 | 83 |
| Within five points | 27 | 13 | 3 | 2 | 45 |
| Taxes and bonds of governments with an id, no renewals | 76 | 44 | 15 | 13 | 148 |
| of these within five points | 15 | 9 | 3 | 1 | 28 |
| of these from 1997 to 2023 | 22 | 20 | 8 | 10 | 60 |

Only 5 of the 60 from 1997 to 2023 are within five points.

**Checks.**
- 192 rows were read a second time, most of them by eye from pictures of the pages. All 45 rows within five points and all rows from Adams' scanned book are among them. All 192 were right. The other 53 rows stand in files with typed text (Riley's document and Adams' newer reports). There a program found both numbers on the page that is named. 40 rows were also drawn by lot, 22 of them within five points. All 40 were right.
- The reports of Riley's canvassers are a second record for the 27 votes since 2002 that come from the clerk's document. All 27 are the same.
- 18 of Gloucester's 21 votes have a second record. 17 are the same. For Kingsway Regional in 2016 the database has 3,759 to 5,268 and the clerk's file 5,109 to 7,217. The clerk's file by precinct adds up to 5,109 to 7,217, so this count is used.
- A second reader, who had not made the list, read all 38 taxes and bonds within five points and 25 other rows, drawn by lot, again in the original. Place, day, votes, winner, share needed and amount were right in all 63. The second reader also went through all files of the four counties in search of questions that are not in the table. Three were missing, all in Adams' book: a 911 ordinance of 1998 (7,090 to 17,329), now in the list, and two questions without words (the sheriff's department in 1984, the members of the county board in 2001).
- The state board of education's list of school votes names the outcome of six of Adams' votes from 2008 to 2016. All six are the same.
- No vote is in the list twice. None is in another list of the study, so no row was left out for that reason.
- Defeats: all four counties report every question of a day, won or lost, and the rules for leaving out do not look at the winner. Riley's document lacks two of its 29 votes since 2002, one lost and one won, and both were added. For the years before 2002 there is nothing on the site to compare it with. It is not complete there: two state questions of November 1992 are not in it, and it has no question of a township in 1980, though some of them asked every two years. Of the 47 questions without words 21 lost. That is a larger share than in the list (83 of 245).

**What is missing.** 211 of the 456 questions are left out:

| Reason | Riley | Adams | Callaway | Gloucester |
|---|---|---|---|---|
| The report has only a part of the vote, because the place reaches into another county | 3 | 12 | 51 | 0 |
| A district was to be founded, joined or enlarged, and each part decided for itself | 0 | 36 | 0 | 0 |
| No words, so the kind is not known | 0 | 23 | 22 | 2 |
| The question only asked for an opinion | 0 | 14 | 0 | 12 |
| Words but no votes on the county's sites | 0 | 0 | 0 | 27 |
| The place is not printed | 0 | 3 | 0 | 0 |
| Fewer than 20 votes (3), choice of judges, printed twice, marked winner does not fit the votes | 5 | 0 | 1 | 0 |

- 5 of the 47 questions without words are within five points: Clayton library 2005 and Payson village 2009 (Adams), Fulton 2010, the county's sales tax of April 2016 and the sewer district 2018 (Callaway).
- The 27 of Gloucester are bonds of school elections on special days, 2013 to 2020: Glassboro 5, Deptford 4, Delsea 3, Kingsway, Mantua, Monroe, Paulsboro and West Deptford 2 each, Clayton, Franklin, Harrison, Logan and Woodbury Heights 1 each. The clerk shows the question but no result, whoever won.
- Callaway's archive lacks 2 April 2013, 18 June 2019 (Holts Summit) and 5 November 2019. In November 2019 the county voted on two sales taxes for law enforcement.
- The fire district Tri-Township (Adams) asked for the same tax in March 2016, November 2016 and April 2019. The question of November 2016 (2,556 to 3,558) is left out, because its words are only known from a later story.
- Riley's five local questions of 1966 to 1969 are older than the study. Votes on removing officials are not listed.

**What to watch.**
- 12 counts are marked unofficial, and the titles say so: 4 of Adams (Quincy schools March 2004, county November 2008, Mendon schools and county November 2026), 7 of Callaway (April 2014, August 2014 two, April 2015, 2016 and 2017, August 2025) and 1 of Gloucester (Wenonah schools September 2021). Three of them are within five points. Callaway County's use tax of April 2015 (1,114 to 1,140, printed at 8 in the evening with all precincts in) is the only one where a few late ballots could change the winner. The other two are of November 2026: Adams County's sales tax (10,899 to 13,220) and the Mendon schools' question (956 to 818). Neither county's site had a later count on 26 December 2026.
- The headings of Adams do not say whether a tax takes the place of an old one. They count as new, as in `il_counties`.
- Road taxes of Riley's townships end after some years. A tax that follows the last one without a gap is a renewal. The first one, or one after a gap, is new. For four taxes of August 1982 the kind is not known, because the document has no question of a township in 1980. One of them is close: Wildcat Township, 61 to 50.
- Two ties, both lost: Ashland Township 1970 (32 to 32) and Sherman Township 1992 (49 to 49).
- Riley County 1996 asked for a sales tax and for $10.8 million of bonds paid from it. It counts as a bond. Manhattan 2017 asked for $30 million of bonds paid from a sales tax that follows one that ends. It counts as a renewal.
- The Mendon schools (Adams) reach into Hancock County with 1 in 1,000 of their residents. In April 2019 Hancock counted 0 yes and 4 no for their bonds. These are not in the count here (709 to 469).
- In Kansas one county counts the whole vote of a school district, also the part in the next county. The law (K.S.A. 25-3101) has said so since 1968.
- Proposition L of Callaway's library district (June 2020) is taken for a higher levy, because the library said in December 2018 that it would ask for one within two years. The story does not name the proposition.
- Fulton 2014 ($13 million, sewers) and New Bloomfield 2025 ($1.25 million, water and sewers) do not say whether the bonds are paid from fees. If so, more than half would be enough. Both passed by either rule.
- Glassboro 2025: questions II and III only count if question I passes.
- The amount is known for 51 of 66 bonds, 50 of 78 property taxes, 31 of 38 sales taxes and 6 of 9 budgets above the cap.
- Doubtful kinds in Adams: the heading of 1998 says only "enhanced 911 ordinance". By law such an ordinance goes before the voters of a county when it puts a surcharge on telephone lines (50 ILCS 750/15.3), so it counts as a tax. "Would you be in favor of" a tax for cemeteries (McKee Township 1985, 22 to 67) is taken for a question about opinions and left out. "establish cemetery fund" (Concord Township 1990) counts as a tax. The county's "special tax" of 2002 and its sales tax of 2015 have no stated purpose. "School Dist. 1" of 1989 is taken for the Payson schools.

**Terms.** None of the four counties forbids programs. Riley and the clerk of Gloucester ask for ten seconds between two pages, and that was kept. Gloucester invites the public to use its database. The rules of the Quincy paper, KOMU and KBIA do not keep programs out. Only what a question asked was taken from them. The Fulton Sun, the News Tribune and KRCG forbid programs and were not opened. The counts are public election records.
