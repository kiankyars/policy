# New Mexico local ballot questions (`nm_sos`)

**What.** 650 local questions of 183 governments: 266 of school districts, 170 of counties, 167 of towns and cities, 47 of special districts. 19 were decided within 2 points of the line, 52 within 5. 93% passed.

**Years.** 4 November 2014 to 3 November 2026: every November election the state's site holds, and the town elections of March 2022 and March 2026. School districts appear only from November 2019, when their votes moved to November.

**Where.** The Secretary of State's [results site](https://electionresults.sos.nm.gov/), one file per election with the words of each question and its total. Parser: `src/closecalls/votes/nm_sos.py`.

**Threshold.** More than half of the votes for every kind of question here ([constitution](https://sos.nm.gov/wp-content/uploads/2025/01/NM_Constitution_-2025-for-SOS.pdf), article VIII section 2 and article IX sections 10 to 12; [Laws 2019, chapter 212](https://www.nmlegis.gov/Sessions/19%20Regular/final/HB0407.pdf)).

**Result.** Computed. The state's separate statistics database has 556 of the same questions and every one falls on the same side. 18 of the 52 questions within 5 points were compared with newspapers, radio stations, a transport group's list or the district itself, and all agree.

**What to watch.**
- The state also runs a statistics database that goes back further. Its robots file turns away, by name, crawlers that gather text to train AI models, Anthropic's among them, so the study did not use the questions of 2004 to 2012 found only there. The later check on [extra sources](../extra_sources_plan.md) does: see [`extra_nm_older.md`](extra_nm_older.md).
- Special elections held by mail are missing, and they matter here. Of the nine school questions that failed, at least three were asked again by mail within three to nine months: Aztec and Los Lunas lost in November 2023 and passed in March and August 2024; Clovis lost in November 2025 and again in February 2026. So a "failed" tax in this table may have passed soon after.
- Few questions fail, so the table adds little near the line: 22 new or possibly new taxes and bonds of towns, counties and schools within 5 points.
- A school's two-mill tax is asked again every six years. The table calls it a renewal when the words say so or an earlier vote is in the files. 67 of 139 school taxes are "unknown", and most of those probably renew an older one.
- The words are cut after about 500 characters. A few questions of 2014 have no words beyond "Bond question 1".
- The fairness screen drops nothing, but has only 30 close election days to judge by.

**Terms.** Public election records.
