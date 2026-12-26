"""Texas: local option alcohol elections, from the yearly lists of the Texas Alcoholic Beverage Commission (TABC).

Every election on whether to allow alcohol sales in a county, a justice precinct or a city is reported to the commission by
the county clerk (Election Code 501.153), and the commission has printed each year's elections in its annual report: place,
date, question, votes for and against, result, and what the place allowed before and after. Fiscal years run from 1
September to 31 August.

Where the lists come from, and what is loaded
- FY2018-2021, typed: https://www.tabc.texas.gov/public-information/local-option-elections/ (FY2021 inside a yearly report).
  Nothing with votes has been published for later years.
- FY1997-2016, typed: they stood on the commission's old site, which is gone. fetch() takes them from Common Crawl, an open
  archive of the web made for programs (https://commoncrawl.org); tx_tabc_files.csv gives each file's old address, its place
  in the archive and its checksum. The 14 of FY1997-2010 were also fetched from the Texas State Library's archive of that site
  (https://wayback.archive-it.org/414/20200305/https://www.tabc.state.tx.us/local_option_elections/wet_dry_history/), and are
  the same.
- FY1970-1996, scans of typewritten annual reports, from the same two archives. They are read by eye, page by page, into
  tx_tabc_scans.csv. Common Crawl keeps the first megabyte of a file, so most reports are cut off (tx_tabc_repair.py makes
  what is left readable). The lists run by county in alphabetical order, so what is lost does not depend on the result:
  121 votes to allow sales survive in the cut years, 54 of them won, and the results printed for the whole years at the head
  of each report would give 52.6.
    whole years: 1980, 1983 (State Library), 1984, 1986 (text of a public copy, https://silo.tips/download/
      texas-alcoholic-beverage-commission), 1991 and 1994-1996, less five votes with an unreadable digit. Here the table
      gives the same number passed and failed for each kind of question as the head of the report.
    first counties only: 1970 1 of 25, 1972 3 of 54, 1973 1 of 55, 1974 2 of 45, 1975 7 of 29, 1976 15 of 51, 1977 14 (total
      not known), 1978 7 of 44, 1979 14 of 44, 1981 9 of 46, 1982 8 of 32, 1985 12 of 23, 1987 10 of 28, 1988 7 of 22,
      1989 10 of 22, 1990 4 of 18, 1992 5 of 16, 1993 12 of 20
    none: 1971. FY1969 falls before 1970, where this project starts.
  On the last page that survives the picture is usually lost and only the text that lay under it is left. The 90 votes read
  from that text say "text layer" in the note. Where a page has both, the text has the same two counts as the picture for 110
  of 122 votes, a visibly broken one for 11, and a clean but wrong one for 1, which contradicts the printed result.
- FY2017: the report is cut off too. 15 of 53 votes survive, 8 November 2016, counties A to Harris. The typed list, "Local
  Option Elections FY17.pdf", stood on the old site for some weeks in the summer of 2020; Common Crawl does not have it.
- The rest, about 450 elections of FY1970-1993 and 38 of FY2017, is in the State Library's archive, which answers programs
  with "rate limit reached" after a dozen files. (The 38 also stand in a whole copy of the 2017 report at the University of North
  Texas, https://texashistory.unt.edu/ark:/67531/metapth1114395/. That was noticed only when this list was fixed, so they are not in it.) fetch(whole=True) asks again, slowly. The parser takes NFR2017.pdf as soon as
  it is there; the scans have to be read into the table. A person can also open them on the commission's document site
  (https://tabc-texas.community.diligentoneplatform.com), which asks programs to stay away.

Threshold: a simple majority, always. The Texas Constitution, art. 16, sec. 20(b), lets the voters of a county, justice
precinct or city decide "by a majority vote of those voting" whether sales are prohibited or legal; the section was last
amended on this in November 1970 (https://statutes.capitol.texas.gov/Docs/CN/htm/CN.16.htm). Election Code 501.151, which
replaced chapter 251 of the Alcoholic Beverage Code in September 2005, spells it out: sales become legal, or end, only if a
majority of the votes cast says so, and a tie changes nothing (https://statutes.capitol.texas.gov/Docs/EL/htm/EL.501.htm).
There is no minimum turnout. Every result printed in the lists agrees with this rule.

Which way "yes" points: the ballot reads "The legal sale of ..." whether the petition wants to allow sales or to end them
(501.035), so "yes" allows sales, or keeps them legal where they already are. A few older questions read "Prohibiting the
sale of ...", where "yes" ends them. The tag at the end of the title states it, with the status before the vote:
[yes=legalises off-premise beer and wine; dry before]. "Dry" is the commission's word for "this kind of sale is not legal".

What to know when using the data
- Failures are recorded, though not quite all. The commission's separate table of petitions, FY2004 to March 2019
  (library/petitions*.html), names the same elections with the same dates and results, except that it alone has Ivanhoe
  (Tyler County, 6 November 2012, passed) and the lists alone have Callisburg 2006 (failed) and Lancaster 2010 (passed). But
  a clerk can forget to report. Collin County's own results for 28 election days of 2002-2019 have one failure that never
  reached the commission (Melissa, 12 May 2007, 163 to 290), against 7 failures and 35 passes that did; a second is known
  from the press (St. Paul, 11 May 2013, 85 to 87). Neither is added here.
- Four places are called dry, or voted again on the same question, soon after a yes (Howardwick 1977, Melissa 1981, Onalaska
  1983, Medina County precinct 4 1984). The first vote may not have taken effect; the reports do not say why.
- A city's own vote outranks its precinct's and its county's (Alcoholic Beverage Code 251.73), so a county or precinct vote
  does not change a city that has voted for itself.
- Justice precincts are not governments; they carry gov_type special_district / other and are never linked.
- The commission copied what the clerk first reported. Against official county counts most numbers are equal or a few votes
  off, but some hold only part of the votes (Allen and Murphy 2006, Waxahachie 2008, Dallas 2010) or count the early votes
  twice (Midlothian 2007). No checked election ends up on the other side. The ones found are corrected in _FINAL.
- The same question can return after a year, and two questions on one day are common; neither are independent votes.
"""
from __future__ import annotations

