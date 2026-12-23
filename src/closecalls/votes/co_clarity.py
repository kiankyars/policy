"""Colorado: every local ballot question at the November elections of 2012 to 2026.

Votes. The Secretary of State's results site holds one file per county and year (results.enr.clarityelections.com/CO; see co_fetch.py) with the yes
and no votes of every contest on that county's ballot. They are the final counts: the state measures in the same files add up to the state's own
published totals in all 64 counties in 2012 to 2016 (1,216 of 1,216 county totals; data.colorado.gov). A question that several counties counted is
one question when the year, the government and the printed label agree: a measure in several counties carries the same designation on each ballot
(C.R.S. 1-5-407(9)). Questions held in April or in May (most towns' own elections, special districts) are not in these files.

Threshold. More than half of the votes, for every kind: "If any ballot issue or ballot question is approved by less than a majority of the votes
cast, the issue or question shall be considered to have failed" (C.R.S. 1-11-102.5, in force since 1 July 1995). A tie counts as failed here.
https://content.leg.colorado.gov/sites/default/files/images/olls/crs2024-title-01.pdf
The site prints no result, so results are computed.

What was asked. The files print only "City of X Ballot Issue 2A". By law an "issue" is a new or higher tax, a longer or larger tax, debt over several
years or keeping revenue above the limit (C.R.S. 1-1-104(2.3), 1-41-103(4)); a "question" is anything else (1-1-104(2.7)). The words come from
three associations' lists (co_lists.py):
  schools   Colorado School Finance Project. In 2019 and since 2022 it prints votes, and votes decide the match. Before, one listed question
            meets one on the ballot, or the order on the ballot decides: tax increases come before debts (C.R.S. 1-5-407(5.5)), true in 24 of
            the 28 cases that can be told. 86 questions rest on that order alone; their titles say so.
  counties  Colorado Counties, Inc.: by label and printed share.
  towns     Colorado Municipal League, which prints no votes and seldom a label: only where the town had one issue and the league lists one, or where
            all its issues that year were of one kind. The league's lists of 2022 and of 2024 on name hardly a failed question and are not used.
A listed "passed" or "failed" never chooses the words. The one exception is a school levy and a school bond on one ballot whose results show that
they stood the other way round; both stay in the data either way. Whether the kind is known does not depend on the result near the line.
Where no list has the words the mechanism is "other" and the title ends in a note; such a "ballot issue" is some tax, debt or revenue question.
School tax increases (mill levy overrides) are levy_limit_override, as in other states; so are waivers of the revenue limit.
Amounts are the lists': the debt's principal, else dollars a year, else mills or percent; none where several questions share the words.
"""
from __future__ import annotations

import csv
import io
import json
import re
import zipfile
from functools import lru_cache

import numpy as np
import pandas as pd

from ..geo import GOVS, RAW, match_one
from ..purpose import purpose_from_text
from ..schema import computed_result
from . import co_lists
from .co_fetch import fetch                                  # noqa: F401 (closecalls.rebuild calls it)
from .common import save

DIR = RAW / "co_clarity"
_ = re.IGNORECASE
DAYS = {2012: "2012-11-06", 2013: "2013-11-05", 2014: "2014-11-04", 2015: "2015-11-03", 2016: "2016-11-08", 2017: "2017-11-07", 2018: "2018-11-06", 2019: "2019-11-05",
        2020: "2020-11-03", 2021: "2021-11-02", 2022: "2022-11-08", 2023: "2023-11-07", 2024: "2024-11-05", 2025: "2025-11-04", 2026: "2026-11-03"}
YES, NO = re.compile(r"^\W*(yes|for|approv\w*|si)\b", _), re.compile(r"^\W*(no|against|reject\w*|disapprov\w*)\b", _)
NOT_LOCAL = re.compile(r"^(state(wide)? |colorado )?(ballot )?(amendment|proposition|referendum|initiative|prop\.?|state)\s+(no\.? ?)?[a-z0-9]{1,3}\b|"
                       r"\((statutory|constitutional)\)|\bjudge\b|justice|\bcourt\b|judicial|\bretain|retention|^amendment|^proposition|^judge|recall", _)


# ---------------------------------------------------------------- the county files
def _contests(f) -> dict:
    """{contest name: [(answer, votes), ...]} of one county and year."""
    d = {}
    if f.suffix == ".json":
        j = json.load(open(f, encoding="utf-8-sig"))
        return {x["C"]: list(zip(x["CH"], map(int, x["V"]))) for x in (j["Contests"] if isinstance(j, dict) else j)}
    z = zipfile.ZipFile(f)
    raw = z.read(z.namelist()[0])
    try:
        t = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        t = raw.decode("cp1252")
    r = list(csv.reader(io.StringIO(t)))
    head = [x.strip().lower() for x in r[0]]
    a, b, v = head.index("contest name"), head.index("choice name"), head.index("total votes")
    for x in r[1:]:
        if len(x) > max(a, b, v):
            d.setdefault(x[a], []).append((x[b], int(float(x[v].replace(",", "") or 0))))
    return d


def county_rows() -> pd.DataFrame:
    """Every contest with one yes side and one no side that is not a state measure, a judge or a recall."""
    out = []
    for f in sorted((DIR / "counties").glob("20??/*.*")):
        if f.suffix not in (".zip", ".json"):
            continue
        for name, o in _contests(f).items():
            yes, no = [n for t, n in o if YES.match(t)], [n for t, n in o if NO.match(t)]
            n = re.sub(r"\s+", " ", name).strip()
            n = re.sub(r"\s*\(\s*vote for\s*\d*\s*\)\s*$|\s*\(\s*\d+\s*\)\s*$", "", n, flags=_).strip()
            if len(yes) == 1 and len(no) == 1 and not NOT_LOCAL.search(n) and not re.search(r"advisory", n, _):
                out.append((int(f.parent.name), f.stem.replace("_", " "), n, yes[0], no[0]))
    return pd.DataFrame(out, columns=["year", "county", "contest", "yes", "no"])


