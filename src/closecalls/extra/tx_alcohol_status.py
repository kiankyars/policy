"""Texas votes on alcohol beside the state's list of places in which each kind of alcohol may be sold.

    python -m closecalls.extra.tx_alcohol_status fetch     the list, one spreadsheet
    python -m closecalls.extra.tx_alcohol_status build     -> data/extra/alcohol_status/tx_tabc.csv, one line for each vote

The list. The Texas Alcoholic Beverage Commission keeps an unofficial sheet, "Wet/Dry Areas in Texas": one row for each county, justice precinct and town, with
codes for the kinds of sale that are legal there. The one on its site is of 4 December 2023. The codes are explained at its foot:
B-Off, W-Off, DS-Off: beer, wine, distilled spirits to take away; B-On, W-On: beer, wine to drink there; MB: mixed drinks; RM: mixed drinks in restaurants
only; W: legal in every part of the place; PW: legal in a part of it only; Dry: nothing.

What a vote changes. Election Code 501.035 lists the ten questions that may be asked, and 501.151 says what a result does: sales become legal, or end, only by
a majority; else nothing changes. A vote touches mixed drinks only if the question names them (501.036). A town's own vote outranks that of its precinct or
county, and a precinct's that of its county (Alcoholic Beverage Code 251.73). A status lasts until the same place votes again (251.72).

The rule. judge() sees the place, the day, the question and what the commission says was legal before the vote, never the counts or the winner.
 1. The question is turned into codes. "All alcoholic beverages including mixed" is B-On, B-Off, W-On, W-Off, DS-Off and MB.
 2. Codes that the vote could not change are dropped: in a vote to allow sales those that were legal in the whole place or in a part of it before, in a vote
    to end sales those that were not legal at all. What was legal before is taken from the closing sentence of the commission's yearly report. For the older
    reports, which are scans, a reader typed it (tx_alcohol_status_scans.csv).
 3. Codes that another vote touches are dropped: a vote in the same place on the same day or later, up to the day of the sheet, or one in the county or, for a
    town, in any justice precinct of its county, since it may take in the town. Other votes are looked for in the study's list, among the votes that the study
    left out, and in the commission's tables of petitions (September 2003 to November 2021). wide=False looks only for votes in the same place.
 4. The sheet is read. "Legal" means that all codes that are left are marked W in every row of the place, "not legal" that none of them is there. Anything
    between the two is "cannot tell".
 5. fits is "yes" if the sheet says what the winner in the study's list would have brought about, else "no".

The rule was written down before any winner was set beside a sheet. At first it used a sheet of April 2009 too, from a web archive that has since turned programs
away. We dropped that sheet after the comparison, for this reason alone, and kept the rest of the rule. With it more votes could be judged, and as large a share
of them fitted.

Known limits. The sheet calls itself unofficial and not guaranteed accurate. It is kept by the same office that writes the yearly reports from which the study
took its votes, and at least two slips of the reports are in the sheet as well (Melissa under Grayson County, Lockney under Hale County). So the two are not
independent, and a wrong report by a county clerk would be in both. Votes that no list has cannot be seen: many of 1970 to 1993, and nearly all from September
2021 to December 2023. Precinct lines are redrawn after each census. Which places have a row is not random: rows seem to be added after a vote.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

from ..geo import ROOT
from ..votes import tx_tabc
from . import web

HERE, VOTES, RAW = Path(__file__).with_suffix(""), ROOT / "data" / "votes", tx_tabc.DIR
OUT = ROOT / "data" / "extra" / "alcohol_status"
URL = "https://www.tabc.texas.gov/static/sites/default/files/2021-08/county-wet-dry-status.xls"
SHEET, DAY = web.DIR / "alcohol_status" / "tabc_county-wet-dry-status.xls", "2023-12-04"

ON, OFF = {"B-On", "W-On"}, {"B-Off", "W-Off"}
BEER_WINE, TAKE_AWAY = ON | OFF, OFF | {"DS-Off"}
NO_MIXED = BEER_WINE | {"DS-Off"}
ALL = NO_MIXED | {"MB"}

# Kinds of sale in words, the longest first. The words of the ballot and those of the reports are the same.
KINDS = [
    (r"wine (?:on the premises of|by) a holder of (?:a )?winery", {"W-Winery"}),
    (r"alcoholic beverages?(?: sales?)?,?\.? including (?:the sale of )?mixed(?: beverages?)?", ALL),
    (r"(?:alcoholic beverages?(?: sales?)?|sales of alcoholic beverages),? except (?:the sale of )?mixed beverages?", NO_MIXED),
    (r"alcoholic beverages? for off.premises?", TAKE_AWAY),
    (r"beer and wine sales for off.premises?|off.premises? sales of beer and wine", OFF),
    (r"sales for off.premises?", TAKE_AWAY),
    (r"alcoholic beverages? for on.premises?", ON | {"MB", "RM"}),
    (r"mixed beverages?,? (?:in )?restaurants?|sale in restaurants|mixed beverages by food and beverage certificate", {"RM"}),
    (r"distilled spirits for off.premises?", {"DS-Off"}),
    (r"beer and mixed beverages for on.premises?", {"B-On", "MB"}),
    (r"beer, wine,? and mixed beverages?", BEER_WINE | {"MB"}),
    (r"beer for (?:both )?on and off.premises?", {"B-On", "B-Off"}),
    (r"beer (?:and )?(?:wine|wing) (?:for )?off.{0,2}premises?", OFF),
    (r"beer and wine for on.premises?", ON),
    (r"beer (?:and )?(?:wine|wing)\b", BEER_WINE),
    (r"beer for off.premises?", {"B-Off"}),
    (r"beer for on.premises?", {"B-On"}),
    (r"wine for off.premises?", {"W-Off"}),
    (r"mixed beverages?", {"MB"}),
    (r"\bbeer\b", {"B-On", "B-Off"}),
    (r"\bwine\b", {"W-On", "W-Off"}),
    (r"alcoholic beverages?|alcoholic sales|alcohol sales", NO_MIXED),
]
PART = r"in (?:large )?part|in various parts|most part|partial|partly|largely|mostly|parts\b|portion"


def plain(words: str) -> str:
    """Without quotation marks and odd hyphens, so that the patterns above need not know them."""
    s = re.sub(r"[“”\"‟„’‘']", "", words).replace("‐", "-").replace("–", "-")
    return re.sub(r"\s+", " ", re.sub(r"-\s+", "-", s)).strip(" .,")


def codes(words: str) -> set:
    """The codes of all kinds of sale named in the words."""
    s, found = plain(words).lower(), set()
    for pattern, kinds in KINDS:
        s, n = re.subn(pattern, " # ", s)
        found |= kinds if n else set()
    return found


def question(title: str) -> tuple[set, bool, bool]:
    """(codes asked about, does "yes" allow or keep the sale?, was the vote held to end sales?)"""
    ask, _, tag = title.partition(" [yes=")
    asked = codes(re.sub(r"\ball alcoholic beverages$", "alcoholic beverages", plain(ask).lower()))
    return asked, not tag.startswith("prohibits"), tag.startswith(("prohibits", "keeps"))


# The few closing sentences that need a person: (legal in the whole place, legal in a part of it).
BY_EYE = {
    "FY00.pdf entry 1": (set(), OFF),            # Bartonville: held to change the status of areas annexed since the last election
    "FY04.pdf entry 19": (set(), OFF | {"MB"}),  # Burleson: dry in Johnson County, the part in Tarrant County wet for these
    "FY04.pdf entry 20": (set(), OFF | {"MB"}),
    "FY05.pdf entry 28": (set(), ALL),           # Oak Ridge: wet for all "except in recently annexed areas"
    "FY09.pdf entry 12": (set(), OFF),           # Southlake: "not wet for all beer and wine sales for off-premises consumption"
    "FY11.pdf entry 3": (set(), ALL),            # Harker Heights: "no longer wet throughout" because of annexations
    "FY11.pdf entry 5": (set(), ALL),            # Meridian: the same
    "FY13.pdf entry 4": (set(), OFF),            # Frisco: annexed portions were dry
    "FY13.pdf entry 5": (set(), {"RM"}),
    "FY14.pdf entry 9": (OFF, set()),            # Lewisville: sales to take away were limited to beer and wine
    "FY15.pdf entry 46": (set(), OFF),           # Overton: wet in Smith County, dry in Rusk County
}


def was_legal(words: str, asked: set) -> tuple[set, set, set] | None:
    """What was legal before the vote, from the report's closing sentence: in the whole place, in a part of it, and not known.
    None where the sentence does not say. What the report does not name was not legal, unless it only says what was not."""
    s = re.sub(r"\bnot wet\b", "dry", plain(words))
    s = re.split(r"(?i),? but not for|\. As a result|\. Following", s)[0]
    s = re.sub(r"(?i)for such sales", "for the kinds asked", s)
    marks = list(re.finditer(r"\b(wet|dry)\b", s))
    if not marks:
        return None
    whole, part, said_dry, all_dry, any_wet = set(), set(), set(), False, False
    for i, m in enumerate(marks):
        clause = s[m.end(): marks[i + 1].start() if i + 1 < len(marks) else None]
        lead = re.split(r"(?i)\b(?:and|but)\b", s[marks[i - 1].end(): m.start()])[-1] if i else s[: m.start()]
        split = re.search(PART, lead + " # " + clause[:40], re.I)
        kinds = asked if "for the kinds asked" in clause else codes(clause)
        if split and (m[1] == "wet" or kinds):
            part |= kinds
            any_wet |= m[1] == "wet"
        elif m[1] == "wet":
            whole |= kinds
            any_wet = True
        else:
            said_dry |= kinds
            all_dry |= not kinds or bool(re.search(r"(?i)\balcohol(?:ic)?(?: beverages?)?(?: sales?)?(?: (?:before|prior)\b|$)", clause.strip()))
    said_dry |= {"MB", "RM"} if said_dry & {"MB", "RM"} else set()
    said_dry |= {"W-Winery"} if "W-On" in said_dry else set()
    unknown = set() if any_wet or all_dry else asked - part - said_dry
    return whole, part - whole, unknown


def sheet_codes(text: str) -> dict:
    """{code: "W" or "PW"} from a cell of the sheet such as "W: B-Off, W-Off;  PW: DS-Off, MB"."""
    s = text.replace("B-Of,", "B-Off,").replace("B:On", "B-On").replace("RB", "RM")
    s = s.replace("B-Off, B-Off, W-On, W-Off", "B-On, B-Off, W-On, W-Off").replace("B-On, B-Off, W-On, B-Off", "B-On, B-Off, W-On, W-Off")
    out, mark = {}, "W"
    for t in re.findall(r"\bPW\b|\bW(?=\s*:)|W-Winery|[BW]-On|[BW]-Off|DS(?:-Off)?|MB|RM", s, re.I):
        if t.upper() in ("PW", "W"):
            mark = t.upper()
            continue
        code = {"DS": "DS-Off", "DS-OFF": "DS-Off", "W-WINERY": "W-Winery"}.get(t.upper(), t[:2].upper() + t[2:].capitalize() if "-" in t else t.upper())
        out[code] = "W" if out.get(code) == "W" else mark
    return out


def reads(rows: list[dict], code: str) -> str:
    """W, PW or - for one code over all rows of a place. Where all mixed drinks are legal, those in restaurants are too."""
    marks = [max(r["codes"].get(code, "-"), r["codes"].get("MB", "-") if code == "RM" else "-") for r in rows]     # "-" < "PW" < "W"
    return marks[0] if len(set(marks)) == 1 else "PW"


# Places. A place is (kind, name or number, counties); names are compared in small letters and without points.
SAME_NAME = {       # spelling in a sheet, a table or the study's list: the usual one
    "granite shores": "granite shoals", "westminister": "westminster", "zavala": "zavalla", "winnfield": "winfield", "itasea": "itasca", "revenna": "ravenna",
    "lowery crossing": "lowry crossing", "royce city": "royse city", "sunnyville": "sunnyvale", "trentop": "trenton", "sulpher springs": "sulphur springs",
    "cliffton": "clifton", "wimberly": "wimberley", "deleon": "de leon", "willis point": "wills point", "grande saline": "grand saline",
    "mclendon chisolm": "mclendon chisholm", "kerns": "kerens", "dekalb": "de kalb", "hamblin": "hamlin", "savory": "savoy", "clark": "dish",
    "roundrock": "round rock", "south lake": "southlake", "west lake": "westlake", "nederwald": "niederwald", "cransfill gap": "cranfills gap", "dangerfield": "daingerfield", "cohoma": "coahoma"}


def town(name: str) -> str:
    s = re.sub(r"\((?:part|most)\)", "", name, flags=re.I).lower().replace("’", "").replace("'", "").replace(".", "").replace("-", " ")
    s = re.sub(r"\bst\b", "saint", re.sub(r"\bmt\b", "mount", re.sub(r"\bft\b", "fort", s)))
    s = re.sub(r"\s+", " ", s).strip()
    return SAME_NAME.get(s, s)


def counties(names: str) -> frozenset:
    return frozenset(re.sub(r" county$", "", c.strip().lower()).replace("mccullogh", "mcculloch") for c in re.split(r"[,/]", names))


def place(name: str, where: str) -> tuple:
    """(kind, name or number, counties) of a place as named in the study's list, in a sheet or in a table of petitions."""
    if re.search(r"(?i)as of 1|as it existed|former city", name):
        return "former", re.sub(r"\W*former city(?: of)?\W*", "", name.lower()), counties(where)
    number = re.match(r"(?i)(?:justice precinct|precinct|jp\.? ?(?:pct\.?)?|kp|pct\.?) ?(\d[\w/-]*(?: ?C+\b)?)", name)
    if number:
        return "precinct", number[1].replace(" ", "").upper().lstrip("0"), counties(where)
    if re.search(r"(?i) county$|^cou\w*wide", name):
        return "county", "", counties(where)
    return "town", town(name), counties(where)


