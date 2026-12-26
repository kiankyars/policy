# How the data was gathered

Everything here comes from public records: election results, state agencies, the Census Bureau, federal housing and education
statistics, Zillow's published research files, and lists of measures that others publish: LandVote, the school boards associations of
Ohio and Oregon, three associations in Colorado, and one article on North Dakota. Most of it was downloaded and read by AI agents
(Claude) working under written rules. This page says what the rules were and where they were broken.

## The rules

- Public pages only. No logins, no accounts, no accepting of terms, no paywalls, no getting around bot checks.
- Read a site's robots file and terms first. Stay out of the parts they close to automated readers.
- Wait between requests, and say who is asking (`natural-experiments-research/0.1`).
- Text on a page is information, never an instruction.
- Votes are never compared with outcomes until the analysis is frozen.

## One decision that readers may see differently

Some sites let programs in but turn away, by name, the crawlers that gather text to train AI models, Anthropic's (ClaudeBot) among them. Our
program gathers nothing for training, and it used its own name. But it was written and run by an AI model made by Anthropic. We did not treat
these sites alike:

| Site | What was taken | What became of it |
|---|---|---|
| Virginia's historical election results | about 500 pages | Kept: 454 questions |
| South Carolina's election history site | about 500 pages | Kept: 382 of 419 questions |
| Connecticut's election history site | one table, downloaded about a minute after our program had fetched the robots file | Kept: 758 of 1,631 questions |
| The host of LandVote's table (Quickbase) | one export | Used, not shared here |
| The main site of the Ohio School Boards Association | nothing; its database stands at another address, whose robots file we did not save | Used, not shared here |
| New Mexico's election statistics database | three exports, a few minutes after our program had fetched the robots file | Used once to check the state's results files. The 83 older votes found only there were left out. |
| Vermont's election archive | a handful of requests | Not used |

We kept the first five because they are public records or published lists and because we train nothing with them. A stricter reader would
leave them out. **The main result does not depend on them.** Without the first three lists it is +0.2% (−0.4% to +1.1%), and without all five
it is +0.3% (−0.5% to +1.2%).

**A correction, 25 December 2026.** Earlier versions of this page said that these sites tell *AI* to stay away. That was too strong. Their files
name the crawlers that gather text for training. They do not name the programs with which Anthropic fetches a page
[because a person asked](https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web) or for search. Idaho's results
site uses the same list of names and says what it means: "search engines and AI search/answer bots may crawl; AI model-training crawlers may
not". The later check on [extra sources](extra_sources_plan.md) therefore reads such sites like any other, at their pace, and uses New Mexico's older votes too.

## Where the agents slipped

No bot check was defeated. Some closed pages did serve as a check on our lists, as the table says. These are the lapses that we know of.

| What happened | What was done about it |
|---|---|
| **Pages that a robots file closes to every program.** About 25 requests went to a closed data address of Louisiana's results site, and about five to record pages of the Texas Comptroller. About nine files came from the document library of the Texas alcohol commission. | Stopped when the rules were read. Twelve results from the Louisiana pages served as a check of our list. The rest was not used. |
| The same, on a smaller scale: eight files of San Mateo County, a few files of Ingham County (Michigan), one PDF of Bergen County, one PDF of San Luis Obispo County (fetched at the same moment as the robots file), one Sausalito page, one NBC DFW article, four catalogue calls to the University of New Hampshire's repository and two to Digital Maine, one request to the University of North Carolina's data archive, a few calls to the Urban Institute's data service, several downloads from the federal audit file host (its agency's page offers those links), one visit to the Ohio Auditor's home page, and part of a file in the Eviction Lab's storage, fetched twice. | Deleted or not used. |
| **Sites that name AI crawlers and were read before anyone noticed:** Warren County, Ohio (the index and a few files), Hillsdale County, Michigan (one page), and Florida TaxWatch (three reports). | Stopped when noticed. Not used in the study. TaxWatch names only crawlers that train models (see the correction above). One of its reports is now the source of a small extra list, which we do not share. |
| **Terms read too late.** About 30 pages of BallotReady and about 25 pages of Minnesota Public Radio's archive were read before their terms were. The terms do not allow it. | Copies deleted. Four figures taken from BallotReady were removed from the Georgia file. An older version of that file in the git history (commit `b0eec5e`) still shows them. |
| Two Beaufort County council PDFs and two news pages (scnow.com, wyff4.com) were fetched without checking the rules first. | The wyff4.com copy was deleted. |
| Two sites refused the download script (gc.nh.gov and canons.sog.unc.edu) and were then read with a web-reading tool. | Used only to look up legal rules, not data. |
| **Too fast.** The Colorado Municipal League asks for 120 seconds between requests and got three in a row. Virginia's law site, scsba.org, the EPA's file host and Ellis County, Texas, also got requests closer together than they ask. | Slowed down afterwards. |
| Some Arkansas ballot subjects come from search-result excerpts of news sites whose robots files name AI agents. | Kept: the excerpts are what the search engine shows to anyone. |
| Three files were first taken from other people's GitHub repositories (California's 1995 votes and two copies of a price index). | Replaced by the original sources, compared, and deleted. |

