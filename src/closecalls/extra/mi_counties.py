"""Michigan: local ballot questions as counted by the counties, 1993 to 2026.

Where the data come from. Michigan has no statewide file of local questions; each county keeps its own. 30 counties are read here, in six forms:
  Clarity sites      Oakland (2008-2026), Ottawa, Grand Traverse, Roscommon, Eaton, Cass, and Macomb since 2024: results.enr.clarityelections.com/MI/<county>
  Enhanced Voting    Kent and 19 smaller counties (2018-2026): app.enhancedvoting.com/results/public/<county>-county-mi
  their reports      the same 20 sites hold only a PDF or CSV report for elections before November 2020
  Kent, Macomb       databases of all past elections: electionstats.kentcountymi.gov (2002-2018), pastelections.macombgov.org (1998-2026)
  Washtenaw          a database with the full ballot words: electionarchive.washtenaw.org (2004-2025)
  own archives       reports of many kinds on the pages of Clinton (2004-2026), Jackson (1993-2026), Lenawee (2008-2026), Muskegon (2002-2026) and Saginaw
                     (1996-2018); mi_archive.py reads them. Those of Jackson before 2017, of Clinton before 2014 and a few others are scans or tables of
                     their own kind and were typed by hand (mi_counties_typed.csv)
mi_counties_files.csv lists the elections of the first two forms and the reports of the last one, mi_fetch.py holds the other addresses. Lenawee's page also
has the neighbours' own statements on Lenawee's school districts (Hillsdale, Monroe, Washtenaw).

Whose vote it is. mi_names.py reads the government from the label, the field that names the district, or the ballot's words. mi_counties_places.csv names it
where the label does not; the evidence stands beside each name, most often the list of precincts that voted.

Is it the whole vote? A county counts only its own voters. The parts of a government that lies in several of these counties are added, and save_extra() refuses
what still lacks more than 0.5 percent of the residents. Often the county that runs a school district's election reports the neighbours' precincts too:
mi_counties_whole.csv names those reports, found by looking at their precincts or, where these are not printed, at the number of registered voters; the
neighbours' own reports of the same question are then left out, so that nothing is counted twice. Before 2005 a school district held its own elections, so
what a county printed of them is the whole vote. Special districts are kept only if mi_counties_districts.csv says that all their counties are here.

Law. Every question here passes with more yes than no votes; a tie fails.
  taxes              "approved by a majority of the electors ... voting on the question", Mich. Const. art. IX, sec. 6
                     https://www.legislature.mi.gov/Laws/MCL?objectName=mcl-Article-IX-6, and sec. 31 for new or higher taxes (mcl-Article-IX-31)
  school bonds       MCL 380.1351a, school sinking funds 380.1212, municipal bonds 141.2517
  charters           MCL 117.21 (cities), district libraries 397.185, community colleges 389.144, fire authorities 124.612, bus authorities 124.468
A city or village needs three fifths to grant a franchise that it cannot end at will (art. VII, sec. 25); one such question was found (Adrian, 2025).
Some kinds of question need more than one majority and are left out: the end of a village, which the village and the rest of the township decide apart (MCL
74.23h), recreation authorities, whose member towns each decide (MCL 123.1141), and two school districts that join.

Kind, purpose, new or renewal. The label decides, then the ballot's words (Washtenaw, Macomb, Kent and a few of Kalamazoo's questions have them). Most sites
hold only a short label. mi_counties_labels.csv gives the kind for questions whose label says nothing or too little, with the evidence: the official proposal
lists of Oakland (2023-2026) and Jackson (2007-2025), Macomb's and Kent's own text of a question, the state's list of school bonds, a neighbour county's label
for the same question, an earlier vote on the same tax whose years had run out, local news. "Shall the limitation be increased by 1 mill" is the legal phrase
for every millage, an old one too; without other words such a tax is "unknown", neither new nor a renewal. A vote that only restores what the constitution's
limit has cut off a tax (Headlee) is levy_limit_override and new; a tax that is renewed and restored in one question is a renewal.

Choices. Kent's database lacks the absentee votes of many elections since 2019, so from November 2018 its results site counts. Before that, the totals of
the same database leave out precincts in 14 questions; here its precincts are added up. Macomb's database lacks whole precincts or their absentee votes in
six questions of 2008 to 2016 (found by reading the county's printed reports of 1998 to 2024 against it), and it ends before the election of November 2026,
which comes from its results site. mi_counties_counts.csv holds twelve questions for which another page of the county has the fuller count. Days are set to
the legal election day where a site is a day or a few days off.

Limits. The counts of many Enhanced Voting pages and of nine archived reports are headed unofficial; source_ref says so. Some other reports of Saginaw,
Clinton and Lenawee were printed the day after the election; the canvass can have changed a few votes since. Macomb's database has no election of 2005 and 2007 and hides
numbers below about ten, which can leave a small question a few votes short. School questions that a label calls only "Proposal" and for which nothing else
was found are "other".
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
import re
import subprocess
import zipfile
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import pdfplumber
from bs4 import BeautifulSoup

from ..geo import RAW, load_govs, match_one, norm
from ..schema import computed_result
from . import mi_archive
from .common import save_extra
from .mi_names import Place, amount, asks_less, at_the_edge, bare, mechanism, place, purpose, renewal

DIR = RAW / "extra" / "mi_counties"
CLARITY = DIR / "clarity"
HERE = Path(__file__).parent
COLUMNS = ["county", "date", "label", "words", "hint", "yes", "no", "ref"]
YES, NO = {"yes", "for the ordinance"}, {"no", "against the ordinance"}      # Royal Oak's ordinances are the only questions with other words than yes and no
_ = re.IGNORECASE


def table(name: str) -> pd.DataFrame:
    return pd.read_csv(HERE / f"mi_counties_{name}.csv", dtype=str, keep_default_na=False)


def number(text) -> float:
    s = re.sub(r"[^\d.]", "", str(text))
    return float(s) if s else np.nan


def election_day(day: str) -> str:
    """The Tuesday of the election. Some sites carry the day before, or a day of the week after. Since 2005 every election falls on a Tuesday, those of
    May, August and November on the first one after the first Monday (MCL 168.641)."""
    d = dt.date.fromisoformat(day)
    if d.year < 2005:
        return day
    if d.month in (5, 8, 11):
        first = d.replace(day=1)
        return str(first + dt.timedelta((0 - first.weekday()) % 7 + 1))
    return str(d + dt.timedelta(1 - d.weekday()))


# ------------------------------------------------------------------ readers: each gives COLUMNS, one line per question and county
def clarity() -> list[tuple]:
    """Clarity election sites: summary.csv, one line per answer. Two questions can carry the same label; then yes and no alternate."""
    out = []
    for f in table("files").query("reader == 'clarity'").itertuples():
        stem = f"{f.county.replace(' ', '_')}_{f.address}"
        z = zipfile.ZipFile(CLARITY / f"{stem}.zip")
        raw = z.read(z.namelist()[0])
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp1252")
        lines = [{k.strip().lower(): v for k, v in r.items() if k} for r in csv.DictReader(io.StringIO(text))]
        n, open_ = 0, {}
        for r in lines:
            label = re.sub(r"\s*\(vote for\s*\d+\)|\(\s*\d+\s*\)$|\*+$", "", re.sub(r"\s+", " ", r["contest name"]).strip(), flags=_).strip()
            answer = r["choice name"].strip().lower()
            if answer in YES | NO:
                votes = open_.setdefault(label, {})
                votes[answer in YES] = number(r["total votes"])
                if len(votes) == 2:                                      # either answer can stand first
                    n += 1
                    out.append((f.county, f.date, label, "", "", votes[True], votes[False], f"clarity {stem} question {n}"))
                    del open_[label]
    return out


def english(x) -> str:
    return re.sub(r"\s+", " ", next((t["text"] or "" for t in x or [] if t["languageId"] == "en"), "")).strip()


def county_of(f: Path) -> str:
    return f.parent.name.removesuffix("-county-mi").replace("-", " ").title()


def enhanced() -> list[tuple]:
    """Enhanced Voting sites: one JSON file per county and election."""
    out = []
    for f in sorted((DIR / "enhanced").glob("*-county-mi/*.json")):
        j = json.loads(f.read_text())
        note = "" if j["election"]["isOfficialResults"] else " (headed unofficial)"
        for q in j["ballotItems"]:
            votes = {english(o["name"]).lower(): o["voteCount"] for o in (q.get("summaryResults") or {}).get("ballotOptions") or []}
            if {"yes", "no"} <= set(votes):
                words = clean_words(english(q["referendum"]))
                words = words if re.search(r"\b(shall|may the)\b", words, _) else ""     # some fields hold only a link or a warning
                out.append((county_of(f), election_day(f.name[:10]), english(q["name"]), words, "", votes["yes"], votes["no"], f"enhanced {f.parent.name}/{f.stem} {q['id'][-17:]}{note}"))
    return out


# ---- the same sites before November 2020: only a report to download, with one table of precincts per question
def report_csv(f: Path) -> list[tuple]:
    """(label, yes, no, total of the precincts equals the printed total?)"""
    out, before, head, add = [], [], None, None
    for r in csv.reader(io.StringIO(f.read_text(encoding="utf-8-sig"))):
        cells = [x.strip() for x in r]
        if cells[0] == "Precinct":
            head, add = cells[1:], dict.fromkeys(cells[1:], 0.0)
        elif head and cells[0] == "Total":
            total = dict(zip(head, map(number, cells[1:])))
            if {"Yes", "No"} <= set(head):
                out.append((" ".join(before), total["Yes"], total["No"], add == total))
            head = None
        elif head:
            add = {k: add[k] + (number(v) if v else 0) for k, v in zip(head, cells[1:])}
        elif not any(cells):
            before = []
        else:
            before.append(cells[0])
    return out


def lines_of(page) -> list[list[dict]]:
    """The letters of a page, line by line. These files store real spaces; the gaps between the letters mislead."""
    lines: dict[int, list[dict]] = {}
    for c in page.chars:
        lines.setdefault(round(c["top"] / 3), []).append(c)
    return [lines[y] for y in sorted(lines)]


def report_pdf(f: Path) -> list[tuple]:
    text = subprocess.run(["pdftotext", "-layout", str(f), "-"], capture_output=True, text=True).stdout.split("\f")
    asked = [i for i, p in enumerate(text) if re.search(r"Ye ?s\s+No\b|\bNo\s+Ye ?s", p)]
    out, label, before, add, left = [], "", [], None, None             # left: where the two columns begin; a table can run on to the next page
    with pdfplumber.open(f) as pdf:
        for i in range(max(asked[0] - 1, 0), min(asked[-1] + 2, len(pdf.pages))) if asked else ():
            for line in lines_of(pdf.pages[i]):
                s = "".join(c["text"] for c in line)
                plain_line = re.sub(r"\s+", " ", s).strip()
                if re.match(rf"Contests overview|Turnout|\d+/\d+$|{county_of(f)} County$", plain_line):
                    continue                                             # top and foot of a page
                if re.match(r"Precinct\s*(Yes|No)", plain_line):
                    left = {m[0]: line[m.start()]["x0"] - 3 for m in re.finditer("Yes|No", s)}
                    if before:
                        label, before, add = " ".join(before), [], {"Yes": 0.0, "No": 0.0}
                elif left:
                    cell = {"Yes": "", "No": "", "": ""}
                    for c in line:
                        cell[max((k for k in left if c["x0"] >= left[k]), key=left.get, default="")] += c["text"]
                    if cell[""].strip().startswith("Total"):
                        out.append((label, number(cell["Yes"]), number(cell["No"]), add == {k: number(cell[k]) for k in add}))
                        left = None
                    elif cell["Yes"].strip() and cell["No"].strip():
                        add = {k: add[k] + number(cell[k]) for k in add}
                elif re.match(r"Total|\d+[A-Z]|Precinct", plain_line):
                    before = []
                elif not re.search(r"Results per|reported:|Voters:|Cast:|Last Updated", plain_line):
                    before.append(plain_line)
            pdf.pages[i].close()
    return out


def canvass_pdf(f: Path) -> list[tuple]:
    """Kent's canvass of November 2018: no precincts, and for some school districts the votes of the neighbouring counties are in it."""
    text = subprocess.run(["pdftotext", "-layout", str(f), "-"], capture_output=True, text=True).stdout
    out = []
    for block in re.split(r"\n\s*Total +[\d,]+ +100\.00%[^\n]*", text):
        m = re.search(r"\n +Yes +([\d,]+) [^\n]*\n +No +([\d,]+) ", block, _)
        if m:
            top = re.sub(r"Contest Overview Data +\d+/\s", "", block[: m.start()])
            head = [x.strip() for x in top.splitlines() if x.strip()]
            stop = next(i for i, x in enumerate(head) if re.search(r"Precincts|reported:", x))
            out.append((" ".join(head[:stop]), number(m[1]), number(m[2]), "Including Out of County" in block))
    return out


