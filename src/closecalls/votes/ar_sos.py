"""Arkansas: local questions on the statewide election days of 2012-2026.

Source: the Secretary of State's results service, https://arkansas.tally-enr.com, which reads
https://enr-results-api.totalresults.com. It holds May and November 2012, 2014, March and November 2016, May and November 2018,
March and November 2020, May and November 2022, March and November 2024 and November 2026. The key of a question here is the
month of the election and the first eight characters of its contest number.

Result. "official" is the state's winner mark. It is "computed" where the state gives no mark (much of 2012, part of May 2014,
all of 2026), where a question had to be added up over two lists (MERGE), and where the state gave one number to two different
questions in two counties (SEPARATE), because the mark then belongs to their meaningless sum.
Threshold: a simple majority for every question. "Election Laws of Arkansas and Constitution, 2025 edition"
(https://www.sos.arkansas.gov/uploads/elections/Arkansas_Election_Laws_and_Constitution_2025_Edition.pdf) has the clauses:
  bonds                Amendment 62 (sections 1 and 2) and Code 26-74-205, 26-74-305: a majority of those voting on the question
  sales taxes          26-75-404, 26-75-503: a majority of those voting. The general laws (26-74-207 to 209, 26-75-207 to 209) ask for
                       approval by the voters and name no higher share
  lodging and food     26-75-602, 26-75-702    fire and ambulance dues  14-20-108    police and fire pensions  Amendment 31
  libraries            Amendments 30 (city) and 38 (county); the same majority raises, lowers or ends the tax
  alcohol              3-8-208, 3-8-310, 3-8-502, 3-3-210              annexation     14-40-303 (city and area counted together)
  local ordinances     Amendment 7                                       county offices Amendment 55 (section 2)
  form of government   14-47-106, 14-48-104
The state's record of local sales taxes (taxes()) agrees. It shows a tax that began within a year of 73 of the 108 yes votes,
27 of them won with only 50-55%. The other 35 are too recent, changed or prolonged an old tax, or are hidden by later changes;
one small town (St. Joe, 29 to 14 in 2024) is not on record. After 11 of 84 no votes a tax began too: nine times another question
had passed the same day, twice it began in October, which takes a later vote (November votes take effect from January to July).

Left out: 16 school taxes. Under the constitution (Article 14, section 3) every district votes on its rate every year, changed or
not, and a no leaves the old rate in force. The labels give the total rate and never speak of an increase, and the news reports
found say the rate was unchanged; an increase could still hide among them. Also left out: removals of officials, statewide
questions, and six questions whose town the state's list does not give.

Subject. The state gives a short label, often only an ordinance number. FACTS adds what the University of Arkansas Extension's
lists and fact sheets, county notices and reports, city pages and local news say, with a note in the title. What could be
learned only from a tax that appeared after a yes vote is not used, because it would exist for yes votes alone. For about 90
questions the subject stays unknown (UNKNOWN), and for most sales taxes the use is. A town's "tax" without another word is
taken to be a sales tax, the only common one that towns put to a vote.
Direction: yes is the answer "for". A note says so where yes ends or lowers a tax, repeals a rule, or allows alcohol.

Missing: votes on any other day, which is most school and many city votes. The state's list is not complete even for these days:
the vote of Calhoun County on park bonds (November 2024) and of Little Flock on a tax (March 2026) are not in it, and it shows no
votes for the taxes of Parkin and Van Buren (March 2026).
"""
from __future__ import annotations

import html
import json
import re
import subprocess
import time

import pandas as pd

from .. import geo
from ..geo import RAW
from ..purpose import purpose_from_text, renewal_from_text
from .common import save

DIR = RAW / "ar_sos"
AGENT = "natural-experiments-research/0.1"
API = "https://enr-results-api.totalresults.com"                            # what https://arkansas.tally-enr.com reads
TAXES = "https://www.dfa.arkansas.gov/office/taxes/excise-tax-administration/sales-use-tax/recent-changes-in-sales-use-tax/recent-changes-for-local-taxes/"
TAX_TABLE = "https://www.dfa.arkansas.gov/wp-content/uploads/cityCountyTaxTable_{}.pdf"
QUARTERS = ("Jul_Sep_2024", "Jan_Mar_2025", "Oct_Dec_2026")                 # the state keeps only some of its quarterly tables online
IS_QUESTION = re.compile(r"\s*(ind\s+|vote\s+)?(for|against|aganist|yes|no|in favor|opposed)\b", re.I)
YES = re.compile(r"\s*(ind\s+|vote\s+)?(for|yes|in favor( of)?)\b[\s:,\-–]*(\.(?!\d)\s*)?", re.I)
NO = re.compile(r"\s*(vote\s+)?(against|aganist|no|opposed)\b", re.I)
PRIMARY_2024 = "2024-03-05"                       # towns and their counties voted in the same few precincts: share says nothing

