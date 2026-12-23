"""Virginia: local referendums in the Department of Elections' historical database, November 2000 to April 2026.

Source: https://historical.elections.virginia.gov (public election records). Three things are taken from it:
  totals     the site's CSV download, one line per answer, with the official winner marked
  precincts  the same download by precinct. It shows who voted, which matters because the site files a town's or a
             district's question under its county
  wording    each question's own page. The ballot's full text is there for nearly every question from 2011 on and for a
             few before; otherwise there is only a short label, cut off at 31 characters in 2000-2001 and 43 in 2006

Result. The site marks the winner ("official"); it agrees with the counts for every question.
Threshold: a simple majority of the votes on the question, for every kind of question and all years here:
  all referendums   Code 24.2-684 governs how each is ordered, voted and certified; the special laws then say:
  bonds             15.2-2611 "a majority of the voters of the locality voting on the question"; counties 15.2-2638
  charter changes   15.2-201: a majority vote obliges the locality to ask the General Assembly for the change
  school board      22.1-57.3 (elected instead of appointed); town election dates 24.2-222.1
  alcohol           4.1-122 to 4.1-124. Until July 2020 the ballot asked whether sales should be permitted, so yes = allow
  housing authority 36-4. Food and beverage tax 58.1-3833, school sales tax 58.1-605.1, courthouse 15.2-1652, betting
                    59.1-391 and casinos 58.1-4123 say "referendum" and leave the count to 24.2-684
(https://law.lis.virginia.gov/vacode/15.2-2611/ and so on.) A yes on a tax or bond allows it and does not order it.
One exception: a watershed improvement district may tax only if two-thirds of the voting landowners, who must also own
two-thirds of the land, agree (10.1-625); that is Timberlake in 2019, whose counts here are the Campbell County part.

Corrections, each found by comparing precincts, wording and news:
  TOWNS, DISTRICTS  questions of a town or a magisterial district that the site files under the county
  ELSEWHERE         questions filed under the wrong place: the City of Fairfax's 2004 school bonds and the City of
                    Richmond's 2003 charter vote under the counties of the same name; Warren County's Shenandoah District
                    under Shenandoah County
  COUNTS            Independence 2011: the site adds the town's total to its parts and so counts every vote twice
  WORDING, AMOUNTS  Fairfax County's 2024 public safety bonds, shown with the text of the City of Fairfax's school bonds
  LEAVE_OUT         advisory questions, a recall, and two incomplete votes
Not in the database, so not here: all of November 2015, Bath County's food tax of November 2009 (it passed), and
November 2026. Fifteen questions of 2002-2009 are listed with zero votes; they land in the rejected file.
"""
from __future__ import annotations

import json
import re
import subprocess
import time
import urllib.parse

import pandas as pd

from ..geo import RAW
from ..purpose import purpose_from_text
from .common import save

DIR = RAW / "va_elect"
SITE = "https://historical.elections.virginia.gov/"
AGENT = "natural-experiments-research/0.1"
YEARS = range(2000, 2027)
LOCAL_TYPES = [2, 3, 4, 5, 6, 7, 8]                         # the site's question types, without constitutional amendments

TOWNS = {                                                   # contest -> town, inside the county the site names
    "2575": "Iron Gate", "2561": "Big Stone Gap", "2547": "Hillsville", "2514": "Vinton", "2491": "Bridgewater",
    "2394": "Appomattox", "2387": "Independence", "2307": "Monterey", "2315": "Gate City", "2318": "Damascus",
    "2287": "Blacksburg", "2288": "Stuart", "2272": "Brookneal", "2275": "Glen Lyn", "2705": "Independence",
    "2709": "Leesburg", "2740": "Culpeper", "2764": "Narrows", "2776": "Damascus", "2777": "Columbia",
    "164986": "Glen Lyn",
}
DISTRICTS = {                                               # contest -> voting area that is not a government
    "2578": "Blue Ridge District", "2546": "Cuckoo District", "2538": "Boydton District", "2550": "Smith River District",
    "2549": "Patrick County outside the Smith River District", "2565": "Banister District",
    "2566": "Callands-Gretna District", "2567": "Chatham-Blairs District", "2568": "Dan River District",
    "2569": "Staunton River District", "2570": "Tunstall District", "2571": "Westover District",
    "2493": "Ridgeway District", "2415": "Cloyd District", "2335": "Draper District",
    "2313": "Massie and Robinson Districts", "2291": "Callands-Gretna District", "2279": "Mineral District",
    "2720": "Buchanan District", "2752": "Atkins District", "2763": "District C",
}
ELSEWHERE = {                                               # contest -> government, type, county, why
    "2504": ("Fairfax", "municipality", None, "10,200 votes against 430,000 on the county's own questions that day; the "
             "city's papers date its $86.8 million school bond to November 2004"),
    "2515": ("Richmond", "municipality", None, "27,567 votes, more than Richmond County has people; the city's vote on "
             "electing its mayor passed with 80%, as this did"),
    "2517": ("Shenandoah District", "special_district", "Warren", "voted in precinct '401 - Shenandoah', which only "
             "Warren County had"),
}
COUNTS = {"2705": (138, 130)}                               # contest -> yes, no
WORDING = {"161249": ""}                                    # the site shows the City of Fairfax's text for a county question
AMOUNTS = {"161249": 126_000_000}                           # from the county's sample ballot of November 2024
LEAVE_OUT = {
    "2587": "advisory", "2734": "advisory", "2760": "advisory", "161087": "advisory",
    "161214": "advisory", "165661": "advisory", "161246": "advisory",
    "161134": "advisory (Acts of 2020, ch. 151)", "161135": "advisory (Acts of 2020, ch. 151)",
    "2537": "Lexington's share of a joint vote with Rockbridge County, which failed 41% to 59%; the county's part is missing",
    "2290": "votes of one outlying precinct of Gretna only",
}
MONUMENT = re.compile(r"monument|memorial(?!.*armory)|confederate", re.I)   # advisory by law: Code 15.2-1812(C)

