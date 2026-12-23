# School district pupils and teachers (`school_enrollment`)

`data/interim/outcomes/school_enrollment.parquet`: one row per school district and autumn. 577,811 rows, 18,007 districts, 1986 to 2024.
`year` is the autumn in which the school year starts, as in `school_finance`.

**Source.** NCES Common Core of Data, in the Urban Institute's [Education Data Portal](https://educationdata.urban.org/documentation/).
Pupils for 1986 come from the portal's separate enrolment file, `enrollment_in_schools` from the finance survey.
**Rebuild:** `python -m closecalls.outcomes.schools fetch|build|check`.

| Columns | Meaning |
|---|---|
| `enrollment` | to 2016, pupils the district answers for, wherever they are taught; from 2017, pupils it serves |
| `enrollment_in_schools` | pupils in the district's own schools, 2009-2023 |
| `teachers_fte` | teachers, full-time equivalents, from 1987: the sum over the district's schools to 1991, one figure for the district from 1992 |
| `agency_type` | NCES code: 1 ordinary district, 2 part of a supervisory union, 3 supervisory union, 4 regional service agency, 5 state, 6 federal, 7 charter, 8 other, 9 specialised |
| `charter` | charter operators (542 ids), which cannot tax or hold votes: leave them out |
| `boundary_change` | NCES code: 1 none, 2 closed, 3 new, 4 added, 5 boundary changed, 6 closed for now, 7 future, 8 reopened. Marks only about 2% of the jumps |
| `enroll_jump` | `spike`: moved over about 20% and came back. `shift`: moved and stayed. `statewide`: the whole state moved at once |
| `segment` | goes up at each shift or statewide break. Two years are comparable if it is the same |
| `renumbered_to`, `renumbered_from` | the district went on under another id (76 cases, matched on state, name, size and date) |

**Coverage.** 99% of the districts in the master list. Teachers are known for 92-99% of ordinary districts with pupils in most years, 85-87% in 1988 and 2014.
Missing for a whole state: MA to 1991, IL 2012 and 2020, UT 2014-17 and 2020, CA 2019, NV 2021, NY 2004, NJ 2000, RI 2002, TN 2024, WY 2010 and 2015,
OH, WI, MT, NE and HI 2014, and several states before 1999. Pupils are missing for NJ in 1996.

**What could mislead**
- *Who is counted changes*, from pupils taught to pupils paid for and back. 45 state-years are marked `statewide`: NH 1987-88, 2008, 2010-11, 2017;
  ME 1999, 2003, 2007, 2012, 2014, 2017; NJ 2010-11, 2014-16; VT 2011-12, 2017; IN 2014, 2017; AK 2002-03, 2020; KY 2006; UT 2007; CA (charter pupils
  leave the count) and IA 2018; LA 2024; IL 1996, 1998; and AK, DE, MS, NV, VA, WA and WV before 1994. Derry NH has 3,784 pupils (2007), 6,279 (2008),
  3,682 (2010) and 5,718 (2011) while its schools stay the same size. Milder changes, in 8-14% of a state's districts, are not marked: MO 2014 and 2017,
  IA 2009-12, 2014 and 2016, ME 2011, AZ 2017, LA 2014, OR 2020-21. From 2009 `enrollment_in_schools` is the better outcome; it has the California break as well.
- *New Jersey 2014-15*: the finance panel's `enrollment` is better (corrected there for 2015).
- *Illinois 1996-97* is about 14% too high; the finance panel's `enrollment` is right there.
- *Teacher counts swing for whole states* when reporting changes: VA 2007 (-32%) and 2011 (+20%), LA 2015-17, WV 2006-07, NJ 2007-08; also IA and
  AK 1988, VT 1990, OR 1991 and 2006, MA 2000, RI 2005, AR 2007.
- *A merger ends a series*. Last years with pupils: NE 2005 (196 ids), VT 2016-18 (188), AR 2003 (63), ME 2008 (61). The pupils move to another id.
- *Fast real growth is flagged as a shift.* Dropping flagged rows would drop places that grew.
- *New York City*'s pupils are in one row (S3620580) to 2004, then in 32 community districts; the old row keeps stray counts. The finance panel has the
  whole city under S3620580 in every year.

**Checks.** National pupils against NCES Digest table 203.20: 1990 +0.4%, 2000 -0.3%, 2011 -0.2%, 2019 -0.3%, 2023 -0.2%. Teachers against
table 208.30: 2018 and 2022 -0.3%; 2000, 2012 and 2020 are 3-5% short, the size of the missing states.

**Terms.** [Open Data Commons Attribution License](https://opendatacommons.org/licenses/by/1-0/): free to use; cite the portal and the Common Core of Data.
