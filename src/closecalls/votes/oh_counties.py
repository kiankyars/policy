"""Ohio: every local question in the official results of six county boards of elections (Columbus's county and five others).

Ohio has no open statewide file of local questions with votes: the Secretary of State's site turns programs away, and the
school boards' database (oh_osba) covers schools only. These six counties post their official reports openly:
  Franklin  1990-2026  https://vote.franklincountyohio.gov    Stark     2010-2026  https://www.starkcountyohio.gov/government/offices/board_of_elections
  Butler    2006-2020  https://elections.bcohio.gov           Lake      2014-2026  https://www.lakecountyohio.gov/boe
  Clermont  2010-2025  https://boe.clermontcountyohio.gov     Delaware  1989-2026  https://vote.delawarecountyohio.gov
oh_counties_files.csv lists each report with its address, election day and reader. Reports that are pictures were read by
eye into oh_counties_scans.csv (1,340 questions; each agrees with the percentage printed beside it, where there is one).

Law: more than half of the votes cast on the question, for every kind of question here and for the whole period.
  taxes outside the ten-mill limit   Ohio Constitution XII.2; Ohio Revised Code (ORC) 5705.191, 5705.21, 5705.26; decreases 5705.261
  bonds                              ORC 133.18(H)
  income taxes                       schools ORC 5748.03(C); cities and villages 718.04
  sales taxes                        ORC 5739.021 (county), 306.70 (transit)
  liquor options                     ORC 4301.36, 4301.361, 4301.364, by precinct
  zoning, ordinances, charters       ORC 303.12 and 519.12; 731.28 and 731.29; Ohio Constitution XVIII.8 and 9
  electricity and gas buying groups  ORC 4928.20
All at https://codes.ohio.gov. Test: Franklin's reports of 1990-2005 print "A Majority Affirmative Vote is Necessary for
Passage" above the questions, for levies, bonds, income taxes, charters, ordinances, aggregation and liquor options alike;
Delaware County prints the official outcome of 434 questions and 431 agree with more than half (the other three contradict
their own votes and are refused).

Choices
  - A report shows one county's votes unless it says otherwise. Franklin's main reports and Stark's "overlap" reports add the
    neighbouring counties; for all others a government with land in a second county (CROSSING, from the Census lists below) is
    incomplete, and its counts are left out: the row is refused, with the partial votes in source_ref.
      https://www2.census.gov/geo/docs/reference/codes2020/place_by_cou/st39_oh_place_by_county2020.txt
      https://www2.census.gov/programs-surveys/saipe/guidance-geographies/districts-counties/sdlist-23.xls
  - One question often appears in two reports. County, day, government and issue number identify it (Lake numbers each page
    anew, so there the votes do); complete counts win over partial ones and amended reports over earlier ones.
  - A liquor option belongs to its precinct, so gov_name is the precinct and it is never linked to the city.
  - A replacement or substitute levy counts as a renewal. A vote to lower or repeal a tax is "other". Franklin's reports up to
    2005 mark renewals and replacements and leave new taxes unmarked: the full texts of May 2002, 2003 and 2005 say
    "additional" for every unmarked one, and so does oh_osba for all ten that it labels.
"""
from __future__ import annotations

import re
import subprocess
import time
from pathlib import Path

import numpy as np
import pandas as pd

from ..geo import ROOT
from ..purpose import purpose_from_text, renewal_from_text
from ..schema import computed_result
from . import oh_counties_readers as read
from .common import save

RAW = ROOT / "data" / "raw"
HERE = Path(__file__).parent
QUESTIONS = RAW / "oh_counties_questions.csv"            # every question as read from the reports (a cache; delete to redo)
CLIENT = "natural-experiments-research/0.1"

# ---------------------------------------------------------------- 1. read the reports


def extract() -> pd.DataFrame:
    """One row per yes/no question per report, as printed. Takes several minutes, so the result is cached."""
    if QUESTIONS.exists():
        return pd.read_csv(QUESTIONS, dtype=dict(date=str, title=str, note=str), keep_default_na=False, na_values=dict(pct="", tv=""))
    files, out = pd.read_csv(HERE / "oh_counties_files.csv", dtype=str), []
    for x in files.itertuples():
        kind, _, arg = x.reader.partition(":")
        f = str(RAW / f"oh_{x.county.lower()}" / x.file)
        if kind in ("issues", "table", "contents", "scan", "typed", "book", "check"):
            continue                                       # lists of descriptions; pictures (oh_counties_scans.csv); totals only; one county's part
        q = dict(text=lambda: read.text(read.pdf_lines(f)), lorain=lambda: read.text(read.lorain(read.pdf_lines(f))), sovc=lambda: read.sovc(f), stark=lambda: read.stark(read.grid(f, "0")),
                 channels=lambda: read.channels(read.grid(f, arg)), summary=lambda: read.summary(read.grid(f, arg, 16)),
                 wide=lambda: read.wide(read.grid(f, arg)),
                 overlap=lambda: read.overlap(read.sheet_lines(f) if ".xls" in f else read.pdf_text(f).replace("\f", "\n").split("\n")))[kind]()
        book = files[(files.date == x.date) & (files.county == x.county) & files.reader.str.startswith("book")]
        if kind == "wide" and len(book):                   # the canvass book adds late absentee ballots and other counties
            totals = read.book(str(RAW / f"oh_{x.county.lower()}" / book.file.iloc[0]), len(q))
            assert all(a + b >= c["yes"] + c["no"] for (a, b), c in zip(totals, q))
            q = [{**c, "yes": a, "no": b} for (a, b), c in zip(totals, q)]
        out += [dict(county=x.county, date=x.date, reader=kind, scope=x.scope, file=x.file, **c) for c in q]
    d = pd.DataFrame(out).reindex(columns=["county", "date", "reader", "scope", "file", "title", "ylab", "yes", "nlab", "no", "tv", "pct", "note"])
    d.to_csv(QUESTIONS, index=False)
    return d.fillna({c: "" for c in ("title", "ylab", "nlab", "note")})


KIND = re.compile(r"^(.*(?:\)|Levy|Levies|Issues?|Amendments?|Commission|Renewal|Additional|Replacement|Substitute|Increase|Tax))\s+(\D+?)\s*[*–-]?\s*$")


def descriptions() -> dict:
    """(county, date, issue number) -> the wording in the certified issue lists of Franklin County, 2011-2026, and Lorain County, 2008-2018"""
    files, out = pd.read_csv(HERE / "oh_counties_files.csv", dtype=str), {}
    for x in files[files.reader == "issues"].itertuples():
        for n, (whose, what, rate) in read.issue_list(str(RAW / "oh_franklin" / x.file)).items():
            second = [m.start() for m in re.finditer(r"\bProposed\b", whose)][1:2]
            if second:                                     # the next issue belongs to another county, has no number and ran on
                whose = whose[:second[0]]
                m = KIND.match(whose)
                whose = m[1] if m and not re.match("Current", m[2]) else whose
                rate = re.split(r"(?<=commencing in \d{4})\s", rate)[0]
            whose = re.sub(r"(?<=.{12})\b(Charter )?Village of Lithopolis.*", "", whose)
            out.setdefault(("Franklin", x.date, n), squash(f"{whose} | {what} | {rate}"))
    for x in files[files.reader == "contents"].itertuples():
        out.update({("Franklin", x.date, n): " | ".join(row) for n, row in read.contents(str(RAW / "oh_franklin" / x.file)).items()})
    for x in files[files.reader == "table"].itertuples():
        out.update({("Lorain", x.date, n): " | ".join(row) for n, row in read.issue_table(str(RAW / "oh_lorain" / x.file)).items()})
    return out


# ---------------------------------------------------------------- 2. titles
JUNK = re.compile(
    r"^(Stark|Butler|Lake|Clermont) Cou\w*\b.*?\bOfficial\b|^Stark Cou Primary/Spec May \d+|^(2009 GENERA )?Novemeber 3, 2009 Ge\w*( Election Official)?|"
    r"^\d{4} (General|Primary|August Primary|Special)( Election)? Franklin County (Only|- Most Populous)|Franklin County (Only|- Most Populous)\b|"
    r"^General Election ?- ?November \d+, \d{4}|^General Election November \d+, \d{4}|_x000D_|<NL>|\bVote for( not more than)? \d+\b|\bNon$|"
    r"^Lorain Co\w*( Primary - Spe\w*)? (?=\d{1,3}[A-D]? )|^(OFFICIAL .* )?COUNT PERCENT (?=.{10})|\W*Clermont (County|Custom)[^#]{0,60}?\d+ of \d+ |VOTES % DAY ABSENTEE PROVISIONAL|^Question and Issue Overlaps|^Questions and Issues|^Summary for:.*?Tabulators,?(?: All Counting Groups)?", re.I)