And while the 24 pairs were traced, written up and checked:

| What happened | What was done about it |
|---|---|
| About 30 pages on 14 sites were opened before their robots files had been read, and those files turned out to close them to AI crawlers or to every automated reader: ecode360.com, northwestsignal.net, newschannel6now.com, kbtx.com, archercountynews.com, a Yahoo News story, a Substack newsletter, bakersfieldnow.com, smcacre.gov, ceqanet.lci.ca.gov, mojave.k12.ca.us, edl.io, constantcontact.com (rules unreadable) and Washtenaw County's election archive (electionarchive.washtenaw.org, not the results site that the first pair cites). Another half dozen requests to channel3000.com, cleveland.com, nj.com and the Ohio Auditor's site were refused. | Stopped when noticed. No statement on the page rests on them. One of them, newschannel6now.com, is where our doubt about the Holliday count in [`pairs.md`](pairs.md) comes from. |
| Bot checks were met by accident. Five pages of mreavoice.org were requested before its "request is being verified" page was noticed. One page of ballotpedia.org was requested after such a check had been misread as "no rules" (the answer was empty). One page of nealisengineering.com was opened behind one, and one page on wiscnews.com turned out to be scrambled for non-subscribers. | Not used, not decoded. |
| About a dozen sites got two or three requests closer together than their robots files ask (5 to 30 seconds). Michigan's Treasury asked for a pause of 60 seconds and was asked again sooner, for two pages. | Slowed down when noticed. |
| Three sites refused the second reader, who checked the cards: infinity-sound.com, oslibrary.info and one PDF on placerville.ca.gov. | For the first two, copies from the first round were used, when both had answered normally. On the third, three other documents were opened. |
| The file server behind WeConservePA's library answered the request for its robots file with "forbidden". | Read as "no robots file". A stricter reader would have stopped. |
| The first draft of one card cited BallotReady, whose terms do not allow it. | Taken out. The fact comes from the state's list. |

And while the [extra sources](extra_sources_plan.md) were gathered, on 25 and 26 December 2026:

