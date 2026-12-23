"""Washington: every local ballot measure on the Secretary of State's results site, November 2007 to November 2026.

WHERE IT COMES FROM (wa_fetch.py holds the addresses and downloads everything)
  Votes: https://results.vote.wa.gov/results/<yyyymmdd>/, one file per county until April 2012, one for all counties since; for 2026
  https://results.votewa.gov, one file per election. Candidates and measures are mixed. A row is kept when its contest has a yes side and
  a no side and it is not a state measure, a court, a recall or an advisory vote.
  Words: the state's online voters' guides (April 2008 on) and King County's pages for each measure. Before that only the short title.
  Schools: the state school office's lists of levies and bonds, 2015-2026: kind, amount, passed or failed.

ONE ROW PER MEASURE. The county pages give shared measures one race number, and a page with the state's combined total; the counties'
votes add up to that total in every case. The few shared measures without a common number are joined when the same government asked under the same
proposition number on the same day, each county once. A vote on a new fire authority is one vote of all its places together (JOINT).

THE SHARE NEEDED. The state's files give neither the share a measure needed nor its result, so both follow from the law:
  60%  Bonds of every government, schools included, and yearly property taxes above the regular ones: Constitution article VII section 2,
       RCW 84.52.052, 84.52.056, 84.52.130. Both also need enough voters, see below.
  50%  School levies since 7 November 2007 (EHJR 4204, RCW 84.52.053); 60% up to and including the election of 6 November 2007.
  50%  Regular property taxes raised above the 1% yearly limit, "levy lid lifts" (RCW 84.55.050), for any government; port districts'
       development levies (53.36.160); a flood control zone's own levy (86.15.160).
  EMS  Levies for emergency medical care (RCW 84.52.069): 60% before 7 June 2012. From then on 50% to continue a running six- or ten-year levy
       (2012 c 115), and from 7 June 2018 50% to approve one again at any later time (2018 c 136). First and permanent levies: always 60%.
  50%  Sales taxes (82.14.045 to .530), vehicle fees (82.80.140) and other local taxes; charters, initiatives, referendums, annexations, liquor.
  Fire Yearly benefit charges (52.18.050, 52.26.220): 60% for the first; renewals 50% since 28 July 2013 for districts (2013 c 49) and since
       5 May 2017 for authorities (2017 c 196). New districts 60% (52.02.110). New authorities 50%, or 60% if their plan holds a benefit charge (52.26.060).
  60%  Six-year levies of park districts (36.69.145, 36.68.525), levies of cemetery and water districts; library capital areas since 11 June 2020
       (27.15.020, 2020 c 207), 50% before.
  All sections: https://app.leg.wa.gov/RCW/default.aspx?cite=84.52.069 and so on; session laws: https://lawfilesext.leg.wa.gov.

HOW A MEASURE GETS ITS SHARE, in this order (column `how` in settle())
  1. What the county itself printed: King on each measure's page, Pierce and Snohomish in lists for each election (wa_lists.py).
  2. The measure's own words, by the rules in classify(); for schools the state school office's kind. The rules were tested on the measures of step 1.
  3. EMS levies that do not say whether they are the first: the same government's earlier votes (settle()).
  4. Small governments that always ask for the same thing: a bare "Proposition No. 1" is taken to be that again (_habit()).
  5. wa_known.csv: looked up one by one in news and official pages, each with its source and whether it was read, seen only in a search summary, or inferred.
  Whatever is still open has no share and lands in the rejected file, passed or failed.

THE SECOND CONDITION. Bonds and yearly property taxes also need 40% of the number who voted at the last November election: bonds need that many voters,
levies need yes votes equal to 60% of it. A measure that missed it could fail with 70% yes, so 60% was not its line. turnout_test() takes the share
away from every such vote, on both sides of 60%, using the county's printed minimum or else its turnout.

RESULTS are official for schools in 2015-2026 (the school office's mark, used only where its percentage equals the counted one) and computed for the rest.
Titles end with the ballot text where there is one, cut at 600 characters by the shared format; notes in [square brackets] are added here.
"""
from __future__ import annotations

import csv
import html
import io
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from ..geo import RAW, match_one
from ..purpose import purpose_from_text
from ..schema import computed_result
from . import wa_lists
from .common import save

DIR, KING = RAW / "wa_sos", RAW / "wa_king"
COUNTIES = ("Adams Asotin Benton Chelan Clallam Clark Columbia Cowlitz Douglas Ferry Franklin Garfield Grant Grays_Harbor Island "
            "Jefferson King Kitsap Kittitas Klickitat Lewis Lincoln Mason Okanogan Pacific Pend_Oreille Pierce San_Juan Skagit "
            "Skamania Snohomish Spokane Stevens Thurston Wahkiakum Walla_Walla Whatcom Whitman Yakima").replace("_", "~").split()
COUNTIES = [c.replace("~", " ") for c in COUNTIES]          # in this order they are also the state's county codes 01-39
slug = lambda c: c.lower().replace(" ", "")


def text(x) -> str:
    """Plain text from a cell that may hold HTML, escaped once or twice."""
    s = html.unescape(html.unescape(str(x or "")))
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()


# ---------------------------------------------------------------- results files
def _csv(f) -> pd.DataFrame:
    t = open(f, encoding="utf-8-sig").read()
    rows = [r for r in csv.reader(io.StringIO(t)) if r]
    head = rows[0]
    if any(len(r) != len(head) for r in rows):               # four files have bare quotes inside quoted cells
        rows = [head]
        for line in t.replace("\r\n", "\n").split("\n")[1:]:
            if line.strip():
                r = next(csv.reader([line]))
                rows.append(r if len(r) == len(head) else line[1:-1].split('","'))
    return pd.DataFrame(rows[1:], columns=head)


YES = re.compile(r"\byes\b|\baye\b|appr[ov]|aprp|aprr|\bfor\b|favor|accept", re.I)
NO = re.compile(r"\bno\b|\bbi\b|\breje?c|against|oppos|disapprov", re.I)          # "bi" and "rejcted" are typing errors
NOT_LOCAL = re.compile(r"State Exec|State Measures|Statewide|Washington State|Legislat|Supreme|Superior|Court|Federal|Congress|"
                       r"President|^Advisory", re.I)


def _sides(options: list[tuple[str, int]]):
    """(yes votes, no votes, yes label) of a two-answer measure, or None for a candidate race or a longer question."""
    if len(options) != 2 or any("write" in o.lower() for o, _ in options):
        return None
    (a, x), (b, y) = options
    if YES.search(a) and (NO.search(b) or a.lower() == b.lower()):   # one file prints "Levy yes" for both answers
        return x, y, a
    if NO.search(a) and YES.search(b):
        return y, x, b
    return None


def county_rows() -> pd.DataFrame:
    """One row per measure and county, 2007 to 2025."""
    files = [(f.parent.name, f.stem[9:], f) for f in sorted((DIR / "early").glob("*/*.csv"))]
    files += [(f.stem, None, f) for f in sorted((DIR / "allcounties").glob("*.csv"))]
    out = []
    for day, cty, f in files:
        d = _csv(f)
        d["County"] = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", cty) if cty else d["County"].str.strip()
        d["line"] = d.index + 2
        d = d[d.groupby(["County", "Race"])["Race"].transform("size").eq(2)]
        for (c, race), g in d.groupby(["County", "Race"], sort=False):
            jur = text(g["JurisdictionName"].iloc[0])
            if NOT_LOCAL.search(jur):
                continue
            s = _sides([(text(o), int(float(v or 0))) for o, v in zip(g["Candidate"], g["Votes"])])
            if s:
                out.append((day, c, text(race), jur, *s, f"{f.name} line {g['line'].iloc[0]}"))
    return pd.DataFrame(out, columns=["day", "county", "race", "jur", "yes", "no", "label", "ref"])


# ---------------------------------------------------------------- who asked
KINDS = [  # first match wins; tested on the government's own name
    ("school_district", None, r"school|\bs[./]?d\.?( ?#?\d| no\b|$)|\blsd \d|\bsch\b|\bsc di\b|(burbank|college place|dixie|prescott|touchet|waitsburg|walla walla) \d{3}$"),
    ("special_district", "library", r"librar|\blib\b|svlcfa"),
    ("special_district", "fire", r"\bfire|\bfd ?-?\d|\brfa\b|rescue"),
    ("special_district", "hospital", r"hosp|health ?care dist"),
    ("special_district", "cemetery", r"cemet|\bcem\b|\bcd-\d"),
    ("special_district", "port", r"\bport (of|dist)|port commissioner|\bport \d"),
    ("special_district", "other", r"\bems\b|emergency med|medic one|ambulance"),
    ("special_district", "park", r"\bparks?\b|recreation|\bpool\b|aquatic|\bpk (&|and) rec|proposed pt poulsbo"),
    ("special_district", "transit", r"transit\b|transportation benefit area|\bptba\b|regional transp|\bcta\b|transportation (district|authority)"),
    ("special_district", "road", r"transportation ben|road dist|\btbd\b|transportation dist"),
    ("special_district", "water_sewer", r"\bwater\b|sewer|\bw/s\b|irrigation|drainage|diking|flood"),
    ("special_district", "other", r"mosquito|weed|utility dist|\bpud\b|public facilit|solid waste|airport|aquifer|television|municipal corp|stadium|cultural"),
    ("county", None, r"\bcounty\b|county ?-?wide|unincorporated"),
    ("municipality", None, r"\b(city|town)\b|council|municipal"),
]
KINDS = [(t, k, re.compile(p, re.I)) for t, k, p in KINDS]
CATEGORY = {"school": ("school_district", None), "fire": ("special_district", "fire"), "city/town": ("municipality", None),
            "park and recreation": ("special_district", "park"), "county": ("county", None), "cemetery": ("special_district", "cemetery"),
            "hospital": ("special_district", "hospital"), "public hospital": ("special_district", "hospital"),
            "library": ("special_district", "library"), "ems": ("special_district", "other"), "port": ("special_district", "port"),
            "transportation": ("special_district", "transit"), "water": ("special_district", "water_sewer"),
            "public utility": ("special_district", "other"), "mos": ("special_district", "other"), "mun": ("special_district", "other"),
            "mi2": ("special_district", "fire"), "other": (None, None)}
# Where the title starts, when the file does not say where the name ends.
TITLE = re.compile(
    r"[\s\-:,(|]*\b(local\s+(advisory\s+)?(proposition|measure)|(advisory\s+)?prop(osition|ostion|ositon|ositn|osal)?s?\b(?!\s*osed)|measure\b|"
    r"(proposed\s+)?charter|proposed\s+amend|amendment|initiative|referend|ballot|question|special\s+(election|levy|ems)|replace(ment)?\b|levy|bonds?\b|"
    r"emergency\s+medical\s+(services?|care)\s*[-(]?\s*(levy|excess|regular|property|special|permanent|six|6|ten|and|program|tax)|"
    r"ems\s+(levy|property|regular|special|excess)|property\s+tax|regular\s+(property|levy|ems|six|library)|capital\s+(levy|projects?|improve)|(?<!library )capital\s+facilit|"
    r"maintenance|authoriz|annex|creat(ion|ing)|form(ation|ing)\b|establish|renew|general\s+obligation|educational\s+(programs?|and|maint)|"
    r"technology|sales\s+(and|tax|&)|one[\s-]tenth|two[\s-]tenths|three[\s-]tenths|excess|additional|continu|merg|dissol|withdraw|increas|"
    r"chang|restor|lid\s+lift|permanent|six[\s-]year|6[\s-]y|ten[\s-]year|four[\s-]year|three[\s-]year|two[\s-]year|one[\s-]year|single[\s-]year|submitted|"
    r"enrichment|supplemental|epo\b|m&o\b|school\s+(maint|improv|bond|levy|support|construct|safety|program|technology)|safety\s|"
    r"transportation\s+(vehicle|equip|levy|improve|sales)|shall\b|adopt|form\s+of|consolidat|reauthoriz|repeal|ordinance|resolution|"
    r"redistrict|funding|legality|fluorid|whether)", re.I)


def known_names(raw_names: pd.DataFrame) -> dict:
    """Names the files gave as names (2007 to 2015), by county, longest first."""
    out = {}
    for c, g in raw_names.groupby("county"):
        out[c] = sorted({n.lower() for n in g["jur"]}, key=len, reverse=True)
    return out


def split(race: str, jur: str, county: str, known: dict) -> tuple[str, str, str]:
    """(name, title, category). Before 2016 the file names the government; later it only gives a category such as "Fire"."""
    if jur and jur.lower() not in CATEGORY and race.lower().startswith(jur.lower()):
        return jur, race[len(jur):].strip(" -:|"), ""
    low = race.lower()
    for n in known.get(county, ()):
        if low.startswith(n) and (len(low) == len(n) or not low[len(n)].isalnum()) and not re.match(r"[\s-]*(sd|school|county|no\.|#|\d|(public |rural )?(hospital|library|fire|port|park|emergency|cemetery|ems|metro))", low[len(n):]):
            return race[:len(n)], race[len(n):].strip(" -:|"), jur
    m = TITLE.search(race, 3)
    cut = m.start() if m else len(race)
    return race[:cut].strip(" -:|,("), race[cut:].strip(" -:|"), jur


def gov_kind(name: str, category: str) -> tuple[str | None, str | None]:
    k = CATEGORY.get(category.lower(), (None, None))
    if k[0] and not (k[0] == "municipality" and re.search(r"librar|fire dist|metropolitan park dist", name, re.I)):
        if category.lower() == "transportation" and not re.search(r"transit|benefit area|regional", name, re.I):
            return "special_district", "road"
        return k
    for t, d, rx in KINDS:
        if rx.search(name):
            return t, d
    return None, None


def _say(s: str) -> str:
    """CAPITALS to ordinary capitals; mixed-case names are left alone."""
    if s != s.upper():
        return s
    small = {"Of", "And", "The", "To", "For", "In"}
    out = " ".join(w if re.search(r"\d", w) else "-".join(p[:1] + p[1:].lower() for p in w.split("-")) for w in s.split())
    out = " ".join(w.lower() if w in small and i else w for i, w in enumerate(out.split()))
    return re.sub(r"\b(Ems|Sd|Rfa|Pud|Ptba)\b", lambda m: m.group().upper(), out)


