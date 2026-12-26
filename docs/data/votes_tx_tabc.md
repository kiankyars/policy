# tx_tabc: Texas local option alcohol elections

**What.** 1,345 votes in 807 Texas cities, counties and justice precincts on whether a kind of alcohol may be sold. 102 were decided by under 2 points, 263 by under 5. The end of each title says which way a "yes" points and what was legal before, for example `[yes=legalises off-premise beer and wine; dry before]`. In 18 votes "yes" keeps sales legal, in 7 it ends them.

**Years.** The commission's years end in August. Whole, but for five votes with an unreadable digit: 1980, 1983, 1984, 1986, 1991, 1994 to 2016, 2018 to 2021. In part: 1970, 1972 to 1979, 1981, 1982, 1985, 1987 to 1990, 1992, 1993 and 2017, together 155 votes from the first counties of the alphabet.

**Source.** Yearly lists of the Texas Alcoholic Beverage Commission: [recent years](https://www.tabc.texas.gov/public-information/local-option-elections/) from its site, older ones from [Common Crawl](https://commoncrawl.org)'s copy of its former site. 1983 comes from the State Library's archive, and most of 1986 from [a text copy](https://silo.tips/download/texas-alcoholic-beverage-commission). Lists before 1997 are scans, read by eye into `tx_tabc_scans.csv`. Parser: `src/closecalls/votes/tx_tabc.py`.

**Result and threshold.** The commission's own "passed" or "failed". More than half of the votes cast, always, with no minimum turnout (Texas Constitution, article XVI, section 20(b); Election Code 501.151). A tie changes nothing. No result contradicts its votes.

**Checks.** The number of elections equals the commission's printed count in every whole year that has one. Its separate table of petitions for 2004 to 2019 has the same elections, dates and results. About 90 questions were compared with county or city records or news: the winner was always the same, and 13 wrong counts were corrected, one by 20 points (a slipped digit), the others by up to 2.3. More like them must remain.

Later the votes were also set beside the commission's [list of places with alcohol sales](extra_second_records.md). It can judge 604 of them. 583 fit the winner given here, and for the other 21 the commission's own report has the same winner as this list.

**What is missing or weak.**
- 38 elections of the commission's year 2017. The copy of the report that this list was read from is cut short. A whole one, from the University of North Texas's digital library, had lain on our disk since 22 December. Only on 26 December did a reader notice that it has all 53 elections (49 passed, 4 failed). The list was fixed by then and stays as it is. At least five of the 38 were close.
- About 450 elections of 1970 to 1993. The State Library's web archive has them, but stops programs after a dozen files. What is lost does not depend on the result: of the 121 votes to allow sales that survive in the cut years 54 passed, and the whole years' printed results would give 53.
- A few failures never reached the commission. On 28 election days Collin County's own results show one (Melissa, May 2007), against 7 failures and 35 passes that did. St. Paul, May 2013, is another.
- 89 of 90 votes in 2019 to 2021 passed; the commission's petition files agree.
- A city's own vote outranks its precinct's and its county's. Justice precincts are not governments and are never linked.

**Terms.** Public state records; the commission's site sets no limit on reuse. About 1,150 of the 1,345 votes were read from copies at Common Crawl, whose own terms of use also apply.
