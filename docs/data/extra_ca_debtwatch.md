# California: the State Treasurer's list of local taxes and bonds

**What.** Local tax and bond votes of November 1990 and November 1994, which are older than the study's own California list, and later ones that this list lacks. The source gives percentages, not votes.

**Where.** `src/closecalls/extra/ca_debtwatch.py`. `ca_debtwatch_labels.csv` beside it has one line for each of 1,053 measures: whose vote it was, what it asked, or why it is left out. The list is `data/extra/votes/ca_debtwatch.csv.gz`.

**Files.** DebtWatch, set "Elections", of the California Debt and Investment Advisory Commission in the State Treasurer's office (https://debtwatch.treasurer.ca.gov/). One file with 7,149 measures from 1986 to June 2026. The counties report the results to the commission.

**Threshold.** Printed with every measure: more than half for general taxes, two thirds for special taxes and bonds, 55% for school bonds under Proposition 39 since 2001. The laws are linked in `votes/ca_ceda.py`.

**Result.** 930 votes, 927 kept, 633 governments, all that can be linked are linked (246). 888 are taxes and bonds. 223 of them are votes of whole cities, counties or school districts, 71 of these within five points of the line. 106 of the 223 are from 1990 and 1994 (34 within five points), 41 from 1996 to 2023 and 76 from 2024 to June 2026. 51% of all votes lost, 52% of the taxes and bonds, 56% of the 223.

**Checks.**
- 40 rows, 26 of them within five points, were compared with the lines of the file: place, date, share, line, result and kind right in 40. An earlier sample found one vote that stood twice, one wrong kind and one wrong purpose. Those were fixed and the rest searched for the same faults.
- 24 votes are also on the pages of Santa Cruz County's library. All shares agree to the printed decimal but one (63.0 against 62.5).
- The whole file since 1996 was compared with the study's list, place by place, without looking at the shares: 5,589 taxes and bonds in both, 91.8% within 0.1 point and 96.9% within one point. The winner differs in 47. We traced them all: the study was right in 44, one pair was two different questions, and two stay open. In those 44 the Treasurer has yes and no turned round (16), another line (12), another share, for example that of another question or of one county alone (11), or a result that does not fit its own share (5). `data/extra/second_source/ca_ceda_vs_debtwatch_all_traced.csv` names each. The code is `src/closecalls/extra/west_records.py`.
- Ten votes are also in the study's list of land conservation votes, five of them from 1990. The winner is the same in all ten, and seven shares agree within 0.1 point. Three votes of 1990 have other shares: for Laguna Beach the study's list has lost a nought in the votes against, for Cupertino (68.3% here) and Oakland (66.8% here) we cannot tell which is right.
- Monterey County's own statement of November 1994 has one local tax, of the Spreckels district: 200 to 85, which is 70.2%, as in the file.
- A second reader checked the list on 26 December 2026 with separate code. All 928 rows were found again in the file with the same share, line and result. All 224 votes of whole governments were read beside it. The official counts of 2 June 2026 of seven counties (Los Angeles, Alameda, San Mateo, San Bernardino, Tehama, Siskiyou and Lake) hold 36 of our votes, among them 15 of the 23 close ones of whole governments of that day. 35 shares are the same to 0.11 points. For Red Bluff's road tax the file has 62.51% and the county's certified statement 60.33%; the certified share is now used.
- After that check one more vote was found in the study's list and taken out: Measure L of the Liberty school district, November 2004. The file puts it in Tulare County. It was the Liberty district of Sonoma County, with the same day, letter and sum. The file's share is 66.7%, the study's counts give 64.4%.
- The reports of californiacityfinance.com for 2002 to 2024 hold 179 of our votes. In two the file has yes and no turned round: Julian Cuyamaca fire district 2018 and Broadmoor police district 2024. Both needed two thirds and lost either way. They are turned back.
- One line carries the words of another place. Fairfax, Measure J of June 2026, stands there as a parcel tax, but the town attorney's analysis says that it was a 1% sales tax. We found it because a parcel tax would have needed two thirds. No other pair of lines has this fault.
- Eleven taxes that follow an earlier one of known length were marked as renewals.
- Defeats are not missing: of the 196 votes of 1990 and 1994, 121 lost.

**What is missing.** 1986 and 1988 have whole percentages only, too coarse for close votes (160 local measures). The file has no vote from 1987, 1989, 1991 to 1993 or 1995, and one each from 1997 and 1999. Of the 1,053 measures, 123 are left out: 57 are in the study's list after all, 21 were advisory, 10 give the parts of a vote of several counties, 10 stand twice, 11 contradict themselves or do not say who voted, 14 have other reasons. Three more were refused because the file prints "Pass" below two thirds.

**What to watch.** In the comparison 33 of 5,589 lines have yes and no turned round, about 1 in 170. Most votes of 1990, 1994 and 2026 have no second record, so one or two such faults may be left in them. Some 25 lines carry the name of another place (Willits for Willows, Turlock for Tustin). For the parcel tax of Palos Verdes Estates of June 2026 the file prints "Majority", though all its earlier ones needed two thirds; it lost either way. For many measures the words do not say whether the tax was new (452 are "unknown"). 681 of the 927 votes are of fire, water, hospital and other special districts, which cannot be linked. Shares have one decimal until about 2010, so they are right to 0.05 points.

**Terms.** Records of a state agency. Nothing on the site forbids passing them on.
