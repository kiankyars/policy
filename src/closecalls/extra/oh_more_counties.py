"""Ohio: local questions in the official results of 38 more county boards of elections, 1988 to 2026.

The study has twelve Ohio counties (votes/oh_counties.py). These are others, from three kinds of places:
  The counties' own sites, read page by page
    Wayne     2008-2026  https://www.waynecountyoh.gov          Wood     1994-2026  https://boe.woodcountyohio.gov
    Ottawa    1988-2026  https://boe.ottawa.oh.gov              Williams 2004-2026  https://www.williamscountyoh.gov
    Henry     2013-2026  https://www.henrycountyohio.gov        Hancock  2019-2026  https://hancockcountyohioelections.gov
    Wood's reports before 2007 stand on its page of older results (Archive.aspx?AMID=36). Henry's elections of 2013 to 2017 and of
    November 2019 are posted by precinct only: they were added up over all precincts that voted on a question (henry/precinct/).
  The open results site of the vendor Enhanced Voting, November 2024 to November 2026: Cuyahoga, Summit, Montgomery, Greene, Hocking and Pickaway
    https://app.enhancedvoting.com/results/public/<county>-county-oh
  The public web archive Common Crawl, which kept result files that the counties posted on a site of the state (www.boe.ohio.gov, closed to programs):
    single elections of the other counties, each as the county posted it
    https://commoncrawl.org/terms-of-use
A few reports are not headed official, because no other was found. Their source_ref says so. Counts of election night: Montgomery May 2025,
Gallia November 2019, Wayne November 2009, Henry May and November 2013 and 2014, May 2015, November 2016 and May 2017. Montgomery's page of
November 2025 was last changed two weeks after the election and has the late ballots. Ottawa's page of November 2008 is dated the day after the vote.
oh_more_counties_files.csv lists every report with its address, election day and, for the archive, the place of the file in it. What was typed from
archive copies or corrected in them is not shared: it stands in oh_web_archive_typed.csv and oh_web_archive_fixes.csv (data/interim/extra).

Law: more than half of the votes on the question, for every kind of question here and the whole period; a tie fails. The laws are those of
votes/oh_counties.py, all at https://codes.ohio.gov:
  taxes outside the ten-mill limit   Ohio Constitution XII.2; Ohio Revised Code (ORC) 5705.191, 5705.21, 5705.26; decreases 5705.261
  bonds                              ORC 133.18(H)
  income taxes                       schools ORC 5748.03(C); cities and villages 718.04
  sales taxes, resort area taxes     ORC 5739.021, 306.70 (transit); 5739.101
  alcohol                            ORC 4301.36, 4301.361, 4301.364, by precinct
  zoning, ordinances, charters       ORC 303.12 and 519.12; 731.28 and 731.29; Ohio Constitution XVIII.8 and 9
  electricity and gas buying groups  ORC 4928.20
  moving land to another school      ORC 3311.242
Test: Wayne County's ballots of 2012 to 2015 print 'A majority affirmative vote is necessary for passage' above 113 questions: levies, bonds,
income taxes, zoning, charters, electricity groups and alcohol. They name no other share.

Choices
  - A report shows one county's votes. A city or a school district with voters across the county line is left out by the shared check
    (common.save_extra) unless the counties seen hold 99.5% of its residents. add_up() adds the parts where several counties print the same
    question, also with the parts that the study's own twelve counties hold and could not use. A row is left out as well where the few voters
    not seen could turn the result. Fire, library and park districts that cross a county line are marked by hand (column crosses of
    oh_more_counties_names.csv) and left out, unless a certificate gives the whole vote.
  - The county with most voters certifies the whole vote of such a district. Wayne posts these certificates, Wood and Licking print them in
    their reports: such rows cover the whole government, and their note has the part of every county.
  - Reports that are pictures, or that no program reads safely, were read by eye into oh_more_counties_typed.csv, with the percentage or the
    total printed beside each question where there is one.
  - Most reports name a question in a few words ('EASD 1.5 Mill Rnl PI'). oh_more_counties_names.csv says which government is meant where
    the name alone does not. Where a town, a township and a school district share a name, the number of votes and the precincts decided;
    corrections of single questions stand in oh_more_counties_fixes.csv, each with its reason.
  - Levies for a township's police, fire or road district, which leave out its villages, are put to the township, as in the study.
    Levies for one island of Put-in-Bay Township are put to a district named after the island, which is not linked.
  - A replacement or substitute levy counts as a renewal, a question that keeps the income tax on S corporations as well. A vote that lowers or
    ends a tax, or only moves its money, is "other". An alcohol question belongs to its precinct.
  - The two primaries of spring 2020 were one, closed in April: its day is 17 March.
Known limits: docs/data/extra_oh_more_counties.md.
"""
from __future__ import annotations

import re
import subprocess
import sys
import time
import zlib
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from ..geo import ROOT, link, load_govs, school_key
from ..schema import computed_result
from ..votes import oh_counties as oh
from . import oh_more_counties_readers as read
from . import web
from .common import NEARLY_ALL, PRIVATE, county_shares, save_extra, share_covered

HERE = Path(__file__).parent
RAW = web.DIR / "oh_more_counties"
QUESTIONS = RAW / "questions.csv"                        # every question as read from the files (a cache; delete to redo)
ARCHIVE = "data.commoncrawl.org"

