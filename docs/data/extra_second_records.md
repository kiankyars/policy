# Second records of the study's votes

**What.** Votes of the study that another list, made by someone else, also holds. Both records stand side by side in one row, so anyone can see where they differ.

**Where.** `data/extra/second_source/`, one file for each pair of lists. `src/closecalls/extra/second_records.py` finds the pairs and counts how often the two agree. The table with all counts is in [docs/extra_sources.md](../extra_sources.md), part 2. Files in which one of the two lists may not be passed on are not in this repository. They are made again by `python -m closecalls.extra.second_records --pairs`.

**How a pair is found.** Two questions are a pair if they were asked in the same place on the same day, are both about money or both not, and are the only such questions in each list. If there are several, the amount of money must be the same in both lists and in no other question. The shares of yes votes are never used, because that would hide the errors we look for. So many votes that stand in both lists are not paired, for example three levies of one town on one day without amounts.

**The columns.** Those without an ending come from the first list, those with `_2` from the second. `points_apart` is the distance between the two shares of yes votes. `same_winner` says whether both name the same winner. Some second records name the winner only. Then `points_apart` is empty.

**Files made by hand.** Some second records are no lists. An agent read them and wrote the numbers down:

- `ma_dls_town_reports.csv`: Massachusetts tax votes beside the yearly reports that the towns printed themselves, read on archive.org. The votes were drawn by lot.
- `ny_nysed_districts_and_radio.csv`: New York school budgets beside the pages of two school districts and the election pages of WXXI, a radio station in Rochester.
- `ct_local_town_returns.csv`: Connecticut's town votes beside the towns' own yearly reports, returns and council papers. The votes were drawn by lot.
- `ri_local_newspaper.csv`: one vote in Rhode Island beside the count that a newspaper, The Day, printed.
- `tx_brb_comptroller.csv`: the bond votes of the Texas Bond Review Board beside the [list of local bond elections](https://assets.comptroller.texas.gov/bradi/HB103DataExport.csv) of the state's comptroller. That list names the winner and no counts, and holds few votes from before 2015. The study had already used it to look up some doubtful cases.
- `va_elect_county_pages.csv`: Virginia's votes beside the result pages of single counties and cities, above all Loudoun and Fairfax. In a few cases it is a news page.
- `nc_sbe_lists_of_winners.csv`: North Carolina's tax and bond votes beside the lists of the Association of County Commissioners and the state's Department of Public Instruction. They name winners, not counts. `nc_sbe_town_pages_and_news.csv` holds ten votes more, from town pages and news.
- `sc_elect_county_reports.csv`: South Carolina's votes beside the reports of the counties on the state's results site.
- `la_sos_parish_records.csv`: Louisiana's votes beside the pages of parish clerks, minutes of parish governments and news. Most come from Acadia Parish.
- `nj_counties_school_boards_association.csv`: the new list of New Jersey's counties beside the results that the state's School Boards Association lists. The association's own site turns programs away, so these results come from what a search engine shows of it.

**Who was right.** The files named `*_traced.csv` cover pairs that differ. For each one an agent looked at both originals, or at a third source, and wrote down who was right and how this is known. `study right` and `second right` speak for themselves, `cannot tell` means that no better source was found, and `both right` that the two rows are different questions or different counts of the same one.

**What to watch.**

- Two lists can share a source. The school boards associations of Ohio and Oregon asked districts and counties on election night, so their counts are often early ones. The winner is what matters most.
- The study's own rows were not changed. They were fixed before any result was seen. Where a second record shows that a row is wrong, the row stays as it is and the main number is computed once more with the second record in its place.