MARK = re.compile(r"(?:\bissue|\biss\.?|#)\s*[#:]?\s*0*(\d{1,3})\s?([a-d])?\b(?! ?mill)|(?:^|\s)0*(\d{1,3})\s?([a-d])?[.)\-] ?(?=[A-Z][A-Za-z])", re.I)


def squash(s) -> str:
    return re.sub(r"\s+", " ", str(s)).strip()


def tidy(title: str) -> str:
    """the title without page headings and without the tail of the contest printed above it"""
    t = title.replace("\xad", "-").replace("\u2010", "-").replace("\u2011", "-").replace("’", "'")
    t = squash(JUNK.sub(" ", squash(re.split(r"(?:\b0\s+){4,}", t)[-1])))
    marks = [m for m in MARK.finditer(t) if m.start() > 0]
    if marks and re.search(r"\b(council|board of education|central committee|candidate|judge|trustee|mayor|auditor|treasurer)\b", t[:marks[-1].start()], re.I):
        tail = t[marks[-1].start():].strip()
        t = tail if len(re.sub(r"(?i)issue|[^a-z]", "", tail)) > 5 else t
    return t


def number(title: str) -> str:
    """the ballot issue number, with its letter for a liquor option ('#17A' -> '17a')"""
    m = re.search(r"\(\s*(?:ISSUE|ISS)?\.?\s*#\s*0*(\d{1,3})\s?([A-Da-d]?)\)", title)               # 'I5 COLS PROP BND ISS (ISS#4)'
    if not m and not re.match(r"[IC]\d+ ", title):
        m = re.match(r"\W*(?:ISSUE|ISS\.?)?\s*[#:]?\s*0*(\d{1,3})\s?([A-Da-d]?)(?=[\s.):\-]|$)(?! ?(?:mill|st\b|nd\b|rd\b|th\b))", title, re.I)
    m = m or re.search(r"\b(?:ISSUE|ISS\.?)\s*#?\s*0*(\d{1,3})\s?([A-Da-d]?)\b", title, re.I) or re.search(r"#\s*0*(\d{1,3})\s?([A-Da-d]?)\b", title)
    q = re.search(r"QUESTION ?#? ?(\d)\b", title)                                                   # Butler asks two questions under one number
    return m[1] + (m[2] or "").lower() + (f" question {q[1]}" if q else "") if m else ""


def bare(title: str) -> str:
    """the title in capitals, without the issue number and without the sheet's column number"""
    t = re.sub(r"^[IC]\d+ ", "", squash(title).upper())
    t = re.sub(r"\(\s*(?:ISSUE|ISS)?\.?\s*#?\s*\d{1,3}\s?[A-D]?\)|\b(?:ISSUE|ISS)\.?\s*#?\s*\d{1,3}\s?[A-D]?\b[:.)\-]*|#\s*\d{1,3}\s?[A-D]?\b[:.)\-]*|"
               r"^\W*\d{1,3}[A-D]?\s*[.:\-)]\s*|^\W*\d{1,3}[A-D]? (?=[A-Z])", " ", t)
    return squash(t).strip(" -:,")
# ---------------------------------------------------------------- 3. whose question it is
MUNI = dict(
    Franklin="Ashville|Bexley|Brice|Canal Winchester|Columbus|Dublin|Gahanna|Grandview Heights|Grove City|Groveport|Harrisburg|Hilliard|"
             "Lithopolis|Lockbourne|Marble Cliff|Minerva Park|New Albany|New Rome|Obetz|Pickerington|Plain City|Powell|Reynoldsburg|Riverlea|"
             "Upper Arlington|Urbancrest|Valleyview|Westerville|Whitehall|Worthington",
    Stark="Alliance|Beach City|Brewster|Canal Fulton|Canton|East Canton|East Sparta|Hartville|Hills and Dales|Limaville|Louisville|"
          "Magnolia|Massillon|Meyers Lake|Minerva|Navarre|North Canton|Waynesburg|Wilmot",
    Butler="College Corner|Fairfield|Hamilton|Jacksonburg|Middletown|Millville|Monroe|New Miami|Oxford|Seven Mile|Sharonville|"
           "Somerville|Trenton|West Elkton",
    Clermont="Amelia|Batavia|Bethel|Chilo|Felicity|Loveland|Milford|Moscow|Neville|New Richmond|Newtonsville|Owensville|Williamsburg",
    Lake="Eastlake|Fairport Harbor|Grand River|Kirtland|Kirtland Hills|Lakeline|Madison Village|Mentor|Mentor-on-the-Lake|North Perry|"
         "Painesville|Perry Village|Timberlake|Waite Hill|Wickliffe|Willoughby|Willoughby Hills|Willowick",
    Lorain="Amherst|Avon|Avon Lake|Elyria|Grafton|Kipton|LaGrange|Lorain|North Ridgeville|Oberlin|Rochester|Sheffield|Sheffield Lake|"
           "South Amherst|Vermilion|Wellington")
TWP = dict(
    Franklin="Blendon|Brown|Clinton|Franklin|Hamilton|Jackson|Jefferson|Madison|Mifflin|Norwich|Perry|Plain|Pleasant|Prairie|Sharon|"
             "Truro|Washington",
    Stark="Bethlehem|Canton|Jackson|Lake|Lawrence|Lexington|Marlboro|Nimishillen|Osnaburg|Paris|Perry|Pike|Plain|Sandy|Sugarcreek|"
          "Tuscarawas|Washington",
    Butler="Fairfield|Hanover|Lemon|Liberty|Madison|Milford|Morgan|Oxford|Reily|Ross|St Clair|Wayne|West Chester",
    Clermont="Batavia|Franklin|Goshen|Jackson|Miami|Monroe|Ohio|Pierce|Stonelick|Tate|Union|Washington|Wayne|Williamsburg",
    Lake="Concord|Leroy|Madison|Painesville|Perry",
    Lorain="Amherst|Brighton|Brownhelm|Camden|Carlisle|Columbia|Eaton|Elyria|Grafton|Henrietta|Huntington|La Grange|New Russia|Penfield|"
           "Pittsfield|Rochester|Sheffield|Wellington")
