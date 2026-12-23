"""New York: school district budget votes, June 2003 to now, and the extra questions on the same ballots from 2017.

Source: New York State Education Department (NYSED), Office of Educational Management, "School Budget Voting Results":
one workbook a year with every district's first vote, and one with the June revotes of districts that lost it.
https://www.p12.nysed.gov/mgtserv/votingresults/
All districts outside the five biggest cities put next year's budget to voters on the third Tuesday of May. One that loses
may ask again in June, or live with a contingency budget. The files of 2000-2002 say who passed but give no counts.

Threshold, budgets
  to 2011   more than half of the votes.
  from 2012 more than half if the tax levy stays within the district's cap, 60% if it goes above.
            Education Law s. 2023-a, https://newyork.public.law/laws/n.y._education_law_section_2023-a ; the Department's
            summary: https://www.p12.nysed.gov/mgtserv/documents/PropTaxCap_SED_Final_1-13-20.pdf
  Which budgets needed 60%: the result files carry a yes/no column. It was checked, district by district, against the
  Property Tax Report Card each district must file before the vote, whose last line says "negative value requires 60.0% voter
  approval" (https://www.p12.nysed.gov/mgtserv/propertytax/). Of those workbooks only code, name and that line are read.
    2012-13, 2015-17, 2019-23, 2025-26   the two agree but for three districts of 2012-13 (the results file is followed:
              South Seneca 2013 lost with 52%, and the Long Island Press counted 17 overrides there in 2012, as the file does).
    2014, 2018   the results file is wrong. Whole regions are marked "yes" (34 districts in 2014, 36 in 2018), others missed.
              The report cards give 23 and 13, the number and names in the press of the day (Syracuse.com, 20 May 2014, lists the
              same 23). For 2018 add North Bellmore, whose bus propositions pushed it over the cap (NYSSBA, On Board, 23 July
              2018): 14 overrides, 7 won and 7 lost, exactly as published by ASBO New York. The report cards are used.
    2024      the report cards of districts that lost in May were overwritten by their June version; the results file is used.
  Revotes: flagged in the files of 2015 and from 2018; from 2020 the flags agree with the report cards filed for the revote (four
  exceptions, all won with over 60%). The 2016 flags repeat May's: NYSUT United (July 2016) names the four that asked for more than
  the cap again. June 2013 and 2014 have no flag: three are named by NYSASBO (School Budget Vote Synopsis 2013-2014), five by
  NYSSBA (On Board, 30 June 2014). June 2012 has none either: three of the 24 needed 60%, and no source found names them, so all
  24 are left without a threshold.
  Test: with these thresholds every stated result agrees with its counts, except the typing errors listed in the data card.

Threshold, propositions (buses, reserves, buildings, libraries): more than half. s. 2023-a(9) asks 60% of a proposition that
itself breaks the cap, but no result on file needs that rule: all those between 50% and 60% are recorded as passed.

Known limits: propositions are on file from 2017 only, and their subject from 2022 only. The Department asked for budget-related
ones, so bond votes held on other days are missing. Votes on single board seats and on a central high school's budget
listed under its component districts are left out.
"""
from __future__ import annotations

import re
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd

from ..geo import RAW, school_key
from .common import save

DIR = RAW / "ny_nysed"
BASE = "https://www.p12.nysed.gov/mgtserv/"
CAP = DIR / "cap_test.csv"          # code, name, year, vote, room under the cap in dollars (negative: 60% needed)