# ---------------------------------------------------------------- 1. fetch and read the reports


def table(name: str) -> pd.DataFrame:
    read = lambda f: pd.read_csv(f, dtype=str, keep_default_na=False)
    d, more = read(HERE / f"oh_more_counties_{name}.csv"), PRIVATE / f"oh_web_archive_{name}.csv"      # typed from copies in the web archive: not shared
    return pd.concat([d, read(more)], ignore_index=True) if more.exists() else d


def archived(x, out: Path) -> None:
    """One file out of the public web archive Common Crawl: only the slice of the archive that holds it, one every ten seconds, and a stop at
    the first refusal. web.get cannot be used, as the archive has no robots file and answers a request for it with a refusal."""
    time.sleep(10)
    url, part = f"https://{ARCHIVE}/{x.warc}", out.with_name("part.gz")
    r = subprocess.run(["curl", "-sS", "--max-time", "90", "-A", web.AGENT, "-r", f"{x.first}-{x.last}", "-o", str(part), "-w", "%{http_code}", url], capture_output=True, text=True)
    web._log(ARCHIVE, f"{url} bytes {x.first}-{x.last}", int(r.stdout))
    if r.stdout != "206":
        raise web.Refused(f"{r.stdout} from {url}: rest for ten minutes or more, then go on")
    out.write_bytes(zlib.decompress(part.read_bytes(), 31).split(b"\r\n\r\n", 2)[2])         # after the lines about the archive and the answer
    part.unlink()


def fetch() -> None:
    for x in table("files").itertuples():
        out = RAW / x.file
        if not out.exists():
            out.parent.mkdir(parents=True, exist_ok=True)
            archived(x, out) if x.warc else web.get(x.url, out)
            if out.suffix.lower() == ".pdf" and x.scope != "typed":
                read.scan(out)


def extract() -> pd.DataFrame:
    """One row per yes/no question per file, as printed; n is its place in the file."""
    if QUESTIONS.exists():
        return pd.read_csv(QUESTIONS, dtype=dict(date=str, title=str), keep_default_na=False, na_values=dict(pct="", tv=""))
    out = []
    files = table("files")
    for x in files[files["scope"].ne("typed")].itertuples():
        out += [dict(county=x.county, date=x.date, file=x.file, scope=x.scope, n=i, **q) for i, q in enumerate(read.questions(RAW / x.file), 1)]
    d = pd.DataFrame(out)
    d.to_csv(QUESTIONS, index=False)
    return d.fillna({c: "" for c in ("title", "ylab", "nlab")})


# ---------------------------------------------------------------- 2. whose question it is
SPELLED = [  # abbreviations of these counties, spelled out before the study's own list (oh_counties.SHORT)
    (r"(?<![$\d.,])(\d*\.?\d+) ?[- ]?M(?=[ /,;)\-]|$)", r"\1 MILLS"), (r"\bH(EI)?G?TS\b\.?", "HEIGHTS"), (r"\b(VLG|VILL?|VIL)\b\.?", "VILLAGE"), (r"\bMT\b\.? ?(?=[A-Z])", "MOUNT "), (r"\bSAINT\b|\bST\. ?(?=[A-Z])", "ST "),
    (r"\bJ(OI)?NT\b|\bJT\b\.?", "JOINT"), (r"\bJFD\b", "JOINT FIRE DISTRICT"), (r"\bFD\b", "FIRE DISTRICT"), (r"\bAMB\b\.?|\bAMBULACNE\b", "AMBULANCE"), (r"\bDISTR?\b\.?", "DISTRICT"), (r"\bCNTY\b", "COUNTY"), (r"\bCTY\b", "CITY"),
    (r"\bREPLA?C?E?ME?N?T\b\.?|\bREPLACE\b|\bREPLC?\b\.?|\bREP\b\.?(?= ?(\d|\+|&|/|-|TAX|$))", "REPLACEMENT"), (r"\bREN(EWE?L?|WA?L|L)?\b\.?", "RENEWAL"), (r"\bSUB(ST(ITITE)?)?\b\.?", "SUBSTITUTE"), (r"(?<=\d) ?MILS?\b", " MILLS"), (r"(?<=INCOME TAX )INC\b\.?|(?<=\()INC(?=,)", "INCREASE"), (r"\bADD(I?TN|I?TIO|I?TION)A?L?\b\.?|\bADD\b(?! TO\b)\.?", "ADDITIONAL"), (r"\bINCR\b\.?|\+ ?INC\b", " AND INCREASE"),
    (r"\bEMERG?\b\.?(?! RES)", "EMERGENCY"), (r"\bEXPN?S?\b\.?|\bEXPNS\b", "EXPENSES"), (r"\bCUR(R(ENT)?)?\b\.?(?= ?(EXP|OP|\d|$))", "CURRENT"), (r"\bRDS?\b\.?", "ROADS"), (r"\bCEM\b\.?", "CEMETERIES"), (r"\bIMPROV?\b\.?|\bIMPRV\b", "IMPROVEMENTS"),
    (r"\bPERM\b\.?", "PERMANENT"), (r"\bSCH\b\.?", "SCHOOL"), (r"\bREC\b", "RECREATION"), (r"\bEDUC\b\.?", "EDUCATION"), (r"\bINCREMENTAL\b", "ADDITIONAL")]
