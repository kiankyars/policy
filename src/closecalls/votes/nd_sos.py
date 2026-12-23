"""North Dakota: city, county and district questions at the June and November statewide elections, 2010 to 2026.

Source: the Secretary of State's results files. Up to 2024, one "All Contests" file per election from
https://results.sos.nd.gov; for 2026, the data behind https://resultsnd.sos.nd.gov. The files hold no local questions
before 2010, and votes held on any other day (most school bonds, some city taxes) are not in them.

Results are worked out from the counts. The files print no result for local questions, and the check mark on the 2026 site
only says which side had more votes. The state says so itself, and that school bonds need 60%:
https://www.sos.nd.gov/news/school-bond-measures-need-60-pass

Share needed (N.D.C.C. is the North Dakota Century Code, https://ndlegis.gov/cencode/t57c15.pdf and so on by chapter):
  a majority: sales taxes and home rule charters (40-05.1, 11-09.1), 911 fee (57-40.6-02), extension service (11-38-01),
      senior services (57-15-56), ambulance (57-15-50, -51 and 11-28.3-04), farm-to-market road levy no. 1212 (57-15-06.3),
      county road levy since 2015 (24-05-01), county capital projects (57-15-06.6), park districts (57-15-12), public
      recreation systems (40-55-09), bus levy (57-15-55), rural fire districts (18-10-07), starting a library (40-38-01),
      a city levy for one named building or equipment purpose since 2015 (57-15-38), tax exemptions for shops (40-57.1-03),
      water supply contracts (40-33-16), the 3% levy cap (57-15-01.2), weather modification (61-04.1), appointed or
      combined county offices, numbers of commissioners, forms of city government, ordinances, publishing minutes
  60%: bonds (21-03-07), school building funds (57-15-16), county historical societies (11-11-53), more than 4 mills for a
      library (40-38-02), hospital levies and districts (23-18, 23-30), and until 2014 also county road levies (24-05-01),
      city fire levies (57-15-42, 40-05-09.2), animal shelters (40-05-19) and levies above the legal limit (57-17-02).
      Senate Bill 2144 of 2015 lowered some of these to a majority for taxes from 2015 on.
  60%: Fargo's sales taxes, by its own charter. Its lodging tax needs only a majority. The city's notice for November 2024
      says both: https://download.fargond.gov/0/notice_of_proposed_home_rule_charter_amendment-lodging_tax_november_5_2024.pdf
  Law before 2015: the State Tax Commissioner's schedule of July 2009,
      https://ndlegis.gov/api/assembly/61-2009/docs/pdf/ta020310appendixq.pdf; the 2015 law with old and new wording,
      https://ndlegis.gov/api/assembly/64-2015/documents/15-0509-04000.pdf
Tests of these shares against what happened next are in docs/data/votes_nd_sos.md.

Left out: advisory questions; titles that do not say what was asked ("County Measure 1"); and the questions in LEAVE_OUT.
Four school votes are left out because nd_leg already has them.
"""
from __future__ import annotations

import csv
import io
import json
import re
import subprocess
import sys
import time

import pandas as pd

from ..geo import RAW
from ..purpose import purpose_from_text
from ..schema import computed_result
from .common import save

DIR = RAW / "nd_sos"
EXPORT = "https://results.sos.nd.gov/ResultsExport.aspx"
API = "https://api.resultsnd.sos.nd.gov/Contest/"
AGENT = "natural-experiments-research/0.1"
ELECTIONS = {  # date: the site's id for the election (November 2024, the last one there, has no id of its own)
    "2010-06-08": "UyRxWo3653c.", "2010-11-02": "SZ68n1F5X-M.", "2012-06-12": "PJsJzM4LbMc.", "2012-11-06": "vp_Q9Zt7wF4.",
    "2014-06-10": "Q5exdCNiAsM.", "2014-11-04": "XunCiWF0O8w.", "2016-06-14": "gR2niKy4-fY.", "2016-11-08": "NT3DecKycoM.",
    "2018-06-12": "YWxkP9oDgHk.", "2018-11-06": "bdXDzl1YpEQ.", "2020-06-09": "ae0__NBsfOw.", "2020-11-03": "StuhWbgeuSk.",
    "2022-06-14": "Next2sICxjI.", "2022-11-08": "vxUYQ0lrpP4.", "2024-06-11": "OhimOTJtayc.", "2024-11-05": ""}
ELECTIONS_2026 = {"2026-06-09": "346", "2026-11-03": "348"}

