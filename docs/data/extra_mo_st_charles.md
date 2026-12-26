# St. Charles County, Missouri (suburbs of St. Louis): local taxes, bonds and fees of 2006 to 2014

**What.** Votes on taxes, bonds and fees of the county, its cities, its school districts and its fire and ambulance districts.

**Where.** `src/closecalls/extra/mo_st_charles.py`. `mo_st_charles_files.csv` beside it lists the 21 reports with their addresses, and `mo_st_charles_votes.csv` holds one line for each question. The list is `data/extra/votes/mo_st_charles.csv.gz`.

**Files.** The county's election authority keeps its official reports at https://sccmo.org/Archive.aspx?AMID=50, from April 2006 to today. Until 2013 they print what was asked ("Borrow $15,000,000 for construction"), and often the share needed and "passed" or "failed". Since 2014 they print names only ("PROP S").

**Threshold.** Taxes and fees: more than half, as the reports say. Revenue bonds: more than half (Missouri Constitution, Article VI, section 27, https://www.sos.mo.gov/CMSImages/Publications/CurrentMissouriConstitution.pdf, and Revised Statutes 250.070, https://revisor.mo.gov/main/OneSection.aspx?section=250.070). General obligation bonds: four sevenths, that is 57.14%, at the April election and at the August and November elections of even years (Article VI, section 26). For three bonds the reports say something else, and there we followed the law. For the school bonds of Fort Zumwalt of April 2013 the report says "simple majority"; they had 64.1%. For the revenue bonds of St. Peters of November 2006 and of Wentzville of November 2008 the reports ask four sevenths; both had more than 70%. All three passed either way.

**Result.** 70 votes, none refused, 4 April 2006 to 4 November 2014, 27 governments. 63 are taxes or bonds: 29 bonds, 22 property taxes, 9 sales taxes, 3 taxes on hotels and businesses. The other 7 are fees for sewers, for repairs of sewer and water lines and for permits; we do not count them as taxes. 49 of the 63 are votes of the county, its cities and its school districts, all linked and all within the county. 14 of these are within five points of the line, 8 within two. 12 of the 49 lost, and 29% of all 70.

**Checks.**
- All counts were typed in by eye. `load()` tests each count against the printed share of yes, and the result against the printed "passed" or "failed" where there is one. All 70 fit.
- Every question of the reports of April 2006 to November 2014 was read. Defeats are not missing: the reports list every contest of the day. The county's list of reports names six more election days in these years: four whose reports print only names (April 2008, August 2012, April and August 2014), one with a tax of the schools of Washington alone (February 2007) and one for a state senator (September 2007).
- Two counts are misprinted, and the printed total and share tell the right ones: Lake St. Louis, April 2012, proposition 2, 886 yes (printed 866), and West Alton, April 2013, 52 yes (printed 42).
- The rate of Cottleville's sales tax of April 2013 is printed as "one-half of 0.5%". We read one half of 1%, the most that the law allows for storm water and parks (Revised Statutes 644.032). Nothing else depends on it.
- A second reader read all reports again on 26 December 2026 and typed the 104 local questions that are not annexations, without looking at the table. All 65 votes that were there had the right day, place, counts and share. Five had been missed or wrongly left out: three bond questions of St. Peters of November 2006, a permit fee of Cottleville of April 2007 and the sales tax of West Alton. All five passed. The share needed was wrong for one vote, the revenue bonds of Wentzville. All of this is fixed.

**What was left out.** Whoever won:
- Every question for which the report prints only a name: 6 of April 2008 (a scan of names and counts), 3 of August 2012, and nearly all since 2014, about 165 of them.
- Votes of governments that reach into other counties: the schools of Washington and the East Central college, which lie mostly in Franklin County, and the city of Foristell, a third of whose people live in Warren County.
- Votes of a few houses on a road or sewer of their own (neighborhood improvement districts), and annexations, charters, terms of office and advisory questions.

**What to watch.** The words are short. For 17 of the 49 nothing says whether the tax was new. The counts include the provisional votes where the report adds them.

**Second record.** Missouri's State Auditor keeps a [register](https://auditor.mo.gov/Bonds/Index) of the general obligation bonds that local governments have issued since 1999. It has no bonds that are paid from revenue, and no defeats. The page of a bond
names the day of the election and the votes, unless the bond only replaces an older one. We read the pages of 270 bonds, and 183 of them name a vote. They are the bonds that a government in our three Missouri lists registered within three years after one of its
bond votes, won or lost, and nine more that we looked up for single votes (`src/closecalls/extra/mo_auditor_bonds.py`). The [pairs](../../data/extra/second_source/mo_lists_vs_auditor.csv) and a [note](../../data/extra/second_source/mo_lists_vs_auditor_traced.csv)
on who was right where the counts differ are in the repository. In this list 20 bonds that needed more than half passed. The register has 19 of them, 14 with
the very same counts and five with up to ten votes more or fewer. There ours are right: the county's paper has provisional votes that the register lacks, or the register is one vote off. The one without a page is the aquatic center of the city of St. Charles of August 2008. 6 lost, and the register has none of them.

**Terms.** Official election results on a county's own site. Its robots file lets programs in, and nothing found there forbids passing the counts on.
