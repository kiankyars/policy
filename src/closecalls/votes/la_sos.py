"""Louisiana: parish, city, school-board and district propositions, 1986 to now, from the Secretary of State.

Source. One workbook per election with the votes of every race by precinct, linked from https://voterportal.sos.la.gov.
Louisiana puts nearly every local tax, every bond issue backed by property tax and every charter change to the voters of
the place that would pay. This is the state's full list, for parishes and cities as well as some 1,500 districts for fire,
roads, drainage, recreation, hospitals ... (Small property taxes that the constitution allows without a vote are not in it.)
The titles are terse: "Fire Prot. Dist. No. 1 -- 7.02 Mills Renewal - BOC - 10 Yrs.". la_sos_names.py reads the
government from the first half, measure() below reads the rest, and la_sos_agendas.py adds the wording of the State Bond
Commission's agendas where there is one (2011 on). Votes from several parishes are already added up in the workbooks.

Results. The workbooks give counts, not outcomes, so the result is worked out from the counts and the law:
  * Taxes, bonds, charters: a majority of those voting. Constitution art. VI, sections 5(C), 26, 27, 29, 32, 33 and 39,
    and art. VIII, section 13(C) (https://senate.la.gov/Documents/Constitution/Article6.htm and .../Article8.htm).
    There is no least turnout. The same for alcohol (R.S. 26:588), new municipalities (33:3), the sale of a utility
    (33:4341), 911 charges (33:9106) and neighbourhood districts (33:9061 on), see https://www.legis.la.gov/legis/laws_toc.aspx.
  * Two thirds to move a parish seat (art. VI, section 1(C)).
  * Five neighbourhood districts of New Orleans once needed more: Lake Willow (two thirds until Act 481 of 2010), Spring
    Lake (two thirds until Act 1216 of 2003), Lake Oaks (two thirds until Act 199 of 2004), Lake Forest Estates (three
    quarters until Act 771 of 2003) and Huntington Park (two thirds until Act 773 of 2003, before its first vote). The
    state's own titles say "2/3 majority req." for the first two, and for no other question.
  * A merger of a district into its parish needs a majority in both (art. VI, section 16). St. Bernard's water and sewer
    questions of 1993 are left out for that reason: one count cannot tell the result.

New or renewal. Most Louisiana taxes run for ten years and are then voted again. The state's titles mark renewals
reliably only from 1991 to May 1998 and since December 2016. For the years between, and as a check in the marked years,
status() compares each question with the same government's earlier taxes: one at the same rate whose term is running out
makes it a renewal. What neither the title nor the record settles is "unknown".

Limits. The state has no local propositions on file for 1982-85, October 1986 to March 1987 and May 1987 to 1989. Titles
of 1991-94 often say only "Tax" or "Proposition No. 1". Seven early questions with a clearly incomplete count, cancelled
ones, one that a court voided and recalls are left out.
"""
from __future__ import annotations

import collections
import html
import re
import subprocess
import time
import urllib.parse
import zipfile

import pandas as pd

from ..geo import RAW
from ..purpose import purpose_from_text
from ..schema import computed_result
from . import la_sos_agendas as agendas
from .common import save
from .la_sos_names import PARISH, government

DIR = RAW / "la_sos"
URL = ("https://s3-us-west-2.amazonaws.com/mediaresults.sos.la.gov/HumanReadableElectionResults/{ymd}/"
       "Election+Results+({mdy}).xlsx")
AGENDAS = "https://wwwcfprd.doa.louisiana.gov/boardsandcommissions/"
ELECTIONS = """
    19820911 19821102 19831022 19831119 19840929 19850330 19860118 19860201 19860405 19860503 19860719 19860927 19861104 19870307
    19870404 19871024 19871121 19880308 19880416 19880604 19881001 19881108 19890121 19890218 19890401 19890429 19891007 19891118
    19900120 19900203 19900303 19900310 19900407 19900505 19901006 19901106 19901208 19910223 19910323 19910420 19910504 19910713
    19910831 19910914 19911019 19911116 19911214 19920118 19920310 19920411 19920509 19920613 19920718 19921003 19921103 19921205
    19930116 19930306 19930403 19930501 19930529 19930717 19930814 19930821 19931016 19931030 19931113 19940115 19940205 19940305
    19940326 19940430 19940521 19940716 19941001 19941108 19941210 19950121 19950204 19950304 19950401 19950429 19950715 19950909
    19950923 19951021 19951118 19951216 19960120 19960312 19960420 19960511 19960615 19960720 19960817 19960824 19960921 19961105
    19961207 19970118 19970405 19970503 19970719 19970927 19971018 19971025 19971115 19971213 19980117 19980207 19980307 19980404
    19980502 19980613 19980620 19980718 19981003 19981103 19981205 19990116 19990206 19990227 19990306 19990327 19990501 19990529
    19990717 19991023 19991120 19991218 20000115 20000314 20000415 20000715 20001007 20001107 20001209 20010120 20010210 20010217
    20010310 20010317 20010407 20010505 20010602 20010721 20010818 20011020 20011117 20011124 20011215 20020119 20020202 20020302
    20020406 20020504 20020720 20021005 20021012 20021105 20021207 20030118 20030215 20030315 20030405 20030503 20030719 20031004
    20031115 20040117 20040309 20040417 20040717 20040918 20041102 20041204 20050115 20050129 20050226 20050305 20050402 20050423
    20050521 20050604 20050709 20050716 20051015 20051112 20051210 20060121 20060401 20060422 20060429 20060520 20060527 20060715
    20060930 20061107 20061209 20070224 20070310 20070331 20070505 20070721 20071020 20071117 20071215 20080209 20080308 20080405
    20080503 20080719 20081004 20081104 20081206 20090307 20090404 20090502 20090530 20090801 20090829 20091017 20091114 20100206
    20100306 20100327 20100501 20100529 20100828 20101002 20101102 20110122 20110219 20110402 20110430 20110716 20111022 20111119
    20111217 20120324 20120421 20120519 20121106 20121208 20130302 20130406 20130504 20131019 20131116 20140201 20140315 20140405
    20140503 20140531 20141104 20141206 20150221 20150328 20150502 20151024 20151121 20160305 20160409 20160514 20161108 20161210
    20170325 20170429 20170527 20171014 20171118 20180217 20180324 20180428 20181106 20181208 20190112 20190223 20190330 20190504
    20191012 20191116 20200711 20200815 20201103 20201205 20210320 20210424 20210612 20211113 20211211 20220115 20220326 20220430
    20220604 20221108 20221210 20230114 20230218 20230325 20230429 20231014 20231118 20231216 20240323 20240427 20241105 20241207
    20250215 20250329 20250503 20250816 20251011 20251115 20260207 20260314 20260516 20260627 20261103
""".split()


