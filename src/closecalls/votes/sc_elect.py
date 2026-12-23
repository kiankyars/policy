"""South Carolina: local referendums on the November election days of 2008-2026 (none for 2009-2019 odd years).

Three public records of the State Election Commission, joined question by question:
  contests   https://electionhistory.scvotes.gov/contest/<id>   votes and the official winner, November 2008 to 2024
  counties   https://www.enr-scvotes.org   each county's report by precinct. The only source for November 2025 and 2026
             and for one Berkeley question of 2008; for the rest it shows who voted and serves as a check
  wording    https://vrems.scvotes.sc.gov   the ballot's words, from 2012 on. WORDING pairs them with the contests; the
             pairs were made by place, label and text and then read one by one

Result. "official" is the state's winner mark. It is "computed" for 2025 and 2026, which have no mark yet, and wherever
votes had to be added up over counties (MERGE) or turned (TURN).
Threshold: a simple majority for every question here. The laws (https://www.scstatehouse.gov/code/statmast.php):
  sales taxes      4-10-30 (local option), 4-10-330 (capital projects: "If a majority of the votes cast are in favor of
                   imposing the tax, then the tax is imposed"), 4-10-425 (schools), 4-37-30 (transportation), 4-10-1020
                   (green space), and for the city taxes of 2026 the Municipal Tax Relief Act (S. 866 of 2026)
  bonds            Constitution X 14(6) and 15(5); schools 59-71-40 to 60; special districts 6-11-210 and 6-11-273
  form of government 4-9-10 and 5-5-40; special tax districts 4-9-30(5); Sunday alcohol 61-6-2010(C)
The exception is dissolving a special purpose district, which needs two-thirds (6-11-2020). For a watershed district the
law (48-11-190) names no share; the two votes of this kind, Marlboro 2018 (69.2%) and Orangeburg 2024 (67.1%), pass
either way and are stored at 50.

Direction. Yes is the change that was asked. TURN lists the five questions whose first answer was to keep things.
New or renewal, for sales taxes: a renewal if the ballot says so, or if a tax for the same use was in force on election
day or had ended within the year before, by the Department of Revenue's lists (SC Information Letters 15-3, 17-2, 19-9,
25-1 revised and 26-5). RENEWAL holds the result. Bonds and property taxes count as new.

What the records do not say. Before 2012 there is no wording. SUBJECT gives what news reports, the tax lists, LandVote and
the South Carolina School Boards Association's list of bond votes say about those questions. Fifteen are left with their
subject unknown, and for nine fire district votes it is unknown whether they asked for a tax rate or for bonds.
Missing altogether: votes on any other day (about 50 school bond votes among them) and November 2009, 2011, 2013, 2015,
2017 and 2019. The county reports of 2010 Calhoun, Georgetown, Oconee, Orangeburg, Saluda, 2022 Clarendon and 2023
Abbeville are gone, so for those seven only the state's page could be used.
"""
from __future__ import annotations

import html
import json
import re
import subprocess
import time
import xml.etree.ElementTree as ET
import zipfile

import pandas as pd

from ..geo import RAW
from ..purpose import purpose_from_text
from .common import save

DIR = RAW / "sc_elect"
AGENT = "natural-experiments-research/0.1"
CONTESTS = "https://electionhistory.scvotes.gov/contest/{}"
WORDS = "https://vrems.scvotes.sc.gov/Candidate/ReferendumDetail?referendumId={}&searchType=Default"
COUNTIES = "https://www.enr-scvotes.org/SC"
PAGES = [(11308, 11362), (10170, 10202), (9992, 10036), (8130, 8192), (5504, 5566), (5238, 5294), (4066, 4104),
         (1608, 1626), (1957, 1964), (3022, 3072), (62, 79), (7298, 7354)]       # the ballot questions of each November
WORD_IDS = range(101, 831)
ELECTIONS = {"2008": "8562/15723", "2010": "19077/40477", "2012": "42513/116143", "2014": "53424/149816", "2016": "64658/316617",
             "2018": "92124", "2020": "106502", "2021": "111125", "2022": "115412", "2023": "118372", "2024": "122436",
             "20251": "124359", "2026": "127300"}                                # year -> election number on the county site
NOT_VOTES = ("Total Votes Cast", "Overvotes/Undervotes", "Total Ballots Cast")

