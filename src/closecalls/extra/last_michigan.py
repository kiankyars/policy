"""Michigan: local ballot questions of five counties whose archives were read last: Barry, Calhoun, Grand Traverse, Lapeer and Montcalm, 2004 to 2026.

Where the data come from. Each county prints its own results; last_michigan_files.csv names every report, its address and the reader for its form
(last_michigan_read.py):
  Barry            46 reports, 2010-2026, PDF           www.barrycounty.org, page "Election Results"
  Calhoun          28 pages, 2018-2026                  elections.calhouncountymi.gov, with a second page by precinct and the full ballot words
  Lapeer           18 reports, 2020-2026, PDF           www.lapeercountymi.gov; four of them are scans and were typed by hand
  Montcalm         49 days, 2004-2026                   www.montcalm.us, web pages until 2018, then PDF; ballot words in papers and board minutes of the time
  Grand Traverse   26 reports, 2006-2020, PDF           www.gtcountymi.gov, "Archive"; later days are in the list mi_counties. Three are scanned
                                                        books with the ballots' words (November 2014 and 2015, August 2018)
Bay's three reports of 2026 (16 questions) were read but not used: the terms of its site ask for written permission. Wexford's site checks for browsers and
was left alone.
last_michigan_typed.csv holds the counts typed by hand from scans and from papers of a form of their own.

Whose vote it is. last_michigan_places.csv names the government for the short names that the reports use; the rules of mi_names.py do the rest.

Is it the whole vote? A county counts only its own voters. last_michigan_parts.csv has one line for each question and each other county that a government
reaches into. Either it gives that county's count, which is added, or it begins with "inside" and says how we know that the report holds those votes already:
the list of its precincts, the county's own words, or the same total in the State Treasury's list of school bonds. What still lacks more than half a percent
of the residents is refused by save_extra().

Law. Every question here passes with more yes than no votes; a tie fails.
  taxes              "approved by a majority of the electors ... voting on the question", Mich. Const. art. IX, sec. 6
                     https://www.legislature.mi.gov/Laws/MCL?objectName=mcl-Article-IX-6, and sec. 31 for new or higher taxes (mcl-Article-IX-31)
  school bonds       MCL 380.1351a, school sinking funds 380.1212, municipal bonds 141.2517
  charters           MCL 117.21 (cities), district libraries 397.185
A franchise that a city cannot end at will needs three fifths (art. VII, sec. 25); none was found. Questions that need two majorities stay out.

Kind, purpose, new or renewal. As in mi_counties.py: the label decides, then the ballot's words (last_michigan_words.csv: Calhoun, Montcalm, and a few of Grand Traverse), then
last_michigan_labels.csv, each line with its evidence. That is always a paper from before the count, a list of all questions of the day (for Barry in
August 2018 the canvassers' certificate, which prints the words of every question, won or lost), or an earlier vote on the same tax whose years had run out;
never a page that tells of some results only, or a tax now in force. A tax renewed at a higher rate, or renewed and brought back to its old
rate in one question, is a renewal. "Additional", "new" and "increase" are new, and so is a question that only brings back what the state's limit has cut
(levy_limit_override). A label or a ballot that does not tell is "unknown". Barry, Lapeer and Grand Traverse print only a short name. If it names a service
(fire, road, ambulance) and nothing else, the question is taken for a property tax, by the rule of mi_names.py.

What stays out. last_michigan_out.csv gives single questions, last_michigan_places.csv kinds of governments, each with the reason: districts that lie mostly in
other counties, and names like "Proposal 1" for which no ballot words were found, whoever won. Votes that mi_treasury or mi_counties has already are left out by
known(), and one that landvote has (Acme Township 2014) by last_michigan_out.csv.

Limits. Most of Montcalm's reports before 2020 and a few others were printed on election night and call themselves unofficial; source_ref says so. Where the
county has a later canvass, the canvass counts. For Barry in May 2022 only an incomplete report of election night exists, so its three questions are left out.
"""
from __future__ import annotations

