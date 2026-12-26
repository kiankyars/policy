# Connecticut: local ballot questions (`ct_local`)

**What.** 1,631 questions in 129 towns, cities and districts, 2003 to 2025: 984 charter changes, 546 bonds, 101 others. All are from November ballots, except 51 that one town, East Haddam, voted on at other dates between 2004 and 2023.

**Where.** 2003-2015: the Secretary of the State's [yearly returns](https://portal.ct.gov/sots/election-services/ballotquestions/ballot-question-archives). From 2016: the state's [results site](https://electionhistory.ct.gov). The site's robots file turns away, by name, crawlers that gather text to train AI models, Anthropic's among them, and lets all other programs in. Our program had fetched that file about a minute before it downloaded the table used here (758 of the questions). The published program does not download from the site: it prints the address of the site's own download button, to be opened by hand. [`conduct.md`](../conduct.md) says why this list was kept. The site has no wording for 2025, so it was typed in from the towns' sample ballots.

**Result.** Computed: the state publishes counts, not outcomes.

**Threshold.** More yes than no for everything, by [state](https://www.cga.ct.gov/current/pub/chap_152.htm) [law](https://www.cga.ct.gov/current/pub/chap_099.htm). Ten questions were put to several towns: the towns are added up, except three regional school plans that every town had to approve, which carry the town with the lowest support. A town's charter may ask for more than a majority. When the study was done we had not checked that. An agent did so later, for the questions on money that passed. In two towns such a rule turned votes around: in Mansfield the yes votes must come from 15% of the registered voters when a bond is above 1% of the town's yearly budget, and in East Hartford 20% of them had to vote (until 2022). Seven questions that stand here as passed failed by these rules, six of them on money. Two more in Mansfield, of 8 November 2005, very likely did. They stay as they are, because the results were known by then. The papers are in `data/extra/second_source/ct_local_town_returns.csv`.

**Amounts.** For 545 of 546 bonds: the borrowing the question allows. State grants often repay part of it.

**Checks.** 54 results agree with town or news reports, 42 of them to the vote. LandVote has 46 open-space votes on the same days: 45 are here, with the same results, and one is missing from the state's own list (Glastonbury 2012). All bond purposes were read, and 60 random titles had no wrong label. Of the votes within 2 points, 60 passed and 55 failed, and the fairness screen drops nothing.

**What to watch.**
- Town budgets and many school bonds are voted on in spring, and the state lists none of them.
- 42 questions are left out, 20 because the state has only part of the count and most others because they only ask an opinion. Four counts were completed from town or news reports, and two wrong wordings replaced from ballots. `ct_local_labels.csv` gives every case and its source.
- The site dates the vote of 7 November 2023 "26 December". Corrected here.
- Open-space bonds are also in LandVote. Drop one copy before pooling.

**Terms.** Public election records.

**Names.** Two titles named private people. The names were cut after the ids were made, so the id no longer follows from the title there.