WORDING = dict(p.split(":") for p in """
9998:136 9999:128 10000:147 10003:137 10004:113 10005:121 10007:129 10008:127 10009:143 10010:119 10011:124 10013:125
10014:134 10015:112 10016:138 10018:142 10019:146 10020:114 10021:126 10022:141 10023:140 10024:130 10025:110 10026:131
10027:139 10029:145 10030:123
8136:215 8137:231 8138:183 8141:207 8142:230 8143:212 8144:205 8145:193 8146:201 8147:204 8148:261 8149:221 8150:221 8151:177
8152:178 8153:194 8155:181 8156:207 8157:202 8158:260 8159:225 8160:229 8161:200 8162:228 8163:199 8164:255 8165:189 8166:227
8167:190 8168:196 8169:217 8170:218 8171:176 8172:224 8173:192 8174:219 8175:248 8176:211 8177:182 8178:197 8179:223 8180:216
8181:222 8182:209 8183:210 8184:213 8185:186 8186:220
5508:315 5509:332 5510:357 5511:329 5512:339 5513:368 5514:369 5515:370 5516:356 5517:336 5518:338 5519:316 5520:330 5521:331
5522:305 5523:371 5524:334 5525:341 5526:340 5527:347 5528:359 5529:320 5530:362 5531:318 5532:358 5533:367 5534:304 5535:298
5536:346 5537:342 5538:350 5539:324 5540:312 5541:335 5542:323 5543:333 5544:302 5545:353 5546:344 5547:306 5548:303 5549:354
5550:294 5551:317 5552:313 5553:360 5554:360 5555:360 5556:314 5557:310 5558:326 5559:327 5560:328 5561:322 5562:337
5243:437 5244:469 5247:421 5248:471 5249:452 5250:470 5251:435 5252:450 5253:460 5254:438 5255:420 5257:467 5258:472 5259:428
5260:415 5261:417 5262:433 5263:434 5264:445 5265:444 5266:443 5267:432 5268:431 5269:441 5270:446 5271:439 5272:473 5273:466
5274:458 5275:457 5276:418 5277:448 5278:451 5279:413 5280:430 5281:412 5282:462 5283:461 5284:463 5285:437 5286:459 5287:447
5288:436 5289:414 5290:419
4071:519 4072:539 4073:537 4074:540 4075:520 4076:528 4077:529 4078:527 4079:536 4080:535 4081:518 4082:518 4083:532 4084:523
4085:522 4086:538 4087:525 4088:530 4089:526 4090:531 4091:507 4092:533 4093:534 4094:533 4095:534 4096:524 4097:515 4098:516
4099:521 4100:517
1612:555 1613:550 1614:551 1615:552 1616:560 1617:564 1618:565 1619:548 1620:553 1621:554 1622:557 1623:558 1960:562 1961:563
3027:578 3028:605 3029:609 3030:600 3031:604 3032:584 3033:596 3034:610 3036:611 3037:588 3038:591 3039:592 3040:589 3042:614
3043:580 3044:577 3045:576 3046:579 3047:583 3048:601 3049:607 3050:608 3051:602 3052:593 3053:590 3054:587 3055:598 3056:594
3057:582 3058:588 3059:599 3068:585
65:635 66:622 67:627 68:625 69:626 70:629 71:628 72:624 73:632 74:630 75:636 76:631
7303:687 7304:667 7305:666 7306:688 7307:676 7308:685 7309:686 7310:689 7311:657 7312:658 7313:664 7314:665 7315:695 7316:697
7317:707 7318:663 7319:656 7320:674 7321:675 7322:702 7323:677 7324:662 7325:668 7326:669 7327:678 7328:679 7329:692 7330:693
7331:694 7332:660 7333:706 7334:683 7335:659 7336:690 7337:684 7338:703 7339:704 7340:652 7341:651 7342:696 7343:653 7344:654
7345:680 7346:698 7347:699 7348:643 7349:661 7350:682
""".split())