KINDS = [                                                   # first match wins, on the label and then on the wording
    ("alcohol", r"alcohol|\bwine\b|mixed beverage"),
    ("governance", r"school +board|charter|abolish|election date|election of (the )?(mayor|chairman)|board of supervisors$|"
                   r"biennial election|town council|form of government"),
    ("sales_tax", r"sales tax"),
    ("other_tax", r"food (and|&) beverage|meals tax|tax on food"),
    ("other", r"wagering|casino|courthouse|housing authority|water authority|water system to|electric authority|"
              r"^water & sewer facilities$"),
    ("bond", r"bond|project|\$ ?\d|utilit|metro\b|infrastructure|highways|library|public schools|elementary school|"
             r"high school|fire (&|and) rescue|parks and rec|recreation center|substation|safety center|stormwater|"
             r"renovation|sidewalk|government facilities|regional park|public safety, courts"),
]
DEBT = re.compile(r"contract (a )?debt|issue (its )?(general obligation )?bonds", re.I)
BOND_PURPOSE = [                                            # on the label, then on the stated use, then on the whole text
    ("general", r"community infrastructure|community projects|(government|public) facilit|general government|town hall|"
                r"public safety and parks|parks and recreation and public safety|north street building|^\(1\)"),
    ("roads", r"^streets|\bmetro\b|\broads?\b|highway|parkway|transportation|sidewalk"),
    ("schools", r"schools?\b"),
    ("water_sewer", r"utilit|storm|water|sewer|landfill|solid waste|spillway|flood"),
    ("health", r"human services"),
    ("parks_culture", r"\bparks?\b|recreation|librar|ballfield|community center|greenway|land conservation"),
    ("public_safety", r"public safety|\bfire\b|rescue|sheriff"),
]
USE = re.compile(r"projects (?:for|related to) (.{0,70})|for construction of (.{0,60})|to fund (.{0,90})", re.I)
WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}


def _curl(url: str, dest=None) -> str:
    if dest and dest.exists():
        return ""
    r = subprocess.run(["curl", "-fsSL", "-m", "300", "-A", AGENT, url], capture_output=True, check=True)
    time.sleep(1.2)
    if not r.stdout:
        raise ValueError(f"the site sent an empty file: {url}")
    text = r.stdout.decode("utf-8-sig", "replace")
    if dest:
        dest.write_text(text, encoding="utf-8")
    return text


def _download(first: int, last: int, level: str) -> str:
    q = {"global": {"years": {"from": first, "to": last}},
         "ballotQuestions": {"text": "", "types": LOCAL_TYPES, "number": "", "divisions": []},
         "voterStats": False, "stages": [], "specialElectionsOnly": False}
    return (SITE + "api/download_search.csv?search=" + urllib.parse.quote(json.dumps(q, separators=(",", ":")), safe="")
            + "&division_type=" + level)


def fetch() -> None:
    (DIR / "precincts").mkdir(parents=True, exist_ok=True)
    _curl(_download(YEARS[0], YEARS[-1], "grand_total"), DIR / "ballot_questions.csv")
    for y in YEARS:
        _curl(_download(y, y, "7"), DIR / "precincts" / f"{y}.csv")          # 7 = precinct
    book = DIR / "wording.json"
    words = json.loads(book.read_text()) if book.exists() else {}
    for c in contests()["contest"]:
        if c in words:
            continue
        m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', _curl(f"{SITE}contest/{c}"), re.S)
        page = json.loads(m[1])["props"]["pageProps"]["contest"]
        words[c] = {"details": page["ballotQuestion"]["questionDetails"], "note": page.get("publicNote")}
        book.write_text(json.dumps(words))


