# New Hampshire school districts that were still missing (last_nh_schools)

**What.** 172 votes on money in ten New Hampshire school districts, 2006 to 2026. In these districts every article is decided by ballot on election day ("SB2", RSA 40:13). 32 such districts are missing from the list `nh_sb2`. For ten of them a program that keeps the rules of the sites finds counts of the whole district. For the other 22 it does not.

| District | Years | Votes | Lost | Source |
|---|---|---|---|---|
| South Hampton (one town) | 2006 to 2011, 2013 to 2015, 2017, 2018, 2021 | 55 | 8 | yearly reports of the town |
| Jaffrey-Rindge Cooperative | 2018 to 2023, 2025, 2026 | 35 | 4 | the district clerk's reports |
| Newfound Area | 2017 to 2026 | 33 | 6 | the district's result sheets |
| Exeter Region Cooperative | 2007, 2016, 2018 | 10 | 2 | yearly reports of Brentwood |
| Shaker Regional | 2025, 2026 | 10 | 0 | ballots with the totals written in |
| Mascenic Regional | 2006, 2007 | 8 | 1 | yearly reports of Mason |
| Claremont | 2024, 2025 | 7 | 0 | tally sheets of the three wards |
| Brookline (one town) | 2020 | 6 | 0 | yearly report of the town |
| Contoocook Valley (ConVal) | 2025 | 5 | 0 | the district's yearly report |
| Madison | 2023 | 3 | 1 | the district's yearly report |

**Kinds.** 59 are taxes and bonds: 3 bonds and 56 other articles that raise money (pay agreements, deposits into reserve funds, leases, repairs). 22 of the 59 lie within five points of the line and 12 within two. 44 of the 59 are from 2023 or earlier, 17 of them within five points. 98 are of the kind "budget": the yearly operating budget and money taken from the surplus of the year. 15 are "other": an article for one dollar, one for zero dollars, one that depends on another article, and 12 pay agreements of South Hampton that other school districts had to approve, too (see "What to watch").

**Where.** The sites sau47.org, sau4.org, sau6.org, convalsd.net, sau13.org and sau80.org, most of them with files on Google Drive, and town reports on archive.org. `src/closecalls/extra/last_nh_schools_files.csv` names all 65 files with their addresses. `last_nh_schools_votes.csv` holds every count with file, page or line, and the words of the article. `python -m closecalls.extra.last_nh_schools fetch` and `build` make the list again.

