# New Mexico: county questions, 2004 to 2012

**What.** Questions that counties put to their voters at the general elections of 2004 to 2012: bonds, sales taxes (New Mexico calls them gross receipts taxes), hospital taxes, and changes to the
charter of Los Alamos. Four questions of the city of Albuquerque are here too. The study's own list for New Mexico starts in November 2014.

**Where.** The Secretary of State's [statistics database](https://electionstats.sos.nm.gov). `src/closecalls/extra/nm_older.py` downloads two files with the questions, and for each question its table by
county, which has the votes. The list is `data/extra/votes/nm_older.csv.gz`.

**Result.** 125 questions: 111 of 20 counties and 4 of the city of Albuquerque, all linked, and 10 of flood control and transit authorities. 82 are new taxes and bonds of a county or the city. 14 of
these came within five points of the line, 8 within two, and 12 lost.

**Labels.** The database gives only a heading of a few words, such as "Public Safety Bond Question", and for 18 questions no words at all. `nm_older_labels.csv` says for each question what it is, and why
where the heading does not say it. For 24 of the 82 taxes and bonds the purpose is not known. For 33 taxes nobody says whether they were new. They count as new, as in the study. Three questions of
Santa Fe County from 2004, on roads, water and fire protection, are filed as other: they are probably bonds, but the headings do not say so.

**Threshold.** More than half, for county debt and for county taxes. The laws are named in the card of the study's list, [`votes_nm_sos.md`](votes_nm_sos.md).

**Checks.**
- The files with the questions have counts too, but in 40 of 117 questions these are not whole, or have the votes of other places in them. For Bernalillo County in 2010 they hold only the early
  votes. The first version of this list used them. Now all counts come from the tables by county. For ten questions where the two differ, the question's own page was opened. It agrees with the
  table by county each time.
- For 30 questions the votes were added up again from the precincts. The sums agree with the tables by county, apart from 15 votes at most in precincts so small that the database hides the counts.
- The questions of 2004 are filed under the state in the database. The first version missed 23 of them, which are 32 votes.
- The study's list of park votes has one of them (Santa Fe County's bond of November 2008, 44,054 to 21,728), with the same counts.

**What is missing.** Questions of cities, towns and school districts, which voted on other days until 2018. One question is left out: its heading, on liquor licenses, does not say what a yes does.

**Terms.** Public election records. The robots file turns away crawlers that gather text for training models and lets other programs in.
