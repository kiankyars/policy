"""Idaho: local ballot questions, May 2014 to November 2026.

Votes. Two sites of the Secretary of State, both with official counts. Only Shoshone County's of November 2026 were still headed unofficial on 25 December
2026; source_ref says so.
  canvass  https://canvass.sos.idaho.gov, the archive: May and November of the even years 2014 to 2024. One list of all questions, and one page a
           question with the votes by county or, where only one county put the question, by precinct. Some questions of districts in several counties
           stand there once per county; id_questions_votes.csv joins those parts with "|".
  results  https://results.voteidaho.gov: November 2025, May 2026 and November 2026. One file per county and one for questions of several counties.
id_questions_votes.csv lists every local question of both sites: whose vote it is, its kind, the share it needed, and why a vote is left out.

Threshold. By law (https://legislature.idaho.gov/statutesrules/idstat/):
  supplemental school levy                               more than half (33-802)
  school plant levy                                      55%, 60% or two thirds, depending on how much of the property value it takes together with the
                                                         district's debt (33-804). Taken from the question, else from news reports; left out where unknown
  bonds paid from taxes                                  two thirds (Constitution VIII 3; 33-1103; 50-1026)
  bonds paid from the income of water, sewer or
  electric systems                                       more than half (Constitution VIII 3; 50-1035)
  bonds paid from the income of pools and other
  places of recreation                                   two thirds (Constitution VIII 3)
  more property tax than the yearly limit allows         more than half for up to two years (63-802(3)); two thirds for good (63-802(1)(h));
                                                         60% for cities with a low tax rate (63-802(1)(g))
  city sales and lodging taxes                           60% (50-1046)
  vehicle fee, new districts, all else                   more than half (40-827; 31-1407, 33-2705, 39-1325)
The results site prints the share beside most questions, and that is used there. Where the question itself names another share, the question is right:
the site prints "over 50%" beside a plant levy that asks for 55%. Many short titles of the archive do not say whether a levy runs for two years or for
good, or what kind of bond is asked for. Such votes are left out, whatever their result.

Result. The results site marks the winning answer of November 2025 and May 2026 by the share needed; that is the official result. The archive marks the
answer with more votes, which is not the result, so results are computed there.

New or renewal. Since 2025 the ballot says "The proposed levy replaces an existing levy that expires". Nothing said is "unknown" for levies; bonds are new.
"""
from __future__ import annotations

import html
import json
import re
import sys

import pandas as pd
from bs4 import BeautifulSoup

from ..geo import load_govs
from ..purpose import purpose_from_text
from ..schema import computed_result
from . import web
from .common import save_extra

DIR = web.DIR / "id_questions"
RESULTS = web.DIR / "id_enr"
HERE = __file__.removesuffix(".py")
CANVASS = "https://canvass.sos.idaho.gov/"
API = "https://results.voteidaho.gov/results/public/api/"
ELECTIONS = {"nov2025": "20251104", "may2026": "20260519", "nov2026": "20261103"}
NOT_LOCAL = re.compile(r"Judicial Retention|Constitutional Amendment|Recall")
STATEWIDE = 20                                      # a question with votes from more counties than this is not local
YES = re.compile(r"^\W*(yes|in favou?r|for|favou?r|approve|i am in favor)\b|\byes$", re.I)
NO = re.compile(r"^\W*(no|against|disapprove)\b|\bno$", re.I)
SHARE = re.compile(r"(\d\d(?:\.\d+)?) ?%")
NAMED = {55.0: re.compile(r"affirmative vote of fifty[- ]five", re.I), 60.0: re.compile(r"affirmative vote of sixty percent", re.I)}
RENEWAL = re.compile(r"(replaces?|would replace) (an|one|the) ?existing", re.I)
YEARLY = re.compile(r"\$ ?([\d,.]+?)(?:\]|\))?,? ?(?:/|per|each|a) ?(?:fiscal )?year", re.I)
MONEY = re.compile(r"\$ ?([\d,]+(?:\.\d\d)?)( million)?", re.I)


def fetch():
    web.get(CANVASS + "eng/ballot_questions/search/year_from:1990/year_to:2026", DIR / "canvass_all.html")
    for r in _archive():
        web.get(f"{CANVASS}ballot_questions/view/{r['page']}", DIR / "questions" / f"{r['page']}.html")
    places = json.loads(web.get(API + "jurisdictions/id", RESULTS / "jurisdiction_id.json").read_text())["childLocalities"]
    short = {p["id"].lower(): p["shortName"] for p in places}
    for e in ELECTIONS:
        state = json.loads(web.get(f"{API}elections/id/{e}/data", RESULTS / f"id_{e}.json").read_text())
        for held in state["localityElections"]:
            name = short[held["jurisdictionId"].lower()]
            web.get(f"{API}elections/{name}/{e}/data", RESULTS / f"{name}_{e}.json")


