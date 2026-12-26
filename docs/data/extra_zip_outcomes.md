# Incomes, tax returns, jobs, businesses and rents of places, from ZIP codes

**What.** Five numbers a year for each place, county and school district, made from public files by ZIP code. They serve side questions of the study (`docs/extra_sources_plan.md`, section 4c) and decide nothing.

| Measure | What it is | From | Years |
|---|---|---|---|
| `income_per_return` | average income on a tax return ("adjusted gross income"), in dollars of the year | Internal Revenue Service (IRS) | 1998 to 2023 |
| `returns` | number of income tax returns. It stands for households | same | 1998 to 2023 |
| `jobs` | employees in the week of March 12 | Census, ZIP Code Business Patterns | 1994 to 2023 |
| `businesses` | shops, offices and plants with at least one employee | same | 1994 to 2023 |
| `rent` | asking rent of a middling home or apartment in December, in dollars a month | Zillow Observed Rent Index | 2015 to 2025 |

`value` is the natural logarithm: a change of 0.05 is about 5%. `coverage` is the share of the place's residents whose ZIP code has a number in that year.

A place gets its number as with home values. Each ZIP code has a change from one year to the next. The place gets the average of these changes, weighted by where its residents live, and the changes are added up, starting from the average level of its first year. So a ZIP code that starts or stops makes no jump. Years with less than half of the residents covered are left out.

**Filled in: 1999, 2000, 2003 and 2007 for incomes and returns.** The first three have no file. We set 2007 aside, because about 10 million people filed that year only to get a stimulus payment. These years lie on a straight line between their neighbors and show nothing of their own. For votes of 2000, 2001, 2004 and 2008 the year before the vote is one of them. It already holds a part of the change after the vote, so an effect looks a little smaller there.

**Where.** `src/closecalls/extra/zip_outcomes.py` makes `data/interim/extra_outcomes/zip_outcomes.parquet`. Short copies of the raw files are kept in `data/raw/extra/zip_outcomes/`.

**Result.** 5,660,593 rows for 51,956 governments: 35,645 cities, towns and townships, 13,167 school districts, 3,144 counties.

| Measure | Rows | Governments | Residents covered |
|---|---|---|---|
| `businesses` | 1,547,633 | 51,949 | over 99% |
| `jobs` | 1,467,459 | 51,722 | 96% to 99.8% |
| `returns` | 1,305,018 | 51,954 | over 99% |
| `income_per_return` | 1,304,733 | 51,954 | over 99% |
| `rent` | 35,750 | 8,008 | 6% in 2015, 20% in 2020, 60% in 2025 |

Cities, towns and townships / school districts with a number. Each line gives the lowest count of its years.

| Years | Businesses | Jobs | Returns and incomes |
|---|---|---|---|
| 1994 to 1997 | 35,495 / 13,135 | 33,464 / 12,846 | no file |
| 1998 to 2006 | 35,486 / 13,126 | 33,399 / 12,573 | 35,561 / 13,142 |
| 2007 and 2008 | 35,519 / 13,144 | 31,372 / 12,445 | 31,508 / 12,663 |
| 2009 to 2011 | 35,498 / 13,147 | 31,259 / 12,442 | 33,629 / 12,832 |
| 2012 to 2014 | 35,495 / 13,152 | 28,851 / 11,925 | 33,591 / 12,821 |
| 2015 | 35,483 / 13,150 | 34,239 / 13,013 | 33,571 / 12,834 |
| 2016 | 35,489 / 13,154 | 34,211 / 13,023 | 34,427 / 13,058 |
| 2017 to 2023 | 34,654 / 13,076 | 34,208 / 13,030 | 33,380 / 12,812 |

Rent, year by year from 2015: 365 / 201, 594 / 336, 715 / 419, 874 / 540, 986 / 616, 1,180 / 707, 1,723 / 1,035, 2,560 / 1,528, 3,178 / 1,924, 3,804 / 2,332, 4,511 / 2,779.