# One question listed once per county or once per voting area. The first key gives the place and the title.
MERGE = """
2012-11/195 2012-11/100
2012-11/158 2012-11/522
2012-11/168 2012-11/71
2012-11/766 2012-11/854
2012-11/907 2012-11/801
2012-05/396 2012-05/338
2016-11/717 2016-11/257
2022-05/68 2022-05/385
2022-11/1115 2022-11/438
2024-11/166 2024-11/532
2024-11/509 2024-11/447
2026-11/ba73fb86 2026-11/9d69e605
"""
SEPARATE = {'2016-11/485', '2018-05/169', '2020-11/42', '2022-11/115', '2022-11/447'}    # one contest number, two questions
LEAVE_OUT = {                                              # keys -> reason
    "statewide": "2012-11/725 2012-11/877",
    "removal of an official": """2012-11/156 2012-11/401 2012-11/521 2012-11/611 2012-11/634 2012-11/731 2012-11/919 2016-11/244 2016-11/245
        2016-11/549 2016-11/754 2024-11/105 2024-11/229 2024-11/507""",
    "a second copy or a remnant in the neighbouring county": "2012-11/51 2012-11/685 2016-03/100",
    "yearly school tax": """2016-11/169 2016-11/241 2016-11/340 2016-11/592 2016-11/621 2016-11/680 2016-11/778 2016-11/81 2018-05/14
        2018-05/195 2018-11/1048 2018-11/1210 2018-11/132 2018-11/168 2018-11/394 2018-11/397 2018-11/843 2018-11/886
        2020-11/87 2022-11/1170 2022-11/145 2022-11/183 2022-11/398 2022-11/729 2022-11/784 2022-11/853 2024-03/22
        2024-11/253 2024-11/349 2024-11/42 2024-11/424 2024-11/488 2024-11/612""",
    "place not known": "2012-11/136 2012-11/410 2012-11/658 2016-11/203 2020-11/252 2024-03/259",
}
PLACES = """
municipality|Trumann|2012-05/280
municipality|Damascus|2012-05/396
municipality|Sherwood|2012-11/158 2012-11/168 2012-11/195 2012-11/766 2012-11/907
municipality|Wynne|2012-11/518
municipality|Springdale|2012-11/696
municipality|Fort Smith|2012-11/871
municipality|Arkadelphia|2014-05/123
municipality|Little Flock|2014-05/128 2014-05/7
municipality|Greers Ferry|2014-05/91
municipality|Greenwood|2014-11/1024 2014-11/1068 2014-11/131 2014-11/388 2014-11/39 2014-11/484 2014-11/747 2014-11/751
municipality|Evening Shade|2014-11/1039
municipality|Batesville|2014-11/1111
municipality|DeValls Bluff|2014-11/1204 2014-11/348 2024-11/572
municipality|Pocahontas|2014-11/156
municipality|Moorefield|2014-11/953
municipality|Big Flat|2016-03/306
municipality|Russellville|2016-11/144 2024-11/219
municipality|Helena-West Helena|2016-11/38
municipality|Eureka Springs|2016-11/485/Carroll 2020-11/148 2020-11/46
municipality|Cedarville|2016-11/485/Crawford
municipality|East Camden|2016-11/52 2020-11/44
municipality|Norman|2018-11/1311
municipality|Arkansas City|2018-11/753 2022-11/573
municipality|Mountain Home|2020-03/141
municipality|Dumas|2020-03/73
municipality|Diamond City|2020-11/511
municipality|Green Forest|2020-11/554
municipality|Bald Knob|2022-05/15 2022-05/231
municipality|Cushman|2022-05/269
municipality|Cherokee Village|2022-05/68
municipality|Alpena|2022-11/1115
municipality|Jonesboro|2022-11/1243 2024-11/426
municipality|Decatur|2022-11/1376
municipality|Humnoke|2022-11/344
municipality|Paragould|2022-11/354
municipality|Waldenburg|2022-11/428
municipality|Weiner|2022-11/447/Poinsett 2022-11/857 2022-11/894
municipality|Cherry Valley|2022-11/724 2022-11/741
municipality|Brookland|2022-11/89
municipality|Kensett|2022-11/892 2024-11/442
municipality|Amity|2022-11/932
municipality|Emerson|2022-11/959
municipality|Greenland|2024-03/17 2024-03/206
municipality|West Memphis|2024-11/162
municipality|Tontitown|2024-11/163
municipality|Norfork|2024-11/167
municipality|Magnolia|2024-11/209 2024-11/329 2024-11/412 2024-11/97
municipality|Cotter|2024-11/336
municipality|Tillar|2024-11/509
municipality|Beebe|2024-11/618
municipality|Horseshoe Bend|2026-11/4256cc71
municipality|Black Rock|2026-11/59db60bf
municipality|Diamondhead|2026-11/ba73fb86
municipality|Blytheville|2026-11/bd9ad14e
county|Van Buren County|2014-05/146
county|Sebastian County|2014-11/54
county|Benton County|2014-11/554
county|Jefferson County|2016-11/139
county|Craighead County|2022-11/481
fire|South Malvern Rural Fire Protection District|2012-05/329
fire|Williford Volunteer Fire Department|2012-05/342
fire|Beebe Volunteer Fire Protection District|2012-11/289 2012-11/315
fire|Chimes Volunteer Fire Department|2016-11/32
fire|Gravesville Volunteer Fire Department|2016-11/581
fire|Cato Volunteer Fire Department|2022-11/193
fire|Liberty Volunteer Fire Department|2022-11/929
fire|Highway 286 Volunteer Fire Department|2022-11/991
fire|Pine Village Volunteer Fire Department|2024-03/154
fire|Avoca Fire and Rescue Department|2024-03/260
fire|Tontitown Area Fire District|2024-11/400
fire|Hickory Creek Volunteer Fire Department|2024-11/592
fire|Pleasant View Volunteer Fire Department|2024-11/634
fire|Pleasure Heights Volunteer Fire Department|2024-11/99
fire|Greenbrier Fire Department|2026-11/369531cb
fire|Northeast Benton County Fire and EMS (NEBCO)|2026-11/a42a794a 2026-11/a67c4ceb
fire|Bismarck Volunteer Fire Department|2026-11/f78f1d6b
ambulance|Eastern Carroll County Ambulance District|2016-11/188
area|Precinct 24|2012-11/170
area|Salem Township|2014-11/1104 2018-11/702
area|Whiteville Township|2014-11/633
area|Cave Township|2016-11/319
area|Shady Grove Township|2016-11/349
area|Des Arc Township|2020-11/164
area|Gray Township|2024-11/224
area|Prairie Township|2024-11/555
"""

