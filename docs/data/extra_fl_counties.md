# Florida: local questions from the counties' own results pages, 2006 to 2026

**What.** Questions that counties, cities, school districts and special districts put to their voters: taxes, bonds, charters, land and a few on alcohol. The counts are those of the county supervisors of elections.

**Where.** `src/closecalls/extra/fl_counties.py`. `fl_counties_files.csv` beside it lists the 967 elections that were read. `fl_counties_votes.csv` gives, for 409 questions, whose vote it is, what it was about, and new or renewal, all entered by hand. The list is `data/extra/votes/fl_counties.csv.gz`.

**Files.** 939 elections come from enr.electionsfl.org, where most counties publish their results on one page per election. 28 elections of Martin County come from Clarity.

**Threshold.** More than half of the votes for bonds, school taxes, county sales taxes, hotel taxes and children's services councils (Florida Statutes 100.281, 1011.73, 212.055, 125.0104, 125.901). A tie fails. The three fifths that Florida asks for are for the state constitution only. A city charter may ask for more than half for its own changes. That was not checked and touches only the kind "governance".

**Result.** 1,173 votes, 1,165 kept, from 59 of the 67 counties. 337 are taxes and bonds, 314 of them linked to a government. 47 of these are within five points of the line, 18 within two. 19% of the taxes and bonds lost.

**Checks.**
- 51 rows, 30 of them within five points, were read again on another page of the same site, which prints the votes of every precinct. For 44 rows this page could be read, and the precincts add up exactly to the list every time. The other seven pages are too large to be shown whole, or gone. The place, kind and new or renewal of the 51 rows were read once more by hand and are right.
- Every tax and bond vote within two points was read by itself: place, kind and day are right.
- TaxWatch's list of local tax and bond votes of 2010 to 2020 has 161 of the same votes. No winner differs. For 147 the counts are equal, for eight they differ by a few votes, for six TaxWatch is wrong (see `extra_fl_taxwatch.md`).
- The state's precinct files agree for five votes of Palm Beach and Indian River (2014 and 2016) and differ by a few votes for four of Lake Worth, Delray Beach, South Bay and Polk.
- Defeats are not missing within an election: a page lists every contest with both counts.

**What is missing.**
- Elections. Nobody publishes a list of the pages. Of the 67 counties the list has 5 for November 2010, 6 for 2012, 43 for 2014, 54 for 2016, 53 for 2018, 57 for 2020, 55 for 2022, 62 for 2024 and 38 for 2026. Whether a page was found does not depend on the result of a vote. Osceola, Pinellas and Seminole do not use the site at all. Many county sites forbid automated reading or refused, and were left alone.
- 782 questions whose title does not say what was asked ("Question 3"), and 484 whose title does not say whose vote it was. Most of the latter are judges listed by name only. None of the 782 is known to be a tax or a bond, but some may be.
- 71 votes of districts of a few streets, 28 straw votes, and single cases that the module lists.

**What to watch.**
- The pages give a short title, never the question. The kinds and "new or renewal" of the 409 hand entries rest on the names of the choices, the state's history of county sales taxes, earlier votes and TaxWatch's reports. These labels are the least certain: Collier 2020 and 2024, Miami Shores 2017, Santa Rosa 2019.
- A tax that is replaced at a higher rate is a renewal here: Alachua, Broward and Miami-Dade schools in 2022. Palm Beach schools 2018 is new (one mill after a quarter mill).
- Broward, November 2016: the half cent for transport got 51.1% but did not take effect, because it was tied to a second tax that lost. It is left out.
- Eight pages with votes in this list are headed "unofficial" (Citrus 2014, Clay 2016, Columbia 2020, DeSoto 2014, Indian River 2016, Liberty 2016, St. Lucie 2022, Sumter 2018): 20 votes, six of them taxes. `source_ref` says so.
- The study's list of transit and other votes may hold a few of the same county votes.

**Terms.** Neither site has a robots file or terms of use. The state's site (dos.fl.gov) allows personal, non-commercial use only: its files served as a check and are not passed on.