COUNTY_ROWS = """
2008|Berkeley|Berkeley Co. Supervisor Referendum 1|
2025|Anderson|Capital Project Sales Tax Referendum|726
2025|Anderson|Neal's Creek Zoning Referendum|729
2025|Anderson|Rock Spring Zoning Referendum|730
2025|Anderson|Shirley Store Zoning Referendum|728
2025|Cherokee|Macedonia 23 Fire District Referendum|715
2025|Cherokee|Macedonia/Chesnee Fire District Referendum|716
2025|Chesterfield|Chesterfield County School Referendum|724
2025|Lancaster|Lancaster Transportation Sales Tax Referendum - Question 1|717
2025|Lancaster|Lancaster Transportation Sales Tax Referendum - Question 2|718
2025|Spartanburg|Spartanburg County School District 1 Bond Referendum|725
2025|Spartanburg|School District 5 Bond Referendum District 51|719
2025|Spartanburg|School District 5 Bond Referendum District 52|720
2025|Spartanburg|School District 5 Bond Referendum District 53|721
2025|Williamsburg|One Percent Sales and Use Tax|723
2026|Aiken|Wastewater Treatment Facilities Referendum|777
2026|Anderson|Broadview Zoning Referendum Broadview|783
2026|Anderson|Green Pond Station A Zoning Referendum Green Pond Statio|784
2026|Beaufort|Special Sales and Use Tax Referendum Question 1|751
2026|Beaufort|Special Sales and Use Tax Referendum Question 2|752
2026|Calhoun|Capital Sale Tax Referendum|744
2026|Charleston|Sales and Use Tax Referendum-Question 1|778
2026|Charleston|Sales and Use Tax Referendum-Question 2|779
2026|Charleston|Educational Capital Improvements Tax Referendum|754
2026|Charleston|General Obligation Bond Referendum-Town of Hollywood|755
2026|Cherokee|Cherokee County Alcohol Referendum|742
2026|Cherokee|Antioch Fire District Referendum|740
2026|Cherokee|Grassy Pond Fire District Referendum|741
2026|Chester|Capital Project Sales & Use Tax Referendum|747
2026|Chesterfield|Capital Project Sales Tax Referendum|750
2026|Darlington|Board of Education Bond Referendum|775
2026|Dillon|Capital Projects Sales Tax Referendum|760
2026|Dorchester|Educational Capital Sales and Use Tax Referendum|753
2026|Georgetown|Local Option Sales Tax Referendum|774
2026|Greenville|Sales and Use Tax Referendum - Question 1|766
2026|Greenville|Sales and Use Tax Referendum - Question 2|767
2026|Greenville|City of Greenville Tax Relief Referendum|765
2026|Greenville|City of Mauldin Tax Relief Referendum|764
2026|Greenville|Simpsonville City Tax Relief Referendum|763
2026|Greenville|Travelers Rest Tax Relief Referendum|768
2026|Greenwood|School District No.50 Bond Referendum|749
2026|Hampton|School District Referendum|756
2026|Lee|Capital Project Sales Tax Referendum|757
2026|Lexington|Town of Irmo Form of Government Referendum|743
2026|Richland|Town of Irmo Form of Government Referendum|743
2026|Marion|County Capital Project Sales and Use Tax Referendum|769
2026|McCormick|School District Referendum|745
2026|Oconee|Town of Salem Tax Referendum|762
2026|Oconee|City of Seneca Tax Referendum|758
2026|Oconee|City of Walhalla Tax Referendum|773
2026|Oconee|City of Westminster Tax Referendum|759
2026|Oconee|Town of West Union Tax Referendum|770
2026|Orangeburg|Sales and Use Tax Referendum|782
2026|Saluda|Capital Project Sales Tax Referendum|746
2026|Spartanburg|Spartanburg County School District 2 Referendum Question 1|771
2026|Cherokee|Spartanburg County School District 2 Referendum-Question 1|771
2026|Spartanburg|Spartanburg County School District 2 Referendum Question 2|772
2026|Cherokee|Spartanburg County School District 2 Referendum-Question 2|772
2026|Spartanburg|Whitney Area Fire District Referendum|776
2026|Spartanburg|Roebuck Fire District Referendum|738
2026|Spartanburg|Boiling Springs Fire District Referendum|748
2026|Union|Education Capital Improvement and Use Tax Referendum|761
"""
# Parts of one question, by contest number or, for county rows, "w" and the wording number. The first part names it.
MERGE = ["10014 10015", "8149 8150", "8156 8141", "5529 5528", "5554 5553 5555", "5285 5243", "4092 4094", "4093 4095",
         "1618 1616 1617", "w715 w716", "w721 w719 w720"]
