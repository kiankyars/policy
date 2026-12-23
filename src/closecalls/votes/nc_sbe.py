"""North Carolina: every local referendum in the State Board of Elections' records, May 2008 to now.

Sources, all from the State Board (public records, no terms attached):
  results   https://dl.ncsbe.gov, ENRS/<date>/results_pct_<date>.zip, votes by precinct for every contest. May 2008
            needs results_sort_mod_20080506.zip (the usual file has state contests only), November 2013 results_sort.
  site      https://er.ncsbe.gov, the Board's results site, votes by county (enr/<date>/data/results_<county>.txt).
  wording   https://dl.ncsbe.gov, Elections/<year>/.../referendums_<date>.pdf, the Board's list of every question on
            every ballot with its full text. It supplies amounts, the kind of alcohol sale, and whose question a bare
            "HOUSING BONDS" is. There is none for 2009, 2011 and 2013, whose contest names mostly say enough.

Files against site. 1,085 of 1,145 county lines are the same. The other 60 come from the files of 2 November 2010 and
3 November 2015, which were made before the official count, and from two late corrections; the site's counts are used.
That changed one result: Bald Head Island's 2015 broadband bond, 79-75 in the file, was finally tied 81-81 and failed.
The file of November 2009 is empty, so that election comes from the site alone.

Years. Neither source has local questions before May 2008 (the older files and pages hold state and federal contests
only), and special one-county elections were not posted before 2012. From 2014 on the results contain every question
on the Board's lists, under the same name, and nothing else (tested by list_check below), so a failed question cannot
have gone missing.

Result. The files' own winner mark is always 0, so the result is worked out from the counts ("computed").
Threshold: a simple majority of the votes on the question, for every kind of local question and all years here:
  bonds                 G.S. 159-61(a), and N.C. Constitution art. V sec. 4
  quarter-cent sales tax G.S. 105-537(a): "If the majority of those voting ... vote for the levy". The county board may
                        still decide not to levy it, so a yes vote permits the tax and does not guarantee it.
  transit sales tax     G.S. 105-509 (Durham, Orange, Wake)
  alcohol               G.S. 18B-602(b), (e) and 18B-604(b), (c). A ballot can carry several propositions (on-premises
                        only, off-premises only, both). Each is decided separately, but if "both" passes the narrower
                        ones are moot: a town can reject "off-premises only" and still have just allowed all sales.
  fire district tax     G.S. 69-25.4(a)
  school supplement     G.S. 115C-508(b)
  property tax          G.S. 153A-149 and 160A-209: "a majority of those participating in the referendum"
  sale of a utility     G.S. 160A-321(a)
(https://www.ncleg.gov/EnactedLegislation/Statutes/HTML/BySection/Chapter_159/GS_159-61.html and so on.) A tie fails.
"For" on an alcohol question always means allowing sales; the title says so.

Counties and towns. The file lists a contest once per county. Parts are added up only when they are one question of one
town or district: same date and name and, from 2014, the same statewide contest number. Questions that merely share
a name ("COUNTY SALES AND USE TAX" in twelve counties on one day) are kept apart. When the name does not say whose
question it is, the ballot text does; the few cases settled by other means are in WHOSE, with the reason.
Left out: statewide questions, one recall, and two advisory questions (ADVISORY).
"""
from __future__ import annotations

import csv
import html
import io
import json
import re
import subprocess
import time
import urllib.parse
import zipfile
from collections import defaultdict
from functools import lru_cache

import numpy as np
import pandas as pd
from rapidfuzz import fuzz
from scipy.optimize import linear_sum_assignment

from ..geo import RAW, load_govs, norm
from ..purpose import purpose_from_text
from ..schema import computed_result
from .common import save

DIR = RAW / "nc_sbe"
LISTS = DIR / "referendums"
SITE = DIR / "dashboard"
S3 = "https://s3.amazonaws.com/dl.ncsbe.gov/"
ENR = "https://er.ncsbe.gov/enr/"
AGENT = "natural-experiments-research/0.1"
FIRST = "20080506"

FOR = re.compile(r"^(for|yes|in favor)\b", re.I)
AGAINST = re.compile(r"^(against|no)\b", re.I)
NOT_AN_ANSWER = re.compile(r"write|preference", re.I)       # "No Name (Write-In)", "No Preference"
STATEWIDE = 50                                              # counties with one contest name on one day