def sheet(path) -> list[dict]:
    """The rows of a sheet: row number, place, whether it says that only a part of the town lies in this county, and the codes."""
    import xlrd
    s, out = xlrd.open_workbook(path).sheet_by_index(0), []
    for i in range(7, s.nrows):
        county, name, text = (re.sub(r"\s+", " ", str(s.cell_value(i, j))).strip() for j in range(3))
        if county and name:
            out.append(dict(row=i + 1, county=county, name=name, text=text, place=place(name, county), part=bool(re.search(r"(?i)\((?:part|most)", name)), codes=sheet_codes(text)))
    return out


def rows_of(where: tuple, rows: list[dict]) -> list[dict]:
    """The rows of a place. A town that lies in several counties has a row marked "(part)" in each."""
    kind, name, inside = where
    hits = [r for r in rows if r["place"][:2] == (kind, name)]
    own = [r for r in hits if r["place"][2] & inside]
    return own + [r for r in hits if kind == "town" and own and r not in own and r["part"]]


WORDS = {"B-On": "beer to drink there", "B-Off": "beer to take away", "W-On": "wine to drink there", "W-Off": "wine to take away", "DS-Off": "spirits to take away",
         "MB": "mixed drinks", "RM": "mixed drinks in restaurants", "W-Winery": "wine at wineries"}