def _download(url: str, out) -> None:
    subprocess.run(["curl", "-sS", "-f", "-L", "--max-time", "120", "-A", "natural-experiments-research/0.1", "-o", str(out), url], check=True)
    time.sleep(1)


def fetch() -> None:
    """Download what is missing: one workbook per election, and the State Bond Commission's agendas as text."""
    folder = DIR / "agendas"
    folder.mkdir(parents=True, exist_ok=True)
    for ymd in ELECTIONS:
        out = DIR / f"{ymd}.xlsx"
        if not out.exists():
            _download(URL.format(ymd=ymd, mdy=f"{ymd[4:6]}-{ymd[6:]}-{ymd[:4]}"), out)
    _download(AGENDAS + "viewMeetingNotices.cfm?board=422", folder / "list.html")
    for link in re.findall(r'href="([^"]*\.pdf)"', (folder / "list.html").read_text(errors="replace"), re.I):
        link = html.unescape(link)
        pdf = folder / re.sub(r"[^A-Za-z0-9._-]+", "_", link.split("/")[-1])
        if not pdf.with_suffix(".txt").exists():
            _download(AGENDAS + urllib.parse.quote(link), pdf)
            subprocess.run(["pdftotext", "-layout", str(pdf), str(pdf.with_suffix(".txt"))], check=True)


# ---------------------------------------------------------------- 1. the workbooks

_ROW = re.compile(r"<x:row(?: [^>]*?)?(?:/>|(?<!/)>(.*?)</x:row>)", re.S)
_CELL = re.compile(r"<x:c(?: [^>]*?)?(?:/>|(?<!/)>(?:<x:is><x:t(?: [^>]*)?>(.*?)</x:t></x:is>|<x:v>(.*?)</x:v>)?</x:c>)", re.S)


def _sheets(path):
    """(sheet name, rows) for each sheet. The files are plain XML, and reading them so is 20 times faster than openpyxl."""
    z = zipfile.ZipFile(path)
    rel = {i: t for t, i in re.findall(r'Target="([^"]+)" Id="([^"]+)"', z.read("xl/_rels/workbook.xml.rels").decode("utf-8-sig"))}
    for name, rid in re.findall(r'<x:sheet name="([^"]*)" sheetId="\d+" r:id="([^"]+)"', z.read("xl/workbook.xml").decode("utf-8-sig")):
        rows = [[html.unescape(c[1]) if c[1] is not None else c[2] for c in _CELL.finditer(m[1] or "")]
                for m in _ROW.finditer(z.read(rel[rid].lstrip("/")).decode("utf-8-sig"))]
        yield html.unescape(name), rows


def _propositions(path) -> list[dict]:
    """One entry per yes/no question: total votes, and the rows (parishes or precincts) that make it up."""
    out = []
    for sheet, rows in _sheets(path):
        if sheet == "Multi-Parish(Precinct)":     # the same races as Multi-Parish(Parish), in finer detail
            continue
        title = choices = cur = None
        for i, r in enumerate(rows):
            if not any(x is not None for x in r):
                continue
            if r[0] is not None and all(x is None for x in r[1:]):
                title, choices, cur, at = re.sub(r"\s+", " ", r[0]).strip(), None, None, i + 1
            elif r[0] is None:
                choices = choices or [(x or "").strip().upper() for x in r[1:]]
            elif choices in (["YES", "NO"], ["FOR", "AGAINST"]):
                votes = tuple(int(float(x or 0)) for x in r[1:3])
                if r[0] == "Total Votes":
                    cur = dict(sheet=sheet, row=at, title=title, choices=choices, yes=votes[0], no=votes[1], parts=[])
                    out.append(cur)
                elif cur:
                    cur["parts"].append((r[0].strip(), votes))
    for p in out:
        if [sum(v[i] for _, v in p["parts"]) for i in (0, 1)] != [p["yes"], p["no"]]:
            raise ValueError(f"{path.name} {p['sheet']} row {p['row']}: precincts do not add up to the total")
    return out