SCHOOL = dict(  # how a district appears in the reports, then its full name
    Franklin="BEXLEY=Bexley City|CANAL WINCH=Canal Winchester Local|C-?TEC=C-TEC JVSD|COLUMBUS=Columbus City|DELAWARE (AREA|CAREER)=Delaware JVSD|"
             "DUBLIN=Dublin City|EASTLAND=Eastland-Fairfield JVSD|GAHANNA=Gahanna-Jefferson City|GRANDVIEW=Grandview Heights City|"
             "GROVEPORT=Groveport Madison Local|HAMILTON=Hamilton Local|HILLIARD=Hilliard City|JOHNSTOWN=Johnstown-Monroe Local|"
             "JONATHAN=Jonathan Alder Local|LICKING=Licking Heights Local|MADISON.PLAINS?=Madison-Plains Local|NEW ALBANY=New Albany-Plain Local|"
             "OLENTANGY=Olentangy Local|PICKERINGTON=Pickerington Local|PLAIN=New Albany-Plain Local|REYNOLDSBURG=Reynoldsburg City|SOUTH.?WESTERN=South-Western City|"
             "SOUTHWEST LICKING=Southwest Licking Local|TEAYS=Teays Valley Local|TOLLES=Tolles JVSD|UPPER ARLINGTON=Upper Arlington City|"
             "WESTERVILLE=Westerville City|WHITEHALL=Whitehall City|WORTHINGTON=Worthington City",
    Stark="ALLIANCE=Alliance City|BROWN=Brown Local|BUCKEYE=Buckeye JVSD|NORTH CANTON=North Canton City|(CANTON CITY|CITY OF CANTON)=Canton City|"
          "CANTON=Canton Local|FAIRLESS=Fairless Local|JACKSON=Jackson Local|LAKE=Lake Local|LOUISVILLE=Louisville City|MARLINGTON=Marlington Local|"
          "MASSILLON=Massillon City|MINERVA=Minerva Local|NORTHWEST=Northwest Local|OSNABURG=Osnaburg Local|PERRY=Perry Local|PLAIN=Plain Local|"
          "SANDY=Sandy Valley Local|SOUTHEAST=Southeast Local|TUSC\\w*=Tuscarawas Valley Local|TUSLAW=Tuslaw Local|WAYNEDALE=Southeast Local|WAYNE COUNTY=Wayne County JVSD|"
          "(R G DRAGE|STARK COUNTY AREA)=Stark County Area JVSD",
    Butler="COLLEGE CORNER=College Corner Local|EATON=Eaton Community|WARREN CO=Warren County JVSD|EDGEWOOD=Edgewood City|FAIRFIELD=Fairfield City|HAMILTON=Hamilton City|"
           "LAKOTA=Lakota Local|MADISON=Madison Local|MASON=Mason City|(MIAMI VALLEY|MVCTC)=Miami Valley Career Tech JVSD|MIDDLETOWN=Middletown City|"
           "MONROE=Monroe Local|NEW MIAMI=New Miami Local|NORTHWEST=Northwest Local|PREBLE.SHAWNEE=Preble Shawnee Local|PRINCETON=Princeton City|"
           "ROSS=Ross Local|SOUTHWEST=Southwest Local|TALAWANDA=Talawanda City|GREAT OAKS=Great Oaks JVSD|(BUTLER TECH|BUTLER COUNTY|D ?RUSSEL)=Butler County JVSD|"
           "VALLEY VIEW=Valley View Local",
    Clermont="BATAVIA=Batavia Local|BETHEL=Bethel-Tate Local|BLANCHESTER=Blanchester Local|(CLERMONT NORTH\\w*|CNE|NORTHEASTERN)=Clermont Northeastern Local|"
             "FELICITY=Felicity-Franklin Local|FOREST HILLS=Forest Hills Local|GOSHEN=Goshen Local|LITTLE MIAMI=Little Miami Local|LOVELAND=Loveland City|"
             "MILFORD=Milford Exempted Village|NEW RICHMOND=New Richmond Exempted Village|WEST CLERMONT=West Clermont Local|WESTERN BROWN=Western Brown Local|"
             "WILLIAMSBURG=Williamsburg Local|GREAT OAKS=Great Oaks JVSD|GRANT=U S Grant JVSD|WARREN CO=Warren County JVSD",
    Lake="AUBURN=Auburn JVSD|CHARDON=Chardon Local|FAIRPORT=Fairport Harbor Exempted Village|KIRTLAND=Kirtland Local|MADISON=Madison Local|"
         "MENTOR=Mentor Exempted Village|PAINESVILLE T\\w+=Riverside Local|PAINESVILLE=Painesville City Local|PERRY=Perry Local|RIVERSIDE=Riverside Local|"
         "WICKLIFFE=Wickliffe City|WILLOUGHBY=Willoughby-Eastlake City",
    Lorain="AMHERST=Amherst Exempted Village|AVON LAKE=Avon Lake City|AVON=Avon Local|BLACK RIVER=Black River Local|BUCKEYE=Buckeye Local|CLEARVIEW=Clearview Local|"
           "COLUMBIA=Columbia Local|ELYRIA=Elyria City|FIRELANDS?=Firelands Local|KEYSTONE=Keystone Local|LORAIN (COUNTY |CO )?(JVS|JOINT|J\\.?V|VOC)=Lorain County JVSD|"
           "LORAIN=Lorain City|MAPLETON=Mapleton Local|MIDVIEW=Midview Local|NEW LONDON=New London Local|NORTH RIDGEVILLE=North Ridgeville City|OBERLIN=Oberlin City|"
           "OLMSTED=Olmsted Falls City|POLARIS=Polaris JVSD|SHEFFIELD=Sheffield-Sheffield Lake City|STRONGSVILLE=Strongsville City|VERMILION=Vermilion Local|"
           "WELLINGTON=Wellington Exempted Village|(ASHLAND|ASH CO|WEST HOLMES)=Ashland County-West Holmes JVSD|MEDINA CO=Medina County JVSD|E\\.?H\\.?O\\.?V\\.?E=EHOVE JVSD")
SPECIAL = dict(  # districts that are neither the county, a city, a township nor a school district: pattern=name=kind
    Franklin="BEXLEY.*LIBRARY=Bexley Public Library=library|COLUMBUS.*LIBRARY=Columbus Metropolitan Library=library|"
             "GRANDVIEW.*LIBRARY=Grandview Heights Public Library=library|SOUTHWEST PUBLIC LIBR=Southwest Public Libraries=library|"
             "UPPER ARLINGTON.*LIBRARY=Upper Arlington Public Library=library|WESTERVILLE.*LIBRARY=Westerville Public Library=library|"
             "WORTHINGTON.*LIBRAR=Worthington Libraries=library|PICKERINGTON.*LIBRARY=Pickerington Public Library=library|"
             "PLAIN CITY (PL\\b|.*LIBRARY)=Plain City Public Library=library|STERLING.*LIBRARY=Mt Sterling Public Library=library|"
             "DELAWARE.*LIBRARY=Delaware County District Library=library|(COTA\\b|CENTRAL OHIO TRANSIT)=Central Ohio Transit Authority=transit|"
             "METRO(POLITAN)? PARKS?=Columbus and Franklin County Metropolitan Park District=park|HILLIARD.*REC=Hilliard Area Joint Recreation District=park|UPPER ARLINGTON.*REC=Upper Arlington Joint Recreation District=park|SHARON.?RIVERLEA=Sharon-Riverlea Fire District=fire|NEW AL\\w*.*PLA?I?N?.* P(AR)?KS?\\b(?!.*TOWNSHIP)=New Albany-Plain Local Joint Park District=park|"
             "CANAL WINCHESTER.*REC=Canal Winchester Joint Recreation District=park|COLUMBUS STATE=Columbus State Community College=community_college",
    Stark="LOUISVILLE.*LIBRARY=Louisville Public Library=library|MASSILLON.*LIBRARY=Massillon Public Library=library|CANAL FULTON.*LIBRARY=Canal Fulton Public Library=library|"
          "NORTH CANTON.*LIBRARY=North Canton Public Library=library|RODMAN=Rodman Public Library=library|STARK.*LIBRARY=Stark County District Library=library|"
          "MOHAWK VALLEY=Mohawk Valley Joint Fire District=fire|NAVARRE ?- ?BETHLEHEM=Navarre-Bethlehem Joint Fire District=fire|"
          "SANDY CREEK=Sandy Creek Joint Fire District=fire|QUAD=Quad Ambulance District=fire|TRI-? ?DIV=Tri-Division Ambulance District=fire|"
          "(SARTA\\b|REGIONAL TRANSIT)=Stark Area Regional Transit Authority=transit|CANTON JOINT REC=Canton Joint Recreation District=park|"
          "STARK.*PARK=Stark County Park District=park|SCHOOL FINANCING=Stark County School Financing District=other",
    Butler="LANE.*LIBRARY=Lane Public Library=library|(MIDPOINTE|MIDDLETOWN PUBLIC) LIBRARY=MidPointe Library System=library|"
           "METRO ?PARKS=MetroParks of Butler County=park|(REGIONAL TRANSIT|BCRTA)=Butler County Regional Transit Authority=transit",
    Clermont="PARK DISTRICT=Clermont County Park District=park|CENTRAL JOINT FIRE=Central Joint Fire and EMS District=fire",
    Lake="METROPARKS=Lake Metroparks=park|LAKELAND=Lakeland Community College=community_college|(MORLEY|LAKE COUNTY LIB)=Morley Library=library|"
         "PERRY.*LIBRARY=Perry Public Library=library|PERRY.*JOINT FIRE=Perry Joint Fire District=fire|FAIRPORT.*LIBRARY=Fairport Harbor Public Library=library|"
         "MADISON.*LIBRARY=Madison Public Library=library|KIRTLAND.*LIBRARY=Kirtland Public Library=library|MENTOR.*LIBRARY=Mentor Public Library=library|"
         "WICKLIFFE.*LIBRARY=Wickliffe Public Library=library|WILLOUGHBY.*LIBRARY=Willoughby-Eastlake Public Library=library|LAKETRAN=Laketran=transit|MADISON JOINT REC=Madison Joint Recreation District=park|MADISON FIRE DISTRICT=Madison Joint Fire District=fire|"
         "SCHOOL FINANCING=Lake County School Financing District=other",
    Lorain="(COMMUNITY COLLEGE|LCCC)=Lorain County Community College=community_college|RITTER=Ritter Public Library=library|PORT AUTHORITY=Lorain Port Authority=port|HERRICK=Herrick Memorial Library=library|"
           "GRAFTON.*LIBRARY=Grafton-Midview Public Library=library|AVON LAKE.*LIBRARY=Avon Lake Public Library=library|OBERLIN.*LIBRARY=Oberlin Public Library=library|"
           "AMHERST.*LIBRARY=Amherst Public Library=library|METRO ?PARKS?=Lorain County Metropolitan Park District=park|NEW LONDON.*LIBRARY=New London Public Library=library|"
           "ERIE (COUNTY|CO\\b)=Erie County General Health District=other|LORAIN (COUNTY|CO).*HEALTH DIST=Lorain County General Health District=other|"
           "\\bS(OUTH|O)?\\.? LOR.* AMB=South Lorain County Ambulance District=fire|JOINT POLICE DIST=Lorain County Joint Police District=other|CENTRAL LOR.* AMB=Central Lorain County Ambulance District=fire|WELLINGTON (COMM\\w*|JOINT).* FIRE=Wellington Community Fire District=fire",
    Delaware="")