# ---------------------------------------------------------------- reading a name: who asks, what the question is called, any words about it
ASK = re.compile(r"^(.*?)[\s,:(-]*\b((?:(?:coordinated|proposed|referred|initiated|ballot|special|charter|local|city issue|black ballot hawk|black ballot)\s+)*"
                 r"(?:issue|question|measure|meaure|referendum|initiative|ordinance|proposition|amendment|initiated)\b)[\s:-]*(?:(?:number|no\.?|#)\s*)?"
                 r"(?:([0-9]{1,3}-?[A-Z]{0,2}\d?|[A-Z]{1,2}-?\d?)\b)?(.*)$", _)
TAIL = re.compile(r"^(.*?)[\s,-]+(\d{1,3}[A-Z]{1,2}|\d{3})$", _)
KINDS = [("fire", r"fire|rescue"), ("library", r"library"), ("hospital", r"hospital|health|medical|ambulance|nursing|emergency"), ("park", r"\bpark\b|recreation"),
         ("transit", r"transit|transportation|airport|passenger rail|\beco pass"), ("water_sewer", r"water|sanita|sewer|irrigation|drainage"), ("cemetery", r"cemeter"),
         ("community_college", r"college"), ("road", r"\broads?\b|street|highway|paving")]
# contests that do not name who asks: (year, name) -> government, label, what, words. None: not known, left out
ODD = {
    (2012, "OFFICES OF CITY CLERK AND CITY TREASURER"): ("City of Walsenburg", "", "question", "offices of city clerk and city treasurer"),
    (2023, "Expanding Term Limits for Las Animas County Board of County Commissioners"): ("Las Animas County", "", "question", "expanding term limits for county commissioners"),
    (2013, "CHEYENNE COUNTY REFERRED MEASURE - MILL LEVY INCREASE 1A"): ("Cheyenne County", "1A", "issue", "mill levy increase"),
    (2024, "Montezuma Cortez RE-1 Ballot Issue 4B"): ("Montezuma Cortez School District RE-1", "4B", "issue", ""),
    (2012, "COUNTY ISSUE 1A"): ("Pueblo County", "1A", "issue", ""), (2015, "REFERRED BALLOT ISSUE 5K"): None, (2020, "Ballot Issue 6A"): None, (2024, "Spring Canyon Ballot Issue 6B"): ("Spring Canyon Metropolitan District", "6B", "issue", ""),
    (2024, "Bannock Ballot Issue 6A"): ("Bannock Metropolitan District", "6A", "issue", ""),
    (2026, "5-H LLC R-2 Zoning"): None, (2026, "Publishing Ordinances by Title"): None, (2026, "Buena Vista Inclusion"): None,
}


def read_name(n: str) -> tuple[str, str, str, str]:
    """(government as printed, label, "issue" / "question" / "other" / "", remaining words)"""
    m = ASK.match(n)
    if m and m.group(1):
        a = m.group(2).lower()
        what = "issue" if re.search(r"\bissue\b", a) else "question" if re.search(r"question", a) else "other"
        return m.group(1).strip(" -,:("), (m.group(3) or "").upper().replace("-", ""), what, m.group(4).strip(" -:,.")
    m = TAIL.match(n)
    if m:
        return m.group(1).strip(" -,:"), m.group(2).upper(), "", ""
    return n, "", "", ""


# school districts the state's lists know under another name; the number and the county say which district is meant
SCHOOLS = [(r"^ADAMS COUNTY .*\b50\b", "Westminster 50"), (r"^ADAMS COUNTY .*\b1\b", "Mapleton 1"), (r"^AGUILAR", "Aguilar Reorganized School District 6"),
           (r"LITTLETON", "Littleton School District 6"), (r"^ARAPAHOE COUNTY .*\b1\b", "Englewood School District 1"), (r"AURORA|^JOINT SCHOOL DISTRICT 28J", "Adams-Arapahoe School District 28J"),
           (r"^DENVER PUBLIC", "Denver County School District 1"), (r"^EL PASO COUNTY .*\b20\b", "Academy School District 20"), (r"^EL PASO COUNTY .*\b49\b", "Falcon School District 49"),
           (r"^EL PASO COUNTY .*\b12\b", "Cheyenne Mountain School District 12"), (r"^EL PASO COUNTY .*\b2\b", "Harrison School District 2"), (r"^ELBERT COUNTY .*C-?2", "Kiowa School District C-2"),
           (r"^KIM ", "Kim Reorganized School District 88"), (r"^MOFFAT CONSOLIDATED", "Moffat School District 2"), (r"^MORGAN COUNTY .*RE-?3", "Fort Morgan School District RE-3"),
           (r"^MOUNTAIN VALLEY", "Mountain Valley School District RE-1"), (r"^PRIMERO", "Primero Reorganized School District 2"), (r"SOUTH ROUTT", "South Routt School District RE-3"),
           (r"^WELD COUNTY .*\bRE-?10J", "Briggsdale School District RE-10"), (r"^WELD COUNTY .*\bRE-?4\b", "Windsor School District RE-4"), (r"^WELD COUNTY .*\b6\b", "Greeley School District 6"),
           (r"^WELD COUNTY .*\b1\b", "Gilcrest School District RE-1"), (r"^WELDON VALLEY", "Weldon Valley School District RE-20(J)"), (r"^WRAY", "Wray School District RD-2"),
           (r"^MONTEZUMA.CORTEZ", "Montezuma-Cortez School District RE-1"), (r"^SALIDA", "Salida School District R-32"), (r"^THOMPSON", "Thompson School District R-2J"),
           (r"^EAGLE COUNTY", "Eagle County School District RE 50"), (r"^DELTA COUNTY", "Delta County School District 50(J)"), (r"^WIGGINS", "Wiggins School District RE-50(J)"),
           (r"^BRUSH", "Brush School District RE-2(J)"), (r"^BUFFALO", "Buffalo School District RE-4"), (r"^PRAIRIE", "Prairie School District RE-11"), (r"^GUNNISON WATERSHED", "Gunnison Watershed School District RE1J"),
           (r"^BRIGGSDALE", "Briggsdale School District RE-10"), (r"^DEBEQUE", "De Beque School District 49JT"), (r"^CA.ON CITY", "Canon City School District RE-1"), (r"^HAYDEN", "Hayden School District RE-1")]