import base64
import gzip
import hashlib
import re
import subprocess
import time
from pathlib import Path

import pandas as pd

from ..geo import RAW
from .common import curl, save

DIR = RAW / "tx_tabc"
SCANS = Path(__file__).with_name("tx_tabc_scans.csv")       # the scanned lists, read page by page by eye
FILES = Path(__file__).with_name("tx_tabc_files.csv")       # where each file of the old site lies in the Common Crawl archive

SITE = "https://www.tabc.texas.gov/static/sites/default/files/"
CURRENT = {2018: "2021-05/local-option-elections-fy18.pdf", 2019: "2021-05/local-option-elections-fy19.pdf",
           2020: "2021-05/local-option-elections-fy20.pdf", 2021: "2022-01/nonfinancial-report-fiscal-year-2021.pdf"}
# The Texas State Library's web archive of the old site (collection 414), captured 5 March 2020 at the time given: the only
# place found with the whole scanned reports.
ARCHIVE = "https://wayback.archive-it.org/414/20200305{time}id_/https://www.tabc.state.tx.us/"
WHOLE = {f"AR{y}.pdf": (t, f"local_option_elections/wet_dry_history/TABC%20Annual%20Report%20FY%20{y}.pdf") for y, t in {
    1970: "061601", 1971: "061543", 1972: "061521", 1973: "061457", 1974: "061441", 1975: "061411", 1976: "061355", 1977: "061344",
    1978: "061334", 1979: "061322", 1981: "061228", 1982: "061210", 1983: "061152", 1985: "061054", 1986: "061036", 1987: "061015",
    1988: "060957", 1989: "060917", 1990: "060856", 1992: "060833", 1993: "060822"}.items()}
WHOLE["NFR2017.pdf"] = ("", "publications/agency_report_archives/NFR2017.pdf")