# ---------------------------------------------------------------- the archive
def _text(node) -> str:
    return re.sub(r"\s+", " ", node.get_text(" ", strip=True)).strip()


def _archive() -> list[dict]:
    """The archive's list: number, page, day, place and title of each question that is not about a judge, the constitution or a recall."""
    page = BeautifulSoup((DIR / "canvass_all.html").read_text(encoding="utf-8", errors="replace"), "lxml")
    out = []
    for r in page.select("tr.election_item"):
        number, view = re.findall(r"\d+", r["id"])[:2]
        date = r.select_one("td.year")["data-sort"]
        if date < "20140101" or NOT_LOCAL.search(_text(r.select_one("td.bq_types"))):
            continue
        title = r.select_one("th.display_question")
        for a in title.select("a.read_more"):
            a.decompose()
        out.append(dict(rows=number, page=view, date=date, place=_text(r.select_one("td.bq_location")), title=next(title.stripped_strings, "")))
    return out


def _question(page: str) -> dict:
    """One question's page: its text, and yes and no in all and by county (or by precinct, where one county put the question)."""
    s = BeautifulSoup((DIR / "questions" / f"{page}.html").read_text(encoding="utf-8", errors="replace"), "lxml")
    table = s.select_one("table.precinct_data")
    ids = {}
    for h in table.select("tr.candidate-row th.candidate_key_reference"):
        name = h.get("data-display-name-terse") or ""
        ids["yes" if YES.search(name) else "no" if NO.search(name) else name] = re.search(r"candidate-id-(\d+)", " ".join(h["class"]))[1]
    total, parts = {}, {}
    for r in table.select("tr.division-depth-0, tr.division-depth-1"):
        votes = {k: int(re.sub(r"\D", "", c.get_text()) or 0) for k in ("yes", "no") if k in ids and (c := r.select_one(f"td.candidate-id-{ids[k]}"))}
        if "division-depth-0" in r["class"]:
            total = votes
        else:
            parts[_text(r.select_one("th .label"))] = votes
    text = re.sub(r"^Summary ", "", " ".join(_text(b) for b in s.select("div.body")))
    return dict(total=total, parts=parts, text=text)


# ---------------------------------------------------------------- the results site
def _words(names) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>|&nbsp;", " ", html.unescape(" ".join(n["text"] or "" for n in names or [])))).strip()


def _measures(file) -> list[dict]:
    out = []
    for b in json.loads(file.read_text())["ballotItems"]:
        if b["contestType"] == "Candidate":
            continue
        votes, won = {}, None
        for o in b["summaryResults"]["ballotOptions"]:
            name = _words(o["name"])
            key = "yes" if YES.search(name) else "no" if NO.search(name) else name
            votes[key] = o["voteCount"]
            won = key if o["isWinner"] else won
        out.append(dict(id=b["id"], parent=b["parentId"], name=_words(b["name"]), need=_words(b["voteFor"]), text=_words(b["referendum"]),
                        answers=" ".join(_words(o["name"]) for o in b["summaryResults"]["ballotOptions"]), votes=votes, won=won))
    return out


def _results(election: str) -> dict[str, dict]:
    """The local questions of one election by name, each with its counties. Questions of several counties come from the state's file."""
    out, parts, final = {}, {}, {}
    for file in sorted(RESULTS.glob(f"*-county-id_{election}.json")):
        county = file.name.split("-county-id")[0].replace("-", " ")
        final[county] = json.loads(file.read_text())["election"]["isOfficialResults"]
        for q in _measures(file):
            if q["parent"]:
                parts.setdefault(q["parent"], {})[county] = q["votes"]
            else:
                out[q["name"]] = q | dict(counties=[county])
    for q in _measures(RESULTS / f"id_{election}.json"):
        own = parts[q["id"]]
        for k in ("yes", "no"):
            if k in q["votes"] and sum(p[k] for p in own.values()) != q["votes"][k]:
                raise ValueError(f"{election} {q['name']}: the counties do not add up")
        if len(own) <= STATEWIDE:
            out[q["name"]] = q | dict(counties=list(own))
    return {k: q | dict(official=all(final[c] for c in q["counties"])) for k, q in out.items() if not k.startswith("Retain ")}


