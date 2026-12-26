# New Hampshire: town and school questions decided by ballot, 1995 to 2021

**What.** 11,697 votes of 57 towns and 27 school districts, in 661 elections. 5,410 are taxes and bonds, 1,403 are budgets, 2,456 are about zoning.

**Where.** The yearly reports of the towns. The library of the University of New Hampshire has scanned them, and archive.org has the scans and a machine-read text of each. `src/closecalls/extra/nh_sb2.py` picks the volumes and sorts the questions, `nh_text.py` finds the votes in the text. The list is `data/extra/votes/nh_sb2.csv.gz`.

**How these ballots work.** Most small towns in the state decide everything at one meeting a year. A law of 1995 lets a town or a school district use a ballot at the polls instead (RSA 40:13, called SB2 after the bill). The first such ballots were held in 1997. Voters then find every question on the ballot: the budget, each purchase, each deposit into a savings fund, each pay agreement, each loan. One ballot often holds 20 to 40 questions. A first meeting some weeks before may change an article. The changed text is on the ballot, so the list uses the changed words and sums. It may also change the order of the articles. One such case was found and mended (Wolfeboro 2009). Zoning is decided by ballot in all towns, so the 102 votes from before 1997 are nearly all about zoning and the form of government.

**No votes from meetings.** Votes counted by hands, cards or slips among those present are not in this list. The program knows them by the words around the count, or because the day's counts are far smaller than the town's other ballots. Days near that border were read, in both directions.

**Files.** `nh_sb2_places.csv` has the 74 towns: the 73 that use the ballot according to the state's revenue department in 2025 (copy of the state's Municipal Association), and Peterborough, which used it in 2009. `nh_sb2_volumes.csv` has the 714 volumes that were read. `nh_sb2_pages.csv` has 1,009 votes typed from pictures of the pages, where the machine text is not usable. `nh_sb2_fixes.csv` has 920 corrections to 503 counts with a reason for each, and the words of articles that the program did not find.

**Kinds of question.**
- `bond` (366): loans, and leases that need three fifths because the town cannot leave them. The amount is what is borrowed. What grants or savings pay is not counted.
- `property_tax` (5,044): every other article that raises money from taxes, such as a truck, a deposit into a savings fund or a pay agreement. The amount is what the next tax bill has to bring. For a pay agreement that is the cost of the first year. Where the article says that only a part comes from taxes, the amount is that part. Where something is paid over several years, it is the first payment.
- `budget` (1,403): 559 yearly operating budgets. The other 844 are budgets of water and sewer departments and money that does not come from taxes: grants, the state's road money, a surplus, fees, or a savings fund.
- `other` has articles that raise nothing, for instance one that only opens a fund or changes its purpose. `land_use` and `governance` hold the rest.

**New or not.** `new_or_renewal` says `new` for every loan, and for a tax article whose own words speak of something new, something additional or an increase. That is 1,220 of the 5,410 taxes and bonds. The other 4,190 are `unknown`. A yearly deposit into a savings fund, or a truck that takes the place of an old one, is neither clearly new nor a renewal. The label comes only from the words of the article. Who won plays no part. No article here is marked as a renewal.