TURN = {                                       # the first answer keeps the present state -> what yes means here
    "c2008": "yes = change to a council-administrator form; 35,458 voted to keep the supervisor",
    "11321": "yes = add a ninth council seat",
    "10021": "yes = change to a council-administrator form",
    "1619": "yes = change to a council-administrator form",
    "3055": "yes = four single-member districts; the ballot's yes was to keep the council as it is",
}
LEAVE_OUT = {
    "10184": "Horry 2010 public transportation: advisory", "10185": "Dillon 2010 elected school board: advisory (Act 305 of 2010)",
    "10017": "Camden 2012 recreation facility: asks an opinion", "8154": "Darlington 2014 fire district: advisory",
    "5245": "Horry 2018 impact fees: advisory", "5246": "Horry 2018 Socastee recreation district: advisory",
    "5256": "Anderson 2018 hospitality tax: the law leaves this tax to the council", "3041": "Marion 2022 public safety fee: advisory",
}
# Government, where the site files the question under something else (precincts and wording show who voted).
PLACES = """
11326|Lake City|municipality|Florence
8142|Lake City|municipality|Florence
10177|Abbeville|municipality|Abbeville
10187|Dillon|municipality|Dillon
4081|Dillon|municipality|Dillon
4082|Dillon|municipality|Dillon
10190|Camden|municipality|Kershaw
10014|North Augusta|municipality|Aiken
10020|Seneca|municipality|Oconee
10025|Greenwood|municipality|Greenwood
8137|Chester|municipality|Chester
8148|Jonesville|municipality|Union
5519|Gaffney|municipality|Cherokee
5524|Hartsville|municipality|Darlington
5561|Greeleyville|municipality|Williamsburg
4097|Union|municipality|Union
4098|Union|municipality|Union
70|Charleston|municipality|Charleston
w755|Hollywood|municipality|Charleston
w765|Greenville|municipality|Greenville
w764|Mauldin|municipality|Greenville
w763|Simpsonville|municipality|Greenville
w768|Travelers Rest|municipality|Greenville
w743|Irmo|municipality|Lexington
w762|Salem|municipality|Oconee
w758|Seneca|municipality|Oconee
w773|Walhalla|municipality|Oconee
w759|Westminster|municipality|Oconee
w770|West Union|municipality|Oconee
11334|Lexington County School District 5|school_district|Lexington
7350|Lexington County School District 5|school_district|Lexington
10195|Hampton County School District 2|school_district|Hampton
3048|York County School District 2|school_district|York
5247|Lexington County School District 1|school_district|Lexington
65|Anderson County School District 4|school_district|Anderson
3056|Saluda County School District 1|school_district|Saluda
1618|Spartanburg County School District 5|school_district|Spartanburg
w721|Spartanburg County School District 5|school_district|Spartanburg
w725|Spartanburg County School District 1|school_district|Spartanburg
w771|Spartanburg County School District 2|school_district|Spartanburg
w772|Spartanburg County School District 2|school_district|Spartanburg
w749|Greenwood County School District 50|school_district|Greenwood
w724|Chesterfield County School District|school_district|Chesterfield
w775|Darlington County School District|school_district|Darlington
w756|Hampton County School District|school_district|Hampton
w745|McCormick County School District|school_district|McCormick
w754|Charleston County School District|school_district|Charleston
w761|Union County School District|school_district|Union
10191|Charleston County School District|school_district|Charleston
4075|Charleston County School District|school_district|Charleston
10000|Berkeley County School District|school_district|Berkeley
3029|Berkeley County School District|school_district|Berkeley
11335|Marlboro County School District|school_district|Marlboro
10011|Marlboro County School District|school_district|Marlboro
10013|Marlboro County School District|school_district|Marlboro
11332|Horry County School District|school_district|Horry
8169|Aiken County School District|school_district|Aiken
8170|Aiken County School District|school_district|Aiken
8161|Kershaw County School District|school_district|Kershaw
8163|Kershaw County School District|school_district|Kershaw
5514|Beaufort County School District|school_district|Beaufort
5515|Beaufort County School District|school_district|Beaufort
5525|Darlington County School District|school_district|Darlington
5526|Darlington County School District|school_district|Darlington
8172|Cherokee County School District 1|school_district|Cherokee
3038|Jasper County School District|school_district|Jasper
10006|Daufuskie Island Ferry Tax District|special_district|Beaufort|transit
10012|Mayo Fire District|special_district|Spartanburg|fire
10030|Denver-Sandy Springs voting precincts|special_district|Anderson|other
8166|Fox Run Special Tax District|special_district|Orangeburg|other
5520|Cherokee County Recreation District|special_district|Cherokee|park
5521|Cherokee County Recreation District|special_district|Cherokee|park
5541|Lake Wylie Parks and Recreation District|special_district|York|park
5275|Reid Pointe Special Tax District|special_district|Lancaster|road
5281|Carters Branch-Muddy Creek Watershed District|special_district|Marlboro|water_sewer
5288|Boiling Springs Fire District|special_district|Spartanburg|fire
5289|Mayo Fire District|special_district|Spartanburg|fire
4100|Bethel/Lake Wylie Land Acquisition and Preservation Park District|special_district|York|park
67|Fripp Island Public Service District|special_district|Beaufort|other
68|Fripp Island Public Service District|special_district|Beaufort|other
69|Fripp Island Public Service District|special_district|Beaufort|other
7337|Horse Range Swamp Watershed Conservation District|special_district|Orangeburg|water_sewer
w715|Macedonia Fire District|special_district|Cherokee|fire
w729|Neal's Creek voting precinct|special_district|Anderson|other
w730|Rock Spring voting precinct|special_district|Anderson|other
w728|Shirley's Store voting precinct|special_district|Anderson|other
w783|Broadview voting precinct|special_district|Anderson|other
w784|Green Pond Station A voting precinct|special_district|Anderson|other
w740|Antioch Fire District|special_district|Cherokee|fire
w741|Grassy Pond Fire District|special_district|Cherokee|fire
w776|Whitney Fire District|special_district|Spartanburg|fire
w738|Roebuck Fire District|special_district|Spartanburg|fire
w748|Boiling Springs Fire District|special_district|Spartanburg|fire
"""
# County of places outside the county reports and of the questions before 2012, which have no wording to name it.
COUNTY = dict(p.split(":") for p in """
11313:Beaufort 11317:Aiken 11322:Spartanburg 11323:Aiken 11324:Florence 11325:Berkeley 11327:York 11328:Colleton 11329:Colleton
11330:Colleton 11333:Spartanburg 11336:Jasper 11337:Spartanburg 11340:Cherokee 11341:Lexington 11347:Richland 11348:Pickens
10178:Spartanburg 10179:Spartanburg 10183:Spartanburg 10196:Spartanburg 5554:Dorchester
""".split())