SCHOOL_WORD = re.compile(r"\b(C\.?S\.?D|L\.?S\.?D|E\.?V\.?S\.?D|E\.?S\.?D|CSD\w*|JVSD?|JVC|S\.D|SD)\b|SCHOOL|EXEMPTED|\bVS\b|CAREER|VOCATIONAL|C-?TEC\b|\bLOCAL (SCH|TAX|BOND)|\bCITY SCH|\bLOCAL$")
COUNTY_WORD = re.compile(
    r"\b(FRANKLIN|FRANK|STARK|LAKE|BUTLER|CLERMONT|LORAIN) (COUNTY|CO)\b|\bCOUNTY.?WIDE|ADAMH|ALCOHOL,? DRUG|MENTAL (HEALTH|RET)|\bMR/?DD\b|DEVELOPMENTAL DIS|\bDD\b|BOARD OF D|"
    r"DISABILIT|CHILD(REN)?'?S? S(ERV|RV)|\bCCDD|\bCH SRV|SENIOR (SERV|OPT|CIT)|ELDERLY|\bZOO|\bCOSI\b|\b9-?1-?1\b|TUBERCULOSIS|CORONER|CRIME LAB|JAIL")
SHORT = [  # the sheets' abbreviations, spelled out before any name is looked for
    (r"\bCOLS\b", "COLUMBUS"), (r"\bREYNS\b", "REYNOLDSBURG"), (r"\bWESTV\b|\bWESTERV\b", "WESTERVILLE"), (r"\bWORTH\b", "WORTHINGTON"),
    (r"\bUPP+ER ARL\b\.?|\bUPPPER ARLINGTON\b|\bUA\b(?= (CSD|CITY|CHARTER|PROP|TAX))", "UPPER ARLINGTON"), (r"\bCANAL WIN(CH)?\b\.?|\bCANAL WINCHES\b", "CANAL WINCHESTER"),
    (r"\bGRANDV(IEW)?\b( HGTS| HTS)?\b\.?(?! HEI)", "GRANDVIEW HEIGHTS"), (r"\bGROVEPORT[- ]MAD\b", "GROVEPORT MADISON"), (r"\bMINERVA PK\b", "MINERVA PARK"),
    (r"\bMIFF\b", "MIFFLIN"), (r"\bJEFF\b", "JEFFERSON"), (r"\bHAMIL\b", "HAMILTON"), (r"\bWASH\b", "WASHINGTON"), (r"\bFRNKLN\b|\bFRANKLN\b", "FRANKLIN"),
    (r"\bMENTOR[ /\-]+(ON[ \-]THE[ \-])?LAKE\b", "MENTOR-ON-THE-LAKE"), (r"\bST\.? ?CLAIR(?= (EMS|FIRE|EXCL))", "ST CLAIR TOWNSHIP"), (r"\bCSB\b", "BUTLER COUNTY CHILDREN SERVICES"),
    (r" TOTAL$", ""), (r"\bPRARIE\b", "PRAIRIE"), (r"\bMADSION\b", "MADISON"), (r"\bPAINESVILEL\b", "PAINESVILLE"), (r"\bWLBY\b", "WILLOUGHBY"), (r"\bMENT\b", "MENTOR"),
    (r"\bFFTWP(?= (?!\d))", "FAIRFIELD TOWNSHIP"), (r"\bST\. ?CLAIR\b|\bSAINT CLAIR\b", "ST CLAIR"), (r"\bSUGAR CREEK\b", "SUGARCREEK"), (r"\bLIFESQUAD\b", "LIFE SQUAD"),
    (r"\b(TWP|TWNSHP|TNSHP|TOWNSHIPS)\b\.?", "TOWNSHIP"), (r"\bLIB\b", "LIBRARY"), (r"\bUNIONTOWN POLICE DIST\w*", "LAKE TOWNSHIP POLICE DISTRICT"),
    (r"\bPOL(ICE)? DIST\b\.?|\bPD(?= )", "POLICE DISTRICT"), (r"\bRD DIST\b|\bROAD DIST\b", "ROAD DISTRICT"), (r"\bFIRE DIST\b\.?", "FIRE DISTRICT"),
    (r"\bT(A)?X LE?VY?\b|\bPROP TX\b", "TAX LEVY"), (r"\bLVY\b", "LEVY"), (r"\bBND\b|\bBNDISS\b", "BOND"), (r"\bISS\b", "ISSUE"), (r"\bPROP\b", "PROPOSED"),
    (r"\bSFTY\b", "SAFETY"), (r"\bHLTH\b", "HEALTH"), (r"\bSTS AND HI\w+", "STREETS AND HIGHWAYS"), (r"\bSR\.? CIT\w*", "SENIOR CITIZENS"),
    (r"\bMUNI\b", "MUNICIPAL"), (r"\bREF(EREN|EREND)?\b(?= (ON|ZON))", "REFERENDUM"), (r"\bZON\b", "ZONING"), (r"\bCHTR\b|\bCHAR\b", "CHARTER"), (r"\bAMEND?\b\.?", "AMENDMENT"),
    (r"\(REPL?\)|\bRPL\b|\bREPL\b\.?", "REPLACEMENT"), (r"\(REN\)|\bREN\b\.?(?= |$|-)", "RENEWAL"), (r"\bREP(L)? ?(&|AND) ?INC\b", "REPLACEMENT AND INCREASE"),
    (r"\bREN-INC\b", "RENEWAL AND INCREASE"), (r"\bADDTL?\b|\bADDL\b", "ADDITIONAL"), (r"\bAGG\b\.?", "AGGREGATION"), (r"\bPK DIST\b|\bPK\b", "PARK")]
LORAIN = [  # the same for Lorain County
    (r"\bREN'?L\b'?", "RENEWAL"), (r"\bREPL?'?[LTC]*\b(?! ON)", "REPLACEMENT"), (r"\bADD'?L?\b", "ADDITIONAL"), (r"\bSUB\b", "SUBSTITUTE"), (r"\b(\d*\.?\d+) ?M(?=[ /]|$)", r"\1 MILLS"),
    (r"\bRIDGEVLLE\b", "RIDGEVILLE"), (r"\bNO?\.? RIDGEVILLE", "NORTH RIDGEVILLE"), (r"\bSO?\.? AMHERST", "SOUTH AMHERST"), (r"\bSHEF\b", "SHEFFIELD"), (r"\bSHEFFIELD LK\b", "SHEFFIELD LAKE"),
    (r"\bHENRETTA\b", "HENRIETTA"), (r"\bLAGRANGE (TOWNSHIP|TWP)", "LA GRANGE TOWNSHIP"), (r"^DOMONKAS\b", "SHEFFIELD LAKE CITY DOMONKAS"), (r"\bEXEMPT\. VLG SCH\b", "EXEMPTED VILLAGE SCHOOL"), (r"\bELC\b", "ELYRIA CITY"),
    (r"\bLOC(?= \d)", "LORAIN CITY"), (r"\bCOT\b", "COLUMBIA TOWNSHIP"), (r"\bT\.?B\.?(?= |$)", "TUBERCULOSIS"), (r"\bMURRAY RIDGE\b", "DEVELOPMENTAL DISABILITIES (MURRAY RIDGE)"),
    (r"\bGEN\. HEALTH\b", "GENERAL HEALTH DISTRICT"), (r"\bSPRIT OF 76\b", "SPIRIT OF 76 MUSEUM"), (r"\bZONNING\b", "ZONING"), (r"#", " "), (r"\bAMEND(?=/)", "AMENDMENT"), (r"\bCH AMEND", "CHARTER AMEND"), (r"\bREN'(?= )", "RENEWAL"),
    (r"\bOPTION(?= \(| - D\d)", "LOCAL OPTION"), (r"\bSPECIAL ELECTION BY PETITION\b", "LOCAL OPTION BY PETITION"), (r"\bW(\d) P([A-Z])\b(?= -)", r"WARD \1 PRECINCT \2 LOCAL OPTION"), (r"\bCREWSTHRU\b", "LOCAL OPTION CREWSTHRU"),
    (r"^(AMHERST|AVON|ELYRIA|LORAIN|NORTH RIDGEVILLE|SHEFFIELD VILL) (\d[A-H]?) (?=[A-Z])", r"\1 \2 LOCAL OPTION ")]             # 2006: 'AVON 2A HEINENS'