SPELLING = [(r"&AMP;|&", " AND "), (r"\bDISTICT\b", "DISTRICT"), (r"\bMETROPOLITIAN\b|\bMETRO(?= DISTRICT)", "METROPOLITAN"), (r"CEMETARY", "CEMETERY"), (r"WESTCOTT", "WESCOTT"),
            (r"DISTRICT DISTRICT", "DISTRICT"), (r"PARKS AND REC", "PARK AND REC"), (r"GROUNDWATER", "GROUND WATER"), (r"SNOWMASS-", "SNOWMASS "), (r"\bFIRE DISTRICT", "FIRE PROTECTION DISTRICT"),
            (r"^NORTH-WEST ", "NORTHWEST "), (r"(FIRE PROTECTION|SANITATION|METROPOLITAN)$", r"\1 DISTRICT"), (r"DISTRICT #? ?(\d+)$", r"DISTRICT NO. \1"), (r"^COLORADO MOUNTAIN (JUNIOR )?COLLEGE.*", "COLORADO MOUNTAIN COLLEGE"),
            (r"^CARBON VALLEY PARKS", "CARBON VALLEY PARK"), (r"CA.ON CITY", "CANON CITY"), (r"^THE ", ""), (r"\s+", " ")]
PLACES = re.compile(r"^(?:CITY AND COUNTY OF |CITY OF |TOWN OF |CIITY OF |CTY OF |TWN OF )", _)


@lru_cache(None)
def towns() -> list[str]:
    """Names of Colorado's municipalities, longest first."""
    g = pd.read_parquet(GOVS)
    n = g[g["state"].eq("CO") & g["kind"].eq("municipality")]["name"]
    n = {re.sub(r"^((CITY AND COUNTY|CITY|TOWN) OF )+", "", x.upper()).title() for x in n} | {"Canon City"}
    return sorted(n, key=len, reverse=True)


def who(gov: str) -> tuple[str | None, str | None, str, str]:
    """(kind of government, kind of district, name in one spelling, words that were stuck to the name)"""
    u = re.sub(r"\s+", " ", gov.upper()).strip(" -,:")
    if re.search(r"SCHOOL|\bBOCES\b", u) and not re.search(r"LIBRARY|FIRE|RECREATION", u):
        u, words = re.match(r"^(.*?)(?: ?-? ?((?:GENERAL OBLIGATION )?BONDS?|MILL LEVY|TAX INCREASE|DIRECTOR.*))?$", u).groups()
        name = next((n for rx, n in SCHOOLS if re.search(rx, u)), None) or u.title().replace("Re-", "RE-")
        return "school_district", None, name, words or ""
    if re.search(r"DISTRICT|DISTICT|AUTHORITY|COLLEGE|PARTNERSHIP|FIRE PROTECTION|SANITATION|METROPOLITAN", u):
        for a, b in SPELLING:
            u = re.sub(a, b, u).strip()
        return "special_district", next((k for k, rx in KINDS if re.search(rx, u, _)), "other"), u.title().replace("'S ", "'s "), ""
    if PLACES.match(u) or u in ("BROOMFIELD", "PROPOSED MUNICIPALITY OF NIWOT"):
        rest = PLACES.sub("", u).replace("HOTHCKISS", "HOTCHKISS").replace("IDAHO SRINGS", "IDAHO SPRINGS").replace("CAÑON", "CANON").replace("LASALLE", "LA SALLE")
        rest = re.sub(r"^(MT\.?|MOUNT) ", "MOUNT ", re.sub(r"^FT\.? ", "FORT ", rest))
        name = next((t for t in towns() if re.match(re.escape(t.upper().replace("CAÑON", "CANON")) + r"\b", rest)), None)
        return "municipality", None, {"Creede": "Town of City of Creede"}.get(name, name) or rest.title(), rest[len(name):].strip(" -") if name else ""   # its census name
    m = re.match(r"^(?:COUNTY OF )?([A-Z ]+?)(?: COUNTY\b(.*))?$", u)
    if m and re.search(r"\bCOUNTY\b", u):
        name = m.group(1).replace("GUNNISION", "GUNNISON").title()
        if name in ("Broomfield", "Denver"):                                            # one government, city and county
            return "municipality", None, name, (m.group(2) or "").strip(" -")
        return "county", None, name + " County", (m.group(2) or "").strip(" -")
    return None, None, gov, ""