# What the contest's own label leaves out or the automatic rules get wrong. keys|mechanism|purpose|renewal|amount|note; an empty
# field keeps the automatic value. The amount is in percent for sales and other taxes, mills for property taxes, dollars for bonds.
# Nothing here was inferred from what happened after the vote.
FACTS = """
2012-05/124|sales_tax|roads|new|0.25|quarter-cent tax for Ozark Regional Transit
2012-05/342|other_tax|public_safety|||fire dues
2012-05/13||public_safety|||
2012-05/224||public_safety|||
2012-05/253|other|other|||a city broadband service
2012-11/170|alcohol||||
2012-11/193|alcohol||||county-wide wet or dry vote
2012-11/372|other_tax|public_safety|||
2012-11/253 2012-11/901|other|water_sewer|||the record does not say what was asked about the irrigation district
2012-11/233|land_use|other|||zoning ordinance, Oldham Drive
2012-11/891|governance||||annexation
2012-11/158 2012-11/168 2012-11/195 2012-11/766 2012-11/907|governance||||annexation; votes of the city and the area together
2012-11/871|other|water_sewer|||automated trash collection
2012-11/179|other|other|||
2012-11/379 2012-11/164|sales_tax||||inferred: a sales tax
2012-11/876|governance||||four-year terms for aldermen
2012-11/696|alcohol||||Sunday sales
2012-11/709|governance|water_sewer|||a water and sewer committee
2012-11/478|governance|water_sewer|||a municipal water and sewer department
2014-05/323 2014-05/405|sales_tax|general|renewal||one of two linked questions: refund bonds and extend the half-cent sales tax; let the 1/8-cent tax repay street and park bonds
2014-05/93|bond|roads|new||street bonds, Boone Road first
2014-05/160|bond|parks_culture|new||park bonds
2014-05/31|sales_tax||||inferred: a sales tax
2014-11/1104|alcohol||||inferred: the same township voted on alcohol in 2018
2014-11/8|property_tax|public_safety|new|0.2|ambulance district with up to 0.2 mills
2014-11/554|other_tax|public_safety|new||emergency medical district, $40 a year per household; only the unincorporated area voted
2014-11/1107|alcohol||||county-wide wet or dry vote
2014-11/54|other|public_safety|||the record does not say what was asked about the ambulance service
2014-11/821|sales_tax||||inferred: a sales tax
2014-11/277|sales_tax||||
2014-11/1078|alcohol||||inferred: "local option" is the law's name for a vote on alcohol
2014-11/705|other|other|||
2014-11/1024 2014-11/747 2014-11/1068 2014-11/484 2014-11/131 2014-11/39 2014-11/388 2014-11/751|governance||||annexation, one of eight ordinances; inferred from the voting areas
2014-11/75|other_tax|unknown|||yes = ends the tax
2016-03/133|sales_tax|health|renewal|1|send the county's 1% hospital tax to building a new hospital
2016-03/219||public_safety||0.25|jail
2016-03/38||public_safety||0.75|jail
2016-03/151||roads|new|0.25|public transit, Rock Region Metro
2016-03/259|bond|roads|new||bonds
2016-03/53|bond|roads|new||bonds
2016-03/57|bond|parks_culture|new||bonds
2016-03/66|bond|water_sewer|new||bonds
2016-03/108 2016-03/306|sales_tax|||1|
2016-11/188|property_tax|public_safety|new||tax for a new ambulance district
2016-11/349|alcohol||||
2016-11/184|sales_tax|public_safety||1|
2016-11/213|property_tax|parks_culture|||inferred: a property tax, the way county libraries are paid
2016-11/285|property_tax|parks_culture|||inferred: the county library's property tax; the label is cut off
2016-11/717|sales_tax||||inferred: a sales tax
2016-11/532|sales_tax|public_safety|||
2016-11/694|other|roads|||a second access to the Emerald Mountain subdivision
2018-05/169/Lincoln||public_safety|||jail
2018-05/252||public_safety|||jail
2018-05/221|sales_tax|water_sewer||0.625|water improvement bonds and tax
2018-11/621|sales_tax|public_safety|new||county sales tax for the jail and sheriff
2018-11/454|other|other|||a county vote before officials may back a casino
2018-11/598|sales_tax|schools|new|0.375|career and technical centre
2018-11/324||public_safety||0.5|jail
2018-11/941||public_safety||0.25|jail
2018-11/589||public_safety|||
2018-11/318|governance||||longer, staggered council terms
2020-03/125||other|||
2020-03/28||health|||
2020-03/185|sales_tax|public_safety|||
2020-03/179||public_safety|new|0.25|emergency communications
2020-11/18 2020-11/436|other|other|||keep the Confederate monument, a county ordinance put to voters
2020-11/437||public_safety|||emergency services
2020-11/155|sales_tax|schools|renewal|0.25|tax for the University of Arkansas - Fort Smith
2020-11/148|alcohol||||yes = make the public drinking district permanent
2020-11/46|alcohol||||yes = allow a public drinking district with an end date
2020-11/23|other_tax|unknown|||
2020-11/274|other_tax|public_safety|new||
2020-11/554|alcohol||||Sunday sales in bars and clubs
2020-11/469|alcohol||||alcohol by the glass
2022-05/269|sales_tax|||1|
2022-05/115|sales_tax|general|renewal|0.25|fire department and parks
2022-05/240||water_sewer|renewal|0.75|83% for sewers under a court decree, 17% for police
2022-11/481||parks_culture|||yes = lowers the tax; only the area outside Jonesboro voted
2022-11/1243||parks_culture|||yes = lowers the tax
2022-11/1192||other|new|0.25|
2022-11/1344|alcohol||||county-wide wet or dry vote
2022-11/728|governance||||four-year staggered council terms
2022-11/724 2022-11/741|other|other|||
2022-11/959|sales_tax||||inferred: a sales tax
2022-11/354|governance||||partisan city elections
2022-11/331|sales_tax|general|renewal|1|keep the split of the permanent 1% tax: streets 40%, police 20%, fire 20%, general 20%
2024-03/260|other_tax|public_safety|new||annual fire dues from $50 to $125
2024-03/154|other_tax|public_safety|||
2024-03/146||public_safety|new|0.5|
2024-03/121||roads|new|13169600|
2024-03/167|||renewal|3500000|
2024-03/230|bond|parks_culture|new|2618700|
2024-03/25||public_safety|new|1560000|
2024-03/53|bond|parks_culture|new|26000000|repaid from the existing 1% sales tax
2024-03/18|alcohol||||Sunday sales
2024-11/224 2024-11/555|alcohol||||
2024-11/128||health|new|10000000|
2024-11/476|sales_tax|health|renewal||use an existing sales tax to repay the hospital bonds
2024-11/480|sales_tax|public_safety|new|0.5|temporary tax for jail bonds
2024-11/25||public_safety||1|
2024-11/276||parks_culture|||yes = lowers the tax
2024-11/592 2024-11/99|other_tax|public_safety|new||fire dues from $40 to $100 a year
2024-11/634|other_tax|public_safety|||
2024-11/400|other_tax|public_safety|||dues of $75 a home and $200 a business, put on the property tax bill
2024-11/409 2024-11/651|sales_tax|||1|one of two 1% taxes: one for streets and drainage to 2034, one for the fire department
2024-11/181|bond|general|new|3235000|city administration and police building, repaid by 8.5 mills
2024-11/440||||3|
2024-11/155|other_tax|other||3|yes = ends the 3% lodging and restaurant tax
2024-11/248|alcohol||||Sunday sales
2024-11/545||general|new|1.5|replaces a 1% tax; first repays sewer bonds
2024-11/69||water_sewer|new|8500000|
2024-11/616|property_tax|public_safety|renewal|0.6|fire pension fund
2024-11/459|governance||||annexation
2024-11/197|governance||||one alderman per ward, staggered four-year terms
2024-11/579|sales_tax|general|new|0.375|operations
2024-11/569|sales_tax|general|new|0.625|capital projects, to 2035
2024-11/325 2024-11/454|sales_tax||||inferred: a sales tax
2024-11/167|land_use||||yes = repeal the ordinance that allows short-term rentals
2024-11/426|property_tax|parks_culture||1|Craighead County Jonesboro Public Library
2024-11/107|||renewal|1400000|
2024-11/163|||new|1100000|
2024-11/331|||new|7100000|
2024-11/368|||new|5500000|
2024-11/5|||new|7100000|
2024-11/625||water_sewer|||drainage
2026-11/14151ef5||public_safety||0.25|criminal justice buildings, to March 2037
2026-11/dedaea90||roads||1|
2026-11/912ea777|governance||||merge the offices of treasurer and collector
2026-11/aa83145d||roads||1|70% roads, 30% law enforcement, ambulance and solid waste
2026-11/2c50919e|sales_tax|roads|renewal|0.625|
2026-11/a023123e|bond|parks_culture|new|34800000|library bonds repaid by 0.9 mills
2026-11/90d566a1||health|new|13500000|repaid from the county's existing 0.75% sales tax
2026-11/985a01ac||roads|new|1|from 2 to 3 mills
2026-11/a9f56472||public_safety||1|
2026-11/95128cda|property_tax|health|new|1|
2026-11/8bf650bb||public_safety||0.25|jail, sheriff, courts and 911
2026-11/417b3945||general||0.5|roads, law enforcement, emergency services
2026-11/4e7065ff|property_tax|parks_culture|||yes = cuts the library tax from 1.7 to 1.1 mills
2026-11/f78f1d6b 2026-11/369531cb|other_tax|public_safety|||fire dues put on the property tax bill
2026-11/a42a794a 2026-11/a67c4ceb|other_tax|public_safety|new||higher fire and ambulance dues
2026-11/59db60bf|sales_tax|||0.5|0.5% sales tax
2026-11/1944b76c|||renewal|445000|
2026-11/8e0fcd40|sales_tax||renewal|0.5|extend the tax to 2058
2026-11/bd9ad14e||public_safety|new|7050000|
2026-11/050a97c3|||renewal|4640000|
2026-11/58b7dc62||general|new|3445000|
2026-11/73219504||parks_culture|new|7450000|
2026-11/abaa2b5d||roads|new|7910000|
2026-11/be60bdb7||water_sewer|new|3385000|
2026-11/e22cac30||public_safety|new|725000|
2026-11/4d246c9e||public_safety||1|
2026-11/01bd887c|||renewal||
2026-11/f600549f||water_sewer|||
2026-11/dde40e5d||parks_culture|||
2026-11/16fc305b|alcohol||||yes = REJECT the ordinance that created a permanent public drinking district at Pine Mountain Village
2026-11/31d44775 2026-11/78f1dcd3||water_sewer|new|10000000|
2026-11/e0265188||water_sewer|new|1|20 years; bonds first, then the water and sewer system
2026-11/bd42d3ff||parks_culture|||
2026-11/45c69bbb||public_safety||0.25|65% police and fire, 35% general services
2026-11/3cc6a8e1||general|new|2.5|general fund and capital improvements
2026-11/73b0ceef||public_safety||0.625|public safety only
2026-11/ee5923ec|governance||||
2026-11/a2b9e605||||2|
2026-11/af8c2e24|||new|2.5|from 1%
2026-11/b4458614|sales_tax|general|new|1|an additional 1% sales tax for general operations
2026-11/1d358a43|alcohol||||former Jasper Township
2026-11/2c243b4e||parks_culture|new|8500000|
2026-11/d89d2d92|other_tax||||lodging and restaurant taxes, pledged to bonds
2026-11/d1085342 2026-11/9f9613e6|sales_tax||||inferred: a sales tax
2026-11/7a65fd29|bond|water_sewer|new|18000000|water and sewer system
2026-11/a52e8677|bond||renewal|2825000|with a 1% tax that replaces the old one
2026-11/8e3612c0|sales_tax|general||2|a permanent 2% sales tax for the general fund
2026-11/d1fb71d7|alcohol||||Sunday sales
2026-11/8a5e79c6|||renewal|118000000|
2026-11/d63305be||roads|new|195500000|
2026-11/d90041aa||parks_culture|new|81500000|
2026-11/973d4a12||public_safety|new|32750000|
2026-11/703ed8e6||public_safety|new|20750000|
2026-11/9c3d6148||other|new|8750000|
2026-11/d38380eb|bond|water_sewer|new|55000000|wastewater bonds; a 0.625% tax replaces the one of 2018
2026-11/03f4ac61||general||1|half economic development, half administration
2026-11/6eb3d7f7 2026-11/64046a4d|alcohol||||the sale of alcohol
2026-11/76fe60b7|governance||||four-year terms
"""
UNKNOWN = """
2012-05/9 2012-05/369 2012-05/51 2012-05/149 2012-05/303 2012-05/222 2012-11/845 2012-11/869 2012-11/282 2012-11/914
2012-11/405 2012-11/472 2012-11/526 2012-11/794 2012-11/145 2012-11/778 2012-11/774 2012-11/831 2014-05/123 2014-05/20
2014-05/139 2014-11/633 2014-11/79 2014-11/521 2014-11/48 2014-11/596 2014-11/536 2014-11/1039 2014-11/1206 2014-11/988
2014-11/851 2014-11/695 2014-11/694 2014-11/1148 2014-11/128 2014-11/757 2014-11/771 2014-11/1013 2014-11/197 2014-11/485
2014-11/790 2014-11/994 2014-11/722 2014-11/829 2016-03/184 2016-03/324 2016-03/131 2016-11/786 2016-11/209 2016-11/52
2016-11/41 2016-11/166 2016-11/738 2016-11/140 2016-11/325 2016-11/420 2016-11/142 2016-11/144 2016-11/124
2018-11/1035 2018-11/753 2018-11/698 2018-11/228 2018-11/163 2018-11/1045 2020-03/6 2020-03/119 2020-03/124 2020-11/394
2020-11/621 2020-11/511 2020-11/97 2020-11/483 2020-11/77 2020-11/574 2020-11/240 2020-11/72 2022-11/932 2022-11/1212
2022-11/121 2022-11/857 2022-11/192 2024-03/216 2024-11/528 2024-11/508 2024-11/386 2024-11/649 2024-11/256
2024-11/284 2024-11/506 2026-11/dc3ee02f 2026-11/e4ac7930
""".split()