ADVISORY = {
    ("20201103", "CASWELL COUNTY ZONING REGULATIONS ORDINANCE"): "Session Law 2020-22: the result does not bind",
    ("20191105", "VILLAGE OF MARVIN CHARTER AMENDMENT"): "asks residents' view: 'The Village is considering ... Are you in favor'",
}
COUNTIES = {c.replace("_", " ") for c in """ALAMANCE ALEXANDER ALLEGHANY ANSON ASHE AVERY BEAUFORT BERTIE BLADEN
BRUNSWICK BUNCOMBE BURKE CABARRUS CALDWELL CAMDEN CARTERET CASWELL CATAWBA CHATHAM CHEROKEE CHOWAN CLAY CLEVELAND
COLUMBUS CRAVEN CUMBERLAND CURRITUCK DARE DAVIDSON DAVIE DUPLIN DURHAM EDGECOMBE FORSYTH FRANKLIN GASTON GATES GRAHAM
GRANVILLE GREENE GUILFORD HALIFAX HARNETT HAYWOOD HENDERSON HERTFORD HOKE HYDE IREDELL JACKSON JOHNSTON JONES LEE LENOIR
LINCOLN MACON MADISON MARTIN MCDOWELL MECKLENBURG MITCHELL MONTGOMERY MOORE NASH NEW_HANOVER NORTHAMPTON ONSLOW ORANGE
PAMLICO PASQUOTANK PENDER PERQUIMANS PERSON PITT POLK RANDOLPH RICHMOND ROBESON ROCKINGHAM ROWAN RUTHERFORD SAMPSON
SCOTLAND STANLY STOKES SURRY SWAIN TRANSYLVANIA TYRRELL UNION VANCE WAKE WARREN WASHINGTON WATAUGA WAYNE WILKES WILSON
YADKIN YANCEY""".split()}

DISTRICT = "special_district"
# (date, counties, start of the contest name) -> government. Settled by the ballot text unless another reason is given.
WHOSE = [
    ("20080506", "DAVIDSON", r"MALT|UNFORT|ABC|MIXED", ("Denton", "municipality", None)),       # voted in Denton precinct only
    ("20080506", "GUILFORD", r"MIXED BEVERAGE", ("Archdale", "municipality", None)),            # listed as "ARCHDALE ABC"
    ("20080506", "RANDOLPH", r"ARCHDALE", ("Archdale", "municipality", None)),
    ("20080506", "VANCE", r"WATER BOND", ("Vance County Water District", DISTRICT, "water_sewer")),
    ("20091103", "JOHNSTON", r"ARCHER LODGE", ("Archer Lodge", "municipality", None)),
    ("20081104", "PENDER", r"COLUMBIA-UNION", ("Columbia-Union Water and Sewer District", DISTRICT, "water_sewer")),
    ("20100504", "EDGECOMBE", r".*WATER BOND", ("Edgecombe Water and Sewer District No. 4", DISTRICT, "water_sewer")),
    ("20111108", "CUMBERLAND", r".*GRAY'S CREEK", ("Gray's Creek Water and Sewer District", DISTRICT, "water_sewer")),
    ("20211102", "BRUNSWICK", r"H2GO", ("Brunswick Regional Water and Sewer H2GO", DISTRICT, "water_sewer")),
    ("20180508", "DARE", r"PATHWAY", ("Hatteras Village Community Center District", DISTRICT, "other")),
    ("20160315", "BLADEN", r"MALT|UNFORT", ("White Lake", "municipality", None)),                # state ABC Commission's list of votes
    ("20161108", "GUILFORD", r"HOUSING|COMMUNITY AND|PARKS|TRANSPORTATION", ("Greensboro", "municipality", None)),
    ("20161108", "MECKLENBURG", r"HOUSING|NEIGHBORHOOD|TRANSPORTATION", ("Charlotte", "municipality", None)),
    ("20171107", "IREDELL|MECKLENBURG", r"GENERAL OBLIGATION", ("Davidson", "municipality", None)),   # same contest in the town's two counties
    (None, "HALIFAX", r"HALIFAX COUNTY SUPPLEMENTAL SCHOOL", ("Halifax County Schools", "school_district", None)),
    (None, "HALIFAX", r".*WELDON CITY SCHOOLS", ("Weldon City Schools", "school_district", None)),
    (None, "ROCKINGHAM", r"BOARD OF EDUCATION", ("Rockingham County Schools", "school_district", None)),
    (None, "ALEXANDER", r".*BOARD OF EDUCATION", ("Alexander County Schools", "school_district", None)),
    (None, "ROWAN", r".*BOARD OF EDUCATION", ("Rowan-Salisbury Schools", "school_district", None)),
    (None, "CURRITUCK", r".*BOARD OF EDUCATION", ("Currituck County Schools", "school_district", None)),
]
# Towns named without "City of" or "Town of". Spelled out, because Lenoir, Davidson and Washington are counties as well.
BARE_TOWN = re.compile(r"^(ASHEVILLE|BALD HEAD ISLAND|BEULAVILLE|BLOWING ROCK|CHARLOTTE(?!-MECK)|CLAYTON|COATS|DOBSON|ERWIN|"
                       r"GLEN ALPINE|GOLDSBORO|GOLDSTON|GREENSBORO|GREENVILLE|HICKORY|HOPE MILLS|INDIAN TRAIL|KINGSTOWN|LANDIS|"
                       r"LAWNDALE|MAGNOLIA|MOORESVILLE|PATTERSON SPRINGS|PILOT MOUNTAIN|RALEIGH|ROWLAND|WAKE FOREST|WARSAW|"
                       r"WESLEY CHAPEL|WILMINGTON|WOODFIN)\b")