# ---------------------------------------------------------------- 2. what was asked: the words after the dashes

_QTY = r"(?:(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d*\.\d+|\d+)(?:[ -]+(\d+)/(\d+))?|(\d+)/(\d+))"
_MILLS = re.compile(rf"(?<![\d./]){_QTY}\s*-?\s*(?:mil+s?(?:\b|(?=[A-Z]))|m(?= Courthouse))", re.I)
_PERCENT = re.compile(rf"(?<![\d./]){_QTY}\s*(?:of (?:1|one)\s*)?(?:%|percent\b|cents?\b)", re.I)
_DOLLARS = re.compile(r"\$\s*(\d[\d,]*(?:\.\d+)?|\.\d+)\s*(Million|Mil|MM|M|K)?(?![a-z])|"
                      r"(?<![\d,.$])(\d{1,3}(?:,\d{3}){2,}(?![\d,])|\d{3},\d{3}(?= Bond)|[\d.]+M(?= Bond))", re.I)
_YEARS = re.compile(r"(?<![\d.])(\d{1,2})\s*-?\s*(?:Yr?s?(?=[^a-z]|$)|Year\w*|Yers?\b|Yrs)|(?<=PC-)(\d)Y\b", re.I)
_PERPETUAL = re.compile(r"\bPerp|\bIndefinite|\bPermanent", re.I)
_BODY = re.compile(                          # who called the election: "PJ", "Mayor & BOA", "Bd. of Comm.", "Sheriff" ...
    r"\b(?:P\.? ?J\b\.?|Police Jury|Pol\. Jury|Par(?:ish|\.)? (?:Council|Commission|Comm\.|Coun\.|C(?:ou)?nc?l\.?|School Board)|P\.? ?C\b\.?|M\.?C\b|Metro\w*\.? (?:Council|Coun\.)|"
    r"S\.? ?B\b\.?|Sch(?:ool|\.)? ?(?:Board|Bd\b\.?)|BOC|B\.O\.C\.?|Bd\.? ?of ?(?:Comm?\w*|Sup\w*|Trust\w*|Ald\w*|Dir\w*|Waterworks Comm)\b\.?|Board of (?:Comm|Sup|Trust|Ald|Dir)\w*|BO Comissioners|"
    r"BOS|BOD|BOT|C\.?C\b|(?:City|Town|Village|Cty\.|Comm\.)[- ]*(?:Parish )?(?:C(?:ou)?ncl?|Coun|Council|Commission|C(?:ou)?n\.?cl)\b\.?|Council(?:men)?\b|Coun\.|C(?:ou)?ncl\b\.?|"
    r"M ?& ?(?:BOA|BOT|CC|TC|VC|C|A)\b|MCC|TC\b|VC\b|BOA\b|"
    r"M(?:ay(?:or|\.)?|y\.) ?(?:&|and|/|,)? ?(?:the )?(?:Bd\b\.?(?: ?of ?(?:Ald\w*|Trust\w*)\.?)?|Ald\w*\.?|(?:City|Town|Village)? ?C(?:oun(?:cil(?:men)?)?|C|ncl)\b\.?|BOA|TC|VC|BOT|Board of \w+|Commission|Comm\.)|"
    r"Bd\. of Ald\w*\.?|Sheriff|Assessor|D\.?A\b|Gov\.|Mayor|Ald\.|Downtown Dev\. Auth\.|DDD)(?![a-z])", re.I)
_RENEWAL = re.compile(r"Renew|Renwl|\bRen\b|\bContin|\bCont\b(?!rib)|\bExt\b|Extension|\bExtend|Reded|\bRe-?Impos", re.I)
_IN_LIEU = re.compile(r"\bIn[- ]?Lieu|\bReplac", re.I)
_MORE = re.compile(r"(?<!Salary )\bIncr(?:ease)?\b(?! (?:Comp|Council|Penalty))|\bAdd(?:itional|['l.]{1,2})|\bNew\b(?! (?:Orleans|Iberia|Roads|Llano|Calvin))", re.I)