**Checks.**
- *Read twice.* For each source, 40 random ZIP codes and years were read again in the raw file in another way. All 120 were right. Before that, two separate programs had read all 2.9 million numbers on taxes, jobs and businesses. They agree, except for four ZIP codes that we mended (see below).
- *Computed twice.* 3,000 random governments were computed again by separate code, from the words of the rule alone. For governments without a repaired ZIP code all 223,000 yearly changes are equal. Over all governments 96 to 98 of 100 are, and every rent. The rest comes from the repairs (see below).
- *Checked by someone else.* A separate program worked out the whole table again from the words above, but without the repair of cut ZIP codes. Where no ZIP code of a place was repaired, every row is equal: 36,907 governments for businesses, 36,923 for jobs, 45,030 for taxes, and all rents. Of 40 rows drawn by lot 36 are equal, and 4 differ only through the repair. Seven Census files and two tax files were fetched once more. All 328,767 rows are the same as in our short copies.
- *Is the repair right?* The sum of all ZIP codes of a county does not change when one of them is cut. Where the repair moves a county's change over three years by more than 10 points, it comes nearer to that sum in 91 of 100 cases for businesses, 86 for jobs and returns, 85 for incomes.
- *Businesses in the whole country.* With the line for firms whose ZIP code is unknown, our sums equal the number the Census prints for 1994 to 2016, but for 26 in 1994 and 17 in 1995. Since 2017 about 5,000 of 8 million are missing, because ZIP codes with one or two businesses are no longer printed.
- *Jobs in the whole country.* Our ZIP codes hold 94 to 98 of 100 jobs. Two things are missing. Hidden numbers, until 2017. And firms whose ZIP code is unknown: 0.4 million jobs in 1996, 2.7 million in 2012, 6.1 million in 2019 and 7.7 million, or 5.5%, in 2023. These jobs belong to no place. With them our sums fit the number for the country to 0.1% since 2018 (seven years were compared).
- *Returns and incomes in the whole country.* Where the files print a total (1998, 2001, 2004, 2009 to 2023), ours agree with it. Set beside the IRS's own table for the country (up to 2016), our ZIP codes have 96 to 98 of 100 returns and 96 to 99 of 100 dollars. The rest are mostly returns from abroad, with no valid ZIP code, with a loss, or from ZIP codes too small to print. In 2007 we would have 6 million returns too many.
- *Counties.* The IRS and the Census also print numbers for whole counties. We set our changes over three years beside theirs, for 2,819 counties above 5,000 residents. Years in which the county numbers jump by themselves are left out (businesses and jobs 1996, 2002 and 2007, returns 2004 and 2007 to 2010, incomes 2007 to 2010). We also used this comparison to choose between versions of the repair of cut ZIP codes, so it is not a fully independent test.

| Gap between our change and theirs | Businesses | Jobs | Returns | Incomes |
|---|---|---|---|---|
| Half of the gaps are below | 1.0 points | 2.3 | 0.5 | 1.2 |
| Gaps above 10 points, out of 100 | 0.7 | 6.1 | 0.7 | 2.0 |
| The same without the repair | 1.5 | 6.9 | 0.9 | 2.1 |

- *Largest jumps.* For each measure the ten largest yearly jumps of places above 5,000 residents were traced. All that are left are in the printed numbers:

