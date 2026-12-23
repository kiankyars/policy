"""Rhode Island: local ballot questions of cities and towns, 1998 to now, with special elections from 2011. Westerly's own
record adds that town's special elections from 1990 to 2007.

Sources: the Board of Elections' result files (general elections of even years, https://elections.ri.gov, and the state's JSON
files for 2010-2024), its reports on special elections, its sample ballots (full wording, 2020-2026), and Westerly's own list of
referenda since 1990. There are no local questions in the state's files for 2000 or before 1998.

RESULT. The files give counts only, so passed is computed. THRESHOLD: a simple majority for everything here.
  charters, charter amendments and local acts   RI Constitution Art. XIII s. 4, 7, 8: "a majority of the qualified electors ...
                                                voting" (https://rilegislature.gov/riconstitution/Constitution/C13.aspx)
  bonds                                         each bond act: "upon the approval of this act by a majority of those voting on
                                                the question" (over 100 acts of 2002-2018 read, all alike; for instance
                                                https://webserver.rilegislature.gov/PublicLaws/law12/law12153.htm)
  cannabis sales (2022)                         RI Gen. Laws 21-28.11-15
TITLES. 2002 and 2008-2014 results say only "QUESTION 5 - TOWN OF X". ri_local_labels.csv says what a question was where the
state's bond acts of that year leave no doubt; where a town had several bond questions the acts do not say which is which, so
the title lists them all. Every other question of those years stays "subject not stated" with mechanism "other".
REGIONAL MEASURES (JOINT below) are one row for the school district. Where every member town had to approve, the row carries the
votes of the town with the lowest yes share, because that town decided the result.
LEFT OUT (EXCLUDE below): advisory questions and one impossible count; Westerly's petitions to change lines of an adopted budget
(1991-2003), whose rule was not found, and its September 1997 recreation bond, for which the record repeats the counts of the
vote before it; recalls; Chariho's May 2024 bond, whose count by town was not found; Providence's pension bond of June 2022,
which the city called non-binding.
The 2012 charter questions take their subjects from the state's list of that year's charter amendments.
"""
from __future__ import annotations

import html
import json
import re
import subprocess
import time
import zipfile
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup

from ..geo import RAW
from ..purpose import purpose_from_text
from ..schema import computed_result
from .common import save

DIR = RAW / "ri_local"
HERE = Path(__file__).parent
DATES = {1998: "1998-11-03", 2002: "2002-11-05", 2004: "2004-11-02", 2006: "2006-11-07", 2008: "2008-11-04", 2010: "2010-11-02",
         2012: "2012-11-06", 2014: "2014-11-04", 2016: "2016-11-08", 2018: "2018-11-06", 2020: "2020-11-03", 2022: "2022-11-08",
         2024: "2024-11-05", 2026: "2026-11-03"}
COUNTY = {t: c for c, towns in {
    "Bristol": "Barrington Bristol Warren",
    "Kent": "Coventry East_Greenwich Warwick West_Greenwich West_Warwick",
    "Newport": "Jamestown Little_Compton Middletown Newport Portsmouth Tiverton",
    "Washington": "Charlestown Exeter Hopkinton Narragansett New_Shoreham North_Kingstown Richmond South_Kingstown Westerly",
    "Providence": "Burrillville Central_Falls Cranston Cumberland East_Providence Foster Glocester Johnston Lincoln North_Providence "
                  "North_Smithfield Pawtucket Providence Scituate Smithfield Woonsocket",
}.items() for t in towns.replace("_", "~").split() for t in [t.replace("~", " ")]}