def reports() -> list[tuple]:
    out = []
    for f in sorted([*(DIR / "enhanced").glob("*-county-mi/*.csv"), *(DIR / "enhanced").glob("*-county-mi/*.pdf")]):
        read = canvass_pdf if f.name.startswith("2018-11-06") else report_csv if f.suffix == ".csv" else report_pdf
        for n, (label, yes, no, good) in enumerate(read(f), 1):
            whole = " (other counties included)" if read is canvass_pdf and good else ""
            out.append((county_of(f), election_day(f.name[:10]), label.replace("\ufb01", "fi").replace("\ufb03", "ffi"), "", "", yes, no, f"report {f.parent.name}/{f.name} question {n}{whole}"))
    typed = [(r.county, r.date, r.label, "", "", float(r.yes), float(r.no), f"typed {r.page}: {r.label}") for r in table("typed").itertuples()]
    return out + typed


def archive() -> list[tuple]:
    """The reports that five counties keep on their own pages (mi_archive.py)."""
    out = []
    for f in table("files").query("reader == 'archive'").itertuples():
        note = " (headed unofficial)" if mi_archive.unofficial(DIR / f.file) else ""
        for n, (label, yes, no, _good, town) in enumerate(mi_archive.questions(DIR / f.file), 1):
            ref = f"archive {f.file.removeprefix('reports/')} question {n}{note}"
            out.append((f.county, f.date, label or "A question that the report does not name", "", f"voted|{town}" if town else "", float(yes), float(no), ref))
    return out


