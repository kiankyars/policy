"""Louisiana: fuller wording for tax and bond propositions, from the agendas of the State Bond Commission.

The Secretary of State's titles say "3 Mills - PJ - 10 Yrs." and seldom what the money is for. Local elections on taxes
and debt go to the State Bond Commission for approval first, and since 2011 its agendas describe each question in a line
or two: "3.00 mills tax, 10 years, 2017-2026, maintaining and operating the public library". read() takes the questions
out of the agendas; match() pairs them with propositions by election, parish, district and rate. Used by la_sos.py.

The agendas are PDF files on https://wwwcfprd.doa.louisiana.gov/boardsandcommissions/viewMeetingNotices.cfm?board=422,
some of them scans, so the wording holds a few reading errors. They say nothing about a tax being a renewal.
"""
from __future__ import annotations

import collections
import re

import numpy as np
from scipy.optimize import linear_sum_assignment

from ..purpose import purpose_from_text
from .la_sos_names import _WORDS

PARISHES = (
    "Acadia,Allen,Ascension,Assumption,Avoyelles,Beauregard,Bienville,Bossier,Caddo,Calcasieu,Caldwell,Cameron,Catahoula,Claiborne,"
    "Concordia,DeSoto,East Baton Rouge,East Carroll,East Feliciana,Evangeline,Franklin,Grant,Iberia,Iberville,Jackson,Jefferson,"
    "Jefferson Davis,LaSalle,Lafayette,Lafourche,Lincoln,Livingston,Madison,Morehouse,Natchitoches,Orleans,Ouachita,Plaquemines,"
    "Pointe Coupee,Rapides,Red River,Richland,Sabine,St. Bernard,St. Charles,St. Helena,St. James,St. John the Baptist,St. Landry,"
    "St. Martin,St. Mary,St. Tammany,Tangipahoa,Tensas,Terrebonne,Union,Vermilion,Vernon,Washington,Webster,West Baton Rouge,"
    "West Carroll,West Feliciana,Winn").split(",")
# Elections that were put off after the agenda was printed (Covid-19 in 2020, Hurricane Ida in 2021, a new date in 2024).
MOVED = {"20200404": ["20200711"], "20200509": ["20200711", "20200815"], "20211009": ["20211113"], "20211113": ["20211211"],
         "20240330": ["20240427"]}

_MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
_HEADING = re.compile(r"UNITS?\s*[-~]*\s*-?\s*(?:(?:SPECIAL|EMERGENCY)\s+)?ELECTIONS?\s*[-(<\[]*\s*([A-Za-z]+)\s*(\d{1,2})\s*[,.]\s*(\d{4})", re.I)
_END = re.compile(r"\s*(?:TAB\s*\d+|LOCAL POLITICAL|LOCAL GOVERNMENT|RATIFICATIONS|OTHER\b|STATE\b|POLITICAL SUBDIV|STATEWIDE|ADJOURN|MONTHLY|"
                  r"BOND ANTIC|Local Political|Ratifications|State\b|Other\b|Political Subdivisions|Statewide|Adjourn|Monthly)")
_ITEM = re.compile(r"\s*\d{1,3}\s*\.(?!\d)\s*(L\s*[l1I\d]\d\s*-?\s*\d+\s*[A-Z]?)?\s*[-~]*\s*(.*)$")
_FRACTIONS = {"½": "1/2", "¼": "1/4", "¾": "3/4", "⅓": "1/3", "⅔": "2/3", "⅛": "1/8", "⅜": "3/8", "⅝": "5/8", "⅞": "7/8"}
_AMOUNT = (r"(?:\d+[- ]\d+/\d+|\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d*\.\s?\d+|\d+\s?/\s?\d+|\d+|\?/\?|(?<![A-Za-z])[Il](?![A-Za-z])|IO|II)")
_QUESTION = re.compile(rf"(?:(?:not (?:to )?exceed(?:ing)?|up to|an? additional|additional)\s*)?(?:(?P<mills>(?<![\d.,]){_AMOUNT})\s*(?:-|\s)?mil+s?\b|"
                       rf"(?P<pct>(?<![\d.,]){_AMOUNT})\s*%\s*(?=[a-z ]*(?:sales|hotel|occupancy|tax|service|toll|charge))|"
                       r"\$\s*(?P<usd>\d[\d,]*(?:\.\d+)?)(?:\s*(?P<mm>million))?)", re.I)