_MONTH = "January|February|March|April|May|June|July|August|September|October|November|December"
_DATE = re.compile(rf"\b({_MONTH})\s+(\d{{1,2}})\s*[.,]?\s+(\d{{4}})")
_START = re.compile(r"\b(?:An|On|Al|A)\s+(?:[\w-]+\s+){0,4}?elections?\s+(?:was|has|were)\s+(?:also\s+)?(?:held|called\s+for\s+(?:the|Justice))\b|"
                    rf"\bLocal\s+option\s+elections\s+were\s+held\s+on\s+(?:{_MONTH})|"
                    r"\bJustice\s+of\s+the\s+Peace\s+Precinct\s+\w+,\s+[\w\s]{3,25}County,\s+an\s+election\s+has\s+been\s+called\b", re.I)
_END = re.compile(r"WET-DRY STATUS|DETAIL STATEMENT OF COLLECTIONS")
_HEAD = re.compile(rf"(?:(?:Elections?|Options)\s+Held\s+(?:on\s+)?|^[ \t]*)((?:{_MONTH})\s+\d{{1,2}},\s*\d ?\d{{3}})(?=\.?[ \t]*$)", re.I | re.M)
_FURNITURE = re.compile(r"(?im)^\s*(?:addendum\s+[a-z](?:\.\d)?\s*\(?continued\)?|TABC-\d+|DocuSign Envelope.*|UNAUDITED|"
                        r"TEXAS ALCOHOLIC BEVERAGE COMMISSION \(458\)|\d{1,3}|[A-Z ]+ COUNTY)\s*$")
_VOTES = re.compile(r"(?:issue[sd]?|vote)\s+(pass+ed|past|failed|carried)\b[^0-9]{0,60}?([\d,]+)\s*FOR\b[\s,]*(?:and|to)?\s*([\d,]+)\s*"
                    r"(?:AGAINST|FOR\b|(?=\.))", re.I)
# Votes to end sales (FY2008-2009): no "passed", only the totals and what became of the area.
_ENDING = re.compile(r"For or Against (the legal sale of .+?)[.”\"]+ (?:The vote totals were|Voters chose to .+? by a vote of) "
                     r"([\d,]+) FOR and ([\d,]+) AGAINST", re.I)
_COUNT = r"by a vote of ([\d,]+) FOR(?: and)? ([\d,]+) AGAINST"
_BOTH = re.compile(rf"Both issues (passed|failed), the first {_COUNT},? and the second {_COUNT}", re.I)


_TYPOS = [(r"\blegal (?:same )?of\b", "legal sale of"), (r"\bmixed in beverages\b", "mixed beverages"),
          (r"\bissue of “mixed beverages\b", "issue of “the legal sale of mixed beverages")]
# Names (place, county) that the lists misspell or that changed: Clark renamed itself DISH in November 2005.
_NAMES = {("New Fairfield", "Wise"): "New Fairview", ("Cherino", "Nacogdoches"): "Chireno", ("Clark", "Denton"): "DISH"}
_COUNTIES = {"Elis": "Ellis", "McCullogh": "McCulloch", "Woods": "Wood"}
_WRONG_COUNTY = {("Melissa", "Grayson"): "Collin", ("Lockney", "Hale"): "Floyd"}
# The lists hold what the clerk first reported, now and then only the early votes. Where a county publishes its final count,
# it replaces the list's: Collin County, election summaries of 16 January 2007, 12 November 2008 and 7 May 2021; Tom Green
# County, canvass of 17 September 2004; Ellis County, report of 9 November 2007 (the list counts Midlothian's early votes
# twice) and canvass of 13 November 2008. Jasper: the list gives 504 to 497, 71 votes more than the other question on the
# same ballot drew; the Beaumont Enterprise reported 497 to 456 as the final count ("Ministerial Alliance looks to plug
# alcohol sales"). Haslet 2010: 3,337 for, where Tarrant County's official report has 337. Dallas 2010: the list has the
# votes of Dallas County only; the city's canvass (10 November 2010) adds those of Collin and Denton.
_FINAL = {("Allen", 8286, 4002): (9072, 4431), ("Murphy", 1070, 618): (1932, 1229), ("New Hope", 86, 37): (104, 45),
          ("Melissa", 815, 828): (816, 829), ("San Angelo", 8358, 2961): (8375, 2963),
          ("Jasper", 504, 497): (497, 456), ("Midlothian", 1468, 1425): (977, 933),
          ("Midlothian", 1823, 1068): (1218, 687),
          ("Waxahachie", 2693, 2572): (4880, 4694), ("Waxahachie", 3157, 2030): (5694, 3737),
          ("Haslet", 3337, 103): (337, 103),
          ("Dallas", 120072, 63103): (128846, 65890), ("Dallas", 132512, 49455): (141383, 52114)}