FOREIGN_WORDS = {"macomb contest 1165", "macomb contest 10265"}        # the database shows another question's words beside these two


def added_up(d: pd.DataFrame) -> pd.DataFrame:
    """Votes by question and answer, all ways of voting together."""
    return d.assign(votes=pd.to_numeric(d["votes"], errors="coerce")).pivot_table(index="contest_id", columns="candidate_name", values="votes", aggfunc="sum")[["Yes", "No"]]


def elstats(county: str) -> list[tuple]:
    """The databases of Kent and Macomb: the votes in one file, the ballot's words in another. Kent's totals leave out precincts in 14 questions
    (all of Kentwood's among them), so its precincts are added up. Macomb hides the small numbers of its precincts, so there the totals count."""
    folder = DIR / county.lower()
    d = pd.read_csv(folder / "questions_grand_total.csv", dtype=str, keep_default_na=False)
    v = added_up(d)
    precincts = [pd.read_csv(f, dtype=str, keep_default_na=False) for f in sorted(folder.glob("precincts_*.csv"))]
    if precincts:
        v = added_up(pd.concat(precincts)).combine_first(v)
    words = {}
    for f in sorted((DIR / county.lower()).glob("words_*.json")):
        for r in json.loads(f.read_text())["data"]["search"]["results"]:
            words[r["id"]] = (r.get("ballotQuestion") or {}).get("questionDetails") or ""
    out = []
    for r in d.drop_duplicates("contest_id").itertuples():
        hint = f"{r.question_type}|{r.district_type}|{r.district_name}"
        ref = f"{county.lower()} contest {r.contest_id}"
        text = clean_words(words.get(r.contest_id, "")) if ref not in FOREIGN_WORDS else ""
        out.append((county, election_day(r.election_date[:10]), re.sub(r"\s+", " ", r.question_text).strip() or heading(text), text, hint, v["Yes"].get(r.contest_id), v["No"].get(r.contest_id), ref))
    return out