EXCLUDE = {
    (1998, "Little Compton", 5): "11,574 yes votes in a town of 3,500 people",
    (2004, "East Greenwich", 22): "advisory: health care recommendation",
    (2004, "Warwick", 16): "advisory: airport expansion",
    (2006, "Bristol", 11): "advisory: should the town pursue a wind turbine",
    (2010, "Westerly", 6): "marked non-binding in the town's record",
    (2016, "Smithfield", 8): "marked non-binding",
}
# year, rule, title, mechanism, purpose, amount, government, its type, {town: question number}
JOINT = [
    (2004, "each", "Amendments to the Chariho Act", "governance", "schools", None, "Chariho", {"Charlestown": 15, "Hopkinton": 15, "Richmond": 16}),
    (2004, "total", "School district bonds, $22,800,000", "bond", "schools", 22_800_000, "Bristol Warren", {"Bristol": 16, "Warren": 15}),
    (2004, "total", "School construction bonds, $45,720,000", "bond", "schools", 45_720_000, "Foster-Glocester", {"Foster": 15, "Glocester": 16}),
    (2006, "each", "Amendment to the Chariho Act: personal property", "governance", "schools", None, "Chariho",
     {"Charlestown": 19, "Hopkinton": 22, "Richmond": 10}),
    (2006, "each", "Amendment to the Chariho Act: budget", "governance", "schools", None, "Chariho", {"Charlestown": 20, "Hopkinton": 23, "Richmond": 11}),
    (2006, "each", "Amendment to the Chariho Act: payment schedules", "governance", "schools", None, "Chariho",
     {"Charlestown": 21, "Hopkinton": 24, "Richmond": 12}),
    (2006, "each", "School regionalization, all grades", "governance", "schools", None, "Foster-Glocester", {"Foster": 10, "Glocester": 10}),
    *[(2008, "each", f"One of three school bond questions ($2,706,000 middle school; $4,447,000 R.Y.S.E. school; $17,847,000 high school), "
       f"the {word} on the ballot", "bond", "schools", None, "Chariho", {"Charlestown": 11 + i, "Hopkinton": 3 + i, "Richmond": 4 + i})
      for i, word in enumerate(("first", "second", "third"))],
    (2016, "each", "Bonds for a new R.Y.S.E. school building and campus improvements, $6,000,000", "bond", "schools", 6_000_000, "Chariho",
     {"Charlestown": 9, "Hopkinton": 8, "Richmond": 8}),
    (2022, "each", "Establish a Newport and Middletown regional school district", "governance", "schools", None, "Newport", {"Newport": 5, "Middletown": 4}),
    (2024, "each", "Improvements at the Switch Road campus, $15,000,000 bonds and notes", "bond", "schools", 15_000_000, "Chariho",
     {"Charlestown": 6, "Hopkinton": 6, "Richmond": 6}),
    (2026, "total", "Elementary school on a single campus, $116,000,000 bonds and notes", "bond", "schools", 116_000_000, "Chariho",
     {"Charlestown": 6, "Hopkinton": 6, "Richmond": 6}),
]
DISTRICT_COUNTY = {"Chariho": "Washington", "Bristol Warren": "Bristol", "Foster-Glocester": "Providence"}
# contests that carry the heading of their group instead of a number, and one misnumbered question
NUMBER = {(2018, "Middletown", "689"): 4, (2018, "North Smithfield", "703"): 5, (2018, "Warren", "731"): 4, (2020, "Bristol", "633"): 3}


def fetch() -> None:
    """Download every original listed in ri_local_files.csv from where it was first published."""
    sh = Path(__file__).resolve().parents[1] / "fetch.sh"
    for file, url in pd.read_csv(HERE / "ri_local_files.csv").itertuples(index=False):
        out = DIR / file
        if out.exists():
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        if "westerlyri.gov" in url:                    # answers 404 to the HEAD request that fetch.sh sends first, but serves the file
            subprocess.run(["curl", "-fsSL", "-A", "natural-experiments-research/0.1", "-o", str(out), url], check=True)
        else:
            subprocess.run(["bash", str(sh), url, str(out)], check=True)
        if out.suffix == ".zip":
            with zipfile.ZipFile(out) as z:
                name = next(n for n in z.namelist() if n.upper().endswith("LOCAL.XLS"))
                (out.parent / "LOCAL.xls").write_bytes(z.read(name))
        time.sleep(1)


def _clean(s) -> str:
    return re.sub(r"\s+", " ", html.unescape(str(s))).strip()


def _int(s) -> int | None:
    d = re.sub(r"\D", "", str(s))
    return int(d) if d else None


def _side(choice: str) -> str | None:
    m = re.search(r"(?:\b|(?<=\d))(APPROVE|YES|REJECT|NO)\b\W*$", choice.upper())             # Woonsocket 2012 has "9REJECT"
    return None if not m else "yes" if m[1] in ("APPROVE", "YES") else "no"


def _town(slug: str) -> str:
    return re.sub(r"[_\- ]+", " ", slug).strip().title()


def _main(path):
    return BeautifulSoup(path.read_text(encoding="utf8", errors="replace"), "lxml").find("main")