**Threshold.** Bonds: two thirds until August 1999, three fifths since then ([RSA 33:8](https://openjurist.org/state-code/nh/33/33:8)). Taking up or leaving the ballot form: three fifths (RSA 40:14). Changing the purpose of a savings fund: two thirds (RSA 35:16). All else: more yes than no ([RSA 40:13](https://openjurist.org/state-code/nh/40/40:13)). Where the report prints another requirement, that one is used. Salem still asked for two thirds in 2001 to 2003, and Merrimack in 2008 to 2011. Londonderry has a charter of its own, which asked for two thirds until 2004.

**Result.** All 11,697 votes are linked to a government. 994 of the taxes and bonds are within five points of the line, 392 within two. 27.8% lost: 57.4% of the bonds and 25.7% of the tax articles. Of the operating budgets 18.4% lost.

**Checks.**
- Second reading, 26 December: the 263 taxes and bonds that raise $10 or more per resident and lay within five points of the line were read again by two readers, in the text or on the page. Government, day and both counts were right in all 263. One had the wrong side (Wolfeboro 2007, a loan that the first meeting had turned into a withdrawal from a savings fund). Four had the wrong kind and five the wrong share needed, that one included. 20 more had a wrong amount or the words of another article. All are corrected, and the causes were followed through the whole list.
- New random check after that: 40 taxes and bonds were drawn from the whole list. Place, day, counts, share needed and side were right in all 40, every field in 38. The two others had a wrong amount or kind.
- Defeats are not missing. The lists number every article, so a gap shows. 89% of all numbers between the first and the last were found, and 72% of the elections have at least nine in ten. In these elections 25% of the money questions lost, in the elections with the most gaps 18%.
- Counts that are left out are left out whoever won. 637 counts of the size of a ballot have no article and stand nowhere else in the list. Yes is ahead in 80.1% of them and in 80.0% of the list, and 14.9% and 14.3% lie within five points of an even split. Another 110 do not fit the total of their day. Yes is ahead in 66% of those, and 9% are that close. The 125 nearest to an even split were looked at. 12 had their words right beside them and came in.
- For 5,467 votes the report also prints who won. 13 of these results do not fit the counts and nothing else settles them. They are left out. Two misprints could be settled with a later report: Allenstown 2002, article 9 (412 to 247) had passed, Epping 2015, article 8 (658 to 491) had lost.
- The day of the election is printed in 619 of 666 cases (a government in one volume). For the others it is the state's usual day, the second Tuesday of March.
- The words of 985 tax articles named another source of money, such as a grant or a surplus. The 217 of them with $10 or more per resident were read again, and the rule was mended. 45 articles moved from `property_tax` to `budget` and 31 the other way.
- 268 articles have a second sum, set by the first meeting. The 113 with $10 or more per resident were read again.
- Earlier checks by the collector: the sum in words was compared with the sum in figures for 3,815 articles, and about 15 wrong amounts were corrected. All 155 tax articles of $300,000 or more were read again.
- For 729 votes the list of results prints only the number of the article. The words come from the warrant or the minutes of that year.
- One vote of the study stands here too: Hampton, 9 March 2004, the loan of $3,000,000 for the Hurd Farm, in LandVote. Same day, same counts (3,427 to 1,180), same amount.

**What is missing.**
- 606 more volumes of the 74 towns. The ones that promised the most money questions were read first: up to 25 volumes of a town (Newton, Conway, Litchfield), but only five of 29 towns, among them Bedford, Londonderry and Pelham.
- Most scans end about 2012. Only 37 taxes and bonds are from 2021, and none is later.
- Towns that gave up the ballot before 2025, except Peterborough. 32 school districts that use the ballot and lie outside the 74 towns or reach beyond them. The reports hold only a few of their votes.
- 874 counts whose article could not be found and 304 whose total does not fit the other questions of that day, small ones included. Among them are zoning questions, first counts and one town's share of a district.

**What to watch.**
- Most tax articles are small. Half are for $20,000 or less. 567 are for at least $100,000, and 101 of those are within five points.
- A lost operating budget does not mean less than last year. Last year's budget with fixed changes comes into force, or the town holds one more meeting.
- 27 loans are within one point of the line. 20 of them lost and 7 won. 26 of the 27 raise $10 or more per resident, and these were read again. The left-out counts and 1,199 loan articles in the warrants were searched for missing loans. 16 loans came in, 8 of them won. The gap stays, and chance can explain it. Of all taxes and bonds within one point, 97 lost and 112 won.
- Three pay agreements of Hampton Falls stand here as won, though the money was never raised (`nh_sb2-e11a2a51da` and `nh_sb2-671dae2af5` of March 2001, `nh_sb2-ed052749f4` of March 2008). They needed a yes in every school district around Hampton. In 2001 Seabrook said no, in 2008 South Hampton. This was found on 26 December, after the results were known, so the list stays as it is. One of the three is large enough to count, and the report shows its number with and without it. No other report that we have speaks of such a rule.
- Votes of one town and day hang together. Conway has 808 votes here, Weare 700 and Seabrook 677.
- Where votes were counted again, the last count is used (33 votes).
- The report prints the winner for 5,454 votes. For the others it follows from the counts and the law.
- A cooperative school district is only here where a report prints the votes of all its towns together.
- Names of private people are cut from the titles: who signed a petition, spoke at the meeting, or owns or buys the land. A rule with a list of first names does this, and 24 more titles were mended by hand, so a rare name can still remain. Names of streets, buildings and funds stay. The full words are in the reports.

**Terms.** The archive's robots file closes only two folders that are not used here. Its terms show nothing to our download program. Opened with an automated browser, they say that access is "granted for scholarship and research purposes only", which this is, and nothing on programs. The library states no conditions in the volumes. The counts are public town records.