UNKNOWN = "the state's record does not say what was asked"
FIRE = "the state's record does not say whether a tax rate or bonds were asked"
MAYBE = UNKNOWN + "; probably Sunday alcohol sales"
# contest | mechanism | purpose | amount | what was asked (for questions without wording; the sources are in the docstring)
SUBJECT = f"""
11313|bond|parks_culture|17000000|bonds to buy land for beaches, open space and parks
11317|other|public_safety||{FIRE}
11318|sales_tax|roads|1|transportation tax
11319|bond|roads||bonds to be repaid from the transportation tax
c2008|governance|other||form of county government
11321|governance|other||number of council seats
11322|other|public_safety||{FIRE}
11323|governance|other||town council
11324|alcohol|other||Sunday alcohol sales
11325|alcohol|other||Sunday alcohol sales
11326|alcohol|other||Sunday alcohol sales
11327|other|unknown||{MAYBE}
11328|other|unknown||{UNKNOWN}
11329|other|unknown||{UNKNOWN}
11330|other|unknown||{UNKNOWN}
11331|alcohol|other||Sunday alcohol sales
11332|sales_tax|schools|1|school building tax
11333|other|public_safety||{FIRE}
11334|bond|schools|244000000|school bonds
11335|bond|schools|18000000|school bonds
11336|other|unknown||{MAYBE}
11337|other|public_safety||{FIRE}
11338|bond|schools|336000000|school bonds
11339|bond|schools|29000000|school bonds
11340|other|unknown||{MAYBE}
11341|other|unknown||{MAYBE}
11342|alcohol|other||Sunday sales of beer and wine
11343|bond|general||bonds to be repaid from the capital projects tax
11344|sales_tax|general|1|capital projects tax
11345|bond|schools|306000000|school bonds
11346|bond|schools|13500000|school bonds
11347|alcohol|other||Sunday sales of beer and wine
11348|other|unknown||{MAYBE}
11349|sales_tax|general|1|capital projects tax
11350|other|unknown||{UNKNOWN}
11351|alcohol|other||Sunday alcohol sales
11352|sales_tax|general|1|capital projects tax
11353|sales_tax|general|1|local option tax, credited against property tax
11354|other|unknown||{UNKNOWN}
11355|other|unknown||{UNKNOWN}
11356|sales_tax|general|1|capital projects tax
10175|other|unknown||{UNKNOWN}
10176|sales_tax|general|1|capital projects tax
10177|bond|unknown||city bonds; the state's record does not name their use
10178|other|public_safety||{FIRE}
10179|other|public_safety||{FIRE}
10180|alcohol|other||Sunday alcohol sales
10181|bond|parks_culture|5000000|bonds for parks, forests, water quality and wildlife
10182|sales_tax|general|1|capital projects tax
10183|other|public_safety||{FIRE}
10186|sales_tax|unknown|1|one percent sales tax of the county government
10187|other|unknown||{UNKNOWN}
10188|bond|unknown||bonds of the county government
10189|other|unknown||{UNKNOWN}
10190|alcohol|other||Sunday alcohol sales
10191|sales_tax|schools|1|school building tax
10192|sales_tax|general|1|capital projects tax
10193|sales_tax|roads|1|transportation tax
10194|bond|roads||bonds to be repaid from the transportation tax
10195|bond|schools|6000000|school bonds
10196|other|public_safety||{FIRE}
10001|other|unknown||{UNKNOWN}
10006|property_tax|roads||a tax district for public ferry service
10012|other|public_safety||{FIRE}
10019|alcohol|other||Sunday alcohol sales
8145|sales_tax|general|1|capital projects tax
"""
RENEWAL = set("""
10176 10182 10192 8147 8155 8165 8173 8175 5509 5526 5546 5548 5253 5259 5277 5278 4075 4078 4086 4089 3037 3042 3047 3051
3057 3068 76 7303 7304 7307 7310 7313 7316 7323 7324 7325 7327 7333 7336 7338 7348 w723 w744 w778 w754 w747 w757 w769 w746
""".split())
UNSURE = {"3038"}                              # Jasper 2022: an older school tax ran until February 2025; unclear if it would have stopped

KINDS = [                                      # first match wins, on the label and the first words of the wording
    ("alcohol", r"alcohol|\bbeer\b|\bwine\b|temporary permits"),
    ("land_use", r"zoning|short term rental"),
    ("governance", r"form of (county |government|govt)|form of .{0,30}government|council (terms|composition|member)|town council person|"
                   r"terms of office|size of its city council|number of members|watershed .{0,60}(dissolv|district)|method of election|"
                   r"ninth council member"),
    ("other_tax", r"beach preservation fee"),
]
ASKED = {                                      # a ballot often names a tax and its bonds: what is asked first decides
    "sales_tax": r"(one|1)(?: ?- ?| )(percent|penny per dollar) ?(\(1 ?%\) ?)?(special )?(education capital improvements? |capital projects? )?sales|"
                 r"i approve (a|the \w+ of a) special (transportation )?sales|special,? sales and use tax",
    "bond": r"\$[\d,]+ general obligation bonds|issuance of not exceeding|(empowered|authorized) to issue|"
            r"issue (not exceeding|general obligation bonds)",
    "property_tax": r"levy and collection of a tax|tax district|fire protection district|millage|(a|must a) (two|four) mill tax",
}
KIND = {                                       # where the first words mislead -> mechanism, purpose
    "3050": ("bond", "parks_culture"), "5261": ("bond", "parks_culture"), "10026": ("bond", "parks_culture"),    # land kept open
    "68": ("bond", "other"), "7314": ("bond", "roads"),                          # 68: sea walls
    "3032": ("property_tax", "parks_culture"),
    "4076": ("property_tax", "other"), "4077": ("bond", "other"),                # Charleston's housing fund
    "5536": ("sales_tax", "roads"), "7322": ("sales_tax", "roads"), "76": ("sales_tax", "roads"), "7348": ("sales_tax", "roads"),
    "5281": ("governance", "water_sewer"), "7337": ("governance", "water_sewer"), "w755": ("bond", "unknown"),
}
AMOUNTS = {"5527": 43e6, "w740": 20.0, "w741": 16.0}                             # two sums; the new rate, not the old one
NUMBERS = {"two": 2.0, "four": 4.0}