_LETTER = re.compile(r"\((?:\d{1,2}|[a-zA-Z]|I{1,3}|l)\)")


def _clean(text: str) -> str:
    for a, b in {"\u00ad": "-", "\u2013": "-", "\u2014": "-", "\u2019": "'", "\u201c": '"', "\u201d": '"'}.items():
        text = text.replace(a, b)
    for a, b in _FRACTIONS.items():
        text = re.sub(rf"(\d){a}", rf"\1 {b}", text).replace(a, b)
    # scanned fractions that came out as noise: the rate is unknown, the rest is good
    return re.sub(r"(?<![\w/])(?:Vi|V2|Y2|Yz|Yl|Y:|Y4|Y|%|V4|l/2|I/2|Vz|'A|'/2|i/2)\s?%(?= sales)", "?/?%", text)


def _items(folder):
    """The numbered items under each heading 'Political Subdivisions - Elections - April 29, 2017'."""
    for path in sorted(folder.glob("*.txt")):
        date = item = None
        for line in _clean(path.read_text(errors="replace")).split("\n"):
            if h := _HEADING.search(line):
                if item:
                    yield item
                month = h[1].lower()[:3]
                item, date = None, f"{h[3]}{_MONTHS.index(month) + 1:02d}{int(h[2]):02d}" if month in _MONTHS else None
            elif date is None:
                continue
            elif _END.match(line) and not re.match(r"\s*\d+\s*\.", line):
                if item:
                    yield item
                item = date = None
            elif (m := _ITEM.match(line)) and (m[1] or "Parish" in m[2]):
                if item:
                    yield item
                item = dict(date=date, no=re.sub(r"\s", "", m[1] or ""), lines=[m[2].strip()])
            elif item and line.strip() and not re.fullmatch(r"\s*(?:Page )?\d+(?: of \d+)?\s*", line):
                item["lines"].append(line.strip())
        if item:
            yield item


def _number(s: str) -> float | None:
    s = s.strip() if re.search(r"\d \d+/", s) else s.replace(" ", "")
    s = {"i": "1", "l": "1", "io": "10", "ii": "11"}.get(s.lower(), s)      # scanned ones and tens
    if not re.search(r"\d", s):
        return None
    if m := re.fullmatch(r"(?:(\d+)[- ])?(\d+)/(\d+)", s):
        return int(m[1] or 0) + int(m[2]) / int(m[3]) if int(m[3]) else None
    return float(s.replace(",", ""))