# ---------------------------------------------------------------- the votes
def _amount(text: str, mechanism: str) -> float | None:
    """A bond's principal (the first large sum named; later ones include the interest) or a levy's yearly amount."""
    if mechanism == "bond":
        return next((x for a, m in MONEY.findall(text) if (x := float(a.replace(",", "")) * (1e6 if m else 1)) >= 10_000), None)
    found = YEARLY.search(text)
    return float(found[1].replace(",", "").rstrip(".")) if found else None


def _counties(question: dict, fips: dict) -> list[str]:
    """The county that put the question, or the counties the votes are listed by."""
    place = question["place"]
    return [place.removesuffix(" County")] if place.endswith(" County") else [c for c in question["parts"] if c.upper() in fips]


def load() -> pd.DataFrame:
    votes = pd.read_csv(f"{HERE}_votes.csv", dtype=str).fillna("")
    fips = {re.sub(r"^COUNTY OF ", "", r.name): r.county_fips for r in load_govs().query("state == 'ID' and kind == 'county'").itertuples()}
    archive = {r["rows"]: r for r in _archive()}
    results = {e: _results(e) for e in ELECTIONS}
    listed = {f: {k for rows in d["rows"] for k in rows.split("|")} for f, d in votes.groupby("file")}
    for file, there in {"canvass": set(archive), **{e: set(q) for e, q in results.items()}}.items():
        if there != listed[file]:
            raise ValueError(f"{file}: not in the list {sorted(there - listed[file])}, not a question {sorted(listed[file] - there)}")
    out = []
    for v in votes[votes["left_out"].eq("")].itertuples():
        if v.file == "canvass":
            rows = [archive[k] | _question(archive[k]["page"]) for k in v.rows.split("|")]
            r, need, won, note = rows[0], "", None, ""
            counties = v.counties.split("|") if v.counties else [c for q in rows for c in _counties(q, fips)]
            total = [q["parts"][c] for q in rows for c in counties if v.counties and c in q["parts"]] or [q["total"] for q in rows]
            yes, no = (sum(t.get(k, 0) for t in total) for k in ("yes", "no"))
            date, title, text = r["date"], r["title"], r["text"]
        else:
            r = results[v.file][v.rows]
            counties, yes, no, need, won = r["counties"], r["votes"]["yes"], r["votes"]["no"], r["need"], r["won"]
            date, title, text = ELECTIONS[v.file], r["name"], r["text"]
            note = "" if r["official"] else " (headed unofficial)"
        words = f"{title}: {text}" if text else title
        printed = SHARE.search(need)
        named = next((s for s, x in NAMED.items() if x.search(text)), None)
        threshold = float(v.threshold) if v.threshold else named or (float(printed[1]) if printed else None)
        if threshold is None:
            raise ValueError(f"{v.file} {v.rows}: no share needed")
        out.append(dict(source_ref=f"{'question' if v.file == 'canvass' else v.file} {v.rows}{note}", date=date, gov_name=v.gov_name, gov_type=v.gov_type, district_kind=v.district_kind,
                        county=", ".join(counties), covers="|".join(sorted({fips[c.upper()] for c in counties})), title=v.title or words[:600], mechanism=v.kind,
                        purpose=v.purpose or purpose_from_text(words), new_or_renewal=v.renewal or ("renewal" if RENEWAL.search(text) else "unknown"),
                        amount=v.amount or _amount(f"{r.get('answers', '')} {text}", v.kind), yes=yes, no=no,
                        threshold=66.6667 if round(threshold, 1) == 66.7 else threshold, printed=None if won is None else won == "yes"))
    d = pd.DataFrame(out).assign(source="id_questions", state="ID")
    d["date"] = pd.to_datetime(d["date"], format="%Y%m%d")
    d["amount"] = pd.to_numeric(d["amount"], errors="coerce")
    d["passed_basis"] = d["printed"].isna().map({True: "computed", False: "official"})
    d["passed"] = d["printed"].astype("boolean").fillna(computed_result(d["yes"], d["no"], d["threshold"]))
    tax = d["mechanism"].isin(["sales_tax", "other_tax"])
    d["amount_kind"] = d["mechanism"].map({"bond": "principal", "property_tax": "annual_levy", "levy_limit_override": "annual_levy"}).mask(tax, "rate_percent").where(d["amount"].notna())
    return d


if __name__ == "__main__":
    if "fetch" in sys.argv:
        fetch()
    if "build" in sys.argv:
        save_extra("id_questions", load(), public=True)
