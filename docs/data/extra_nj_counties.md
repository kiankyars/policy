# New Jersey: school bonds, extra school taxes and town questions, 2013 to 2026

**What.** Local questions with yes and no votes from the result pages of eight counties. Most are school bonds and extra school taxes.

**Where.** `src/closecalls/extra/nj_counties.py`. `nj_counties_labels.csv` beside it says what each question asked, whose vote it was, the amount, and where that is known from. The list is `data/extra/votes/nj_counties.csv.gz`.

**Files.** Atlantic, Burlington, Cumberland, Essex, Mercer, Ocean, Passaic and Somerset publish their results on pages of one supplier (results.enr.clarityelections.com). For every election there is a file with one line per choice. The other thirteen counties have no list there, an empty one, or only primaries (Warren).

**Labels.** The files name a question but hardly ever say what it asked ("Question No. 1"). The subject comes from the result lists of the New Jersey School Boards Association (59 lines of the label file), from local papers as shown by a search engine (45), from the yearly April vote that a few districts still hold on their school tax (25), and from public notices, board minutes and the counties themselves (15). For nine open space taxes it comes from LandVote, which has them on the same day with the same votes. A question whose subject was not found is left out, and so is one that only asks for an opinion. One question of Burlington County (October 2022) does not even name the place. The county's file with the votes of every precinct shows that it was Mansfield Township. The votes are always the county's.

**Threshold.** More yes than no for every question. School bonds: N.J.S.A. 18A:24-23. Yearly April vote on the school tax: 18A:22-33. Extra school taxes above the state's cap of 2%: 18A:7F-39, as changed in 2010; before that it was 60%, but no vote here is that old. Open space taxes: 40:12-15.7. The law could not be opened on the state's site; the wording for school taxes was read in the printed bill of 2010, the wording for open space in extracts. Montgomery Township (2022) had 50.3% and was allowed to raise its tax.

**Result.** 145 votes, 139 kept, 10 December 2013 to 3 November 2026, 76 governments, all linked. 121 are taxes and bonds: 65 bonds, 20 increases of the school tax above the cap, 17 yearly April school taxes (mechanism `budget`) and 19 open space taxes. 28 of them are within five points of the line, 9 within two. 27% lost; without the April votes 31%.

**Checks.**
- 42 rows were drawn, among them all but one of the 23 within five points. For 34 the county has a second file with the votes of every precinct. The precincts add up to the same yes and no in 33. In the last one (Fairfield 2023, proposal 2) the county hides the precinct votes. The other 8 have no second file any more.
- The School Boards Association reports the result of 52 of the votes. 51 agree. The exception is Montgomery Township 2022: the association has "rejected", the county 3,892 to 3,849. A local paper also reports that it passed, by 42 votes. The association's list was made from first counts.
- All files were read again with a second program. Yes and no votes are equal for all 145 votes. 50 of them have a file with the votes of every precinct that can be read, and there the precincts add up to the same votes.
- The counties list every contest, so no defeat is missing because it was a defeat. But the questions left out lost a little more often: 18 of 46, against 39 of the 139 kept. They are nearly all town questions. Of the bond votes of these counties that the association lists and that are not here (eight, see below), at least three lost. They are missing because the county has no file for that day.

**What is missing.** Ocean's list ends in November 2022 and Mercer's is short. Four files of Passaic answer "not found", among them Wayne's bond vote of March 2024 (lost). Known to be missing: Lawrence in Cumberland, September 2023 (lost); Point Pleasant Beach, December 2023 (lost); Lakehurst and Princeton, November 2023; Lawrence in Mercer, 2025; Hopewell Valley, 2025 (two). Six votes of two districts that reach into another county are refused, because only one county's votes are at hand (Pinelands Regional, three; Watchung Hills Regional, three). 46 local questions are left out. At least seven only asked for an opinion (three of Bridgeton and one of Vineland in 2018, Lacey 2021, Barnegat 2022, Warren 2026). Of the other 39 it is not known what they asked. Seven of those are within five points of the line: Barnegat and Long Beach 2016, Maurice River 2017, the other one of Vineland 2018, Deerfield 2022, Lawrence in Cumberland 2023 and Downe 2025.

**What to watch.**
- The study already has 18 of the 19 open space taxes from LandVote, all but Rocky Hill 2018. For Hamilton in Atlantic County (2021) LandVote has two votes more on each side. For Verona 2019 LandVote prints the votes of another question (2,160 to 1,471); the county's figures here are right (2,222 to 1,392).
- Nutley 2018, Verona 2019, Cedar Grove 2026 and Branchburg 2026: the second question only counts if the first one passes.
- Amounts are missing for 12 of the 65 bonds, for all April votes and for the open space taxes, which are set as a rate.
- Two close votes on extra school taxes are for less than $10 a year per resident: Jackson 2018 ($411,611) and Point Pleasant Borough 2018 ($198,000).
- Green Brook 2022 brings back an open space tax that had ended. It counts as new.
- School questions that ask for more tax are lasting increases, except Montclair's first question of March 2026, which is for one year.

**Terms.** The supplier's pages allow robots and state no terms on the results. The counts are public election records.
