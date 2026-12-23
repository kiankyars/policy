# Massachusetts: local questions on state ballots, except tax-cap votes (ma_local)

**What.** 1,920 votes by 351 cities and towns and 13 counties, on the ballots of 27 November state elections, 1970 to 2026
(nothing for 2016 and 2020). 1,646 are about liquor licenses, 1,404 of them from one
day in 1970 when every town voted on four questions. 110 add or raise a property tax surcharge (88 first votes on the
Community Preservation Act, 6 increases, 15 towns on the 1998 Cape Cod land fund, 1 water fund). The rest are charters,
fluoride, race tracks, five bonds and one marijuana question.

**Where.** The state's results site, electionstats.state.ma.us, for 1972 and 1976 on. For 1970 and 1974, which the site
lacks, the state's printed "Election Statistics" scanned on archive.org, copied into `ma_local_books.csv`.

**Result.** Computed from the counts. **Threshold.** More yes than no, set by state law for each kind of question (laws
and links in the module). Counties decide on race tracks and county charters. Each town decided on the 1998 land fund.

**Checks.** 337 of 341 web pages add up exactly; four have small misprints. Every 1970 row was tested against the town's
ballot total. The printed books of 1976 and 1978 match the site in full, and about ten votes of 1972 match, one does not
(Wilmington, not close). Of 56 surcharge votes also dated by the state's map office, 55 agree. The other, Pembroke 2006,
has yes and no swapped on the results site and is corrected here. The 109 votes also in LandVote then all have the
same result. 60 random labels were read: none wrong. Votes within 2 points split 29 won, 24 lost (one per
town and day), and the fairness screen drops nothing.

**What to watch.**
- The 110 surcharge votes are nearly all in LandVote too. Use one copy.
- Liquor questions are nested: once all alcohol is allowed (part A), the narrower ones change nothing. 970 such rows say
  "no effect" at the end of the title. 676 rows remain that could matter, 60 of them within 5 points.
- We do not know what each town allowed before 1970, so a 1970 vote may have changed nothing.
- Nobody publishes the votes held at spring town elections, so town votes to ban marijuana shops are missing.
- Left out, with reasons in `ma_local_labels.csv`: 16 questions the state marks as not binding, 13 others that ask an
  opinion or had no clear legal effect, and tax-cap votes.
- Carlisle 1996 (wine and beer, 1,267 to 1,265) was asked again in 2004, so a recount may have changed it.

**Names.** One title named a private person. The name was cut after the ids were made, so the id no longer follows from the title there.

**Terms.** Government election records. The books are in the public domain.