def clean_words(html: str) -> str:
    return re.sub(r"\s+", " ", BeautifulSoup(html, "lxml").get_text(" ")).strip() if html else ""


def heading(words: str) -> str:
    """What stands before the question itself; the label where a database left that field empty."""
    head = re.split(r"\b(Shall|This proposal|May the|Do you|Proposal to|The purpose|For the purpose)\b", words, maxsplit=1, flags=_)[0].strip(" -:")
    return head[:160]


def washtenaw() -> list[tuple]:
    """The county's election database: the list holds the votes, each question's own page the full words."""
    page = BeautifulSoup((DIR / "washtenaw" / "ballot_questions.html").read_bytes().decode("utf8", "replace"), "lxml")
    out = []
    for r in page.select("tr.election_item"):
        i = re.search(r"contest-id-(\d+)", r["id"])[1]
        kind = r.select_one("td.bq_types").get_text(" ", strip=True)
        if re.search(r"state|constitutional", kind, _):
            continue
        votes = {t.select_one("th").get_text(strip=True): number(t.select_one("td").get_text(strip=True)) for t in r.select("table.candidates tbody tr") if t.select_one("th") and t.select_one("td")}
        q = r.select_one("th.display_question")
        for x in q.select("a.read_more"):
            x.extract()
        for br in q.find_all("br"):
            br.replace_with(" // ")
        text = re.sub(r"\s+", " ", q.get_text(" ", strip=True))
        label, _x, start = text.partition(" // ")
        full = DIR / "washtenaw" / "q" / f"{i}.html"
        words = summary(full) if full.exists() else start.strip("/ ")
        day = r.select_one("td.year")["data-sort"]
        hint = f"{kind}|{r.select_one('td.bq_location').get_text(' ', strip=True)}"
        out.append(("Washtenaw", election_day(f"{day[:4]}-{day[4:6]}-{day[6:]}"), label, words, hint, votes.get("Yes"), votes.get("No"), f"washtenaw question {i}"))
    return out