ALCOHOL = re.compile(r"BEVERAGE|\bBEV\b|\bWINE\b|\bABC\b|ALCOHOL")
# What the Board's records leave out, from other documents (start of the contest name).
NOTES = {
    ("20151103", "BALD HEAD ISLAND BOND"): "to build a broadband network",            # https://www.wwaytv3.com/?p=198079
    ("20091103", "TOWN OF CAROLINA SHORES"): "to undo the change to a council-manager government",   # Ballotpedia
}
AMOUNTS = {                  # school bonds: Department of Public Instruction's list of county votes
    ("20131008", "WAKE COUNTY GENERAL OBLIGATION SCHOOL"): 810e6,
    ("20131105", "JOHNSTON COUNTY GENERAL OBLIGATION SCHOOL"): 57e6,
    ("20131105", "MECKLENBURG COUNTY GENERAL OBLIGATION SCHOOL"): 290e6,
    ("20131105", "ONSLOW COUNTY GENERAL OBLIGATION SCHOOL"): 75e6,
    ("20151103", "BALD HEAD ISLAND BOND"): 10e6,                                       # https://www.wwaytv3.com/?p=198079
    ("20091103", "CITY OF GREENSBORO NATURAL SCIENCE"): 20e6,                          # City Council notice of 2 June 2009
}
# Property-tax ballots state the rate in too many ways to parse: cents per $100, read from the wording. 10 cents = 1 mill.
CENTS = {("20140506", "GADDYS"): 10, ("20151103", "DREXEL"): 9.5, ("20160315", "STOKESDALE"): 5, ("20160315", "SCHOOL TAX"): 9.92,
         ("20161108", "CENTRAL MIDDLE"): 12, ("20201103", "COLUMBUS COUNTY PROPERTY"): 2, ("20201103", "CITY OF ROANOKE"): 1}