def measures() -> pd.DataFrame:
    """One row per question: the parts of a question that several counties counted are added up."""
    r = county_rows()
    named = [ODD[y, c] if (y, c) in ODD else read_name(c) for y, c in zip(r["year"], r["contest"])]
    unknown = [n is None for n in named]
    print("no government named:", r.loc[unknown, "contest"].tolist())
    r = r[[not u for u in unknown]].reset_index(drop=True)
    r["gov"], r["label"], r["ask"], r["words"] = zip(*[n for n in named if n])
    r["gov_type"], r["district_kind"], r["gov_name"], more = zip(*map(who, r["gov"]))
    r["words"] = (r["words"] + " " + pd.Series(more)).str.strip()
    fix = {"51ST": "1B", "": None}                                                     # Cheyenne County's "51ST STATE 1B"
    r["label"] = [fix.get(a, a) or (f"{m.group(1)}" if (m := re.search(r"\b(\d{3}|\d[A-Z])$", w)) else "") for a, w in zip(r["label"], r["words"])]
    r.loc[r["year"].eq(2013) & r["county"].eq("San Juan") & r["gov_name"].str.startswith("Durango Fire"), "label"] = "4B"     # printed 4A there, 16 votes of the same question
    # who asks: the project's id where there is one (a district's name differs from county to county), else the name in one spelling
    r["gid"] = [match_one("CO", t, g, c, y)[0] if t != "special_district" else None for t, g, c, y in zip(r["gov_type"], r["gov_name"], r["county"], r["year"])]
    r["votes"] = r["yes"] + r["no"]
    apart = r["gov_name"].eq("Four Mile Fire Protection District")                     # one near Boulder, another in Teller County
    r["key"] = r["gid"].fillna(r["gov_type"] + "|" + r["gov_name"].str.upper() + np.where(apart, "|" + r["county"], ""))
    home = r.groupby(["key", "county"])["votes"].sum().reset_index().sort_values("votes").groupby("key")["county"].last()
    r["home"] = r["key"].map(home)
    r["q"] = r["label"].where(r["label"].ne(""), r["contest"].str.upper())
    twice = r.duplicated(["year", "key", "q", "county"], keep=False)
    both = r[twice].groupby(["year", "key", "q"]).size().index                          # "Issue 2A" and "Question 2A" on one ballot
    split = pd.Series(list(zip(r["year"], r["key"], r["q"]))).isin(set(both))
    r["q"] = r["q"] + np.where(split, "|" + r["ask"] + r["words"], "")
    out = []
    for (year, key, q), x in r.groupby(["year", "key", "q"], sort=False):
        x = x.sort_values("votes", ascending=False)
        if x["county"].duplicated().any():
            print("twice in one county:", year, x["contest"].tolist())
        a = x.iloc[0]
        ask = next((k for k in ("issue", "question", "other") if k in set(x["ask"])), "")
        out.append(dict(year=year, key=key, gov_type=a["gov_type"], district_kind=a["district_kind"], gov_name=a["gov_name"], county=a["home"], label=a["label"], ask=ask,
                        words=max(x["words"], key=len), contest=a["contest"], yes=int(x["yes"].sum()), no=int(x["no"].sum()), counties=" / ".join(x["county"]), n=len(x),
                        shares=[round(100 * y / max(v, 1)) for y, v in zip(x["yes"], x["votes"])], parts=x["votes"].tolist()))
    return pd.DataFrame(out)


# ---------------------------------------------------------------- what a question asks: the associations' lists
# The rule throughout: a list's pass or fail never decides which words belong to which question. Failures are rarer than passes,
# so matching by result would name failed questions more often than passed ones right at the line.
DROP = re.compile(r"\b(SCHOOLS?|DISTI?R?ICT|DIST|SCH|SD|S D|PUBLIC|NO|NUMBER|THE|OF|IN|CONSOLIDATED|REORGANIZED|JOINT|JT|AND)\b")


def school_key(x: str) -> str:
    """A school district's name without the words and letters that every list writes in its own way."""
    x = re.sub(r"\bin the county of.*|\bof the count(y|ies) of.*", "", x, flags=_).upper().replace("Ñ", "N").replace("JEFFCO", "JEFFERSON COUNTY").replace("FT.", "FORT")
    if "GREELEY" in x:
        return "GREELEY 6"
    x = x.replace("DDIESLT RNICOT RRTEE", "DEL NORTE")                                                    # how the PDF of 2012 prints it
    x = DROP.sub(" ", re.sub(r"[^A-Z0-9]+", " ", re.sub(r"\b\d[A-Z]\)", "", x)))
    x = re.sub(r"\b(?:RE|R|D|C|RJ|RD|J)\s*(\d+)\s*J?\b", r" \1 ", x)
    x = re.sub(r"\s+", " ", re.sub(r"\b(\d+)\s*(?:J|R|RE|JR|JT R)\b", r"\1", x)).strip()
    return re.sub(r"^WELD (?=\d)", "WELD COUNTY ", x)


def pair(cost: np.ndarray, limit: float) -> list[tuple[int, int]]:
    """The cheapest one-to-one pairing of rows and columns, without the pairs that cost more than the limit."""
    from scipy.optimize import linear_sum_assignment
    return [(i, j) for i, j in zip(*linear_sum_assignment(cost)) if cost[i, j] <= limit]