def city_name(name: str, county: str) -> str | None:
    """The city or town inside a longer string: 'CITY OF ROSLYN Roslyn Fire Engine' -> 'Roslyn'."""
    s = re.sub(r"(?i)\b(city )?council\b.*$|\bmunicipal\b.*$| - all$|[,(].*$", "", name).strip()
    s = {"City": None}.get(s, s)
    for m in list(re.finditer(r"(?i)\b(?:city|town) of |^(?:city|town|twn) (?!of |council)", name)) + [None]:
        words = (name[m.end():] if m else s or "").split()
        for n in range(min(4, len(words)), 0, -1):
            w = " ".join(words[:n]).strip(" ,-")
            if len(w) > 2 and match_one("WA", "municipality", w, county, fuzzy=n == len(words))[0]:
                return _say(re.sub(r"(?i) (town|city)$", "", w) if not re.search(r"(?i)benton city|coulee city|electric city|elmer city|royal city", w) else w)
    return None


ABROAD = re.compile(r"(?i)^(?:fire )?(lewis|mason|grant|adams|king|snohomish|pierce|thurston|stevens|spokane|pend oreille|whitman|skagit|cowlitz|"
                    r"okanogan|douglas|chelan|lincoln|benton|franklin|kittitas)( county| co\.?)?( fire| hospital|,? fd)?( \d+)?\b")
WHO = [  # (pattern on the cleaned name, county in the file or None, home county or None for the same one, the name used here)
    (r"^spokane valley fire", None, "Spokane", "Spokane County Fire District 1"), (r"^central pierce fire", None, "Pierce", "Pierce County Fire District 6"),
    (r"^east pierce fire", None, "Pierce", "Pierce County Fire District 22"), (r"^graham fire", None, "Pierce", "Pierce County Fire District 21"),
    (r"^south pierce fire", None, "Pierce", "Pierce County Fire District 17"), (r"^north whidbey fire", None, "Island", "Island County Fire District 2"),
    (r"^south whidbey fire", None, "Island", "Island County Fire District 3"), (r"^central mason fire", None, "Mason", "Mason County Fire District 5"),
    (r"^snoqualmie pass fire", None, "Kittitas", "Kittitas County Fire District 51"), (r"^kittitas valley fire", None, "Kittitas", "Kittitas County Fire District 2"),
    (r"^east jefferson fire", None, "Jefferson", "Jefferson County Fire District 1"), (r"^cowlitz 2 fire", None, "Cowlitz", "Cowlitz County Fire District 2"),
    (r"^(clark county )?fire and rescue$", "Clark", None, "Clark County Fire and Rescue"), (r"^clark county$", "Clark", None, None),
    (r"^fire district - south poc", None, "Pend Oreille", "South Pend Oreille Fire and Rescue"),
    (r"^south sno.*(co|county).* fire", None, "Snohomish", "South Snohomish County Fire and Rescue Regional Fire Authority"),
    (r"^west thurston .*rochester", None, "Thurston", "West Thurston Regional Fire Authority Rochester"),
    (r"^west thurston .*littlerock", None, "Thurston", "West Thurston Regional Fire Authority Littlerock"),
    (r"^south king fire", None, "King", "South King Fire and Rescue"), (r"^south beach regional", None, "Grays Harbor", "South Beach Regional Fire Authority"),
    (r"^north mason regional", None, "Mason", "North Mason Regional Fire Authority"), (r"^east grays harbor fire", None, "Grays Harbor", "Grays Harbor County Fire District 5"), (r"^valley regional fire", None, "King", "Valley Regional Fire Authority"),
    (r"skagit county regional fire", None, "Skagit", "Skagit County Regional Fire Authority"), (r"^glacier fire", None, "Whatcom", "Glacier Fire and Rescue"),
    (r"douglas-okanogan fire", None, "Okanogan", "Douglas-Okanogan Fire District 15"),
    (r"^maple valley fire", None, "King", "King County Fire District 43"), (r"^shoreline fire", None, "King", "King County Fire District 4"),
    (r"^(proposed )?kent (fd|fire dep\w*) regional|^puget sound regional fire", None, "King", "Puget Sound Regional Fire Authority"),   # renamed in 2016
    (r"^enumclaw fire", None, "King", "King County Fire District 28"),
    (r"^cd-0?1\b", "Spokane", None, "Spokane County Cemetery District 1"), (r"^cemetery district$", None, None, "{} County Cemetery District"),
    (r"^hosp(ital)? district c$|^public hospital district$", "Columbia", None, "Columbia County Hospital District 1"),
    (r"^hospital district all$", "Grays Harbor", None, "Grays Harbor County Hospital District 1"),
    (r"^hospital expansion", "Pend Oreille", None, "Pend Oreille County Hospital District 1"), (r"^public hospital district$", "Island", None, "Whidbey Island Public Hospital District"),
    (r"^(public )?hospital district$", None, None, "{} County Hospital District 1"),
    (r"^sno ?-? ?isle", None, "Snohomish", "Sno-Isle Library District"), (r"^king (co|county) rural library|^king county library|^rural king county library", None, "King", "King County Rural Library District"),
    (r"^(fort|ft\.?) vancouver", None, "Clark", "Fort Vancouver Regional Library District"), (r"^timberland", None, "Thurston", "Timberland Regional Library District"),
    (r"partial.*lib", "Cowlitz", None, "Cowlitz County Partial-County Rural Library District"), (r"partial.*lib", "Skagit", None, "Sedro-Woolley Rural Partial-County Library District"),
    (r"^svlcfa", None, "Spokane", "Spokane Valley Library Capital Facility Area"), (r"^(lks lib|lake stevens library)", None, "Snohomish", "Lake Stevens Library Capital Facility Area"),
    (r"^library (spo county|district)", "Spokane", None, "Spokane County Library District"), (r"^library district", "Stevens", None, "Stevens County Rural Library District"),
    (r"^library district", "Pend Oreille", None, "Pend Oreille County Library District"), (r"^(rural )?library( district)?( - \w)?$", None, None, "{} County Rural Library District"),
    (r"^(\w+ ?\w*) county$", None, None, None),
    (r"emergency med|^ems\b|^nc e", "Cowlitz", None, "Cowlitz County EMS District 1"), (r"emergency med|^ems\b", "Pacific", None, "Pacific County EMS District 1"),
    (r"emergency med|^ems\b", "Klickitat", None, "Klickitat County EMS District 1"), (r"emergency med|^ems\b", "Clark", None, "Clark County EMS District 1"),
    (r"emergency med|^ems\b", "Ferry", None, "Ferry County EMS District 1"), (r"^ems - rural", "Asotin", None, "Asotin County EMS District 2"),
    (r"^ems district (\d)", "Asotin", None, "Asotin County EMS District {n}"), (r"^bothell.* ems", None, "Snohomish", "Bothell EMS District"),
    (r"^methow valley ems", None, "Okanogan", "Methow Valley EMS District"),
    (r"^manson park", None, "Chelan", "Manson Park and Recreation District"), (r"^upper valley park", None, "Chelan", "Upper Valley Park and Recreation Service Area"),
    (r"^(sarc|metropolitan park 1|park/rec district metro)", "Clallam", None, "Clallam County Park and Recreation District 1"),
    (r"quillayute", "Clallam", None, "Quillayute Valley Park and Recreation District"), (r"^eastmont metro", None, "Douglas", "Eastmont Metropolitan Park District"),
    (r"pool district", "Columbia", None, "Columbia County Pool District"), (r"^north whidbey (park|pool)", None, "Island", "North Whidbey Pool, Park and Recreation District"),
    (r"^south whidbey park", None, "Island", "South Whidbey Park and Recreation District"), (r"^coyle", None, "Jefferson", "Coyle-Thorndyke Park and Recreation District"),
    (r"^brinnon park", None, "Jefferson", "Brinnon Park and Recreation District"), (r"^bainbridge island .*park", None, "Kitsap", "Bainbridge Island Metropolitan Park and Recreation District"),
    (r"^(port of|pt\.?) poulsbo", None, "Kitsap", "Port of Poulsbo"), (r"^park and recreation district$", "Kittitas", None, "Kittitas County Park and Recreation District"),
    (r"^anderson island park", None, "Pierce", "Anderson Island Park and Recreation District"), (r"tacoma", "Pierce", None, "Metropolitan Park District of Tacoma"),
    (r"^(key )?peninsula metro", None, "Pierce", None), (r"^lopez island park", None, "San Juan", "Lopez Island Park and Recreation District"),
    (r"^fidal[dg]o pool", None, "Skagit", "Fidalgo Pool and Fitness Center District"), (r"^skamania co\w*\.? metropolitan|^metropolitan park and rec", "Skamania", None, "Skamania County Metropolitan Park District"),
    (r"^lake spokane park", None, "Stevens", "Lake Spokane Park and Recreation District"), (r"^tanglewilde", None, "Thurston", "Tanglewilde Park and Recreation District"),
    (r"prsctt|^prescott joint", None, "Walla Walla", "Prescott Joint Park and Recreation District"), (r"^naches park", None, "Yakima", "Naches Park and Recreation District"),
    (r"^selah park", None, "Yakima", "Selah Park and Recreation Service Area"), (r"^vashon.*park", None, "King", "Vashon-Maury Island Park and Recreation District"),
    (r"^(ptba|public transportation ben)", "Spokane", None, "Spokane Transit Authority"), (r"^transportation benefit area", "Snohomish", None, "Community Transit"),
    (r"^c-?tran", None, "Clark", "C-Tran"), (r"^cta\b|^cowlitz transit", "Cowlitz", None, "Cowlitz Transit Authority"),
    (r"^lewis public trans", None, "Lewis", "Lewis Public Transportation Benefit Area"), (r"^transportation district 0k", "Okanogan", None, "Okanogan County Transit Authority"),
    (r"^(regional transp|sound ?transit)", None, "King", "Sound Transit"), (r"^port district", "Clallam", None, "Port of Port Angeles"),
    (r"^(?:grand coulee )?port district ?# ?(\d)", None, None, "{} County Port District {n}"), (r"^port district$", None, None, "{} County Port District"),
    (r"^port of bellingham", None, "Whatcom", "Port of Bellingham"), (r"^(?:metropolitan park district )?.*city of (colfax|pullman)", "Whitman", None, "{n} Metropolitan Park District"),
    (r"^public utility district$", None, None, "{} County Public Utility District"), (r"^port.*south whidbey", "Island", None, "Port of South Whidbey Island"),
    (r"^home valley", None, "Skamania", "Home Valley Water District"), (r"^sacheen", None, "Pend Oreille", "Sacheen Lake Water and Sewer District"),
    (r"^water district nb", None, "Pacific", "North Beach Water District"), (r"^eastsound sewer", None, "San Juan", "Eastsound Sewer and Water District"),
    (r"^flood control", "Columbia", None, "Columbia County Flood Control District"), (r"aquifer prot", "Spokane", None, "Spokane Aquifer Protection Area"),
    (r"^east bellevue", None, "King", "East Bellevue Community Municipal Corporation"), (r"^houghton", None, "King", "Houghton Community Municipal Corporation"),
]
WHO = [(re.compile(p, re.I), c, h, n) for p, c, h, n in WHO]
WORD = {"fire": "Fire", "cemetery": "Cemetery", "hospital": "Hospital", "park": "Park and Recreation"}
NUMBERED = {
    "fire": r"\b(?:fd|fire)(?![a-z])[^\d]{0,45}?0*(\d+)\b", "cemetery": r"\b(?:cemetery|cem|cd)\b[^\d]{0,20}?0*(\d+)\b",
    "hospital": r"\bhosp(?:ital)?\b[^\d]{0,20}?0*(\d+-?[a-z]?)\b", "park": r"\b(?:parks?|recreation(?:al)?|rec)\b[^\d]{0,24}?0*(\d+)\b"}


def district(name: str, kind: str, county: str) -> tuple[str, str]:
    """(home county, one spelling per district), so that a district's votes over the years carry one name.

    Numbered fire, hospital, cemetery and park districts become '<County> County <Kind> District N'."""
    s = re.sub(r"(?i)\b(local|special|general|potential|multiple year|single year|joint)\b *$|^proposition (no\. ?)?\d+( - term length of port commissioners)?( - | )|^proposed\s+", "", name)
    s = _say(re.sub(r"(?i)^(intent to )|\bintent to$", "", s.strip(" -,.\"")).strip(" -,.\""))
    for a, b in ((r"\bsjc\b", "San Juan County"), (r"\bdist\b\.?", "District"), (r"&|(?<= )/(?= )", "and"), (r" And ", " and "), (r"\bpk\b\.?", "Park"), (r"\bparks\b", "Park"),
                 (r"\brec\b\.?", "Recreation"), (r"^no\.? (?=whidbey)", "North "), (r"^so\.? (?=whidbey)", "South "), (r"of so (?=whidbey)", "of South "),
                 (r"\brfa\b", "Regional Fire Authority"), (r"\baurthority\b", "Authority"), (r"\s+", " ")):
        s = re.sub(a, b, s, flags=0 if a == " And " else re.I).strip()
    s = re.sub(r"(?i)^(.{6,}?)[\s\-,]+\1\b.*$", r"\1", s)                                    # the name printed twice
    home, short = county, re.sub(rf"(?i)^{re.escape(county)} (county|co\.?) (?=\w)", "", s)
    for rx, c, h, n in WHO:
        m = (rx.search(s) or rx.search(short)) if c is None or c == county else None
        if m:
            if n is None and re.fullmatch(r"(?i)[\w ]+ county", s):                             # only the county's name: add what kind of district it is
                what = {"fire": "Fire and Rescue", "other": "EMS District 1", "library": "Rural Library District", "hospital": "Hospital District"}.get(kind, "District")
                n = f"{county} County {what}"
            if n:
                return h or county, (n.replace("{n}", _say(m.group(1).upper())) if "{n}" in n else n).replace("{}", county)
            break
    m = ABROAD.search(s)
    if m and _say(m.group(1).upper()) in COUNTIES and (m.group(2) or s.lower().startswith("fire ")):
        home = _say(m.group(1).upper())
    s = re.sub(rf"(?i)^{re.escape(home)} (county|co\.?) ", "", s)
    if kind in NUMBERED and not re.search(r"(?i)regional|authority", s):
        m = re.search(NUMBERED[kind], s, re.I) or (re.search(r"(?i)\b(?:fire )?\w+ (\d+)$", s) if home != county else None)
        if m:
            return home, f"{home} County {WORD[kind]} District {m.group(1).upper().replace('-', '')}"
    if re.match(r"(?i)(water|road|transportation benefit|public utility|library|airport|mosquito( control)?) district\b", s):
        s = f"{home} County {s}"                                                                # "Water District No. 45" of King County
    return home, _say(re.sub(r"(?i)[\s,]*(district )?(no\.? ?|# ?)\d+$", "", s) if kind == "park" else s)