# ---------------------------------------------------------------- download
def fetch() -> None:
    """Download results, ballot lists and the site's county pages (about 670 files, 110 MB), one request a second."""
    def get(url):
        out = subprocess.run(["curl", "-sSf", "-m", "120", "-A", AGENT, url], check=True, capture_output=True).stdout
        time.sleep(1)
        return out

    def listing(prefix):
        keys, token = [], ""
        while True:
            xml = get(f"{S3}?list-type=2&prefix={prefix}{token}").decode()
            keys += re.findall(r"<Key>([^<]+)</Key>", xml)
            more = re.search(r"<NextContinuationToken>([^<]+)<", xml)
            if not more:
                return keys
            token = "&continuation-token=" + urllib.parse.quote(more[1], safe="")

    LISTS.mkdir(parents=True, exist_ok=True)
    keys = listing("ENRS/20") + listing("Elections/20")
    want = [k for k in keys if re.search(r"/results_pct_\d{8}\.zip$|results_sort_20131105\.zip$|results_sort_mod_20080506\.zip$"
                                         r"|/[^/]*referendums[^/]*\.pdf$", k, re.I) and "statewide" not in k.lower()]
    for k in want:
        to = (LISTS if k.endswith(".pdf") else DIR) / k.rsplit("/", 1)[1]
        if not to.exists():
            to.write_bytes(get(S3 + urllib.parse.quote(k)))
        if to.suffix == ".pdf":
            subprocess.run(["pdftotext", "-layout", str(to), str(to.with_suffix(".txt"))], check=True)

    for e in json.loads(get(ENR + "elections.txt").decode("utf-8-sig")):
        date = e["edt"][6:] + e["edt"][:2] + e["edt"][3:5]
        (SITE / date).mkdir(parents=True, exist_ok=True)
        to = SITE / date / "contest.txt"
        if not to.exists():
            to.write_bytes(get(f"{ENR}{date}/data/contest.txt"))
        c = pd.DataFrame(json.loads(to.read_text(encoding="utf-8-sig")))
        c = c[(c["ref"] == "1") & ~c["cid"].isin(["0", "-1"])]       # ref: a question; cid: county number, 1 to 100
        for k in sorted(c.loc[c.groupby("cnm")["cid"].transform("nunique") < STATEWIDE, "cid"].unique(), key=int):
            to = SITE / date / f"results_{k}.txt"
            if not to.exists():
                to.write_bytes(get(f"{ENR}{date}/data/results_{k}.txt"))


# ---------------------------------------------------------------- votes
def _lines(path):
    """(county, contest, contest number, answer, votes) for every precinct line of one results file."""
    csv.field_size_limit(10**9)
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if not name.lower().endswith((".txt", ".csv")):
                continue
            raw = z.read(name)
            text = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else
                              "utf-8-sig" if raw[:3] == b"\xef\xbb\xbf" else "latin-1")
            del raw
            text = text.replace("\r\n", "\n").replace("\r", "\n")
            head = text[:text.index("\n")]
            rows = csv.reader(io.StringIO(text, newline=""), delimiter="\t" if head.count("\t") >= head.count(",") else ",")
            at = {c.strip().lower(): i for i, c in enumerate(next(rows))}
            contest = at.get("contest", at.get("contest name"))
            answer, votes, county, number = at.get("choice"), at.get("total votes"), at["county"], at.get("contest group id")
            if None in (contest, answer, votes):
                continue                     # an older layout without local contests
            last = max(contest, answer, votes, county)
            for r in rows:
                if len(r) > last:
                    v = r[votes].replace(",", "").strip()
                    yield (r[county].strip().upper(), re.sub(r"\s+", " ", r[contest]).strip(),
                           r[number].strip() if number is not None else "", r[answer].strip(), int(float(v)) if v else 0)


def _key(contest: str) -> str:
    """The site drops hyphens and adds "(VOTE FOR 1)" to some names."""
    return re.sub(r"[^A-Z0-9]", "", contest.upper().replace("(VOTE FOR 1)", ""))


def site() -> pd.DataFrame:
    """The same from the Board's results site, which holds the final counts."""
    county = dict(enumerate(sorted(COUNTIES), 1))
    out = []
    for path in sorted(SITE.glob("20*/results_*.txt")):
        number = int(path.stem.split("_")[1])
        votes = defaultdict(lambda: {"yes": 0, "no": 0, "has": set()})
        for x in json.loads(path.read_text(encoding="utf-8-sig")) if number else []:     # 0: contests of several counties
            side = "yes" if FOR.match(x["bnm"]) else "no" if AGAINST.match(x["bnm"]) else None
            if side and not NOT_AN_ANSWER.search(x["bnm"]):
                contest = re.sub(r"\s+", " ", re.sub(r"\(VOTE FOR 1\)", "", html.unescape(x["cnm"]))).strip()
                votes[contest][side] += int(x["vct"] or 0)
                votes[contest]["has"].add(side)
        out += [(path.parent.name, county[number], c, v["yes"], v["no"]) for c, v in votes.items() if len(v["has"]) == 2]
    return pd.DataFrame(out, columns=["date", "county", "contest", "yes", "no"])