LIQUOR = re.compile(r"LOCAL ?OPTION|LOCAL OPT\b|LOC\.? OPT|LIQUOR OPT|LOCAL LIQUOR|PARTICULAR LOCATION|LIQUOR|\bSUNDAY|SPIRIT(?! OF '?76)|\bBEER\b|\bWINE\b|INTOXICA|"
                    r"\bL\.?O\.?\b|WEEKDAY|CARRY.?OUT|DRIVE.?THR(?!OUGH FOOD)|IRISH PUB|BUFFALO WINGS|MEIJER|WINERY|BREW(?!STER)|TAVERN|\bGRILL|SPEEDWAY|MARATHON|BISTRO|KITCHEN|\bEXPRESS|GENERAL STORE|TRAILYARD")
CODE = r"(AR|BE|CO|CW|DU|FR|GC|GN|GP|GV|HI|HL|JA|JE|MD|MI|NA|NO|OB|PE|PL|PR|RE|SH|UA|WE|WH|WO)"
BUTLER_CODE = r"(FAIR|FFTWP ?|HAM|MIDD|OXFORD|WC|STCLAIR ?|REILY|MON|MONROE|MADISON|TREN|LIB)\d+(WD\d+)?([ -]?\d)?\b"
PRECINCT = re.compile(rf"\bWARD ?\d+,? PRE?C\w*\.? ?[A-Z]\b|^{CODE} \d* ?[A-Z]( [A-Z])*$|(?:^|LOCAL OPTIONS?[ -])\b{BUTLER_CODE}")
STATE = re.compile(r"STATE (ISSUE|BOND)|^STATE\b|CONSTITUTIONAL|LEARN|LRN EARN|MINIMUM WAGE|^SMO?KE? ?(FREE|LESS)|^SMK|REPRODUCTIVE|ADULT.USE")
NOT_A_QUESTION = re.compile(r"^FOR (MEMBER|JUDGE)|MEMBER OF COUNCIL|CENTRAL COMMITTEE|TREASURER OF STATE|FAMILY COURT|SHALL .* BE REMOVED|RECALL (SHALL|ELECTION)|WITHDRAWN|ADVISORY|^SAEI E")


def spell(t: str, county: str = "") -> str:
    for a, b in (LORAIN if county == "Lorain" else []) + SHORT:
        t = re.sub(a, b, t)
    return squash(t)


def pick(table: str, t: str) -> str:
    """the first name in the text; the longest where two start together"""
    hit = [(m.start(), -len(n), n) for n in table.split("|") for m in [re.search(rf"\b{n.upper()}\b", t)] if m]
    return min(hit)[2] if hit else ""


def rules(table: str):
    """'PATTERN=value=...|...' with alternatives in brackets"""
    return [p.split("=") for p in re.split(r"\|(?![^(]*\))", table) if p]


def who(county: str, t: str) -> tuple[str, str, str | None]:
    """government, its type, and the kind of special district; t is the title in capitals with abbreviations spelled out"""
    head = re.split(r" [–-] |\bOVERLAP\b", t)[0]
    if len(t) > 110 and 8 < len(head) < len(t) and who(county, head)[0]:            # a long description may mention other governments
        return who(county, head)
    for pat, name, kind in rules(SPECIAL[county]):
        if re.search(pat, t) and not re.search(r"\b[CL]SD (BOND|TAX)", t):
            return name, "special_district", kind
    if SCHOOL_WORD.search(t) and not re.search(r"LOCAL (GAS|ELEC|GOV)", t):
        for pat, name in rules(SCHOOL[county]):
            if re.search(rf"\b(?:{pat})", t):
                return name, "school_district", None
    if "MERGER" in t:                                                      # 'New Albany/Plain Township': the first one is voting
        a, b = (re.search(rf"\b({x[county].upper()})\b", t) for x in (MUNI, TWP))
        if a and b:
            return (a[1].title(), "municipality", None) if a.start() < b.start() else (b[1].title() + " Township", "township", None)
    m = re.search(rf"\b({TWP[county].upper()}) TOWNSHIP\b", t) or re.search(rf"\bTOWNSHIP OF ({TWP[county].upper()})\b", t)
    if m:
        return m[1].title() + " Township", "township", None
    if COUNTY_WORD.search(t):
        return f"{county} County", "county", None
    n = pick(MUNI[county], t)
    if n:
        return n, "municipality", None
    n = pick(TWP[county], t)
    if n:
        return f"{n} Township", "township", None
    for pat, name in rules(SCHOOL[county]):
        if re.search(rf"\b(?:{pat})", t):
            return name, "school_district", None
    return "", "", None
# ---------------------------------------------------------------- 4. which counts cover the whole government
# Cities, villages and school districts with land in another county (Census place-by-county list 2020 and school district list
# 2023, addresses in the docstring), plus joint districts. A report that shows one county's votes is partial for these.
CROSSING = dict(
    Franklin="Canal Winchester|Columbus|Dublin|Harrisburg|Lithopolis|Lockbourne|New Albany|Pickerington|Reynoldsburg|Westerville|Plain City|Ashville|"
             "South-Western City|Westerville City|Olentangy Local|Pickerington Local|Canal Winchester Local|New Albany-Plain Local|Reynoldsburg City|"
             "Dublin City|Licking Heights Local|Jonathan Alder Local|Madison-Plains Local|Teays Valley Local|Johnstown-Monroe Local|Southwest Licking Local|"
             "Southwest Public Libraries|Westerville Public Library|Central Ohio Transit Authority|New Albany-Plain Local Joint Park District|"
             "Canal Winchester Joint Recreation District|Columbus State Community College|Washington Township",
    Stark="Alliance|Magnolia|Minerva|Alliance City|Brown Local|Fairless Local|Lake Local|Minerva Local|Northwest Local|"
          "Sandy Valley Local|Tuslaw Local|Tuscarawas Valley Local|Southeast Local|Sandy Creek Joint Fire District|Quad Ambulance District|"
          "Tri-Division Ambulance District|Mohawk Valley Joint Fire District|Rodman Public Library|Canal Fulton Public Library|"
          "Stark County District Library|Stark County School Financing District",
    Butler="College Corner|Middletown|Monroe|Sharonville|Monroe Local|Middletown City|Princeton City|Edgewood City|Talawanda City|"
           "Northwest Local|Southwest Local|Preble Shawnee Local|Mason City|College Corner Local|Valley View Local|Eaton Community|MidPointe Library System|"
           "Lane Public Library",
    Clermont="Loveland|Milford|Loveland City|Milford Exempted Village|Western Brown Local|Bethel-Tate Local|Clermont Northeastern Local|Goshen Local|"
             "Williamsburg Local|Blanchester Local|Little Miami Local|Forest Hills Local",
    Lake="Mentor Exempted Village|Chardon Local|Kirtland Local|Madison Local|Riverside Local|Kirtland Public Library|Madison Public Library|"
         "Mentor Public Library|Lake County School Financing District",
    Lorain="Vermilion|Vermilion Local|Firelands Local|Wellington Exempted Village|Black River Local|Buckeye Local|Mapleton Local|New London Local|Olmsted Falls City|"
           "Strongsville City|Herrick Memorial Library|Ritter Public Library|New London Public Library|Erie County General Health District",
    Delaware="Buckeye Valley Local|Delaware County District Library|Delaware-Morrow Mental Health and Recovery Services Board")