COUNTIES = set("""Adams;Barnes;Benson;Billings;Bottineau;Bowman;Burke;Burleigh;Cass;Cavalier;Dickey;Divide;Dunn;Eddy;Emmons;
Foster;Golden Valley;Grand Forks;Grant;Griggs;Hettinger;Kidder;LaMoure;Logan;McHenry;McIntosh;McKenzie;McLean;Mercer;Morton;
Mountrail;Nelson;Oliver;Pembina;Pierce;Ramsey;Ransom;Renville;Richland;Rolette;Sargent;Sheridan;Sioux;Slope;Stark;Steele;
Stutsman;Towner;Traill;Walsh;Ward;Wells;Williams""".replace("\n", "").split(";"))
# Until 2014 the files print a county and a city of the same name alike. These are the city: far fewer votes than the
# county cast that day. Titles with the word "city" are recognized without help.
CITY_ROWS = {("2012-11-06", "Rolette", "Amendment of Home Rule"), ("2014-11-04", "Bottineau", "Property Tax Exemptions"),
             ("2014-11-04", "Bowman", "1% Sales Tax"), ("2014-11-04", "Steele", "Steele property tax")}
# School districts with the state's number, which is part of the name in the id table.
SCHOOLS = {"Alexander SD#2": "Alexander 2", "Beach School District": "Beach 3", "Belfield School": "Belfield 13",
           "Bismarck Public": "Bismarck 1", "Bismarck Public School Dist. 1": "Bismarck 1",
           "Bowman School District #1": "Bowman County 1",
           "Bowman School": "Bowman County 1", "Center/Stanton School District": "Center-Stanton 1",
           "Dickinson School": "Dickinson 1", "Elgin-New Leipzig SD": "Elgin-New Leipzig 49",
           "Fargo School District #1": "Fargo 1", "Goodrich School #16": "Goodrich 16",
           "Grand Forks School Dist": "Grand Forks 1", "Hettinger School": "Hettinger 13",
           "Jamestown School Dist #1": "Jamestown 1", "Lone Tree School District": "Lone Tree 6",
           "Mandan School District": "Mandan 1", "Mapleton School Dist #7": "Mapleton 7", "McClusky School #19": "McClusky 19",
           "McKenzie SD#1": "McKenzie County 1", "Minot School District": "Minot 1",
           "Nesson Public School District #2": "Nesson 2",
           "Oakes School District #41": "Oakes 41", "Surrey School District": "Surrey 41",
           "Richardton/Taylor": "Richardton-Taylor 34",
           "South Heart School": "South Heart 9", "West Fargo School Dist #6": "West Fargo 6",
           "Williston School District": "Williston 1", "Yellowstone SD#14": "Yellowstone 14"}
DISTRICTS = {"Grafton Park": ("Grafton Park District", "park"), "Langdon Park": ("Langdon Park District", "park"),
             "Northwood Park": ("Northwood Park District", "park"),
             "Lakota Ambulance - Rural": ("Lakota Area Ambulance District", "other"),
             "Medina Ambulance": ("Medina Ambulance District", "other"),
             "Bottineau EMS": ("Bottineau EMS Ambulance District", "other"),
             "Velva Ambulance": ("Velva Ambulance District", "other"),
             "Cedar River Ambulance District": ("Cedar River Ambulance District", "other"),
             "Zap Rural Fire District": ("Zap Rural Fire Protection District", "fire")}
DISTRICT_ROWS = {("2014-06-10", "Stanley", "STANLEY RURAL AMBULANCE"): ("Stanley Rural Ambulance Service District", "other"),
                 ("2016-06-14", "Alexander", "Reduction in Number of Park"): ("Alexander Park District", "park"),
                 ("2020-06-09", "Max", "5 Mill Levy-Max Park"): ("Max Park District", "park"),
                 ("2022-11-08", "Velva School District", "Velva Ambulance"): ("Velva Ambulance District", "other"),
                 ("2022-11-08", "Drake School District", "Velva Ambulance"): ("Velva Ambulance District", "other")}