def questions() -> pd.DataFrame:
    """Yes and no votes for each local question in each county."""
    out = []
    for path in sorted(DIR.glob("results_*.zip"), key=lambda p: re.search(r"\d{8}", p.name)[0]):
        date = re.search(r"\d{8}", path.name)[0]
        if date < FIRST or path.name == "results_pct_20080506.zip" or path.stat().st_size < 200:
            continue
        yes, no = defaultdict(int), defaultdict(int)
        for county, contest, number, answer, v in _lines(path):
            if NOT_AN_ANSWER.search(answer):
                continue
            if FOR.match(answer):
                yes[county, contest, number] += v
            elif AGAINST.match(answer):
                no[county, contest, number] += v
        out += [(date, path.name, *k, yes[k], no[k]) for k in yes if k in no]
    d = pd.DataFrame(out, columns=["date", "file", "county", "contest", "number", "yes", "no"])
    final = site()
    count = {(r.date, r.county, _key(r.contest)): (r.yes, r.no) for r in final.itertuples()}
    for i, r in d.iterrows():
        n = count.get((r["date"], r["county"], _key(r["contest"])))
        if n and n != (r["yes"], r["no"]):
            d.loc[i, ["file", "yes", "no"]] = [f"er.ncsbe.gov {r['date']}", *n]
    more = final[~final["date"].isin(d["date"])].copy()
    more["contest"] = more["contest"].str.replace(r"\b(ON|OFF)PREMISES", r"\1-PREMISES", regex=True)
    d = pd.concat([d, more.assign(file="er.ncsbe.gov " + more["date"], number="")], ignore_index=True)
    spread = d.groupby(["date", "contest"])["county"].transform("nunique")
    d = d[(spread < STATEWIDE) & ~d["contest"].str.contains("RECALL", case=False) & (d["yes"] + d["no"] > 0)]
    return d.reset_index(drop=True)


# ---------------------------------------------------------------- ballot wording
_PAGE = re.compile(r"BOARD OF ELECTIONS|REFERENDUM CHOICES LIST|CRITERIA:|CONT_CAND_rpt|Page \d+ of \d+|^\s*CHOICE\s+DESCRIPTION|"
                   r"^\s*[A-Z][a-z]{2} \d\d, \d{4}\s+\d+:\d\d [ap]m")
_ANSWER = re.compile(r"^\s+(for|against|yes|no|in favor of|for local tax|against local tax|in favor of tax for fire|"
                     r"against tax for fire protection)(?:\s{2,}(.*))?$", re.I)


def wording() -> pd.DataFrame:
    """The Board's lists: date, county, contest, text of the question."""
    out = []
    for path in sorted(LISTS.glob("*.txt")):
        text = path.read_text(encoding="utf-8", errors="replace")
        if "CHOICES LIST" not in text:
            continue
        m = re.search(r"Election: (\d\d)/(\d\d)/(\d{4})", text)
        date, county, answer, last, items = m[3] + m[1] + m[2], None, None, "", []
        for line in text.replace("\f", "\n").split("\n"):
            if not line.strip() or _PAGE.search(line):
                last = ""
                continue
            s = line.strip()
            if not line.startswith(" "):
                if s in COUNTIES:
                    county, answer, last = s, None, ""
                elif last == "contest" and not items[-1][2]:       # a long name on two lines
                    items[-1][1] += " " + s
                elif not items or items[-1][:2] != [county, s]:
                    items.append([county, s, defaultdict(list)])
                    answer, last = None, "contest"
                continue
            a = _ANSWER.match(line)
            if a and items:
                answer = "against" if AGAINST.match(a[1]) else "for"
                items[-1][2][answer] += [a[2].strip()] if a[2] else []
                last = ""
            elif items and answer:
                items[-1][2][answer].append(s)
        out += [(date, c, n, " ".join(t["for"]) or " ".join(t["against"])) for c, n, t in items]
    d = pd.DataFrame(out, columns=["date", "county", "contest", "text"]).drop_duplicates()
    d = d[d.groupby(["date", "contest"])["county"].transform("nunique") < STATEWIDE]
    d["text"] = d["text"].str.strip(' "').str.replace(r"^oShall", "Shall", regex=True)
    d.loc[d["text"].str.len() < 25, "text"] = ""                   # "yes", "TBA", "For the bond referenda"
    return d.reset_index(drop=True)


def _kind(s: str) -> str:
    s = s.upper()
    for kind, rx in (("malt", r"MALT|HOTELS ETC"), ("wine", r"WINE"), ("mixed", r"MIXED"), ("abc", r"\bABC\b"),
                     ("transfer", r"TRANSFER TAX"), ("bond", r"BOND"), ("sales", r"SALES? (&|AND|TAX)|USE TAX|SATES TAX"),
                     ("fire", r"FIRE"), ("board", r"COMMISSION|STRUCTURE")):
        if re.search(rx, s):
            return kind
    return "other"