# Elections that cannot be used, with the reason: it is added to the title, and the row is rejected. The court cases are
# noted in the lists themselves (Rio Vista 2008: the list for 2009 has the repeat "by court order").
_DROP = {("Wortham", 170, 157): "a court declared the election void",
         ("Rio Vista", 118, 116): "contested in court and held again by court order on 4 November 2008",
         ("Rio Vista", 166, 153): "a court overturned the election",
         ("Winona", 94, 94): "a court overturned the election and ordered a new one, held on 3 November 2009",
         ("Richardson", 6817, 3224): "the list repeats the votes of Coppell",
         ("Pittsburg", 180, 219, "mixed drinks in restaurants only"):
             "the list repeats the votes on beer and wine; the commission's table of petitions says this one passed"}

# The list prints Troup's beer-and-wine question twice; its own closing sentence and the table of petitions name this one.
_QUESTION = {("Troup", 167, 178): "the legal sale of all alcoholic beverages for off-premises consumption only"}


def _curl(*args: str) -> bytes:
    return subprocess.run(["curl", "-sSL", "-A", "natural-experiments-research/0.1", "--max-time", "240", *args],
                          capture_output=True).stdout


def _crawled(r) -> bytes:
    """One file from Common Crawl: a gzip block at a known place, holding the crawler's notes, the web headers and the file."""
    for wait in (10, 30, 60, 0):
        raw = _curl("-r", f"{r.offset}-{r.offset + r.length - 1}", "https://data.commoncrawl.org/" + r.crawl_file)
        if raw.startswith(b"\x1f\x8b"):
            break
        time.sleep(wait)                                      # it refuses for a moment when asked too fast
    body = gzip.decompress(raw).split(b"\r\n\r\n", 2)[2].removesuffix(b"\r\n\r\n")
    for b in (body, body.removeprefix(b"\r\n")):
        if base64.b32encode(hashlib.sha1(b).digest()).decode() == r.sha1:
            return b
    raise ValueError(f"checksum differs: {r.file}")


def fetch(whole: bool = False) -> None:
    """Everything the module reads. whole=True also asks the State Library for the uncut scans; it answers "rate limit reached,
    please wait" after a dozen files and then for hours, so one file every two minutes, and it stops at the first refusal."""
    library = DIR / "library"
    (library / "cut").mkdir(parents=True, exist_ok=True)
    for r in pd.read_csv(FILES).itertuples():
        if not (library / r.file).exists():
            (library / r.file).write_bytes(_crawled(r))
            time.sleep(3)
    for p in CURRENT.values():
        if not (DIR / Path(p).name).exists():
            curl(DIR / Path(p).name, SITE + p)
            time.sleep(2)
    for name, (t, path) in WHOLE.items() if whole else []:
        if not (library / name).exists():
            pdf = _curl(ARCHIVE.format(time=t) + path)
            if not pdf.startswith(b"%PDF"):
                print("refused, try again tomorrow:", name)
                break
            (library / name).write_bytes(pdf)
            time.sleep(120)


def _entries(text: str):
    """One election at a time: (date in the heading above it, its paragraph)."""
    first = _START.search(text)
    if not first:
        return
    end = _END.search(text, first.start())
    text = _FURNITURE.sub("", text[:end.start() if end else None].replace("\f", "\n"))
    marks = [m.start() for m in _START.finditer(text)] + [len(text)]
    heads = [(m.start(), m[1]) for m in _HEAD.finditer(text)]
    for a, b in zip(marks, marks[1:]):
        above = [d for p, d in heads if p < a]
        entry = re.sub(r"\s+", " ", _HEAD.sub(" ", text[a:b])).strip()
        for wrong, right in _TYPOS:
            entry = re.sub(wrong, right, entry)
        yield above[-1] if above else None, entry