def sort_of(kind: str) -> str:
    return "debt" if re.search(r"bond|best|matching", kind, _) else "levy" if re.search(r"mlo|mill|override|debt.free|de-?bruc|de-?tabor", kind, _) else "other"


def attach_schools(q: pd.DataFrame) -> None:
    from rapidfuzz import fuzz
    g = pd.read_parquet(GOVS)
    g = g[g["state"].eq("CO") & g["kind"].eq("school_district")]
    names = g.assign(k=g["name"].map(school_key)).groupby("gov_id")["k"].agg(set).to_dict()
    names = {i: {k for k in v if re.search(r"[A-Z]{3,}", re.sub(r"\b(COUNTY|WELD|CITY)\b", "", k)) or re.search(r"COUNTY \d", k)} for i, v in names.items()}
    q["short"] = np.where(q["gov_type"].eq("school_district"), q["gov_name"].map(lambda x: school_key(str(x))), "")
    s = co_lists.school_lists()
    s = s[s["year"].ge(2012) & ~s["name"].str.contains(r"^city of|^type of|NOT SD|north park schools|san miguel county|^$", case=False)]     # not a district's question
    here = {y: x for y, x in q[q["gov_type"].eq("school_district")].groupby("year")}
    who_, lost = [], []
    for e in s.itertuples():
        k, best = school_key(e.name), []
        for key, short in here[e.year].groupby("key")["short"].first().items():
            alike = [n for n in names.get(key, set()) | {short} if set(k.split()) & set(n.split())]
            best.append((max([0] + [fuzz.token_set_ratio(k, n) / 2 + fuzz.token_sort_ratio(k, n) / 2 for n in alike]), key))
        best.sort(reverse=True)
        sure = best[0][0] >= 60 and (len(best) < 2 or best[0][0] - best[1][0] >= 4)
        who_.append(best[0][1] if sure else None)
        if not sure:
            lost.append(f"{e.year} {e.name} ({e.kind})")
    print("school list entries without a question here:", "; ".join(lost))
    s = s.assign(key=who_, sort=s["kind"].map(sort_of))
    for (year, key), e in s[s["key"].notna()].groupby(["year", "key"]):
        m = q[q["year"].eq(year) & q["key"].eq(key)].sort_values("label")
        if e["yes"].notna().all():                                                                          # 2019 and 2022 on: by the votes the list prints
            cost = np.array([[abs(a - c) + abs(b - d) for c, d in zip(m["yes"], m["no"])] for a, b in zip(e["yes"], e["no"])])
            for i, j in pair(cost, np.inf if len(e) == len(m) else 0.1 * cost.max()):
                give(q, m.index[j], e.iloc[i], "votes")
            continue
        if len(e) > len(m):                                                                                  # a state matching grant listed beside its own bond, and the like
            e = e.assign(n=e["kind"].str.contains("best|matching", case=False)).sort_values("n", kind="stable").drop_duplicates("sort")
        if len(e) < len(m) and m["ask"].eq("issue").sum() == len(e):
            m = m[m["ask"].eq("issue")]
        if len(e) != len(m):
            continue
        if len(e) == 1:
            give(q, m.index[0], e.iloc[0], "only one")
        elif e["sort"].nunique() == 1:
            both = e.iloc[0].copy()
            both["text"], both["money"] = " / ".join(f"{a}: {b}" for a, b in zip(e["money"], e["text"])), ""
            for i in m.index:
                give(q, i, both, "same kind")
        else:                                                                                                # levies come before debts on the ballot
            e = e.assign(o=e["sort"].map({"levy": 0, "other": 1, "debt": 2})).sort_values("o", kind="stable")
            won = (2 * m["yes"] > m["yes"] + m["no"]).tolist()
            if len(e) == 2 and e["won"].tolist() != won and e["won"].tolist()[::-1] == won:                  # the list's results say this ballot had them the other way round
                e = e[::-1]
            for i, (_i, x) in zip(m.index, e.iterrows()):
                give(q, i, x, "order")


def give(q: pd.DataFrame, i, entry, how: str) -> None:
    q.loc[i, ["kind", "text", "money", "how"]] = [entry["kind"], entry["text"], entry["money"], how]
    q.loc[i, ["list_won", "list_share"]] = [entry["won"], entry["share"]]


def attach_counties(q: pd.DataFrame) -> None:
    """By county, label and printed share; in 2013 to 2015 the list prints no labels and the share alone decides."""
    places = q["counties"].str.split(" / ")
    for (year, name), e in co_lists.county_lists().groupby(["year", "name"]):
        own = q["gov_type"].eq("county") & q["gov_name"].eq(f"{name} County") | q["gov_name"].eq(name) & q["gov_name"].isin(["Denver", "Broomfield"])
        others = ~own & q["how"].eq("") & places.map(lambda x: name in x)                                   # library and hospital districts of the county, listed since 2026
        for part, limit in ((own, 6 if e["label"].ne("").any() else 2.5), (others, 1.5)):
            m = q[q["year"].eq(year) & part]
            if not len(m) or not len(e):
                continue
            share = 100 * m["yes"] / (m["yes"] + m["no"])
            cost = np.array([[(50 if x and x != y or part is others and not x else 0) + (min(abs(a - b), 5) if a == a else 2) for b, y in zip(share, m["label"])]
                             for a, x in zip(e["share"], e["label"])])
            done = pair(cost, limit)
            for a, b in done:
                give(q, m.index[b], e.iloc[a], "label" if e["label"].iloc[a] else "share")
            e = e.drop(e.index[[a for a, _b in done]])