def _where_sold(s: str) -> str | None:
    s = s.upper().replace("'", "").replace('"', "")
    if re.search(r"HOTELS, MOTELS|HOTELS,? ETC|CLASS A", s):
        return "hotels"
    on, off = re.search(r"\bON\b(?! THE)|ON[- ]PREM", s), re.search(r"\bOFF\b|OFF[- ]PREM", s)
    return "both" if on and off else "on" if on else "off" if off else None


def add_wording(q: pd.DataFrame, w: pd.DataFrame) -> pd.DataFrame:
    """Attach the ballot text: by name first, then the best one-to-one fit within a county, date and kind of question."""
    q = q.assign(text="", matched="none")
    used = set()
    names = {(r.date, r.county, norm(r.contest)): i for i, r in w.iterrows()}
    for i, r in q.iterrows():
        j = names.get((r["date"], r["county"], norm(r["contest"])))
        if j is not None:
            q.loc[i, ["text", "matched"]] = [w.at[j, "text"], "same name"]
            used.add(j)
    for (date, county), rest in q[q["matched"] == "none"].groupby(["date", "county"]):
        lst = w[(w["date"] == date) & (w["county"] == county) & ~w.index.isin(used)]
        if lst.empty:
            continue
        score = np.zeros((len(rest), len(lst)))
        for a, c in enumerate(rest["contest"]):
            for b, l in enumerate(lst.itertuples()):
                x, y = _where_sold(c), _where_sold(l.contest + " " + l.text)
                if _kind(c) == _kind(l.contest + " " + l.text) and (_kind(c) not in ("malt", "wine") or not x or not y or x == y):
                    score[a, b] = 100 + fuzz.token_set_ratio(norm(c), norm(l.contest + " " + l.text[:200]))
        for a, b in zip(*linear_sum_assignment(-score)):
            if score[a, b] > 100:
                q.loc[rest.index[a], ["text", "matched"]] = [lst.iloc[b]["text"], "fitted: " + lst.iloc[b]["contest"]]
    return q


def list_check(q: pd.DataFrame, w: pd.DataFrame) -> pd.DataFrame:
    """Questions on the Board's list against questions with votes, by election."""
    a = q.groupby("date").agg(with_votes=("contest", "size"), same_name=("matched", lambda s: (s == "same name").sum()),
                              no_list=("matched", lambda s: (s == "none").sum()))
    return a.join(w.groupby("date").size().rename("on_list"), how="outer")


# ---------------------------------------------------------------- what and whose
@lru_cache(maxsize=1)
def _towns() -> dict[str, str]:
    g = load_govs()
    g = g[(g["state"] == "NC") & (g["kind"] == "municipality")]["name"]
    short = g.str.replace(r"^(CITY|TOWN|VILLAGE) OF ", "", regex=True)
    return {norm(s): s for s in short}


def _proper(s: str) -> str:
    s = re.sub(r"\b(Of|And|The)\b", lambda m: m[0].lower(), s.strip().title().replace("'S", "'s"))
    return re.sub(r"\bMc([a-z])", lambda m: "Mc" + m[1].upper(), s)


def _town(rest: str) -> str:
    """The town's name at the start of 'HOLLY SPRINGS PARKS AND RECREATION BONDS': the longest one that exists."""
    rest = re.sub(r"^WS\b", "WINSTON-SALEM", rest)
    words = norm(rest).split()
    for k in range(min(4, len(words)), 0, -1):
        hit = _towns().get(" ".join(words[:k]))
        if hit:
            return _proper(hit)
    return _proper(re.split(r"\s+(?:INCORPORATION|TOWN|CITY|CHARTER)\b", rest)[0])     # a town that was only proposed