# What a bare or unclear title was about, from a source that covers the vote whichever way it went, or was written before it.
NDACO22 = "https://www.ndaco.org/ndaco-news/election-results-show-citizens-support-county-tax-increases-for-important-services/"
NDACO24 = "https://www.ndaco.org/ndaco-news/archive/north-dakota-election-highlights"
NDACO26 = "https://www.ndaco.org/media/publication/county-news/issue102/July_August_2026_County_News_FINAL.pdf"
NDACO26N = "https://www.ndaco.org/media/publication/county-news/issue104/Nov-Dec_2026_County_News_11-5_PM.pdf"
FARGO24 = "https://download.fargond.gov/0/ballot_measure_hand_out.pdf"
BONDS26 = "https://www.newscoopnd.org/school-districts-struggle-to-sell-bond-measures/"  # August 2026
ABOUT = {
    ("2012-11-06", "Ward", "County Measure 2012-01"): (
        "to impose a half-cent county sales tax for a county office building, the courthouse, the jail and roads",
        "https://kenmarend.com/kenmare-news/features/new-county-half-cent-sales-tax-would-raise-393-million/"),
    ("2022-06-14", "34 - Pembina", "PCHS"): ("county historical society", NDACO22),
    ("2022-11-08", "West Fargo", "PROPOSED"): (
        "to impose a half-cent sales tax for police and fire",
        "https://issuu.com/forumcomm/docs/west_fargo_focus_october_2022/s/25212824"),
    ("2024-06-11", "08 - Burleigh", "Burleigh County Ballot Measure No. 1"): (
        "county sales tax from 0.5% to 1%, the increase to offset property taxes",
        "https://www.burleigh.gov/government/boardscommittees/home-rule-charter/2024-sales-tax-proposal/"),
    ("2024-11-05", "30 - Morton", "The Home Rule Charter Amendment"): ("1% county sales tax for public safety", NDACO24),
    ("2024-11-05", "34 - Pembina", "PCHS"): ("county historical society", NDACO24),
    ("2024-11-05", "50 - Walsh", "County Measure No. 1"): ("road and bridge levy increase", NDACO24),
    ("2024-11-05", "Fargo", "Fargodome Sales Tax"): (
        "to establish a quarter-cent sales tax to remodel and run the dome", FARGO24),
    ("2024-11-05", "Fargo", "Fargo Lodging Tax"): ("to establish a 3% lodging tax for a conference center", FARGO24),
    ("2024-11-05", "Fargo", "Fire and Police"): ("to establish a quarter-cent sales tax", FARGO24),
    ("2026-06-09", "15 - Emmons", "County Measure"): ("renewal of the hospital levy", NDACO26),
    ("2026-06-09", "19 - Grant", "County Measure"): ("appointment of the State's Attorney", NDACO26),
    ("2026-06-09", "Minot", "Minot City Measure"): (
        "to impose a half-cent sales tax for the park district and cut its property tax",
        "https://www.minotdailynews.com/news/local-news/2026/06/voters-turn-out-to-settle-ballot-contests/"),
    ("2026-11-03", "49 - Traill", "County Measure"): ("exceed the 3% levy cap", NDACO26N),
    ("2026-06-09", "Nesson Public School District #2", "Nesson Public School District #2 Measure"): (
        "one of two school bonds, $23 million and $6 million", "https://ground.news/article/low-turnout-at-ray-bond-forum"),
    ("2026-06-09", "Oakes School District #41", "Oakes School District #41 School District Measure"): (
        "school bond for heating at the high school and the elementary kitchen",
        "https://www.oakes.k12.nd.us/about-osd41/district-information/referendum-information"),
    ("2026-06-09", "Surrey School District", "Surrey School District Measure No. 2"): (
        "school bond to replace portable classrooms", "https://www.surrey.k12.nd.us/notice-of-bond-election/"),
    ("2026-11-03", "Surrey School District", "Surrey School District"): (
        "school bond to replace portable classrooms, asked again", BONDS26),
}