# Workbook of first votes: year -> (folder, file, sheet, name column, budget P D yes no, 60% column, propositions P D yes no name)
_A = dict(name=2, vote=(5, 6, 7, 8), need=None, prop=None, code=0)
_B = dict(name=3, vote=(6, 7, 8, 9), need=16, prop=(11, 12, 13, 14, None), code=1)
_C = dict(name=0, vote=(1, 2, 3, 4), need=11, prop=(6, 7, 8, 9, None), code=None)
_D = dict(name=0, vote=(1, 2, 3, 4), need=6, prop=(8, 9, 10, 11, 13), code=None)
FIRST = {
    2003: ("votingresults/docs/", "2003-budget-vote-results.xls", "DIST99", "2003-06-03", _A),
    2004: ("votingresults/docs/", "2004-budget-vote-results.xls", "DIST99", "2004-05-18", _A),
    2005: ("votingresults/docs/", "2005-budget-vote-results.xls", "DIST99", "2005-05-17", _A),
    2006: ("votingresults/docs/", "budgetvoteresults06.xls", "DIST99", "2006-05-16", _A),
    2007: ("votingresults/docs/", "budgetvoteresults07.xls", "DIST99", "2007-05-15", _A),
    2008: ("votingresults/docs/", "budgetvoteresults08.xls", "DIST99", "2008-05-20", _A),
    2009: ("votingresults/docs/", "budgetvoteresults09.xls", "DIST99", "2009-05-19", _A),
    2010: ("votingresults/docs/", "budgetvoteresults2010.xls", "DIST99", "2010-05-18", _A),
    2011: ("votingresults/docs/", "budgetvoteresults2011.xls", "DIST99", "2011-05-17", _A),
    2012: ("votingresults/docs/", "2012budgetvoteresults.xls", "DIST99", "2012-05-15", dict(_A, need=10)),
    2013: ("votingresults/docs/", "2013budgetvoteresults.xls", "2013-14", "2013-05-21",
           dict(name=0, vote=(1, 2, 3, 4), need=6, prop=None, code=None)),
    2014: ("votingresults/docs/", "2014budgetvoteresults.xls", "DIST99", "2014-05-20", _B),
    2015: ("votingresults/docs/", "2015budgetvoteresults.xls", "DIST99", "2015-05-19", _B),
    2016: ("documents/", "2016budgetvoteresultsmay17_POST_rjune29.xls", "2016-17", "2016-05-17",
           dict(name=0, vote=(2, 3, 4, 5), need=12, prop=(7, 8, 9, 10, None), code=None)),
    2017: ("documents/", "Copyof2017budgetvoteresults5-16-17.xls", "DIST99", "2017-05-16", _B),
    2018: ("documents/", "2018SchoolBudgetVoteResults_POST.xls", "POST", "2018-05-15", _C),
    2019: ("votingresults/", "2019-20BudgetVoteResults_POST_FFinal.xlsx", "Final", "2019-05-21", _C),
    2020: ("documents/", "2020-21-budget-vote-results_post.xlsx", "Final", "2020-06-09", _C),
    2021: ("documents/", "2021-22-budget-vote-results_final.xlsx", "Final", "2021-05-18",
           dict(name=0, vote=(1, 2, 3, 4), need=6, prop=(8, 9, 10, 11, None), code=None)),
    2022: ("votingresults/docs/", "2022-23_Budget_Vote_Results_FINAL.xlsx", "FINAL", "2022-05-17", _D),
    2023: ("votingresults/", "2023-24_Budget_Vote_Results_FINAL.xlsx", "FINAL", "2023-05-16", _D),
    2024: ("votingresults/", "2024-25-budget-vote-results-final.xlsx", "FINAL", "2024-05-21", _D),
    2025: ("votingresults/", "2025-26-budget-vote-results.xlsx", "Sheet1", "2025-05-20", _D),
    2026: ("votingresults/", "2026-27-budget-vote-results.xlsx", "Final", "2026-05-19", _D),
}
# Revotes. `result` is one column with P or D; otherwise P and D have a column each. `paired`: the name is on the row above.
_R1 = dict(name=2, result=6, yes=7, no=8)
_R2 = dict(name=1, result=5, yes=6, no=7)
_R3 = dict(name=0, result=(1, 2), yes=3, no=4, need=11, prop=(6, 7, 8, 9, None), paired=True)
_R4 = dict(name=0, result=(1, 2), yes=3, no=4, need=6, prop=(8, 9, 10, 11, 13))
REVOTE = {
    2006: ("votingresults/docs/", "DEFEATEDbudgetvoteresults06.xls", "DIST99", "2006-06-20", _R1),
    2007: ("votingresults/docs/", "DEFEATEDbudgetvoteresults07.xls", "DIST99", "2007-06-19", _R1),
    2008: ("votingresults/docs/", "2008budgetdefeat-1.xls", "DIST99", "2008-06-17", _R1),
    2009: ("votingresults/docs/", "2009budgetdefeat-1.xls", "DIST99", "2009-06-16", _R1),
    2010: ("votingresults/docs/", "2010budgetdefeat-1.xls", "DIST99", "2010-06-15", _R1),
    2011: ("votingresults/docs/", "2011budgetdefeat-1.xls", 0, "2011-06-21", _R2),
    2012: ("votingresults/docs/", "2012budgetdefeat-1.xls", 0, "2012-06-19", _R2),
    2013: ("votingresults/docs/", "2013-14budgetdefeat.xls", "Revotes", "2013-06-18", dict(name=1, result=(8, 9), yes=10, no=11)),
    2014: ("votingresults/docs/", "2014-15budgetdefeat.xls", "DIST99", "2014-06-17", dict(name=3, result=7, yes=8, no=9)),
    2015: ("votingresults/docs/", "2015-16budgetdefeat.xls", "Revote Results", "2015-06-16",
           dict(name=0, result=2, yes=3, no=4, need=5)),
    2016: ("documents/", "2016BudgetRevotes_Post_Final_R.xls", "Revote", "2016-06-21",
           dict(name=0, result=(2, 3), yes=4, no=5, need=7)),
    2018: ("votingresults/", "2018SchoolBudgetRevoteResults_Final.xlsx", "POST", "2018-06-19", _R3),
    2019: ("votingresults/", "SCHOOLBUDGETRE-VOTE6-18-19.xlsx", "Final", "2019-06-18", _R3),
    2020: ("documents/", "2020-21_Budget_Re-Vote_Results_FINAL.xlsx", "Final", "2020-07-28", _R3),
    2021: ("documents/", "2021-22-budget-revote-results_final.xlsx", 0, "2021-06-15", _R4),
    2022: ("votingresults/docs/", "2022-23-budget-revote-results.xlsx", 0, "2022-06-21", _R4),
    2023: ("votingresults/", "2023-24_Budget_Revote_Results_FINAL.xlsx", 0, "2023-06-20", _R4),
    2024: ("votingresults/", "2024-25-budget-revote-results-final.xlsx", 0, "2024-06-18", _R4),
    2025: ("votingresults/", "2025-26-budget-revote-results.xlsx", 0, "2025-06-17", _R4),
    2026: ("votingresults/", "2026-27-budget-revote-results.xlsx", 0, "2026-06-16", _R4),
}
# Property Tax Report Cards: year -> (file, code, name and cap-test columns, first data row, sign that makes "room under the cap" positive)
CARDS = {
    2012: ("docs/2012-13_PTRC5_10_12_Full_Data_Post.xls", 0, 1, 18, 4, -1),
    2013: ("docs/2013-14_PTRC_5_10_13_post.xls", 0, 1, 15, 2, -1),
    2014: ("docs/2014-15_PTRC_revised_5_14_14_post.xlsx", 0, 1, 17, 4, -1),
    2015: ("docs/2015-16_PTRC_Final_5_12_15.xlsx", 0, 1, 23, 1, 1),
    2016: ("2016_17PTRC_Post_Final.xlsx", 0, 1, 23, 1, 1),
    2017: ("Copyof2017-18_PTRC_FINAL_Posting_5-15-17_POSTONLY_R.xlsx", 0, 1, 23, 1, 1),
    2018: ("2018-19PTRC5_11_18_Post_Final_000.xlsx", 0, 1, 23, 1, 1),
    2019: ("2019-20PTRCPost_R_ELW.xlsx", 0, 1, 23, 1, 1),
    2020: ("docs/2020-21-ptrc-sams-data.xlsx", 0, 1, 23, 1, 1),
    2021: ("docs/2021-22_PTRC.xlsx", 0, 1, 23, 1, 1),
    2022: ("docs/PTRC_2022-2023_FINAL.xlsx", 0, 1, 23, 1, 1),
    2023: ("docs/PTRC_23-24_FINAL.xlsx", 0, 1, 23, 1, 1),
    2024: ("docs/2024-25-ptrc-20240510-.xlsx", 0, 1, 23, 1, 1),
    2025: ("docs/2025-26-ptrc-20250509.xlsx", 0, 1, 23, 1, 1),
    2026: ("docs/2026-27-ptrc-final.xlsx", 0, 1, 23, 1, 1),
}
USE_CARDS = (2014, 2018)                # years whose yes/no column in the results file is wrong
BLANK_IS_NO = (2017, 2018)              # years whose results file marks only the "yes" districts
OVER_BY_PROPOSITION = {(2018, "NORTH BELLMORE UFSD")}
# June revotes that again asked for more than the cap, where the file does not say (see the docstring).
OVER_AGAIN = {2013: {"NEWCOMB CSD", "MANHASSET UFSD", "NORTH BABYLON UFSD"},
              2014: {"BRIDGEHAMPTON UFSD", "NORTHVILLE CSD", "BROOKFIELD CSD", "MINERVA CSD", "WEST IRONDEQUOIT CSD"},
              2016: {"JASPER-TROUPSBURG CSD", "FLORIDA UFSD", "TUCKAHOE COMN SD", "WAVERLY CSD"}}