def _date(head: str | None, intro: str, fiscal_year: int):
    """The heading's date if there is one; the year is the one that fits the list (1 September to 31 August)."""
    m = _DATE.search(head or "") or _DATE.search(re.sub(r"existed (?:on|in) .+?\d{4}", "", intro))
    if not m:
        return pd.NaT
    d = pd.Timestamp(f"{m[1]} {m[2]}, 2000")
    return d.replace(year=fiscal_year - (d.month >= 9))


def _place(intro: str) -> tuple:
    """Name, kind of government, kind of district, county."""
    s = re.sub(rf"(?<!existed )\bon\s+(?:{_MONTH})\s+\d{{1,2}}\s*[.,]?\s+\d{{4}}\s*,?", " ", intro)
    s = re.sub(r"\s+", " ", s).replace("City of City of", "City of").replace("formerly known as the City", "former City")
    m = re.search(r"\b(former )?(City|Town|Village) of ([^,]+?)( as it existed on [A-Z]\w+ \d+, \d{4})?, (.+?) Count(?:y|ies)\b", s)
    if m:
        county = ", ".join(c for c in re.split(r"[,\s]*(?:,| and |&)\s*", m[5]) if c)
        if m[1] or m[4]:
            return f"Former {m[2]} of {m[3]}", "special_district", "other", county
        return m[3], "municipality", None, county
    m = re.search(r"(Justice of (?:the )?Peace,? |JP |Justice |of )(?:Precincts?|Pct\.?)\s*(?:No\.?|Number|#)?\s*([\dA-Z][\dA-Z/&-]*)(.*?)$", s, re.I)
    if m:
        c = re.search(r"([A-Z][\w']*(?: [A-Z][\w']*){0,2}) County", m[3]) or re.search(r"for ([A-Z][\w']*(?: [A-Z][\w']*){0,2}) County", s)
        old = re.search(r"as it existed in (\d{4})", s)
        county = c[1] if c else None
        justice = "" if m[1].lower() == "of " else "Justice "
        return f"{justice}Precinct {m[2]}{f' as of {old[1]}' if old else ''}, {county} County", "special_district", "other", county
    m = re.search(r"\bfor the ([A-Z][^,]+), ([A-Z][^,]+) County\b", s)        # "City of" forgotten
    if m:
        return m[1].removeprefix("City "), "municipality", None, m[2]
    m = re.search(r"\b(?:for|in) (?:the )?([A-Z][\w']*(?: [A-Z][\w']*){0,2}) County", s)
    if m:
        return f"{m[1]} County", "county", None, m[1]
    return None, None, None, None


# The ballot questions the law allows (Election Code 501.035), as short words for the direction tag. First match wins.
_WHAT = [(r"holder of (?:a )?winery", "wine at wineries"), (r"mixed beverages?.*(?:restaurant|food and beverage)", "mixed drinks in restaurants only"),
         (r"all alcoholic beverages?.*including mixed", "all alcohol including mixed drinks"),
         (r"all alcoholic beverages?.*except mixed", "all alcohol except mixed drinks"),
         (r"all alcoholic beverages?.*off.?\s?premise", "off-premise sale of all alcohol"),
         (r"beer and wine.*off.?\s?premise", "off-premise beer and wine"), (r"beer and wine.*on.?\s?premise", "on-premise beer and wine"),
         (r"beer and wine", "beer and wine"), (r"\bwine.*off.?\s?premise", "off-premise wine"),
         (r"beer.*off.?\s?premise", "off-premise beer"), (r"beer.*on.?\s?premise", "on-premise beer"),
         (r"mixed beverages?$", "mixed drinks"), (r"beer$", "beer"), (r"all alcoholic beverages?$", "all alcohol")]