def _questions(item: dict) -> list[dict]:
    """One item can hold several questions: '(1) 5 mills tax, ...; (2) 1/2% sales tax, ...'."""
    t = re.sub(r"\s+", " ", " ".join(item["lines"]).replace("WITHDRAWN BEFORE MEETING", " "))          # a stamp in the margin
    t = re.sub(r"(\d{4})\s?-\s?(\d{4})", r"\1-\2", t)
    t = re.sub(r"(?<=[A-Za-z]\.)(?=\d)|(?<=[a-z])(?=\d+\.\d)", " ", t)
    t = re.sub(r"^\W*(?:L[\w!|]{2}\W{0,3}\d{3}[A-Z]?|[Ll][\w!|]{1,3}-\d{3})\W+", "", t)
    found = []
    for m in _QUESTION.finditer(t):
        after, before = t[m.end():m.end() + 60], t[max(0, m.start() - 60):m.start()]
        if m["usd"] and not re.search(r"bond|parcel|fee|charge|per |assessment|annual|indebted|tax|general", after, re.I):
            continue
        if m["usd"] and found and re.search(r"fund(?:ing)?|approximately|of which|increase|up to|or $|and $", before[-25:], re.I) \
                and not re.search(r"\(\d\) ?$|; ?$", before):
            continue
        if m["mills"] and re.search(r"\((?:\d|[a-z])\) ?(?:$|of )|allocat|dedicat|reduc|from|of which|plus|supplement", before[-18:], re.I) \
                and re.search(r"^\s*(?:for|to|shall|of)\b", after):
            continue
        if m["mills"] and not re.search(r"^\s*(?:tax|,|\(|millage|property|ad valorem|per|\d|-|;|annual|special)", after, re.I):
            continue
        found.append(m)
    out, entity = [], ""
    for k, m in enumerate(found):
        gap = t[found[k - 1].end() if k else 0:m.start()]
        letters = list(_LETTER.finditer(gap))
        if k == 0:
            entity = gap[:letters[0].start()] if letters else gap
            district = re.sub(_LETTER.pattern + r"\s*", "", gap[letters[0].end():]) if letters else ""
        else:
            district = gap[letters[-1].end():] if letters else gap.rsplit(";", 1)[1] if ";" in gap else ""
            district = district if len(district) <= 130 else ""
        words = t[m.start():found[k + 1].start() if k + 1 < len(found) else len(t)]
        if k + 1 < len(found) and (last := list(_LETTER.finditer(words))):
            words = words[:last[-1].start()]
        kind = "mills" if m["mills"] else "pct" if m["pct"] else "usd"
        amount = _number(m[kind])
        years = re.search(r"\b(20\d\d)-(20\d\d)\b", words) or re.search(r"(?:beginning|commencing) \w+ \w+,? ?(20\d\d)", words)
        out.append(dict(date=item["date"], entity=entity.strip(" -,;~"), district=district.strip(" -,;~"), kind=kind,
                        amount=amount * 1e6 if m["mm"] and amount else amount, text=words.strip(" ;,-"), start=int(years[1]) if years else None))
    return out


def read(folder) -> list[dict]:
    """Every tax or bond question in the agendas. An item printed on two agendas counts once (the longer text)."""
    items = {}
    for it in _items(folder):
        key, size = (it["date"], it["no"] or " ".join(it["lines"])[:60]), len(" ".join(it["lines"]))
        if key not in items or size > len(" ".join(items[key]["lines"])):
            items[key] = it
    return [q for it in items.values() for q in _questions(it)]


def _parishes(s: str) -> list[str]:
    for a, b in {"De Soto": "DeSoto", "Lasalle": "LaSalle", "La Salle": "LaSalle", "St. John Parish": "St. John the Baptist Parish",
                 "Parisb": "Parish", "Parisl": "Parish", "St ": "St. "}.items():
        s = s.replace(a, b)
    head, out = s[:70], []
    for p in sorted(PARISHES, key=len, reverse=True):
        if re.search(rf"\b{re.escape(p)}\b", head, re.I):
            out.append(p)
            head = re.sub(rf"\b{re.escape(p)}\b", "_", head, flags=re.I)
    return out


def _tokens(s: str) -> set[str]:
    """The words and numbers that tell one district from another."""
    s = s.lower().replace("'", "").replace("st.", "st").replace("saint", "st").replace("community center", "comcenter")
    s = re.sub(r"(?<=\d)-(?=[a-z]\b)", "", s).replace("-", " ")                 # "2-B" and "2B" are one number
    s = re.sub(rf"\b({'|'.join(w for w in _WORDS if w.isalpha() and _WORDS[w] <= 20)})\b", lambda m: str(_WORDS[m[1]]), s)
    s = re.sub(r"\b(parish|police|jury|council|no|number|of|the|and|district|city|town|village|wide|board|parishwide|wards?|for)\b", " ", s)
    return set(re.findall(r"[a-z]{2,}|\d+[a-z]?\b", s))