_ASK = [(k, re.compile(p, re.I if k != "governance" else 0)) for k, p in [
    ("alcohol", r"Wet ?(?:/|&|and|-)? ?Dry|Alc(?:oh|h|\b|\.)|\bABP\b|High/Low|\bBev\b|Restaurants?\b|\bRest\.|Sunday Sales|\bW/D\b"),
    ("other", r"Gaming|Video Poker|Casino|Fantasy|Sports Wager|Off ?-?track|Racing|Wager|Bingo|Stock Law|Livestock|Exempt|Drill\w* Rig|Disabled Vet|Hazardous Waste|"
              r"\bSale of (?!Alc)|\bSell\b|\bSale and/or|\bSale - |\bSystem Sale|Hospital Sale|\bLease\b|Franchise|Assum\w+ (?:of |Out\w+ )?Debt|Outstanding Debt|Surrender powers|LEPA|"
              r"Official Journal|Repeal Ord|construciton DL|Rental Increase"),
    ("governance", r"HRC|H\.R\.C|Charter|CHARTER|Term [Ll]imit|\bArt\b|\bSecs?\b|Section|\bAmend(?!ing Mill)|\bAmd\b|Appoint|\bAppt|Elect(?:ed)?\b|Marshal|\bCOP\b|Lawrason|Incorp|Annex|Merge|"
                   r"Consolidation of G|Consol(?:idate|idation)|Reapport|Reduce the N|Par(?:ish)? Seat|Abolish|Plan of Gov|Civil Service|District Expansion|"
                   r"Council (?:Pres|Legal)|Conflicts of|Chief Qual|Disability of|Judicial|JDC|Gov\w*\. Misc"),
]]
_BOND = re.compile(r"\bBonds?(?:\b|(?=[- ]))|\d ?Bonds?|(?<=\d )BD\b|\bG\.?O\.?B?s?\b(?! )|\bGOB\b|\bObl\w*\.?(?: Bond)?|Indebted|Debt Consol", re.I)
_SALES = re.compile(r"\bS ?[&/] ?U\b|\bSales\b|\bS\. ?Tax\b|%|\bcents?\b|percent", re.I)
_HOTEL = re.compile(r"Hotel|Occup|Motel|Lodging|Tourism", re.I)
_VISITORS = re.compile(r"Conv\w*\.? (?:&|and) (?:Tour|Vis)|Tourist|Visit Baton", re.I)          # visitor bureaus live on a hotel tax
_FEE = re.compile(r"\bParcel|\bFees?\b|\bS(?:er\w*|vc|rv)\b\.? ?(?:Ch|Tax)|Chrg|\bCharge|Assessment|\b911\b|\bToll|Front-Foot|Documentary|Immovables|Acreage|\bAnnual Serv|\bAnnual (?:Sec|Tax)|\bAnnum|"
                  r"Security Enhance|\btariff|\$\d+ mo\b", re.I)
_PROPERTY = re.compile(r"\bMill|\dMill|Ad Val|Property Tax", re.I)
_BARE_RATE = re.compile(r"(?<![\d$./-])(\d{1,2}\.\d{2,3})(?![\d%])")             # "Prop. #3 - 8.12 - PJ - 5 Yrs."


def _quantity(m) -> float:
    whole, a, b, c, d = m.groups()[:5]
    if whole is None:
        return int(c) / int(d)
    return float(whole.replace(",", "")) + (int(a) / int(b) if a else 0)


def _dollars(m) -> float:
    if m[3]:
        return float(m[3].replace(",", "")) if m[3][-1] not in "Mm" else float(m[3][:-1]) * 1e6
    scale = {"k": 1e3, "m": 1e6, "mm": 1e6, "mil": 1e6, "million": 1e6}.get((m[2] or "").lower(), 1)
    return float(m[1].replace(",", "").rstrip(".")) * scale


def _one(values):
    """The amount, if the title gives exactly one."""
    values = {round(v, 6) for v in values}
    return values.pop() if len(values) == 1 else None


def measure(title: str) -> dict:
    """Mechanism, amount, term in years, renewal wording, and the words that say what the money is for.

    The mechanism can come out as "tax" when the title says no more than that, and as "silent" when it says nothing
    ("P/W School Board -- Proposition No. 2"). _rows() settles the first; the second is filed under "other".
    """
    title = title.replace("\u2019", "'").replace("¢", " cent").replace("½", " 1/2")
    title = re.sub(r"\$(\d{1,2})\.(\d{3},\d{3})\b", r"$\1,\2", title)                       # "$7.900,000"
    title = re.sub(r"(\d/\d+) (?=S ?[&/] ?U|Sales)", r"\1% ", title)
    title = re.sub(r"(?:\b(?:One|Ten) ?)?\((\d+(?:\.\d+)?)\) ?(?=mill)", r"\1 ", title, flags=re.I)        # "One(1) Mill", "(23.5) mills"
    title = re.sub(r"\b(Mill)(?:age|s) ?- ?(\d+\.\d+)\b(?! ?mill)", r"\2 \1s", title, flags=re.I)          # "Millage - 2.50"
    title = re.sub(r"(?<![\d.$])((?:\d\d|[3-9])\.\d\d) (?:S ?& ?U )?(?=tax)", r"\1 Mills ", title, flags=re.I)   # "5.12 S&U Tax": no sales tax is that high
    head, tail = re.split(r"\s*--\s*", title, maxsplit=1)
    inside = [w for w in re.findall(r"\(([^)]*)\)", head) if not re.fullmatch(r"#?\d+|[A-Z]\d*|Wards?[ \d,&-]+", w.strip())]
    after = re.search(r"\b(?:Prop\w*\.?|HRC|Home Rule|Charter|Renewal|Continuation|Cont\.)[^-]*$", head)
    text = " ; ".join([tail, *inside, after[0] if after else ""])
    text = re.sub(r"\bProp(?:osition|s)?\b\.? ?(?:No\. ?|# ?)?(?:\d+|[A-Z]\b|I{1,3}\b)?(?: of \d+)?", " ", text)
    plain = _BODY.sub(" ", text)

    ask = next((k for k, rx in _ASK if rx.search(plain)), None)
    if ask is None and not re.search(r"\bTax\b|Mill|Bond|\$|%", tail):
        ask = next((k for k, rx in _ASK if rx.search(head)), None)          # "Alcoholic Beverages -- Old Ward 2 -- Proposition No. 1"
    if re.search(r"Village of Longstreet -- Prop #[1-5]$", title):          # the five standard questions of R.S. 26:588, by number only
        ask = "alcohol"
    money = [_dollars(m) for m in _DOLLARS.finditer(text)]
    large = [v for v in money if v >= 25_000]
    mills = [_quantity(m) for m in _MILLS.finditer(text)]
    share = [_quantity(m) for m in _PERCENT.finditer(text)]
    years = _YEARS.search(text)
    term = int(years[1] or years[2]) if years else (999 if _PERPETUAL.search(text) else None)
    marks = f"{plain} ; {head}"
    mark = "renewal" if _RENEWAL.search(marks) else "in lieu" if _IN_LIEU.search(marks) else ""
    amount = kind = None
    if ask and not (mills or large):
        mech = ask
    elif _BOND.search(plain) or (large and not mills):
        mech, amount, kind = "bond", _one(large), "principal"
    elif mills or (_PROPERTY.search(plain) and not money):
        mech, amount, kind = "property_tax", _one(m for m in mills if m >= .01), "rate_mills"       # Winn's ".005 Mills" are 5 mills or a slip
        if _SALES.search(re.sub(r"\([^)]*%[^)]*\)", "", plain)) and share:
            mech, amount = "sales_tax", None                                # "1/2% S&U & 9.9 Mills": one question, two taxes
    elif _HOTEL.search(plain) or (_VISITORS.search(head) and share):
        mech, amount, kind = "other_tax", _one(share), "rate_percent"
    elif _FEE.search(plain) or (money and re.search(r"\bTax(?:es)?\b|^\s*\$\d+\.\d\d\b", plain)):
        mech, amount, kind = ("other_tax", _one(money), "unknown") if money else ("other_tax", _one(share), "rate_percent")
    elif _SALES.search(plain):
        mech, amount, kind = "sales_tax", _one(share), "rate_percent"
    elif rate := _BARE_RATE.search(plain):
        mech, amount, kind = "property_tax", float(rate[1]), "rate_mills"
    else:
        mech = "tax" if re.search(r"\bTax", plain, re.I) or mark else "silent"
    return dict(mechanism=mech, amount=amount, amount_kind=kind if amount is not None else None, years=term, mark=mark,
                more=_MORE.search(marks) is not None, less=re.search(r"Reduc|Decreas", plain) is not None, text=plain)


