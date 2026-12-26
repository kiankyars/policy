# Johnson County, Kansas (suburbs of Kansas City): local questions of 1998 to 2026

**What.** Local yes or no questions in Johnson County: sales taxes of cities and of the county, school bonds, school budget limits, city charters and
Sunday liquor sales.

**Where.** The county election office has a page for each election since 1998, https://www.jocoelection.org/events-elections. It holds the official
results and, for most questions, the words of the ballot. Most files are pictures of old web pages. The counts were read from the pictures and stand in
ks_johnson_votes.csv, one line for each question.
Read by `src/closecalls/extra/ks_johnson.py`. The list is `data/extra/votes/ks_johnson.csv.gz`.

**Threshold.** More than half. For sales taxes the law asks for "a majority of the electors of the city voting thereon" (K.S.A. 12-187, as a web
search quotes it from [a bill of 2021](https://www.kslegislature.gov/li_2022/b2021_22/measures/documents/sb21_enrolled.pdf)), and Olathe's ballots of 2013, 2014 and 2023 say the same. The pages of the law on
school bonds turned the program away, so that law was not read. The state's yearly list of school bond elections marks two close ones as passed (51.1%
and 53.2% yes), which fits more than half. The county prints no "passed" or "failed", so the result is computed from the counts.

**Result.** 120 votes, none refused, 10 January 1998 to 3 March 2026. 99 are taxes or bonds: 49 sales taxes, 42 bonds, 7 school or library limits, 1
property tax. 98 of them are linked to a government id (the county's park district is not). 20 came within five points of the line (8 within two).
14.1% of the taxes and bonds lost, and 15.8% of all. The taxes and bonds belong to 22 governments. 61 were new, 29 were renewals, and for 9 it is not
known.

**What was left out.** 31 of the 151 local questions on the county's pages:
- 22 because the county has no words for them, only a name such as "Fairway".
- 5 that probably show only this county's part of a vote (Spring Hill city and schools, voting at the polls).
- 3 votes on closing a school, in which only the voters around that school took part.
- 1 vote of several counties in two states (the culture and stadium tax of 2004).

**Checks.**
- Every count that was used was tested in one of two ways: yes and no add up to the total that the file prints, or the picture was looked at again (60
  rows, among them every close tax or bond that stands in a picture). One wrong digit was found and corrected (Merriam's bond of November 2000: 2,340
  yes, first read as 2,348).
- load() also tests each count against the printed share of yes.
- A second reading with another program read all counts again from the county's files, and the ballot words that the county gives. No count and no kind was
  wrong; one purpose was (Edgerton 2026, now roads). It found two questions that had been missed. They stand on the last two pages of a file of 387 pages
  (5 August 2008): the county's sales tax, 40,574 to 35,541, and a question of Leawood. Every question named on the county's lists of candidates (1998 to
  2016) now stands in the table, but for five of August 2004, for which the county shows no counts.
- The state's list of school bonds that passed since 2016 has six of these votes. It agrees that all six passed. The share of yes differs by 0.14 points
  or less.
- The study's list of park votes has one of them (the park district's bond of 1998), with the same counts.

**Defeats.** The official results list every contest of the day, and 14 of the 99 taxes and bonds lost, so defeats are not missing. Of the 22 questions
without words, 5 lost. No list of passed taxes was used to fill in missing words, for such a list never shows what lost. The one exception is seven
school bonds of 2008 to 2021 (Olathe and De Soto 2008, Gardner Edgerton 2012, De Soto and Spring Hill 2018, Blue Valley 2020, Shawnee Mission 2021):
their kind and amount come from the state's list of passed bonds. No school question that lost since 2008 lacks its words, so this leaves no defeat out.

**Close votes without words.** Five questions within five points of the line have no words at the county. For all five a web search looked for them, whatever
side had won. Four were found and are used, with the kind that the search results give; the pages themselves were not downloaded:
- De Soto schools, November 2006 (4,856 to 4,888): bonds of $105.7 million, from a
  [trade paper's list](https://www.asumag.com/news/article/20839172/november-2006-school-bond-referendum-results) of school bonds that passed and that
  failed. It gives the same gap of 32 votes.
- Johnson County, August 2008 (40,574 to 35,541): the sales tax of 1/4 percent renewed, now for public safety, from
  [public radio](https://www.kcur.org/government/2008-07-28/johnson-county-votes-in-august-on-sales-tax). The tax it replaced was the one for schools
  that ran to the end of 2008.
- Roeland Park, November 2012 (1,735 to 1,771): a sales tax raised by 3/4 percent, from
  [a local paper](https://johnsoncountypost.com/2013/08/13/roeland-park-to-put-sales-tax-hike-up-for-vote-again-this-year-20390/). It gives the same gap of
  36 votes.
- The city of De Soto, March 2020 (618 to 661): bonds of $3.275 million for parks, trails and a sports complex, from
  [the city's page](https://www.desotoks.us/251/Bond-Referendum).

**What is missing.**
- One close vote whose words were not found: Fairway in November 2006 (1,006 to 1,088).
- Elections for which the county shows no counts: five city questions of August 2004, Spring Hill schools in June 2007, Blue Valley schools in January
  2012.
- The Spring Hill school bond of September 2016 is on the state's list, but not on the county's pages.

**What to watch.**
- For 9 sales taxes the words do not say whether the tax was new.
- Overland Park's sales tax of June 2023 (53.4% yes) replaced a tax of 1/8 percent with one of 3/8 percent. It is marked as a renewal.
- Fairway's question of 2014 asked for a bond and for the sales tax that pays it. It is marked as a bond.
- The school votes by mail of Spring Hill and Gardner Edgerton cover the whole district, voters in Miami County included.

**Terms.** Public election records. The county's robots file asks for a pause of two seconds. Its legal page sets no limits on copying results.