LEAVE_OUT = {  # (date, area, start of title): why
    ("2010-06-08", "Billings", "County Measure 1"): "advisory (time zone)",
    ("2010-06-08", "Stark", "County Measure 1"): "asks for a petition to the federal government (time zone)",
    ("2010-06-08", "City of Lisbon", "City Measure 1"): "not clear whether binding (sheriff's contract)",
    ("2010-06-08", "City of Mohall", "City Measure 1"): "share needed not established (running costs of a fire station)",
    ("2010-06-08", "McIntosh", "COUNTY MEASURE No. 001"): "share needed not established (road shop)",
    ("2010-11-02", "McLean", "County Measure 1"): "not clear whether binding (new courthouse)",
    ("2010-11-02", "Williston", "MOSQUITO"): "share needed not established (monthly charge)",
    ("2016-11-08", "Williston", "MOSQUITO"): "share needed not established (monthly charge)",
    ("2020-06-09", "Williston", "Ballot Title: Mosquito"): "share needed not established (monthly charge)",
    ("2024-06-11", "Williston", "CITY OF WILLISTON MOSQUITO"): "share needed not established (monthly charge)",
    ("2010-11-02", "Wilton", "City of Wilton Sales Tax"): "only one of the city's two county parts is in the file",
    ("2012-11-06", "Foster", "Shall Foster County levy 4 mills"): "share needed not established (road shop)",
    ("2012-11-06", "Forest River", "Fire Protection"): "share needed not established",
    ("2012-11-06", "Griggs", "New Courthouse"): "not clear whether binding, or how it was to be paid",
    ("2012-11-06", "Hazen Park", "Hazen Park Advisory"): "advisory",
    ("2012-11-06", "Richland", "Transfer of Pleasant Township"): "a question about another county's township",
    ("2012-11-06", "Rolla", "Storm Sewer"): "how it was to be paid, and so the share needed, is not stated",
    ("2012-11-06", "Rolla", "Water Main"): "how it was to be paid, and so the share needed, is not stated",
    ("2012-11-06", "Walsh", "Equal Physical Custody"): "not a local power",
    ("2014-11-04", "Valley City", "VC Tax"):
        "advisory (https://www.newsdakota.com/2014/11/03/three-measure-for-valley-city-residents-only/)",
    ("2016-06-14", "10 - Cavalier", "Excess Levy Extension"): "kind of levy not stated",
    ("2016-06-14", "Rugby", "Heart of America Library"): "not stated whether it starts a levy (majority) or raises one (60%)",
    ("2026-06-09", "Rugby", "Heart of America Library"): "not stated whether it starts a levy (majority) or raises one (60%)",
    ("2016-06-14", "Mercer", "Mercer Water Treatment Plant"): "what a yes decides is not stated",
    ("2016-11-08", "20 - Griggs", "Garrison Diversion"): "what a yes decides is not stated",
    ("2018-06-12", "20 - Griggs", "Seeking Permission to Raze"): "not clear whether binding",
    ("2018-06-12", "Dickinson School", "Increase the number of Mills"): "already in nd_leg",
    ("2020-06-09", "Williston School District", "Shall Williston"): "already in nd_leg",
    ("2022-06-14", "Yellowstone SD#14", "General Bond"): "already in nd_leg",
    ("2020-06-09", "20 - Griggs", "None Bidding"): "what a yes decides is not stated",
    ("2020-06-09", "32 - Nelson", "COUNTY LIBRARY MILL"): "not stated whether it starts a levy (majority) or raises one (60%)",
    ("2020-06-09", "43 - Sioux", "Dissolve the Sioux County"): "share needed not established",
    ("2020-06-09", None, "Garrison-Max Amb"): "only the city parts of the district are in the file",
    ("2020-11-03", "46 - Steele", "Broadcasting"): "not clear whether binding",
    ("2022-06-14", "Crosby", "St Luke's Hospital"): "kind of tax not stated",
    ("2026-06-09", "Crosby", "Consider allowing chickens"): "not clear whether binding",
    ("2026-06-09", "Glen Ullin", "Allow Chickens"): "not clear whether binding",
    ("2026-06-09", "Lansford", "City Of Lansford Allowing Chickens"): "not clear whether binding",
    ("2026-06-09", "Pembina", "City of Pembina Proposal to Allow Chickens"): "not clear whether binding",
    ("2026-06-09", "Dickinson", "City Public Safety Tax"): "kind of tax not stated",
    ("2026-11-03", "49 - Traill", "Veteran's Service"): "share needed not established",
}
# Wilton lies in two counties, which print the same question under different titles.
WILTON = {("2010-06-08", "City Of Wilton", "City of Wilton Sales Tax"), ("2010-06-08", "City of Wilton", "City Measure 1"),
          ("2012-06-12", "Wilton", "City of Wilton Sales Tax"), ("2012-06-12", "Wilton", "City Measure 2"),
          ("2026-06-09", "Wilton", "One Percent"), ("2026-06-09", "Wilton", "Wilton Measure No. 1")}