def _curl(url: str) -> bytes:
    r = subprocess.run(["curl", "-fsSL", "--compressed", "-m", "180", "-A", AGENT, url], capture_output=True)
    time.sleep(1.2)
    gone = re.search(rb"error: 4(04|10)", r.stderr)                               # the site does not have the page
    if not gone and (r.returncode or not r.stdout):
        raise RuntimeError(f"download failed: {url}")
    return r.stdout


def _contest(page: str) -> dict:
    """The facts of one contest page, from the data the site ships with it."""
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S)
    c = json.loads(m[1])["props"]["pageProps"].get("contest") if m else None
    if not c:
        return {"missing": True}
    q = c.get("ballotQuestion") or {}
    return {"date": ((c.get("event") or {}).get("startDate") or "")[:10], "text": q.get("questionText"),
            "type": (q.get("type") or {}).get("name"), "division": (c.get("division") or {}).get("displayName"),
            "votes": [(x["displayName"], x["nVotes"], x["isWinner"]) for x in c.get("candidates") or []]}


def _wording(page: str) -> dict | None:
    """Title, date, county, district and text of one page of the state's list of referendums."""
    text = re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", page, flags=re.S)
    text = re.sub(r"\s+", " ", html.unescape(text))
    m = re.search(r"Back to Search (.*?) ?Election (.*?) ?Election Date (.*?) ?Responsible County (.*?) ?District Type (.*?) ?"
                  r"District (.*?) ?Referendum Type (.*?) ?Referendum Text (.*?) ?Responses (.*?) ?© ", text)
    keys = ["title", "election", "date", "county", "dtype", "district", "rtype", "text", "responses"]
    return dict(zip(keys, (x.strip() for x in m.groups()))) if m and m[3].strip() else None


def _reports(year: str) -> list[tuple[str, str]]:
    """(county, address of its precinct report) for one election."""
    code = ELECTIONS[year]
    if "/" in code:                                                              # the site's older layout
        page = _curl(f"{COUNTIES}/{code}/en/select-county.html").decode("latin1")
        out = []
        for name, number in re.findall(r'value="/([A-Za-z]+)/(\d+)/', page):
            start = _curl(f"{COUNTIES}/{name}/{number}/index.html").decode("latin1")
            m = re.search(r"\./(\d+)/(?:js|en)", start) or re.search(r"/(\d{4,})/", start)
            if m:
                out.append((name, f"{COUNTIES}/{name}/{number}/{m[1]}/reports/detailxml.zip"))
        return out
    version = _curl(f"{COUNTIES}/{code}/current_ver.txt").decode().strip()
    settings = json.loads(_curl(f"{COUNTIES}/{code}/{version}/json/en/electionsettings.json"))
    listed = settings["settings"]["electiondetails"]["participatingcounties"]
    return [(n, f"{COUNTIES}/{n}/{i}/{v}/reports/detailxml.zip") for n, i, v, *_ in (x.split("|") for x in listed)]


def fetch() -> None:
    (DIR / "counties").mkdir(parents=True, exist_ok=True)
    if not (DIR / "contests.json").exists():
        pages = {str(i): _contest(_curl(CONTESTS.format(i)).decode("utf-8", "replace")) for a, b in PAGES for i in range(a, b + 1)}
        (DIR / "contests.json").write_text(json.dumps(pages))
    if not (DIR / "wording.json").exists():
        words = {str(i): _wording(_curl(WORDS.format(i)).decode("utf-8", "replace")) for i in WORD_IDS}
        (DIR / "wording.json").write_text(json.dumps({k: v for k, v in words.items() if v}, indent=0))
    for year in ELECTIONS:
        if any((DIR / "counties").glob(f"{year}_*.zip")):
            continue
        for name, body in [(name, _curl(url)) for name, url in _reports(year)]:   # saved together, so a year is there whole or not at all
            if body[:2] == b"PK":                                                # seven old reports are gone from the site
                (DIR / "counties" / f"{year}_{name}.zip").write_bytes(body)