def _stems(s: str) -> set[str]:
    return {w[:5] for w in re.findall(r"[a-z]{4,}", s.lower())} - {"mills", "sales", "years", "renew", "conti", "bonds", "propo"}


_KIND = {"property_tax": "mills", "sales_tax": "pct", "bond": "usd", "other_tax": "usd"}


def _score(p: dict, q: dict) -> tuple[float, bool, bool]:
    """(how well a question fits a proposition, same rate, plausible)."""
    kind = _KIND.get(p["mechanism"])
    if kind and q["kind"] != kind and not (p["mechanism"] == "other_tax" and q["kind"] == "pct"):
        return -9, False, False
    known = q["amount"] is not None and p["amount"] is not None
    same = known and abs(q["amount"] - p["amount"]) <= max(.0051, 1e-6 * p["amount"])
    if known and not same:
        return -9, False, False
    full, core = p["tokens"]
    inner, outer = q["tokens"]
    n, m, m2 = ({t for t in s if t[0].isdigit()} for s in (core, inner, outer))
    number = 1 if n == m else .8 if n == m2 else .5 if n & m2 else -1 if n and m2 else 0
    words = max(len(core & inner) / max(1, len(core | inner)), len(full & outer) / max(1, len(full | outer)))
    score = 4 * same + 1.5 * number + 2.5 * words
    odd = same and p["mechanism"] == "property_tax" and round(p["amount"] * 10) != p["amount"] * 10
    return score, same, (same and (number > 0 or words > .25)) or (odd and number >= 0) or (not known and score > 3)


def match(props: list[dict], questions: list[dict]) -> dict[int, dict]:
    """{position in props: question}. Each question is used once; within a ballot the best overall pairing is taken.

    A proposition needs date (YYYYMMDD), parishes, government, gov_type, mechanism, amount and text.
    """
    by_day = collections.defaultdict(list)
    for k, q in enumerate(questions):
        q["order"], q["parishes"] = k, _parishes(q["entity"] or q["text"])
        q["tokens"] = _tokens(q["district"] or q["entity"]), _tokens(q["entity"] + " " + q["district"])
        q["purpose"], q["stems"] = purpose_from_text(q["text"]), _stems(q["text"])
        for day in [q["date"], *MOVED.get(q["date"], [])]:
            by_day[day].append(q)
    days = collections.defaultdict(list)
    for i, p in enumerate(props):
        if p["mechanism"] in (*_KIND, "tax") and p["date"] in by_day:
            days[p["date"]].append(i)
    out = {}
    for day, rows in days.items():
        qs = by_day[day]
        fit = np.full((len(rows), len(qs)), -50.0)
        for a, i in enumerate(rows):
            p = props[i]
            own = "" if p["gov_type"] == "county" else re.sub(rf"\b(?:{'|'.join(map(re.escape, p['parishes']))}) Parish\b", "", p["government"])
            p["tokens"] = _tokens(p["government"]), _tokens(own)
            meant, said = purpose_from_text(p["text"]), _stems(p["text"])
            for b, q in enumerate(qs):
                if q["parishes"] and not set(q["parishes"]) & set(p["parishes"]):
                    continue
                score, _, ok = _score(p, q)
                if ok:                      # ties (two 5-mill taxes of one city): first the stated purpose, then the order of the ballot
                    says = 0 if "unknown" in (meant, q["purpose"]) else .6 if meant == q["purpose"] else -.3
                    says += .2 * min(2, len(said & q["stems"]))
                    fit[a, b] = score + says - .01 * abs((a - len(rows) / 2) / len(rows) - (b - len(qs) / 2) / len(qs))
        for a, b in zip(*linear_sum_assignment(-fit)):
            if fit[a, b] > 0:
                out[rows[a]] = qs[b]
    return out