def contests() -> pd.DataFrame:
    """One row per local question: the site's label and place, votes, and whether the winner mark is on Yes."""
    d = pd.read_csv(DIR / "ballot_questions.csv", dtype=str, encoding="utf-8-sig")
    d = d[d["district_type"].ne("State") & d["candidate_name"].isin(["Yes", "No"])]
    d = d.assign(votes=pd.to_numeric(d["votes"]), won=d["is_winner"].eq("true"))
    key = ["contest_id", "election_date", "question_text", "question_type", "district_type", "district_name"]
    w = d.pivot(index=key, columns="candidate_name", values=["votes", "won"]).reset_index()
    w.columns = ["contest", "date", "label", "type", "level", "place", "no", "yes", "no_won", "yes_won"]
    if not d.groupby("contest_id").size().eq(2).all():
        raise ValueError("a question without exactly one Yes and one No line")
    return w.assign(date=w["date"].str[:10], label=w["label"].str.replace(r"\s+", " ", regex=True).str.strip())


def precincts() -> pd.DataFrame:
    """Votes by precinct, with the county or city the precinct lies in."""
    cols = ["contest_id", "candidate_name", "district_type", "division_name", "votes", "hierarchy_division_name_1"]
    p = pd.concat(pd.read_csv(f, dtype=str, usecols=cols, encoding="utf-8-sig") for f in sorted((DIR / "precincts").glob("*.csv")))
    p = p[p["district_type"].ne("State") & p["candidate_name"].isin(["Yes", "No"])]
    return p.assign(votes=pd.to_numeric(p["votes"]).fillna(0))


def _wording() -> dict[str, str]:
    out = {}
    for c, v in json.loads((DIR / "wording.json").read_text()).items():
        s = re.sub(r"<[^>]+>|\[ ?\] ?(yes|no)\b\.?|^\W*question( \d)?:", " ", v.get("details") or "", flags=re.I)
        out[c] = re.sub(r"\s+", " ", s).replace("$23,0 I 0,000", "$23,010,000").strip(' "')    # a scanning slip, Arlington 2021
    return out | WORDING


def _place(r, inside) -> tuple:
    """(government, type, county, district kind) of a question."""
    county = r.place.removesuffix(" County")
    if r.contest in ELSEWHERE:
        name, kind, county, _ = ELSEWHERE[r.contest]
        return name, kind, county, "other" if kind == "special_district" else None
    if r.contest in TOWNS:
        return TOWNS[r.contest], "municipality", county, None
    if r.contest in DISTRICTS:
        return DISTRICTS[r.contest], "special_district", county, "other"
    if "Lake Holiday Sanitary District" in r.words:
        return "Lake Holiday Sanitary District", "special_district", county, "water_sewer"
    if r.level == "Town":
        return r.place, "municipality", inside[r.contest].removesuffix(" County"), None
    if r.level.startswith("Timberlake"):
        return "Timberlake Watershed Improvement District", "special_district", "Campbell", "water_sewer"
    if r.level == "County School Board District":                            # county bonds filed under one school seat
        return r.place.split(" - ")[0], "county", r.place.split(" County")[0], None
    if r.place.endswith(" County"):
        return r.place, "county", county, None
    return r.place.removesuffix(" City"), "municipality", None, None         # cities lie outside counties in Virginia


def _kind(label: str, words: str) -> str:
    if DEBT.search(words):
        return "bond"
    for text in (label, words):
        for kind, rx in KINDS:
            if text and re.search(rx, text, re.I):
                return kind
    return "other"


def _purpose(kind: str, label: str, words: str) -> str:
    if kind == "bond":
        use = USE.search(words)
        for text in (label, next(g for g in use.groups() if g) if use else ""):
            for p, rx in BOND_PURPOSE:
                if re.search(rx, text, re.I):
                    return p
        return purpose_from_text(words, "unknown")
    if kind == "sales_tax":
        return "schools"                                                     # the only use the law allows
    if kind == "other_tax":                                                  # a food tax is general unless the ballot ties it down
        school = re.search(r"schools?\b(?! security)|education", words, re.I)
        safety = re.search(r"\bfire\b|emergency|public safety", words, re.I)
        other = re.search(r"general fund|capital improvement fund|government services|boarding ?houses", words, re.I)
        return "general" if other or bool(school) == bool(safety) else "schools" if school else "public_safety"
    if kind == "other" and re.search(r"water (authority|system)|sewer", label + " " + words[:80], re.I):
        return "water_sewer"
    return "other"


