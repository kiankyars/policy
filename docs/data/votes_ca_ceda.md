# California local ballot measures (`ca_ceda`)

**What.** Local measures of counties, cities, school and college districts: taxes, bonds, land use, cannabis, governance and the rest. 10,870 measures in 1,947 governments, 28 February 1995 to 4 November 2025; 1,098 within 2 points of the threshold, 2,700 within 5. Most special districts (fire, water, hospital, transit) are left out by design.

**Where.** The [California Elections Data Archive](https://scholars.csus.edu/esploro/outputs/dataset/California-Elections-Data-Archive-CEDA/99257830890201671) of Sacramento State University, one workbook a year. The archive's page leaves out 1995, so that year is read from the [Secretary of State's three printed reports](https://www.sos.ca.gov/elections/county-city-school-district-ballot-measure-election-results) (`ca_sos_1995.py`); every count agrees with the printed percentage and result. Marked "Open Access"; the Secretary of State permits release.

**Threshold.** More than half for general taxes, ordinances and charters; two thirds for taxes with a named use, parcel taxes and most bonds; 55% for school bonds under Proposition 39, from 2001; more than half, since August 2017, for earmarked taxes that citizens put on the ballot. The law, with links, is in `ca_ceda.py`. The archive states the share but errs at times: we changed it for 243 measures, and 64 results with it.

**Result.** Worked out from the counts and the threshold. It agrees with the State Treasurer for 5,478 of 5,518 taxes and bonds, and with yearly [city-finance reports](https://californiacityfinance.com) for 3,344 of 3,364; we read every disagreement. 69 rows had yes and no reversed and 19 had wrong counts. Every correction is a line of `ca_ceda_fixes.csv` with its reason.

**What to watch.**
- A third of the rows have no outside check. We expect about 40 reversals among them, five in taxes, a dozen within 5 points.
- City and county losses are missing a little more often than wins: 2.7% against 0.8% of the taxes and bonds on the Treasurer's list. School votes are about equally complete. San Francisco 1995 and most of Santa Cruz County 1996-97 are absent.
- The coin test drops bonds of 2015-2019: 44 of 60 close election days passed. The Treasurer's list shows the same, so the records do not seem at fault. School bonds are popular, which explains about 36 of the 44. Treat these years with suspicion.
- Close renewals of parcel taxes mostly pass (44 of 58). Keep renewals apart from new taxes.
- A pass is not always a tax. Some citizens' taxes were collected years late (Fresno P 2018, San Diego C 2020), and one was struck down (San Francisco M 2022).
- Questions are often cut short, and per-parcel amounts are left blank.

**Terms.** The university marks the archive "Open Access". The Secretary of State permits release of the 1995 reports.