def _kind_of_tax(gov_type: str, district_kind: str | None, mark: str) -> str:
    """What a bare "Tax" is (nearly all from 1990-95).

    Property tax where that is what such a government asked for at least nine times in ten when the state did say (1995-2002),
    or where its sales taxes were always labelled. Cities, sheriffs and school boards ask for both, so theirs is "other_tax".
    """
    if district_kind == "sales_tax":
        return "sales_tax"
    if gov_type == "municipality" or district_kind in ("law_enforcement", "communications", "neighborhood"):
        return "other_tax"
    return "other_tax" if gov_type == "school_district" and mark != "renewal" else "property_tax"


# ---------------------------------------------------------------- 3. new or renewal

MONEY = ("property_tax", "sales_tax", "other_tax")


def _years_between(q: dict, r: dict) -> float:
    return (pd.Timestamp(r["ymd"]) - pd.Timestamp(q["ymd"])).days / 365.25


def _runs_out(q: dict, r: dict) -> bool:
    """Would tax r begin about when tax q ends? By first levy years where the agendas give them, else by election dates.

    A question for the same rate that starts two or more years before the old tax ends asks for a second tax on top.
    A term that the title does not give is taken as ten years, by far the most common.
    """
    term = q["years"] if q["years"] and q["years"] < 900 else 10
    if r["mechanism"] == "sales_tax" and (r["years"] or 0) > 900 and r["mark"] != "renewal":       # a permanent tax does not renew a ten-year one
        return False
    if r["start"] is None:
        return -3.5 <= _years_between(q, r) - term <= 3
    first, last = (q["start"], q["start"]) if q["start"] else (int(q["ymd"][:4]), int(q["ymd"][:4]) + 2)     # levies start 0 to 2 years after the vote
    return first + term - 1 <= r["start"] <= last + term + 3


def _earlier_taxes(rows: list[dict]) -> None:
    """Look back at the same government's taxes that passed: is one of them running out, and at what rate?

    change: this rate against the one that is running out (0 the same, 0.25 a quarter more), None if none is within about
    a third. A tax can be renewed only once, so the questions of a day are paired with the old taxes one to one, marked
    renewals and closest rates first. maybe: an earlier tax of unknown rate or term, or one paired with another question,
    could be running out. top: the highest rate still being levied. first: no earlier tax of this government passed.
    """
    days = collections.defaultdict(list)
    for r in rows:
        r.update(change=None, maybe=False, top=None, renewed=False, first=True)
        if r["mechanism"] in MONEY:
            days[r["ymd"], r["gov_name"], r["parish"]].append(r)
    seen = collections.defaultdict(list)
    for (_, name, parish), today in sorted(days.items(), key=lambda x: x[0]):
        before, pairs = seen[name, parish], []
        for r in today:
            for q in before:
                if q["yes"] <= q["no"] or not (q["mechanism"] == r["mechanism"] or q["vague"] or r["vague"]):
                    continue
                r["first"] = False
                gone, known, due = _years_between(q, r), q["years"] is not None and q["years"] < 900, _runs_out(q, r)
                if not (q["amount"] and r["amount"]):
                    r["maybe"] |= due or (not known and gone >= 4)
                    continue
                if gone <= (q["years"] or 10) + 3:
                    r["top"] = max(r["top"] or 0, q["amount"])
                change = r["amount"] / q["amount"] - 1
                if -.35 <= change <= .55:
                    r["maybe"] |= due or (not known and gone >= 4)
                    if due and not q["renewed"]:
                        pairs.append((r["mark"] != "renewal", abs(change), q["ymd"], len(pairs), change, r, q))
        taken = []
        for *_, change, r, q in sorted(pairs, key=lambda x: x[:4]):
            if r["change"] is None and not any(q is t for t in taken):
                r["change"] = change
                taken.append(q)
                q["renewed"] = r["yes"] > r["no"] and (abs(change) <= .02 or r["mark"] != "")
        before.extend(today)