# Spellings used once in a while -> the spelling of the coded files (2009-2012, 2014, 2015, 2017), which carry the state's
# six-digit district code. The code fixes the county and joins the report cards.
ALIAS = {
    "AUBURN ENLARGED CITY SCHOOL DISTRICT": "AUBURN CITY SD", "BELLMORE-MERRICK CHSD": "BELLMORE-MERRICK CENTRAL HS DISTRICT",
    "BLIND BROOK": "BLIND BROOK-RYE UFSD", "BLIND BROOK UFSD": "BLIND BROOK-RYE UFSD",
    "BRIDGEWATER-WEST WINFIELD CSD": "MOUNT MARKHAM CSD", "BOUQUET VALLEY CSD": "BOQUET VALLEY CSD",
    "CENTRAL VALLEY": "CENTRAL VALLEY CSD (ILION-MOHAWK)", "CENTRAL VALLEY CSD": "CENTRAL VALLEY CSD (ILION-MOHAWK)",
    "CHAZY CRSD": "CHAZY UFSD", "CORNING-PAINTED POST AREA SD": "CORNING CITY SD",
    "CORTLAND ENLARGED CITY SCHOOL DISTRICT": "CORTLAND CITY SD", "CORTLAND ENLARGED CSD": "CORTLAND CITY SD",
    "CORTLAND ENLARGED CITY SD": "CORTLAND CITY SD", "GEVEVA CITY SD": "GENEVA CITY SD",
    "MANCHESTER-SHORTSVILLE CSD": "MANCHESTER-SHORTSVILLE CSD (RED JACK", "NY MILLS UFSD": "NEW YORK MILLS UFSD",
    "NEW YORK MILLS UNION FREE SCHOOL DISTRICT": "NEW YORK MILLS UFSD",
    "DELAWARE ACADEMY AT DELHI": "DELAWARE ACADEMY & CSD", "DERUYTER CENTRAL SCHOOL DISTRICT": "DE RUYTER CSD",
    "DERUYTER CSD": "DE RUYTER CSD", "EAST BLOOMFIELD CSD": "BLOOMFIELD CSD",
    "EASTPORT-SOUTH MANOR CSD": "EASTPORT-S. MANOR CSD", "EDINBURG CSD": "EDINBURG COMN SD",
    "ELIZABETHTOWN-LEWIS-WESTPORT CSD": "BOQUET VALLEY CSD", "GENESEE VALLEY CSD": "GENESEE VALLEY CSD AT ANGELICA-BELMO",
    "GLENS FALLS CMN SD": "GLENS FALLS COMN SD/ABRAHAM WING", "GLENS FALLS COMMON SD": "GLENS FALLS COMN SD/ABRAHAM WING",
    "GORHAM-MIDDLESEX CSD": "GORHAM-MIDDLESEX CSD (MARCUS WHITMAN",
    "GORHAM-MIDDLESEX CSD (MARCUS WHITMAN)": "GORHAM-MIDDLESEX CSD (MARCUS WHITMAN", "HIGHAND CSD": "HIGHLAND CSD",
    "HIGHLAND FALLS-FORT MONTGOMERY CSD": "HIGHLAND FALLS CSD", "HONEOY FALLS-LIMA CSD": "HONEOYE FALLS-LIMA CSD",
    "ICHABOD CRANE CSD": "KINDERHOOK (ICHABOD CRANE) CSD", "KENMORE-TOWN OF TONAWANDA UFSD": "KENMORE-TONAWANDA UFSD",
    "KESHEQUA CSD (DALTON-NUNDA)": "DALTON-NUNDA CSD (KESHEQUA)", "KINGSTON CS": "KINGSTON CITY SD",
    "LAFARGEVILLE CSD": "LA FARGEVILLE CSD", "LAFAYETTE CENTRAL SCHOOL DISTRICT": "LA FAYETTE CSD",
    "LAFAYETTE CSD": "LA FAYETTE CSD", "LAKE PLAICD CSD": "LAKE PLACID CSD", "LAKE SHORE": "EVANS-BRANT CSD (LAKE SHORE)",
    "LOWVILLE ACADEMY": "LOWVILLE ACAD & CSD", "LOWVILLE CSD": "LOWVILLE ACAD & CSD",
    "MARYVALE UFSD": "CHEEKTOWAGA-MARYVALE UFSD", "NEW HYDE PK-GARDEN CITY PK UFSD": "NEW HYDE PARK-GARDEN CITY PARK UFSD",
    "NEW SUFFOLK COMMON SD": "NEW SUFFOLK COMN SD", "NORTH GRENBUSH UFSD": "NORTH GREENBUSH COMN SD (WILLIAMS)",
    "NORTH ROCKLAND CSD": "HAVERSTRAW-STONY POINT CSD (NORTH RO",
    "NORTH ROCKLAND CENTRAL SCHOOL DISTRICT": "HAVERSTRAW-STONY POINT CSD (NORTH RO", "NORTHEAST CSD": "WEBUTUCK CSD",
    "NORTHPORT-E. NORTHPORT UFSD": "NORTHPORT-EAST NORTHPORT UFSD",
    "OPPENHEIM-EPHRATAH-ST. JOHNSVILLE CSD": "OPPENHEIM-EPHRATAH-ST JOHNSVILLE CSD", "OXFORD": "OXFORD ACAD & CSD",
    "OXFORD ACADEMY & CSD": "OXFORD ACAD & CSD", "PENFIED CSD": "PENFIELD CSD", "PIONEER-YORKSHIRE CSD": "PIONEER CSD",
    "YORKSHIRE-PIONEER CSD": "PIONEER CSD", "PISECO COMMON SD": "PISECO COMN SD", "PLATTSBRUGH CITY SD": "PLATTSBURGH CITY SD",
    "ROTTERDAM-MOHONASEN CSD": "MOHONASEN CSD", "SAGAPONACK CSD": "SAGAPONACK COMN SD",
    "SEWANHAKA CHSD": "SEWANHAKA CENTRAL HS DISTRICT", "SOUTHWESTERN": "SOUTHWESTERN CSD AT JAMESTOWN",
    "SOUTHWESTERN CSD": "SOUTHWESTERN CSD AT JAMESTOWN", "SPRINGVILLE GRIFFITH INSTITUTE": "SPRINGVILLE-GRIFFITH INST CSD",
    "SUFFERN CENTRAL SCHOOL DISTRICT": "RAMAPO CSD (SUFFERN)", "SUFFERN CSD": "RAMAPO CSD (SUFFERN)",
    "SUFFERN CSD (RAMAPO)": "RAMAPO CSD (SUFFERN)", "TARRYTOWN": "UFSD-TARRYTOWNS", "TUCKAHOE COMMON SD": "TUCKAHOE COMN SD",
    "UNION SPRINGS CENTRAL SCHOOL DISTRICT": "UNION SPRINGS CSD", "VALLEY CSD": "VALLEY CSD (MONTGOMERY)",
    "VALLEY STREAM CHSD": "VALLEY STREAM CENTRAL HS DISTRICT", "VERNON VERONA SHERRILL CSD (SHERRILL CITY)": "SHERRILL CITY SD",
    "WAINSCOTT COMMON SD": "WAINSCOTT COMN SD", "WAINSCOTT SD": "WAINSCOTT COMN SD", "WINDHAM": "WINDHAM-ASHLAND-JEWETT CSD",
    "WINDHAM CSD": "WINDHAM-ASHLAND-JEWETT CSD",
}
# Coded-file spelling -> the name in the federal district list, where the two differ too much to be matched.
FEDERAL = {
    "BLOOMFIELD CSD": "East Bloomfield CSD", "COMSEWOGUE UFSD": "Brookhaven-Comsewogue UFSD",
    "GLENS FALLS COMN SD/ABRAHAM WING": "Glens Falls Common SD", "MOHONASEN CSD": "Rotterdam-Mohonasen CSD",
    "UNATEGO CSD": "Otego-Unadilla CSD", "OWEN D. YOUNG CSD": "Van Hornesville-Owen D. Young CSD",
    "PIONEER CSD": "Yorkshire-Pioneer CSD", "WEBUTUCK CSD": "Northeast CSD", "WEBUTUCK CSD (NORTHEAST)": "Northeast CSD",
    "DELAWARE ACADEMY & CSD": "Delhi CSD", "UFSD-TARRYTOWNS": "Union Free School District of the Tarrytowns",
    "CENTRAL VALLEY CSD (ILION-MOHAWK)": "Central Valley CSD at Ilion-Mohawk", "EASTPORT": "Eastport UFSD",
    "EASTPORT-S. MANOR CHS": "Eastport-South Manor Central HS District", "EASTPORT-S. MANOR CSD": "Eastport-South Manor CSD",
    "HAVERSTRAW-STONY POINT CSD (NORTH RO": "Haverstraw-Stony Point CSD (North Rockland)",
    "GORHAM-MIDDLESEX CSD (MARCUS WHITMAN": "Gorham-Middlesex CSD (Marcus Whitman)",
    "GENESEE VALLEY CSD AT ANGELICA-BELMO": "Genesee Valley CSD at Angelica-Belmont",
    "MANCHESTER-SHORTSVILLE CSD (RED JACK": "Manchester-Shortsville CSD (Red Jacket)",
    "KINDERHOOK (ICHABOD CRANE) CSD": "Kinderhook CSD (Ichabod Crane)", "LEROY CSD": "Le Roy CSD",
    "LOWVILLE ACAD & CSD": "Lowville Academy & CSD", "OXFORD ACAD & CSD": "Oxford Academy & CSD",
    "RAMAPO CSD (SUFFERN)": "Suffern CSD", "VALLEY CSD (MONTGOMERY)": "Valley CSD (Montgomery)",
}
EXTRA_CODE = {"BOQUET VALLEY CSD": "151801", "ROCKLAND CSD": "591303"}   # younger than the coded files; codes from the report cards
EXTRA_COUNTY = {"CANISTEO CSD": "Steuben", "GREENWOOD CSD": "Steuben", "EASTPORT": "Suffolk", "SOUTH MANOR UFSD": "Suffolk",
                "EASTPORT-S. MANOR CHS": "Suffolk", "MAPLEWOOD COMN SD": "Albany"}