def summary(f: Path) -> str:
    """The ballot's words on a question's own page."""
    page = BeautifulSoup(f.read_bytes().decode("utf8", "replace"), "lxml")
    body = page.select_one("div.ballot_question_details div.body")
    if body is None:
        return ""
    for x in body.select("span.summary_label"):
        x.extract()
    return re.sub(r"\s+", " ", body.get_text(" ")).strip()


# ------------------------------------------------------------------ who asked
NOT_LOCAL = re.compile(r"(?<!concerning )\brecall|\badvisory (ballot|vote|question|proposal|referendum)|\(advisory|straw (vote|poll)|non-?binding|^state (of michigan )?(ballot )?(prop|\d)|^(state )?(ballot )?proposal (0\d|1\d|2\d|20\d\d)-\d$|"
                       r"proposal \d\d-\d -? ?state|\bst\. prop\. |state of michigan$|^constitutional amendment$", _)
# A village ends only if the village and the rest of the township agree, each counted alone (MCL 74.23h). The reports give one sum, so these stay out.
TWO_COUNTS = re.compile(r"disincorporat(?!.*charter township)|\bunincorporation\b|vacate the incorporation|shall (the )?incorporation of the village", _)


def by_label(label: str, county: str) -> Place | None:
    """Labels are written "What - Who" (Oakland) or "Who - What" (Ottawa), or without a dash."""
    parts = [x for x in re.split(r" -+ ?| ?-+ |: ", label) if x.strip()]
    if len(parts) < 2:
        return place(label, county)
    return (place(parts[-1], county) or place(parts[0], county) or place(label, county) or bare(parts[-1], county) or bare(parts[0], county))


def by_hint(hint: str, county: str) -> Place | None:
    """The field that names the district in the databases of Kent, Macomb and Washtenaw."""
    parts = hint.split("|")
    if len(parts) == 2:
        return place(parts[1], county)
    if len(parts) != 3:
        return None
    question, kind, name = parts
    if kind == "School District" and "Intermediate" not in question + name:
        return place(f"{name} Schools", county)
    if kind in ("City", "City Council District"):
        return bare(name, county, ("city",)) or place(f"City of {name}", county)
    if kind in ("Township", "Village"):
        return bare(name, county, (kind.lower(),)) or place(f"{kind} of {name}", county)
    if kind == "County" and name.upper() == county.upper():
        return Place(county, "county", "", county)
    if kind == "Library District":                                   # Macomb files city and township libraries here too
        return bare(name, county) or place(f"{name} District Library", county)
    return place(name, county)