OWN = dict(
    Wood=[(r"\bBGD?\b", "BOWLING GREEN"), (r"\bN\.? ?B(ALTIMORE)?\b|\bNORTH BALITMORE\b", "NORTH BALTIMORE"), (r"\bNBSD\b", "NORTH BALTIMORE SD"), (r"\bEASD\b", "EASTWOOD SD"), (r"\bELSD\b", "ELMWOOD SD"), (r"\bLKSD\b", "LAKOTA LOCAL SD"),
          (r"\bMOSD\b", "MCCOMB SD"), (r"\bNOSD\b", "NORTHWOOD SD"), (r"\bOTSD\b", "OTSEGO SD"), (r"\bROSD\b", "ROSSFORD SD"), (r"\bGR(?= TWP| TOWNSHIP)", "GRAND RAPIDS"), (r"\bPR(?= CHARTER)", "PERRYSBURG CITY"), (r"\bRO(?= LIB)", "ROSSFORD"), (r"\bAW(?= SCH)", "ANTHONY WAYNE"),
          (r"\bPERRYSBURY\b", "PERRYSBURG"), (r"\bFREEDON\b", "FREEDOM"), (r"\bRISINGSON\b", "RISINGSUN"), (r"\bJOB & FAMILY\b", "WOOD COUNTY JOB & FAMILY")],
    Ottawa=[(r"\bGENOA (?=(LSD|LOCAL SCH|SCHOOL))", "GENOA AREA "), (r"\bP[-.]?I[-.]?B\b\.?|\bPUT[- ]IN[- ]BAY\b", "PUT-IN-BAY"), (r"BNTN-CRRLL-SLM", "BENTON-CARROLL-SALEM"), (r"\bCATAWBA IS\b\.?(?! ISLAND)", "CATAWBA ISLAND"), (r"\bB-C-S\b|\bBCS\b", "BENTON-CARROLL-SALEM"), (r"\bGAK KARBOR\b|\bOAK HARBOUR\b", "OAK HARBOR"), (r"\bPORT CLI\b", "PORT CLINTON"), (r"\bGENOA AREA (?!SD|LSD|SCHOOL)", "GENOA AREA SD ")],
    Wayne=[(r"\bSUGARCREEK\b", "SUGAR CREEK"), (r"\bSALTCREEK\b", "SALT CREEK"), (r"\bWST\b", "WOOSTER"), (r"\bW HOLMES\b", "WEST HOLMES"), (r"^EAST UNION(?! TOWN)", "EAST UNION TOWNSHIP")],
    Williams=[(r"\bMILLCREEK\b(?! ?-? ?WEST| WEST)", "MILL CREEK")], Hocking=[(r"\bSALTCREEK\b", "SALT CREEK")],
    Cuyahoga=[(r"\bCLEVE?\b\.?", "CLEVELAND"), (r"\bUNIV\b\.?", "UNIVERSITY"), (r"\bCHARTER AM\b\.?", "CHARTER AMENDMENT"), (r"\bAM(?= TAX)", "")],
    Montgomery=[(r"\bGERMANTOWNSHIP\b", "GERMAN TOWNSHIP"), (r"\bBUTER TOWN", "BUTLER TOWN")],
    Summit=[(r"\bCUY(AHOGA)? FALLS\b", "CUYAHOGA FALLS"), (r"\b(NFLD|NORTHFIELD) CTR\b", "NORTHFIELD CENTER"), (r"\bPROPOSEDTAX\b", "PROPOSED TAX"), (r"\bLLO\b", "LOCAL LIQUOR OPTION")],
    Jefferson=[(r"\bCRK\b", "CREEK"), (r"\bMINGO\b(?! JUN)", "MINGO JUNCTION")], Seneca=[(r"\bHOPE-LOUD\b", "HOPEWELL-LOUDON SD"), (r"\bCLYDE-GS\b", "CLYDE-GREEN SPRINGS"), (r"\bLOUDEN\b", "LOUDON")],
    Erie=[(r"\bBAY VIEW\b", "BAYVIEW")], Medina=[(r"\bBC$", "BRUNSWICK CITY"), (r"\bMC$", "MEDINA CITY")], Hancock=[(r"\bFOSTORA\b", "FOSTORIA")],
    Pickaway=[(r"\bSOUTHWESTERN\b", "SOUTH WESTERN")], Ashland=[(r"\bREP\b", "REPLACEMENT")], Clark=[(r"\bN\.? ?HAMPTON\b", "NORTH HAMPTON"), (r"\bCEDAL\b", "CEDAR"), (r"\bCLARK ?- ?SHAWNEE\b", "CLARK-SHAWNEE")],
    Belmont=[(r"\bST\.? C\b\.?(?= CITY)", "ST CLAIRSVILLE"), (r"\bSWI[TZ]+ERLAND\b(?! OF)", "SWITZERLAND OF OHIO"), (r"\bPOWAHATAN\b", "POWHATAN"), (r"\bYORKILLE\b", "YORKVILLE"), (r"^UNION LOCAL\b", "UNION LOCAL SD")], Licking=[(r"^LC\b", "LICKING COUNTY"), (r"\bGRAVNILLE\b|\bGRANV\b", "GRANVILLE"), (r"\bALEX\b\.?", "ALEXANDRIA"), (r"\bMC KEAN\b", "MCKEAN"), (r"\bBL(?= (VLG|VILL))", "BUCKEYE LAKE"), (r"^PAT(?= )", "PATASKALA"), (r"\bSWL\b", "SOUTHWEST LICKING SD"), (r"^BL(?= )", "BUCKEYE LAKE"), (r"^BOWL GREEN\b", "BOWLING GREEN TOWNSHIP"), (r"^NEWARK ?TWP", "NEWARK TOWNSHIP"), (r"\bRIVERVIEW\b", "RIVER VIEW")],
    Champaign=[(r"\bCC\b", "CHAMPAIGN COUNTY")],
    Ashtabula=[(a, b) for a, b in {
        r"\bREP\b": "REPLACEMENT", r"\bAND\b(?= (V|VILL\w*|T|TWP|TOWNSHIP)\b)": "ANDOVER", r"\bASH\b\.?": "ASHTABULA", r"\bAUST\b": "AUSTINBURG", r"\bCOLE\b": "COLEBROOK", r"\bCONN\b": "CONNEAUT", r"\bDEN\b": "DENMARK", r"\bDORS\b": "DORSET", r"\bGEN\b(?!ERAL)": "GENEVA",
        r"\bGOT?L\b": "GENEVA ON THE LAKE", r"\bHARP\b": "HARPERSFIELD", r"\bHARTS?\b": "HARTSGROVE", r"\bN\.? ?KINGS?\b|\bNK\b": "NORTH KINGSVILLE", r"\bKING\b": "KINGSVILLE", r"\bLEDGE\b": "LEDGEMONT", r"\bMORG\b": "MORGAN", r"\bNL\b": "NEW LYME",
        r"\bORW\b": "ORWELL", r"\bPIER\b": "PIERPONT", r"\bPLY\b": "PLYMOUTH", r"\bRICH\b": "RICHMOND", r"\bROAM(ING)? SH\w*\b|\bRS\b": "ROAMING SHORES", r"\bROCK CR\b|\bRC\b": "ROCK CREEK", r"\bSAY\b": "SAYBROOK", r"\bSHEFF\b": "SHEFFIELD",
        r"\bTRUM\b": "TRUMBULL", r"\bWILL\b": "WILLIAMSFIELD", r"\bWIND\b": "WINDSOR", r"\bGV\b": "GRAND VALLEY", r"\bCHERRY V\b": "CHERRY VALLEY", r"\bJEFF\b": "JEFFERSON", r"(?<=[A-Z] )T(?= )": "TOWNSHIP", r"(?<=[A-Z] )V(?= )": "VILLAGE"}.items()])