def attach_cities(q: pd.DataFrame) -> None:
    """Only where one listed tax, debt or revenue question meets one ballot issue of that town and year, or where all are of one kind.
    The league's lists of 2022 and 2024 on are far from complete and name hardly a failed question, so those years are not used."""
    c = co_lists.city_lists()
    known = {x.upper(): x for x in towns()}
    c["gov"] = [known.get(re.sub(r"^MT\.? ", "MOUNT ", PLACES.sub("", x).upper().replace("FT.", "FORT").strip(" *"))) for x in c["name"]]
    c["gov"] = c["gov"].replace({"Creede": "Town of City of Creede"})
    c = c[c["year"].between(2012, 2021) | c["year"].eq(2023)]
    money = c["kind"].isin(["tax", "debt", "revenue"])
    town = q["gov_type"].eq("municipality") & ~q["gov_name"].isin(["Denver", "Broomfield"])
    for (year, gov), e in c[money].groupby(["year", "gov"]):
        m = q[town & q["year"].eq(year) & q["gov_name"].eq(gov) & q["ask"].eq("issue")]
        if len(e) > len(m) > 0:                                                                              # a tax that repays a debt stands in two lists
            sums = [set(re.findall(r"\$[\d.,]+ ?m?", t.lower())) for t in e["text"]]
            joint = [k != "tax" and (bool(re.search(r"with \w* ?tax (increase|extension)", t, _)) or any(a & b for j, b in enumerate(sums) if j != i and e["kind"].iloc[j] == "tax"))
                     for i, (k, t, a) in enumerate(zip(e["kind"], e["text"], sums))]
            e = e[~np.array(joint)]
        if len(m) == 0 or len(e) != len(m):
            continue
        if len(e) == 1:
            give(q, m.index[0], e.iloc[0], "only one")
        elif e["kind"].nunique() == 1:
            both = e.iloc[0].copy()
            both["text"], both["won"] = " / ".join(e["text"]), None
            for i in m.index:
                give(q, i, both, "same kind")
    for e in c[~money & c["label"].ne("")].itertuples():                                                     # broadband, publication: where the words carry the label
        m = q[town & q["year"].eq(e.year) & q["gov_name"].eq(e.gov) & q["label"].eq(e.label)]
        if len(m) == 1:
            give(q, m.index[0], dict(kind=e.kind, text=e.text, money="", won=e.won, share=None), "label")



# ---------------------------------------------------------------- what the words mean
LIMIT = (r"spending limit wa|revenue limit|property tax lim|\bretain(?! ordinance)|\bkeep\b|excess re\w*nue|de-?bruc|de-?tabor|de-?gallagher|mill.levy float|5\.5 ?(%|percent)|\btabor\b|above first.year|non-property tax|"
         r"excess capital funds|collect,? (?:and )?(?:retain|spend)")
SPECIAL = (r"lodg|excise|occupation|tobacco|nicotine|cigarette|accom+odation|short.term rental|admission|seat tax|head tax|fuel tax|transfer tax|marijuana|marijauna|\bmj\b|\bmmj\b|cannabis|hemp|tax on gas|electric for|"
           r"pollution tax|bag tax|device tax|vacancy|impact fee|\bfees?\b|sweetened")
MONEY_WORDS = [("other_tax", SPECIAL), ("bond", r"\bdebt\b(?! service)|\bbonds?\b|\bloan\b"), ("sales_tax", r"sales (?:&|and|or) use tax|sales tax|\buse tax|(?:%|percent|cent|penny) (?:\w+ ){0,2}tax|\bsales\b"),
               ("property_tax", r"mill.levy|\bmills?\b|property tax|ad valorem|real property"), ("levy_limit_override", LIMIT)]
OTHER_WORDS = [("cannabis", r"marijuana|cannabis"), ("alcohol", r"liquor|alcohol|\bbeer"),
               ("governance", r"term.?limit|\bterms? of office|charter|\belect|commissioners? membership|mayor|trustee|51st state|\bsenator|publi(sh|cation)|recall|donat|campaign|clerk|treasurer|sheriff|constitution|home rule|initiative|"
                              r"referend|ethic|auditor|appoint|ballot access|collective bargaining|salar|oversight board|intergovernmental|\biga\b|transportation authority"),
               ("land_use", r"zoning|annex|fractur|\boil\b|land use|building/fire|slaughter|height|open space|boundar")]
WITHOUT = re.compile(r"\b(with|without|with no)\b (any |an )?(raising|increas\w+|imposing|new|additional)(?:(?!\bshall\b)[^,:;])*[,:;]?", _)