# ---------------------------------------------------------------- what the measure is and what share it needed
_ = re.IGNORECASE
TENTHS = (r"(?<![\d-])(one|two|three|four|five|1|2|3|4|5)[ -]?/?[ -]?(tenths?|10(ths?)?)\b(?!\d)|\b0?\.[1-9]\d* ?(%|of (one|1) percent)|"
          r"one[- ]quarter of (one|1) ?(%|percent)")
SALES = re.compile(r"sales ?(and|&|/|or)? ?/?(retail )?use|sales tax|" + TENTHS, _)
BOND = re.compile(r"\bbonds?\b|\bbond(ed)? (issue|debt)|\bindebtedness\b|general obligation", _)
TRANSIT = re.compile(r"sound transit|\brta\b|regional transportation investment|light[- ]rail|mass transit", _)
LID = re.compile(
    r"\blid\b|levy (rate )?(lift|reset|restor)|levies lift|\brestor(e|es|ing|ation)\b.{0,70}\b(levy|levies|tax)|84\.55\.050|"
    r"(increas|rais)\w* .{0,60}\b(regular|property tax)\b.{0,30}\b(levy|levies|tax|rate)|(levy|levies|property tax) (rate )?(increase|lift)|"
    r"increas\w* (in |of |to )?.{0,40}(levy|levies)\b|in excess of (the )?(levy |statutory )?limit|exceed\w* (the )?(levy |statutory )?limit|"
    r"maximum \d{4} levy rate|levy rate proposition|property tax (rate$|limit increase)", _)
LID_TEXT = re.compile(
    r"84\.55|\blid\b|limit factor|(base|basis) for (computing|the purpose|subsequent|future)|used (for the purpose of computing|to compute) the limit|"
    r"(establish|set|restor|maintain|increas|re-?authoriz|authoriz|reset)\w* ([\w’'-]+ ){0,5}?regular property tax|exceed the (1%|one percent)|"
    r"increas\w* .{0,60}regular (property )?(tax )?lev|increases the levy from|(used to|to|for) (compute|computing|calculate|calculating) .{0,20}(limit|subsequent lev|annual increase)|"
    r"levy limitations|increases? the (city|town|county|district)[’']?s? current property tax levy", _)
LID_SURE = re.compile(r"84\.55|\blid\b|limit factor|levy limit|(1|one) ?(%|percent) (limit|annual|increase)|annual increases|to compute|for computing|for calculating|"
                      r"\brestor|\bincreas\w* (the|its|the district[’']s|the city[’']s) .{0,60}lev|for the purpose of computing", _)
EXCESS_TEXT = re.compile(
    r"excess (\w+ ){0,3}(tax|taxes|levy|levies)\b|in excess of (the constitutional|and in addition|its regular|the regular)|in ad\w*tion to (its|the|any) reg?u?lar|"
    r"special (property |levy |\(excess\) |one[- ]year )?(tax|levy)\b|one[- ]year (special |excess )?levy|following additional tax|84\.52\.052|84\.52\.130", _)
EMS = re.compile(r"\bems\b|\bemt\b|emergency (car|medical|med\b|transport|and ambulance)|medic (one|1)\b|ambulance|paramedic|84\.52\.069|"
                 r"(advanced|basic) life support|proposition 911|\bemc\b|\bemp levy", _)
LEVY = re.compile(r"\blev(y|ies|yy)\b|property tax|excess tax|special tax|\bM ?& ?O\b|tax (measure|proposal|proposition|request)", _)
EXCESS = re.compile(
    r"excess|special (\w+ ){0,3}(levy|levies|tax)\b|\b(maint\w*|mintenance|m) ?(,|and|&|/) ?(the )?(operat\w*|o)\b|"
    r"\boperat\w* ?(,|and|&|/) ?(the )?(\w+ )?maint\w*|additional tax|\b(one|two|three|four|1|2|3|4)( ?\(\d\))?[- ]years?\b.{0,40}(levy|tax|maint|operat)|"
    r"single[- ]year|levy.{0,30}\b(one|1)[- ]year", _)
BENEFIT = re.compile(r"benefit charge", _)
RENEW = re.compile(
    r"\brenew(al|ing|s|ed)?\b|re-?authori[sz]|\bre-?establish|\bcontinu(e|es|ing|ance|ation|ed)\b(?! (education|for (six|ten|\d+|each|a period)|in each|through|each|until|thereafter))|\bexpir(ing|es|ed)|\bexten(d|sion|ding)\b|"
    r"replac\w*( of)?( an?| the| its)?( \w+){0,7} lev(y|ies|yy)|\breplacement (m ?& ?o|maint|operat|educ|school|ems|emerg|capital|tech|enrich|"
    r"epo|property|levy|fire|special)|existing.{0,40}(levy|tax)|(epo|m&o|enrichment|levy|levies) replacement|in (the )?place of (the|an) (current|existing)", _)
OTHER_TAX = re.compile(
    r"vehicle (license )?fee|car tab|utility tax|real estate excise|gross receipts|business (and|&) occupation|\bb ?& ?o tax|hotel|motel|"
    r"lodging|admission|fuel tax|gas tax|parking tax|user (charge|fee)|excise tax|head tax|payroll|soda|aquifer protection|\d% utility|earnings tax|occupation(al)? tax", _)
GOVERN = re.compile(
    r"\b(annex|enlarge|charter|formation|forming\b|form of gov|council[- /]manager|mayor|merg(e|er|ing)\b|consolidat|incorporat|disincorporat|creat(e|ing|ion)\b|"
    r"establish(ing|ment)?\b|dissol|withdraw|commissioners?\b|directors?\b|council (members|districts|wards|position)|districting|city manager|term limit|ranked|"
    r"instant run|elected|number of|reapportion|boundar|county seat|public utility district|(local )?power authorization|electric facilit|"
    r"classification|plan of government|bill of rights|salary commission|unification)", _)
GOVERN_TEXT = re.compile(
    r"\bannexed (in)?to\b|be annexed|form of government|(members|commissioners)\b.{0,60}\b(in|de)creased|\bincreased from three|district be (established|formed|created)|\bbe formed pursuant to|"
    r"(creates|formation of|creation of|create) (the|a) |charter be amended|amend\w* .{0,30}charter|council position|be (dissolved|merged)|home rule charter|freeholders|(would|to) dissolve |district[s’']* be (dissolved|merged)|dissol\w+ (of|and) .{0,40}(district|reapportion)|"
    r"be enlarged|electric facilities|sewage systems|electoral districts|commissioner[- ]at[- ]large|candidates .{0,40}(primary|elections)", _)
JOIN = re.compile(r"\b(annex|merg(e|er|ing)\b|creat(e|ing|ion)\b|formation|forming\b|charter|establishment)", _)
ALCOHOL = re.compile(r"liquor|alcohol|spirits|taverns?", _)
CANNABIS = re.compile(r"marijuana|cannabis", _)
LAND = re.compile(r"zoning|growth management|land use|comprehensive plan|building height|shoreline (master|manage)|rezon|moratorium|density", _)
FIRE_AND_EMS = re.compile(r"\b(fire|police)( protection| prevention| suppression| facilit\w+| services)?(,| and| ?/| ?&)( \w+,?){0,3} ?(emergency|ems\b)|"
                          r"emergency medical( services)?(,| and) (fire|police)", _)


def classify(t: str, body: str, gov: str, kind: str | None, day: str, school_kind: str | None = None, who: str = "", label: str = "") -> tuple:
    """(mechanism, percent needed, rule name). t: title words; body: full ballot text where the voters' guide has it; label: the yes answer.

    The rule names are kept so that every rule can be tested against results. A share of None means the words do not settle it.
    """
    body = re.sub(r"(?i)shall not be construed to authorize an excess levy", "", body)
    if body and len(body) < 160:                                                                  # so short that it is a title too
        t = f"{t} {body}"
    both = f"{t} {body}"
    school = gov == "school_district"
    has = lambda pattern, where=t: re.search(pattern, where, _) is not None
    if school_kind == "bond":
        return "bond", 60.0, "school bond (school office)"
    if school_kind:
        return "property_tax", 60.0 if day <= "20071106" else 50.0, "school levy (school office)"
    if has(r"\badvisory\b") or has(r"advisory (vote|only|measure|ballot|proposition)|non-?binding", body):
        return None, None, "advisory"
    if (has(r"charter amendment|amend\w* (to )?((the|of|city|county) )*charter") or has(r"^.{0,60}charter amendment", body)) and not LEVY.search(t):
        return "governance", 50.0, "governance"                                                   # whatever it is about: bonds, recalls, a jail
    if has(r"\brecall\b"):
        return None, None, "recall"
    if ALCOHOL.search(t):
        return "alcohol", 50.0, "liquor"
    if CANNABIS.search(both):
        return "cannabis", 50.0, "cannabis"
    if has(r"capital facilit\w* area", f"{who} {both}") and has(r"\bcreat|\bform|\bestablish|prop(osition)?( no\.?)? 1\b") and not BOND.search(t):
        return "governance", 60.0 if day >= "20200611" else 50.0, "library capital facility area"
    if kind == "port" and has(r"industrial development|multi-? ?year levy", both) and LEVY.search(both) and not BOND.search(t):
        return "property_tax", 50.0, "port multi-year levy"                                       # RCW 53.36.160: "a majority of the voters"
    if has(r"annex") and has(r"assum\w* .{0,40}indebtedness") and gov == "municipality":
        return "governance", 60.0, "annexation with a share of the city's debts"                   # RCW 35A.14.085
    if BOND.search(t) and not has(r"levy lid lift") or has(r"capital facilit\w* area.{0,20}prop(osition)?( no\.?)? 2\b", f"{who} {t}"):
        return "bond", 60.0, "bond"
    if school:
        if has(r"\b(dissol|reapportion|director|consolidat|transfer of terr|annex|merg(e|er)\b|redistrict|unification)") and not LEVY.search(t):
            return "governance", 50.0, "school districts and boards"
        if has(r"general obligation bond", body) and not LEVY.search(t):
            return "bond", 60.0, "bond"
        if has(r"director[s’']* districts", body) and not LEVY.search(both):
            return "governance", 50.0, "school districts and boards"
        if LEVY.search(both) or has(r"enrichment|educational|maint|technolog|capital|safety|improvement|epo\b"):
            return "property_tax", 60.0 if day <= "20071106" else 50.0, "school levy"
        if re.search("levy", label, _):                                                             # none of 434 known school bonds is answered "Levy yes"
            return "property_tax", 60.0 if day <= "20071106" else 50.0, "school levy (answer says levy)"
        if re.search("approv", label, _):                                                           # 434 of 449 school measures answered "Approved" are bonds
            return "bond", 60.0, "school bond (answers are approved, rejected)"
        return None, None, "school, kind not stated"
    if BENEFIT.search(body) and has(r"\b(creat\w+|form\w*) (the |a )?([\w-]+ ){0,4}(regional fire|fire (protection )?(service )?authority)", body) and not LID.search(t):
        charge = not has(r"benefit charges.{0,60}only upon future", body)
        return "governance", 60.0 if charge else 50.0, "fire authority" + (" with benefit charge" if charge else "")
    if BENEFIT.search(t) or (BENEFIT.search(body) and not JOIN.search(t) and not LID.search(t)):
        renewal = bool(RENEW.search(both))
        since = "20170505" if has(r"regional|authority|\brfa\b", f"{who} {both}") else "20130728"
        if has(r"permanent", both):
            return "other_tax", 60.0, "benefit charge, permanent"
        return "other_tax", 50.0 if renewal and day >= since else 60.0, "benefit charge " + ("renewal" if renewal else "first")
    if TRANSIT.search(f"{who} {t}"):
        return ("sales_tax" if day == "20081104" else "other_tax"), 50.0, "regional transit taxes"
    if has(r"real estate excise"):
        return "other_tax", 50.0, "other tax or fee"
    if SALES.search(t) or (has(r"sales ?(and|&|/|or)? ?/?(retail )?use|sales tax", body) and not has(r"\blev(y|ies)\b|property tax|excess tax|M ?& ?O")):
        return "sales_tax", 50.0, "sales tax"
    if gov == "county" and has(r"juvenile (detention|justice)|emergency communication|\b(e-?)?911\b|jail|correction") and not LEVY.search(t):
        return "sales_tax", 50.0, "sales tax"
    if OTHER_TAX.search(t) or (has(r"motor vehicle fuel|payroll expense|tax on electric", body) and not has(r"\blev(y|ies)\b|property tax")) or \
            (has(r"increase in vehicle fee|(impose|authorize) an? (\S+ ){0,3}vehicle (license )?fee", body) and not SALES.search(both)):
        return "other_tax", 50.0, "other tax or fee"
    if re.match(r"for .*\bdistrict|yes for the fo", label, _) and not LEVY.search(both):            # answers "For ... District", "YES for the Formation"
        return "governance", 60.0 if kind == "fire" else 50.0, "new district"
    if has(r"benefit assessment") and not JOIN.search(t.split("Proposition")[-1]):
        return "other_tax", 50.0, "other tax or fee"
    if GOVERN.search(t) and not (LEVY.search(t) and (not JOIN.search(t) or has(r"\blevy (for|to)\b"))):
        if has(r"regional fire|fire (protection )?(service )?authority|\brfa\b", both) and has(r"\bcreat|\bform"):
            charge = bool(BENEFIT.search(both)) and not has(r"benefit charges.{0,60}only upon future", body)
            return "governance", 60.0 if charge else 50.0, "fire authority" + (" with benefit charge" if charge else "")
        if kind == "fire" and has(r"\bformation|\bcreation of .*fire (protection )?district"):
            return "governance", 60.0, "new fire district"
        return "governance", 50.0, "governance"

    if has(r"\b(issue|issuance of|issuing|authoriz\w*|in|of) ([\w,$.’'-]+ ){0,14}?((general|limited|unlimited)[- ](tax )?(general )?obligation )?bonds\b.{0,220}(mature|maturing|matur|repay|levy|payable|finance|principal|retire)|bonds (maturing|payable|to be repaid)", body) and \
            not LID.search(t) and not has(r"\blev(y|ies)\b|M ?& ?O"):
        return "bond", 60.0, "bond"

    # property taxes other than school levies and bonds
    excess, lid = bool(EXCESS_TEXT.search(body)), bool(LID_TEXT.search(body))
    own_park_levy = kind == "park" and not has(r"metropolitan|\bmpd\b", f"{who} {both}")           # these have no standing levy to lift
    t = re.sub(r"(?i)\bdba [^,]+,", "", t)
    ems_law = has(r"84\.52\.069|consecutive years|period of (six|ten) .{0,12}years|additional (six|ten) years|permanent|each year thereafter", body)    # the marks of the special EMS levy
    sure = bool(LID_SURE.search(body))                                                            # "authorized to impose regular property tax levies" alone is no lid lift
    if EMS.search(t) or has(r"84\.52\.069", body) or (EMS.search(body) and ems_law and not sure):
        long = has(r"\b(six|ten)\b ?(\(\w+\) ?)?(consecutive )?years", body) and not excess              # only the special EMS levy runs that long
        if (EXCESS.search(t) and not has(r"\blid\b") and not long) or (excess and not ems_law and not lid):
            return "property_tax", 60.0, "EMS excess levy"
        raised = sure and has(r"increas|restor|lift", body) and not has(r"84\.52\.069|impose|consecutive|period of (six|ten)", body)    # an EMS levy that already exists goes back up
        if raised or (LID.search(t) and (sure or not ems_law or has(r"\blid\b"))) or (lid and not ems_law) or \
                (FIRE_AND_EMS.search(t) and not ems_law and not has(r"\b(six|ten|6|10)[- ]year")):
            return "levy_limit_override", 50.0, "levy lid lift" if raised or LID.search(t) or lid else "levy for fire and EMS"
        if LEVY.search(both) or has(r"proposition") or not GOVERN.search(t):
            return ("property_tax", *_ems(both, day))
    if LID.search(t) and not (own_park_levy and not has(r"\blid\b")):
        return "levy_limit_override", 50.0, "levy lid lift"
    if EXCESS.search(t) and has(r"\bregular\b") and not has(r"excess|special|additional", both) and not own_park_levy:
        return "levy_limit_override", 50.0, "regular levy (lid lift)"
    if EXCESS.search(t) and not (lid and not excess):
        return "property_tax", 60.0, "excess levy"
    if own_park_levy and has(r"regular (property )?(tax )?lev|(six|6)[- ]year|consecutive years|\btax\b.{0,200}\b(be levied|assessed valuation)\b", both):
        return "property_tax", 60.0, "park district levy"
    if body:
        if lid and not has(r"excess (property )?(tax|levy)", body):
            return "levy_limit_override", 50.0, "levy lid lift"
        if excess:
            return "property_tax", 60.0, "excess levy"
        if BOND.search(body):
            return "bond", 60.0, "bond"
        if GOVERN_TEXT.search(body) and not LEVY.search(t):
            return "governance", 60.0 if has(r"fire protection district.{0,60}(established|formed|created)", body) else 50.0, "governance"
        if has(r"airport", f"{who} {both}") and LEVY.search(both):
            return "property_tax", 50.0, "airport district levy"
        if kind == "cemetery" and LEVY.search(body):
            return "property_tax", 60.0, "cemetery district levy"
    if has(r"sales tax|transportation (improvement|benefit)|\btbd\b", both):
        return "sales_tax", 50.0, "sales tax"
    if LAND.search(t):
        return "land_use", 50.0, "land use"
    if LEVY.search(t):
        if has(r"regular (property|tax|six)|permanent|mainten\w* of (existing|regular|current)|authoriz\w*( \w+){0,3} (real )?property tax|levy rate|prorat") or \
                (kind == "fire" and has(r"property tax lev|fire (protection|facilit|and|dep)")):
            return "levy_limit_override", 50.0, "regular levy (lid lift)"
        if kind in ("park", "water_sewer"):                                                       # any property tax they ask for needs 60%
            return "property_tax", 60.0, f"{kind.split('_')[0]} district levy"
        if kind == "other" and EMS.search(who):
            return ("property_tax", *_ems(both, day))
        return "property_tax", None, "levy, kind not stated"
    if has(r"initiative|referend|charter|ordinance|fireworks|fluorid|camera|shall |whether|eminent domain"):
        return "other", 50.0, "initiative, referendum or policy"
    if has(r"metropolitan park district|regional fire authority|city limits|change of name|name change|change the name|independent candidates|freeholder|"
           r"municipal corporation|partisan|petition|sale of natural gas"):
        return "governance", 50.0, "governance"
    if kind == "other" and EMS.search(who):                                                       # an emergency medical district asks for nothing else
        return ("property_tax", *_ems(both, day))
    return None, None, "not stated"