def status(r: dict) -> str:
    """new, renewal or unknown, from the title, the agenda and the earlier votes of the same government.

    "new" takes in a higher tax put in place of an old one, for that is a choice to pay more.
    """
    if r["mechanism"] == "bond":
        return "renewal" if re.search(r"Refund", r["title"]) else "new"
    if r["mechanism"] not in MONEY:
        return "unknown"
    if r["mark"] == "renewal":                          # "Renewal/Increase" is both; "(.17 Increase)" is a rounding of the old rate
        return "unknown" if re.search(r"Renewal ?[/+] ?(?:Incr|\d)", r["title"]) else "renewal"
    if r["more"] or r["less"]:
        return "new" if r["more"] else "unknown"
    change = r["change"]
    same = change is not None and abs(change) <= .02
    if r["mark"] == "in lieu":                          # a district has one tax to replace; a parish or city has many, so which one is not known
        higher = r["gov_type"] == "special_district" and r["amount"] and r["top"] and r["amount"] > 1.02 * r["top"]
        return "renewal" if same else "new" if higher else "unknown"
    waits = r["start"] is not None and r["start"] - int(r["ymd"][:4]) >= 2 and not r["first"]      # it waits for an old levy to end
    if same or (waits and change is None):
        return "renewal"
    if r["ymd"] >= "20161210":                          # the titles say "Renewal" when it is one, so this is not; a lower tax is no increase either
        return "unknown" if change is not None and change < 0 else "new"
    round_rate = r["amount"] is None or abs(r["amount"] * 4 - round(r["amount"] * 4)) < 1e-6
    odd_mills = r["mechanism"] == "property_tax" and not round_rate             # 7.02 mills: an old rate after reassessments
    if round_rate and change is not None and change >= .1:
        return "new"
    if "1991" <= r["ymd"] <= "19980531" and (r["vague"] or r["mechanism"] != "other_tax"):      # marked too, except the fees
        return "unknown" if change is not None or odd_mills else "new"
    if odd_mills and change is not None and change <= .25:
        return "renewal"
    # Unmarked years: "new" only if no earlier tax fits and the record goes back far enough to have shown it. Fees are short,
    # property taxes run ten years, sales taxes often twenty or more.
    since = {"other_tax": "2001", "property_tax": "2003", "sales_tax": "2015"}[r["mechanism"]]
    return "new" if r["ymd"] >= since and not (change is not None or r["maybe"] or odd_mills or r["vague"]) else "unknown"


# ---------------------------------------------------------------- 4. purpose

_BY_KIND = {"fire": "public_safety", "law_enforcement": "public_safety", "communications": "public_safety", "neighborhood": "public_safety",
            "ambulance": "public_safety", "road": "roads", "transit": "roads", "school": "schools", "hospital": "health", "mosquito": "health",
            "park": "parks_culture", "library": "parks_culture", "water_sewer": "water_sewer", "levee": "water_sewer", "assessor": "general",
            "airport": "other", "port": "other", "economic_development": "other", "cemetery": "other"}
_MORE_PURPOSES = [(k, re.compile(p, re.I)) for k, p in [
    ("health", r"mosquito|rodent|community action|human resources"), ("water_sewer", r"pollution control"), ("parks_culture", r"audubon|activity complex|coliseum"),
    ("general", r"lawful (?:\w+ )?purpose|corporate purpose|general (?:alimony|operations)|operating expenses|public (?:building|physical facilit)|raises for"),
    ("other", r"touris|economic|industr|airport|\bport\b|agricult|extension service|4-H|animal|coroner|DNA lab|cemet|convention|conference|river center|"
              r"gas system|electric|housing|fiber optic|community association"),
]]


# The state's short forms, spelled out for a second look at titles that the rules could not place
_SPELLED = [(re.compile(p, re.I), full) for p, full in [
    (r"\bRds?\b\.?", "road"), (r"\bBri?dg\b\.?", "bridge"), (r"\bSts\b\.?", "street"), (r"\bLbry\b|\bLib\b\.?", "library"),
    (r"\bRecr?\b\.?", "recreation"), (r"\bPks\b\.?", "parks"), (r"\bHo?sp\b\.?", "hospital"), (r"\bCr?thse\b\.?", "courthouse"),
    (r"\bJuv\b\.?", "juvenile court"), (r"\bFPD\b|\bFire Pr\b|\bFiremen", "fire protection"), (r"Waste ?water|\bSew\b\.?", "sewer"),
    (r"Crim\w*\.? Just", "criminal justice"), (r"\bCom\w*\.? C(?:tr|ntr)\b\.?", "community center"), (r"\bAmb\b\.?", "ambulance"),
    (r"Sports Complex|Coliseum|Auditorium|Civic C", "recreation"), (r"\bAG\b", "agricultur"), (r"Coop\w*\.? ?Ext", "extension service"),
    (r"Justice C(?:enter|omplex)", "courthouse"),
]]