def whose(date: str, county: str, contest: str) -> tuple[str, str, str | None]:
    c = contest.upper()
    for d, counties, rx, gov in WHOSE:
        if d in (None, date) and county in counties.split("|") and re.match(rx, c):
            return gov
    m = re.search(r"\b(?:CITY|TOWN|VILLAGE) OF (.+)", c)
    if m:
        return _town(m[1]), "municipality", None
    m = re.search(r"TOWNSHIP OF (.+?) (?:MALT|UNFORT|MIXED|ABC)|(?:- )?([A-Z ]+?) (?:TOWNSHIP|TWP) (?!FIRE)", c)
    if m:                                    # an area that votes on alcohol; it has no government of its own
        return _proper(m[1] or m[2]) + " Township", DISTRICT, "other"
    if "BOND" not in c and re.search(r"\bFIRE\b", c):
        name = re.split(r"\s+(?:RURAL )?FIRE\b", re.sub(r"^[A-Z ]+? - ", "", c))[0]
        return _proper(name) + " Fire District", DISTRICT, "fire"
    if BARE_TOWN.match(c):
        return _town(c), "municipality", None
    return _proper(county) + " County", "county", None


def _mechanism(contest: str, text: str) -> str:
    c = contest.upper()
    if ALCOHOL.search(c):
        return "alcohol"
    if "BOND" in c or re.search(r"\bof bonds\b|\bbonds of the\b", text):
        return "bond"
    if re.search(r"TRANSFER TAX|FOOD TAX|OCCUPANCY TAX", c):
        return "other_tax"
    if re.search(r"SALES? (AND USE |& USE )?TAX|PUBLIC TRANSPORTATION SALES", c):
        return "sales_tax"
    if re.search(r"\bTAX\b|\bFIRE\b|PATHWAY", c):
        return "property_tax"
    if re.search(r"CHARTER|STRUCTURE|COMMISSIONER|COUNCIL-MANAGER|INCORPORATION|ANNEXATION|FOUR-YEAR|4 YEAR|BOARD OF EDUCATION|"
                 r"SUMMERFIELD|HOLDEN BEACH", c):
        return "governance"
    return "other"


def _purpose(mech: str, contest: str, text: str, gov: str, district: str | None) -> str:
    c = contest.upper()
    if mech in ("alcohol", "governance", "other"):
        return "water_sewer" if "WATER SYSTEM" in c else "other"
    if mech == "sales_tax":                      # for any public use, except the transit taxes and two for schools in 2026
        if re.search(r"used (only|solely) for (public education|classroom teacher)", text):
            return "schools"
        return "roads" if re.search(r"TRANSPORTATION|HALF", c) else "general"
    if mech == "other_tax":
        return "general" if "TRANSFER" in c else "other"
    if district in ("fire", "water_sewer"):
        return {"fire": "public_safety", "water_sewer": "water_sewer"}[district]
    if mech == "property_tax" and "SCHOOL" in c:
        return "schools"
    if re.search(r"PATHWAY|MOBILITY|CONNECTIVITY|THOROUGHFARE", c):
        return "roads"
    if re.search(r"HOUSING|ECONOMIC DEV|DOWNTOWN|REDEVELOPMENT|BROADBAND", c):
        return "other"
    if re.search(r"AUDITORIUM|SCIENCE CENTER", c):
        return "parks_culture"
    if re.search(r"PUBLIC (IMPROVEMENT|FACILIT|BUILDING)|MUNICIPAL BUILDING|INFRASTRUCTURE|NEIGHBORHOOD", c):
        return "general"                         # "neighborhood improvements" are streets, curbs, drains and sidewalks
    short = c.replace(gov.upper(), " ").replace("WAKE FOREST", " ").replace("CITY OF WS", " ")
    return purpose_from_text(short, purpose_from_text(text[:400], "other" if text else "unknown"))


def _amount(date: str, mech: str, contest: str, text: str) -> tuple[float, str]:
    c, both = contest.upper(), contest + " " + text
    if mech == "bond":
        for (d, start), dollars in AMOUNTS.items():
            if d == date and c.startswith(start):
                return dollars, "principal"
        after = re.split(r"authorizing", text, maxsplit=1)[-1]
        for s in (after, contest):                              # the first sum named; later ones add the interest
            m = re.search(r"\$\s?(\d{1,3}(?:,\d{3})+)(?!,?\d)|\$\s?(\d+(?:\.\d+)?) (million|billion)", s)
            if m:
                return (float(m[1].replace(",", "")) if m[1] else float(m[2]) * {"million": 1e6, "billion": 1e9}[m[3]]), "principal"
        if "$44,600,00 Lincoln" in text:                        # typing error; $44,600,000 in the state's list of school bonds
            return 44_600_000.0, "principal"
        return np.nan, "principal"
    if mech in ("sales_tax", "other_tax"):
        if "TRANSFER" in c:
            return 0.4, "rate_percent"                          # the only rate the law allowed, G.S. 105-602 (repealed 2011)
        if re.search(r"one-half percent", both, re.I) or (date, c[:6]) == ("20111108", "DURHAM") and "TRANSPORTATION" in c:
            return 0.5, "rate_percent"
        if mech == "sales_tax" and "TRANSPORTATION" not in c:
            return 0.25, "rate_percent"                         # G.S. 105-537: no other rate exists
        m = re.search(r"\((\d+)%\)", text)                      # food, occupancy and Mecklenburg's transit tax
        return (float(m[1]) if m else np.nan), "rate_percent"
    if mech == "property_tax":
        for (d, start), cents in CENTS.items():
            if d == date and start in c:
                return cents / 10, "rate_mills"
        return np.nan, "rate_mills"
    return np.nan, "unknown"