def _ems(words: str, day: str) -> tuple:
    """Emergency medical levies, RCW 84.52.069: 60% for a first or permanent levy; since 7 June 2012 a majority renews one."""
    years = re.search(r"\b(for|of) (each of )?(the )?(next )?(six|ten|6|10)( ?\(\d+\))? ?(consecutive|years?\b)|six[- ]year ems (replacement|renewal)", words, _)
    if re.search(r"\bpermanent|each year thereafter|without (a )?(time|expiration)", words, _) and not years:
        return 60.0, "EMS permanent levy"
    if day < "20120607":
        return 60.0, "EMS levy before June 2012"
    if RENEW.search(words):
        return 50.0, "EMS renewal"
    if re.search(r"\b(to establish|establishing|initial|new) (an? )?(new )?(ems|emergency medical)", words, _):
        return 60.0, "EMS first levy"
    return None, "EMS levy, first or renewal not stated"


# ---------------------------------------------------------------- schools: the state school office's own results
OSPI_DAYS = {"2015": "0210 0428 0804 1103", "2016": "0209 0426 0802 1108", "2017": "0214 0425 0801 1107",
             "2018": "0213 0424 0807 1106", "2019": "0212 0423 0806 1105"}
SHEET = {"M&O": "enrichment", "Bonds": "bond", "Capital": "capital", "Transp.": "transport"}
SORT = {"BO": "bond", "ENRICH": "enrichment", "EPO": "enrichment", "CP": "capital", "TVF": "transport", "TRANS": "transport"}


def ospi() -> pd.DataFrame:
    """One row per school levy or bond: day, district code, kind, percent yes, official result, amount. 2015-21, 2024-26."""
    n = lambda v: pd.to_numeric(pd.Series([v]), errors="coerce").iloc[0]
    out = []
    for f in sorted((DIR / "ospi").glob("*.xlsx")):
        old = re.match(r"(feb|apr|aug|nov)\w*?-?unoff\w+?-?(20\d\d)", f.stem)
        for sheet, d in pd.read_excel(f, sheet_name=None, header=None, dtype=object).items():
            if old and sheet.strip() in SHEET:                                  # 2015-2019: one sheet per kind, one row per measure
                y = old.group(2)
                day = y + OSPI_DAYS[y].split()[["feb", "apr", "aug", "nov"].index(old.group(1))]
                for r in d.reindex(columns=range(8)).itertuples(index=False):
                    if re.fullmatch(r"\d{4,5}(\.0)?", str(r[0]).strip()) and isinstance(r[1], str):
                        won, lost, pct, a, b = map(n, (r[2], r[3], r[4], r[5], r[6]))
                        amt = [v for v in (a, b) if v > 0]
                        out.append((day, str(r[0]).strip().split(".")[0].zfill(5), r[1].strip(), SHEET[sheet.strip()], pct, won > 0 if (won > 0) != (lost > 0) else None,
                                    amt[0] if amt else None, 0, f"{f.name} {sheet}"))
            elif not old and len(d) > 1 and "District" in list(d.iloc[0]):       # 2020 on: one row per measure and collection year
                d.columns = [str(c).strip() for c in d.iloc[0]]
                for r in d.iloc[1:].to_dict("records"):
                    if not isinstance(r["District"], str):
                        continue
                    a, b = n(r["Pass"]), n(r["Fail"])
                    res = {"P": True, "F": False}.get(str(r.get("Pass/Fail")).strip().upper()[:1])
                    if res is None and (a > 0) != (b > 0):
                        res = bool(a > 0)
                    day = pd.to_datetime(r["Election Date"], errors="coerce")
                    day = "20251104" if f.name.startswith("november2025") else ("" if pd.isna(day) else f"{day:%Y%m%d}")
                    out.append((day, str(r["CCDDD"]).split(".")[0].zfill(5), r["District"].strip(), SORT.get(str(r["Election Type"]).strip().upper()), n(r["Percent"]), res,
                                a if a > 0 else (b if b > 0 else None), n(r["Year"]), f"{f.name} {sheet}"))
    o = pd.DataFrame(out, columns=["day", "code", "district", "kind", "pct", "won", "amount", "year", "file"])
    o["pct"] = o["pct"].where(o["pct"] > 1, o["pct"] * 100).round(2)
    o = o.sort_values(["day", "code", "kind", "year"], kind="stable")
    return o.groupby(["day", "code", "kind", "pct"], dropna=False, sort=False).agg(
        district=("district", "first"), won=("won", "first"), amount=("amount", "first"), years=("year", "size"), file=("file", "first")).reset_index()


def school_codes(o: pd.DataFrame) -> dict:
    """District code -> plain name, from the state school office's own spellings."""
    clean = lambda s: re.sub(r"(?i)\s*\(.*$|\s+prop \d.*$|\s+(consolidated )?(school district|sd|public schools|school dist)\b.*$", "", s).strip()
    names = defaultdict(Counter)
    for c, d, day in zip(o["code"], o["district"], o["day"]):
        if re.fullmatch(r"[0-3]\d{4}", c):
            names[c][clean(d)] += 5 if "School District" in d else 1            # the newer files spell more carefully
    fix = {"24105": "Okanogan", "20405": "White Salmon Valley", "27001": "Steilacoom Historical", "27019": "Carbonado"}
    out = {c: fix.get(c, k.most_common(1)[0][0]) for c, k in names.items()}
    out.update({"28010": "Shaw Island", "30031": "Mill A", "04069": "Stehekin", "11054": "Star", "07035": "Starbuck"})
    return out


_DROP = set("school schools district districts dist sch sd s d no number consolidated cons public community historical joint j the of sc di local and l".split())


def _core(s: str) -> list[str]:
    s = re.sub(r"(?<=[a-z])(?=[A-Z][a-z]+ ?District)", " ", s).lower()                    # "Pe EllSchool District"
    s = re.sub(r"\bmount\b", "mt", re.sub(r"\bsaint\b", "st", re.sub(r"[-/&.,]", " ", s)))
    w = [x for x in re.sub(r"[^a-z ]", "", s).split() if x not in _DROP]
    return ["north"] + w[1:] if len(w) > 1 and w[0] == "n" else w


def school(name: str, county: str, codes: dict) -> str | None:
    """District code for a results-file name such as 'SD 179 NINE MILE FALLS', 'Sch Dist 5 - Aberdeen' or 'SCHOOL DISTRICT 050'."""
    from rapidfuzz import fuzz
    if re.match(r"(?i)burbank", name):
        return "36400"                                                                      # Burbank is where Columbia district 400 has its schools
    core = _core(name)
    home = f"{COUNTIES.index(county) + 1:02d}"
    nums = {int(x) for x in re.findall(r"\d+", name)}
    best = []
    for c, n in codes.items():
        k = _core(n)
        s = fuzz.ratio(" ".join(core), " ".join(k)) if core else 0
        if core and (set(core) <= set(k) or set(k) <= set(core)):                          # "Quinault" for Lake Quinault, "Burlington" for Burlington-Edison
            s = max(s, 90)
        best.append((s + 6 * (int(c[2:]) in nums) + 4 * (c[:2] == home), c))
    best.sort(reverse=True)
    if best[0][0] >= 88 and best[0][0] - best[1][0] >= 3:
        return best[0][1]
    own = [c for c in codes if c[:2] == home and int(c[2:]) in nums]                       # only a number: the county's own district of that number
    return own[0] if len(own) == 1 and (not core or best[0][0] < 60) else None


# ---------------------------------------------------------------- putting one measure's counties, ballot text and school record together
squash = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())


def page_facts() -> tuple[dict, dict]:
    """From the county result pages: the race number that counties share, and each county's voter turnout that day."""
    ids, turnout = {}, {}
    for f in sorted((DIR / "county_pages").glob("*.html")):
        day, sl = f.stem.split("_")
        s = open(f, encoding="utf-8", errors="replace").read()
        m = re.search(r"Voter Turnout\s*(?:<[^>]*>\s*)*([\d.]+) ?%", s)
        turnout[day, sl] = float(m.group(1)) if m else np.nan
        for m in re.finditer(r'(?:<a name="(\d+)"></a>)?\s*<table>\s*<tr class="RaceName">(.*?)</table>', s, re.S):
            b = m.group(2)
            votes = tuple(sorted(int(v.replace(",", "")) for v in re.findall(r'class="CandidateVotes">([\d,]+)<', b)))
            if len(votes) == 2:
                race = text(re.search(r'id="FormatName"[^>]*>(.*?)</div>', b, re.S).group(1))
                num = m.group(1) or next(iter(re.findall(r"(?:Breakdown|Precincts)-(\d+)\.html", b)), None)
                ids[day, sl, squash(race), votes] = (num, "Multi-county race" in b)
    return ids, turnout


# Lewis County's votes of February 2026 never reached the state ("0 of 25 precincts"); this is the certified count reported by The Chronicle
# (chronline.com ...,396950), which gives the same 42 to 70 for the Thurston part as the state file. No counts were found for Boistfort and Onalaska.
LATE = {("20260210", "Lewis", "CENTRALIA SCHOOL DISTRICT NO. 401"): (2551, 2507)}


def rows_2026() -> pd.DataFrame:
    """2026 came in a new system: totals for shared races at state level, everything else by county."""
    out = []
    for f in sorted((DIR / "json").glob("*.json")):
        j = json.load(open(f, encoding="utf-8"))
        local = defaultdict(list)
        for loc in j["localResults"]:
            for b in loc["ballotItems"]:
                if b["contestType"] == "BallotMeasure":
                    s = _sides([(text(o["name"]), int(o["voteCount"] or 0)) for o in b["ballotOptions"]])
                    for (d, c, n), votes in LATE.items():
                        if d == f.stem and loc["name"] == c + " County" and b["name"].startswith(n) and not b["precinctsReporting"]:
                            s = (*votes, *s[2:])
                    if s and not re.match(r"(Initiative Measure|Referendum Measure|Senate Joint|House Joint|Engrossed|Advisory)", text(b["name"])):
                        local[str(b["id"])].append((f.stem, loc["name"].replace(" County", ""), text(b["name"]), "", *s, f"{f.name} item {b['id']}"))
        shared = {str(b["id"]) for b in j["results"]["ballotItems"]}
        for k, v in local.items():
            out += [(*r, k, k in shared) for r in v]
    return pd.DataFrame(out, columns=["day", "county", "race", "jur", "yes", "no", "label", "ref", "num", "multi"])


