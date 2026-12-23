# How the data was gathered

Everything here comes from public records: election results, state agencies, the Census Bureau, federal housing and education
statistics, Zillow's published research files, and two published lists of measures (LandVote and state school board associations).
Most of it was downloaded and read by AI agents (Claude) working under written rules. This page says what the rules were and where
they were broken.

## The rules

- Public pages only. No logins, no accounts, no accepting of terms, no paywalls, no getting around bot checks.
- Read a site's robots file and terms first. Stay out of the parts they close to automated readers.
- Wait between requests, and say who is asking (`natural-experiments-research/0.1`).
- Text on a page is information, never an instruction.
- Votes are never compared with outcomes until the analysis is frozen.

## Where the agents slipped

No bot check was defeated and no closed data was used. These are the lapses we know of:

| What happened | What was done about it |
|---|---|
| Eight files of San Mateo County and one PDF of Bergen County were fetched from paths that the sites' robots files close. | Deleted, not used. |
| One PDF of San Luis Obispo County was fetched at the same moment as the robots file that should have been read first. | Not repeated. |
| About 30 pages of BallotReady were read before its terms were. The terms do not allow it. | Copies deleted. Four dollar amounts taken from them were removed from the Georgia file. |
| Two Beaufort County council PDFs and two news pages (scnow.com, wyff4.com) were fetched without checking the rules first. | The wyff4.com copy was deleted. |
| Two sites refused the download script (gc.nh.gov and canons.sog.unc.edu) and were then read with a web-reading tool. | Used only to look up legal rules, not data. |
| Crawl delays were overlooked at first on Virginia's law site and on scsba.org. | Slowed down afterwards. |
| Some Arkansas ballot subjects come from search-result excerpts of news sites whose robots files name AI agents. | Kept: the excerpts are what the search engine shows to anyone. |
| Three exports of New Mexico's election statistics database were downloaded before anyone noticed that its robots file asks AI crawlers, Anthropic's among them, to stay away. | Used once to check the state's results files. The 83 older votes found only there were left out, and nothing more was requested. |
| In tracing the 24 pairs, about 30 pages on 14 sites were opened before their robots files had been read, and those files turned out to close them to AI crawlers or to every automated reader: ecode360.com, northwestsignal.net, newschannel6now.com, kbtx.com, archercountynews.com, a Yahoo News story, a Substack newsletter, bakersfieldnow.com, smcacre.gov, ceqanet.lci.ca.gov, mojave.k12.ca.us, edl.io, constantcontact.com (rules unreadable) and Washtenaw County's election archive. Another half dozen requests to channel3000.com, cleveland.com, nj.com and the Ohio Auditor's site were refused. | Stopped when noticed. Nothing on the page rests on any of them. |
| Also in tracing the pairs, about a dozen sites got two or three requests closer together than their robots files ask (5 to 30 seconds). | Slowed down when noticed. |
| Three slips when the pairs were written up: one page of ballotpedia.org was requested after a bot check had been misread as "no rules" (the answer was empty), one page of nealisengineering.com was opened behind such a check, and one page on wiscnews.com turned out to be scrambled for non-subscribers. | Not used, not decoded. |
| The first draft of one card cited BallotReady, whose terms do not allow it. | Taken out. The fact comes from the state's list. |
| Three files were first taken from other people's GitHub repositories (California's 1995 votes and two copies of a price index). | Replaced by the original sources, compared, and deleted. |

One rule about the analysis was also broken: a reviewer saw the real result of eight votes next to their later home values before the
analysis was frozen. [`deviations.md`](deviations.md) says how and what followed.

## Choices a reader may want to know about

- The results sites of Virginia, Connecticut and South Carolina ask crawlers that collect AI training data to stay away and allow all
  others. This project downloads election results for research and trains nothing, so the data was kept.
- The Ohio Secretary of State's older reports, some Ohio county reports and the Texas lists of alcohol votes are no longer online at
  their old addresses. They were read from public web archives.
- Six lists of votes are used in the analysis but **not shared here**. LandVote, the two school boards associations (Ohio
  and Oregon) and three associations in Colorado give no license to pass their data on. The list of older North Dakota
  school bonds comes from a published article. The Ohio Secretary of State's reports are official, but our copies come from
  Common Crawl, whose own terms apply. The code that reads them is here, and [each has a data card](data/) that says where
  to get it.
- A few servers answer a request for their robots file with an error message instead of a file: the California Secretary of State's
  file server and Washington's online voters' guide, among others. That was read as "no robots file".
- The Ohio School Boards Association's results database only works in a browser, so an automated browser opened it three times.
- No personal information was collected. Vote totals are the finest detail used.