COUNTY = dict(zip([f"{i:02d}" for i in (*range(1, 29), *range(40, 69))], (
    "Albany Allegany Broome Cattaraugus Cayuga Chautauqua Chemung Chenango Clinton Columbia Cortland Delaware Dutchess Erie Essex "
    "Franklin Fulton Genesee Greene Hamilton Herkimer Jefferson Lewis Livingston Madison Monroe Montgomery Nassau Niagara Oneida "
    "Onondaga Ontario Orange Orleans Oswego Otsego Putnam Rensselaer Rockland St.Lawrence Saratoga Schenectady Schoharie Schuyler "
    "Seneca Steuben Suffolk Sullivan Tioga Tompkins Ulster Warren Washington Wayne Westchester Wyoming Yates").split()))
COUNTY = {k: v.replace("St.", "St. ") for k, v in COUNTY.items()}
CODED = (2009, 2010, 2011, 2012, 2014, 2015, 2017)

# Rows that need a hand. Key: (year, row in the sheet of first votes).
SWAPPED = {(2006, 873): (416, 480), (2006, 874): (976, 638)}    # Tuckahoe UFSD and the Tarrytowns have each other's counts:
                                                                # Tuckahoe is marked lost with 976-638 and revoted in June
OWNER = {(2024, 318): "FORESTVILLE CSD", (2025, 525): "SOUTH JEFFERSON CSD"}     # name missing on the row
SKIP = ({(2024, r) for r in (*range(916, 919), *range(1036, 1043))}              # names and counts are on different lines
        | {(2025, r) for r in (523, 524, 526, 527, 528)}                         # five districts entered twice
        | {(2025, 1067)}                                                         # sum of the three propositions below it
        | {(2023, 712)})                                                         # 85 to renovate a house, 145 to remove it: no yes or no