def who(r) -> Place | None:
    label, hint, words = by_label(r.label, r.county), by_hint(r.hint, r.county), place(r.words[:350], r.county) if r.words else None
    if hint and hint.kind == "library" and re.search("library", r.label, _):
        return hint
    if label and hint and words and label.gov_type == "municipality" and hint.gov_type == words.gov_type == "school_district":
        return hint                                                  # "Kent City Operating Millage" of the Kent City schools
    if label:
        return label
    if hint and words and (words.kind == "library" and re.search("library", r.label, _) and hint.kind != "library" or
                           hint.gov_type == "school_district" != words.gov_type and (re.match("(Township|City|Village) Proposal", r.hint) or not re.search("school", r.words[:350], _))):
        return words                                                 # the field names a neighbour
    whole = Place(r.county, "county", "", r.county) if re.match(r"County\b", r.label) else None
    return hint or words or whole or at_the_edge(r.label, r.county)


def everything() -> pd.DataFrame:
    return pd.DataFrame([*clarity(), *enhanced(), *reports(), *archive(), *elstats("Kent"), *elstats("Macomb"), *washtenaw()], columns=COLUMNS)


def contests() -> pd.DataFrame:
    d = everything()
    d = d[~d["label"].str.contains(NOT_LOCAL) & ~d["hint"].str.contains(r"Recall|State Proposal") & ~d["words"].str.startswith("RECALL") & ~(d["label"] + d["words"]).str.contains(TWO_COUNTS)]
    known = {(r.county, r.date, r.label): Place(r.gov_name, r.gov_type, r.district_kind, r.home or r.county) for r in table("places").itertuples()}
    d["place"] = [known.get((r.county, r.date, r.label)) or known.get((r.county, r.date, r.ref)) or who(r) for r in d.itertuples()]
    return d[[p is None or p.name != "" for p in d["place"]]].reset_index(drop=True)


# ------------------------------------------------------------------ one question, one row
@lru_cache(maxsize=1)
def codes() -> dict[str, str]:
    """{county: its five-digit code}"""
    g = load_govs()
    g = g[g["state"].eq("MI") & g["kind"].eq("county")]
    return dict(zip(g["county"].map(norm), g["county_fips"]))


def covered(counties) -> str:
    return "|".join(sorted({codes()[norm(c)] for c in counties}))


def chosen(d: pd.DataFrame) -> pd.DataFrame:
    """Kent and Macomb publish some elections twice. Kent's search page lacks the absentee votes of many elections since 2019, so from November 2018
    its results site counts. Macomb's search page has the ballot's words and counts; its results site adds the questions that the search page
    lacks, those without any question of that day within 30 votes."""
    reader = d["ref"].str.split(" ").str[0]
    page, site = (d["county"].eq("Macomb") & reader.eq(x) for x in ("macomb", "clarity"))

    def twice(r) -> bool:
        day = d[page & d["date"].eq(r.date)]
        return bool(((day["yes"] - r.yes).abs() + (day["no"] - r.no).abs()).le(30).any())

    out = d["county"].eq("Kent") & reader.eq("kent") & d["date"].ge("2018-11-06")
    out |= np.array([s and twice(r) for s, r in zip(site, d.itertuples())])
    d = d[~out & d["yes"].notna() & d["no"].notna()].copy()
    for r in table("counts").itertuples():
        d.loc[d["ref"].eq(r.ref), ["yes", "no"]] = float(r.yes), float(r.no)
    return d.drop_duplicates(["county", "date", "label", "yes", "no"])


def listed(d: pd.DataFrame) -> pd.DataFrame:
    """Special districts: only those known to lie wholly in counties of this list, each under one name."""
    book = [(re.compile(r.read), r.name_, r.counties.split("|")) for r in table("districts").rename(columns={"name": "name_"}).itertuples()]
    places, needs = [], []
    for r in d.itertuples():
        found = next(((name, homes) for rx, name, homes in book if rx.fullmatch(r.place.name) and r.county in homes), None) if r.place.gov_type == "special_district" else None
        places.append(r.place._replace(name=found[0], county=found[1][0]) if found else r.place)
        needs.append(covered(found[1]) if found else "")
    d = d.assign(place=places, needs=needs)
    return d[d["needs"].ne("") | d["place"].map(lambda p: p.gov_type != "special_district")]


def key(r) -> str:
    """One text per government, the same in every county's report."""
    p = r.place
    if p.gov_type == "special_district":
        return f"{p.kind} {norm(p.name)}"
    found = match_one("MI", p.gov_type, p.name, p.county or None, int(r.date[:4]))[0]
    return found or f"{p.gov_type} {norm(p.name)}"