def _kind(words: str) -> str | None:
    return next((w for rx, w in _WHAT if re.search(rx, re.sub(r"[\"“”'‘’]", "", words).strip(" .,"), re.I)), None)


def _before(rest: str) -> tuple[str, bool]:
    """What the area allowed before the vote, in one of three words, and whether the vote was about ending just that.

    A vote to end sales reads "The legal sale of ..." too. It shows in the closing sentence: the area already allowed this
    kind of sale, and "remains wet" for it after a yes, or "became dry" after a no.
    """
    parts = re.split(r"(?:and |but )?(?:is now|now is|became|remain|(?:is )?after the election|After the election|Now after)", rest)
    s = next((x for x in parts if re.search(r"\bwet\b|\bdry\b", x)), "")
    if re.search(r"in (?:large )?part|in various parts|most part|portion|partial|largely", s):
        return "partly wet", ""
    if not re.search(r"\bwet\b", s):
        return "dry" if s else "", ""
    allowed = re.split(r"[\"“”]? (?:before|prior to) the election", s)[0]
    after = rest[rest.find(s) + len(s):]
    if re.search(r"^(?:and |but )?(?:became|is now|remains) [\"“]?dry|^(?:and |but )?remains [\"“]?wet", after) and not re.search(r"\balso\b|annex|throughout", after):
        return "wet for some kinds", _kind(allowed) or ""
    return "wet for some kinds", ""


def _title(issue: str, before: str, ends: bool = False, drop: str = "") -> str | None:
    """The question, which way "yes" points, and what was legal before. None when the direction is not clear."""
    ends = ends or issue.startswith("For or Against ")
    q, what = re.sub(r"[\"“”'‘’]", "", issue).strip(" .,"), _kind(issue)
    q = re.sub(r"^(?:the )?issue of ", "", q, flags=re.I)
    if not what or not re.search(r"\bsales?\b", q, re.I):
        return None
    yes = f"prohibits {what}" if re.search(r"prohibit", q, re.I) else f"keeps {what} legal" if ends else f"legalises {what}"
    return f"{q[0].upper()}{q[1:]} [yes={yes}{f'; {before} before' if before and not (ends and before != 'partly wet') else ''}]" + \
        (f" {{dropped: {drop}}}" if drop else "")


def _questions(text: str):
    """One question at a time: date in the heading, words before the question, question, result, votes, words after."""
    for head, e in _entries(text):
        both = _BOTH.search(e)
        if both:
            q = re.search(r"\bon two issues:\s*\(1\)(.+?)and\s*\(2\)(.+)$", e[:both.start()], re.I)
            for i in (0, 1):
                yield head, e[:q.start()], q[i + 1], both[1], both[2 + 2 * i], both[3 + 2 * i], e[both.end():]
            continue
        v = _ENDING.search(e)
        if v:
            stays = re.search(r"remains? “?wet”?|(?:is )?(?:after the election )?now “?dry”?", e[v.end():])
            yield head, e[:v.start()], "For or Against " + v[1], "passed" if "wet" in stays[0] else "failed", v[2], v[3], e[v.end():]
            continue
        v = _VOTES.search(e)
        q = v and (re.search(r"\bissue[sd]?\b(?:\s+of)?\s*:?\s*(.+?)\s*(?:\b(?:The|This)\s*)?$", e[:v.start()], re.I) or
                   re.search(r"\bon\s+[“\"](the legal sale .+?)\s*(?:\bThe\s*)?$", e[:v.start()], re.I))
        if not q:
            raise ValueError(f"not understood: {e[:300]}")
        yield head, e[:q.start()], q[1], v[1], v[2], v[3], e[v.end():]