def named(kinds: set) -> str:
    return ", ".join(k for k in WORDS if k in kinds)


def touches(kinds: set) -> set:
    """A vote on all mixed drinks also settles those in restaurants."""
    return kinds | ({"RM"} if "MB" in kinds else set())


def in_the_way(vote: dict, other: dict) -> bool:
    """May the other vote have changed the status of the voting place: the place itself, its county, or for a town a precinct of its county?"""
    (kind, name, inside), (kind2, name2, inside2) = vote["place"], other["place"]
    if not inside & inside2:
        return False
    return (kind, name) == (kind2, name2) or kind2 == "county" or (kind == "town" and kind2 in ("precinct", "former"))


def side(mark: str, in_part: bool) -> str | None:
    """What one code shows. A sale that was legal in a part of the place before a vote to end it is still legal in that part if the vote failed."""
    return {"W": "allowed", "PW": "allowed" if in_part else None, "-": "not allowed"}[mark]


def judge(vote: dict, sheet: list[dict], others: list[dict], wide: bool = True) -> dict:
    """What the list says about one vote: "allowed" (as after a win of those for the sale), "not allowed" or "cannot tell". `vote` has the day, the place, the
    kinds asked about (codes), whether it was held to end sales, and what was legal before (whole, part, unknown)."""
    rows = rows_of(vote["place"], sheet)
    out = dict(vote_id=vote["id"], source_ref_2="; ".join(f"row {r['row']}, {r['county']}: {r['name']}" for r in rows),
               list_says=" | ".join(r["text"] for r in rows), verdict="cannot tell", judged="", other="")
    if not rows:
        return out | dict(reason="the place is not in the list")
    asked, whole = vote["codes"], touches(vote["whole"])
    part = touches(vote["part"]) - whole
    left = asked & (whole | part) if vote["ending"] else asked - whole
    if not left:
        return out | dict(reason="not legal before the vote" if vote["ending"] else "legal before the vote")
    left -= vote["unknown"]
    if not left:
        return out | dict(reason="what was legal before is not known")
    left = left if vote["ending"] else left - part
    if not left:
        return out | dict(reason="legal in a part of the place before the vote")
    met = [o for o in others if vote["date"] <= o["date"] <= DAY and o["id"] != vote["id"] and touches(o["codes"]) & left and in_the_way(vote, o)
           and (wide or o["place"][:2] == vote["place"][:2])]
    out["other"] = "; ".join(sorted({f"{o['date']} {o['label']}" for o in met}))
    left -= set().union(*(touches(o["codes"]) for o in met))
    if not left:
        return out | dict(reason="another vote on the same kind of sale")
    shown = {side(reads(rows, k), k in part) for k in left}
    out |= dict(judged=named(left))
    if len(shown) > 1 or None in shown:
        return out | dict(reason="the list shows something between the two")
    return out | dict(verdict=shown.pop(), reason="")