# Words on which the shared rule goes astray: "agricultural" is no culture, land is acquired for a jail, firemen are trained
# and educated, and the salaries of the police are not a general purpose.
_STRAY = re.compile(r"\beducat\w*|\bagricultur\w*|industrial park\w*|acqui\w+ (?:of )?land\w*", re.I)
_SPENT = re.compile(r"(?<!general )operati(?:ng|onal) expens\w*|\bsalar\w*|\bpensions?\b|retirement|crisis stabiliz\w*|except hospitals?|"
                    r"water for fire protection|veterans'? memorial", re.I)


_NAMES = re.compile(r"Polic[ey] Jur\w+|Parish Council|\b(?:Town|Village|City) of [A-Z]\w+")          # a police jury is a parish council


def _spell(words: str) -> str:
    for rx, full in _SPELLED:
        words = rx.sub(f" {full} ", words)
    return words


def _service(words: str) -> str:
    if re.search(r"elderly citizens", words, re.I):         # a council on aging also runs buses, clinics and recreation
        return "health"
    if re.search(r"encourag\w+ and assist\w* in the location", words, re.I):          # of business
        return "other"
    found = purpose_from_text(words)
    if found in ("schools", "parks_culture"):
        found = purpose_from_text(_STRAY.sub(" ", words))
    if found == "general" and not re.search(r"(?:city|general) employees", words, re.I):
        named = purpose_from_text(_SPENT.sub(" ", _spell(words)))
        found = found if named == "unknown" else named
    if found == "unknown":
        found = min(((m.start(), k) for k, rx in _MORE_PURPOSES if (m := rx.search(words))), default=(0, "unknown"))[1]
    return found


def _purpose(r: dict) -> str:
    """A district has one job. For a parish or a city the words decide: brackets, the title's tail and the agenda."""
    if r["mechanism"] in ("alcohol", "governance", "other") and not r["silent"] and not re.search(r"\bSale\b|Lease|Rededic|Improve", r["title"]):
        return "other"
    if r["gov_type"] == "school_district":
        return "schools"
    if r["district_kind"] in _BY_KIND:
        return _BY_KIND[r["district_kind"]]
    if r["gov_name"].startswith("Veterans Memorial"):       # a memorial, not services for veterans
        return "other"
    own, agenda, head = (re.sub(r"mosquito", "health unit", _NAMES.sub(" ", w), flags=re.I) for w in (r["text"], r["agenda"], r["title"].split("--")[0]))
    if r["gov_type"] == "municipality":
        head = ""                                           # Breaux Bridge is no bridge
    for words in (_spell(own), f"{own} ; {agenda}", _spell(f"{head} ; {own} ; {agenda}")):
        found = _service(words)
        if found != "unknown" and not (found == "general" and agenda and words == _spell(own)):       # the agenda may say more
            return found
    return "unknown"


# ---------------------------------------------------------------- 5. what to leave out, special thresholds, and the table

_STATEWIDE = re.compile(r"(Proposed )?CA\b|CA#|Revision|Recall")          # constitutional amendments and recalls
_LEFT_OUT = [(d, re.compile(p)) for d, p in [
    # Counts that cover only part of the district: the same day's other races there drew many times more votes.
    ("19860405", r"Calcasieu\|Community Ctr & Play #2"), ("19860405", r"Winn\|Parishwide -- Prop\. ?# ?[12] - [23] Mill \((?:Courthouse|Health)"),
    ("19860405", r"St\. Landry\|Cons\. School Dist\. No\. 1"), ("19901006", r"East Baton Rouge\|Home Rule Charter -- Metro Council"),
    ("19901106", r"Natchitoches\|Sales Tax Dist\. #1 -- Sales & Use"),
    ("19910713", r"St\. Charles\|P/W HRC -- ALTERNATIVE"),                # a choice between two plans, not a yes-or-no question
    ("19931016", r"St\. Bernard\|HRC Amendment -- .*(?:Water|Sewer)"),    # needed a majority in each district as well: see above
    # The bridge toll that passed by 36 votes: a court voided the vote and ordered a new one, held in May 2013 and kept here
    # (summary of Act 274 of 2013, https://www.legis.la.gov/legis/ViewDocument.aspx?d=856754).
    ("20121106", r"\w+\|PW Crescent City Bridge"),
]]
# The state split two questions at the city line. A joint charter needs a majority in the city and in the whole parish
# (art. VI, section 5(D)); the city voted yes both times, so the whole parish decides.
_SPLIT = [("19921103", "Consolidation of Govts."), ("19941001", "Ref./Council Dists.")]
_THRESHOLDS = [(d, re.compile(p), t) for d, p, t in [                      # election, government | title, percent needed
    ("", r"Plaquemines Parish\|.*Chang\w* (?:of )?Par(?:ish)? Seat", 66.6667),
    ("19981103", "Spring Lake Subdivision", 66.6667), ("19990501", "Lake Willow Subdivision", 66.6667), ("20011117", "Lake Oaks Subdivision", 66.6667),
    ("19970503", "Lake Forest Estates Subdivision", 75), ("20021105", "Lake Forest Estates Subdivision", 75),
]]