def together(d: pd.DataFrame) -> pd.DataFrame:
    """Add the parts of a question that several counties counted. The parts are the same question if each county had as many questions of that
    kind from that government on that day; then they stand in the same order on every ballot. The county that runs the election of a school
    district often counts the neighbours' precincts too (mi_counties_whole.csv); then the neighbours' own reports of the question are left out."""
    far = {r.ref: r.counties.split("|") for r in table("whole").itertuples()}
    d = d.assign(turn=d.groupby(["county", "date", "gov", "mechanism"]).cumcount())
    many = d.groupby(["date", "gov", "mechanism", "county"]).size().groupby(level=[0, 1, 2]).nunique()
    uneven = set(many[many > 1].index)
    d["turn"] = [f"{r.turn} {r.county}" if (r.date, r.gov, r.mechanism) in uneven else str(r.turn) for r in d.itertuples()]
    held = {(r.date, r.gov, r.mechanism, r.turn, c) for r in d.itertuples() for c in far.get(r.ref, ())}
    d = d[[(r.date, r.gov, r.mechanism, r.turn, r.county) not in held for r in d.itertuples()]]
    d = d.assign(size=d["yes"] + d["no"], counties=[[r.county, *far.get(r.ref, ())] for r in d.itertuples()]).sort_values("size", ascending=False, kind="stable")
    g = d.groupby(["date", "gov", "mechanism", "turn"], sort=False)
    out = g.first()
    out["words"] = g["words"].agg(lambda s: max(s, key=len))
    out[["yes", "no"]] = g[["yes", "no"]].sum()
    out["covers"] = g["counties"].agg(lambda s: covered(c for x in s for c in x))
    out["ref"] = g["ref"].agg(" + ".join)
    return out.reset_index()


def threshold(label: str, p: Place) -> float:
    """A city or village grants a franchise with three fifths of the votes, all else needs a simple majority."""
    return 60.0 if p.gov_type == "municipality" and re.search("franchise", label, _) else 50.0


def load() -> pd.DataFrame:
    d = chosen(contests())
    d = listed(d[d["place"].notna()])
    d["gov"] = [key(r) for r in d.itertuples()]
    by_hand = {r.ref: r for r in table("labels").itertuples()}
    d["mechanism"] = [by_hand[r.ref].mechanism if r.ref in by_hand else mechanism(r.label, r.words, r.place) for r in d.itertuples()]
    d = together(d)
    d = d[(d["needs"] == "") | (d["needs"] == d["covers"])]
    hand = [next((by_hand[x] for x in ref.split(" + ") if x in by_hand), None) for ref in d["ref"]]
    d["title"] = [r.label if not r.words else r.words if r.words.lower().startswith(r.label.lower()) else f"{r.label}. {r.words}" for r in d.itertuples()]
    size = [amount(r.label, r.words, r.mechanism) for r in d.itertuples()]
    out = pd.DataFrame({
        "source": "mi_counties", "source_ref": d["ref"], "state": "MI", "date": d["date"], "gov_name": [p.name for p in d["place"]], "gov_type": [p.gov_type for p in d["place"]],
        "district_kind": [p.kind or None for p in d["place"]], "county": [p.county or None for p in d["place"]], "title": d["title"],
        "mechanism": ["other" if asks_less(r.label, r.words) else r.mechanism for r in d.itertuples()],
        "purpose": [h.purpose if h else purpose(r.label, r.words, r.place, r.mechanism) for h, r in zip(hand, d.itertuples())],
        "new_or_renewal": [h.new_or_renewal if h else renewal(r.label, r.words, r.mechanism) for h, r in zip(hand, d.itertuples())],
        "amount": [a for a, _k in size], "amount_kind": [k for _a, k in size], "yes": d["yes"], "no": d["no"],
        "threshold": [threshold(r.label, r.place) for r in d.itertuples()], "passed_basis": "computed", "covers": d["covers"]})
    out["passed"] = computed_result(out["yes"], out["no"], out["threshold"])
    return out


def fetch() -> None:
    from . import mi_fetch
    mi_fetch.clarity()
    mi_fetch.enhanced()
    mi_fetch.elstats("kent")
    mi_fetch.elstats("macomb")
    mi_fetch.washtenaw()
    mi_fetch.archive()
    mi_fetch.precincts()


if __name__ == "__main__":
    import sys
    fetch() if sys.argv[1:] == ["fetch"] else save_extra("mi_counties", load(), public=True)