ADVISORY = r"\badvisory vote|advisory ballot|advisory #|non-?binding"
# First match wins: kind, pattern, mechanism, purpose (None: read from the words).
KINDS = [
    ("fee911", r"9-?1-?1\b|emergency services? communication", "other_tax", "public_safety"),
    ("governance", r"tax committee dissolution|personnel|broadcast", "governance", "other"),
    ("exemption", r"exemption", "other", "other"),
    ("levy cap", r"3% (?:budget|levy) cap", "levy_limit_override", "general"),
    ("excess", r"exceed the legal limit", "levy_limit_override", "general"),
    ("charter levy", r"raise the mill levy cap", "property_tax", "roads"),
    ("lodging", r"lodging tax", "other_tax", None),
    ("sales", r"sales|infrastructure tax", "sales_tax", None),
    ("historical", r"histor", "property_tax", "parks_culture"),
    ("weather", r"weather modification", "governance", "other"),
    ("extension", r"extension|county agent", "property_tax", "other"),
    ("charter roads", r"home rule charter relating to appropriating|oversight for the stutsman county road", "governance",
     "roads"),
    ("senior", r"senior c", "property_tax", "health"),
    ("annexation", r"ambulance annexation", "governance", "public_safety"),
    # by law (11-28.3-04), a vote to form an ambulance district is a vote on its levy
    ("ambulance", r"ambulance|emergency medical|\bems\b", "property_tax", "public_safety"),
    ("bond", r"\bbond", "bond", None),
    ("road", r"(?:road|farm to market|1212).*(?:lev(?:y|ies)|mill|fund)|(?:levy|mill)\w*.*(?:road|farm to market|1212)|"
             r"^road (?:&|and) bridge", "property_tax", "roads"),
    ("hospital", r"hospital", "property_tax", "health"),
    ("raise library", r"library (?:levy|fund|5-mill)", "property_tax", "parks_culture"),
    ("start library", r"library", "property_tax", "parks_culture"),
    ("rural fire", r"rural fire", "property_tax", "public_safety"),
    ("city fire", r"\bfire\b.*(?:levy|protection|dep)|levy.*\bfire\b|fire protection", "property_tax", "public_safety"),
    ("building fund", r"building fund", "property_tax", "schools"),
    ("school levy", r"excess mill levy|safety plan levy", "property_tax", "schools"),
    ("dissolve park", r"dissolve park", "governance", "parks_culture"),
    ("park", r"park\w* mill levy|park board.*mill|mill levy-max park|park district of northwood|recreation system",
     "property_tax", "parks_culture"),
    ("shelter", r"humane society", "property_tax", "other"),
    ("city fund", r"construction fund", "property_tax", "general"),
    ("capital", r"capital projects levy", "property_tax", "general"),
    ("bus", r"public transportation", "property_tax", "roads"),
    ("fair", r"county fair mill levy", "property_tax", "other"),
    ("landfill", r"waste dump", "land_use", "water_sewer"),
    ("water", r"rural water service|purchase a bulk|water purchase|purchase water", "other", "water_sewer"),
    ("smoking", r"prohibiting smoking", "other", "health"),
    ("ordinance", r"fireworks?|regulation of noise", "other", "other"),
    ("charter", r"home[- ]rule|home charter|charter|40-05\.1-06", "governance", "other"),
    ("minutes", r"minutes|proceedings|publi(?:sh|cation)", "governance", "other"),
    ("offices", r"attorney|auditor|a/t & c/r|elective|commissioners?\b|commission (?:be|by)|council|board members|"
                r"form of government|term limits|city of lansford|study committee", "governance", "other"),
]
SIXTY = {"bond", "historical", "hospital", "raise library", "building fund", "excess", "shelter", "city fund"}
SIXTY_UNTIL_2014 = {"road", "city fire"}
FARM_TO_MARKET = r"farm.to.market|1212"
MORE_PURPOSES = [("parks_culture", r"fargodome|park"),
                 ("health", r"luke|pcmh|hospital"), ("other", r"hedc|economic|jobs|conference center")]
NUMBER = {"one-quarter": 0.25, "quarter": 0.25, "one-half": 0.5, "one half": 0.5, "half": 0.5, "one": 1, "two": 2, "five": 5,
          "eight": 8, "ten": 10}
