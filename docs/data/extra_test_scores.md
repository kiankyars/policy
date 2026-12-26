# Test scores of school districts, compared within their state (`test_scores`)

`data/interim/extra_outcomes/test_scores.parquet`: one row per school district and school year, 142,284 rows, 14,147 districts, school years
2009-10 to 2018-19 and 2020-21. 137,964 rows have a `score`. No tests were given in spring 2020.

**Source.** Every state tells the federal government what share of its pupils reached the state's own standard in reading and in math (EDFacts).
We use the copies in the [Urban Institute's Education Data Portal](https://educationdata.urban.org/documentation/school-districts.html). They are
free to use if the source is named (ODC-By 1.0). Enrollment by grade is from the same portal (Common Core of Data). Rebuild with
`python -m closecalls.extra.test_scores fetch|build`. The large files are deleted once they are read. The rows for all pupils stay in `data/raw/extra/edfacts`.

**The measure** was fixed before the data were read ([plan](../extra_sources_plan.md), section 3).
1. The share that reached the standard becomes a normal score: 50% is 0, 84% is 1. Shares below 1% and above 99% count as 1% and 99%.
2. The average of the state's districts in that year is taken off.
3. The rest is divided by the spread between these districts (the standard deviation).
4. Reading and math are averaged.

Average and spread count each district by its pupils tested. So small districts, whose shares jump about by chance, hardly move them. Chance is still in the
spread: 1.4% of its square in the middle state, 8.8% in Vermont, the most. We left it in.

| Column | Meaning |
|---|---|
| `gov_id`, `state` | "S" and the federal number of the district; the state |
| `year` | the autumn of the school year: 2009 is 2009-10 |
| `score` | the measure. 0 is the state's average that year, 1 is one spread above it. Blank if reading or math is missing |
| `score_read`, `score_math` | the same for one subject |
| `tested` | pupils tested, average of the two subjects |
| `width` | small groups' shares are published only as a range. Its width in points, the wider one of the two subjects. 0 is an exact share |
| `share_read`, `share_math` | percent of pupils who reached the standard. For a range, its middle |
| `score_same_grades` | like `score`, but allows for the grades a district has (see below) |

**Coverage.** Hawaii, Nevada and D.C. never have a score, because one district has more than half of the pupils there.

| Year | Rows | With a score | States | Other states without a score |
|---|---|---|---|---|
| 2009 | 13,565 | 13,304 | 45 | AL, NE, WY |
| 2010 | 13,692 | 13,685 | 48 | |
| 2011 | 13,638 | 13,631 | 48 | |
| 2012 | 13,601 | 13,592 | 48 | |
| 2013 | 11,264 | 11,250 | 41 | CA, CT, ID, KS, MT, SD, WA |
| 2014 | 13,416 | 13,174 | 47 | MT |
| 2015 | 13,229 | 13,213 | 46 | AK, TN |
| 2016 | 13,504 | 13,266 | 46 | NM, VA |
| 2017 | 13,196 | 13,056 | 44 | MD, NM, VA, VT |
| 2018 | 13,281 | 13,277 | 47 | VT |
| 2020 | 9,898 | 6,516 | 25 | AK, CA, CO, DE, GA, IL, NM, NY, and all from OK to WY in the alphabet |

**Which votes it can serve** (the base is the school year of the vote and the one before, half of the years are enough). Years 1 to 4: votes of 2009-10 to 2016-17 (12,921 to 13,541
districts a year) and of 2017-18 (6,476). Years 5 to 8: votes of 2009-10 to 2012-13 (12,867 to 13,315) and of 2013-14 (6,419). The last school year of each needs 2020-21, which only 25 states have.
Years 3 to 2 before the vote: votes from 2011-12 on.

Why a state and year is left out:
- *Too few pupils tested.* Fewer than 70% of the pupils in grades 3 to 8 have a result (counted for each subject). In brackets the percent in reading and in math.
  2013: CA (1, 1), CT (8, 8), ID (1, 1), MT (1, 1), SD (2, 2), WA (61, 61). 2014: MT, reading only (67). 2015: TN (1, 1). 2016: NM, math only (63).
  2020: AK (66, 65), CA (20, 20), CO (38, 38), DE (61, 61), GA (math only, just under 70), IL (68, 67), NM (7, 7), NY (42, 42), OR (math 18).
  Nevada in 2020 (68, 68) would be out for this reason too.
- *Not in the source.* No rows at all: AL and WY 2009, KS 2013, NV 2014, AK 2015, MD and NM 2017, VT 2017 and 2018, WA and DC 2020. No math: VA 2017. No reading in 2020 for
  the states from OK to WY in the alphabet. That is a fault of the portal's file.
- *Districts cannot be compared.* Nebraska's math of 2009: each district used its own tests, and the first state test came in spring 2011
  ([law](https://nebraskalegislature.gov/laws/statutes.php?statute=79-760.03), point 6). Virginia's math of 2016: the portal warns that the shares for
  grades 5 to 8 "are too low".

Ranges wider than 20 points are left out. That is every district with 15 pupils tested or fewer.

**Checks**
- All rows were worked out a second time from the raw files with another program. No difference. 40 random rows were also set beside the raw lines: all equal.
  On 26 December 2026 someone who did not build the table did both again, from the words of the plan alone. All 142,284 rows were equal, and so were 60 rows beside the raw lines.
- *Ohio's own report cards* (about 8,500 shares by district, grade and subject in each year). They lie within one point of the federal share or range in 99.9% (2009), 89% (2012) and
  89% (2014) of cases. For all grades together the middle difference is 0.25, 0.5 and 0.4 points, and the correlation 0.996 or more. This also shows that the year is the autumn.
  The years between are alike: 87% in 2010, 89% in 2011 and 90% in 2013. In all six years 129 of 46,610 shares differ by more than five points. We set these beside the same
  district's grades and years around them. The federal share fits better 59 times, Ohio's 42 times, and 28 are open.
- *Wisconsin's own counts* (districts with 100 and more pupils tested, about 800 shares a year). Middle difference 0.9 points in 2012, 0.85 in 2014 and 0.8 in 2018, correlation 0.993 or more.
  In units of `score` the middle difference is 0.04 to 0.06, and 95% lie within 0.17 to 0.27.
- *From one year to the next* the order of a state's districts hardly changes: the middle correlation is 0.948 (425 pairs of years, districts with 100 and more pupils tested).
  Lowest: MA 2018 0.66, DE 2010 0.69, NJ 2014 0.69, UT 2013 0.70, KS 2010 0.75, KS 2017 0.76, IL 2012 0.78. The years are those of the later autumn.

**What could mislead**
- *A score is a place in the order of the state.* If all districts of a state get better, no score changes.
- *The pass mark matters.* Wisconsin judged its tests of 2009-10 twice, by its old mark and by a stricter one
  ([note](https://dpi.wi.gov/wisedash/public/about-data/historical/WSAS)). The two sets of scores have a correlation of only 0.90 in math and 0.84 in reading. So a new test or a new mark moves
  districts up and down for no real reason.
- *A new mark moves the typical district.* The average is zero when districts count by their pupils. Counted once each, as votes count them, they move together when a state sets a new mark: from the base
  to years 1 to 4 by 0.10 or more in 91 of 399 cases (state and year of the vote), at most by -0.47 (Idaho, 2012). In Texas the share of pupils who reached the mark fell by about 30 points in 2017-18, in every
  district with 300 and more pupils tested. That is a higher mark and not worse pupils. The typical district there moves by -0.13 to -0.26 after votes of 2013-14 to 2016-17. A reader pointed
  this out after the results were known. With the average change of the state's districts taken off, the number of the report stays the same (−0.11).
- *Districts that take in others.* Texas City took in La Marque in 2016-17, and its score fell from -0.38 to -1.11. Hallsville's enrollment went from 5,077 to 9,486 in 2018-19, and its score fell from +0.63 to
  -1.22. The report shows the number without such jumps too.
- *High schools.* Some districts have only high schools, or none, and in some years a state's high school test got much harder or easier. Then `score` jumps in Illinois, New Jersey, Massachusetts and
  Delaware. `score_same_grades` compares a district with what the state's shares, grade by grade, would give for its own grades. With it the lowest correlations above become 0.91 (MA),
  0.93 (DE), 0.92 (NJ) and 0.94 (IL). Utah and Kansas stay as they are. In most states the two hardly differ. The plan names `score`. The other is a side check.
- *2020-21 is thin.* 25 states have a score, and the pupils who came to the test may differ from those who stayed home.
- *New York 2014 to 2018.* Only 74 to 80% have a result.
- *Massachusetts 2014 and 2015.* Districts chose between two tests. The state linked them
  ([numbers](https://www.doe.mass.edu/bese/docs/FY2016/parcc/2015-10StatewideData.pdf)). We saw no split into two groups and kept both years.
- *Small districts are noisy.* 200 scores are beyond 5 or below -5 (the range is -12.3 to 9.1). They are tiny districts and small special schools run by states. Give districts weight by `tested`, or leave
  out the smallest.
- *Ranges.* 24% of the rows rest on a range, 2% on one wider than 10 points.
- *Single wrong shares* are in the federal file, and we left them. Marietta, Ohio, has at most 5% in grade 7 math in 2013. The state has 71%. So the district's `score` falls from -0.41 to -0.85 for
  one year. This is rare: of 192,368 scores in one subject (300 and more pupils) only 30 jump by more than 1.5 for one year and come back. 16 of these are California's county offices in 2016.
- *Districts that are not in the study's list*, mostly charter schools that count as districts of their own, are neither in the table nor in the averages. They have 1.3% of the pupils tested in 2009
  and 4.6% in 2020. California counts its charters inside the district in 2009 to 2011 and in 2016, and apart in 2012, 2014, 2015, 2017 and 2018: Los Angeles has 319,838 reading tests in 2016 and
  257,996 in 2017. About one in ten of the state's districts loses or gains more than a fifth of its pupils this way. Its score then moves by about 0.4 in the middle, and by 0.12 to 0.14 elsewhere.
- *`tested` can count a pupil more than once* where high schools give several tests (Texas from 2012, Virginia, New Jersey). That is why the 70% rule looks at grades 3 to 8.

**Not used.** The portal has no later years. The Department of Education's own sites turn programs away (www.ed.gov, data.ed.gov, ED Data Express). So does California's test site. The page with the terms of
Massachusetts turned us away, and New York's terms ask the user to enter into a contract. For Stanford's archive see [test_scores.md](test_scores.md).