import re
import sys
from functools import cache
from pathlib import Path

import pandas as pd

from ..geo import RAW
from ..schema import computed_result
from . import last_michigan_read as read
from .common import save_extra
from .mi_counties import NOT_LOCAL, TWO_COUNTS, by_label, covered, key, threshold
from .mi_names import Place, amount, asks_less, mechanism, purpose, renewal
from .web import get

DIR = RAW / "extra" / "last_michigan"
HERE = Path(__file__).parent
_ = re.IGNORECASE
OF_ONE = re.compile(r"(\d*\.\d+) of (?:1|one) mill", _)                          # "0.25 of 1 mill" is a quarter of a mill, not one
STUDY = [HERE.parents[2] / "data" / "votes" / "mi_treasury.csv.gz", HERE.parents[2] / "data" / "extra" / "votes" / "mi_counties.csv.gz"]


def table(name: str) -> pd.DataFrame:
    return pd.read_csv(HERE / f"last_michigan_{name}.csv", dtype=str, keep_default_na=False)


def everything() -> pd.DataFrame:
    """Every question with yes and no in the counties' reports, one line per question and county. What was typed from a scan replaces what a
    program read in the same report."""
    out = {}
    for f in table("files").query("reader != '' and reader != 'typed'").itertuples():
        for n, (page, label, yes, no, _total) in enumerate(getattr(read, f.reader)(DIR / f.file), 1):
            out[f.county, f.date, label, n] = (label, yes, no, f"{f.file} question {n}" + (f" page {page}" if page else ""))
    typed = [r for r in table("typed").itertuples()]
    first = {f: " (headed unofficial)" if early(f) else "" for f in {*table("files").query("reader != ''")["file"], *(r.file for r in typed)}}
    again = {(r.county, r.date, r.label) for r in typed}
    lines = [(c, day, *rest) for (c, day, label, _n), rest in out.items() if (c, day, label) not in again]
    lines += [(r.county, r.date, r.label, int(r.yes), int(r.no), f"{r.file} page {r.page}: {r.label}") for r in typed]
    d = pd.DataFrame(lines, columns=["county", "date", "label", "yes", "no", "ref"])
    d["ref"] = [ref + first.get(ref.split(" ")[0], "") for ref in d["ref"]]
    words = {(r.county, r.date, r.label): r.words for r in table("words").itertuples()}
    d["words"] = [words.get((r.county, r.date, r.label), "") for r in d.itertuples()]
    return d[~d["label"].str.contains(NOT_LOCAL) & ~d["label"].str.contains(r"^Proposal 20\d\d-\d")]


def early(f: str) -> bool:
    """Does the report call itself unofficial?"""
    path = DIR / f
    text = path.read_text(encoding="utf8", errors="replace") if path.suffix == ".html" else read.text(path)
    return bool(re.search(r"unoff?icial\s+(election\s+)?results", text, _)) and "Canvass Results" not in text


@cache
def book() -> list[tuple]:
    return [(r.county, re.compile(r.pattern, _), Place(r.name_, r.gov_type, r.kind, r.county) if r.name_ else None, r.note)
            for r in table("places").rename(columns={"name": "name_"}).itertuples()]


def who(label: str, county: str) -> tuple[Place | None, str]:
    """The government that asked, by the hand-made table of short names or else by the rules of mi_names; or the reason to leave the question out."""
    for home, pattern, found, note in book():
        if home == county and pattern.search(label):
            return found, note
    p = by_label(label, county)
    return p, "" if p else "its place is not named"