# Amounts read by hand, mostly from the long 2010 questions: the increase if the question asks for one, else the levy.
AMOUNTS = {
    ("2010-06-08", "Emmons", "County Measure 1"): (4.75, "rate_mills"),
    ("2010-06-08", "Benson", "County Measure 1"): (10, "rate_mills"),
    ("2010-06-08", "Benson", "County Measure 2"): (1, "rate_mills"),
    ("2010-06-08", "Griggs", "County Measure 2"): (5, "rate_mills"),
    ("2010-06-08", "Ramsey", "County Measure 1"): (1.25, "rate_mills"),
    ("2010-06-08", "Ramsey", "County Measure 2"): (0.5, "rate_mills"),
    ("2010-06-08", "Renville", "County Measure 1"): (0.5, "rate_mills"),
    ("2010-06-08", "Morton", "Additional Levy"): (1, "rate_mills"),
    ("2010-06-08", "City of Hatton", "City Measure 1"): (None, None),
    ("2010-06-08", "City of Hatton", "City Measure 2"): (13749.1, "annual_levy"),
    ("2010-06-08", "City of Marion", "City Measure 1"): (4536, "annual_levy"),
    ("2010-06-08", "City of Jamestown", "Mill Levy"): (0.5, "rate_mills"),
    ("2010-06-08", "City of Hettinger", "Hettinger City Sales Tax"): (0.5, "rate_percent"),
    ("2010-06-08", "City of New Salem", "Amendment"): (1.5, "rate_percent"),
    ("2010-06-08", "City Of Wilton", "City of Wilton"): (1, "rate_percent"),
    ("2010-06-08", "City of Stanley", "City Measure 3"): (None, None),
    ("2010-06-08", "Northwood Park", "City Measure"): (8, "rate_mills"),
    ("2010-06-08", "Stutsman", "Mill Levy and Sales"): (None, None),
    ("2010-06-08", "Lakota Ambulance - Rural", "Lakota"): (5, "rate_mills"),
    ("2010-06-08", "City of Velva", "City Measure 1"): (5, "rate_mills"),
    ("2010-11-02", "Foster", "County Measure 1"): (1.5, "rate_mills"),
    ("2010-11-02", "Hettinger", "Hettinger County"): (0.41, "rate_mills"),
    ("2010-11-02", "Ramsey", "County Measure 1"): (0.5, "rate_mills"),
    ("2010-11-02", "Renville", "County Measure 1"): (0.5, "rate_mills"),
    ("2010-11-02", "Stutsman", "County Extension"): (0.5, "rate_mills"),
    ("2010-11-02", "Towner", "County Measure 1"): (5, "rate_mills"),
    ("2010-11-02", "Cavalier", "County Measure 1"): (10, "rate_mills"),
    ("2010-11-02", "Logan", "SPECIAL"): (5, "rate_mills"),
    ("2010-11-02", "Cass", "FLOOD"): (0.5, "rate_percent"),
    ("2018-06-12", "Ellendale", "Increase Library"): (4, "rate_mills"),
    ("2026-06-09", "Mandan", ".75%"): (0.75, "rate_percent"),
    # from the sources named in ABOUT and, for Bismarck's bonds, from BONDS26
    ("2012-11-06", "Ward", "County Measure 2012-01"): (0.5, "rate_percent"),
    ("2022-11-08", "West Fargo", "PROPOSED"): (0.5, "rate_percent"),
    ("2024-06-11", "08 - Burleigh", "Burleigh County Ballot Measure No. 1"): (0.5, "rate_percent"),
    ("2024-11-05", "Fargo", "Fargodome Sales Tax"): (0.25, "rate_percent"),
    ("2024-11-05", "Fargo", "Fargo Lodging"): (3, "rate_percent"),
    ("2024-11-05", "Fargo", "Fire and Police"): (0.25, "rate_percent"),
    ("2026-06-09", "Minot", "Minot City Measure"): (0.5, "rate_percent"),
    ("2026-06-09", "Bismarck Public School Dist. 1", "Bismarck Public School Dist. 1 Measure No. 1"): (127_000_000, "principal"),
    ("2026-11-03", "Bismarck Public School Dist. 1", "Bismarck Public School Dist. 1 Measure No. 1"): (116_500_000, "principal"),
    ("2026-06-09", "Oakes School District #41", "Oakes School District #41"): (6_300_000, "principal"),
    ("2026-06-09", "Surrey School District", "Surrey School District Measure No. 2"): (5_800_000, "principal"),
    ("2026-11-03", "Surrey School District", "Surrey School District"): (5_800_000, "principal"),
}


def fetch() -> None:
    """Download every election file from the state's two results sites, about one request a second."""
    import requests
    from bs4 import BeautifulSoup
    DIR.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    s.headers["User-Agent"] = AGENT
    for day, eid in ELECTIONS.items():
        out = DIR / f"{day.replace('-', '')}.csv"
        if out.exists():
            continue
        url = EXPORT + (f"?eid={eid}" if eid else "")
        page = BeautifulSoup(s.get(url, timeout=60).text, "html.parser")
        form = {i["name"]: i.get("value", "") for i in page.find_all("input", type="hidden") if i.get("name")}
        button = next(i["name"] for i in page.find_all("input", type="submit") if i.get("value") == "All Contests")
        time.sleep(1.1)
        got = s.post(url, data={**form, "ctl00$MainContent$rblTypes": "1", button: "All Contests"}, timeout=120)
        got.raise_for_status()
        if b"ContestName" not in got.content[:200] or (not eid and b"Harris and Walz" not in got.content):
            raise ValueError(f"{day}: the site did not send this election's results file")
        out.write_bytes(got.content)
        time.sleep(1.1)
    for day, eid in ELECTIONS_2026.items():
        calls = {"contests": f"GetContestSearchList?cid=north-dakota&electionID={eid}"}
        calls |= {t: f"GetContestResults?cId=north-dakota&electionID={eid}&contestType={t}" for t in ("CW", "MUN", "SCH")}
        for name, call in calls.items():
            out = DIR / f"{day.replace('-', '')}_{name}.json"
            if not out.exists():
                subprocess.run(["curl", "-sSfL", "--max-time", "60", "-A", AGENT, "-o", str(out), API + call], check=True)
                time.sleep(1.1)


def read_export(day: str) -> pd.DataFrame:
    path = DIR / f"{day.replace('-', '')}.csv"
    data = path.read_bytes()
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252")
    d = pd.DataFrame(csv.DictReader(io.StringIO(text), restval=""))  # copes with the comma at the end of every line
    d = d.assign(area=d["AreaNum"].str.strip(), choice=d["CandidateName"].str.strip().str.lower(),
                 title=d["ContestName"].str.replace(r"\s+", " ", regex=True).str.strip(),
                 votes=pd.to_numeric(d["CandidateVotes"].str.replace(",", "")))
    d = d[(d["area"] != "") & d["choice"].isin(["yes", "no"]) & (d["title"] != "")]
    twice = d[d.duplicated(["area", "title", "choice", "County"])]
    if len(twice):
        raise ValueError(f"{day}: the same question twice: {twice[['area', 'title']].head().values.tolist()}")
    d = d.pivot_table(index=["area", "title"], columns="choice", values="votes", aggfunc="sum").reset_index()
    return d.assign(date=day, file=path.name)