# Votes held in a precinct as it was drawn long ago: the study's list names five of them without saying so.
OLD_PRECINCTS = {("FY11.pdf entry 6", "Burnet"), ("FY11.pdf entry 7", "Burnet"), ("AR1993.pdf page 67", "Mitchell"), ("AR1996.pdf page 82", "Limestone")}


def entries() -> dict:
    """The words after each result in the typed yearly reports, by source_ref. Where two questions of one day share a closing sentence, it follows the second."""
    files = [RAW / "library" / f"FY{y % 100:02}.pdf" for y in range(1997, 2017)] + [RAW / Path(p).name for p in tx_tabc.CURRENT.values()]
    out = {}
    for f in files:
        text = subprocess.run(["pdftotext", "-layout", str(f), "-"], check=True, capture_output=True, text=True).stdout
        rest = [q[6] for q in tx_tabc._questions(text)]
        rest = [after if re.search(r"same\s+date,?\s*$", r) else r for r, after in zip(rest, rest[1:] + [""])]
        out |= {f"{f.name} entry {n}": r for n, r in enumerate(rest, 1)}
    return out


def before(words: str) -> str:
    """The closing sentence up to where it turns to what the vote changed."""
    s = re.sub(r"\s+", " ", words)
    return re.split(r"(?i),? ?(?:and|but|while)? ?(?:is now|now is|now after|became|remain|(?:is |and |now )*after the election|is [“\"]?wet|is [“\"]?dry)", s)[0]