def mechanism(kind: str, text: str, ask: str) -> str:
    """From the list's own kind for schools and towns; for counties from the heading, then from the first lines of the text."""
    fixed = {"term limits": "governance", "publication": "governance", "broadband": "other", "revenue": "levy_limit_override", "debt": "bond"}
    if kind in fixed:
        return fixed[kind]
    if BROADBAND.search(text) or kind != "tax" and re.search(r"franchise|xcel|recycling and organic", text, _):
        return "other"
    if re.search(r"^increase bocc|consolidation of|three to five members", text, _):
        return "governance"
    if re.search(r"^(repeal|prohibit|request)\b[^$%]*marijuana", text, _):
        return "cannabis"
    if re.search(r"sidewalk fee", text, _):
        return "other_tax"
    if re.match(r"without (raising|increasing|imposing)", text, _) and re.search(r"\bretain|\bkeep\b", text, _) and not re.search(r"\bdebt\b|\bexten|existing [^,]{0,40}\btax\b|expiring|pension", text[:300], _):
        return "levy_limit_override"
    for part in (WITHOUT.sub("", heading(text))[:300], WITHOUT.sub("", text)[:300]):
        found = [(m.start(), k) for k, rx in MONEY_WORDS if (m := re.search(rx, part, _))]
        about = [] if kind == "tax" else [(m.start(), k) for k, rx in OTHER_WORDS if (m := re.search(rx, part, _))]
        if about and (not found or ask != "issue" and min(about) < min(found)) and not re.search(r"\btax|\bmills?\b", part[:60], _):
            return min(about)[1] if min(about)[1] != "governance" else "cannabis" if any(k == "cannabis" for _p, k in about) else "governance"
        if found:
            first = min(found)[1]
            if first == "other_tax" and kind != "tax" and not re.search(r"\btax|\bfees?\b", text, _):
                return "other"
            if first == "sales_tax" and re.search(r"(marijuana|tobacco|nicotine)", text[:300], _) and not re.search("tangible personal property", text[:300], _):
                return "other_tax"
            return first if first in ("bond", "levy_limit_override", "property_tax") else "other_tax" if "other_tax" in {k for _p, k in found} else first      # "sales tax on marijuana"
    return "other_tax" if kind == "tax" or re.search(r"\btax", text, _) and ask == "issue" else "other"


BROADBAND = re.compile(r"SB ?05.?152|broadband|high.?speed.internet|telecommunication|title 29, ?article 27|section 29-27", _)
OTHER_ENDS = re.compile(r"housing|homeless|shelter|child ?care|touris|toursim|airport|\becon|marketing|\benergy|climate|greenhouse|\bmining|stock show|tabor refund|recycling and organic", _)
heading = lambda text: re.sub(r"^(?:19|20)\d\d[ :]*", "", text.split(" | ")[0])


def purpose(text: str, gov: str = "") -> str:
    """The purpose named first: in the heading if it names one, else in the first lines. The government's own name (Park County, Winter Park) does not count."""
    if BROADBAND.search(text):
        return "other"
    text = re.sub(r"\(?recreational\)?(?= (?:marijuana|mj|mmj))", "", text, flags=_)
    if gov:
        text = re.sub(rf"\b(?:{re.escape(gov)}|(?:north|south|estes|winter|woodland) park)\b", "here", text, flags=_)
    for part in (WITHOUT.sub("", heading(text)), WITHOUT.sub("", text)):
        words = part.split()
        for n in range(1, len(words) + 1):
            piece = " ".join(words[:n])
            p = purpose_from_text(piece)
            if p != "unknown":
                return p
            if OTHER_ENDS.search(piece):
                return "other"
            if re.search(r"wildfire|forest health", piece, _):
                return "public_safety"
    return "general" if re.search(r"government facilit|county facilit|city facilit", text, _) else "unknown"


RENEWS = re.compile(r"\bextend|\bextension|\brenew(?!able)|(existing|expiring) (\S+ ){0,3}(tax|mills?|levy)|(set|due|scheduled) to expire|will expire|expires in|sunsets? in|^continue|continu\w+ (?:a |the |an )?(?:current|existing|expiring)|continu\w+ (mlo|mill|override|appropriating|0?\.\d)|"
                    r"redirect|repurpos|reallocat|expan\w+ (?:the )?(?:allowable |permitted |of )?(?:sales tax |county lodging tax )?use|allowable uses|expanded uses|widening \w+ \w+ tax use|re-?authoriz", _)
MORE = re.compile(r"increas|additional|\bnew\b|impos|\brais|establish|adopt|creat|repeal\b.{0,40}exemption", _)
USES = re.compile(r"expan\w+[^|]{0,40}\buses?\b|allowable uses|repurpos|reallocat|^continue appropriating", _)


def fresh(text: str, mech: str) -> str:
    if mech == "bond":
        return "new"
    if mech not in ("sales_tax", "other_tax", "property_tax", "levy_limit_override"):
        return "unknown"
    head = heading(text)
    if re.search(r"repeal\b.{0,40}exemption", text, _) or MORE.search(head) and USES.search(head) and re.search("increas", head, _):
        return "new"
    if re.search(r"\bextend\b.{0,80} for the same purposes|after the current [^,]{0,30} expires", text, _):
        return "renewal"
    for part in (head, WITHOUT.sub("", text)[:400]):
        if RENEWS.search(part) and not (part is not head and mech == "levy_limit_override"):
            return "renewal"
        if MORE.search(part) and not (part is head and re.search(r"with(out| no) increas\w+ (in )?any", text, _) and RENEWS.search(text)):
            return "new"
    return "new" if mech == "levy_limit_override" else "unknown"


NUM = r"(\d[\d,]*(?:\.\d+)?|\.\d+)"
DOLLARS = re.compile(r"\$ ?" + NUM + r" ?(million|billion|m\b|k\b|thousand)?", _)
TIMES = {"million": 1e6, "m": 1e6, "billion": 1e9, "k": 1e3, "thousand": 1e3}