def guide() -> dict:
    """The state's online voters' guide, November 2019 on: {measure number: record with ballot text}. Contact details are not kept."""
    out = {}
    for f in (DIR / "guide" / "measures").glob("*.json"):
        r = json.load(open(f, encoding="utf-8"))
        out[f.stem] = {k: text(r.get(k)) for k in ("MeasureName", "ShortDescription", "BallotTitle", "Jurisdiction", "JurisdictionID", "CountyDisplay", "ElectionID")}
    return out


OLD_DAYS = {"23": "20080422", "24": "20080520", "25": "20080819", "26": "20081104", "27": "20090203", "28": "20090310",
            "29": "20090428", "30": "20090519", "31": "20090818", "32": "20091103", "33": "20100209", "34": "20100427", "36": "20100817", "37": "20101102",
            "38": "20110208", "39": "20110426", "40": "20110517", "41": "20110816", "42": "20111108", "43": "20120214", "44": "20120417", "45": "20120807", "46": "20121106", "47": "20130212",
            "48": "20130423", "49": "20130806", "50": "20131105", "51": "20140211", "52": "20140422", "53": "20140805", "54": "20141104", "55": "20150210",
            "56": "20150428", "57": "20150804", "58": "20151103", "59": "20160209", "60": "20160426", "62": "20160802", "63": "20161108", "64": "20170214",
            "65": "20170425", "66": "20170801", "67": "20171107", "68": "20180213", "69": "20180424", "70": "20180807", "71": "20181106",
            "72": "20190212", "73": "20190423", "74": "20190806"}
CODES = dict(zip("AD AS BE CH CM CR CU CZ DG FE FR GA GR GY IS JE KI KP KS KT LE LI MA OK PA PE PI SJ SK SM SN SP ST TH WK WL WM WT YA".split(), COUNTIES))


def old_guide() -> dict:
    """The state's earlier online guide, April 2008 to August 2019: same shape as guide()."""
    out = {}
    for f in sorted((DIR / "guide_old" / "lists").glob("*.html")):
        e, c = f.stem.split("_")
        if e not in OLD_DAYS:
            continue
        for part in re.split(r'<div class="TreeLevel1">', open(f, encoding="utf-8", errors="replace").read())[1:]:
            head = text(part.split("</div>")[0])
            if NOT_LOCAL.search(head) or re.match(r"Proposed Amendments? to the (State )?Constitution", head):
                continue
            for i, name, short in re.findall(r"fnGetMeasureDetail\('(\d+)'\).*?<strong>(.*?)</strong>(.*?)</a>", part, re.S):
                r = out.setdefault("old" + i, {"MeasureName": text(name), "ShortDescription": text(short), "Jurisdiction": head, "JurisdictionID": "", "CountyDisplay": "",
                                               "ElectionID": "old" + e, "BallotTitle": "", "day": OLD_DAYS[e]})
                r["CountyDisplay"] += f"{CODES[c]}, "
    for f in (DIR / "guide_old" / "measures").glob("*.json"):
        if "old" + f.stem in out:
            out["old" + f.stem]["BallotTitle"] = text(json.load(open(f, encoding="utf-8"))["ballot"])
    out["old104325"]["BallotTitle"] = re.sub(r"\$ ?[\d.,]+", "$", out["old104325"]["BallotTitle"])          # Tekoa's page shows the question of Endicott's park district
    return out


ASKS = re.compile(r",? ?\b((?:advisory |proposed |king county |alternative )*(?:charter amend|prop\b|proposition|initiative|referendum|advisory (?:vote|measure|ballot)|ordinance|resolution|measure)\b.*)", re.I)


def king_guide() -> dict:
    """King County's own pages on each measure, November 2008 on: ballot text and, uniquely, the share the county says it needs."""
    month = {m: i for i, m in enumerate("january february march april may june july august september october november december".split(), 1)}
    days = sorted({f.stem for f in (DIR / "allcounties").glob("*.csv")} | {f.stem for f in (DIR / "json").glob("*.json")})
    cut = lambda s: re.split(r" Yes No\b| Approved Rejected\b|Complete text of measure|Requirements for measure passage| Levy,? ?Yes | For [a-z ]+ Against |Explanatory statement|Statement in favor", s)[0]
    out = {}

    def add(cid, day, who, title, body, need):
        if not re.search(r"(?i)recall|^state ", f"{title} {who}"):
            out["king" + cid] = {"MeasureName": title, "ShortDescription": "", "Jurisdiction": who, "JurisdictionID": "", "CountyDisplay": "King, ", "ElectionID": "king",
                                 "BallotTitle": body, "day": day, "need": wa_lists.share(need), "least": wa_lists.least(need)}
    for f in sorted((KING / "measures").glob("*.json")):                        # the current site: 2016 on
        r = json.load(open(f, encoding="utf-8"))
        w = r["election"].lower()                                                # "April 23, 2024 Special Election", "PRIMARY 2025"
        n = next((v for k, v in month.items() if k in w), None) or (8 if "primary" in w else 11 if "general" in w else None)
        day = [d for d in days if n and d.startswith(f"{re.search(r'20[0-9][0-9]', w).group()}{n:02d}")]
        if day:
            title = text(r["title"])
            add(r["cid"], day[0], text(r["who"]), title, re.sub(r"^.{0,60}?" + re.escape(title), "", cut(text(r["text"]))).strip(), text(r["need"]))
    label = {x["cid"]: x["label"] for x in json.load(open(KING / "index.json", encoding="utf-8"))}
    for f in sorted((KING / "measures_old").glob("*.json")):                    # single pages, listed by number: who, title and text run together
        r = json.load(open(f, encoding="utf-8"))
        cid, t = str(r["cid"]), cut(text(r["text"]))
        whole = label.get(cid, "")
        k = len(squash(whole))
        end = next((i for i in range(len(t) + 1) if len(squash(t[:i])) >= k), 0) if whole else 0
        m = ASKS.search(whole if whole else t[:220], 3)
        if not m:
            continue
        w = whole if whole else t[:220]
        title = re.sub(r"^((?:\w+ ){0,2}\w+ No\. ?\w+), ", r"\1 ", m.group(1)) if whole else m.group(1)
        body = t[end:].strip(" .") if whole and squash(t[:end]) == squash(whole) else (t[m.start():].strip(" ,") if not whole else t)
        add(cid, f"{pd.to_datetime(r['day']):%Y%m%d}", w[:m.start()].strip(" ,"), title, body, text(r["need"]))
    return out


def _guide_for(day: str, num, race: str, county: str, g: dict, by_day: dict, who=(None, None), whose=None):
    """The guide's record of a measure. The results site adds 30000 to the guide's numbers (40000 in November 2019); the newest system uses them as they are.
    Without a number the names must agree, digits included, so that Proposition 1 never takes the text of Proposition 2, and the
    governments must not differ: two school levies on one day often have the same title but for the district's name."""
    if num and str(num).isdigit() and day >= "20191105":
        for k in (str(int(num) - (40000 if day == "20191105" else 30000)), str(num)):
            if k in g and g[k]["day"] == day:                  # 2,678 pairs share number and day; the 60 least alike were read and all belong together
                return k
    digits = sorted(re.findall(r"\d+", race))
    c = []
    for k, r in by_day.get((day, county), []):
        if day < "2020" and not any(sorted(re.findall(r"\d+", w)) == digits for w in _names(r)):
            continue
        if whose and who[0]:
            other = whose(r, county)
            if clash(who, other):
                if _alike(race, r) >= 88:
                    REFUSED.append((day, county, race[:70], who[1], other[1]))
                continue
        c.append((_alike(race, r), k))
    c.sort(reverse=True)
    return c[0][1] if c and c[0][0] >= 88 and (len(c) == 1 or c[0][0] - c[1][0] >= 3) else None


REFUSED = []                                                    # look-alike titles of different governments, kept for inspection


def clash(a: tuple, b: tuple) -> bool:
    """Two governments, each (type, name, school code), that cannot be the same one: other type, code, number or quite another name."""
    from rapidfuzz import fuzz
    if not a[0] or not b[0]:
        return False
    if a[0] != b[0]:
        return True
    if a[2] and b[2]:
        return a[2] != b[2]
    m, n = (sorted(re.findall(r"\d+", x[1])) for x in (a, b))
    if m and n and m != n:
        return True
    x, y = (" ".join(re.sub(r"(?i)\b(school|district|dist|sd|sch|no|county|fire|protection|rescue|and)\b|[^a-z ]", " ", v[1].lower()).split()) for v in (a, b))
    return bool(x and y) and fuzz.token_set_ratio(x, y) < 85


def _names(r: dict) -> list[str]:
    a, b, c = r["Jurisdiction"], r["MeasureName"], r["ShortDescription"]
    return [f"{a} {b}", b, f"{a} {b} {c}", f"{b} {c}", f"{a} {b} {b}"]


def _alike(race: str, r: dict) -> float:
    from rapidfuzz import fuzz
    a = squash(race)
    return max([fuzz.ratio(a, squash(w)) for w in _names(r)] + [fuzz.partial_ratio(a, squash(r["Jurisdiction"] + r["MeasureName"])) * 0.9])


GUIDE_DAYS = {"566": "20191105", "862": "20200211", "864": "20200428", "865": "20200804", "866": "20201103", "868": "20210209", "869": "20210427", "870": "20210803",
              "871": "20211102", "874": "20220208", "875": "20220426", "876": "20220802", "877": "20221108", "880": "20230214", "881": "20230425",
              "882": "20230801", "883": "20231107", "885": "20240213", "887": "20240423", "888": "20240806", "889": "20241105", "891": "20250211",
              "892": "20250422", "893": "20250805", "894": "20251104", "896": "20260210", "897": "20260428", "898": "20260804", "899": "20261103"}


def _number(*words: str):
    """The proposition number in a title: 'S/D 300, Prop #1' -> '1'."""
    for w in words:
        m = re.search(r"(?i)\b(?:prop\w*\.?|measure|resolution|amendment)\s*(?:no\.?|number|#)?\s*#?\s*(\d[\d-]*|[A-D]\b)", w)
        if m:
            return m.group(1).upper()
    return None


def second_chance(r: pd.DataFrame, g: dict, codes: dict, todo) -> dict:
    """{row: record} for rows whose title gave no match: by day, county, government and proposition number, or by government alone
    where it asked one thing that day. Only records that no other row took are used."""
    taken = set(r["gid"]) | set(r["kid"])
    left = defaultdict(list)
    for k, rec in g.items():
        if k not in taken:
            for c in COUNTIES:
                if c in rec["CountyDisplay"]:
                    who = government(rec["Jurisdiction"], rec["MeasureName"], "", c, codes, rec["JurisdictionID"][:3])
                    left[rec["day"], c, who[0], who[2]].append(k)
    out = {}
    asked = r[r["gov_type"].notna()].groupby(["day", "county", "gov_type", "gov_name"]).size()
    for key, x in r[todo & r["gov_type"].notna()].groupby(["day", "county", "gov_type", "gov_name"]):
        ks = left.get(key, [])
        for i in x.index:
            n = _number(r.at[i, "race"])
            fit = [k for k in ks if n and _number(g[k]["MeasureName"], g[k]["ShortDescription"], g[k]["BallotTitle"][:200]) == n]
            if len(fit) != 1:
                one = len(ks) == 1 == asked[key]
                fit = ks if one and (not n or not _number(g[ks[0]]["MeasureName"], g[ks[0]]["ShortDescription"])) else []
            if fit and fit[0] not in out.values():
                out[i] = fit[0]
    return out


# ---------------------------------------------------------------- one row per measure
ODD_NAMES = {  # (county, name in the file) -> (type, kind, name); each read from the measure's own title
    ("Walla Walla", "City Council, WW"): ("municipality", None, "Walla Walla"), ("Walla Walla", "City Council, CP"): ("municipality", None, "College Place"),
    ("Walla Walla", "Tax District 32"): ("municipality", None, "Waitsburg"), ("Clallam", "CITY S"): ("municipality", None, "Sequim"),
    ("Cowlitz", "WEST LONGVIEW"): ("municipality", None, "Longview"), ("Snohomish", "SE ISLAND"): ("municipality", None, "Lake Stevens"),
    ("San Juan", "Orcas Village Annex"): ("special_district", "water_sewer", "Eastsound Sewer and Water District"),
    ("Jefferson", "Proposition No. 1 District 1 (EJFR)"): ("special_district", "fire", "Jefferson County Fire District 1"),
    ("Jefferson", "Proposition No. 2 District 1 (EJFR)"): ("special_district", "fire", "Jefferson County Fire District 1"),
    ("Chelan", "Walnut/McKittrick Island"): ("municipality", None, "Wenatchee"), ("Chelan", "Maple Island"): ("municipality", None, "Wenatchee"),
    ("Wahkiakum", "Cou - Eme Med Ser"): ("county", None, "Wahkiakum County"), ("Wahkiakum", "Fir (Sk - Eme Med Ser"): ("special_district", "fire", "Skamokawa Fire District"),
    ("Wahkiakum", "PUBLIC UTILITY DISTRICT"): ("special_district", "other", "Wahkiakum County Public Utility District"),
    # until 2012 Asotin County printed the levies of its two cities and of the area outside them under these headings
    ("Asotin", "EMS DISTRICT 1"): ("municipality", None, "Asotin"), ("Asotin", "EMS DISTRICT 2"): ("municipality", None, "Clarkston"),
    ("Asotin", "EMS DISTRICT 3"): ("county", None, "Asotin County"),
    ("Chelan", "Public Facilities District"): ("special_district", "other", "Greater Wenatchee Regional Events Center Public Facilities District"),
    ("King", "King County Transportation District"): ("county", None, "King County"),            # its area is the county (Prop. 1, April 2014)
    ("Pierce", "PROPOSED UP METROPOLITAN"): ("special_district", "park", "University Place Metropolitan Park District"),
}
ASKED_BY = [  # (day, county, race) printed under another name than the one that asked; read from the ballot text or the source given
    ("20100817", "Clallam", r"North Olympic Library System", ("special_district", "library", "North Olympic Library System")),
    ("20260804", "Asotin", r"^Emergency Medical Services Excess Tax Levy", ("municipality", None, "Clarkston")),           # firehouse.com 55328136
    ("20260804", "Asotin", r"^Proposition No\. 1$", ("special_district", "other", "Asotin County EMS District 2")),         # elkhornmediagroup.com 218084
    ("20121106", "Thurston", r"^County Of Thurston Thurston County - Proposition No\. 1", ("special_district", "other", "Thurston County Public Utility District 1")),
    ("20121106", "Kittitas", r"Flood Control Zone District", ("special_district", "water_sewer", "Kittitas County Flood Control Zone District")),
    ("20151103", "Lewis", r"^Transportation Benefit District", ("municipality", None, "Centralia")),
    ("20090818", "Cowlitz", r"City of Castle Rock Library", ("municipality", None, "Castle Rock")),
    ("20191105", "San Juan", r"^Shaw Park and Recreation", ("special_district", "park", "Shaw Island Park and Recreation District")),
    ("20191105", "King", r"^PROPOSED PUBLIC HOSPITAL DISTRICT NO\.5", ("special_district", "hospital", "King County Hospital District 5")),
    ("20230425", "Thurston", r"^City of Olympia & City of Tumwater", ("special_district", "fire", "Olympia Tumwater Regional Fire Authority")),
    ("20220208", "Whatcom", r"Birch Bay Library Capital", ("special_district", "library", "Birch Bay Library Capital Facility Area")),
    ("20101102", "Benton", r"Prosser Regional Fire Authority", ("special_district", "fire", "Prosser Regional Fire Authority")),
]
GUIDE_KIND = {"SCH": ("school_district", None), "FIR": ("special_district", "fire"), "RFA": ("special_district", "fire"), "CTW": ("municipality", None),
              "CNT": ("county", None), "PKR": ("special_district", "park"), "CEM": ("special_district", "cemetery"), "HOS": ("special_district", "hospital"),
              "EMS": ("special_district", "other"), "MOS": ("special_district", "other"), "WAT": ("special_district", "water_sewer"),
              "POR": ("special_district", "port"), "LIB": ("special_district", "library")}