CELLS = {(2018, 816): ([532, 525], [140, 145]), (2019, 34): ([606, 633], [170, 139]),       # slashes missing or misplaced;
         (2019, 38): ([2150, 1967], [1049, 1171])}                                         # the totals confirm the reading
PROSE = {   # several propositions written out in one cell
    (2023, 185): [("School Buses", 644, 220), ("Electric School Bus", 570, 295), ("Transportation for students within city limits", 684, 177)],
    (2023, 187): [("Bus Replacement Plan", 1173, 1004), ("Student BOE Member", 2018, 454)],
    (2023, 192): [("Use of 2022 Capital Reserve Fund", 289, 66),
                  ("Reconstruction/Renovation/Improvement of Certain Facilities", 275, 82), ("2023 Capital Reserve Fund", 286, 69)],
    (2023, 193): [("Vehicles", 747, 676), ("Capital reserve", 1054, 367), ("Red Hook Library", 1038, 392),
                  ("Tivoli Free Library", 1056, 371), ("Student BOE member", 1202, 228)],
    (2024, 205): [("Bus Replacement Plan", 954, 607), ("Capital Reserve", 953, 610)],
    (2024, 207): [("Vehicle Purchase", 153, 56), ("Capital Reserve Expenditure", 157, 52)],
    (2024, 206): [("Bond Proposition 1", 278, 379), ("Bond Proposition 2", 234, 418), ("Bond Proposition 3", 208, 445)],
    (2024, 209): [("Bus Purchase", 261, 128), ("Repair Reserve", 295, 96), ("Student BOE Member", 327, 63)],
    (2024, 211): [("Vehicles", 1155, 789), ("Capital Project", 891, 1052), ("Red Hook Library", 1436, 511),
                  ("Tivoli Free Library", 1376, 570)],
    (2024, 1091): [("Bus Purchase", 421, 139)],
    (2024, 1092): [("Transportation Vehicle Replacement Reserve Fund", 427, 134)],
}

_NOT_DISTRICT = re.compile(r"^(STATEWIDE|TOTALS?\b|.*\bBOCES\b|.*EDUCATION DEPARTMENT|.*VOTE RESULTS|.*UPDATED|.*REVISED|DISTRICT( NAME)?$|"
                           r"\d|.*\bREVOTE\b|.*PROPERTY TAX|.*PROPOSITIONS|NOTE|\*|SCHOOL DISTRICT$|0$)", re.I)
