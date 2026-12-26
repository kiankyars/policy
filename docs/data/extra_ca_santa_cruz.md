# California: every local measure in Santa Cruz County, 1980 to 2022

**What.** Local yes or no questions with votes, from the pages that the county's public library keeps. Few in number, but they go back to 1980 and show the words of every measure.

**Where.** `src/closecalls/extra/ca_santa_cruz.py`. `ca_santa_cruz_labels.csv` beside it says for each of the 342 measures whose vote it was, what it asked, or why it is left out. The list is `data/extra/votes/ca_santa_cruz.csv.gz`.

**Files.** Santa Cruz Public Libraries, "Ballot Measures" (https://www.santacruzpl.org/ballot_measures/), one page for each of 76 election days from 3 June 1980 to 7 June 2022.

**Threshold.** More than half for general taxes, charters and land use. Two thirds for special taxes and bonds. 55% for school bonds under Proposition 39 since 2001. The page prints which one applies. For nine special taxes and bonds it forgets to; there the law decides (California Constitution, articles XIII A, XIII C and XVI; links in `votes/ca_ceda.py`).

**Result.** 299 votes, 280 kept, 36 governments, all that can be linked are linked (234). 147 are taxes and bonds. 106 of them are votes of whole cities, school districts or the county, 24 of these within five points of the line. The study's own California list begins on 28 February 1995. 120 of the votes here are older, 17 of them taxes or bonds of a whole city, school district or the county. The later ones are nearly all in the study already. 25% of all votes lost, 31% of the taxes and bonds.

**Checks.**
- 40 rows, 22 of them taxes and bonds within five points, were compared with the library's page: place, date, counts, line and kind right in 40.
- Every tax and bond was read with its full words, twice. A second program read all 342 measures from the pages: no count and no result differed. The second reading changed three kinds, one amount and the word new or renewal in 12 votes. Two of the three are telephone taxes that had been taken for rules on emergency calls: Santa Cruz in August 2008 (4,745 to 4,944) and Watsonville in November 2008 (5,110 to 5,760).
- 94 votes since 1995 are also in the study's list. The winner is the same in all. The share differs by at most 0.1 points in 89% and never by more than one point. Where it differs, the library had noted a count made before the last ballots were in (November 2002, 2010 and 2014).
- 24 votes since 1990 are also in the State Treasurer's list. All shares agree to the printed decimal but one (Pajaro Valley fire district, November 2002).
- Defeats are not missing: the pages show 87 failed measures of 338 with a result.

**What is missing.** Votes of districts that reach into other counties (27 left out by label, 17 by the checks), because only one county's votes are given. Four measures without a result. Two whose printed result cannot fit the votes (Pacific school district and Measure C, June 1990). Five advisory votes. Three votes in which only a part of the government took part, one that counted only if a state measure failed, and one with the same number for yes and no. Two votes with fewer than 20 ballots. The pages end in June 2022.

**What to watch.** In a few county votes only the voters outside the cities took part, for the tax was to hold only there (such as the telephone tax of November 2008). The study's own list counts them as votes of the county, and so does this one. Three pages carry a day that was no election day (2 June 1997, 4 March 2004, 8 November 2014). The true days are 3 June 1997, 2 March 2004 and 4 November 2014. In November 1994 four cities voted on sharing a county sales tax. These votes are kept as `other`, since the tax itself lost.

**Terms.** The library's robots file allows reading. Its list of policies names no terms for the web site. The counts are public election records.