def _typed(fiscal_year: int, path: Path) -> pd.DataFrame:
    text = subprocess.run(["pdftotext", "-layout", str(path), "-"], check=True, capture_output=True, text=True).stdout
    rows = []
    for n, (head, intro, issue, result, yes, no, rest) in enumerate(_questions(text), 1):
        same_day = bool(re.search(r"\bOn\s+the\s+same\s+date,?\s*$", rows[-1]["rest"])) if rows else False
        name, kind, district, county = _place(intro)
        for wrong, right in _COUNTIES.items():
            name, county = name.replace(wrong + " County", right + " County"), re.sub(rf"\b{wrong}\b", right, county)
        name, county = _NAMES.get((name, county), name), _WRONG_COUNTY.get((name, county), county)
        count = int(yes.replace(",", "")), int(no.replace(",", ""))
        yes, no = _FINAL.get((name, *count), count)
        issue = _QUESTION.get((name, *count), issue)
        date = rows[-1]["date"] if same_day else _date(head, intro, fiscal_year)
        rows.append(dict(source_ref=f"{path.name} entry {n}", date=date,
                         gov_name=name, gov_type=kind, district_kind=district, county=county, issue=issue, rest=rest, same_day=same_day,
                         drop=_DROP.get((name, *count)) or _DROP.get((name, *count, _kind(issue)), ""), yes=yes, no=no,
                         passed=result.lower() != "failed", fiscal_year=fiscal_year))
    d = pd.DataFrame(rows)
    # when two questions share one closing sentence, it follows the second
    shared = d["rest"].str.contains(r"same\s+date,?\s*$") & d["same_day"].shift(-1, fill_value=False)
    status = d["rest"].mask(shared, d["rest"].shift(-1)).map(_before)
    d["title"] = [_title(q, was, bool(ended) and ended == _kind(q), x) for q, (was, ended), x in zip(d["issue"], status, d["drop"])]
    d["passed"] = d["passed"].astype(object).mask(d["drop"].ne(""), None)
    return d.drop(columns=["issue", "rest", "same_day", "drop"])


def _scanned() -> pd.DataFrame:
    d = pd.read_csv(SCANS, dtype={"page": str})
    county = d["county"]
    city = d["place"].str.extract(r"^(?:City|Town|Village) of (.+)$")[0]
    pct = d["place"].str.extract(r"^Precinct (.+)$")[0]
    former = d["place"].where(d["place"].str.startswith("Former "))
    name = city.fillna("Justice Precinct " + pct + ", " + county + " County").fillna(former).fillna(county + " County")
    other = pct.notna() | former.notna()
    kind = pd.Series("county", index=d.index).mask(city.notna(), "municipality").mask(other, "special_district")
    ask = d["yes_means"].map({"prohibits": "Prohibiting the legal sale of "}).fillna("The legal sale of ")
    report = d["fiscal_year"].map(lambda y: f"AR{y}.pdf" if y < 1997 else f"NFR{y}.pdf")
    return pd.DataFrame(dict(
        source_ref=report + " page " + d["page"], date=pd.to_datetime(d["date"]), gov_name=name,
        gov_type=kind, district_kind=other.map({True: "other", False: None}), county=county,
        title=[_title(a + i, b, e == "keeps legal") for a, i, b, e in zip(ask, d["issue"], d["before"].fillna(""), d["yes_means"])],
        yes=d["yes"], no=d["no"],
        passed=d["result"].map({"P": True, "F": False}), fiscal_year=d["fiscal_year"]))


def load() -> pd.DataFrame:
    library = DIR / "library"
    files = {1900 + y if y > 50 else 2000 + y: library / f"FY{y:02}.pdf" for y in [*range(97, 100), *range(17)]}
    files |= {y: DIR / Path(p).name for y, p in CURRENT.items()}
    scanned = _scanned()
    if (library / "NFR2017.pdf").exists():                   # the whole report, once somebody has it, replaces the part read
        files[2017], scanned = library / "NFR2017.pdf", scanned[scanned["fiscal_year"].ne(2017)]
    d = pd.concat([_typed(y, f) for y, f in sorted(files.items())] + [scanned], ignore_index=True)
    unclear = d["title"].isna()
    if unclear.any():
        print(f"left out, direction of the vote not clear: {unclear.sum()}")
    d = d[~unclear]
    return d.assign(source="tx_tabc", state="TX", mechanism="alcohol", purpose="other", new_or_renewal="unknown", threshold=50.0,
                    passed_basis="official")


if __name__ == "__main__":
    save("tx_tabc", load(), public=True)