def results_1998():
    for path in sorted((DIR / "results" / "1998").glob("*.html")):
        main = _main(path)
        town, q = _clean(main.find("h1").get_text(" ")).replace("Municipal Referenda - ", ""), None
        for x in main.find_all(["h2", "h3", "h4", "tr"]):
            if x.name != "tr":
                t = _clean(x.get_text(" "))
                if "GENERAL ELECTION" not in t:
                    town = t
                continue
            c = [_clean(y.get_text(" ")) for y in x.find_all(["td", "th"])]
            m = re.match(r"QUESTION (\d+)\s*-?\s*(.*)", c[0]) if c else None
            if m:
                if q:
                    yield q
                q = dict(year=1998, town=_town(town), n=int(m[1]), name=m[2], ref=f"1998/{path.name} question {m[1]}")
            elif c and q and _side(c[0]) and any(c[1:]):
                q[_side(c[0])] = _int(c[-1])
        if q:
            yield q


def results_2002():
    """Precinct rows, added up by town and question. East Greenwich's three-way question 8 has no yes or no and drops out."""
    d = pd.read_excel(DIR / "results" / "2002" / "LOCAL.xls", sheet_name="LOCAL QUEST", header=None)
    d = d[d[2].astype(str).str.upper().isin(["APPROVE", "REJECT", "YES", "NO"]) & ~d[3].astype(str).str.contains("total", case=False)]
    d = d.assign(side=d[2].map(_side), votes=pd.to_numeric(d[6], errors="coerce"))
    for (town, name), g in d.groupby([0, 1], sort=False):
        v = g.groupby("side")["votes"].sum()
        n = int(re.search(r"\d+", str(name))[0])
        yield dict(year=2002, town=_town(str(town)), n=n, name=None, yes=v.get("yes"), no=v.get("no"), ref=f"2002/LOCAL.xls {_clean(town)} question {n}")


def results_2004_2008(year: int):
    """One page per town. 2004 and 2006 name each question; 2008 gives only 'QUESTION 3 - CITY OF CRANSTON'."""
    for path in sorted((DIR / "results" / str(year)).glob("*.html")):
        contests = []                                                       # [heading, rows of cells]
        for x in _main(path).find_all(["h2", "h3", "h4", "tr"]):
            if x.name != "tr":
                contests.append([_clean(x.get_text(" ")), []])
                continue
            c = [_clean(y.get_text(" ")) for y in x.find_all(["td", "th"])]
            if len(c) == 1 and x.find("th"):
                contests.append([c[0], []])
            elif c and c[0] != "Candidate" and contests:
                contests[-1][1].append(c)
        town, seen = _town(path.stem), {}
        for head, rows in contests:
            m = re.search(r"\bQUESTION (\d+)", head, re.I)
            if not m or head.upper().startswith("STATE ") or (year == 2008 and int(m[1]) < 3):
                continue
            n = int(m[1])
            votes = {_side(r[0]): _int(r[1] if year == 2008 else r[-1].split(" - ")[0]) for r in rows if _side(r[0])}
            if n in seen and not {"yes", "no"} <= set(seen[n]):             # Burrillville 2004 question 30: a heading for each side
                seen[n].update({k: v for k, v in votes.items() if k not in seen[n]})
                continue
            n += n in seen                                                  # Little Compton 2006 prints question 12 as a second 11
            name = re.sub(rf"^.*?QUESTION \d+\s*(TOWN OF|CITY OF)?\s*({re.escape(town)})?[\s-]*", "", head, flags=re.I)
            seen[n] = dict(year=year, town=town, n=n, name=None if year == 2008 else name, ref=f"{year}/{path.name} question {n}", **votes)
        yield from seen.values()


def results_json(year: int):
    """The state's result files of 2010-2024. A question that is on one town's ballot only is local."""
    found, towns = [], {}
    for path in sorted((DIR / "results" / str(year)).glob("*.json")):
        if path.stem in ("statewide", "ga_senator", "ga_representative"):
            continue
        for c in json.loads(path.read_text(encoding="utf8"))["contests"]:
            votes = {_side(x["name"]): _int(x["votes"]) for x in c["candidates"] if _side(x["name"])}
            if not votes:
                continue
            name, contest, town = _clean(c["name"]), str(c["contest_number"]), _town(path.stem)
            m = re.match(r"(?:QUESTION\s*)?(\d{1,2})\b[.\s]*", name, re.I)
            n = NUMBER.get((year, town, contest)) or int(m[1])
            if any(q["town"] == town and q["n"] == n for q in found[-1:]):  # Hopkinton 2024 prints question 19 as a second 18
                n += 1
            name = None if year < 2016 else name[m.end():] if m else name
            found.append(dict(year=year, town=town, n=n, name=name, contest=contest, ref=f"{year}/{path.name} contest {contest}", **votes))
            towns.setdefault(contest, set()).add(town)
    yield from (q for q in found if len(towns[q["contest"]]) == 1)