LED_ELSEWHERE = re.compile(  # certified by another county, so even Franklin's or Stark's combined reports show only their own part
    r"^(Pickerington|Lithopolis|Plain City|Ashville|Pickerington Local|Olentangy Local|Licking Heights Local|Jonathan Alder Local|Madison-Plains Local|"
    r"Teays Valley Local|Johnstown-Monroe Local|Southwest Licking Local|Plain City Public Library|Mt Sterling Public Library|Pickerington Public Library|"
    r"Delaware County District Library|Tuscarawas Valley Local|Southeast Local|Brown Local)$|JVSD$")


def whole(county: str, scope: str, name: str) -> bool:
    if county in ("Franklin", "Stark") and LED_ELSEWHERE.search(name) and not (county == "Stark" and scope == "whole"):
        return False
    return scope == "whole" or not (name.endswith("JVSD") or name in CROSSING[county].split("|"))


# ---------------------------------------------------------------- 5. what is asked
TAX = re.compile(r"\bTAX\b|\bLEVY\b|\bMILLS?\b|MILLAGE|CURRENT (OPERATING )?EXPENSE|RENEWAL|REPLACEMENT|ADDITIONAL|OPERATING")
SERVICE = re.compile(r"\b(FIRE|POLICE|ROADS?|STREETS?|EMS|AMBULANCE|CEMET\w+|PARKS?|SCHOOLS?|LIBRARY|RECREATION\w*|DD|9-?1-?1|SENIOR|SERVICES|SAFETY|EXPENSES|FUND|LIFE SQUAD|DISTRICT|MUSEUM)\b")


def mechanism(t: str, label: str) -> str:
    """t: title (and the certified list's heading) in capitals with abbreviations spelled out; label: the wording of the yes choice"""
    s, charter = f"{t} {label.upper()}", "CHARTER" in t
    if re.search(r"AGGREG|\bAGGR|\bJEDZ|\bJEDD|JOINT ECONOMIC|ECONOMIC DEVELOPMENT DIST|OPT.?OUT|GAS PROGRAM", t):
        return "other"
    if re.search(r"REDUC|DECREAS|REPEAL", t) and not re.search(r"RENEW|REPLAC|TAX CREDIT|ADDITIONAL|CHARTER|COUNCIL", t):
        return "other"                                                     # a vote to lower a tax, as in the other states' files
    if charter and re.search("APPROVAL OF INC", t):                       # whether council may raise the tax without a vote
        return "governance"
    if re.search(r"\bBONDS?\b", s) and ("BOND" in label.upper() or not re.search(r"INCOME TAX(?!.*BOND ISSUE).*\bBOND", t)):
        return "bond"
    if re.search(r"INCOME[ /]?(TAX|PROPERT)|INC(OME|\.)? TAX|\bINC TX\b|INCOME-TAX|\bEARNED INCOME|TAX CREDIT|RECIPROCITY|TAXING OF AN S[ -]CORP", s) or (re.search("FOR THE TAX *$", s) and not re.search(r"\d ?MILLS?\b", t)):
        return "income_tax"
    if re.search(r"EXCISE|LODGING", s):
        return "other_tax"
    if re.search(r"SALES( AND | ?& ?|/)USE|SALES TAX|FOR THE SALES|\bSARTA\b|STARK AREA REGIONAL TRANSIT", s):                # SARTA lives on a sales tax
        return "sales_tax"
    if re.search(r"TAX LEVY|\bLEVY\b|\d ?MILLS?\b", t) or (charter and re.search(r"CHARTER AMENDMENT \d* ?\(RENEWAL\)", t)):
        return "property_tax"                                              # Lake County cities levy some taxes through their charters
    if re.search(r"ZONING|REZON|LAND USE|DENSITY|\bPLANNED DISTRICT", t) and not charter:
        return "land_use"
    if charter or re.search(r"HOME ?RULE", s) or re.search(r"\bINCORPORAT|COUNCIL|ANNEX|\bMERGE|DETACH|TERRITORY|FORM OF GOV|PLAN OF GOV|EXECUTIVE PLAN|\bTERMS?\b|BYLAW|DISSOL|SURRENDER|^\w+ CITY \d{1,2}\.\d\d$", t):
        return "governance"
    if re.search(r"ORDINANCE|REFERENDUM|RESOLUTION|INITIATIVE|PETITION|\bESTABLISH", t):
        return "other"
    if re.search(r"LEVY|TAX", s) or TAX.search(t) or SERVICE.search(t):
        return "property_tax"
    return "property_tax" if re.match(r"\W*FOR\b", label.upper()) else "other"


def purpose(t: str, mech: str, gov_type: str, name: str, kind: str | None) -> str:
    if mech in ("alcohol", "governance"):
        return "other" if mech == "alcohol" else "general"
    if gov_type == "school_district" or kind == "community_college":
        return "schools"
    if kind in ("fire", "library", "park", "transit"):
        return dict(fire="public_safety", transit="roads").get(kind, "parks_culture")
    if "Health" in name:
        return "health"
    s = re.sub(rf"\b({name.upper()})\b", " ", t)                                    # 'Grove City', 'Minerva Park' are names, not purposes
    s = re.sub(r"(PUBLIC )?SAFETY( SERVICES| FORCES| AND HEALTH)?", " police ", s)
    s = re.sub(r"GENERAL OPERATIONS? OF THE (?=POLICE|FIRE)", "", s)
    if mech == "land_use" or re.search(r"AGGREG|\bAGGR|\bJEDZ|\bJEDD|JOINT ECONOMIC|\bGAS\b|ELECTRICITY|ANIMAL|SMOK|PROPERTY MAINTENANCE|REGIONAL PLANNING|DESSERT|CELL TOWER|CLEAN ENERGY|STORAGE FACIL", s):
        return "other"
    if re.search(r"CHILDREN|CHILD |\bCH SRV|\bCCDD|\bDD\b|DEVELOPMENTAL|ADAMH|MENTAL|ALCOHOL|SENIOR|ELDERLY|DISABILIT|MR/?DD|COUNTY HOME", s):
        return "health"
    if re.search(r"GENERAL (MUNICIPAL|FUND|OPERAT)|(TOWNSHIP|TOWN|VILLAGE|CITY) HALL", s):
        return "general"
    if "CEMET" in s:
        return "other"
    if mech == "bond" and name == "Columbus":                                       # one bond question per city department
        for pat, p in (("police", "public_safety"), ("UTILIT", "water_sewer"), ("PUBLIC SERVICE", "roads"), ("NEIGHBORHOOD", "other")):
            if pat in s:
                return p
    if re.search(r"\bEMS\b|LIFE SQUAD|AMBULANCE|FIRE|POLICE|\bPD\b|CRIM(E|INAL)|DRUG TASK|9-?1-?1", s) and not re.search(r"ROAD|STREET|PARK|LIBRARY", s):
        return "public_safety"
    if re.search(r"\bZOO|COSI|MUSEUM|METRO ?PARK|LIBRAR|CIVIC CENTER|SWIM|\bREC\b|\bPARKS?\b", s):
        return "parks_culture"
    p = purpose_from_text(s.lower().replace("street lighting", "street lights"))
    if p == "unknown" and (mech == "governance" or re.search(r"CURRENT|\bCURR?\b\.? (EXP|OP)|OPERATING|GENERAL|EXPENSE", s)):
        return "general"
    return p


def amount(t: str, mech: str):
    """the rate or principal where the title states exactly one (or a stated total); never worked out from anything else"""
    if mech == "bond":
        v = {float(x.replace(",", "")) for x in re.findall(r"\$\s?([\d,]{6,}(?:\.\d\d)?)", t)}
        return (v.pop(), "principal") if len(v) == 1 else (np.nan, "unknown")
    if mech == "property_tax":
        m = re.search(r"TOTAL\w*(?: OF)? (\d*\.?\d+) MILL", t)
        v = {float(m[1])} if m else {float(x) for x in re.findall(r"(?<![\d.])(\d*\.?\d+)[- ]?MILLS?\b", t)}
        return (v.pop(), "rate_mills") if len(v) == 1 else (np.nan, "unknown")
    if mech == "income_tax":
        part = r"(?:(\d+)[ -])?(\d+)/(\d+) ?(?:OF (?:1|ONE|A) ?)?(?:%|PER ?CENT)"                   # '1/2 of 1%', '1 1/2%'
        v = {round(int(a or 0) + int(b) / int(c), 4) for a, b, c in re.findall(part, t)}
        v |= {float(x) for x in re.findall(r"(?<![\d./])(\d*\.?\d+) ?(?:%|PER ?CENT)", re.sub(part, " ", t))}
        return (v.pop(), "rate_percent") if len(v) == 1 else (np.nan, "unknown")
    return np.nan, "unknown"