| | Likely real | Odd, but printed so |
|---|---|---|
| Returns | Paradise CA 2018 (fire), St. Bernard and New Orleans LA 2005 (hurricane), new suburbs of Phoenix 2002 to 2005 | Belle Glade, Dundee and Miami Shores FL 2010, Turner County GA 2009: up by half or more, back within three years. Lanier County GA: down by 42% in its main ZIP code in 2009, back in 2010. Box Elder SD 2011: up by half, and it stays |
| Incomes | Peterborough NH 2009, Lebanon CT 2010, Glenwood IL 2022, Dixie County FL 2017: a few very large incomes (our guess) | Butner NC 2009, Yazoo City MS and Soledad CA 2010: the average of the ZIP code is four to eight times the usual for one year. All three have large prisons, so false returns by prisoners are possible (our guess) |
| Businesses | Vineyard UT, DuPont WA, Josephine, Lavon and Horseshoe Bay TX: tiny then and growing. St. Bernard LA 2006 | Bellefontaine Neighbors, Riverview Gardens and Ferguson, near St. Louis MO: almost doubled from 2012 to 2016, halved in 2017. Plainsboro NJ 2004: from 821 to 369 |
| Jobs | DuPont WA 1997 and 1998, Vineyard UT 2017 (new towns) | Vineyard UT 2013, Foster City CA 2005 (17,365 to 81,401), Ranson WV 2008, Bourbonnais IL 1996, Margate NJ 1995, Ledyard CT 2003, Crowley County CO 2000, Galena AK 2008: probably one large employer that was counted there only for some years (our guess) |
| Rent | Up: southeast Florida 2021 and 2022, Estero FL 2021. Down: Midland TX 2020 (oil) | Valencia County NM 2025: one ZIP code carries the number |

Faults mended at their cause:
- Tax files of 1998: the sheets of Alabama, California and Illinois print their last ZIP code twice and leave one out (36601, 92701, 60301). We worked these out from the state's total. In 2002 one row of California lacks its ZIP code (92504).
- Tax file of 2006 for the whole country: wrong for 50 ZIP codes. For 1998 to 2008 we read the sheets of the states instead.
- Tax files of 2009 to 2022 keep an old list of ZIP codes. Newer codes were left out, though the old ones had lost their people to them. We put 48 back, 23 of them in Pinal County, Arizona.
- Census files of 2002 and 2003: firms in the newest ZIP codes were counted as "ZIP code unknown". For 1,156 ZIP codes we drew a straight line from 2001 to 2004. The file of 1998 leaves out about 300 codes that those of 1997 and 1999 have.

**What is missing.**
- 5,019 school districts of the study's list have no map, mostly because they closed before 2020. 17 places are missing as well.
- Hidden jobs. Until 2017 the Census prints a zero where a firm could be recognized: in 5,000 to 7,000 ZIP codes a year, 9,000 from 2007 to 2011, 12,600 from 2012 to 2014. Most are small. We leave them blank and never count them as zero.
- Small ZIP codes in the tax files: under 10 returns until 2007, under 250 in 2008, under 100 since 2009.
- ZIP codes that the IRS holds to be post office boxes or a single building, since 2009 except 2016. For this reason nine places above 5,000 residents have no returns in most of these years: Page and San Luis AZ, Huron CA, Avon and Eagle CO, Warren MA, Elsa and Prairie View TX, Bethel AK.
- Left blank by us: 195 numbers of returns that stand out for one year only, with their incomes, and 334 average incomes below 5,000 dollars, where a few large losses hide the rest.

If a ZIP code has a gap, a straight line is drawn across it, so that its change is not lost. The years of the gap do not count as covered. The years before a ZIP code came up do count, because it follows the codes it was cut from.

