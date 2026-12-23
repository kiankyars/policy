# Massachusetts: tax-cap votes missing from the revenue department's file (ma_sos_overrides)

**What.** 93 votes in 61 towns, 1984 to 2026: 73 on lifting the state tax cap to repay a loan, 19 on a yearly tax
increase, 1 on a tax cut. These are the votes on November state ballots that `ma_dls` does not have.

**Why it matters.** The state's results site lists every local question on a state ballot, so it can test `ma_dls`,
which probably depends on towns reporting their own votes (not verified). On those days `ma_dls` has 131 of 150 wins but only 56 of 131 defeats. The gap is worst for
loan votes before 2001 (57 of 66 wins, 1 of 37 defeats). It has not gone away: since 2006, among votes within 5 points,
the file has 17 of 18 wins and 20 of 29 defeats. Where both sources have a vote, all 181 results agree.

**Where.** electionstats.state.ma.us, one page per question. None exist for 2016 and 2020.
**Result.** Computed from the counts. **Threshold.** More yes than no (General Laws chapter 59, section 21C).

**How to use.** Join these rows to `ma_dls` first: together the two are complete for state election days. Never use them
alone. They are mostly defeats, and the fairness screen lets them through only because each block is small.

**What to watch.** Most votes in `ma_dls` were held at spring town elections, which no other list covers. The gap is
probably there too: since 2005, loan votes within 2 points at town elections split 114 won to 66 lost, a split that
chance alone gives about once in 2,300 tries. Votes on lasting tax increases do not show this. All 93 purposes were read
by hand and 21 corrected.

**Terms.** Government election records.