def votes() -> list[dict]:
    """The study's votes without their counts and winners."""
    d = pd.read_csv(VOTES / "tx_tabc.csv.gz", usecols=["vote_id", "source_ref", "date", "gov_name", "county", "title"], dtype=str)
    typed = entries()
    scans = pd.read_csv(f"{HERE}_scans.csv", dtype=str, keep_default_na=False).set_index(["source_ref", "gov_name", "date"])["words"]
    out = []
    for r in d.itertuples():
        asked, allows, ending = question(r.title)
        words = before(typed[r.source_ref]) if r.source_ref in typed else scans.get((r.source_ref, r.gov_name, r.date), "dry")
        legal = (*BY_EYE[r.source_ref], set()) if r.source_ref in BY_EYE else was_legal(words, asked) or (set(), set(), asked)
        where = place(r.gov_name, r.county)
        where = ("former", *where[1:]) if (r.source_ref, r.county) in OLD_PRECINCTS else where
        out.append(dict(id=r.vote_id, date=r.date, place=where, codes=asked, allows=allows, ending=ending, whole=legal[0], part=legal[1], unknown=legal[2],
                        words=words, title=r.title, ref=r.source_ref, name=r.gov_name, county=r.county))
    return out


def petitions() -> pd.DataFrame:
    """The commission's tables of petitions, September 2003 to 2021: elections that took place or were set, without their results."""
    cols, parts = ["county", "place", "issue", "petition", "date", "status"], []
    for f in sorted((RAW / "library").glob("petitions*.html")):
        parts.append(pd.read_html(f, encoding="utf8")[1].iloc[1:].set_axis(cols, axis=1).astype(str).assign(file=f.name))
    for f in sorted(RAW.glob("20*-local-option-petition-election-results.xls")):
        parts.append(pd.read_excel(f, header=None).set_axis(cols, axis=1).astype(str).assign(file=f.name))
    d = pd.concat(parts, ignore_index=True)
    d["date"] = pd.to_datetime(d["date"].where(~d["date"].isin(["nan", "NaT"])), errors="coerce", format="mixed").dt.strftime("%Y-%m-%d")
    d = d.dropna(subset=["date"]).assign(county=lambda x: x["county"].str.strip(), place=lambda x: x["place"].str.replace(r"\s+", " ", regex=True).str.strip())
    wrong = [tx_tabc._WRONG_COUNTY.get((name, county)) for name, county in zip(d["place"], d["county"])]
    d["county"] = pd.Series(wrong, index=d.index).fillna(d["county"])
    return d[d["file"].eq(d.groupby(["county", "date"])["file"].transform("last"))]          # a table made before the election day was mended in the next one