def county_report(year: str, county: str) -> tuple[list[dict], int]:
    """Questions of one county's report: label, answers with votes, and the precincts that voted; and all its precincts."""
    f = DIR / "counties" / f"{ {'2025': '20251'}.get(year, year) }_{county}.zip"
    out, all_precincts = [], set()
    with zipfile.ZipFile(f) as z:
        with z.open(next(n for n in z.namelist() if n.endswith(".xml"))) as h:
            for _, el in ET.iterparse(h):
                if el.tag == "Precinct" and el.get("ballotsCast"):
                    all_precincts.add(el.get("name"))
                if el.tag == "Contest":
                    if el.get("isQuestion") == "true":
                        seen = {p.get("name") for p in el.iter("Precinct") if int(p.get("votes") or 0)}
                        out.append({"label": re.sub(r"\s+", " ", el.get("text") or "").strip(), "precincts": seen,
                                    "votes": [(c.get("text"), int(c.get("totalVotes") or 0)) for c in el.iter("Choice")]})
                    el.clear()
    return out, len(all_precincts)


def questions() -> pd.DataFrame:
    """Every local question as the records give it, before places are corrected: one row per contest page or county row."""
    rows = []
    for c, x in json.loads((DIR / "contests.json").read_text()).items():
        if x.get("type") and "amendment" not in x["type"].lower():
            v = [t for t in x["votes"] if t[0] not in NOT_VOTES]
            rows.append({"key": c, "ref": f"contest {c}", "date": x["date"], "filed": x["division"], "label": x["text"],
                         "wording": WORDING.get(c), "yes": v[0][1], "no": v[1][1], "won": bool(v[0][2]), "answers": len(v)})
    days = {"2008": "2008-11-04", "2025": "2025-11-04", "2026": "2026-11-03"}
    reports: dict = {}
    for line in COUNTY_ROWS.strip().splitlines():
        year, county, label, w = line.split("|")
        if (year, county) not in reports:
            reports[year, county] = county_report(year, county)[0]
        hit = [q for q in reports[year, county] if q["label"] == label]
        if len(hit) != 1:
            raise ValueError(f"{len(hit)} questions named {label} in {county} {year}")
        v = hit[0]["votes"]
        rows.append({"key": f"w{w}" if w else "c2008", "ref": f"{county} County report of {days[year]}" + (f", wording {w}" if w else ""),
                     "date": days[year], "filed": f"{county} County", "label": label, "wording": w or None,
                     "yes": v[0][1], "no": v[1][1], "won": None, "answers": len(v)})
    d = pd.DataFrame(rows)
    if not d["answers"].eq(2).all():
        raise ValueError("a question without exactly two answers")
    return d


def _place(key: str, filed: str, county: str | None) -> tuple:
    """(government, type, county, district kind)."""
    for line in PLACES.strip().splitlines():
        k, name, kind, where, *district = line.split("|")
        if k == key:
            return name, kind, where, district[0] if district else None
    if "School District" in filed:
        return filed, "school_district", filed.split(" County")[0] if " County" in filed else county, None
    if filed.endswith(" County"):
        return filed, "county", filed.removesuffix(" County"), None
    if filed.endswith("Fire District"):
        return filed, "special_district", county, "fire"
    if filed.startswith("City of ") or filed.endswith(" Town"):
        return filed.removeprefix("City of ").removesuffix(" Town"), "municipality", county, None
    raise ValueError(f"no place for {key}: {filed}")


def _kind(label: str, words: str) -> str:
    head = f"{label} {words[:330]}"
    for kind, rx in KINDS:
        if re.search(rx, head, re.I):
            return kind
    found = {k: m.start() for k, rx in ASKED.items() if (m := re.search(rx, words, re.I))}
    if found:
        return min(found, key=found.get)
    return "sales_tax" if re.search(r"sales (and|&) use tax|sales tax", label, re.I) else "other"


def _purpose(kind: str, gov_type: str, label: str, words: str) -> str:
    head = f"{label} {words[:260]}"
    if kind in ("alcohol", "governance", "land_use"):
        return "other"
    if gov_type == "school_district":
        return "schools"
    if kind == "sales_tax":                                                      # the law behind each tax fixes its use
        if re.search(r"education(al)? capital|education sales", head, re.I):
            return "schools"
        if re.search(r"green space|open lands?", head, re.I):
            return "parks_culture"
        if re.search(r"i approve (a|the \w+ of a) special (transportation )?sales|transportation", head, re.I):
            return "roads"
        return "general"
    if kind == "bond" and re.search(r"sales and use tax described|above referenced project", words, re.I):
        return "roads"                                                           # bonds to be repaid from a transportation tax
    if kind == "other" and re.search(r"wastewater|sewer|sewage|water system", head, re.I):
        return "water_sewer"
    return purpose_from_text(f"{label} {words}")