def spell(t: str, county: str) -> str:
    for a, b in OWN.get(county, []) + SPELLED:
        t = re.sub(a, b, t)
    return oh.spell(t)


@lru_cache(maxsize=None)
def codes() -> dict[str, str]:
    g = load_govs()
    g = g[g["state"].eq("OH") & g["kind"].eq("county")]
    return {n.replace("COUNTY OF ", "").title(): c for n, c in zip(g["name"], g["county_fips"])}


def plain(name: str) -> str:
    return oh.squash(re.sub(r"[^A-Z0-9 ]", " ", re.sub(r"[.']", "", name.upper()).replace("SAINT ", "ST ")))


@lru_cache(maxsize=None)
def places(county: str) -> dict[str, dict[str, str]]:
    """The cities and villages, townships and school districts with residents in the county: name in capitals -> name as written"""
    here = {i for i, s in county_shares().items() if s.get(codes()[county], 0) > 0}
    g = load_govs()
    g = g[g["gov_id"].isin(here) & g["kind"].isin(["municipality", "township", "school_district"]) & (g["last_year"] >= 2003)]
    out: dict[str, dict[str, str]] = dict(municipality={}, township={}, school_district={})
    for kind, name in zip(g["kind"], g["name"]):
        if kind == "school_district":
            key, full = school_key(name)[0], name
        else:
            key = re.sub(r"^(CITY|VILLAGE|TOWNSHIP) OF ", "", name)
            full = re.sub(r"(?<=[ -])(On|The|Of|In)(?=[ -])", lambda m: m[0].lower(), key.title()) + (" Township" if kind == "township" else "")
        for k in {plain(key), plain(oh.spell(key))}:                  # the study's list writes 'Sugar Creek' as one word
            out[kind][k] = max(full, out[kind].get(k, ""), key=lambda n: (n != n.upper(), len(n)))
    return out


def first(names, t: str, tail: str = "") -> str:
    """the name that stands first in the text; the longest where two start together"""
    hit = [(m.start(), -len(n), n) for n in names for m in [re.search(rf"\b{n}{tail}\b", t)] if m]
    return min(hit)[2] if hit else ""


@lru_cache(maxsize=1)
def patterns() -> list[tuple]:
    return list(table("names").itertuples(index=False, name=None))


