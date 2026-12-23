# School district finances (`school_finance`)

`data/interim/outcomes/school_finance.parquet`: one row per school district and school year. 492,217 rows, 17,191 districts, autumn 1989
to autumn 2023 (none for 1990). Dollars are nominal; divide by `cpi_u` (1982-84 = 100, July-June average) to compare years.

**`year` is the autumn in which the school year starts**: 2019 is 2019-20, which the survey calls fiscal 2020. A vote in spring 2010 comes
before `year` 2010 begins; a vote in November 2010 falls inside it. The year begins in July, but in September in TX, NE and WA and in
October in AL and DC.

**Source.** The [F-33 survey](https://nces.ed.gov/ccd/f33agency.asp) of every school system, from the NCES files. The
[Census Bureau's files](https://www.census.gov/programs-surveys/school-finances.html) of the same survey are the only source for autumns 1992 and
1993, and replace NCES figures found to be wrong in 26 state-years (`source` is `nces+census`; `FROM_CENSUS` in the module lists them with
reasons). **Rebuild:** `python -m closecalls.outcomes.schools fetch|build|check`.

| Columns | Meaning |
|---|---|
| `enrollment`, `enrollment_in_schools` | pupils the district answers for (to 2016) or serves (from 2017); pupils in its own schools (from 2009) |
| `rev_total` = `rev_federal` + `rev_state` + `rev_local` | revenue. Parts of local: `rev_property_tax`; `rev_parent_government`, from the town or county that runs the district; `rev_local_or_state`, local tax that the Census Bureau counts as state money; `rev_sales_tax` (LA, GA, AL and others), `rev_income_tax` (OH, KY, PA, IA), `rev_utility_tax`, `rev_other_tax` (parcel taxes in CA). For all local tax add these six |
| `exp_total`, `_current`, `_instruction`, `_capital`, `_construction`, `_interest` | spending. Current spending includes `payments_private_charter` (from 1996; known for 7 in 10 districts from 2010): subtract it for spending per pupil |
| `salaries_instruction`, `salaries_teachers` | pay of all instruction staff; of teachers (from 2003) |
| `debt_start` + `debt_issued` - `debt_retired` = `debt_end` | long-term debt |
| `imputed`, `adjusted`, `blanked` | names of items that survey staff estimated (known from 2010) or altered (from 1998); of figures removed here |
| `charter`, `agency_type` | charter operators (504 ids), which cannot tax or hold votes: leave them out. NCES type; 1 and 2 are ordinary districts |
| `enroll_jump`, `segment`, `renumbered_to`, `renumbered_from` | breaks in the pupil count; the same district under another id |

**Coverage.** 98% or more of ordinary districts with pupils in every year, except 1992 (88%) and 1993 (85%), when AR, CA, CO, GA, KY, MS, NJ, NM,
OK and SD were only sampled, and AZ 1996 and 1999, LA 1999-2000 (59-88%). 10,502 districts have all 34 years. The master list leaves out
regional agencies, of which about 100 levy property tax, mostly in MI, OR and NE.

**What could mislead**
- *Whole states jump through bookkeeping or law, so compare districts within a state and year.* Pensions paid by the state are counted only from
  1992 (6-11% of revenue in KY, ME, AR, WV, MI and MA), with later breaks. States took over funding (property tax falls, state money rises) in
  MI 1994, VT 1998 and 2004, NH 1999, MN 2002, ID 2006, KS 2014 and NV 2021. In AR 1999 and WI 2013 tax moves from `rev_property_tax` to
  `rev_local_or_state`: use the sum.
- *Removed.* 22,948 rows (5%) lost figures that cannot be true. Whole states lack revenue (MA 1994, WV 2011), interest (TN and AK 2012, MO 2018,
  MA 2021, NY 2022), debt (AR 2019-22, MD and TN 2016, MA 2023) and construction (KY 1989-94, 2000-02; GA, RI, TX, WI, WV 1989; some single
  years). Half of Illinois lacks spending for 2012. Before 2010 a zero can still mean "no answer".
- *Total spending.* The faulty interest of MO 2018, MA 2021 and NY 2022 is still inside `exp_total`: about 1% in the typical district, 5-8% in one of
  twenty. AR 2008-11 and CO 2020 are below the published figure on purpose: building work, and it seems charter schools, were counted twice.
- *Estimates can hide a change.* Since 2010, 14-42% of rows a year have one: mostly `debt_end` (12%), hardly ever debt issued or construction.
- *Debt levels are the weakest part*; `debt_issued` is safer. The opening balance is off last year's closing by over a quarter in 4% of cases, and
  whole states jump (CA 1996, IN 2007 x5, SC 2016, LA 2018, AL 2022, MN 2023).
- *Construction.* Massachusetts books bond-paid building when the bond is repaid, not when the school is built. Twice as many districts report any
  from MN 1995, MT 1996, SD 1997, WY 1999, CT 2000 and AR 2006 on, and Indiana's total triples in 2018.
- *Payments to charter and private schools* start and stop by state: CA stops in 2007, GA in 2017, OH in 2021; PA jumps in 2012.
- *About 1,000 districts belong to a town or county* (MA, CT, ME, VA, NC, TN, MD, RI). It taxes and borrows for them, so the effect of a vote
  is in the town's books.
- *Pupil counts change meaning* in 29 state-years, half of them in NH, ME, NJ and VT (pupils taught elsewhere), one in CA 2018 (charter pupils), so
  per-pupil figures jump. `segment` goes up at each break. Fast real growth is flagged too: dropping flagged rows would drop places that grew.
- *Teacher pay* is missing for AK, for IL from 2008, and for some years in AL, IN, MA, ME, MO, MT, NE, OK and TX.
- *One district, two ids.* Six pairs of California elementary and high school districts share accounts (Modesto, Santa Rosa and others): filed under
  the elementary district to 2006, then under S0601325-S0601330. Detroit's old id (S2612000) keeps only the old debt and its tax after 2016; the
  schools are under S2601103.
- *Money but no pupils*: 86-362 ordinary districts a year (ME, VT, MA, NJ) pay for schooling elsewhere. Leave them out of per-pupil figures.

**Checks.** All 9 million figures equal their source files, corrections aside. The whole survey is within 0.1% of ten published national totals in fiscal
2002, 2010, 2020 and 2024; the panel alone has 98-101% of published revenue, spending, property tax, construction and debt in fiscal 2006, 2013 and 2015
(federal money 96-97%). The 100 largest districts match the published tables of seven years but for a handful, such as Mesa AZ (2-4% fewer pupils).
The Urban Institute's copy is identical to 2017 except for repaired figures.

**Terms.** US government data, free to use.