def _amount(key: str, kind: str, words: str):
    unit = {"sales_tax": "rate_percent", "other_tax": "rate_percent", "bond": "principal", "property_tax": "rate_mills"}.get(kind)
    if key in AMOUNTS:
        return AMOUNTS[key], unit
    if kind == "sales_tax":
        return (0.5 if re.search(r"one-half|1/2|½", words[:400]) else 1.0), unit
    if kind == "bond" and (m := re.search(r"\$ ?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)(?:\.00)? ?(million|m\b)?", words, re.I)):
        return float(m[1].replace(",", "")) * (1e6 if m[2] else 1), unit
    if kind == "property_tax" and (m := re.search(r"(\d+(?:\.\d+)?)\)? ?mil(?:l|s)|\b(two|four) mill\b", words, re.I)):
        return (float(m[1]) if m[1] else NUMBERS[m[2].lower()]), unit
    if kind == "other_tax":
        return 1.0, unit
    return None, None


def load() -> pd.DataFrame:
    words = json.loads((DIR / "wording.json").read_text())
    subject = {p[0]: p[1:] for p in (line.split("|") for line in SUBJECT.strip().splitlines())}
    first = {k: g.split()[0] for g in MERGE for k in g.split()}
    d = questions()
    d = d[~d["key"].isin(LEAVE_OUT)]
    d = d.assign(group=d["key"].map(first).fillna(d["key"]))
    d["lead"] = d["key"].eq(d["group"])
    rows = []
    for key, g in d.sort_values("lead", ascending=False, kind="stable").groupby("group", sort=False):
        r = g.iloc[0]
        w = words.get(r["wording"] or "", {})
        text = re.sub(r"\s+", " ", re.sub(r"^\W*Normal 0 false.{0,40}_X-NONE_ ", "", w.get("text", ""))).strip()
        if key == "3058":
            text = text[text.index("Question 2"):]                              # one page holds both of Dorchester's questions
        county = COUNTY.get(key) or (w["county"].title().replace("Mccormick", "McCormick") if w.get("county") else None)
        name, gov_type, county, district = _place(key, r["filed"], county)
        yes, no = (g["no"].sum(), g["yes"].sum()) if key in TURN else (g["yes"].sum(), g["no"].sum())
        label = re.sub(r"\s+", " ", r["label"]).strip().replace("Quesstion", "Question")
        if key in subject:
            kind, purpose, amount, asked = subject[key]
            amount = float(amount) if amount else None
            unit = {"bond": "principal", "sales_tax": "rate_percent"}.get(kind) if amount else None
            title = f"{label} [{asked}]"
        else:
            kind = KIND[key][0] if key in KIND else _kind(label, text)
            purpose = KIND[key][1] if key in KIND else _purpose(kind, gov_type, label, text)
            amount, unit = _amount(key, kind, text)
            title = f"{label}: {text}"
        notes = (["yes = allow sales"] if kind == "alcohol" else []) + ([TURN[key]] if key in TURN else [])
        if district == "other" or "voting precinct" in name:
            notes.append(f"{name}, {county} County")
        title = title[:590 - sum(len(n) + 3 for n in notes)] + "".join(f" [{n}]" for n in notes)
        single = len(g) == 1 and key not in TURN and r["won"] is not None
        rows.append(dict(
            source="sc_elect", source_ref=" + ".join(g["ref"]), state="SC", date=r["date"], gov_name=name, gov_type=gov_type,
            district_kind=district, county=county, title=title, mechanism=kind, purpose=purpose,
            new_or_renewal=("unknown" if key in UNSURE or kind not in ("sales_tax", "bond", "property_tax", "other_tax") else
                            "renewal" if key in RENEWAL else "new"),
            amount=amount, amount_kind=unit, yes=int(yes), no=int(no), threshold=50.0,
            passed=bool(r["won"]) if single else yes > no, passed_basis="official" if single else "computed"))
    return pd.DataFrame(rows)


def check() -> None:
    """The state's page against the county reports, question by question, and the share of precincts that voted."""
    d = questions()
    marks = d[d["won"].notna()]
    print("winner mark disagrees with the counts:", int((marks["won"].astype(bool) != (marks["yes"] > marks["no"])).sum()), "of", len(marks))
    book: dict = {}
    for f in sorted((DIR / "counties").glob("*.zip")):
        year, county = f.stem.split("_")
        found, total = county_report("2025" if year == "20251" else year, county)
        for q in found:
            votes = tuple(n for _, n in q["votes"])
            book.setdefault((year[:4], votes), []).append((county, q["label"], len(q["precincts"]), total))
    placed = {line.split("|")[0] for line in PLACES.strip().splitlines()} | {k for g in MERGE for k in g.split()} | set(LEAVE_OUT)
    alone = 0
    for r in marks.itertuples():
        hit = book.get((r.date[:4], (r.yes, r.no)))
        if not hit:
            alone += 1
            print("  no county report with these votes:", r.key, r.date, r.filed, "|", r.label, r.yes, r.no)
        elif str(r.filed).endswith(" County") and hit[0][2] < 0.75 * hit[0][3] and r.key not in placed:
            print("  only part of the county voted:", r.key, r.date, r.filed, "|", r.label, hit[0][2:])
    print("questions whose votes stand in a county report too:", len(marks) - alone, "of", len(marks))


if __name__ == "__main__":
    save("sc_elect", load(), public=True)
