# Washington measures the state's site lacks (`wa_counties`)

**What.** 474 local measures of 154 governments that four counties publish and the Secretary of State's site (`wa_sos`) does not hold: King (May 2008 to August 2016), Pierce (November 2007 to November 2009), Snohomish (November 2007 to March 2009) and Kitsap (September 1998 to February 2013, and February 2026). 48 were decided within 2 points of the line, 131 within 5. 71% passed.

**Years.** 15 September 1998 to 10 February 2026.

**Where.** [King County's open data](https://data.kingcounty.gov) (votes by precinct, added up) and its [page for each measure](https://info.kingcounty.gov/kcelections/Vote/contests/ballotmeasures.aspx); result sheets of [Pierce](https://www.piercecountywa.gov/337/Past-Elections), [Snohomish](https://www.snohomishcountywa.gov/Archive.aspx?AMID=36) and [Kitsap](https://www.kitsap.gov/auditor/Pages/ElectionArchives.aspx) counties. A measure that is also in the state's file appears only there.

**Threshold.** What King and Pierce printed for each measure, otherwise the same rules of law as in `wa_sos`. Before 6 November 2007 every school levy needed 60%.

**Result.** Official for 39 (Kitsap's older pages print PASSED or FAILED, and the state school office lists some), computed from the counts for the rest. None contradicts the counts. King's own index of measures since 2009 agrees on every election day. Four Kitsap elections were compared with the local newspaper and agree.

**What to watch.**
- Kitsap prints names too short for rules ("Port Orchard Prop 1"), so the government and the kind of question were read by hand from result pages and sample ballots and stand in `src/closecalls/votes/wa_kitsap.csv`. The vote counts of three questions of 2001 were typed from scans.
- 29 questions, won or lost, are left out because no source says what they needed. Most are fire district and city questions of 1998-2000 and 2007-2009.
- King County's page often calls a levy new without saying whether it follows an expiring one. 195 are marked "unknown".
- The fairness screen drops nothing.
- Three questions of February and March 2008 are left out because the results of the county with most of their voters are missing.

**Terms.** Public election records.