**What to watch.**
- **ZIP codes change.** They are mail routes, not areas. Between 1994 and 2023 about 1,200 codes with 20 businesses or more came up, three quarters of them before 2003, and about 600 went out of use. When a code is cut, the old one seems to lose people and firms who never moved. So if a number changes a lot in one code and the other way in codes near it, we take these codes together for that step. A new code follows the codes it was cut from. This touches 1 of 100 yearly changes in the tax files and 2 of 100 for businesses, most of them before 2008. Some of these matches are chance: about one in six for taxes and one in four for businesses, as a test with other years shows. A wrong match gives neighbors the same change for one year.
- **Moved employers.** If a large employer gets an address in another ZIP code, its jobs still seem to move (Hazelwood to Berkeley MO in 1997).
- **The number is that of the ZIP code, not of the place.** In half of the cities and towns fewer than 35 of 100 residents of their ZIP codes live in the place itself. In places under 1,000 residents it is 19 of 100, in school districts 83. At 20 of 100, an effect of 10% shows up as 2%. Never read `value` as the place's own count of jobs or returns. 7,855 places share one ZIP code with another whole place and have practically the same numbers, so do not compare them with each other.
- **Weights** are those of the home value table: residents with a job in 2019, borders of 2020. Jobs, too, are weighted by where people live, not by where the jobs are.
- **Timing.** Jobs and businesses are counted in March, so 2011 shows the start of 2011. Returns for 2011 were filed in 2012, with the address of that time. New Orleans already falls in the numbers of 2004.
- **Who is counted.** Jobs and businesses leave out government, farms, railroads and the self-employed. A school or a city that hires does not show up. Since 2007 the Census alters each number of jobs a little, most by less than 5%. We use them all.
- **Rules of the tax files.** Who is counted changed in 2004 and in 2009. Since 2009 returns with a loss are left out, which raises average incomes, most of all where many farmers or investors live. Since 2017 single amounts that make up too much of a total are left out.
- **Outliers.** In about 120 cases the average income of a ZIP code doubles or halves for one year, and in about 400 cases the jobs do. We left them, because the county numbers mostly show the same jump. Use middle values, or cut off the largest changes.
- **Breaks from one year to the next.** The numbers below are for places of 1,000 residents or more, beside the usual change of the years around. Taking off the state's average change removes most of it, but not all, because places of one state are not hit alike. Poorest and richest mean a quarter of the state's places.
  - *Returns in 2006:* 1.7 points more than usual, and 1.3 points more in the poorest than in the richest places. A refund of a telephone tax may have brought in people who usually send no return (our guess).
  - *Returns in 2009:* 3 points less than usual, in small places 1 point less than in large ones. Poor and rich places lost the same.
  - *Returns in 2019 and 2020:* 1.2 points more than usual in each year. The poorest places gained 1.2 and 1.6 points more than the richest, and in 2021 they lost 0.9 more. Mississippi, Arizona and Louisiana stand out in 2019, Georgia in 2020, with about 4 points. The IRS says that it left out returns sent only to get the payments of the pandemic. But it waited longer for returns on paper, until July 2021 and June 2022.
  - *Incomes in 2018*, when a new tax law began: no break inside the states.
  - *Incomes in 2021 and 2022:* the richest places gained 3.9 points more than the poorest in 2021, and 4.8 points less in 2022.
  - *Jobs and businesses in 1997, 2002, 2007, 2012, 2017 and 2022:* in the years of its economic census the Census Bureau looks for all branches of firms. Then places of one state move apart more than in the years beside, by 12% to 33% for jobs and 5% to 23% for businesses. This goes in both directions.
  - *Jobs in 2007, 2015 and 2018*, when noise was added and fewer numbers were hidden: nothing to see beyond that.
- **2009 to 2011.** Returns double and fall back in parts of Miami, Tampa and Atlanta and in some farm towns. False returns in stolen names are the likely cause (our guess).
- **2021.** Average income rose by more than 20% in 3,601 places, mostly from sales of shares and property (our guess).
- **Rent.** In the first years there are few ZIP codes, 999 in 2015 and 6,356 in 2025, mostly in and around large cities. A quarter of the rows have a coverage below 0.8. The highest rents are those of summer houses near New York and in Malibu. Zillow rewrites its history every month. Our file ends with November 2026, so there is no number for 2026.

**Terms.** IRS and Census: files of the US government, free to use. The Census asks to be named as the source of its data, not of our numbers. Zillow: "free for public use by consumers, media, analysts, academics and policymakers", with clear attribution to Zillow ([terms](https://www.zillowgroup.com/developers/api/public-data/real-estate-metrics/)). Zillow's page with the list of files refused our program (403). We did not ask again. The file itself lies on another server of Zillow, whose rules allow it.