def renewal(t: str, mech: str) -> str:
    if mech not in ("property_tax", "bond", "income_tax", "sales_tax"):
        return "unknown"
    if mech == "bond":                                                     # 'renovating existing buildings', 'to extend the pool' are no renewals
        return "renewal" if "RENEW" in t else "new"
    if re.search(r"RENEW|REPLACE|SUBSTITUTE|EXTEND|\(EXISTING|EXISTING (TAX|LEVY|LEVIES|INCOME|SALES)|CONTINU\w+ OF|\bS[- ]CORP", t):
        return "renewal"
    if re.search(r"ADDITIONAL|\bNEW\b(?! (ALB|MIAMI|RICH))|INCREASE", t):
        return "new"
    return "unknown"


# ---------------------------------------------------------------- 6. put it together
FACTS = {  # subjects the reports leave out: (county, date, issue number) -> wording, with where it comes from
    ("Franklin", "2006-02-07", "7"): "New Albany-Plain Local School District Emergency Operating Renewal 20.7 mills",     # the only Franklin question that day in the school boards association's list; both passed
    ("Franklin", "2007-11-06", "14"): "Franklin County Senior Options Tax Levy Replacement and Increase",                 # contents sheet of the same workbook
    ("Franklin", "2009-05-05", "1"): "Metro Parks Tax Levy 0.75 mill",                                                    # wosu.org/news/2009-05-06/franklin-county-voters-approve-metro-parks-levy
    ("Butler", "2010-02-02", "1"): "Madison Local School District Operating Tax Levy 6.6 mills",                          # the association's list has the same 703-488
    ("Butler", "2007-11-06", "1"): "Butler County Tax Levy (countywide; the report prints no subject)",
    ("Stark", "2018-08-07", "1"): "Stark County School Financing District Tax Levy",                                      # named in the overlap report
    ("Butler", "2012-11-06", "3"): "Fairfield City Income Tax Reapportionment"}                                           # the state's report of that day, same counts
SUBJECTS = {  # likewise, for titles that name no subject: added in square brackets, from the state's report of the day (same counts)
    ("Lorain", "2005-11-08"): dict.fromkeys(("16", "17", "18", "19", "29", "30", "55"), "charter amendment") | {"33": "repeal of a council resolution, by petition"},
    ("Lorain", "2006-11-07"): {"23": "rezoning"}, ("Butler", "2007-11-06"): {"20": "charter amendment", "21": "charter amendment"},
    ("Butler", "2010-11-02"): {"22": "charter amendment", "23": "charter amendment"}}
UNTITLED = {("Stark", "2019-11-05", 392, 311): "Issue 27 - Village of Minerva Parks Tax Levy",                            # Stark's own part, 236-181, is issue 27
            ("Lorain", "2006-05-02", 3263, 3329): "1 Amherst Exempted School Tax Levy (Add.)",                               # candidates stand before the number
            ("Lorain", "2001-11-06", 86, 92): "#9 LORAIN CITY 2-A/LOCAL OPTION SUNDAY SALES/KENNEDY'S BROADWAY BILLIARDS",      # no votes are printed for #8
            ("Franklin", "2011-11-08", 11674, 13004): "#15 Dublin CSD Bond and Levy", ("Franklin", "2011-11-08", 31, 71): "Mt Sterling Public Library Tax Levy", ("Franklin", "2011-11-08", 0, 6): "Teays Valley LSD Income Tax"}      # letters lost
DELAWARE = dict(  # page -> government, type, kind, subject in the page's heading (vote.delawarecountyohio.gov/data/<page>/)
    ashley="Ashley|municipality", delaware="Delaware|municipality", galena="Galena|municipality", ostrander="Ostrander|municipality",
    powell="Powell|municipality", shawneehills="Shawnee Hills|municipality", sunbury="Sunbury|municipality",
    bvlsd="Buckeye Valley Local|school_district", bwlsd="Big Walnut Local|school_district", dcsd="Delaware City|school_district",
    olsd="Olentangy Local|school_district", dacc="Delaware JVSD|school_district", delco="Delaware County|county", delco911="Delaware County|county||9-1-1 Services",
    delcoboarddd="Delaware County|county||Board of Developmental Disabilities", delcoseniors="Delaware County|county||Senior Citizen Services", bstg="BST&G Joint Fire District|special_district|fire",
    **{"porter-kingston": "Porter-Kingston Fire District|special_district|fire"}, tritownship="Tri-Township Joint Fire District|special_district|fire",
    community="Community Library|special_district|library", delcolib="Delaware County District Library|special_district|library",
    wornstaff="Wornstaff Memorial Library|special_district|library", preservation="Preservation Parks of Delaware County|special_district|park",
    **{f"{t}twp": f"{t.title()} Township|township" for t in "berkshire berlin brown concord delaware genoa harlem kingston liberty marlboro orange "
       "oxford porter radnor scioto thompson trenton troy".split()},
    delcogh="Delaware General Health District|special_district|other", delcomh="Delaware-Morrow Mental Health and Recovery Services Board|special_district|other")


def election_day(year: int, month: int) -> str:
    """Ohio votes on the first Tuesday after the first Monday; presidential primaries moved to the days listed"""
    moved = {(1992, 6): 2, (1996, 3): 19, (2000, 3): 7, (2004, 3): 2, (2008, 3): 4, (2012, 3): 6, (2016, 3): 15, (2020, 3): 17, (2024, 3): 19}
    first = pd.Timestamp(year, month, 1)
    return f"{year}-{month:02d}-{moved.get((year, month), (7 - first.weekday()) % 7 + 2):02d}"


