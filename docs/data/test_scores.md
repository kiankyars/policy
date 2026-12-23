# School test scores (`test_scores`): not built

There is no `test_scores.parquet`. The source asks for something only a person can give: an email address and agreement to its terms.

**What it would be.** The [Stanford Education Data Archive](https://edopportunity.org/trends/data/) (SEDA), run by the Educational Opportunity
Project: average scores in maths and reading, grades 3 to 8, by district and year, 2008-09 to 2024-25. Nothing for 2020 and 2021.

**The terms.** The download page says: "Enter your email to access the data. By doing so, you accept the terms of our Data Use Agreement above, and
you will be subscribed to our newsletter". The agreement rules out commercial use and publishing the data files, in full or in part, without
permission, and can be withdrawn. The copies in Stanford's library ([2025 release](https://purl.stanford.edu/np279jm6134)) have no form but
name the same agreement. A panel made from the files holds part of them, so it has to stay out of any public repository.

**To build it**
1. Someone reads the agreement, accepts it, and downloads the *administrative district*, *annual*, *GCS scale* files.
2. Put the CSV files in `data/raw/seda/` (git-ignored) and run `python -m closecalls.outcomes.schools build`.

The result has one row per district, year and subject (`pooled`, `math`, `reading`): `score` averaged over grades 3-8, its standard error `score_se`, `tests`
and `file`. `year` is the autumn, as in the other school panels. The reader has only been tried on a made-up file with SEDA's column names.
Check three districts against SEDA's website before using it.

**Can years before and after the pandemic be compared?** Only with care ([method](https://edopportunity.org/trends/methods/)).
- *The scale joins.* State results are placed on the scale of the national NAEP test and then turned into school grades: one unit is about
  one year of learning. SEDA calls the estimates "comparable across states, grades, and years".
- *The sources do not.* 2009-2019 rests on restricted federal files with every school in them. 2022-2025 rests on what states publish, where small groups are
  hidden, so small districts drop out or become less exact.
- SEDA itself estimates the two periods "separately ... because of the educational disruptions occurring as part of the COVID-19 pandemic and because of the
  two-year break in the source data". The 2025 link to NAEP is a projection until the 2026 results are out.
- So a change across 2020-21 mixes the vote, the pandemic and the new source. Safest is to stay inside one period, or to compare only
  districts of the same state and size that appear in both.

**Open stand-in, not built.** The federal EDFacts files (in the Urban Institute's portal, 2009-2018 and 2020) give the share of pupils who
pass. Each state sets its own test and pass mark and changes them, so they only compare districts within one state and year.