_SEAT = re.compile(r"\b(boe|board)\b.{0,16}\bseats?\b|\bmember election|\btrustees?\b", re.I)
_NOT_SEAT = re.compile(r"student|ex.?off?ici|reduc|decreas|number of|at large", re.I)
_CHSD_BUDGET = re.compile(r"\b(s?chsd|central (hs|high school)( district)?)\b.*budget|^sewanhaka chsd$", re.I)
_LIBRARY = re.compile(r"\blib(r|a)\w*r\w*\b|museum|youth association", re.I)        # paid by a tax line of its own (Education Law s. 259)
_CULTURE = re.compile(_LIBRARY.pattern + r"|youth (council|assoication|program)|recreation|arts center|historical society", re.I)
_NO_SUBJECT = re.compile(r"(prop\w*\.?)?\s*(#|no\.?)?\s*\d*\s*[:.-]?", re.I)
_OLD_MONEY = re.compile(r"\breserv|\bleas(e|ing)|outlay|transfer|unexpended|\bmodif|\bexten|\bexpand|increase|add funding|rebate|"
                        r"\buse of\b|\bfinancing|\bles\b", re.I)
_BUILD = re.compile(r"cap(it|ti)al (building )?(project|improvement|construction)|construction|renovat|improvement project|building project|"
                    r"\balterations?\b|additions? to|"
                    r"facilit(y|ies) (project|improvement|upgrade)", re.I)
_GOVERN = re.compile(r"\bboe\b|\bboard (member|seat|term|of ed)|school board|student (board|member|rep)|ex.?off?icio|board members|"
                     r"voter registration|continuous registration|senior to serve on board|student x officio|\bterms? of office", re.I)
_MONEY = re.compile(r"\$\s?(\d{1,3}(?:,\s?\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)\s*(million|mil\b|m\b|k\b)?", re.I)


def fetch() -> None:
    """Download the workbooks, and from each report card keep the district code, name and cap-test line only."""
    DIR.mkdir(parents=True, exist_ok=True)
    sh = Path(__file__).resolve().parents[1] / "fetch.sh"
    for folder, file, *_ in (*FIRST.values(), *REVOTE.values()):
        if (DIR / file).exists():
            continue
        subprocess.run(["bash", str(sh), f"{BASE}{folder}{file}", str(DIR / file)], check=True)
        time.sleep(1)
    if CAP.exists():
        return
    with tempfile.TemporaryDirectory() as tmp:
        for file, *_ in CARDS.values():
            subprocess.run(["bash", str(sh), f"{BASE}propertytax/{file}", str(Path(tmp) / Path(file).name)], check=True)
            time.sleep(1)
        extract_cap_test(Path(tmp))


def extract_cap_test(folder: Path) -> pd.DataFrame:
    out = []
    for year, (file, code, name, col, start, sign) in CARDS.items():
        d = pd.read_excel(folder / Path(file).name, sheet_name=0, header=None, usecols=[code, name, col], dtype=str)
        d.columns = ["code", "name", "room"]
        d = d.iloc[start:]
        d = d[d["code"].astype("string").str.fullmatch(r"\d{5,6}(\.0)?", na=False)]
        out.append(pd.DataFrame({"year": year, "code": d["code"].str.replace(".0", "").str.zfill(6), "name": d["name"].str.strip(),
                                 "room": sign * pd.to_numeric(d["room"], errors="coerce")}))
    out = pd.concat(out, ignore_index=True)
    out.to_csv(CAP, index=False)
    return out


def _clean(name) -> str | None:
    """'Suffern CSD (Ramapo) ***voted on May 11, 2021' -> 'SUFFERN CSD (RAMAPO)'; None for a row that is not a district."""
    if name is None or pd.isna(name):
        return None
    s = re.sub(r"(?<=.)\*.*|\[.*?\]|-\s*Contingent.*|Additional Prop.*|Power Outage.*", "", str(name), flags=re.I)
    s = re.sub(r"\s+", " ", s).strip().upper()
    return None if not s or _NOT_DISTRICT.match(s) else s


def _count(cell) -> float:
    s = "" if cell is None or pd.isna(cell) else re.sub(r"\.0$", "", str(cell).strip()).replace(",", "").strip("` '")
    return float(s) if s.isdigit() else np.nan


def _several(cell, year) -> list[float]:
    """'333/329' -> [333, 329]. A cell such as 12/15 that the spreadsheet took for a date is turned back."""
    s = "" if cell is None or pd.isna(cell) else str(cell).strip()
    m = re.match(r"(\d{4})-(\d\d)-(\d\d) 00:00:00$", s)
    if m:
        y, a, b = map(int, m.groups())
        return [a, b] if y == year else [a, b, y % 100]
    if re.fullmatch(r"0?\.\d+", s):          # a share, not a count
        return []
    return [float(v) for v in re.findall(r"\d+", re.sub(r"\.0$", "", s))]


def _flag(p, d) -> bool | None:
    p, d = (str(v).strip().upper() if v is not None and pd.notna(v) else "" for v in (p, d))
    yes, no = p in ("1", "1.0", "P"), d in ("1", "1.0", "D")
    return True if yes and not no else False if no and not yes else None


def _yesno(cell) -> str:
    s = "" if cell is None or pd.isna(cell) else str(cell).strip().upper()
    return s[:1] if s[:1] in ("Y", "N") else ""


def _read(file, sheet):
    d = pd.read_excel(DIR / file, sheet_name=sheet, header=None, dtype=str)
    return [(i + 1, [None if pd.isna(v) else v for v in r]) for i, r in enumerate(d.itertuples(index=False))]


def _pretty(u: str) -> str:
    s = re.sub(r"[A-Za-z]+", lambda m: m.group().capitalize(), u.lower())
    s = re.sub(r"\b(Csd|Ufsd|Sd|Hs)\b", lambda m: m.group().upper(), s)
    s = re.sub(r"\bComn SD\b", "Common SD", s)
    return re.sub(r"\bMcgraw\b", "McGraw", re.sub(r"(?<=[ -])(At|Of|The|On)(?=[ -])", lambda m: m.group().lower(), s))


