# Oregon: taxes and bonds of cities and counties of 2022 and 2023, from the League of Oregon Cities

**What.** Votes on levies, bonds, lodging taxes, fuel taxes and taxes on marijuana of 19 cities and 7 counties outside the five counties that `or_counties` covers. One vote is about a city charter.

**Where.** `src/closecalls/extra/or_cities.py`. `or_cities_labels.csv` beside it says for each measure whose vote it was and what it asked. The counts are not in it: they are read from the reports. The list is private: `data/interim/extra/or_cities.csv.gz`.

**Files.** The league prints a report after each election since May 2022 (https://www.orcities.org). We read those of 17 May and 8 November 2022. The reports of 2024 to 2026 are on disk and not read, because three years have not passed since. No report on 2023 was found on the site. Two counties show final counts on their own sites, and we read those too: Clatsop County for November 2022, May 2023 and November 2023 (https://www.clatsopcounty.gov/1047/Election-Archives-Data) and Tillamook County for 2022 and 2023 (https://www.tillamookcounty.gov/1020/Election-History).

**Threshold.** More than half (Oregon Constitution, Article II section 1). The rule that half of the voters must take part does not hold in May and November (Article XI sections 11(8) and 11k, https://www.oregonlegislature.gov/bills_laws/Pages/OrConst.aspx).

**Result.** 29 votes, none refused, 26 governments, all linked. 28 are taxes and bonds: 13 property taxes, 5 bonds, 10 other taxes. 4 are within five points of the line and one within two: the library levy of Warrenton of November 2022, 1,220 to 1,291. 8 of the 28 lost, 29%.

**Checks.**
- `load()` tests each count of the league against the printed share and against "Pass" or "Fail". All fit but for two misprints in the share of yes, Salem's bond and Malheur County's tax: there the share of no is right.
- All 28 rows of the first version were read again by a second reader, against the league's reports and the final counts of the two counties. All were right.
- That reader found one tax that had been overlooked: the levy of Lane County for its parks of November 2022, which won with 60% yes. The league files it under advisory questions. It was a property tax for five years of 16 cents on 1,000 dollars. That is from a news report of 21 September 2022, before the vote (https://www.opb.org/article/2022/09/21/campaign-for-proposed-levy-to-fix-up-and-improve-lane-countys-parks-begins). We saw it only in the extract of a search engine.
- The same reader found a label for Crook County's levy for its museum, which the league's words left open. The county's notice of August 2022, before the vote, asks to change the current levy to 10 cents on 1,000 dollars for four years (https://publicnotices.pmgnews.com/public_notice_post/3742880062364/), so it is a renewal. This too we saw only in the extract of a search engine.
- Eight votes of 2022 have the league's early count and a final one: three of Clatsop County (Astoria, Seaside, Warrenton) and five of Tillamook County (Bay City, Garibaldi, Tillamook and two of the county). The final counts are 1 to 7% higher, the winners are the same, and the shares moved by 0.04 to 0.85 points. The list uses the final counts. Those of May were typed by eye from a scan, and yes, no, over votes and under votes add up to the printed totals.
- The league's counts are early. 141 city votes of 2022 to 2026 are also in `or_counties` with the official counts, and the winner is the same in 140 (see `extra_or_counties.md`).

**Defeats.** The reports list measures that failed beside those that passed.

**What was left out.** The votes of school districts (the study has them), of fire, park and road districts, and all places in the five counties. Also: a lodging tax for Charleston in Coos County, whose voters are not told, a levy for fire equipment listed for Curry County (fewer than 700 votes, far too few for the county, more no than yes, and still marked "Pass"), the planned city of Oceanside, a renewal area in Gresham, and the many questions that are no taxes, most of them on psilocybin or on moving to Idaho.

**What to watch.**
- The counts are official for the nine votes of Clatsop and Tillamook counties. The other 20 are early counts, as the league says in both reports. The closest of them is that of Crook County, 4.2 points from the line, which late ballots hardly turn.
- 2023 is in the list for the cities of Clatsop and Tillamook counties only. There one city, Warrenton, asked for a tax that year.
- The closest vote changed little. Warrenton asked in November 2022 to renew its library levy from July 2023 on and lost. It asked again in May 2023, as a renewal, and won with 908 to 309. That was before July 2023, so the city that lost probably had no year without the levy.
- The words are short. For 3 of the 28 taxes and bonds nothing says whether the tax was new: Harney County, Ashland and Falls City. For seven votes we read the full question: four in the notices of Tillamook County, three in the voters' pamphlet of Clatsop County.

**Terms.** The league is a private body and its terms do not allow passing its pages on. So the list stays private; the labels are our own words. The robots files of the two counties let programs in and ask for ten seconds between two requests.
