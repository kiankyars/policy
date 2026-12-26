# South Dakota: the state's results site, 2012 to 2026

**What.** Every local question that the Secretary of State's [results site](https://electionresults.sd.gov) shows: 40 questions of 19 cities, towns and school districts. Only 7 are about money: four
votes on school bonds or school taxes, three on city bonds.

**Where.** `src/closecalls/extra/sd_results.py` downloads four pages for each of 20 elections. The list is `data/extra/votes/sd_results.csv.gz`.

**What is missing.** Nearly everything. The site shows a local question only if the town or the school district voted on the same day and together with its county. Most vote on a day of their own.
South Dakota's other files hold no counts: the state's list of taxes above the limit names no votes, and a thesis about them is open to members of its university only.

**Result.** All 40 linked. No tax or bond came within five points of the line. Three of the seven lost.

**Threshold.** Bonds need [60%](https://sdlegislature.gov/Statutes/6-8B-2), so the school bonds of Chamberlain (54%) and the bonds of Mitchell (50.3%) lost. Ordinances, resolutions and tax decisions
that were referred to the voters need more than half.

**Labels.** The source prints the full words of a question, which are long. `sd_results_labels.csv` holds a short version for each. The Brookings school bonds of 2022 are listed as two questions, one for each county, and added
up here. Two questions were dropped: one has no words, the other had 11 voters.

**Terms.** Public election records. The site has no robots file. Its only link to any terms ("Information Accuracy") leads to a page that asks the state's staff to sign in, so we could not read them.