def _read(name: str):
    f = DIR / name
    return json.loads(f.read_text(encoding="utf-8-sig"))["response"] if f.exists() else None


def _elections() -> list[tuple[str, str]]:
    return [(e["electionID"], e["electionDate"][:10]) for e in json.loads((DIR / "elections.json").read_text(encoding="utf-8-sig"))]


def _contests(eid: str) -> list[dict]:
    """The questions of one election: contests whose answers are for and against."""
    listed = ((_read(f"list_{eid}.json") or {}).get("contests") or {}).values()
    out = []
    for c in listed:
        names = [x["name"] or "" for x in (c["choices"] or {}).values()]
        if sum(bool(IS_QUESTION.match(n)) for n in names) >= 2 and not re.search("unopposed", c["contestName"] + " ".join(names), re.I):
            out.append(c)
    return out


def questions() -> pd.DataFrame:
    """One row per question and county, as the service gives it."""
    rows = []
    for eid, day in _elections():
        contests = _contests(eid)
        if not contests:
            continue
        info = _read(f"info_{eid}.json")["locations"]
        marks, size = {}, {}
        for f in DIR.glob(f"results_{eid}_*.json"):
            for c in ((_read(f.name) or {}).get("contests") or {}).values():
                marks[str(c["contestID"])] = {str(x["choiceID"]): x["isWinner"] for x in c["choices"]}
                for county, x in (c.get("locations") or {}).items():
                    size[county] = max(size.get(county, 0), x["totalPrecincts"])
        for c in contests:
            cid, label = str(c["contestId"]), {str(k): re.sub(r"\s+", " ", v["name"] or "").strip() for k, v in c["choices"].items()}
            for f in sorted((DIR / "single").glob(f"{eid}_{cid}_*.json")):
                d = _read(f"single/{f.name}")
                v = [(label[str(x["choiceID"])], x["totalVotes"], bool(marks.get(cid, {}).get(str(x["choiceID"])))) for x in d["choices"]]
                rows.append({"key": f"{day[:7]}/{cid[:8]}", "ref": f"{eid}/{cid}", "date": day,
                             "name": re.sub(r"\s+", " ", c["contestName"]).strip(),
                             "county": info[d["locationID"]]["locationName"].title(), "fips": d["locationID"], "votes": v,
                             "share": d["totalPrecincts"] / max(size.get(d["locationID"], 0), 1)})
    return pd.DataFrame(rows)