def sorted_out() -> pd.DataFrame:
    """All questions, with the reason in "out" for those that stay out."""
    d = everything()
    hand = {(r.county, r.date, r.label): r for r in table("labels").itertuples()}
    parts = table("parts")
    own = {(r.county, r.date, r.label): f"counted with {r.home_label} ({r.home})" for r in parts[parts["ref"].eq("own")].itertuples()}
    same = {(r.county, r.date, r.label): r.why for r in table("out").itertuples()}
    rows = []
    for r in d.itertuples():
        k = (r.county, r.date, r.label)
        h = hand.get(k)
        p, why = who(r.label, r.county)
        words = h.words if h is not None and h.words else r.words
        kind = h.mechanism if h is not None else mechanism(r.label, words, p) if p else ""
        why = same.get(k) or own.get(k) or why
        if not why and TWO_COUNTS.search(f"{r.label} {words}"):
            why = "needs two majorities"
        if not why and kind == "other" and not words:
            why = "the report does not say what was asked"
        rows.append({**r._asdict(), "words": words, "place": p, "mechanism": kind, "hand": h, "out": why})
    return pd.DataFrame(rows).drop(columns="Index")


def known(d: pd.DataFrame) -> pd.Series:
    """Votes that a finished list of the study has already: the same place, the same day, the same kind of question."""
    old = pd.concat([pd.read_csv(f, dtype=str, usecols=["gov_id", "date", "mechanism"]) for f in STUDY])
    have = set(zip(old["gov_id"], old["date"], old["mechanism"]))
    return pd.Series([(key(r), r.date, r.mechanism) in have for r in d.itertuples()], index=d.index)


def load() -> pd.DataFrame:
    d = sorted_out()
    d = d[d["out"].eq("")].copy()
    parts = table("parts")
    counties = {}
    for r in parts.itertuples():
        mine = d["county"].eq(r.home) & d["date"].eq(r.date) & d["label"].eq(r.home_label)
        if not mine.any():
            continue
        i = d.index[mine][0]
        counties.setdefault(i, [r.home]).append(r.county)
        if not r.ref.startswith("inside"):
            d.loc[i, ["yes", "no"]] += int(r.yes), int(r.no)
        d.loc[i, "ref"] += " + " + (r.ref if r.ref != "own" else f"{r.county}'s report: {r.label}")
        if r.ref == "own" and not d.loc[i, "words"]:
            words = table("words").query("county == @r.county and date == @r.date and label == @r.label")["words"]
            d.loc[i, "words"] = next(iter(words), "")
    d["mechanism"] = [r.hand.mechanism if r.hand is not None else mechanism(r.label, r.words, r.place) for r in d.itertuples()]
    d = d[~known(d)]
    size = [amount(r.label, OF_ONE.sub(r"\1 mill", r.words), r.mechanism) for r in d.itertuples()]
    out = pd.DataFrame({
        "source": "last_michigan", "source_ref": d["county"] + " " + d["ref"], "state": "MI", "date": d["date"], "gov_name": [p.name for p in d["place"]],
        "gov_type": [p.gov_type for p in d["place"]], "district_kind": [p.kind or None for p in d["place"]], "county": d["county"],
        "title": [f"{r.label}. {r.words}" if r.words else r.label for r in d.itertuples()],
        "mechanism": ["other" if asks_less(r.label, r.words) else r.mechanism for r in d.itertuples()],
        "purpose": [r.hand.purpose if r.hand is not None else purpose(r.label, r.words, r.place, r.mechanism) for r in d.itertuples()],
        "new_or_renewal": [r.hand.new_or_renewal if r.hand is not None else renewal(r.label, r.words, r.mechanism) for r in d.itertuples()],
        "amount": [a for a, _k in size], "amount_kind": [k for _a, k in size], "yes": d["yes"].astype(float), "no": d["no"].astype(float),
        "threshold": [threshold(r.label, r.place) for r in d.itertuples()], "passed_basis": "computed",
        "covers": [covered(counties.get(i, [r])) for i, r in zip(d.index, d["county"])]})
    out["passed"] = computed_result(out["yes"], out["no"], out["threshold"])
    return out


def fetch() -> None:
    """The reports and ballot words of last_michigan_files.csv, each from the address beside it."""
    for r in table("files").itertuples():
        get(r.url, DIR / r.file)


if __name__ == "__main__":
    if sys.argv[1:] == ["fetch"]:
        fetch()
    if sys.argv[1:] == ["build"]:
        save_extra("last_michigan", load(), public=True)