def delaware() -> pd.DataFrame:
    """The county's issue history: one page per government, with the board's own Passed or Failed"""
    out = []
    for slug, g in DELAWARE.items():
        name, gov_type, kind, subject = (g.split("|") + ["", ""])[:4]
        for q in read.delaware(str(RAW / "oh_delaware" / f"{slug}.html")):
            m, y = re.match(r"([A-Z][a-z]{2})\w*\.? (\d{4})", q["when"]).groups()
            title = q["title"].replace("Taxy", "Tax").replace("Propoesed", "Proposed") + (f" - {subject}" if subject else "")
            area = re.search(r"Liquor Option.*?(NorthGate Centre|Unincorporated Area)", title)          # not the whole place
            out.append(dict(county="Delaware", date=election_day(int(y), "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split().index(m) + 1), scope="page",
                            file=f"{slug}.html", title=title, yes=q["yes"], no=q["no"], result=q["result"],
                            gov_name=f"{name} {area[1]} (liquor option area)" if area else name,
                            gov_type="special_district" if area else gov_type, district_kind="other" if area else kind or None))
    return pd.DataFrame(out)


def precinct(t: str, county: str, num: str) -> str:
    """a liquor option belongs to a precinct: name it after the place and precinct in the title"""
    t = re.sub(r"\bWARD ?(\d+),? ?(?:-|PRE?C\w*\.?) ?([A-Z])\b", r"\1\2", t)
    m = re.search(rf"\b({MUNI[county].upper()}|{TWP[county].upper()})(?: CITY| VILLAGE| TOWNSHIP)?[ ,\-]*(?:WARD |PRECINCT )*(\d{{0,2}} ?[\-–]? ?[A-Z]{{1,2}}\d?|\d{{1,3}}(?:[ \-]\d)?)\b(?! ?(?:MILL|A\.?M|P\.?M))", t)
    if m:
        return squash(f"{m[1].title()} {re.sub(r'[ –-]+', '', m[2])}") + " (precinct)"
    m = PRECINCT.search(t)
    return f"{re.sub('LOCAL OPTIONS?[ -]', '', m[0]).title() if m else 'Precinct of issue ' + (num or '?')} ({county} County precinct)"


def has(s: pd.Series, pattern) -> pd.Series:
    return s.map(lambda x: re.search(pattern, x) is not None)


def questions() -> pd.DataFrame:
    """every local question, named and classified, before duplicates between reports are removed"""
    d = pd.concat([extract(), pd.read_csv(HERE / "oh_counties_scans.csv", dtype=dict(date=str)).assign(reader="scan", ylab="", note="")], ignore_index=True)
    d["title"] = d["title"].fillna("").map(tidy)
    noisy = (d["county"] == "Lorain") & (d["date"] == "2014-05-06")                                     # a scan whose text has noise before some titles
    d.loc[noisy, "title"] = d.loc[noisy, "title"].str.replace(r"^.*? (?=\d{1,2} [A-Z][\w. ]*[/-])", "", regex=True)
    d["title"] = [UNTITLED.get((c, w, y, n), t) for c, w, y, n, t in zip(d["county"], d["date"], d["yes"], d["no"], d["title"])]
    d["num"] = d["title"].map(number)
    words = descriptions()
    d["more"] = [words.get((c, w, n), "") for c, w, n in zip(d["county"], d["date"], d["num"])]
    garbled = (d["county"] == "Franklin") & (d["date"] == "2011-11-08") & (d["more"] != "")            # that report's text lost letters
    d.loc[garbled, "title"] = "#" + d["num"] + " " + d["more"]
    d.loc[garbled, "more"] = ""
    d["title"] = [FACTS[k] if (k := (c, w, n)) in FACTS and len(bare(t)) < 20 else t for c, w, n, t in zip(d["county"], d["date"], d["num"], d["title"])]
    d["title"] = [f"{t} [{x}]" if (x := SUBJECTS.get((c, w), {}).get(n)) and "[" not in t else t for c, w, n, t in zip(d["county"], d["date"], d["num"], d["title"])]
    d["t"] = [spell(bare(t), c) for c, t in zip(d["county"], d["title"])]
    d["full"] = [squash(f"{a} {spell(b.upper(), c)}") for c, a, b in zip(d["county"], d["t"], d["more"])]
    d["alcohol"] = (has(d["t"], LIQUOR) | has(d["num"], "[a-d]$") | has(d["t"], PRECINCT) | has(d["more"], "(?i)local option(?!s list)")) & ~has(d["ylab"], "(?i)levy|bond|income")
    state = has(d["t"], STATE) | ((d["t"] == "") & d["num"].isin(["1", "2", "3"]) & ~d["alcohol"])
    skip = (state & ~d["alcohol"]) | has(d["t"], NOT_A_QUESTION) | has(d["more"], "(?i)withdrawn|allowed to continue")
    d = d[~skip].copy()
    g = [(precinct(f, c, n), "special_district", "other") if a else who(c, t) for a, c, t, f, n in zip(d["alcohol"], d["county"], d["t"], d["full"], d["num"])]
    d["gov_name"], d["gov_type"], d["district_kind"] = zip(*g)
    d["result"] = ""
    d["whole"] = [a or whole(c, s, n) for a, c, s, n in zip(d["alcohol"], d["county"], d["scope"], d["gov_name"])]
    e = delaware().assign(reader="page", note="", ylab="", num="", more="")
    e["alcohol"] = e["gov_name"].str.contains("liquor option area")
    e["t"] = e["full"] = e["title"].str.upper().map(spell)
    e["whole"] = [whole("Delaware", s, n) for s, n in zip(e["scope"], e["gov_name"])]
    d = pd.concat([d, e], ignore_index=True)
    d["mechanism"] = ["alcohol" if a else "cannabis" if re.search("MARI[JH]UANA|CANNABIS", f) else mechanism(squash(t + " " + spell(m.split("|")[0].upper())), y or "") for a, f, t, m, y in zip(d["alcohol"], d["full"], d["t"], d["more"], d["ylab"])]
    return d


TELLING = ["cannabis", "alcohol", "bond", "income_tax", "sales_tax", "other_tax", "land_use", "property_tax", "governance", "other"]


def load() -> pd.DataFrame:
    d = questions()
    d["total"] = d["yes"] + d["no"]
    # one row per question: whole counts before partial ones, later (amended) files before earlier ones, summaries before precinct detail
    # (Lake County numbers the questions of each page anew, so there the counts are needed as well)
    d["key"] = [f"{c}|{w}|{g}|{n}" if n and c not in ("Delaware", "Lake") else f"{c}|{w}|{g}|{y}|{x}" for c, w, n, g, y, x in
                zip(d["county"], d["date"], d["num"], d["gov_name"], d["yes"], d["no"])]
    fullest = d.assign(size=d["full"].str.len()).sort_values(["size", "title"]).drop_duplicates("key", keep="last").set_index("key")
    for c in ("title", "more", "t", "full"):                                                    # one report may print more of the question than the other
        d[c] = d["key"].map(fullest[c])
    d["mechanism"] = d.groupby("key")["mechanism"].transform(lambda s: min(s, key=TELLING.index))   # one may say 'for the tax levy' or 'for the bonds'
    d["late"] = d["file"].str.contains("amended|corrected", case=False)
    d = d.sort_values(["whole", "late", "total", "file"], ascending=[False, False, False, True]).drop_duplicates("key")
    d = d.drop_duplicates(["date", "gov_name", "gov_type", "yes", "no", "t"])                   # the same question in two counties' or two parts' reports
    a = [amount(f, m) for f, m in zip(d["full"], d["mechanism"])]
    part = ~d["whole"]
    kind = pd.Series([renewal(f, m) for f, m in zip(d["full"], d["mechanism"])], d.index)
    # Franklin's reports up to 2005 mark renewals and replacements and leave a new tax unmarked (see the docstring)
    old = (d["county"] == "Franklin") & (d["date"] < "2006") & d["mechanism"].isin(["property_tax", "income_tax", "sales_tax"]) & ~has(d["t"], "INCOME TAX ORD")
    marked = d.loc[old & (kind == "renewal"), "date"].unique()
    kind = kind.mask(old & d["date"].isin(marked) & (kind == "unknown"), "new")
    ref = ("oh_" + d["county"].str.lower() + "/" + d["file"] + np.where(d["num"] != "", " #" + d["num"], "") +
           np.where(part, [f"; partial: only {c} County's votes ({y:.0f}-{n:.0f})" for c, y, n in zip(d["county"], d["yes"], d["no"])], ""))
    yes, no = d["yes"].astype(float).mask(part), d["no"].astype(float).mask(part)
    official = d["result"].map(dict(Passed=True, Failed=False))
    return pd.DataFrame(dict(
        source="oh_counties", source_ref=ref, state="OH", date=d["date"], gov_name=d["gov_name"], gov_type=d["gov_type"], district_kind=d["district_kind"],
        county=d["county"], title=[squash(re.sub(r"^[IC]\d+ ", "", t) + (" - " + m if m else "")) for t, m in zip(d["title"], d["more"])],
        mechanism=d["mechanism"], purpose=[purpose(*x) for x in zip(d["full"], d["mechanism"], d["gov_type"], d["gov_name"], d["district_kind"])],
        new_or_renewal=kind, amount=[x[0] for x in a], amount_kind=[x[1] for x in a],
        yes=yes, no=no, threshold=50.0, passed=official.where(official.notna(), computed_result(yes, no, 50.0)),
        passed_basis=np.where(official.notna(), "official", "computed")))


def fetch() -> None:
    """Download every report that is not on disk. Clermont's site challenges programs, so its reports must be saved by hand."""
    files = pd.read_csv(HERE / "oh_counties_files.csv", dtype=str)
    jobs = list(files[["county", "file", "url"]].itertuples(index=False, name=None))
    jobs += [("Delaware", f"{slug}.html", f"https://vote.delawarecountyohio.gov/data/{slug}/") for slug in DELAWARE]
    for county, file, url in jobs:
        out = RAW / f"oh_{county.lower()}" / file
        if out.exists():
            continue
        if county == "Clermont":
            print(f"save by hand: {url} -> {out}")
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        part = out.with_name(out.name + ".part")
        subprocess.run(["curl", "-fsSL", "-m", "300", "-A", CLIENT, "-o", str(part), url], check=True)
        part.rename(out)
        time.sleep(4 if county == "Lake" else 1)          # Lake's robots file asks for three seconds


if __name__ == "__main__":
    save("oh_counties", load(), public=True)