def _sides(votes: list) -> tuple:
    """The yes and the no answer. Where both read "For", the second is the no (checked by hand)."""
    yes, no = [v for v in votes if YES.match(v[0])], [v for v in votes if NO.match(v[0])]
    return (yes[0], yes[1]) if len(yes) == 2 else (yes[0], no[0])


def _proper(name: str) -> str:
    return re.sub(r"\bSt (?=[A-Z])", "St. ", re.sub(r"\b(Mc|De(?=Witt|witt))([a-z])", lambda m: m[1] + m[2].upper(), name))


def _words(s: str) -> str:
    return " " + re.sub(r"\s+", " ", re.sub(r"[^A-Z0-9 ]+", " ", s.upper())).strip() + " "


def _towns() -> dict[str, list[str]]:
    g = geo.load_govs()
    m = g[(g["state"] == "AR") & (g["kind"] == "municipality")]
    names = m["name"].str.upper().str.replace(r"^(CITY|TOWN) OF ", "", regex=True)
    return names.groupby(m["county_fips"]).apply(lambda s: sorted(set(s), key=len, reverse=True)).to_dict()


def _place(r: dict, towns: dict, listed: dict) -> tuple[str, str]:
    """The listed place, else a town of that county named in the title of a question that did not go to the whole county,
    else the county."""
    if r["key"] in listed:
        return listed[r["key"]]
    named = [t for t in towns.get(r["fips"], []) if _words(t) in _words(r["name"])]
    if named and (r["share"] < 0.95 or r["date"] == PRIMARY_2024):
        return "municipality", _proper(named[0].title())
    return "county", f"{r['county']} County"