def read_2026(day: str) -> pd.DataFrame:
    stem = day.replace("-", "")
    load_json = lambda name: json.loads((DIR / f"{stem}_{name}.json").read_text(encoding="utf-8"))["response"]["contests"]
    names, rows = load_json("contests"), []
    for kind in ("CW", "MUN", "SCH"):
        for key, c in load_json(kind).items():
            if key not in names:
                continue
            label = {k: v["name"].strip().lower() for k, v in names[key]["choices"].items()}
            votes = {label.get(x["choiceID"]): x["totalVotes"] for x in c["choices"]}
            if not {"yes", "no"} <= set(votes):
                continue
            area = str(c["districtID"]).strip()
            title = re.sub(r"\s+", " ", names[key]["contestName"]).strip().removesuffix(area).strip() or area
            rows.append(dict(area=area, title=title, yes=votes["yes"], no=votes["no"], date=day, file=f"{stem}_{kind}.json"))
    return pd.DataFrame(rows)


def find(table, day: str, area: str, title: str):
    """The entry of a hand-made table for this question: same day, same area (None: any), same start of the title."""
    for key in table:
        if key[0] == day and key[1] in (area, None) and title.startswith(key[2]):
            return key
    return None


def government(day: str, area: str, title: str) -> tuple:
    """(name, type, district kind) of the government that asked."""
    key = find(DISTRICT_ROWS, day, area, title)
    if key:
        return DISTRICT_ROWS[key][0], "special_district", DISTRICT_ROWS[key][1]
    if area in DISTRICTS:
        return DISTRICTS[area][0], "special_district", DISTRICTS[area][1]
    if area in SCHOOLS:
        return SCHOOLS[area], "school_district", None
    m = re.fullmatch(r"\d\d - (.+)", area)
    if "Billings County School District" in title:
        return "Billings County 1", "school_district", None
    if m or area == "LaMoure County EMS":
        return (m[1] if m else "LaMoure"), "county", None
    says_city = re.search(r"\bcity\b", title.replace("County/City", ""), re.I)
    if area in COUNTIES and day < "2016" and not says_city and not find(CITY_ROWS, day, area, title):
        return area, "county", None
    name = {"Taylor Ambulance District": "Taylor", "Grafton Ward 1": "Grafton", "City Cavalier": "Cavalier"}.get(area, area)
    name = re.sub(r"(?i)^city of ", "", name)
    if name not in ("Watford City", "Valley City", "Tower City"):
        name = re.sub(r" City$", "", name)
    return name, "municipality", None


def threshold(kind: str, day: str, name: str, text: str) -> float:
    if kind == "sales" and name == "Fargo":
        return 60
    if kind in SIXTY:
        return 60
    if kind in SIXTY_UNTIL_2014 and day < "2015":
        return 50 if re.search(FARM_TO_MARKET, text, re.I) else 60
    return 50


def new_or_renewal(kind: str, text: str) -> str:
    s = text.lower()
    if kind == "bond":
        return "new"
    if kind == "extension":
        s = re.sub(r"extension", " ", s)
    s = re.sub(r"additional (?:\w+ )?\(?\d+\)? years", "years", s)
    if re.search(r"increas|additional|\braise|\bimpos|establish|adopt|\benact|\bcreate|authorize collection|formation|"
                 r"does not cover", s):
        return "new"
    return "renewal" if re.search(r"renew|continu|exten[ds]|expir|reinstat|^maintain", s) else "unknown"


def amount(day: str, area: str, title: str, mechanism: str) -> tuple:
    """The one rate a title names; nothing if it names none or several."""
    key = find(AMOUNTS, day, area, title)
    if key:
        return AMOUNTS[key]
    s = re.sub(r"(?:\bno\.?|#) ?\d+", " ", title.lower().replace("½", "1/2"))  # "Measure No. 1 Mill Levy" is not one mill
    word = "|".join(NUMBER)
    if mechanism == "sales_tax":
        found = [0.5 if a == "1/2" else float(a) for a in re.findall(r"(?<![\d.])(\d*\.\d+|\d+|1/2) ?(?:%|percent)", s)]
        found = found or [NUMBER[a] for a in re.findall(rf"\b({word})[- ]?(?:percent|cent)", s)]
        return (found[0], "rate_percent") if len(set(found)) == 1 and found[0] <= 2 else (None, None)
    if mechanism in ("property_tax", "levy_limit_override"):
        found = [float(a) for a in re.findall(r"(?<![\d.])(\d*\.\d+|\d+)(?:\)|-| )*mills?\b", s)]
        found = found or [NUMBER[a] for a in re.findall(rf"\b({word}) mills?\b", s)]
        return (found[0], "rate_mills") if len(set(found)) == 1 else (None, None)
    return None, None