# ---------------------------------------------------------------- the parser
def load() -> pd.DataFrame:
    q = add_wording(questions(), wording())
    q = q[[(d, c.upper()) not in ADVISORY for d, c in zip(q["date"], q["contest"])]].copy()
    gov = [whose(*r) for r in zip(q["date"], q["county"], q["contest"])]
    q["gov_name"], q["gov_type"], q["district_kind"] = zip(*gov)
    q["name"] = q["contest"].str.upper()
    # Called "MIXED BEVERAGE ELECTION" in Guilford and "ARCHDALE ABC ELECTION" in Randolph; the state ABC Commission's
    # list has it as the mixed beverage vote.
    archdale = (q["date"] == "20080506") & (q["gov_name"] == "Archdale")
    q.loc[archdale, ["name", "contest"]] = "ARCHDALE MIXED BEVERAGE ELECTION"
    # One question in several counties: same town or district, same name and, from 2014, the same statewide number.
    local = q["gov_type"].isin(["municipality", DISTRICT])
    q["key"] = np.where(local, q["gov_name"], q["county"])
    q["votes"] = q["yes"] + q["no"]
    q = q.sort_values("votes", ascending=False, kind="stable")
    q["_text"] = q["text"].where(q["text"] != "")
    g = q.groupby(["date", "key", "name", "number"], sort=False)
    d = g.agg(file=("file", "first"), county=("county", "first"), counties=("county", lambda s: "+".join(s)),
              contest=("contest", "first"), text=("_text", "first"), yes=("yes", "sum"), no=("no", "sum"),
              gov_name=("gov_name", "first"), gov_type=("gov_type", "first"), district_kind=("district_kind", "first")).reset_index()
    d["text"] = d["text"].fillna("")
    note = [next((f" [{n}]" for (day, start), n in NOTES.items() if day == a and b.startswith(start)), "")
            for a, b in zip(d["date"], d["name"])]
    d["said"] = d["contest"] + note                 # name and note together say what the question is about
    d["mechanism"] = [_mechanism(c, t) for c, t in zip(d["said"], d["text"])]
    allow = (d["mechanism"] == "alcohol") & (d["text"] == "")
    amount = [_amount(*r) for r in zip(d["date"], d["mechanism"], d["contest"], d["text"])]
    money = d["mechanism"].isin(["bond", "sales_tax", "other_tax", "property_tax"])
    return pd.DataFrame({
        "source": "nc_sbe",
        "source_ref": d["file"] + ": " + d["counties"] + " / " + d["contest"],
        "state": "NC", "date": pd.to_datetime(d["date"]), "gov_name": d["gov_name"], "gov_type": d["gov_type"],
        "district_kind": d["district_kind"], "county": d["county"].map(_proper),
        "title": d["said"] + np.where(d["text"] != "", ": " + d["text"], np.where(allow, " [yes = allow sales]", "")),
        "mechanism": d["mechanism"],
        "purpose": [_purpose(*r) for r in zip(d["mechanism"], d["said"], d["text"], d["gov_name"], d["district_kind"])],
        "new_or_renewal": np.where(money, "new", "unknown"),
        "amount": [a for a, _ in amount], "amount_kind": [k for _, k in amount],
        "yes": d["yes"], "no": d["no"], "threshold": 50.0,
        "passed": computed_result(d["yes"], d["no"], pd.Series(50.0, index=d.index)), "passed_basis": "computed",
    })


if __name__ == "__main__":
    save("nc_sbe", load(), public=True)