def _kind(text: str) -> str:
    def has(p):
        return re.search(p, text, re.I)
    if has(r"alcohol|liquor|wet ?[-/] ?dry|intoxic|sunday|premises|beverage|private club"):
        return "alcohol"
    if has(r"annex|detach|incorporat|\bterms?\b|staggered|ward|council|alderm|clerk|recorder|form of gov|city manager|"
           r"city administrator|mayor|paper ballot"):
        return "governance"
    if has(r"sales|use tax|\bcent\b|% ?tax"):
        return "sales_tax"
    if has(r"\bbonds?\b|refunding"):
        return "bond"
    if has(r"a ?(&|and) ?p\b|advertis|hotel|gross rec|restaurant|dues|\bfees?\b|promotion"):
        return "other_tax"
    if has(r"mill\b|mills\b|millage|pension"):
        return "property_tax"
    if has(r"zoning|rental|histor|poultry|statue"):
        return "land_use"
    return "sales_tax" if has(r"\btax\b") else "other"


def _purpose(kind: str, gov_type: str, text: str) -> str:
    if kind in ("alcohol", "governance", "land_use"):
        return "other"
    if gov_type in ("fire", "ambulance"):
        return "public_safety"
    text = re.sub(r"wastewater", "waste water", re.sub(r"fire(men|man|fighter)'?s?", "fire", text, flags=re.I), flags=re.I)
    return purpose_from_text(text, default="other" if kind == "other_tax" else "unknown")


def _renewal(kind: str, text: str) -> str:
    if kind not in ("sales_tax", "bond", "property_tax", "other_tax"):
        return "unknown"
    if re.search(r"refund|replacement|realloc|redistribut|chang(e|ing) (of |in )?(the )?use\b|extension", text, re.I):
        return "renewal"
    found = renewal_from_text(text)
    return "new" if kind == "bond" and found == "unknown" else found


