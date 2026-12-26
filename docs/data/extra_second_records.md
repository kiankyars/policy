# Second records of the study's votes

**What.** Votes of the study that another list, made by someone else, also holds. Both records stand side by side in one row, so anyone can see where they differ.

**Where.** `data/extra/second_source/`, one file for each pair of lists. `src/closecalls/extra/second_records.py` finds the pairs and counts how often the two agree. The table with all counts is in [docs/extra_sources.md](../extra_sources.md), part 2. Files in which one of the two lists may not be passed on are not in this repository. They are made again by `python -m closecalls.extra.second_records --pairs`.

**How a pair is found.** Two questions are a pair if they were asked in the same place on the same day, are both about money or both not, and are the only such questions in each list. If there are several, the amount of money must be the same in both lists and in no other question. The shares of yes votes are never used, because that would hide the errors we look for. So many votes that stand in both lists are not paired, for example three levies of one town on one day without amounts.

**The columns.** Those without an ending come from the first list, those with `_2` from the second. `points_apart` is the distance between the two shares of yes votes. `same_winner` says whether both name the same winner. Some second records name the winner only. Then `points_apart` is empty.

**Files made by hand.** Some second records are no lists. An agent read them and wrote the numbers down:

- `ma_dls_town_reports.csv`: Massachusetts tax votes beside the yearly reports that the towns printed themselves, read on archive.org. The votes were drawn by lot.
- `ny_nysed_districts_and_radio.csv`: New York school budgets beside the pages of two school districts and the election pages of WXXI, a radio station in Rochester.
- `ct_local_town_returns.csv`: Connecticut's town votes beside the towns' own yearly reports, returns, audits and council papers. 51 votes were drawn by lot (`how` is `one question in each`). Then an agent read the charters of the towns. A few ask for more than a majority: in Mansfield the yes votes must come from 15% of the registered voters when a bond is above 1% of the town's yearly budget, and in East Hartford 20% of them had to vote. So the agent looked for a paper of the town on every vote on money that the study has as passed. Most of these papers show the winner and no count, and then the columns with counts are empty. Nobody searched for the lost votes in the same way, because such a rule can only turn a win into a loss. So the file as a whole gives no fair rate of errors.
- `ri_local_newspaper.csv`: one vote in Rhode Island beside the count that a newspaper, The Day, printed.
- `tx_brb_comptroller.csv`: the bond votes of the Texas Bond Review Board beside the [list of local bond elections](https://assets.comptroller.texas.gov/bradi/HB103DataExport.csv) of the state's comptroller. That list names the winner and no counts, and holds few votes from before 2015. The study had already used it to look up some doubtful cases.
- `va_elect_county_pages.csv`: Virginia's votes beside the result pages of single counties and cities, above all Loudoun and Fairfax. In a few cases it is a news page.
- `nc_sbe_lists_of_winners.csv`: North Carolina's tax and bond votes beside the lists of the Association of County Commissioners and the state's Department of Public Instruction. They name winners, not counts. `nc_sbe_town_pages_and_news.csv` holds ten votes more, from town pages and news.
- `sc_elect_county_reports.csv`: South Carolina's votes beside the reports of the counties on the state's results site.
- `la_sos_parish_records.csv`: Louisiana's votes beside the pages of parish clerks, minutes of parish governments and news. Most come from Acadia Parish.
- `wi_dpi_vs_wi_county_reports.csv`: Wisconsin's school votes beside the reports of six counties that let programs read them (Burnett, Columbia, Door, Manitowoc, Portage and Walworth), 2008 to 2026. An agent took every vote that it found there, so they were not drawn by lot. Days on which one district asked two questions are left out, because the reports do not name them clearly. More than half of the votes come from Walworth County, whose reports are counts of election night.
- `mi_treasury_vs_mi_counties.csv`: 297 school bonds of Michigan beside the reports of the counties. The state's list often has only the votes of a district's home county. Votes of
  which our county records hold a part only are in `mi_treasury_vs_mi_counties_parts.csv` and are not counted.
- `ia_doe_vs_ia_counties.csv`: Iowa's school bonds beside the reports of the counties.
- `mi_counties_vs_kent_search_page_parts.csv`: a check of the new list, not of the study: one county's printed reports beside its own search page.
- `mn_sos_vs_mn_board_minutes.csv`: eight school votes of Minnesota beside the minutes in which four school boards wrote down the count. Nearly all counties only point to the state's election site, which programs may not read.
- `nj_counties_school_boards_association.csv`: the new list of New Jersey's counties beside the results that the state's School Boards Association lists. The association's own site turns programs away, so these results come from what a search engine shows of it.

**Votes looked up one by one.** The votes closest to the line matter most, and three lists are kept by private bodies: the school boards associations of Ohio
and Oregon, and LandVote. So agents looked for the official count of every vote in them that lies within half a point of the line and that no other list
holds, whoever won: 129 votes. Lists that others fill in can also lack the votes of one county where a place lies in two. So agents looked for the whole
count of 139 more votes: those within three points of the line, without a second record, in places with more than 5% of their residents in a second county. (The plan speaks of 140. One vote, Erie in Colorado in 1999, had been counted twice.)
They come from the two associations, the Texas Bond Review Board, Michigan's treasury, LandVote, North Dakota's legislature and California's archive. For each round a
second agent tried to prove every changed winner wrong. These files are not in this repository, because some of the lists may not be passed on. The report
counts these votes apart, since they were not chosen by chance.

**A tax that came or did not come.** Ohio's tax department publishes every income tax of a school district with its first day and its rate. A tax that voters
allow starts on 1 January after the vote. So for a district that had no such tax, the table says who won, without any count.
`src/closecalls/extra/oh_income_taxes.py` states the rule and holds the study's two statewide lists of Ohio against the table, 2003 to 2025.

Oregon's Department of Revenue prints [every year](https://www.oregon.gov/dor/gov-research/Pages/property_tax_statistics.aspx) what each district charges, from 1997-98 on. A bond or a
levy that won shows up there as a new tax. `src/closecalls/extra/or_tax_tables.py` states the rule, which was written down before any winner was looked at, and holds the list of
Oregon's school boards association against the tables. They can tell who won in 488 of 762 votes, and in 485 of these the list has the same winner. Of the other three, one is a
wrong winner in the list (Amity schools, 2022), one is a gap of a year in the state's own table (Creswell schools, 2023), and one is a loss that was made good two years later (Central Point schools, 1998: the new tax of 2000-01 comes from a bond that passed in 2000). A second
agent tried to prove this wrong. It read the tables with a program of its own. Of the 48 votes within two points of the line that the rule leaves open, it settled 45 from the
tables read by eye and from other papers, and all 45 have the winner that the list has.

The files on both states are not in this repository, because the associations' lists may not be passed on.

Four more such books were read last, on 26 December 2026, by `src/closecalls/extra/last_second.py` and `last_second_{mo,mn}.csv` beside it. For each one the rule was written down before anyone looked
at a winner. A coin would make half of the votes fit.

| Book | Votes that it could judge | Fit | Within five points of the line | File |
|---|--:|--:|--:|---|
| Texas: [bonds that local governments owe](https://data.texas.gov/d/3qmf-seku) (Bond Review Board), 2015 to 2023 | 778 of `tx_brb` | 726 | 180 of 189 | `tx_brb_vs_debt_table.csv` |
| Minnesota: local sales taxes in force ([House of Representatives](https://www.house.mn.gov/hrd/pubs/localsal.pdf) and Department of Revenue) | 69 of `mn_sos` | 69 | 14 of 14 | `mn_sales_taxes_vs_state_lists.csv` |
| Missouri: [yearly property tax rates](https://auditor.mo.gov/TaxRates/SearchPolysubTaxRates) (State Auditor) | 153 of `mo_more_counties`, `mo_jackson`, `mo_st_charles` | 151 | 61 of 61 | `mo_property_taxes_vs_auditor_rates.csv` |
| Iowa: [local sales taxes in force](https://revenue.iowa.gov/media/195/download?inline) (Department of Revenue) | 95 of `ia_counties`, `ia_measures` | 91 | 6 of 7 | `ia_sales_taxes_vs_state_sheet.csv` |

- *Texas.* A bond that won shows up as a debt within two years. Only days with one question, or without any new debt, can be judged. Of the 52 votes that do not fit, 45 have the winner that the study has,
  by a third source: the comptroller's list, a county's report or a news page. Most of these bonds were sold later or under another name. Two are wrong winners in the study: Baytown's golf course (2015) and one bond of the Waelder schools (2023).
  Five stay open: Commerce (2016, 322 to 106), the Sweetwater schools (2016, 438 to 383), the Sabine Pass schools (2017, 27 to 3), Haltom City (2020, 8,544 to 2,797) and Ivanhoe (2018, 91 to 99).
- *Iowa.* The four that do not fit are Hills, Lone Tree, Solon and Swisher (5 May 2009). The tax won, began in July 2009 and ran out in 2013, so a sheet of today cannot show it. The list is right.
- *Missouri.* The two that do not fit are the levies of Jefferson College (2004) and of the Saline Valley fire district (2017). In both the tax came, but the rule looked at the wrong year or at a sum that did not change. The list is right.
- *What these tests cannot do.* They name a winner and no count. Minnesota's House took part of its list from the Secretary of State, whose file is also ours. And in Iowa a vote on keeping a tax could only have failed the test if the tax had stopped.

**Files made by a program of their own.** Some second records are published as lists, but not in our format. `src/closecalls/extra/west_records.py` reads them. It pairs the votes by place, day and the letter of the question.

- `ca_ceda_vs_debtwatch_all.csv`: California's tax and bond votes beside every line of the State Treasurer's [DebtWatch](https://debtwatch.treasurer.ca.gov/) file since 1995. That file has the share of yes votes and no counts. The study had already used it to correct its own list, so the two are not fully independent.
- `ca_ceda_vs_sonoma_county.csv`: California's votes in Sonoma County beside the [county's own database](https://electionstats.sonomacounty.ca.gov/), 2009 to 2024.
- `wa_sos_vs_king_county.csv`: Washington's votes in King County (Seattle) beside the [county's results by precinct](https://data.kingcounty.gov/), November elections of 2016 and of 2018 to 2025. Where a place reaches into another county, that file has only the part in King County.
- `wa_sos_vs_school_office.csv`: Washington's school votes since February 2012 beside the reports of the [state's school office](https://ospi.k12.wa.us/policy-funding/school-apportionment/school-publications/property-tax-levies). They have the share of yes votes and no counts. Many of the shares seem to be early ones or slips. For Seattle's levy of February 2022 the report says 63.3%, the state's count is 123,278 to 33,026, or 78.9%. The study had already used another table of the same office to see which questions passed, so the shares are the independent part.
- Two files are not in this repository, because Colorado's list may not be passed on. One has Boulder County's official results of November 2013 and November 2021. The other has the Colorado Municipal League's lists of taxes and debts that passed or failed, without counts. There a vote is paired only where the league's mark can belong to no other question.

**Pairs with the last lists.** The last votes were read from the papers of counties, so they show the study's lists from another side. The winner was the same in all of these pairs.

- `mi_treasury_vs_last_michigan.csv` (32 school bonds) and `mi_treasury_vs_last_michigan_scans_left_out.csv` (28): Michigan's treasury beside the papers of eight counties. In 13 of the 60 the state's count is wrong: seven lack the votes of a second county, three those of some towns or precincts, and three are off by a few votes.
- `wi_dpi_vs_last_counties.csv` (53) and `wi_dpi_vs_last_wisconsin.csv` (27): Wisconsin's school votes beside the reports of more counties. Three counts in the study are wrong: Shorewood (April 2023), North Lakeland (April 2024, first question) and Whitnall (November 2024). Gillett's vote of 8 November 2022 stands there one day late. The winners are right.
- `mn_sos_vs_last_minnesota.csv` (32): Minnesota's votes beside the pages of Minneapolis, Bloomington, Bemidji, Duluth and Anoka County. All have the same counts.
- `ia_doe_vs_last_iowa.csv` (2) and `fl_counties_vs_last_florida.csv` (4).
- Not in this repository: Oregon's school votes beside seven counties (74) and beside the reports of Portland's tax commission (28, and 44 beside its list of bonds sold and levies charged), Ohio's two lists beside Morrow County (24), and LandVote and TaxWatch beside
  single counties.
- Files that end in `_parts` hold votes of which the county has only a part. They are not counted.

**Places with alcohol sales.** Texas and Arkansas keep lists of the places in which alcohol may be sold. Such a list names no vote and no count. But it shows whether a place has what the winner of a vote would have brought, or still
lacks what the loser had asked for. So these files stand apart, in [`data/extra/alcohol_status`](../../data/extra/alcohol_status), and are not counted among the second records. A vote can be judged only if the list has the place, if the
sale was not legal there before, and if no other vote on the same kind of sale came after it, in the place, in its county or in its precinct. The rules were written down before any winner was set beside a list
(`src/closecalls/extra/tx_alcohol_status.py`, `ar_alcohol_status.py`).

- *Texas* (`tx_tabc.csv`): the Alcoholic Beverage Commission's [sheet](https://www.tabc.texas.gov/public-information/local-option-elections/) of all counties, justice precincts and towns, as of 4 December 2023. It can judge 604 of the 1,345 votes: 583 fit the
  study's winner and 21 do not. A coin would make 302 fit. The study's own winners, dealt out at random among these votes, would make 460 fit, because most votes were won and most of these places have alcohol. Within five points of the line 83 of 263 votes can be
  judged, and 81 fit (a coin 42, at random 62). If only votes in the very same place count as another vote, 737 of 777 fit, and 109 of 114 within five points.
- *Arkansas* (`ar_sos.csv`): the Alcoholic Beverage Control Division's [lists](https://www.dfa.arkansas.gov/office/alcohol-beverage-control/arkansas-wet-dry-areas/) of November 2026 and its map. They can judge 36 of the 55 votes: 31 fit and 5 do not (a coin 18, at random 25).
  Within five points 9 of 15 votes can be judged, and all 9 fit (at random 5). All 12 votes of whole counties fit. Among them is Pike County, where 6 votes of 3,710 decided in 2022 and which is still dry.
- *The 26 that do not fit* (files `*_traced.csv`). For each of them the state's own report was opened, and each has the winner that the study has. In 20 the list lags behind, is contradicted by another record of the state, or shows more than the vote could have
  brought. In 4 a later vote, another row of the list or a court explains it. Two stay open: Precinct 2 of Jeff Davis County (1984, 18 to 103) and Caney City (1993, 21 to 23), both in Texas.
- *What this test cannot do.* In Texas the same office keeps the reports and the sheet, so a mistake in a county's notice would stand in both. The lists lag: eight wins since 2007 that stand in the Texas reports are missing in the sheet. And votes that our lists lack cannot
  be seen: in Texas many of 1970 to 1993 and nearly all from September 2021 to December 2023, in Arkansas all votes on other days than the statewide ones.
- *One win without effect.* Barling, Arkansas, voted 1,082 to 546 in November 2012 to allow alcohol, and [a court threw the vote out](https://talkbusiness.net/2014/02/barling-board-seeks-support-to-change-arkansas-liquor-law/) in early 2013, because a city in a dry county may not vote itself wet. The study has it as passed. It was not close.
- A sheet of the Texas commission of April 2009 could have judged more votes. Our copy came from a web archive that has since turned programs away, so we did not use it in the end. The share of votes that fit was the same with it.

**Who was right.** The files named `*_traced.csv` cover pairs that differ. For each one an agent looked at both originals, or at a third source, and wrote down who was right and how this is known. `study right` and `second right` speak for themselves, `cannot tell` means that no better source was found, and `both right` that the two rows are different questions or different counts of the same one. Of the six votes whose winner was open at first, four were settled later, each time for the study's list. Two votes of Mansfield, Connecticut (8 November 2005), stay open. So do the five votes in Texas named above, where a bond that won left no trace, or one that lost seems to have been sold.

**What to watch.**

- A county's record has only its own part of a vote that was held in several counties. The shares then differ although both records are right.
- Two lists can share a source. The school boards associations of Ohio and Oregon asked districts and counties on election night, so their counts are often early ones. The winner is what matters most.
- The study's own rows were not changed. They were fixed before any result was seen. Where a second record shows that a row is wrong, the row stays as it is and the main number is computed once more with the second record in its place.