def results_2026():
    for b in json.loads((DIR / "results" / "2026" / "general.json").read_text(encoding="utf8"))["ballotItems"]:
        m = re.match(r"([A-Z][A-Za-z ]+): (\d+)\. (.*)", _clean(b["name"][0]["text"]))
        if b.get("contestType") == "BallotMeasure" and m:                   # statewide questions have no town in front
            votes = {_side(o["name"][0]["text"]): o["voteCount"] for o in b["summaryResults"]["ballotOptions"]}
            yield dict(year=2026, town=m[1], n=int(m[2]), name=m[3], ref=f"2026/general.json {m[1]} question {m[2]}", **votes)


def questions() -> pd.DataFrame:
    """Every local question at a general election: year, town, number, name, yes, no, ref."""
    rows = [*results_1998(), *results_2002(), *(q for y in (2004, 2006, 2008) for q in results_2004_2008(y)),
            *(q for y in range(2010, 2025, 2) for q in results_json(y)), *results_2026()]
    return pd.DataFrame(rows)[["year", "town", "n", "name", "yes", "no", "ref"]]


def _wording() -> dict[tuple[int, str, int], str]:
    """Full wording: sample ballots 2020-2026, and for Westerly 1998-2018 the town's record (same order as on the ballot)."""
    w = pd.read_csv(HERE / "ri_local_wording.csv")
    out = {}
    for y, t, n, s in w.itertuples(index=False):
        s = re.sub(r"^\d+\. *", "", s)
        s = re.sub(rf"(?<=[?.)\"”’'])\s*{t}$", "", s)                                        # the next town's page heading
        s = re.sub(r"\?\s+(Questions \d.*|AMENDMENTS? TO THE [A-Z ]+CHARTER.*|[A-Z ]+ HOME RULE CHARTER.*)$", "?", s)  # the next group's heading
        out[y, t, n] = s
    first = {1998: 4, 2002: 6, 2004: 15, 2006: 10, 2008: 3, 2010: 5, 2012: 8, 2014: 8, 2016: 8, 2018: 4}
    town = pd.read_csv(HERE / "ri_local_westerly.csv")
    for y, start in first.items():
        for i, s in enumerate(town.loc[town["date"] == DATES[y], "text"]):              # drop page headings before the question's number
            out[y, "Westerly", start + i] = re.sub(rf"^.{{0,130}}?\b({start + i}|{i + 1})\. *(?=[A-Z“(])", "", s)
    return out


def _mechanism(text: str) -> str:
    """For questions whose wording or name is known. Whatever is not a loan, cannabis or in the labels changes how the town is run."""
    if re.search(r"cannabis|marijuana", text, re.I):
        return "cannabis"
    loan = re.search(r"\bbonds?\b|\bnotes\b|\bborrow\b|bond referend", text, re.I)
    big = re.search(r"\$ ?(\d{3},\d{3}|\d{1,3}(,\d{3}){2,})", text)
    if (loan or big) and not re.search(r"\bcharter\b|\bAmends\b|\bamended\b|\bamendment\b", text.split("Shall an Ordinance")[0], re.I):
        return "bond"
    return "governance"


def _amount(text: str) -> float | None:
    """The bond amount, only where the text names exactly one."""
    found = {int(m.replace(",", "")) for m in re.findall(r"\$ ?(\d{1,3}(?:,-?\d{3})+)(?!\d)", text.replace(",-", ","))}
    return float(found.pop()) if len(found) == 1 else None


def _purpose(mechanism: str, text: str) -> str:
    if mechanism in ("governance", "cannabis", "land_use"):
        return "other"
    if re.search(r"wastewater", text, re.I):
        return "water_sewer"
    p = purpose_from_text(text.split("Shall ")[0], purpose_from_text(text))         # the heading first, then the whole question
    if p != "unknown":
        return p
    if re.search(r"animal|housing|energy|turbine|aquatic", text, re.I):
        return "other"
    return "general" if re.search(r"public (works|building)|(city|town) (hall|building)|capital improvement|infrastructure|municipal", text, re.I) else "unknown"