def _home_parishes(props: list[dict]) -> None:
    """Give a government that spans parishes one parish for good: the one that cast most votes over all its elections."""
    groups = collections.defaultdict(collections.Counter)
    for p in props:
        p["parish"] = max(p["votes"], key=p["votes"].get) if p["votes"] else ""
        if len(p["votes"]) > 1:
            groups[government(p["title"], p["parish"])[0]].update(p["votes"])
    for p in props:
        name = government(p["title"], p["parish"])[0]
        numbered = re.match(r"(?:Fire Protection|Hospital Service|School|Road|Recreation|Drainage) District No\.", name)     # many parishes have one
        if p["parish"] in groups[name] and (len(p["votes"]) > 1 or not numbered):
            p["parish"] = groups[name].most_common(1)[0][0]


def _rows() -> list[dict]:
    """One dict per question, with everything the titles, the agendas and the earlier votes say about it."""
    props = []
    for path in sorted(DIR.glob("*.xlsx")):
        for p in _propositions(path):
            if _STATEWIDE.match(p["title"]) or re.search(r"cancel", p["title"], re.I):
                continue
            several = p["sheet"].startswith("Multi")
            p["ymd"] = path.stem
            p["votes"] = {PARISH.get(n, n): sum(v) for n, v in p["parts"]} if several else {PARISH.get(p["sheet"], p["sheet"]): p["yes"] + p["no"]}
            split = next((words for d, words in _SPLIT if d == p["ymd"] and words in p["title"]), None)
            if split and props and split in props[-1]["title"] and props[-1]["ymd"] == p["ymd"]:
                props[-1].update(yes=props[-1]["yes"] + p["yes"], no=props[-1]["no"] + p["no"], title=re.split(r"[ -]*(?:Inside|Outside)", p["title"])[0])
                continue
            props.append(p)
    _home_parishes(props)

    rows = []
    for p in props:
        where = f"{p['parish']}|{p['title']}"
        if any(d == p["ymd"] and rx.search(where) for d, rx in _LEFT_OUT):
            continue
        name, gov_type, kind = government(p["title"], p["parish"])
        r = dict(ymd=p["ymd"], parish=p["parish"], parishes=list(p["votes"]), title=p["title"], yes=p["yes"], no=p["no"], gov_name=name, gov_type=gov_type,
                 district_kind=kind, source_ref=f"{p['ymd']}.xlsx, sheet {p['sheet']}, row {p['row']}", **measure(p["title"]))
        r["vague"], r["silent"] = r["mechanism"] == "tax", r["mechanism"] == "silent"
        if r["vague"]:
            r["mechanism"] = _kind_of_tax(gov_type, kind, r["mark"])
        elif r["silent"]:
            r["mechanism"] = "other"
        elif r["mechanism"] == "sales_tax" and (r["amount"] or 0) >= 2 and r["ymd"] > "1991" and not re.search(r"S ?[&/] ?U|Sales", r["title"]):
            r["mechanism"] = "other_tax"                 # "4% Tax": a hotel tax wherever an agenda or a law says what it was
            if kind == "neighborhood":                   # there, how fast the fee may grow
                r.update(amount=None, amount_kind=None)
        rows.append(r)

    asked = [dict(date=r["ymd"], parishes=r["parishes"], government=r["gov_name"], gov_type=r["gov_type"], mechanism=r["mechanism"],
                  amount=r["amount"], text=r["text"]) for r in rows]
    found = agendas.match(asked, agendas.read(DIR / "agendas"))
    for i, r in enumerate(rows):
        r["agenda"], r["start"] = (found[i]["text"], found[i]["start"]) if i in found else ("", None)
    _earlier_taxes(rows)
    return rows


def load() -> pd.DataFrame:
    rows = _rows()
    d = pd.DataFrame(rows)
    d["threshold"] = [next((t for day, rx, t in _THRESHOLDS if day in ("", r["ymd"]) and rx.match(f"{r['gov_name']}|{r['title']}")), 50) for r in rows]
    return pd.DataFrame({
        "source": "la_sos", "source_ref": d["source_ref"], "state": "LA",
        "date": pd.to_datetime(d["ymd"]).dt.strftime("%Y-%m-%d"),
        "gov_name": d["gov_name"], "gov_type": d["gov_type"], "district_kind": d["district_kind"], "county": d["parish"] + " Parish",
        "title": [t + (f" | State Bond Commission agenda: {a}" if a else "") for t, a in zip(d["title"], d["agenda"])],
        "mechanism": d["mechanism"], "purpose": [_purpose(r) for r in rows], "new_or_renewal": [status(r) for r in rows],
        "amount": d["amount"], "amount_kind": d["amount_kind"],
        "yes": d["yes"], "no": d["no"], "threshold": d["threshold"],
        "passed": computed_result(d["yes"], d["no"], d["threshold"]), "passed_basis": "computed",
    })


if __name__ == "__main__":
    save("la_sos", load(), public=True)