def who(county: str, t: str) -> tuple[str, str, str | None, str]:
    """government, its type, kind of special district, and what is doubtful about it; t is the title in capitals, spelled out"""
    for c, pattern, name, gov_type, kind, crosses in patterns():
        if c in ("*", county) and re.search(pattern, t):
            return name, gov_type, kind or None, "crosses the county line" if crosses else ""
    p, known = plain(t), places(county)
    schools, towns = known["school_district"], known["township"]
    if oh.SCHOOL_WORD.search(t) or re.search(r"\bSCHOOLS?\b|\bBD OF ED", t):
        n = first(schools, p.replace(" OF ", " "))                     # the study's key leaves out 'of'
        if n:
            return schools[n], "school_district", None, ""
    n = first(towns, p, " TOWNSHIP") or ("TOWNSHIP OF" in p and first(towns, p.split("TOWNSHIP OF")[1]))
    if n:
        return towns[n], "township", None, ""
    if re.search(rf"\b{county.upper()} (COUNTY|CO)\b", t) or oh.COUNTY_WORD.search(t):
        return f"{county} County", "county", None, ""
    found = [(k, n) for k in ("municipality", "township", "school_district") if (n := first(known[k], p))]
    if not found:
        return "", "", None, "no name"
    start = min(re.search(rf"\b{n}\b", p).start() for _, n in found)
    found = [(k, n) for k, n in found if re.search(rf"\b{n}\b", p).start() == start]
    longest = max(len(n) for _, n in found)
    found = [(k, n) for k, n in found if len(n) == longest]
    k, n = found[0]
    sure = len(found) == 1 or re.search(rf"\b{n} (CITY|VILLAGE)\b|\b(CITY|VILLAGE) OF {n}\b", p)
    return known[k][n], k, None, "" if sure else "also " + " and ".join(x.replace("_", " ") for x, _ in found[1:])
# ---------------------------------------------------------------- 3. titles, precincts, statewide questions
JUNK = re.compile(
    r"^(Official Certified Results *)+|^((Special|Primary|General) Election - ?\w+ \d+, \d{4}( \d+:\d\d [AP]M)?( \w+ \d+, \d{4})?)?( ?WOOD COUNTY, OHIO)?( ?COUNT PERCENT)|^(Special|Primary|General) Election - ?\w+ \d+, \d{4}( \d+:\d\d [AP]M)?( \w+ \d+, \d{4})?|^DEM (?=[A-Z])|^(WITH THE )?NEW TAX (?=(ISSUE )?#?\d)|^.*All Precincts, All Districts, All ScanStations, All Contests, All Boxes|^.*All Contests, All Districts, All Tabulators, All Counting Groups( Official Precinct by Precinct Results)?|"
    r"(ELECTION DAY ABSENTEE )*[~. ]*(PROVISIONAL TOTAL )?(ICX PAPER PAPER *)+|\bDate: ?\d+/\d+/\d+( On)?\b|\bASHLAND COUNTY, OHIO( AMENDED OFFICIAL)?|\bAMENDED OFFICIAL\b|\b20\d\d General Results\b|"
    r"^.*\*{5} (ADJUSTED P|MEDINA COUNTY'S OFFIC)|[ena».]* ?\w*(ENERAL|PRIMARY) ELECTION \d+/\d+/\d+ All Total Groups.{0,3} Race Candidate Votes Percent|^Race Candidate Votes Percent|"
    r"^.*Official website.*?(Precinct-by-Precinct Results|use HTTPS)|^.*(No Valid Petition Filed|NO CANDIDATE FILED[ .]*\d*|Candidate (Absentee )?(Early )?Election Total|County Totals( FOR THE TAX AGAINST THE TAX)?|Recount Totals|CO TOTAL VOTES(?=.{12}))|"
    r"^.*\bRaces (?=(Issue )?#?\d)|^Official (Count|Report)\b|^(OFFICIAL|Official) (?=#)|[ -]*Questions? and Issues\b|\bA majority affirmative vote is necessary for passag\w*|- Nonpartisan Party|"
    r"(?<=[A-Z]{3}), (Wood|Hancock) Co(unty)?$|( \w+ CO){1,3} TOTAL VOTES$|\bPrecincts Voters Counted Total Percent Ballots Registered Percent|^WOOD COUNTY, OHIO( Official Report)?|\bPrecincts (Complete|Partially Reported)( \d+)* of( \d+)+|"
    r"\b\w+ CO(UNTY)?\b,?[^|]{0,60}?\b20\d\d-\d\d-\d\d\b( All Precincts.*)?", re.I)
NUMBERS = re.compile(r"^(?:.*\b[A-Z][\w.'’]+ [\d,]+ )(?=(?:Issue ?|#)? ?#? ?\d{1,2}[ .)-]+[A-Z])", re.S)              # candidates and their votes before 'Issue #1 ...'
ITEM = re.compile(r"^(?:[IC]\d+ |(?:Issue )?#? ?(?!911\b)\d{1,3}[a-d]?(?!\.\d)[.)]?(?: ?- ?| )(?=[A-Z(]|50 North)(?!(?:MILLS?(?! TWP)|M|PERCENT|YEARS?)\b))", re.I)              # the question's number on the ballot, not a rate
AROUND = re.compile(r"\*|^Official (Special|General|Primary) Election |((?<=\))|(?<=Option)|(?<=Issue)) Total$")              # leftovers of the table
LIQUOR = re.compile(oh.LIQUOR.pattern + r"|\bLIQ(OUR)?\b|\bLO(C(AL)?)? ?OP(T|\b)|\bL\.?L\.?O\b|\bPCT\b|\bPRECINCT \d|\bSS\b|SUN(DAY)?\.? SALES|\bD-?[1-8][A-C]?\b|\b5-?[A-R]\b.*(SALE|LIQ)", re.I)
STATE = re.compile(oh.STATE.pattern + r"|STATE ?ISSUE|\bSTATEWIDE\b|^CASINO|CONGRESSIONAL|REDISTRICT|PAYDAY|CLEAN OHIO|HOUSE BILL|SENATE BILL|LIVESTOCK|VETERAN.*BONUS|THIRD FRONTIER|VOTER ID\b|CRIME VICTIM|OBTAINING, POSSESSING", re.I)