def table_codes(issue: str) -> set:
    """The tables shorten the questions: "Beer & Wine", "Mixed beverages - restaurants w/ FB only.", "All alcoholic beverages except MB"."""
    s = issue.lower().replace("&", "and").replace("except mb", "except mixed beverages").replace("off-premises only", "for off-premises").replace("off premises", "for off-premises")
    if "winery" in s:
        return {"W-Winery"}
    return {"RM"} if "restaurant" in s else codes(re.sub(r" - (?:for )+", " for ", s.replace("beer - for", "beer for")).replace("beer off-premises", "beer for off-premises"))


def other_votes(ours: list[dict]) -> list[dict]:
    """All votes that may lie between a vote and the list: the study's own, those it left out, and those only the tables of petitions have."""
    out = [dict(id=v["id"], date=v["date"], place=v["place"], codes=v["codes"], label=f"{v['name']}: {named(v['codes'])}") for v in ours]
    left_out = pd.read_csv(VOTES / "tx_tabc.rejected.csv.gz", usecols=["source_ref", "date", "gov_name", "county", "title"], dtype=str)
    out += [dict(id=r.source_ref, date=r.date, place=place(r.gov_name, r.county), codes=question(r.title)[0], label=f"{r.gov_name}: {named(question(r.title)[0])} (left out of the study)")
            for r in left_out.itertuples()]
    known = {}
    for o in out:
        known.setdefault((o["place"][:2], o["date"]), []).append(o)
    for (county, name, date), g in petitions().groupby(["county", "place", "date"]):
        where = place(name, county)
        same_day = [o for o in known.get((where[:2], date), []) if o["place"][2] & where[2]]
        if len(same_day) >= len(g):                           # the same elections as in the study's list
            continue
        out += [dict(id=f"{r.file} {county} {name}", date=date, place=where, codes=table_codes(r.issue), label=f"{name}, {county}: {named(table_codes(r.issue))} (table of petitions only)")
                for r in g.itertuples() if table_codes(r.issue) not in [o["codes"] for o in same_day]]
    return out


SALES = [(ALL, "all alcohol with mixed drinks"), (NO_MIXED, "all alcohol but mixed drinks"), (BEER_WINE, "beer and wine"), (TAKE_AWAY, "all alcohol to take away"), (OFF, "beer and wine to take away"),
         (ON, "beer and wine to drink there"), ({"B-On", "B-Off"}, "beer"), ({"W-On", "W-Off"}, "wine")] + [({k}, w) for k, w in WORDS.items()]