SCHOOL_TITLE = re.compile(r"educational programs|\bepo\b|school", re.I)


def government(name: str, title: str, cat: str, county: str, codes: dict, kind_code: str = "") -> tuple:
    """(type, district kind, name, school code, home county). The type is None when the file does not say who asked."""
    for (c, n), v in ODD_NAMES.items():
        if c == county and name.startswith(n):
            return (*v, None, county)
    if name.startswith("SC DIST 002") and county == "Pierce":
        return "school_district", None, "Yelm School District", "34002", "Thurston"
    if re.match(r"PRECINCT 1\d\d - ", name):                                         # areas voting to join Skagit Transit
        return "special_district", "transit", "Skagit Transit", None, county
    if TRANSIT.search(name) or (TRANSIT.search(title) and name == county):
        return "special_district", "transit", "Sound Transit", None, "King"
    kind, dk = GUIDE_KIND.get(kind_code) or gov_kind(name, cat)
    if kind == "special_district" and dk == "park" and re.match(r"(?i)(city|town) of ", name) and not re.search(r"(?i)metro|district", name):
        kind, dk = "municipality", None                                              # "City of Lake Forest Park"
    if kind == "special_district" and re.match(r"(?i)(proposed )?(port of|pt\.?) ", name):
        dk = "port"                                                                  # the file lists the Port of Poulsbo among the park districts
    if kind in (None, "county") and re.search(r"transit authority", title, re.I) and name == county:
        return "special_district", "transit", f"{county} Transit Authority", None, county
    if name.lower().replace(" - all", "") == county.lower() or re.match(r"unincorporated$|emergency communication", name, re.I):
        kind = "county"
    if kind is None and SCHOOL_TITLE.search(title) and school(name, county, codes):
        kind = "school_district"                                                     # "Cusick Replacement Educational Programs and Operation Levy"
    if kind is None and city_name(name, county):
        kind = "municipality"
    if re.search(r"(?i)transportation dist 0k|\bcta\b", name):
        dk = "transit"
    if kind == "special_district" and dk == "road" and not re.search(r"\bcounty\b|unincorporated|road district", name, re.I):
        c = city_name(re.sub(r"(?i)\s*(city)?\s*transportation (benefit|ben)\b.*$", "", name), county) or \
            city_name(re.sub(r"(?i)^.*transportation benefit district( of)?", "", name), county)        # a city's transport district has the city's boundaries
        if c:
            return "municipality", None, c, None, county
    if kind == "school_district":
        code = school(name, county, codes)
        return kind, None, f"{codes[code]} School District" if code else _say(name), code, county
    if kind == "municipality":
        c = city_name(name, county)
        return (kind, None, c, None, county) if c else (None, None, _say(name), None, county)
    if kind == "county":
        return kind, None, f"{county} County", None, county
    if kind == "special_district":
        home, n = district(name, dk, county)
        return kind, dk, n, None, home
    return None, None, _say(name), None, county


JOINT = [  # one vote on a new fire authority, reported place by place but decided on the total of all of them (RCW 52.26.060)
    ("20090818", r"Protection District No\. (01|11)\b.*Creation of Regional Fire", "Thurston", "West Thurston Regional Fire Authority"),
    ("20090818", r"(Yelm|Protection District No\. 04\b).*Creation of Regional Fire", "Thurston", "Southeast Thurston Regional Fire Authority"),
    ("20100209", r"(Yelm|Protection District No\. 04\b).*Creation of Regional Fire", "Thurston", "Southeast Thurston Regional Fire Authority"),
    ("20141104", r"West Benton Regional Fire", "Benton", "West Benton Regional Fire Authority"),
    ("20150428", r"CLARK COUNTY FIRE & RESCUE|^FIRE PROTECTION DISTRICT NO\. 2 |^CITY OF WOODLAND Proposition 1", "Clark", "Clark County Fire and Rescue, Fire District 2 and Woodland Regional Fire Authority"),
    ("20170801", r"South Beach Regional Fire", "Grays Harbor", "South Beach Regional Fire Authority"),
    ("20211102", r"Joint Resolution - (Aberdeen|Hoquiam)", "Grays Harbor", "Central Grays Harbor Regional Fire Authority"),
    ("20220208", r"(Aberdeen|Hoquiam) - Joint Resolution", "Grays Harbor", "Central Grays Harbor Regional Fire Authority"),
    ("20220802", r"^FIRE DISTRICT NO\. (1|2) Proposition 1$", "Chelan", "Wenatchee Valley Fire Department"),
    ("20230425", r"Create Regional Fire Authority", "Grays Harbor", "Central Grays Harbor Regional Fire Authority"),
    # levies of the whole West Thurston authority, printed once for each of its two districts (in other years each district had its own)
    *((d, r"^West Thurston", "Thurston", "West Thurston Regional Fire Authority") for d in ("20140805", "20230801", "20241105", "20261103")),
]


def joint(m: pd.DataFrame) -> pd.DataFrame:
    """Add up the votes of JOINT. The names of the places stay in the title."""
    for day, race, home, name in JOINT:
        x = m[m["day"].eq(day) & m["race"].str.contains(race, flags=_)]
        if name == "Wenatchee Valley Fire Department":
            x = x[x["body"].str.contains(name)]
        if len(x) < 2:
            print("joint vote not found:", day, name)
            continue
        i = x.index[0]
        m.loc[i, ["yes", "no", "votes"]] = [x["yes"].sum(), x["no"].sum(), x["votes"].sum()]
        words = re.sub(r"\((Littlerock|Rochester)\) ?", "", x["short"].iloc[0]) if race.startswith("^West Thurston") else "Creation of the " + name
        words += ": " + "; ".join(x["name"])
        for k, v in (("gov_type", "special_district"), ("district_kind", "fire"), ("gov_name", name), ("name", name), ("county", home), ("ref", "; ".join(x["ref"])),
                     ("race", words), ("short", words),
                     ("counties", " / ".join(dict.fromkeys(" / ".join(x["counties"]).split(" / ")))), ("n", len(x)), ("total_from", "added up from the places of a joint vote")):
            m.at[i, k] = v
        m = m.drop(index=x.index[1:])
    m["share"] = 100 * m["yes"] / (m["yes"] + m["no"]).replace(0, np.nan)
    return m.reset_index(drop=True)


def turnout_ratio(day: pd.Series, county: pd.Series, turnout: dict) -> list:
    """Turnout as a share of the last November election's, in the measure's county (the median county's where the page has none).
    Tested on 39 measures whose exact figure King and Snohomish counties print: half are within 0.04, and only one was much too high."""
    days = sorted({d for d, _c in turnout})
    before = lambda d: max((x for x in days if x < d and x[4:6] == "11"), default=None)
    t = pd.Series(turnout)
    t = t[t > 0]
    ratio = {(d, c): v / t[before(d), c] for (d, c), v in t.items() if before(d) and (before(d), c) in t.index}
    middle = pd.Series(ratio).groupby(level=0).median()
    return [ratio.get((d, slug(c)), middle.get(d, np.nan)) for d, c in zip(day, county)]


def from_lists(m: pd.DataFrame, codes: dict) -> pd.DataFrame:
    """Give the measures of Pierce (2010-18) and Snohomish (2009-13) what their own county printed: the share needed, the least number
    of votes, and a description that stands in where there is no ballot text. Matched by day, government and proposition number."""
    from rapidfuzz import fuzz
    d = wa_lists.lists()
    d = d[d["day"].isin(set(m["day"]))]
    num = {i: _number(r) for i, r in m["race"].items()}
    low = m["gov_name"].fillna("").str.lower()
    lost, used = [], set()
    for q in d.itertuples():
        who = re.sub(r"(?i)\s*-?\s*(special election.*|\(.*|proposition.*|prop\b.*)$", "", q.who).strip(" -*") or q.who
        g = government(who, "", "", q.county, codes)
        x = m[m["day"].eq(q.day) & m["counties"].str.contains(q.county) & m["gov_type"].eq(g[0]) & low.eq(str(g[2]).lower())]
        x = x.loc[[i for i in x.index if not (q.number and num[i]) or num[i] == q.number]]
        best = sorted(((fuzz.token_set_ratio(q.what.lower(), f"{a} {b}".lower()), i) for i, a, b in zip(x.index, x["short"], x["body"]) if i not in used), reverse=True)
        if not best or (len(best) > 1 and best[0][0] == best[1][0]):
            lost.append(f"{q.day} {q.county} {q.who[:40]} {q.what[:40]}")
            continue
        i = best[0][1]
        used.add(i)
        if q.share == q.share:
            m.at[i, "need"], m.at[i, "least_votes"], m.at[i, "least_yes"], m.at[i, "need_from"] = q.share, q.votes, q.yes, f"{q.county} County's own statement"
        m.at[i, "said"] = q.what
    print(f"county lists: {len(d)} statements, {len(used)} matched; not matched:", lost)
    return m


# King County's part of three shared measures, which the state's file lacks (its "combined total" for Fife is Pierce County alone).
ADDED = [dict(day="20100209", county="King", race=a, yes=b, no=c, ref="King County dataset d4y4-sjx2") for a, b, c in (
    ("KING COUNTY RURAL LIBRARY DISTRICT Proposition No. 1 Property Tax Levy", 124429, 114435),
    ("FIFE SCHOOL DISTRICT NO. 417 FIFE Proposition No. 1 Educational Programs and Operations Levy", 582, 365),
    ("FIFE SCHOOL DISTRICT NO. 417 FIFE Proposition No. 2 Capital Projects Technology Levy", 557, 361))]


