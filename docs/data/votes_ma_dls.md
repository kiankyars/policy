# Massachusetts votes on property tax limits, state revenue department (`ma_dls`)

**What.** Town and city votes to go past Proposition 2½, the state's cap on property taxes. 11,837 questions in 333 towns and cities: 4,764 overrides, which raise the cap for good (42% passed); 5,437 debt exclusions, which lift it for the life of a loan (89%); 1,612 capital exclusions, which lift it for a year (62%); and 24 votes to lower it. 1,158 were decided within 2 points of the line, 2,769 within 5.

**Years.** 14 February 1982 to 11 December 2026.

**Where.** The Division of Local Services of the Department of Revenue, [public Excel exports](https://dlsgateway.dor.state.ma.us/reports/rdPage.aspx?rdReport=Votes.Prop2_5.OverrideUnderride) of its reports on votes.

**Threshold.** More than half of those voting on the question.

**Result.** The department's own win or loss. It contradicts the counts once, and that row is left out.

**The list loses defeats, so most of it is not used.** On state election days the Secretary of the Commonwealth's results site is complete. There the department's list has 131 of 150 wins but only 56 of 131 defeats. Nothing completes it for town elections in spring, where most of these votes are held. A list that forgets losers cannot support a comparison of narrow winners with narrow losers. So:
- votes on state election days are used, together with the ones from the state's site (`ma_sos_overrides`);
- town elections are set aside, apart from the towns whose own records were read (`ma_local`), and appear only in one robustness row;
- debt exclusions at town elections fail even the simplest test: 223 of 331 close days passed, and wins jump at the line (p = 0.0003).

**What to watch.**
- Before 1992, 85% of the dates are the first of a month: only the month was recorded.
- 255 exact copies are left out, and a town's several questions on one day share one weight.
- Debt exclusions carry no amount.

**Names.** Seven titles named private people. The names were cut after the ids were made, so the id no longer follows from the title there.

**Terms.** Public state records; no restrictions stated.