**Threshold.** Bonds need three fifths (RSA 33:8, https://openjurist.org/state-code/nh/33/33:8). Everything else needs a majority (RSA 40:13, https://openjurist.org/state-code/nh/40/40:13). There is one exception: where a district has a tax cap, as Newfound has since 2012, an article that takes the taxes above the cap needs three fifths, too (RSA 32:5-b, https://openjurist.org/state-code/nh/32/32:5-b). Newfound's ballots print "majority" for its tax articles all the same, and the list follows them.

**Result.** The printed result where there is one (82 votes), else worked out from the count (90). All 82 printed results that we use agree with the count and the threshold. One page is not used for its results: South Hampton 2010 prints "Passed" beside all six articles, also beside article 3 with 36 yes and 67 no. That article is in the list as lost, by its count, which a second page repeats. It asks for zero dollars and is of the kind "other".

**Are defeats there?** Yes. 22 of the 172 lost, 12 of them taxes or bonds. The sources list the articles of a day by number, won and lost alike. That is how we know that no defeat is missing on the days we have.

**Checks.**
- 146 of the 172 counts were compared with a picture of the page. One was wrong: Exeter 2016, article 3, is 2,198 to 2,339, not 2,337 as the machine text has it. It is mended.
- The other 26 were read in the machine text only: South Hampton 2013 to 2021 and two of Brookline. 25 of them are more than eight points from the line. The last one, South Hampton's budget of 2021 (108 to 91), is printed twice with the same numbers.
- All 22 taxes and bonds within five points were read in the picture.
- Sums of towns or wards equal the total in all 51 votes that show them. Printed percentages fit in all 40 votes that have one.
- The words of South Hampton's articles were compared by code with the reports they come from. Two sums were wrong and are mended: article 6 of 2007 asked for 15,000 dollars, not 75,000, and article 5 of 2018 for 11,750, not 17,750. The machine text of the reports had both wrong.
- No vote stands twice. None of these places and days is in another list of the study. Of Exeter, `nh_sb2` has other years.
- All 172 are linked to a government.
- The list was checked a second time by a reader who had not made it. All 172 counts and winners stand as the reports print them. Mended were the sum of 2018 above and the kind of 11 older pay agreements of South Hampton, which hang on other districts, too.

**What was left out.** The ballots that we read print 234 articles. 62 were left out: 43 in the seven districts with sites of their own or in Brentwood's reports, 9 in Mascenic, 2 in Brookline, 8 in South Hampton. Most are rules of the district (caps, committees, leaving the district, agents, open enrollment), permission for a special meeting if a pay agreement fails, budgets of school administrative units that several districts decide together, and petitions on teaching or procedure. Two were cut to zero dollars before the vote. Three have only a name that does not say where the money comes from. These five won by ten points or more.

**What is missing.** 22 districts:
- The site refuses programs: Keene, Lebanon, Governor Wentworth, Monadnock, Timberlane.
- The rules of the site could not be read: Henniker, John Stark, Winnacunnet.
- The site is open but its files lie on a server that refuses: Derry, Farmington, Oyster River. Fall Mountain leads to such a site, and Mascoma Valley to a page that asks for a login.
- The site is open and shows no counts: White Mountains, Sanborn, Pemi-Baker, Rumney, Hillsboro-Deering, Mont Vernon, Souhegan.
- Mason and Middleton: no site tried. Their newest town reports show no school ballot with counts.
- For Governor Wentworth, Ossipee's reports give the count of the whole district for March 2010 and March 2020, but only article numbers, no words. The share was 67% or more in every one we could read.
- In the ten districts: Jaffrey-Rindge March 2024, Exeter 2017 and since 2019 (the plan for the middle school was voted again in 2017), South Hampton 2012, 2016, 2019, 2020 and since 2022, Claremont before 2024 and in 2026, Shaker before 2025, Mascenic since 2008, Brookline, Contoocook Valley and Madison in all years but one, and almost everything before 2017 elsewhere. Older reports of most member towns were not read.

**What to watch.**
- Newfound had seven towns until 2024 and has four now. Bridgewater, Groton and Hebron were leaving for a district of their own, and their voters did not take part in March 2025 and 2026. The counts of those two years are complete for the four towns that pay. An outcome measured on the old seven towns does not fit them.
- South Hampton is very small: 95 to 376 votes on a question. 10 of its 14 taxes are for 7,000 dollars or less. A rule on dollars per resident will drop most of them. 5 of the 22 close ones are from here.
- South Hampton's pay agreements are not its own to decide. Its two staff associations have one agreement with all districts of school administrative unit 21: Hampton Falls, North Hampton, Seabrook, Winnacunnet and, until 2011, Hampton. If one district says no, the agreement fails in all. The ballot of 2018 prints this. The town's yearly reports say it of 2008, 2010, 2011 and 2014. In March 2010 South Hampton said yes, 55 to 47, and still the money was not raised. So all these agreements are "other", won and lost alike.
- One result of Newfound is open to doubt: the lease for boilers of March 2026, 880 to 830. The district wrote before the vote that this lease, on top of the others, would pass the tax cap and would then need three fifths. The result sheet says it passed, and the list follows the sheet.
- For Mascenic the report prints only a few words per article ("$75,000 for Capital Reserve Fund"), and no amount for the pay agreements.
- The words come from the warrant. The first session can still change a sum. For Jaffrey-Rindge 2020 and 2021 and Claremont 2025 we found no paper that shows whether it did. For the other days we did (South Hampton 2017 and 2021 have only names and no sums). In 2025 Jaffrey-Rindge's session took 3 million dollars off the budget; the list has the lower sum.
- Newfound's budget of 2025 failed 683 to 701 in a recount (694 to 700 on the day). South Hampton's articles 2 to 4 of 2009 are recounted, too.
- South Hampton voted on 16 March 2017, two days late because of a storm. The results were confirmed on 7 June 2017 under a state law.

**Terms.** The robots files of the district sites, of Google Drive and of archive.org allow what was fetched. No terms of use were found on five of the six district sites; those of sau13.org say nothing against programs. The files are public records of school districts and towns. 44 of the 65 files, with the counts of 83 of the 172 votes, lie on Google Drive. Google's robots file closes the direct download address to programs and leaves the pages of the viewer open. Our program used only the open ones. We did not open [Google's terms](https://policies.google.com/terms). As a web search quotes them, they forbid programs that go against such a file, and ours did not.