def _amount(kind: str, text: str):
    """The rate or the principal, only where the label states exactly one."""
    if kind in ("sales_tax", "other_tax"):
        words = {"one": 1.0, "two": 2.0, "three": 3.0, "one-half": 0.5, "one half": 0.5, "one-quarter": 0.25, "one-fourth": 0.25,
                 "three-quarters": 0.75, "three-fourths": 0.75, "half": 0.5}
        found = {float(x) for x in re.findall(r"(?<![\d./])(\d*\.?\d+) ?(?:%|percent|per cent|cent\b)", text, re.I)}
        found |= {words[x.lower()] for x in re.findall(rf"\b({'|'.join(sorted(words, key=len, reverse=True))}) (?:percent|per cent|cent)\b", text, re.I)}
        return (found.pop(), "rate_percent") if len(found) == 1 else (None, None)
    if kind == "property_tax":
        found = {float(x) for x in re.findall(r"(\d*\.?\d+) ?(?:-? ?mills?\b)", text, re.I)}
        return (found.pop(), "rate_mills") if len(found) == 1 else (None, None)
    if kind == "bond":
        found = {float(x.replace(",", "")) for x in re.findall(r"\$ ?(\d[\d,]{5,})", text)}
        return (found.pop(), "principal") if len(found) == 1 else (None, None)
    return None, None


def load() -> pd.DataFrame:
    listed = {k: tuple(p[:2]) for p in (line.split("|") for line in PLACES.strip().splitlines()) for k in p[2].split()}
    facts = {k: p[1:] for p in (line.split("|") for line in FACTS.strip().splitlines()) for k in p[0].split()}
    first = {k: g.split()[0] for g in MERGE.strip().splitlines() for k in g.split()}
    out = {k for keys in LEAVE_OUT.values() for k in keys.split()}
    towns = _towns()
    d = questions()
    d = d[~d["key"].isin(out)].copy()
    d["key"] = [f"{k}/{c}" if k in SEPARATE else k for k, c in zip(d["key"], d["county"])]
    d["group"] = d["key"].map(first).fillna(d["key"])
    d["lead"] = d["key"].eq(d["group"])
    unused = (set(facts) | set(listed) | set(first) | set(UNKNOWN)) - set(d["key"])
    if unused:
        raise ValueError(f"keys in the tables that match no question: {sorted(unused)}")
    rows = []
    for key, g in d.sort_values("lead", ascending=False, kind="stable").groupby("group", sort=False):
        r = g.iloc[0].to_dict()
        gov_type, name = _place(r, towns, listed)
        county = g["county"].iloc[int(g["votes"].map(lambda v: sum(x[1] for x in v)).to_numpy().argmax())]      # where most voted
        sides = [_sides(v) for v in g["votes"]]
        yes, no = sum(y[1] for y, _ in sides), sum(n[1] for _, n in sides)
        answers = [YES.sub("", y[0], count=1) for y, _ in sides]
        text = " / ".join(dict.fromkeys(g["name"]))
        text += "".join(f" - {a}" for a in dict.fromkeys(answers) if len(a) > 3 and _words(a) not in _words(text))
        plain = re.sub(re.escape(name), " ", text, flags=re.I) if gov_type == "municipality" else text
        f = facts.get(key, [""] * 5)
        kind = "other" if key in UNKNOWN else f[0] or _kind(plain)
        purpose = "unknown" if key in UNKNOWN else f[1] or _purpose(kind, gov_type, plain)
        amount, unit = _amount(kind, text)
        if f[3]:
            amount, unit = float(f[3]), {"property_tax": "rate_mills", "bond": "principal"}.get(kind, "rate_percent")
        notes = [f[4] if re.match("yes =|inferred|the record", f[4]) else f"about: {f[4]}"] if f[4] else []
        if kind == "alcohol" and "yes =" not in f[4]:
            notes.append("yes = allow sales")
        if key in UNKNOWN:
            notes.append("the record does not say what was asked")
        if gov_type == "area":
            notes.append(f"{name}, {county} County")
        won = sides[0][0][2], sides[0][1][2]
        official = len(g) == 1 and key.count("/") == 1 and won in ((True, False), (False, True))
        rows.append(dict(
            source="ar_sos", source_ref=" + ".join(dict.fromkeys(g["ref"])) + (f" {r['county']}" if key.count("/") == 2 else ""),
            state="AR", date=r["date"], gov_name=name,
            gov_type=gov_type if gov_type in ("municipality", "county") else "special_district",
            district_kind={"fire": "fire", "ambulance": "other", "area": "other"}.get(gov_type), county=re.sub(r"^St\.? ", "St. ", county),
            title=text[:590 - sum(len(n) + 3 for n in notes)] + "".join(f" [{n}]" for n in notes), mechanism=kind, purpose=purpose,
            new_or_renewal="unknown" if key in UNKNOWN else f[2] or _renewal(kind, text), amount=amount, amount_kind=unit,
            yes=int(yes), no=int(no), threshold=50.0, passed=won[0] if official else yes > no,
            passed_basis="official" if official else "computed"))
    return pd.DataFrame(rows)



def _curl(url: str) -> bytes:
    r = subprocess.run(["curl", "-sS", "--fail", "--compressed", "-m", "120", "-A", AGENT, url], capture_output=True, check=True)
    time.sleep(1.2)
    return r.stdout