def clean(title: str) -> str:
    t = oh.squash(title.replace("–", "-").replace("—", "-").replace("�", "'"))
    t = re.sub(r"\((\d*\.?\d+)\) ?(?=MILL)", r"\1 ", t)          # '(3.2) MILLS'
    t = oh.squash(JUNK.sub(" ", t)).strip(" -:|,")
    if re.search(r"\b(council|board of education|central committee|judge|trustee|mayor|auditor|treasurer|congress|senator|libertarian|lib\.)\b", t, re.I):
        t = NUMBERS.sub("", t)
    return oh.tidy(t)


def statewide(title: str, t: str, num: str, date: str, named: bool) -> bool:
    if STATE.search(t) or re.search(r"\bSTATE ISSUE\b", title, re.I):
        return True
    return not named and num.rstrip("abcd") in oh.STATEWIDE.get(date, "").split()


def liquor(t: str, ylab: str) -> bool:
    """a question on the sale of alcohol; 'PCT 3' alone is no sign of it where the title speaks of a tax"""
    if re.search(r"LIQUOR OPT|LOCAL OPT", t):
        return True
    return bool(LIQUOR.search(t) and not re.search(r"\b(TAX|LEVY|LEVIES|MILLS?|BONDS?|ZONING)\b", t) and not re.search(r"levy|bond|income", ylab, re.I))


def precinct(county: str, t: str, num: str) -> str:
    """a liquor option belongs to a precinct: name it after the place and the precinct in the title"""
    known = places(county)
    m = None
    for n in [first({**known["municipality"], **known["township"]}, plain(t))]:
        m = re.search(rf"\b{n}\b(?: CITY| VILLAGE| TOWNSHIP| WARD| PRECINCT| PCT)*[ ,#-]*(\d{{0,3}} ?-? ?[A-Z]?)\b(?! ?(?:MILL|AM\b|PM\b))", plain(t)) if n else None
    if m and re.search(r"\d|\b[A-Z]$", m[1]):
        return oh.squash(f"{n.title()} {m[1].replace(' ', '')}") + " (precinct)"
    m = re.search(r"\b(?:PCT|PRECINCT)\.? ?#? ?(?!SUNDAY|QUESTION|SPECIAL)([\w-]+)", t)
    return f"{county} County precinct {m[1] if m else 'of issue ' + (num or '?')}"


# ---------------------------------------------------------------- 4. put it together
KIND = [  # kinds that the study's own rules (oh_counties.mechanism) would miss in these reports
    ("cannabis", r"MARI[JH]UANA|CANNABIS"), ("governance", r"\bAM(EN)?D(MENT)? ARTICLE|TERM CHANGE"), ("other_tax", r"RESORT AREA TAX"),
    ("other", r"DISTRICT TRANSFER|REALLOCAT|DECREASE OF (RENEWAL|ADDITIONAL)|KILOWATT TAX|\bTARTA (QUESTION|INIT)"), ("income_tax", r"S CORPORATION"), ("bond", r"^(?!.*CHARTER).*\bBONDS?\b")]


PURPOSE = [  # and purposes
    ("roads", r"\bR ?& ?B\b|\bRBS?\b|\bTRANS\."), ("public_safety", r"^911|EMERGENCY CARE|EMGCY|ANTI-DRUG"), ("water_sewer", r"\bWASTE\b"), ("parks_culture", r"HERITAGE CENTER"),
    ("health", r"PHYSICIAN|\bDR HOUSE|FAIRHAVEN|GUIDING HAND|RIVERVIEW|\bCARE (CENTER|CTR)|COUNTY HOME|\b50 NORTH|\bJFS\b|\bHHS\b|HOPE SERVICES|HUMAN OR SOC"), ("other", r"OSU EXTENSION")]


def mechanism(t: str, ylab: str) -> str:
    if "AMENDMENT" in ylab.upper():
        return "governance"
    return next((k for k, pattern in KIND if re.search(pattern, t)), "") or oh.mechanism(t, ylab)


def renewal(t: str, mechanism: str, name: str) -> str:
    """new or renewal; the New in New Carlisle or in 'new equipment' is no sign of a new tax"""
    t = t.replace("NEW EQUIPMENT", "EQUIPMENT")
    if name.startswith("New "):
        t = re.sub(rf"\bNEW (?={name.split()[1].upper()}\b)", "", t)
    return "renewal" if "S CORPORATION" in t else oh.renewal(t, mechanism)


def purpose(t: str, title: str, mechanism: str, gov_type: str, name: str, district: str | None) -> str:
    p = oh.purpose(t, mechanism, gov_type, name, district)
    return next((k for k, pattern in PURPOSE if p == "unknown" and re.search(pattern, title.upper())), p)