def load() -> pd.DataFrame:
    fetch()
    d = pd.concat([read_export(day) for day in ELECTIONS] + [read_2026(day) for day in ELECTIONS_2026], ignore_index=True)
    out, left = [], {}
    used = {name: set() for name in ("ABOUT", "LEAVE_OUT", "AMOUNTS", "CITY_ROWS", "DISTRICT_ROWS")}
    for r in d.itertuples():
        why = find(LEAVE_OUT, r.date, r.area, r.title)
        if why:
            used["LEAVE_OUT"].add(why)
            left.setdefault("listed in LEAVE_OUT", []).append(r)
            continue
        about = find(ABOUT, r.date, r.area, r.title)
        wilton = find(WILTON, r.date, r.area, r.title)
        text = r.title + (f" [about: {ABOUT[about][0]}]" if about else "") + (" [Wilton sales tax]" if wilton else "")
        if re.search(ADVISORY, text, re.I):
            left.setdefault("advisory", []).append(r)
            continue
        kind = next((k for k in KINDS if re.search(k[1], text, re.I)), None)
        if kind is None:
            left.setdefault("title does not say what was asked", []).append(r)
            continue
        name, gov_type, district = government(r.date, r.area, r.title)
        purpose = kind[3]
        if purpose is None:
            purpose = purpose_from_text(re.sub(rf"(?i)\b{re.escape(name)}\b|supplemental|gross receipts?", " ", text))
            if purpose == "unknown":
                purpose = next((p for p, rx in MORE_PURPOSES if re.search(rx, text, re.I)), "unknown")
        rate, rate_kind = amount(r.date, r.area, r.title, kind[2])
        for table, keys in (("ABOUT", about), ("AMOUNTS", find(AMOUNTS, r.date, r.area, r.title)),
                            ("CITY_ROWS", find(CITY_ROWS, r.date, r.area, r.title)),
                            ("DISTRICT_ROWS", find(DISTRICT_ROWS, r.date, r.area, r.title))):
            if keys:
                used[table].add(keys)
        money = kind[2] not in ("governance", "other", "land_use")
        out.append(dict(source_ref=f"{r.file}: {r.area}", date=r.date, gov_name=name, gov_type=gov_type, district_kind=district,
                        title=text.replace(" [Wilton sales tax]", ""), kind=kind[0], mechanism=kind[2], purpose=purpose,
                        new_or_renewal=new_or_renewal(kind[0], text) if money else "unknown", amount=rate, amount_kind=rate_kind,
                        yes=r.yes, no=r.no, threshold=threshold(kind[0], r.date, name, text), wilton=bool(wilton)))
    for name, table in (("ABOUT", ABOUT), ("LEAVE_OUT", LEAVE_OUT), ("AMOUNTS", AMOUNTS), ("CITY_ROWS", CITY_ROWS),
                        ("DISTRICT_ROWS", DISTRICT_ROWS)):
        if set(table) - used[name]:
            raise ValueError(f"{name} entries that match no question: {set(table) - used[name]}")
    print(f"{len(d):,} local questions in the files; left out: " + "; ".join(f"{len(v)} {k}" for k, v in left.items()))
    out = pd.DataFrame(out)

    # One question, two parts: Wilton's two counties, and the Velva ambulance district's three voting areas.
    parts = out["wilton"] | (out["gov_name"] == "Velva Ambulance District")
    first = {c: "first" for c in out.columns if c not in ("yes", "no", "date", "gov_name", "source_ref")}
    joined = out[parts].groupby(["date", "gov_name"], as_index=False).agg(
        {**first, "yes": "sum", "no": "sum", "source_ref": lambda s: " + ".join(s)})
    out = pd.concat([out[~parts], joined], ignore_index=True)
    out["source"], out["state"] = "nd_sos", "ND"
    out["passed"], out["passed_basis"] = computed_result(out["yes"], out["no"], out["threshold"]), "computed"
    return out


if __name__ == "__main__":
    raw = load()
    if "--kinds" in sys.argv:
        columns = ["date", "gov_name", "gov_type", "kind", "mechanism", "purpose", "new_or_renewal", "amount", "amount_kind",
                   "threshold", "yes", "no", "title"]
        raw[columns].to_csv(sys.argv[-1], index=False)
    save("nd_sos", raw, public=True)