def _propositions(year, row, r, cols) -> list[tuple]:
    """(text, yes, no, result or None) for the extra questions on one line."""
    p, d, y, n = (r[c] if c < len(r) else None for c in cols[:4])
    text = r[cols[4]] if cols[4] is not None and cols[4] < len(r) else None
    if (year, row) in PROSE:
        return [(t, a, b, None) for t, a, b in PROSE[year, row]]
    ys, ns = CELLS.get((year, row)) or (_several(y, year), _several(n, year))
    if text is not None:
        return [(text, ys[0] if ys else np.nan, ns[0] if ns else np.nan, _flag(p, d))]
    if not ys and not ns:
        return []
    if len(ys) != len(ns):
        return [(None, np.nan, np.nan, None)]
    letters = re.findall(r"[PD]", str(p or "").upper())
    if "D" in letters and len(letters) == len(ys):                  # "P/P/D" written in one cell, in the order of the counts
        return [(None, a, b, k == "P") for a, b, k in zip(ys, ns, letters)]
    won, lost = str(p or "").upper().count("P"), str(d or "").upper().count("D")
    same = True if won and not lost else False if lost and not won else None
    if year in (2014, 2015, 2016, 2017):      # these files count results; a single one can still be read off
        same = {("1", "0"): True, ("0", "1"): False}.get((str(p).replace(".0", ""), str(d).replace(".0", ""))) if len(ys) == 1 else None
    return [(None, a, b, same) for a, b in zip(ys, ns)]


def _mechanism(text: str) -> str:
    if re.search(r"\bbonds?\b|\bborrow", text, re.I) and not re.search("rebate", text, re.I):
        return "bond"
    if _LIBRARY.search(text):
        change = r"transfer|\bsale\b|reserve|as a school district|establish|utilize|\bend\b|eliminate|transportation"   # not a tax for the library
        return "other" if re.search(change, text, re.I) else "property_tax"
    if _GOVERN.search(text):
        return "governance"
    # A New York school building project needs a vote because it is paid by a tax in instalments and a loan against it
    # (Education Law s. 416, Local Finance Law s. 37). Questions that only move, extend or spend money already there are "other".
    if _BUILD.search(text) and (not _OLD_MONEY.search(text) or re.match(r"capital project\W+\$", text, re.I)):
        return "bond"
    return "other"


def _amount(text: str) -> float:
    found = set()
    for m in _MONEY.finditer(text):
        k = (m.group(2) or "").lower()
        found.add(float(re.sub(r"[ ,]", "", m.group(1))) * (1e6 if k.startswith("m") else 1e3 if k == "k" else 1))
    return found.pop() if len(found) == 1 and max(found, default=0) >= 1000 else np.nan