def without_parts(d: pd.DataFrame) -> pd.DataFrame:
    """A certificate of the county with most voters gives a district's whole vote and, in the note, its part from each county ('Medina
    32-12, Wayne 1487-700'). The same part in a county's own report is the same question and goes."""
    whole = d["scope"].eq("whole")
    parts = {(c, day, int(y), int(n)) for day, note in zip(d.loc[whole, "date"], d.loc[whole, "note"]) for c, y, n in re.findall(r"([A-Z][a-z]+) (\d+)-(\d+)", note)}
    return d[whole | np.array([k not in parts for k in zip(d["county"], d["date"], d["yes"], d["no"])])].copy()


def fixes(d: pd.DataFrame) -> pd.DataFrame:
    """Corrections made by hand, each with its reason: a row is found by its file and counts"""
    key = pd.Series([f"{f}|{y}|{n}" for f, y, n in zip(d["file"], d["yes"], d["no"])], d.index)
    for x in table("fixes").itertuples():
        hit = d.index[key.eq(f"{x.file}|{x.yes}|{x.no}")]
        if x.which:
            hit = hit[[int(x.which) - 1]]
        assert len(hit), f"no such question: {x.file} {x.yes}-{x.no}"
        d.loc[hit, x.column] = int(x.value) if x.column in ("yes", "no") else x.value
    return d


def questions() -> pd.DataFrame:
    """every local question of every file, named and classified"""
    typed = table("typed")
    d = pd.concat([extract(), typed.astype({"yes": int, "no": int})], ignore_index=True)
    for c in ("ylab", "nlab", "scope", "drop", "gov", "gov_type", "district_kind", "mechanism", "renewal", "purpose"):
        d[c] = d[c].fillna("").astype(object) if c in d else ""
    d["raw_title"] = d["title"]
    d = fixes(d)
    d = d[d["drop"].eq("")].reset_index(drop=True)
    d["title"] = [t if f.endswith(".json") or t != r else clean(t) for f, t, r in zip(d["file"], d["title"], d["raw_title"])]
    d["num"] = d["title"].map(oh.number)
    d["t"] = [spell(oh.bare(re.sub(r"(?i)(bond issue) (?=[\d.])", r"\1 - ", t)), c) for c, t in zip(d["county"], d["title"])]
    d["alcohol"] = [liquor(t, y) for t, y in zip(d["t"], d["ylab"])]
    named = [("", "", None, "") if a else who(c, t) for a, c, t in zip(d["alcohol"], d["county"], d["t"])]
    local = np.array([a or not statewide(q, t, n, w, bool(x[0])) for a, q, t, n, w, x in zip(d["alcohol"], d["title"], d["t"], d["num"], d["date"], named)])
    d["sure"] = [x[3] for x in named]
    for c, k in (("gov", 0), ("gov_type", 1), ("district_kind", 2)):
        d[c] = [h or x[k] or "" for h, x in zip(d[c], named)]
    d = d[local & (~oh.has(d["t"], oh.NOT_A_QUESTION) | oh.has(d["t"], re.compile("CHARTER AM")))].copy()
    a = d["alcohol"] & d["gov"].eq("")
    d.loc[a, "gov"] = [precinct(c, t, n) for c, t, n in zip(d.loc[a, "county"], d.loc[a, "t"], d.loc[a, "num"])]
    d.loc[a, "gov_type"], d.loc[a, "district_kind"] = "special_district", "other"
    d["mechanism"] = [m or ("alcohol" if a else mechanism(t, y)) for m, a, t, y in zip(d["mechanism"], d["alcohol"], d["t"], d["ylab"])]
    return without_parts(d)


def rate(t: str, mechanism: str) -> float:
    return oh.amount(t, mechanism)[0]


def parts_elsewhere() -> pd.DataFrame:
    """what the study's twelve county reports (oh_counties) hold of governments that cross the county line: one county's votes"""
    r = pd.read_csv(ROOT / "data" / "votes" / "oh_counties.rejected.csv.gz")
    m = r["source_ref"].str.extract(r"^(?P<file>.*); partial: only (?P<county>[\w ]+) County's votes \((?P<yes>\d+)-(?P<no>\d+)\)$")
    r = pd.concat([r[["state", "date", "gov_name", "gov_type", "title", "mechanism", "amount"]], m], axis=1)[m["yes"].notna()]
    r = r.assign(yes=r["yes"].astype(int), no=r["no"].astype(int), ref="the study's oh_counties: " + r["file"], covers=r["county"].map(codes()), theirs=True)
    return r[r["gov_type"].ne("special_district")]


HOME = {  # part of a government that belongs to another county, where its name can be looked up
    ("Ottawa", "Lake Local"): "Wood", ("Ottawa", "Penta Career Center JVSD"): "Wood", ("Belmont", "Buckeye Local"): "Jefferson", ("Jefferson", "Southern Local"): "Columbiana",
    ("Clinton", "Great Oaks JVSD"): "Hamilton", ("Clinton", "Greene County Vocational School District"): "Greene", ("Clark", "Greene County Vocational School District"): "Greene",
    ("Summit", "Highland Local"): "Medina", ("Champaign", "Miami Valley Career Technology Center JVSD"): "Montgomery", ("Champaign", "Northeastern Local"): "Clark",
    ("Champaign", "Northwestern Local"): "Clark", ("Greene", "Southeastern Local"): "Clark", ("Ashland", "Northwestern Local"): "Wayne", ("Wayne", "Northwest Local"): "Stark",
    ("Medina", "Canaan Township"): "Wayne"}