def measures() -> pd.DataFrame:
    """Every local measure once, with its counties added up, its voters' guide text and its school-office record."""
    r = county_rows()
    named = r[[j.lower() not in CATEGORY and x.lower().startswith(j.lower()) and len(j) > 3 for x, j in zip(r["race"], r["jur"])]]
    known = known_names(named)
    ids, turnout = page_facts()
    hit = [ids.get((d, slug(c), squash(x), tuple(sorted((y, n)))), (None, False)) for d, c, x, y, n in zip(r["day"], r["county"], r["race"], r["yes"], r["no"])]
    r["num"], r["multi"] = [h[0] for h in hit], [h[1] for h in hit]
    r = pd.concat([r, pd.DataFrame(ADDED).assign(jur="", label="Yes", num=None, multi=False), rows_2026()], ignore_index=True)
    r["turnout"] = turnout_ratio(r["day"], r["county"], turnout)
    parts = [split(x, j, c, known) for x, j, c in zip(r["race"], r["jur"], r["county"])]
    r["name"], r["short"], r["cat"] = zip(*parts)
    r["short"] = [f"Emergency Medical Services {s}" if re.search(r"\beme\w* med\w* (ser\w*|care)\W*(ems)?\W*$", n, _) and not EMS.search(s) else s
                  for n, s in zip(r["name"], r["short"])]                                     # "... Emergency Medical Services (EMS) | Levy"
    r["short"] = [f"Emergency Medical Services levy {s}" if c == "Asotin" and n.startswith("EMS DISTRICT") else s
                  for c, n, s in zip(r["county"], r["name"], r["short"])]                      # see ODD_NAMES; one is called "Proposition 911"

    g = guide()
    for rec in g.values():
        rec["day"] = GUIDE_DAYS.get(rec["ElectionID"], "")
    g.update(old_guide())
    king = king_guide()
    by_day = defaultdict(list)
    for k, rec in g.items():
        for c in COUNTIES:
            if c in rec["CountyDisplay"]:
                by_day[rec["day"], c].append((k, rec))
    codes = school_codes(ospi())
    memo_gov = {}

    def gov_of(name, title, county, cat="", code=""):
        key = (name, title if TRANSIT.search(title) or "transit authority" in title.lower() or SCHOOL_TITLE.search(title) else "", county, cat, code)
        if key not in memo_gov:
            memo_gov[key] = government(name, title, cat, county, codes, code)
        g = memo_gov[key]
        return g[0], g[2], g[3]
    whose = lambda rec, c: gov_of(rec["Jurisdiction"], rec["MeasureName"], c, code=rec["JurisdictionID"][:3])
    asks = [gov_of(n, t, c, k) for n, t, c, k in zip(r["name"], r["short"], r["county"], r["cat"])]
    gid = [_guide_for(d, n, x, c, g, by_day, w, whose) if d >= "20191105" or d in OLD_DAYS.values() else None
           for d, n, x, c, w in zip(r["day"], r["num"], r["race"], r["county"], asks)]
    kday = defaultdict(list)
    for k, rec in king.items():
        kday[rec["day"], "King"].append((k, rec))
    kid = [_guide_for(d, None, x, c, king, kday, w, whose) if c == "King" else None for d, x, c, w in zip(r["day"], r["race"], r["county"], asks)]
    r["gid"], r["kid"] = [k or "" for k in gid], [k or "" for k in kid]
    r["body"] = [g[k]["BallotTitle"] if k else "" for k in gid]
    r["code_kind"] = [g[k]["JurisdictionID"][:3] if k else "" for k in gid]
    r["name"] = [g[k]["Jurisdiction"] if k and k[:3] != "old" and g[k]["Jurisdiction"] else n for k, n in zip(gid, r["name"])]
    r["short"] = [" ".join(dict.fromkeys([s, g[k]["MeasureName"], g[k]["ShortDescription"]])).strip() if k else s for k, s in zip(gid, r["short"])]

    o = ospi()
    memo = {}
    who = []
    for n, s, c, y, k in zip(r["name"], r["short"], r["cat"], r["county"], r["code_kind"]):
        key = (n, c, y, k, bool(TRANSIT.search(s)), "transit authority" in s.lower(), bool(SCHOOL_TITLE.search(s)))
        if key not in memo:
            memo[key] = government(n, s, c, y, codes, k)
        who.append(memo[key])
    r["gov_type"], r["district_kind"], r["gov_name"], r["school"], r["home"] = zip(*who)
    add = lambda i, rec: " ".join(dict.fromkeys([r.at[i, "short"], rec["MeasureName"], rec["ShortDescription"]])).strip()
    more = second_chance(r, g, codes, r["gid"].eq(""))
    for i, k in more.items():
        r.at[i, "gid"], r.at[i, "body"], r.at[i, "short"] = k, g[k]["BallotTitle"], add(i, g[k])
    more_king = second_chance(r, king, codes, r["county"].eq("King") & r["kid"].eq(""))
    for i, k in more_king.items():
        r.at[i, "kid"] = k
    print(f"ballot texts: {sum(map(bool, gid))} by title, {len(more)} by government and number; King County pages: {sum(map(bool, kid))} and {len(more_king)}")
    r["need"] = [king[k]["need"] if k else np.nan for k in r["kid"]]
    r["least_votes"], r["least_yes"] = zip(*[king[k]["least"] if k else (np.nan, np.nan) for k in r["kid"]])
    for i, k in r["kid"].items():
        if k:
            r.at[i, "short"] = add(i, king[k])
            r.at[i, "body"] = r.at[i, "body"] or king[k]["BallotTitle"]
    for day, county, race, asked in ASKED_BY:
        hit = r["day"].eq(day) & r["county"].eq(county) & r["race"].str.contains(race, flags=_)
        r.loc[hit, ["gov_type", "district_kind", "gov_name"]] = asked

    r["key"] = [f"{d}:{n}" if m else f"{d}:{c}:{i}" for i, (d, n, m, c) in enumerate(zip(r["day"], r["num"], r["multi"], r["county"]))]
    r["votes"] = r["yes"] + r["no"]
    # A few shared races are not marked as shared: the same government and proposition number, once in each of several counties.
    r["prop"] = [_number(x) or "" for x in r["race"]]
    for g_key, x in r[r["gov_type"].notna()].groupby(["day", "gov_type", "gov_name", r["school"].fillna(""), "prop"]):
        if x["county"].nunique() == len(x) and x["key"].nunique() > 1:
            print("added up although not marked as shared:", *g_key[:3], list(zip(x["county"], x["yes"], x["no"])))
            r.loc[x.index, "key"] = x["key"].iloc[0]
    shared = r[r["multi"] & r["gov_type"].eq("school_district")].groupby("key")["school"].agg(lambda v: v.dropna().mode().iloc[0] if v.notna().any() else None)
    alias = {(c, n): shared[k] for c, n, k, v in zip(r["county"], r["name"], r["key"], r["school"]) if pd.isna(v) and k in shared.index and shared[k]}
    r["school"] = [v if pd.notna(v) else alias.get((c, n)) for c, n, v in zip(r["county"], r["name"], r["school"])]
    out = []
    for key, x in r.sort_values("votes", ascending=False, kind="stable").groupby("key", sort=False):
        lead = x.iloc[0].to_dict()
        if pd.isna(lead["gov_type"]) and x["gov_type"].notna().any():
            lead.update(x[x["gov_type"].notna()].iloc[0][["gov_type", "district_kind", "gov_name", "school", "name", "home"]])
        if lead["gov_type"] == "school_district" and x["school"].notna().any():
            lead["school"] = x["school"].dropna().mode().iloc[0]
            lead["gov_name"], lead["home"] = f"{codes[lead['school']]} School District", COUNTIES[int(lead["school"][:2]) - 1]
        lead["short"] = max(x["short"], key=lambda s: (len(s) > 25, bool(LEVY.search(s) or BOND.search(s)), len(s)))
        lead.update(yes=int(x["yes"].sum()), no=int(x["no"].sum()), counties=" / ".join(x["county"]), n=len(x), ref="; ".join(x["ref"]))
        lead["total_from"] = "counties"
        for k in ("need", "least_votes", "least_yes"):
            lead[k] = x[k].max()
        if not lead["body"] and x["body"].ne("").any():
            lead["body"] = max(x["body"], key=len)
        t = combined_total(lead["day"], lead["num"]) if lead["multi"] and lead["day"] < "20260101" and "King County dataset" not in lead["ref"] else None
        if t:
            lead.update(yes=t[0], no=t[1], total_from="state combined total")
        lead["votes"] = lead["yes"] + lead["no"]
        out.append(lead)
    m = pd.DataFrame(out).sort_values(["day", "county", "race"], kind="stable").reset_index(drop=True)
    m["county"] = m["home"]
    m["need_from"] = np.where(m["need"].notna(), "King County's own statement", "")
    m["said"] = ""
    return school_record(from_lists(joint(m), codes), o)


def combined_total(day: str, num: str):
    """(yes, no) for all counties together, from the site's breakdown page of a shared race."""
    f = DIR / "breakdown" / f"{day}_{num}.html"
    if not f.exists():
        return None
    s = open(f, encoding="utf-8", errors="replace").read()
    s = text(re.sub(r"(?s)<(script|style).*?</\1>", " ", s))
    m = re.search(r"Combined Total\s+All\s+(.*?)Total Votes", s)
    if not m:
        return None
    opts = [(a.strip(), int(v.replace(",", ""))) for a, v in re.findall(r"([A-Za-z][^\d%]*?)\s+([\d,]+)\s+[\d.]+%", m.group(1))]
    side = _sides(opts)
    return side[:2] if side else None


def school_record(m: pd.DataFrame, o: pd.DataFrame) -> pd.DataFrame:
    """Attach the state school office's kind, amount and pass/fail mark. Its early lists were made before the count ended,
    so a vote is matched by district, day and kind first and by share second; its mark is used only where the shares agree."""
    o = o.assign(code=o["code"].replace("04219", "04129"))
    byday = {k: v for k, v in o.groupby(["day", "code"])}
    cols = {"o_kind": [], "o_won": [], "o_pct": [], "o_amount": [], "o_file": []}
    used = set()
    for q in m.itertuples():
        rec = None
        c = byday.get((q.day, q.school)) if q.gov_type == "school_district" and pd.notna(q.school) else None
        if c is not None:
            says_bond = bool(BOND.search(q.short))
            says_levy = bool(re.search(r"levy|levies|M ?& ?O|maintenance", q.short, re.I)) and not says_bond
            best = None
            for i, k in c.iterrows():
                if i in used:
                    continue
                d = abs(k["pct"] - q.share) if pd.notna(k["pct"]) else 9
                clash = (says_bond and k["kind"] != "bond") or (says_levy and k["kind"] == "bond")
                if d < (0.3 if clash else 6) and (best is None or d < best[0]):
                    best = (d, i, k)
            if best:
                used.add(best[1])
                rec = best
        cols["o_kind"].append(rec[2]["kind"] if rec else None)
        cols["o_won"].append(rec[2]["won"] if rec and rec[0] < 0.2 else None)
        cols["o_pct"].append(rec[2]["pct"] if rec else np.nan)
        cols["o_amount"].append(rec[2]["amount"] if rec else np.nan)
        cols["o_file"].append(rec[2]["file"] if rec else None)
    return m.assign(**cols)


# ---------------------------------------------------------------- shares the words alone do not settle
def _own(x) -> tuple:
    return x["gov_type"], x["gov_name"], x["county"]


def settle(m: pd.DataFrame) -> pd.DataFrame:
    """Classify every measure, then use a government's own record for those whose words do not say what kind they are.

    1. Emergency medical levies from 7 June 2012 on need a majority only if they continue one that voters approved before. Where the
       words are silent, the same government's earlier votes on record decide: an approved six- or ten-year levy that was running out
       (until June 2018) or any approved one (since then) makes it a renewal; only refused ones make it a first levy.
    2. Small governments ask the same thing year after year. Where at least three other measures of the same government are of a known
       kind and all of one kind, a bare "Proposition No. 1" is taken to be of that kind too.
    3. wa_known.csv lists measures looked up one by one, with sources.
    Everything else keeps an empty share and ends in the rejected file, passed or failed."""
    s = lambda v: v if isinstance(v, str) else ""
    m = m.copy()
    m["body"] = m["body"].where(m["body"].ne("") | m["said"].eq(""), "County's summary: " + m["said"])
    c = [classify(t, b, s(g), s(d) or None, y, school_kind=s(k) or None, who=n, label=l)
         for t, b, g, d, y, k, n, l in zip(m["short"], m["body"], m["gov_type"], m["district_kind"], m["day"], m["o_kind"], m["name"], m["label"])]
    m["mechanism"], m["threshold"], m["rule"] = zip(*c)
    m["threshold"] = m["threshold"].astype(float)
    m["by_rule"] = m["threshold"]                                                              # kept to test the rules against the counties' statements
    for i in m.index[m["said"].ne("") & m["mechanism"].isna() & m["rule"].eq("not stated")]:      # the county's summary opens with the measure's own title
        q = m.loc[i]
        x = classify(f"{q['short']} {q['said'][:300]}", q["body"], s(q["gov_type"]), s(q["district_kind"]) or None, q["day"], who=q["name"], label=q["label"])
        if x[0] and (not q["need"] > 0 or x[1] in (None, q["need"])):
            m.at[i, "mechanism"], m.at[i, "rule"] = x[0], x[2]
            m.at[i, "threshold"] = m.at[i, "by_rule"] = np.nan if x[1] is None else x[1]
    m.loc[m["need"].eq(0), ["mechanism", "threshold", "rule"]] = [None, np.nan, "advisory"]
    stated = m["need"].gt(0) & ~m["rule"].isin(["advisory", "recall"])
    m.loc[stated & (m["threshold"] != m["need"]), "rule"] = m["need_from"]
    m.loc[stated, "threshold"] = m.loc[stated, "need"]
    m.loc[stated & m["need"].eq(60) & m["mechanism"].eq("levy_limit_override"), "mechanism"] = "property_tax"      # no lid lift needs 60%
    lids = stated & m["need"].eq(50) & m["mechanism"].eq("property_tax") & m["gov_type"].isin(["municipality", "county"]) & ~(m["short"] + " " + m["body"]).str.contains(EMS)
    m.loc[lids, "mechanism"] = "levy_limit_override"                                             # what a city or county can add by a majority
    m["how"] = np.where(m["threshold"].notna(), "words", "")
    m = looked_up(m)
    own = list(zip(m["gov_type"], m["gov_name"], m["county"]))
    m["own"] = [str(o) for o in own]

    ems = m["rule"].str.startswith("EMS", na=False) & m["rule"].ne("EMS excess levy")            # not the one-year levies on top of the regular ones
    asked = m[ems].groupby("own")["day"].apply(list).to_dict()
    soon = pd.Series([any(0 < (pd.Timestamp(d) - pd.Timestamp(day)).days <= 730 for d in asked.get(o, [])) for o, day in zip(m["own"], m["day"])], index=m.index)
    ok = m["share"] >= m["threshold"].fillna(60).clip(lower=50.001)
    no = (m["share"] < 50) | (m["share"] < m["threshold"]) | (m["share"].lt(60) & m["threshold"].isna() & soon)     # asked again within two years: see the notes above
    approved, refused = ({k: sorted(v) for k, v in m[ems & x].groupby("own")["day"].apply(list).items()} for x in (ok, no))
    for i in m.index[m["rule"].eq("EMS levy, first or renewal not stated") & m["threshold"].isna()]:
        day, own = m.at[i, "day"], m.at[i, "own"]
        ago = [int(day[:4]) - int(d[:4]) for d in approved.get(own, []) if d < day]
        failed = [d for d in refused.get(own, []) if d < day]
        if any(g >= 3 for g in ago) if day >= "20180607" else any(5 <= g <= 7 or 9 <= g <= 11 for g in ago):
            m.loc[i, ["threshold", "rule", "how"]] = [50.0, "EMS renewal", "earlier levy by the same government"]
        elif failed and not ago and (day >= "2014" or int(day[:4]) - int(failed[0][:4]) >= 3):      # a levy older than this record would have run out
            m.loc[i, ["threshold", "rule", "how"]] = [60.0, "EMS first levy", "earlier attempts of the same government failed"]

    m = _habit(m)
    return m


def looked_up(m: pd.DataFrame) -> pd.DataFrame:
    """wa_known.csv: measures looked up one by one, each with its source and how firm that is (read, search summary, inferred)."""
    m["note"] = ""
    todo = {(d, c) for d, c in zip(m["day"], m["county"])}
    with open(Path(__file__).with_name("wa_known.csv"), encoding="utf-8", newline="") as f:
        for q in csv.DictReader(f):
            if (q["day"], q["county"]) not in todo:
                continue
            x = m[m["day"].eq(q["day"]) & m["county"].eq(q["county"]) & m["gov_name"].fillna("").str.contains(q["government"], flags=_)]
            x = x[[bool(re.search(q["words"], f"{a} {b}", _)) for a, b in zip(x["race"], x["short"])]]
            for i in x.index:
                share = float(q["needed"])
                if m.at[i, "need_from"] and m.at[i, "need"] != share:
                    print("look-up differs from the county's statement, not used:", q["day"], q["government"], share, m.at[i, "need"])
                    continue
                rule = "advisory" if not share else "looked up: " + q["what"]
                if re.search(r"\bEMS\b", q["what"]):                                              # so that later levies of the same government can be judged by it
                    rule = "EMS first levy" if "first" in q["what"] else "EMS renewal" if "renewal" in q["what"] else "EMS levy, looked up"
                m.loc[i, ["mechanism", "threshold", "rule", "how", "note"]] = [q["mechanism"] or None, share or np.nan, rule, "looked up, " + q["basis"], q["what"]]
    return m


