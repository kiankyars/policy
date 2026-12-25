# LandVote: conservation and parks votes, all states (`landvote`)

**What.** Local ballot measures that raise money for land conservation and parks, collected by the Trust for Public Land: 2,905 measures in 45 states, 19 April 1988 to 3 November 2026, nearly half of them in New Jersey, Massachusetts, Colorado and Pennsylvania. 261 are within 2 points of the threshold, 643 within 5; 77% passed.

**Where.** The public table behind [landvote.org](https://www.landvote.org). Its web page shows percentages only; the export also has the votes, and those are used. 62 measures have no counts and are left out.

**Result.** The site's own passed or failed. Two were wrong and are corrected from the law: Sandpoint, Idaho (2021, 52.9%, needed 60) and a Washington park district (November 2010, 57.5%, needed 60).

**Threshold.** The site gives it only now and then, in its notes ("60% req."). It was set by state, kind of measure and year from the law, with links in `landvote.py`; the notes and the recorded results agree with it. In Oregon, Washington and Montana a minimum turnout can also apply; votes cancelled for low turnout are left out.

**Amounts.** For bonds the whole bond, also where conservation is only a part of it; for taxes the rate.

**Checks.** Compared with official or independent records in California (73 measures), Massachusetts (186), North Carolina (22), Washington (16) and Georgia (3): no further wrong result, counts equal or within about a point. Yearly totals match the site's own. 60 random titles: no wrong purpose.

**What to watch.**
- The collector is an advocate that helped to run many of these campaigns. In Missouri all 25 measures passed, 8 of them within 5 points, so failures there are probably missing. The fairness screen does not see this because it looks at all states together: test without Missouri.
- The same votes appear in state sources (Massachusetts, North Carolina, Georgia, California and others) and must be counted once, by place and date.
- Titles are the site's summaries, not the ballot's words.

**Terms.** Copyright Trust for Public Land, all rights reserved, with no license to pass the data on; the file is therefore private and stays out of git. Cite as "Trust for Public Land, LandVote, 2026, www.landvote.org". The robots file of the table's host (Quickbase) names Anthropic's training crawler (ClaudeBot) among those it turns away and lets other programs in.