def fetch() -> None:
    """Download everything again: about 950 requests, 25 minutes. Files already there are kept."""
    def get(path: str, name: str):
        f = DIR / name
        if not f.exists():
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(_curl(path if path.startswith("https") else API + path))
        return json.loads(f.read_text(encoding="utf-8-sig")) if name.endswith(".json") else None

    get("/Election/GetElectionList?cid=arkansas", "elections.json")
    for eid, _ in _elections():
        get(f"/Contest/GetContestSearchList?cid=arkansas&electionID={eid}", f"list_{eid}.json")
        contests = _contests(eid)
        if not contests:
            continue
        get(f"/Election/GetElectionInfo?cId=arkansas&electionID={eid}", f"info_{eid}.json")
        where = {}
        for kind in sorted({c["contestTypeCode"] for c in contests}):
            d = get(f"/Contest/GetContestResults?cId=arkansas&electionID={eid}&contestType={kind}", f"results_{eid}_{kind}.json")
            where |= {str(k): list(v.get("locations") or {}) for k, v in ((d["response"] or {}).get("contests") or {}).items()}
        for c in contests:
            cid = str(c["contestId"])
            if len(where.get(cid, [])) > 10:                                       # a statewide question
                continue
            page = (f"/Contest/GetSingleContestResults?cId=arkansas&electionID={eid}&contestType={c['contestTypeCode']}"
                    f"&contestID={cid}")
            if not where.get(cid):                                                 # left out of the results file: ask for it alone
                d = get(page, f"single/{eid}_{cid}.json")
                where[cid] = list((d.get("response") or {}).get("locations") or {})
            for county in where[cid]:
                get(f"{page}&locationId={county}", f"single/{eid}_{cid}_{county}.json")
    get(TAXES, "dfa/changes.html")
    for q in QUARTERS:
        get(TAX_TABLE.format(q), f"dfa/t_{q}.pdf")
        subprocess.run(["pdftotext", "-layout", str(DIR / f"dfa/t_{q}.pdf")], check=True)


def taxes() -> pd.DataFrame:
    """The state's record of local sales taxes: place, county, first day, rate. Three quarterly tables and the list of changes,
    of which annexations and cuts are left out."""
    def day(s):
        return pd.to_datetime(s, format="mixed").date().isoformat()

    rows = []
    page = (DIR / "dfa/changes.html").read_text(encoding="utf-8")
    for line in re.findall(r"<tr.*?</tr>", page, re.S):
        c = [html.unescape(re.sub(r"<[^>]+>", " ", x)).replace("\xa0", " ").strip() for x in re.findall(r"<td.*?</td>", line, re.S)]
        if len(c) >= 6 and re.fullmatch(r"\d\d-\d\d", c[1]) and not re.search("annex|decreas|rescind", c[5], re.I):
            rows.append((c[0], c[1], c[4], day(c[2]), float(c[3].rstrip("% "))))
    for f in sorted((DIR / "dfa").glob("t_*.txt")):
        for line in f.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*(?:\*?\(\d\))?\s*(\S.*?)\s{2,}(\d\d-\d\d)\s+(\d\d/\d\d/\d\d)\s+([\d.]+)%\s*(\S.*?)?(?:\s{2,}.*)?$", line)
            if m:
                rows.append((m[1], m[2], m[5] or "", day(m[3]), float(m[4])))
    d = pd.DataFrame(rows, columns=["name", "code", "county", "start", "rate"]).drop_duplicates(["code", "start", "rate"])
    d["name"] = d["name"].map(lambda n: _words(re.sub(r"\*|\(CITY\)", "", n, flags=re.I)).strip())
    d["whole_county"] = d["code"].str.endswith("-00")
    return d


def check() -> None:
    """The winner marks against the counts, and the sales tax votes against the state's record of taxes."""
    q = questions()
    shared = {k for g in MERGE.split("\n") for k in g.split()} | SEPARATE
    alone = q[~q["key"].isin(shared) & ~q.duplicated("key", keep=False)]
    sides = [_sides(v) for v in alone["votes"]]
    marked = [(y, n) for y, n in sides if y[2] != n[2]]
    print("winner mark disagrees with the counts:", sum((y[1] > n[1]) != y[2] for y, n in marked), "of", len(marked))
    d, t = load(), taxes()
    d = d[d["mechanism"].eq("sales_tax") & d["gov_type"].ne("special_district") & (d["yes"] + d["no"] >= 20)]
    tally: dict = {}
    narrow = 0
    for r in d.itertuples():
        near = t[t["name"].eq(_words(r.gov_name).strip()) & t["whole_county"].eq(r.gov_type == "county")]
        if near["code"].nunique() > 1:
            near = near[near["county"].str.upper().str.contains(r.county.upper()[:7], regex=False)]
        days = (pd.to_datetime(near["start"]) - pd.Timestamp(r.date)).dt.days
        new = near[(days > 40) & (days < 340)]
        what = ("tax began" if len(new) else "tax changed only later" if (days >= 340).any() else
                "no change on record" if len(near) else "place not on record")
        tally[r.passed, what] = tally.get((r.passed, what), 0) + 1
        narrow += r.passed and len(new) > 0 and r.yes < 0.55 * (r.yes + r.no)
        if len(new) and not r.passed:
            print("  failed, yet a tax began:", r.date, r.gov_name, f"{r.yes}-{r.no}", r.title[:70], new[["start", "rate"]].values.tolist())
    for (passed, what), n in sorted(tally.items(), reverse=True):
        print("sales tax votes that", "passed:" if passed else "failed:", what, n)
    print("taxes that began after a yes vote of 50-55%:", narrow)


if __name__ == "__main__":
    save("ar_sos", load(), public=True)
