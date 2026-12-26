# Alabama: county and school votes in the state's precinct files, 2000 to 2026

**What.** Questions that only one county, or one school or fire district, could vote on: school taxes, sales taxes, road bonds, fire fees, hospital taxes, alcohol and local amendments of the state constitution. They were voted on together with a statewide election.

**Where.** `src/closecalls/extra/al_counties.py`. `al_counties_files.csv` beside it lists the 23 files of the Secretary of State. `al_counties_votes.csv` says for each of the 414 questions whose vote it is, what it was about, and new or renewal, all entered by hand. The list is `data/extra/votes/al_counties.csv.gz`.

**How the subject is known.** The files print a short title only ("Proposed Local Amendment Number One"). The subject comes from the state's certified lists of amendments, the sample ballots of the counties, the Legislature's index of local laws and, for a few votes, a newspaper. The column `about` holds it in short.

**Threshold.** More than half of the votes, with one exception. The countywide school tax of one mill under section 269 of the constitution needs three fifths. An amendment that wanted a plain majority lost on 2 November 2010, so the rule holds for all years. Eight votes in the list fall under it. One of them had more than half and lost for that reason only by 0.3 points (Baldwin, March 2016: 59.7%), another one with 51.5% (Elmore, November 2020).

**Result.** 364 votes, 359 kept. 139 are taxes and bonds, 106 of them linked to a government. 20 of these are within five points of the line, 10 within two. 32% of the taxes and bonds lost. The other 33 taxes are fees of fire districts and taxes of small school tax districts, which have no government id. 11 votes are on alcohol, one of them within two points (Blount, November 2012).

**Checks.**
- The printed totals equal the sum over the precincts for every question read. The module stops if one does not.
- The state certified the local amendments of 2020, 2022 and 2024 in another document. 66 of the votes stand in it, all with the same counts.
- The state's results site of 2010 and 2012 has 31 of the votes, from 14 counties that were looked up there: all the same. Madison County's own site has five more, of 2016, 2017 and 2018, three of them school taxes: the same.
- For 43 taxes and bonds (all within five points, and 16 others) the choices were read by eye against the counts: every yes is a yes to the tax.
- 120 of the 139 taxes and bonds have a sample ballot or a certified text on disk. Each of them was read a second time against it: kind, rate or sum, purpose, whose tax it is, new or renewal. The other 19 have none, three of them within five points (Butler 2000, Cullman March 2012, Baldwin March 2016). For these the printed title, the choices and in part a newspaper had to do.
- All state files were searched for local questions by two more programs. They found six that the first had missed: Clarke 2000, Winston 2000 (two), Winston 2014 and Choctaw 2026 are in, Escambia 2014 is left out (see below).
- The state certified 175 local amendments for eleven of the elections. All of them are among the 414 questions.
- Are all votes of a county in its file? For November 2020, 2022, 2024 and 2026 the votes for the two leading candidates for President or Governor were added up over the precincts. In all 67 counties and all four years they equal the state's official count.
- Was the whole county asked? Where the file shows blank votes (251 of the 331 votes of counties and school systems), votes and blanks were held against all ballots cast. Below 97% are only taxes of school districts that are smaller than the county.

**What is missing.**
- Elections. The state has no precinct files for 2006 and 2008, and none for the primaries before 2012 and of 2014. Six counties are missing in March 2012 (Bullock, Butler, DeKalb, Franklin, Hale, Perry) and two in June 2018 (Macon, Wilcox). Votes held on a day of their own (many school taxes) are not in the state's files at all.
- 66 local questions of 2000 and 2002, because the files do not say what they were about. The index of local laws could tell it for some, but it names only amendments that were adopted. Using it here would have added wins and no defeats.
- November 2014: 18 counties sent tables of another kind, without local taxes. So Geneva's sales tax vote of that day is missing. One of these tables has a local amendment (Escambia: may its oil and gas trust lend money to the county), but prints two different totals for it. It is left out. In November 2012 four counties have no file; the results site shows no local question for them.
- 20 questions that only voters outside the cities could answer, because the counts are not those of the whole county. Three of them are taxes or fees (Limestone 2004, Colbert and Lee 2010).
- 18 counts of questions that needed a majority in the city and another in the rest of the county.
- Six questions without a known subject, and Mobile's bonds of November 2016, where the file shows 306 votes against and 93,898 for.
- Four single cases: a tax of Winfield's school district, of which only a part lies in the county; a vote counted in a part of the county only; one given to the voters of Phenix City by mistake; one that was only advice.
- Five school taxes of Huntsville, Madison City and Phenix City, whose districts reach into another county.

**What to watch.**
- A school tax belongs to the school system where the county has only one, and to the county where several systems share it. So "county" rows with purpose "schools" are countywide school taxes.
- Several mills are often renewed on one ballot. Such votes are not independent of one another (Pickens 2012, Lowndes and Madison 2017, DeKalb 2018, Choctaw 2022, Monroe and Marengo 2024).
- Mobile's bonds come back every two years, and the road tax goes on with them: renewal.
- A yes that lowers a tax, forbids one or sets court costs is "other".
- "Unknown" stands where the ballot does not say new or renewal (12 taxes, one of them within five points: Butler, November 2000).
- Baldwin's school taxes of 2016 and 2017 are marked as renewals, but the ballot of 2017 does not say so, and the one of 2016 was not found.
- Baldwin's sales tax for schools of November 2012 is marked as new, because the ballot calls it "additional". It may have followed an older one.
- Two taxes were voted on by a whole county but are paid in a part of it only: the sales tax of Lawrence (March 2016) and the school tax of Henry (November 2026). Both lost by more than ten points.
- The kind of Cherokee's school tax of March 2016 is not certain; most likely it is the one-cent sales tax.

**Terms.** The state's robots file allows the files. The link to its policies does not answer. The Legislature's site has no robots file and shows no terms.