def add_up(d: pd.DataFrame) -> pd.DataFrame:
    """The parts of one question from the reports of several counties become one row, once the counties hold (nearly) all residents.
    It is the same question when government, day and kind of measure agree and each county prints one such question; where a county
    prints more, the rates must be equal too."""
    d = pd.concat([d.assign(theirs=False), parts_elsewhere()], ignore_index=True)
    d["counted"], d["county"] = d["county"], [HOME.get(k, k[0]) for k in zip(d["county"], d["gov_name"])]
    d = link(d)
    d["rate"] = d["amount"].astype(float)
    d["seen"] = [share_covered(g, c) if t != "special_district" else 1.0 for g, c, t in zip(d["gov_id"], d["covers"], d["gov_type"])]
    part = d[(d["seen"] < NEARLY_ALL) & ~d["gov_id"].str.startswith("X")]
    used = []
    for _, g in part.groupby(["gov_id", "date", "mechanism"]):
        if g["counted"].nunique() < 2:
            continue
        counties = [x for _, x in g.groupby("counted")]
        single = all(len(x) == 1 for x in counties)
        for _, same in [(0, g)] if single else g.groupby("rate"):
            codes_ = sorted(set(same["covers"]))
            if len(codes_) != len(same) or share_covered(same["gov_id"].iloc[0], "|".join(codes_)) < NEARLY_ALL:
                continue
            if single and same["rate"].nunique() > 1:
                print("rates differ:", same[["gov_name", "date", "counted", "rate", "title"]].to_string(index=False, header=False))
            says = [(x.theirs, x.theirs or renewal(x.t, x.mechanism, x.gov_name) == "unknown", np.isnan(x.rate)) for x in same.itertuples()]
            i = same.index[says.index(min(says))]                      # the row keeps the title that says most: new or renewal, and the rate
            d.at[i, "covers"], d.at[i, "ref"] = "|".join(codes_), " + ".join(same.loc[[i, *same.index.drop(i)], "ref"])
            d.loc[i, ["yes", "no"]] = same[["yes", "no"]].sum()
            d.at[i, "theirs"], d.at[i, "seen"] = False, share_covered(same["gov_id"].iloc[0], "|".join(codes_))
            used += list(same.index.drop(i))
    return d.drop(index=used)[lambda x: ~x["theirs"].astype(bool)]


def load() -> pd.DataFrame:
    d = questions()
    d["amount"], d["amount_kind"] = zip(*[oh.amount(t, m) for t, m in zip(d["t"], d["mechanism"])])
    d["gov_name"] = d["gov"]
    d["state"] = "OH"
    d["covers"] = np.where(d["scope"].eq("whole"), "all", d["county"].map(codes()))
    status = table("files").set_index("file")["status"]
    d["ref"] = d["file"] + " question " + d["n"].astype(int).astype(str) + np.where(d["scope"].eq("whole"), " of the whole district", "") + d["file"].map(status).fillna("").map(lambda s: f" ({s})" if s else "")
    d = d.drop_duplicates(["county", "date", "gov_name", "gov_type", "t", "yes", "no"])
    d = add_up(d).reset_index(drop=True)
    missing = (1 - d["seen"].astype(float)) * (d["yes"] + d["no"])
    part = d["covers"].ne("all") & (d["sure"].eq("crosses the county line") | missing.gt(0) & missing.ge((d["yes"] - d["no"]).abs()))      # or the voters not seen could turn the result
    d["ref"] += np.where(part, [f"; partial: only {c} County's votes ({y}-{n})" for c, y, n in zip(d["counted"], d["yes"], d["no"])], "")
    yes, no = d["yes"].astype(float).mask(part), d["no"].astype(float).mask(part)
    return pd.DataFrame(dict(
        source="oh_more_counties", source_ref=d["ref"], state="OH", date=d["date"], gov_name=d["gov_name"], gov_type=d["gov_type"],
        district_kind=d["district_kind"].replace("", None), county=d["county"], title=[ITEM.sub("", oh.squash(AROUND.sub(" ", t))) for t in d["title"]],
        mechanism=d["mechanism"], purpose=[p or purpose(t, x, m, k, g, s or None) for p, t, x, m, k, g, s in zip(d["purpose"], d["t"], d["title"], d["mechanism"], d["gov_type"], d["gov_name"], d["district_kind"])],
        new_or_renewal=[r or renewal(t, m, g) for r, t, m, g in zip(d["renewal"], d["t"], d["mechanism"], d["gov_name"])], amount=d["amount"], amount_kind=d["amount_kind"],
        yes=yes, no=no, threshold=50.0, passed=computed_result(yes, no, 50.0), passed_basis="computed", covers=d["covers"]))


if __name__ == "__main__":
    if sys.argv[1:] == ["fetch"]:
        fetch()
    else:
        d, kept = load(), table("files")
        copies = d["source_ref"].str.contains("|".join(re.escape(x) for x in kept.loc[kept["warc"].ne(""), "file"]))
        save_extra("oh_more_counties", d[~copies], public=True)
        save_extra("oh_web_archive", d[copies].assign(source="oh_web_archive"), public=False)              # copies kept by a web archive, whose own terms apply