def amount(mech: str, money: str, text: str) -> tuple[float | None, str | None]:
    """The sum or rate the list prints: principal of a debt, else yearly dollars, else mills, else percent."""
    def dollars(x):
        m = DOLLARS.search(x)
        v = float(m.group(1).replace(",", "")) * TIMES.get((m.group(2) or "").lower(), 1) if m else None
        return v if v and v >= 1000 else None
    if re.fullmatch(r"\d{4,}(\.0+)?", money):
        money = f"${money}"
    if mech == "bond":
        m = re.search(r"debt\b[^$]{0,60}(\$.*)|(\$.{0,40}) ?(?:in |of )?(?:debt|bond|general obligation)", text, _)
        v = dollars(money) or (dollars(m.group(1) or m.group(2)) if m else None) or dollars(text)
        return (v, "principal") if v else (None, None)
    if mech in ("sales_tax", "other_tax", "property_tax", "levy_limit_override"):
        m = re.search(r"tax(?:es)? be (?:further )?increased[^$]{0,60}(\$.*)", text, _)
        v = dollars(money) or (dollars(m.group(1)) if m else None)
        if v:
            return v, "annual_levy"
        said = re.sub(r"\b(19|20)\d\d (?=mill)", "", f"{money} {text}", flags=_)
        said = re.sub(r"(?<![\d./])(\d)/(\d{1,2})(?= ?(?:%|percent|cent|mill))", lambda m: f"{int(m.group(1)) / int(m.group(2)):g}", said)          # "1/4%", "1/2 mill"
        if USES.search(text) and not re.search("increas|exten", heading(text), _) or re.search(r"cigarette|\bpack\b|cents? per (?!dollar)|no change in the", text, _):
            return None, None                                                                                                                    # no new rate at stake, or several
        unit, kind = (r"(?: ?%| ?percent)", "rate_percent") if mech in ("sales_tax", "other_tax") else (r"[ -]?mills?\b", "rate_mills")
        if m := re.search(rf"from {NUM}(?:{unit})? to {NUM}{unit}", said, _):
            more = round(float(m.group(2)) - float(m.group(1)), 4)
            return (more, kind) if more > 0 else (None, None)
        if re.search(rf"{NUM}{unit}(?: ?(?:-|to|and) ?){NUM}{unit}", said, _) and not re.search(r"\bby\b", said, _):
            return None, None                                                                                                                    # "between 3% and 6%"
        if (m := re.search(NUM + unit, said, _)) and float(m.group(1).replace(",", "")) <= 60:
            return float(m.group(1).replace(",", "")), kind
    return None, None


OF_DISTRICT = {"fire": "public_safety", "library": "parks_culture", "park": "parks_culture", "hospital": "health", "transit": "roads", "water_sewer": "water_sewer", "road": "roads",
               "community_college": "schools", "cemetery": "other"}

def load() -> pd.DataFrame:
    q = measures()
    q["how"], q["kind"], q["text"], q["money"], q["list_won"], q["list_share"] = "", "", "", "", None, np.nan
    attach_schools(q)
    attach_counties(q)
    attach_cities(q)
    rows = []
    for r in q.itertuples():
        words = r.words.lower()
        kind = r.kind or ("bond" if "bond" in words else "mill levy" if re.search(r"mill levy|tax increase|property tax", words) else "")
        text = re.sub(r"\s+", " ", r.text.replace("sa;es", "sales")).strip()
        parts = [x for x in text.split(" / ") if x] if r.how == "same kind" else [text]
        if r.gov_type == "school_district":
            mech = {"debt": "bond", "levy": "levy_limit_override", "other": "other"}[sort_of(kind)] if kind else "other"
            what = "schools"
            age = "unknown" if mech == "other" else "renewal" if mech != "bond" and RENEWS.search(f"{kind} {text}") else "new"
        elif r.how:
            each = {mechanism(kind, x, r.ask) for x in parts}
            mech = each.pop() if len(each) == 1 else "other_tax"
            each = {purpose(x, r.gov_name) for x in parts}
            what = each.pop() if len(each) == 1 else "unknown"
            each = {fresh(x, mech) for x in parts}
            age = each.pop() if len(each) == 1 else "unknown"
        else:
            mech = "bond" if "bond" in words else "property_tax" if kind else "other"
            what, age = "unknown", "new" if mech == "bond" else "unknown"
        if mech == "governance" and re.search(r"\bterms?\b", text, _):                    # whose term it is says nothing about a purpose
            what = "unknown"
        if r.gov_type == "special_district":
            what = OF_DISTRICT.get(r.district_kind, what)
        sure = r.how in ("votes", "only one", "label", "share")
        value, unit = amount(mech, r.money, text) if sure and (r.gov_type == "school_district" or mech != "levy_limit_override") else (None, None)
        note = {"order": " [levies come first on most ballots; which of the day's questions is the levy and which the bond is taken from that order]", "same kind": " [one of these questions]"}.get(r.how, "")
        if not r.how and not kind:
            note = " [by law a tax, debt or revenue question; the source does not say which]" if r.ask == "issue" else " [the source gives no words]"
        said = " ".join(x for x in (f"{r.kind} {r.money}".strip(), text) if x) if r.gov_type == "school_district" else text
        title = f"{r.contest}{': ' + said if said else ''}"
        rows.append(dict(source="co_clarity", source_ref=f"{r.year} {r.counties}: {r.contest}"[:300], state="CO", date=DAYS[r.year], gov_name=r.gov_name, gov_type=r.gov_type, district_kind=r.district_kind, county=r.county,
                         title=title[:600 - len(note)] + note, mechanism=mech, purpose=what, new_or_renewal=age, amount=value, amount_kind=unit, yes=r.yes, no=r.no, threshold=50.0,
                         how=r.how, list_won=r.list_won, list_share=r.list_share, ask=r.ask, label=r.label, list_text=text))
    d = pd.DataFrame(rows)
    d["passed"] = computed_result(d["yes"], d["no"], d["threshold"])
    d["passed_basis"] = "computed"
    return d


if __name__ == "__main__":
    save("co_clarity", load(), public=False)