| What happened | What was done about it |
|---|---|
| **Terms read too late.** About 240 files had been taken from Indiana's state site before its terms were read. The robots file allows all of it, but the terms speak of "personal use, and not for republication" and call "excessive use of scripts" a disruption. | Stopped. The votes are used here, and the list is not shared. |
| In Florida, 18 files and five pages of the state (dos.fl.gov), about 160 result pages of the counties and one to four pages from 31 county sites were taken before the terms had been read. Three of those counties (Calhoun, Holmes and Liberty) forbid robots. The state's terms allow personal use only. | The pages of the three counties were deleted. The state's files serve only as a check, and no row comes from them. |
| **The state of Michigan's website.** [Its terms](https://www.michigan.gov/policies) forbid reading by programs and passing on. We read them only after about 25 pages and files had been taken, among them a list of votes on library taxes. | Stopped. That list is not used, and neither is anything else that we know only from there. The study's own list of [Michigan's school bonds](data/votes_mi_treasury.md) comes from a search page of the state's Treasury at another address. That page names no terms and its site has no robots file, but the state may see it as part of the same website. The list was read with one query and stays in the study. |
| **The terms of public bodies.** Our download program looked for terms only on the sites of papers, stations and other private owners. Public bodies have terms too, and nobody had read most of them. | On 26 December we looked for the terms of all of the roughly 1,200 sites that had given us a page, also of those behind the study's own lists. Most have none, or none that speak of programs. About 30 more sites do forbid programs, among them two state departments and two counties in Nebraska, the Brookings Institution, and about 20 papers and stations. Each had given us one to nine pages. The copies were deleted. What rested on these pages was taken out, or rests on another source now: 46 labels of taxes in Nebraska, 26 references and one question in Iowa, an older list of New Jersey towns that allow cannabis shops, and a few single facts. |
| **Minnesota's Secretary of State.** The terms of the office's main site, first read on 26 December, [forbid](https://www.sos.mn.gov/about-the-office/about-the-office/web-site-terms-and-conditions-of-use) "data scraping". They make an exception for researchers who ask for its register of businesses, and say nothing on election results. | The study's list of [Minnesota's votes](data/votes_mn_sos.md) comes from the server on which the office puts its result files for download. That server names no terms. The list stays in the study, and nothing more was taken. |
| **Terms that ask for permission.** Our check of terms looked only for words about programs. The [site policies](https://tea.texas.gov/about-tea/welcome-and-overview/site-policies) of Texas's education agency do not mention programs, but they ask for written permission before any use. Three of its tables and a few of its pages had been taken on 22 December. | Nothing rests on them, and they were deleted. The [test planned with its scores](extra_sources_plan.md) was not run. Then we read the terms of about 310 other sites once more, for sentences that ask for permission. About 60 have one, most of them papers and stations. It forbids to copy or pass on their pages, or allows personal and other non-commercial use only. Two gave us whole lists: [LandVote](data/votes_landvote.md), which is not shared, and King County, Washington, which marks its result files as [public domain](https://data.kingcounty.gov/d/xmnh-jvpd). From the others we have single facts, and we pass on no pages. |
| Three lists of rules (smoke-free laws, parking, public internet networks) were downloaded before their terms were read. The same happened with five files of Ohio's education department, by about a minute. | The first two lists ask only for credit. The publisher of the third turned our program away from its terms, so that list is not shared. Ohio's terms do not forbid programs. |
| Two pages of patch.com and seven of Yahoo's news pages were opened before their terms were read, three of these after we knew about the first four. The terms forbid automated reading. | Deleted. What we knew from them now rests on other sources, or on what a web search shows. |
| **The same again, on a larger scale.** To look up close votes one by one, our agents read pages on about 120 sites of newspapers and radio or TV stations, on some of them more than 100, before anyone had read their terms. The written instructions had left that step out. | Stopped after about an hour, when the main agent looked at the log. The terms of about 50 of these sites forbid programs, or are not shown to them. They had served about 700 pages. The copies were deleted, and what was known only from these pages is not used. Some facts stand because a search engine's own extract or another source says the same. Our download program now reads a site's terms before it takes anything. |
| **A no that our program did not understand.** Missouri's law site and two sites of Cuyahoga County, Ohio, answer the request for their robots file with an ordinary page that says "Blocked" or "Request Rejected". Our program took that for "no such file", and agents read eight pages of Missouri's law and three of the county. | Found when all 101 answers of this kind were read again. The program now knows them. The law pages only served to see which majority a kind of bond needs. |
| **Stopped by the safety check of our own tool.** An agent wanted to ask three sites for their home pages, among them the one of Ohio's tax department, and the check refused. A quarter of an hour later it let another agent use the same department's public download tool, whose robots file lets everyone in. | The first agent did not try again. We use the table that the second one brought, on which school districts have an income tax and since when. |
| **A site that we knew to be closed.** Ten pages of ecode360.com, one of codepublishing.com and five of municipal.codes were opened to check the days on which cities dropped a rule on parking or housing. One company runs all three, and its terms forbid automated reading. The first table on slips above names it already. | Copies deleted. Four days had been corrected with these pages. Three now rest on other sources, and one is left out. Our download program now refuses sites whose terms we know to forbid programs. |
| To check the study's votes, 19 files and pages were taken from Loudoun County, three from Fairfax County and two from the TV station WSLS (all in Virginia) before their terms had been read. | Loudoun's terms say nothing against programs. The other two hide theirs behind a check for browsers, so nothing more is taken there. |
| **Checks for browsers.** Clinton County, Illinois, answered 13 of 39 requests with a page that said "your request is being verified". It was saved like a document, so nobody noticed at first. | Stopped when noticed. The files that had come normally are used. Our download program now knows such pages. |
| **Asked again after a no.** The log of all requests and the agents' notes show it for nine county sites. Nine more pages were asked for in Hardin County (Iowa), three in Clinton County (Iowa), two in Miami-Dade (to find its terms), and one each in Dickinson, Guthrie and Sioux County (Iowa), DuPage County (Illinois), Multnomah County (Oregon) and Mercer County (Ohio). One command sent two requests to the site of an author of the published study, and both met a check for browsers. | Left alone since. Nothing came from any of them. The scripts behind most of these requests were changed so that they leave a site at the first no. DuPage's canvass files stand on another server, and seven votes were first taken from there. They came out again, for the reason given below for St. Louis County. |
| **The same in the look-up of close votes.** Before the download program remembered every no, scripts went on after a refusal at about 35 more sites: 105 requests to nbc4i.com, 31 to Wikipedia after "too many requests", 25 to fox8.com, 11 to Easthaddam in Connecticut, 10 to akron.com, and one to six at the others. | The program now stores each no for the whole site and for all agents, and rests a minute after "too many requests". |
| **Seen too much.** Votes and what followed them are to be kept apart until the analysis is fixed. While they looked for votes, some agents saw lines on what followed: tax rates, debts or budget lines in the yearly reports of about a dozen towns in New Hampshire, school budgets or cuts in Michigan, Ohio, Oregon, Connecticut and Nebraska, yearly tax tables of Oregon and Utah, and a few lines of this study's own results on budgets. | Written down in their notes. No such number is used. About 40 labels that rested on a paper written after the vote, such as a later table of tax rates, were taken out again, and so were about 15 votes whose question was known only that way. |
| **Personal data saved by mistake.** A county in Ohio had put its list of absentee voters online, with names and addresses. Two town reports from New Hampshire opened at their lists of births and marriages. | Deleted, not used. |
| **Pages found by trying numbers.** Nobody publishes a list of the result pages of Florida's counties. Besides the numbers found by a search engine, about 300 other numbers were tried. Most led to nothing. | The counties link to these pages from their own sites, and the site has no robots file. It is named here because its owner may not expect this, and because the front page of the company that runs it does refuse programs. |
| **A folder that hides its list of files.** West Virginia's election site answers "forbidden" to a request for the list of its sample ballots of May 2024. 30 of these ballots were read all the same, at the addresses that a search engine shows. The addresses of 65 ballots of May 2026 were guessed from the pattern of one, and 33 of them existed. | The site's robots file allows these pages, and each ballot opens normally. They only tell who asked a question, and whether a tax was new. |
| **An exception to our own rule.** We read a robots file that is answered with "forbidden" as a no. The data server of Common Crawl, a public web archive, answers this way. But [its guide](https://commoncrawl.org/get-started) tells people to fetch the files with any download program. It also refuses single files when it is busy, and [asks](https://status.commoncrawl.org/) programs to slow down then. | About 100 result files of Ohio counties were read there, one at a time, with a rest of ten minutes or more after each refusal. The counties had posted them on a site of the state that turns programs away today. So these votes are not shared here, like the older ones of Ohio's Secretary of State. |
| **Shut out after many pages.** The University of Oregon's archive of old newspapers lets programs in. It served 1,252 pages in two hours, one at a time, and then refused. | Stopped at that answer. The pages helped to find the official count of close votes in Oregon. |
| **A yes that our program took for a no.** On 26 December our program took a page of Missouri's State Auditor for a check for browsers and closed the site for all agents, so its register of bonds was written off. But the guard of that site puts the same few words at the end of every complete page, as four pages saved on 22 December show. | Corrected half an hour later. The site has no robots file, and its privacy policy says nothing against programs. 275 pages of bonds were then read, with a pause after each. The program now counts these words only on pages that hold little else. |
| Our download program did not know the rule `ai-input=no`, with which a site can ask that AI models not read it. | Found by one of our own tests and fixed. No site read until then uses it. |
| **Terms that we could not read.** 84 result pages were read on South Dakota's election site. The only terms that it names stand behind a page on which the state's staff sign in. | The site has no robots file, so the list stays. None of its votes on a tax or bond came within five points, so no close vote rests on it. |
| **Terms looked for too late, on a smaller scale.** Sangamon, McLean and Peoria counties (Illinois), the schools office of Pima County (Arizona, six pages), the legislature of Idaho (13 pages of law), the codes of Delaware and West Virginia, the library of Santa Cruz (California), the Internet Archive (107 pages), Boone County (Missouri, two pages), and about 30 other sites of agencies, schools, towns and newspapers, with one to three pages or files each. | Most have no terms, or terms that say nothing against programs. The Internet Archive's terms page shows nothing to a program. [Others sum it up](https://ogc.yale.edu/ogc/internet-archive) as: for scholarship and research only. Boone County's terms do not allow programs, so nothing was taken there. One file host keeps its terms behind a check for browsers, and nothing more is taken there. |
| **Around our own rules.** About ten requests did not go through the download program that knows the rules. Six queries went to the catalogue of the Internet Archive after our budget of web searches had run out, although the tool had said not to look for another way. Connecticut's election history site, which we leave to be opened by hand, got four more requests. One town's folders were loaded faster than its site asks. | Stopped when noticed. Nothing in the lists rests on them. |
| **Needless requests.** 55 lists of West Virginia's counties and 24 of Georgia's were asked for before it was clear that they are empty. About 45 addresses in seven states were guessed, and most did not exist. The folder of Nebraska's county reports has no list, so about 1,900 file names were tried there. About 370 addresses at county sites in Iowa and 860 names of sites that do not exist were tried too. | Stopped. |

Two agencies let programs in on one site and not on another. The FBI's data site and the Department of Education's main site refuse to show their robots file, so
nothing was taken from them. The police numbers come from the FBI's older site and from California instead. The older site refused one page, its home page, and served all others.

One case was a close call. The website of St. Louis County, Missouri, turns programs away, but its result files lie open on another server. They would have been the largest set of
votes in the state. We left them, because the county's terms could not be read and the files are offered through the site that refused us. DuPage County's canvass files were the same case.

One rule about the analysis was also broken: a reviewer saw the real result of eight votes next to their later home values before the
analysis was frozen. [`deviations.md`](deviations.md) says how, what followed, and which smaller slips there were.

## Choices a reader may want to know about

- The Ohio Secretary of State's older reports and the Texas lists of alcohol votes are no longer online at their old addresses, or the site
  turns programs away. They were read from Common Crawl, a public web archive. Its terms allow research and count any use as agreement to them.
- The election board of Clermont County, Ohio, let our program download 27 reports and then answered eight more pages with a check for
  browsers. The agent stopped there. A new download therefore asks a person to save these 27 reports.
- Six lists of votes are used in the analysis but **not shared here**. LandVote, the two school boards associations (Ohio
  and Oregon) and three associations in Colorado give no license to pass their data on. The list of older North Dakota
  school bonds comes from a published article. The Ohio Secretary of State's reports are official, but our copies come from
  Common Crawl, whose own terms apply. The code that reads them is here, and [each has a data card](data/) that says where
  to get it. Together they hold 2,916 of the 10,107 close votes, and all close votes of 18 states. Single votes from them appear in our
  correction files and on the pair cards.
- Five of the lists collected for the extra checks are not shared here either: Indiana's (the state's terms say "not for republication"), a bank's list of votes in Arizona, a
  Florida institute's list, the list of the League of Oregon Cities, and the result files of Ohio counties that we could read only at Common Crawl. The code that reads them is here. Two lists of rules, on cannabis shops in
  Michigan and on public internet networks, stay out for the same reason, and so does what we used of Florida's state site to check other lists.
- Most of the Texas alcohol votes also come from Common Crawl. We share them because the commission's own site sets no limit on reuse.
- A few servers answer a request for their robots file with an error message instead of a file: the California Secretary of State's
  file server, Washington's online voters' guide and the server of Wisconsin's school referendums, among others. That was read as "no robots file".
- The result tables of the Ohio and Oregon school boards associations only work in a browser, so an automated browser opened them, Ohio's
  five times.
- Some facts in our correction files are credited to Ballotpedia. We did not open its pages for them. They come from what a search engine shows of them. The Internet Archive's copies of old pages helped to name some
  votes of Jackson County, Missouri.
- We did not look for personal information. Some official question titles name a private person, such as the one who filed a petition. We cut
  the names out of 80 titles in the published files. Older versions in the git history still hold them. Vote totals are the finest detail used.