def _amount(kind: str, label: str, words: str, year: int):
    if kind == "bond":
        m = re.search(r"\$ ?(\d{1,3}(?:,\d{3})+)", words)
        if not m and len(label) != {2001: 31, 2006: 43}.get(year):            # a label cut off there may have lost digits
            m = re.search(r"\$ ?(\d{1,3}(?:,\d{3})+|\d{7,9})\b(?!,)", label)
        return (float(m[1].replace(",", "")), "principal") if m else (None, None)
    if kind in ("sales_tax", "other_tax"):
        m = re.search(r"(\d+(?:\.\d+)?) ?%|\((\d)\) percent|\b(one|two|three|four|five|six) percent", words, re.I)
        if m:
            return float(m[1] or m[2] or WORDS[m[3].lower()]), "rate_percent"
    return None, None


def load() -> pd.DataFrame:
    d = contests()
    words = _wording()
    d["words"] = d["contest"].map(words).fillna("")
    out = d["contest"].isin(LEAVE_OUT) | d["type"].eq("Recall") | (d["label"] + d["words"]).str.contains(MONUMENT)
    d = d[~out].copy()

    p = precincts()
    inside = p.groupby("contest_id")["hierarchy_division_name_1"].first().to_dict()
    d["short"] = (d["label"].str.replace(r"( - Special Election| \(\d Seats\))$", "", regex=True)
                  .str.replace(r"^(Question: |\d\. )", "", regex=True))
    rows = []
    for r in d.itertuples():
        name, gov_type, county, district = _place(r, inside)
        kind = _kind(r.short, r.words)
        amount, amount_kind = _amount(kind, r.short, r.words, int(r.date[:4]))
        if r.contest in AMOUNTS:
            amount, amount_kind = AMOUNTS[r.contest], "principal"
        yes, no = COUNTS.get(r.contest, (r.yes, r.no))
        counted = yes + no > 0
        title = r.short if r.words.startswith(r.short.rstrip("?")) else f"{r.short}: {r.words}".strip(": ")
        filed = r.place if r.contest in TOWNS or r.contest in DISTRICTS or r.contest in ELSEWHERE else None
        if gov_type == "special_district" and district == "other":
            title += f" ({name}, {county} County)"
        rows.append(dict(
            source="va_elect",
            source_ref=f"contest {r.contest}" + (f" [filed under {filed}]" if filed else "")
            + (" [votes as counted by precinct]" if r.contest in COUNTS else "")
            + (" [Campbell County part]" if r.level.startswith("Timberlake") else ""),
            state="VA", date=r.date, gov_name=name, gov_type=gov_type, district_kind=district, county=county,
            title=title + (" [yes = allow sales]" if kind == "alcohol" else ""),
            mechanism="property_tax" if "power to levy a tax" in r.words else kind,
            purpose="water_sewer" if r.level.startswith("Timberlake") else _purpose(kind, r.short, r.words),
            new_or_renewal="new" if kind in ("bond", "sales_tax", "other_tax") or r.level.startswith("Timberlake") else "unknown",
            amount=amount, amount_kind=amount_kind,
            yes=yes if counted else None, no=no if counted else None,
            threshold=66.6667 if r.level.startswith("Timberlake") else 50.0,
            passed=bool(r.yes_won) if counted else None, passed_basis="official"))
    return pd.DataFrame(rows)


def check() -> None:
    """Three tests of the site against itself: winner marks, precinct sums, and who voted."""
    d, p = contests(), precincts()
    voted = d[d["yes"] + d["no"] > 0]
    print("winner mark disagrees with the counts:", int((voted["yes_won"].astype(bool) != (voted["yes"] > voted["no"])).sum()), "of", len(voted))
    s = p.groupby(["contest_id", "candidate_name"])["votes"].sum().unstack()
    j = voted.set_index("contest").join(s, how="left")
    gap = j[(j["yes"] != j["Yes"]) | (j["no"] != j["No"])]
    print("precincts do not add up to the total:", gap.groupby("place").size().to_dict())
    n = p[p["votes"] > 0].groupby("contest_id")["division_name"].nunique()
    v = voted.assign(n=voted["contest"].map(n), votes=voted["yes"] + voted["no"])
    day = v.groupby(["place", "date"])
    v = v[(v["n"] < 0.6 * v.groupby("place")["n"].transform("max")) & (v["votes"] < 0.5 * v.groupby("place")["votes"].transform("median"))
          | (v["votes"] < 0.6 * day["votes"].transform("max"))]
    known = set(TOWNS) | set(DISTRICTS) | set(ELSEWHERE) | set(LEAVE_OUT)
    print("few voters for the place, and not corrected here:")
    for r in v[~v["contest"].isin(known)].itertuples():
        print("  ", r.contest, r.date, r.place, "|", r.label[:60], "|", int(r.yes), int(r.no), "| precincts", r.n)


if __name__ == "__main__":
    save("va_elect", load(), public=True)