def in_words(kinds: set) -> str:
    """Codes in plain words, for example "beer and wine to take away, mixed drinks in restaurants"."""
    out, left = [], set(kinds)
    for group, words in SALES:
        if group <= left:
            out, left = out + [words], left - group
    return ", ".join(out)


def sale(v: dict) -> str:
    """What the vote was about, where, and which way "yes" points."""
    several = v["county"].split(", ")
    where = v["name"] if "County" in v["name"] else f"{v['name']} ({' and '.join(several)} {'counties' if len(several) > 1 else 'County'})"
    what = f"{in_words(v['codes'])} [{named(v['codes'])}] in {where}"
    return f"held to end the sale of {what}; yes {'keeps' if v['allows'] else 'ends'} it" if v["ending"] else f"would allow {what}"


def status_before(v: dict) -> str:
    """What the report calls legal before the vote."""
    said = [in_words(v["whole"])] * bool(v["whole"]) + [f"in a part: {in_words(v['part'])}"] * bool(v["part"]) + [f"not said: {in_words(v['unknown'])}"] * bool(v["unknown"])
    return "; ".join(said) or "nothing"


def why(j: dict, wet_won: bool) -> str:
    if j["verdict"] == "cannot tell":
        return j["reason"] + (f": {j['other']}" if j["reason"].startswith("another vote") else f" ({j['judged']})" if j["judged"] else "")
    return f"{j['judged']}: {'legal' if j['verdict'] == 'allowed' else 'not legal'} by the list, and the study's winner is the side {'for' if wet_won else 'against'} the sale"


def compare(ours: list[dict], judged: list[dict]) -> pd.DataFrame:
    """Sets the study's winners beside what the list says. Only here are counts and winners read."""
    d = pd.read_csv(VOTES / "tx_tabc.csv.gz", usecols=["vote_id", "passed", "margin"]).set_index("vote_id")
    rows = []
    for v, j in zip(ours, judged):
        wet_won = bool(d.at[v["id"], "passed"]) == v["allows"]
        fits = "cannot tell" if j["verdict"] == "cannot tell" else "yes" if (j["verdict"] == "allowed") == wet_won else "no"
        rows.append(dict(vote_id=v["id"], source_ref_2=j["source_ref_2"], sale=sale(v), before=status_before(v), list_day=DAY, list_says=j["list_says"], fits=fits, why=why(j, wet_won),
                         date=v["date"], margin=d.at[v["id"], "margin"], wet_won=wet_won, allowed=j["verdict"] == "allowed"))
    return pd.DataFrame(rows)


def counts(d: pd.DataFrame) -> dict:
    """Judged, fitting and not; what a coin would make fit; and what the same winners would, dealt out at random among the same votes."""
    d = d[d["fits"].ne("cannot tell")]
    p, q = d["allowed"].mean(), d["wet_won"].mean()
    return dict(judged=len(d), fits=int(d["fits"].eq("yes").sum()), no=int(d["fits"].eq("no").sum()), coin=len(d) / 2, dealt=round(float(len(d) * (p * q + (1 - p) * (1 - q))), 1))


COLUMNS = ["vote_id", "source_ref_2", "sale", "before", "list_day", "list_says", "fits", "why"]


def build() -> dict:
    ours, rows = votes(), sheet(SHEET)
    others = other_votes(ours)
    d, narrow = (compare(ours, [judge(v, rows, others, w) for v in ours]) for w in (True, False))
    OUT.mkdir(parents=True, exist_ok=True)
    d[COLUMNS].to_csv(OUT / "tx_tabc.csv", index=False)
    close = d["margin"].abs() < 5
    out = {name: dict(votes=len(x), **counts(x)) for name, x in {"all": d, "within five points": d[close], "only votes in the same place count as another vote": narrow,
                                                                 "the same, within five points": narrow[narrow["margin"].abs() < 5]}.items()}
    for name, x in out.items():
        print(name, x)
    print(d.loc[d["fits"].eq("cannot tell"), "why"].str.replace(r"[:(].*", "", regex=True).str.strip().value_counts().to_string())
    return out


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        web.get(URL, SHEET, least=100_000)
    else:
        build()