def load() -> pd.DataFrame:
    rows = []          # one dict per question, still with the source's spelling of the district
    codes = {}         # spelling -> state district code
    for year, (_, file, sheet, date, c) in FIRST.items():
        owner = None
        for row, r in _read(file, sheet):
            u = OWNER.get((year, row)) or _clean(r[c["name"]])
            if (year, row) in SKIP:
                owner = None
                continue
            raw = str(r[c["name"]] or "")
            if u:
                owner = u
                if year in CODED and re.fullmatch(r"\d{5,6}(\.0)?", str(r[c["code"]])):
                    codes.setdefault(u, []).append(str(r[c["code"]]).replace(".0", "").zfill(6))
            elif raw.strip() and (year, row) not in PROSE:
                owner = None                                      # a heading or a total ends the block
            when = "2021-05-11" if re.search(r"voted on May 11", raw) else date
            base = dict(year=year, vote="first", date=when, file=file, row=row, u=owner)
            p, d, y, n = (r[k] for k in c["vote"])
            y, n = SWAPPED.get((year, row)) or (_count(y), _count(n))
            if u or (y == y and n == n and not raw.strip()):      # the second case: counts on a line without a name
                if not u:
                    base["u"] = owner = None
                rows.append(dict(base, kind="budget", yes=y, no=n, passed=_flag(p, d),
                                 need=_yesno(r[c["need"]]) if c["need"] is not None else ""))
            if c["prop"] and (owner or (year, row) in PROSE):
                if owner is None:
                    base["u"] = "WILLIAMSON CSD"                  # its last proposition stands on the "Total" line
                got = _propositions(year, row, r, c["prop"])
                for k, (t, a, b, res) in enumerate(got, 1):
                    rows.append(dict(base, kind="proposition", text=t, k=k, of=len(got), yes=a, no=b, passed=res))
    for year, (_, file, sheet, date, c) in REVOTE.items():
        above = None
        for row, r in _read(file, sheet):
            r = r + [None] * 20
            name = str(r[c["name"]] or "")
            if c.get("paired"):
                again = re.search(r"RE-?VOTE:", name, re.I)
                if not again and "FIRST VOTE" not in name.upper():
                    above = _clean(name) or above
                    continue
                u = above if again else "ELDRED CSD"             # Eldred's first vote was put off by a power cut to June 19
                first = not again
            else:
                u, first = _clean(name), False
            y, n = _count(r[c["yes"]]), _count(r[c["no"]])
            if isinstance(c["result"], tuple):
                res = _flag(r[c["result"][0]], r[c["result"][1]])
            else:
                res = {"P": True, "D": False}.get(str(r[c["result"]] or "").strip().upper()[:1])
            if not u or (res is None and not (y == y and n == n)):
                continue
            if res is None and y == 0 and n == 0:
                continue
            base = dict(year=year, vote="first" if first else "revote", date=date, file=file, row=row, u=u)
            rows.append(dict(base, kind="budget", yes=y, no=n, passed=res, need=_yesno(r[c["need"]]) if "need" in c else ""))
            if "prop" in c:
                got = _propositions(year, -row, r, c["prop"])
                for k, (t, a, b, res) in enumerate(got, 1):
                    rows.append(dict(base, kind="proposition", text=t, k=k, of=len(got), yes=a, no=b, passed=res))
    d = pd.DataFrame(rows)
    d["u"] = d["u"].map(lambda u: ALIAS.get(u, u) if isinstance(u, str) else None)
    # A district named again beside each further proposition has no second budget.
    blank = (d["kind"] == "budget") & d["yes"].isna() & d["no"].isna() & d["passed"].isna()
    other = d[(d["kind"] == "budget") & ~blank].groupby(["year", "vote"])["u"].agg(set).to_dict()
    d = d[~(blank & np.array([q.u in other.get((q.year, q.vote), ()) for q in d.itertuples()]))].reset_index(drop=True)

    # state code -> one name and county for all years
    code = {ALIAS.get(u, u): pd.Series(v).mode()[0] for u, v in codes.items()} | EXTRA_CODE
    core = {}
    for u, v in code.items():
        core.setdefault(school_key(u)[0], set()).add(v)
    for u in d["u"].dropna().unique():
        if u not in code and u not in EXTRA_COUNTY and len(core.get(school_key(u)[0], ())) == 1:
            code[u] = next(iter(core[school_key(u)[0]]))
    d["code"] = d["u"].map(code)
    usual = d[d["year"].isin(CODED) & (d["vote"] == "first")].dropna(subset=["code"]).sort_values("year").groupby("code")["u"].last()
    d["official"] = d["code"].map(usual).fillna(d["u"])
    d["gov_name"] = d["official"].map(lambda u: FEDERAL.get(u) or _pretty(u) if isinstance(u, str) else None)
    d["county"] = d["code"].str[:2].map(COUNTY).fillna(d["u"].map(EXTRA_COUNTY))

    # which budgets needed 60%
    cap = pd.read_csv(CAP, dtype={"code": str}).drop_duplicates(["year", "code"]).set_index(["year", "code"])["room"]
    def threshold(q):
        if q.kind == "proposition" or q.year < 2012:
            return 50.0
        if (q.year, q.official) in OVER_BY_PROPOSITION and q.vote == "first":
            return 60.0
        if q.vote == "revote" and q.year in OVER_AGAIN:
            return 60.0 if q.official in OVER_AGAIN[q.year] else 50.0
        if q.vote == "revote" and q.year == 2012:
            return np.nan
        room = cap.get((q.year, q.code), np.nan) if q.vote == "first" else np.nan
        flag = q.need or ("N" if q.year in BLANK_IS_NO else "")
        if (q.year in USE_CARDS or not flag) and room == room:
            flag = "Y" if room < 0 else "N"
        return {"Y": 60.0, "N": 50.0}.get(flag, np.nan)
    d["threshold"] = [threshold(q) for q in d.itertuples()]
    met = np.where(d["threshold"] == 60, d["yes"] >= 0.6 * (d["yes"] + d["no"]) - 1e-9, d["yes"] > d["no"])
    stated = d["passed"].notna()
    d["passed"] = np.where(stated, d["passed"], np.where((d["yes"] + d["no"] > 0) & d["threshold"].notna(), met, None))

    prop = d["kind"] == "proposition"
    d["text"] = d["text"].astype("string").str.replace(r"\s+", " ", regex=True).str.strip()
    d.loc[d["text"].fillna("").map(lambda t: bool(_NO_SUBJECT.fullmatch(t))), "text"] = pd.NA
    named = prop & d["text"].notna()
    d = d[~(named & d["text"].map(lambda t: bool(_SEAT.search(t) and not _NOT_SEAT.search(t)) or bool(_CHSD_BUDGET.search(t))
                                  if pd.notna(t) else False))]
    prop, named = prop.loc[d.index], named.loc[d.index]
    season = d["year"].astype(str) + "-" + ((d["year"] + 1) % 100).map("{:02d}".format)
    d["title"] = np.where(~prop, "School budget for " + season + np.where(d["vote"] == "first", ", first vote", ", June revote")
                          + np.where(d["threshold"] == 60, "; tax levy above the state cap, so 60% needed", ""), None)
    d.loc[prop, "title"] = [f"School district proposition, subject not given by the source ({k:.0f} of {n:.0f} on this line)"
                            for k, n in zip(d.loc[prop, "k"], d.loc[prop, "of"])]
    d.loc[named, "title"] = "School district proposition: " + d.loc[named, "text"]
    text = d["text"].fillna("")
    mech = np.where(~prop, "budget", np.where(named, text.map(_mechanism), "other"))
    d["amount"] = np.where(named, text.map(_amount), np.nan)
    return pd.DataFrame({
        "source": "ny_nysed", "source_ref": d["file"] + " row " + d["row"].astype(str), "state": "NY", "date": d["date"],
        "gov_name": d["gov_name"], "gov_type": "school_district", "county": d["county"], "title": d["title"], "mechanism": mech,
        "purpose": np.where(~prop, "schools", np.where(~named, "unknown", np.where(text.map(lambda t: bool(_CULTURE.search(t))),
                                                                                  "parks_culture", "schools"))),
        "new_or_renewal": np.where(mech == "bond", "new", "unknown"),
        "amount": d["amount"],
        "amount_kind": np.where(d["amount"].isna(), None, np.where(mech == "bond", "principal", np.where(
            (mech == "property_tax") & text.str.contains("additional|increase", case=False), "annual_levy", "unknown"))),
        "yes": d["yes"], "no": d["no"], "threshold": d["threshold"], "passed": d["passed"],
        "passed_basis": np.where(stated.loc[d.index], "official", "computed"),
    })


if __name__ == "__main__":
    save("ny_nysed", load(), public=True)