def _labels() -> dict:
    out = {}
    for r in pd.read_csv(HERE / "ri_local_labels.csv").itertuples(index=False):
        for n in str(r.questions).split():
            out[r.year, r.town, n] = r
    return out


def _regional(q: pd.DataFrame) -> tuple[list[dict], set]:
    """One row for each regional measure, and the town questions it replaces."""
    counts, rows, used = q.set_index(["year", "town", "n"])[["yes", "no", "ref"]], [], set()
    for year, rule, title, mechanism, purpose, amount, gov, towns in JOINT:
        parts = counts.loc[[(year, t, n) for t, n in towns.items()]]
        used |= set(parts.index)
        if rule == "total":
            yes, no = parts["yes"].sum(), parts["no"].sum()
            title += f" (the votes of {' and '.join(towns)} are added up)"
        else:
            low = (parts["yes"] / (parts["yes"] + parts["no"])).idxmin()
            yes, no = parts.loc[low, ["yes", "no"]]
            title += f" (every town must approve; these are the votes of {low[1]}, the lowest)"
        school = gov in DISTRICT_COUNTY
        rows.append(dict(date=DATES[year], gov_name=gov, gov_type="school_district" if school else "municipality",
                         county=DISTRICT_COUNTY[gov] if school else COUNTY[gov], title=title, mechanism=mechanism, purpose=purpose, amount=amount,
                         yes=yes, no=no, source_ref="; ".join(parts["ref"])))
    return rows, used


def load() -> pd.DataFrame:
    q, wording, labels = questions(), _wording(), _labels()
    rows, used = _regional(q)
    for r in q.itertuples(index=False):
        key = (r.year, r.town, r.n)
        if key in used or key in EXCLUDE:
            continue
        label = labels.get((r.year, r.town, str(r.n))) or labels.get((r.year, r.town, "all"))
        text = wording.get(key) or (r.name if isinstance(r.name, str) else None)
        if label is not None and isinstance(label.title, str):
            text = label.title if "One of" not in label.title else f"Question {r.n}: {label.title[0].lower()}{label.title[1:]}"
        if label is not None:
            mechanism, purpose, amount = label.mechanism, label.purpose, label.amount
        elif text is None:
            text, mechanism, purpose, amount = f"Question {r.n} (subject not stated in the results file)", "other", "unknown", None
        else:
            mechanism = _mechanism(text)
            purpose, amount = _purpose(mechanism, text), _amount(text) if mechanism == "bond" else None
        rows.append(dict(date=DATES[r.year], gov_name=r.town, gov_type="municipality", county=COUNTY[r.town], title=text, mechanism=mechanism,
                         purpose=purpose, amount=amount, yes=r.yes, no=r.no, source_ref=r.ref))
    town = pd.read_csv(HERE / "ri_local_westerly.csv").drop_duplicates(["date", "yes", "no"]).set_index(["date", "yes", "no"])["text"]
    for r in pd.read_csv(HERE / "ri_local_special.csv").itertuples(index=False):
        title = r.title if isinstance(r.title, str) else town[r.date, r.yes, r.no]
        purpose = r.purpose if isinstance(r.purpose, str) else _purpose(r.mechanism, title)
        rows.append(dict(date=r.date, gov_name=r.town, gov_type="municipality", county=COUNTY[r.town], title=title, mechanism=r.mechanism,
                         purpose=purpose, amount=r.amount, yes=r.yes, no=r.no, source_ref=f"special election question {r.question}: {r.ref}"))
    d = pd.DataFrame(rows)
    for c in ("yes", "no", "amount"):
        d[c] = pd.to_numeric(d[c], errors="coerce").astype("float64")
    bond = d["mechanism"].eq("bond")
    counted = d["yes"].notna() & d["no"].notna()
    d["threshold"] = 50.0
    d["passed"] = computed_result(d["yes"].fillna(0), d["no"].fillna(0), d["threshold"]).astype("boolean").where(counted)
    return d.assign(source="ri_local", state="RI", passed_basis="computed", new_or_renewal=bond.map({True: "new", False: "unknown"}),
                    amount_kind=(bond & d["amount"].notna()).map({True: "principal", False: pd.NA}))


if __name__ == "__main__":
    save("ri_local", load(), public=True)