def _habit(m: pd.DataFrame, need: int = 3) -> pd.DataFrame:
    known = m[m["how"].str.contains("words|looked up") & m["mechanism"].notna() & m["mechanism"].isin(["property_tax", "levy_limit_override", "bond", "sales_tax", "other_tax"])]
    kinds = {k: Counter(zip(v["mechanism"], v["threshold"])) for k, v in known.groupby("own")}
    todo = m["rule"].isin(["not stated", "levy, kind not stated"]) & m["threshold"].isna() & m["gov_type"].notna()
    for i in m.index[todo]:
        k = kinds.get(m.at[i, "own"], Counter())
        if sum(k.values()) >= need and len(k) == 1:
            (mech, share), _n = k.most_common(1)[0]
            m.loc[i, ["mechanism", "threshold", "rule", "how"]] = [mech, share, "same as the government's other measures", "habit"]
    return m


# ---------------------------------------------------------------- the last columns
NEW = re.compile(r"\b(additional|new|increas\w*|impos\w*|initial|first)\b", _)
PURPOSE = {"fire": "public_safety", "hospital": "health", "library": "parks_culture", "park": "parks_culture", "water_sewer": "water_sewer",
           "road": "roads", "transit": "roads", "cemetery": "other", "port": "other"}
MORE_PURPOSES = [("parks_culture", r"aquatic|civic field|fitness|community (service )?(center|complex|commplex|hall)"),     # words the shared rules do not know
                 ("public_safety", r"community safety|code enforcement|fingerprint|law (and|&) justice"),
                 ("other", r"housing|homeless|cemeter|mosquito|air force|children|animal"),
                 ("general", r"civic campus|municipal facilit|maintenance (and|&) operation|operations? (and|&) maintenance|infrastructure|equipment fund|litigation|capital (facilit|improvement)")]
DOLLARS = re.compile(r"\$ ?(\d[\d,]*(?:\.\d+)?)( ?million)?", _)


SURE = re.compile(                                                          # words that mean a tax takes over from one that ends, whatever the kind of tax
    r"(?<!unless )\brenew(al|ing|s|ed)?\b|\bexpiring (\S+ ){0,9}?(levy|levies|tax|lid)|set to expire|(?<!capital )(?<!equipment )(?<!apparatus )(?<!vehicle )\breplac\w*( of)?( an?| the| its)?( \w+){0,7} lev(y|ies|yy)|"
    r"\breplacement (m ?& ?o|maint|operat|educ|school|ems|emerg|capital|tech|enrich|epo|property|levy|fire|special)|(epo|m&o|enrichment|levy|levies) replacement|"
    r"in (the )?place of (the|an) (current|existing)|continuation of (an? |the |its )?(\w+ ){0,5}(levy|tax)|cancel the (existing|remaining)", _)
GOES_ON = {"property_tax": r"re-?authori[sz]|\bre-?establish|continu(e|ing) (to levy|property tax|funding)",
           "sales_tax": r"re-?authori[sz]|continuation|continued imposition|continuing sales|extend an existing|continue funding|existing [\d.]+% sales",
           "other_tax": r"re-?authori[sz]|continuation|\bexten(sion|ding) |continue voter"}


def renewal(mech: str, rule: str, words: str, body: str, again: bool = False) -> str:
    """Lid lifts often "continue funding" or restore an "existing levy" at a higher rate: those count as new, as they raise the tax."""
    has = lambda pattern: re.search(pattern, words, _) is not None
    if mech == "bond":
        return "new"
    if mech not in ("property_tax", "levy_limit_override", "sales_tax", "other_tax"):
        return "unknown"
    if mech == "property_tax" and has(r"supplemental( \S+){0,8} lev(y|ies)|to supplement an existing levy"):       # on top of the running levy
        return "new"
    if SURE.search(words) or rule in ("EMS renewal", "benefit charge renewal"):
        return "renewal"
    if mech == "levy_limit_override":
        return "new"
    if has(GOES_ON[mech]) or again or (rule.startswith("EMS") and RENEW.search(words)):
        return "renewal"
    return "new" if mech != "property_tax" and (body or NEW.search(words)) else "unknown"


TOPICS = {True: [("bus", r"transport|\bbus(es)?\b|vehicle"), ("capital", r"capital|technolog|facilit|safety|improvement|building|construct|equipment|repair|roof"),
                 ("program", r"enrich|m ?& ?o\b|maint|operat|educat|ep ?& ?o|epo|levy")],
          False: [("ems", r"\bems\b|emergency med|ambulance|medic"), ("fire", r"\bfire"), ("street", r"street|road|sidewalk"), ("park", r"park|pool|swim|recreation"),
                  ("library", r"librar"), ("police", r"police|law enforce|sheriff|public safety"), ("cemetery", r"cemeter"), ("water", r"water|sewer")]}


def repeated(m: pd.DataFrame) -> list[bool]:
    """Property taxes that follow one for the same thing which the same government's voters approved when it was due to end about now.

    Small towns and districts ask for the same one-year levy every November and seldom say that it is not new. Allowed gaps: 1.6 years,
    for schools 4.6 (programs, buses) or 6.6 (buildings, technology), for emergency levies also 5 to 7 and 9 to 11. Test since 2012: of the school
    levies that call themselves a replacement or renewal 91% follow such an approval; only 1 levy in 160 calls itself supplemental."""
    def topic(q):
        school = q.gov_type == "school_district"
        if school and isinstance(q.o_kind, str):
            return {"enrichment": "program", "transport": "bus"}.get(q.o_kind, q.o_kind)
        return next((k for words in (q.short, q.body) for k, p in TOPICS[school] if re.search(p, words, _)), "general")
    tax = m["mechanism"].eq("property_tax") & m["gov_type"].notna()
    won = m["o_won"].where(m["o_won"].notna(), computed_result(m["yes"], m["no"], m["threshold"].fillna(60))).astype(bool)
    day, what = pd.to_datetime(m["day"]), [(o, topic(q)) if t else None for o, t, q in zip(m["own"], tax, m.itertuples())]
    before = defaultdict(list)
    for w, d, ok in zip(what, day, won):
        if w and ok:
            before[w].append(d)
    out = []
    for w, d, school in zip(what, day, m["gov_type"].eq("school_district")):
        gaps = [(d - e).days / 365.25 for e in before.get(w, []) if (d - e).days > 200]
        most = (6.6 if w[1] == "capital" else 4.6) if w and school else 1.6
        out.append(any(g <= most or (w[1] == "ems" and (4.6 <= g <= 6.6 or 8.6 <= g <= 11)) for g in gaps))
    return out


def purpose(q) -> str:
    if q.gov_type == "school_district":
        return "schools"
    if q.gov_type == "special_district" and q.district_kind in PURPOSE:
        return PURPOSE[q.district_kind]
    if q.gov_type == "special_district" and EMS.search(f"{q.gov_name} {q.short}"):
        return "public_safety"
    own = re.compile(rf"\b{re.escape(q.gov_name)}\b", _) if isinstance(q.gov_name, str) and q.gov_type in ("municipality", "county") else None
    title, whole = (own.sub(" ", w) if own else w for w in (q.short, q.body))                       # Normandy Park, Medical Lake
    more = lambda w: next((k for k, rx in MORE_PURPOSES if re.search(rx, w, _)), "unknown")
    p = purpose_from_text(title)
    if q.mechanism not in ("property_tax", "bond", "levy_limit_override", "sales_tax", "other_tax"):          # the full text of a charter change names every service
        bare = not re.sub(r"(proposed|proposition|prop|measure|resolution|charter|amendment|city of \w+|number|no)\b|[^a-z ]", "", q.short.lower()).strip()
        return purpose_from_text(whole[:200]) if bare else p
    p = p if p != "unknown" or more(title) == "general" else more(title)
    if p == "unknown":
        p = purpose_from_text(whole, "public_safety" if EMS.search(q.short) else ("other" if q.gov_type == "special_district" else "unknown"))
    return p if p != "unknown" else more(whole)


def amount(q) -> tuple:
    """(amount, kind) only where it is plain: the school office's figure, or a single clear figure in the ballot text."""
    if pd.notna(q.o_amount) and q.o_amount > 0:
        return float(q.o_amount), "principal" if q.mechanism == "bond" else "annual_levy"
    words = f"{q.short} {q.body}"
    sums = []
    for a, mil in DOLLARS.findall(words):
        v = float(a.replace(",", "")) * (1e6 if mil else 1)
        if v >= 2000 and v not in sums:
            sums.append(v)
    if q.mechanism == "bond" and sums and max(sums) >= 50000:
        return max(sums), "principal"
    if q.mechanism == "property_tax" and len(sums) == 1 and re.search(r"one[- ]year|single[- ]year|in (the year )?20\d\d (only|for collection)|for collection in 20\d\d|collected in 20\d\d", words, _) \
            and not re.search(r"(two|three|four|six|ten|2|3|4|6|10)[- ]year|each year", words, _):
        return sums[0], "annual_levy"
    if q.rule.startswith("EMS"):
        r = {float(x) for x in re.findall(r"\$ ?(0?\.\d+)\b", words)}
        if len(r) == 1:
            return r.pop(), "rate_mills"
    if q.mechanism == "sales_tax":
        r = _percent(words)
        if len(r) == 1:
            return r.pop(), "rate_percent"
    return np.nan, None


def _percent(words: str) -> set:
    n = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
    out = {n.get(a.lower(), a) for a in re.findall(r"\b(one|two|three|four|five|[1-5])[ -]?(?:/ ?10(?:ths?)?|tenths?)\b", words, _)}
    out = {int(a) / 10 for a in out}
    return out | {float(a) for a in re.findall(r"(?<![\d.])(0?\.\d+) ?(?:%|percent)", words, _) if float(a) <= 0.6}


def turnout_test(m: pd.DataFrame) -> pd.DataFrame:
    """Property taxes and bonds that need 60% also need enough voters: 40% of those who voted at the last November election.

    A vote that fell short of that could not pass (or only with far more than 60%), so 60% was not its threshold. Such votes lose
    their threshold whether they had 60% or not, and end in the rejected file. Where the county printed the minimum it is used as
    printed. Elsewhere the county's turnout is compared with its last November turnout; below 0.47 of it the outcome is unknown.
    School measures marked passed or failed by the state school office keep their threshold."""
    needs = m["threshold"].eq(60) & m["mechanism"].isin(["property_tax", "bond"])
    levy_short = np.where(m["least_yes"].notna(), m["yes"] < m["least_yes"], (m["votes"] < m["least_votes"]) & (m["yes"] < 0.6 * m["least_votes"]))
    bond_short = np.where(m["least_votes"].notna(), m["votes"] < m["least_votes"], m["yes"] < m["least_yes"])
    printed = m["least_votes"].notna() | m["least_yes"].notna()
    short = needs & printed & np.where(m["mechanism"].eq("bond"), bond_short, levy_short)
    unsure = needs & ~printed & m["o_won"].isna() & m["turnout"].lt(0.47)
    for what, x in (("below the county's printed minimum", short), ("turnout perhaps too low", unsure)):
        over = m["share"] >= 60
        print(f"{what}: {int((x & over).sum())} with 60% or more, {int((x & ~over).sum())} with less")
    m.loc[short, ["threshold", "rule"]] = [np.nan, "too few voters by the county's own minimum"]
    m.loc[unsure, ["threshold", "rule"]] = [np.nan, "turnout perhaps below 40% of the last November election's"]
    return m


def output(m: pd.DataFrame, source: str) -> pd.DataFrame:
    """The settled measures in the project's format."""
    left_out = m["rule"].isin(["advisory", "recall"])
    print("left out as advisory or recall:", int(left_out.sum()), "; no government named:", int((m["gov_type"].isna() & ~left_out).sum()))
    m = m[~left_out & m["gov_type"].notna()].reset_index(drop=True)
    m["mechanism"] = m["mechanism"].fillna("other")
    if "note" not in m:
        m["note"] = ""
    m["short"] = [f"{a} [looked up: {b}]" if b else a for a, b in zip(m["short"], m["note"])]
    words = m["short"] + " " + m["body"]
    amt = [amount(q) for q in m.itertuples()]
    by_school = m["o_kind"].notna() & ~(m["rule"].str.contains("school office") & m["short"].str.contains(BOND.pattern + "|" + LEVY.pattern, flags=_))
    title = np.where(m["short"].str.len() >= 25, m["short"], m["race"])
    note = np.where(by_school, " [" + m["o_kind"].fillna("").map({"bond": "school bond", "enrichment": "school enrichment levy", "capital": "school capital levy",
                                                                 "transport": "school bus levy"}).fillna("") + ", per the state school office]", "")
    passed = computed_result(m["yes"], m["no"], m["threshold"].fillna(50))
    official = m["o_won"].notna()
    return pd.DataFrame({
        "source": source, "source_ref": m["ref"].str.slice(0, 200), "state": "WA", "date": pd.to_datetime(m["day"]), "gov_name": m["gov_name"], "gov_type": m["gov_type"],
        "district_kind": m["district_kind"], "county": m["county"], "title": [f"{t}{n}" + (f" | {b}" if b else "") for t, n, b in zip(title, note, m["body"])],
        "mechanism": m["mechanism"], "purpose": [purpose(q) for q in m.itertuples()],
        "new_or_renewal": [renewal(*q) for q in zip(m["mechanism"], m["rule"], words, m["body"], m["again"])],
        "amount": [a for a, _k in amt], "amount_kind": [k for _a, k in amt], "yes": m["yes"], "no": m["no"], "threshold": m["threshold"],
        "passed": np.where(official, m["o_won"], passed).astype(bool), "passed_basis": np.where(official, "official", "computed"),
    })


def load() -> pd.DataFrame:
    from . import wa_counties
    return output(wa_counties.together("wa_sos"), "wa_sos")


def fetch() -> None:
    from . import wa_fetch
    wa_fetch.state()


if __name__ == "__main__":
    save("wa_sos", load(), public=True)
