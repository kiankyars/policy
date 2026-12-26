"""Iowa: local votes from six counties that no list had read yet, 2003 to 2026.

Votes. The list ia_counties holds 51 of Iowa's 99 counties. This one adds counties whose sites were open and that nobody had read: Butler and Grundy
(reports of the county auditor), Buchanan, Davis and Buena Vista (reports, abstracts and sample ballots) and Webster (result pages and the minutes of
the county board, which is also the canvass board of Iowa Central Community College). No vote comes from Humboldt, whose papers lie on a server that
closes them to programs, from Van Buren, which prints only its own part of the votes, nor from Wright, whose papers of election days print no counts.
The card says what was left out.

last_iowa_votes.csv is a hand-made table, one line for each vote and paper: file, page, government, kind of question and counts. load() looks up each
pair of counts on its page and stops if one is not there. Column `read`: "eye" where the counts were read from the picture of a scan, or are printed as
words; load() does not test these lines. Lines with the same key are parts of one vote and are added up. Column `left_out`: why a vote is not used;
load() counts these votes and drops them. Column `unofficial`: the paper is the count of election night and no later one was found.
last_iowa_files.csv says where each file came from.

Kinds come from the papers of the county: the report itself, the sample ballot, the notice or the minutes. A question that only has a letter is left
out, whoever won, unless something printed before the vote names it (column `note`). What a paper from after the count says about a question is not
used for its kind, nor for new or renewal. Kinds, needed shares and mechanisms are those of ia_counties.

Whole votes, needed shares and the local sales tax: see the docstring of ia_counties.py, whose rules and functions are used here.
  Bonds, debt levies above $2.70 and the county levy for emergency medical services need 60 percent (https://www.legis.iowa.gov/docs/code/75.1.pdf,
  https://www.legis.iowa.gov/docs/code/298.18.pdf, https://www.legis.iowa.gov/docs/code/422D.1.pdf).
  All other questions here need more than half: plant and equipment levy (298.2), instructional support (257.18), recreation levy (300.2), revenue purpose
  statement (423F.3),
  city levies (384.12), local sales tax (423B.1), hotel and motel tax (423A.4), college levy (260C.22), union of school districts (275.20), gambling
  (99F.7), telephone surcharge for the emergency number (34A.6), city utilities (388.2), library board (392.5).
  Until 1 July 2019 one county ran a school or city election for all its voters. Since then each county counts its own, and a vote is used only with
  the total of all counties. The local sales tax is voted city by city in each county; cities that touch each other are one block.

New or renewal: only where the paper says so. Bonds are new.
"""
from __future__ import annotations

import re
import sys
from functools import lru_cache

import pandas as pd
from bs4 import BeautifulSoup

from ..geo import load_govs
from ..purpose import purpose_from_text
from ..schema import computed_result
from . import web
from .common import save_extra
from .ia_counties import KINDS, _covers, _government
from .ia_ne_text import pages

DIR = web.DIR / "last_iowa"
HERE = __file__.removesuffix(".py")


def fetch():
    for f, url in pd.read_csv(f"{HERE}_files.csv").values:
        try:
            web.get(url, DIR / f)
        except web.Refused as e:                                                  # since 26 December, 08:03: papers of Buchanan and Webster on another server (see the card)
            print("refused:", e)


@lru_cache(maxsize=None)
def _text(file: str) -> list[str]:
    """The pages of a paper; a web page is one page."""
    path = DIR / file
    return pages(path) if path.suffix == ".pdf" else [BeautifulSoup(path.read_bytes(), "lxml").get_text(" ")]


def _printed(row) -> bool:
    """Do both counts stand on the page?"""
    sheets = _text(row.file)
    sheets = [sheets[int(row.page) - 1]] if row.page else sheets
    whole = [re.sub(r"\d+[.,]\d+", " ", re.sub(r"(?<=\d)[,.](?=\d{3}\b)", "", s)) for s in sheets]      # 1,234 is 1234; shares like 56.12 are no counts
    return any({row.yes, row.no} <= set(re.findall(r"\d+", s)) for s in whole)


def votes() -> pd.DataFrame:
    """The table, checked against the papers, one row for each vote."""
    v = pd.read_csv(f"{HERE}_votes.csv", dtype=str, keep_default_na=False)
    lost = [f"{r.file} page {r.page}: {r.yes} to {r.no}" for r in v.itertuples() if r.read != "eye" and not _printed(r)]
    if lost:
        raise ValueError(f"{len(lost)} counts are not in their files: {lost[:12]}")
    fips = {r.county: r.county_fips for r in load_govs().query("state == 'IA' and kind == 'county'").itertuples()}
    v = v.assign(code=v["county"].str.upper().map(fips), yes=v["yes"].astype(int), no=v["no"].astype(int),
                 ref=v["file"] + v["page"].map(lambda p: f" page {p}" if p else "") + v["read"].map(lambda r: " (read by eye)" if r else "")
                 + v["unofficial"].map(lambda u: " (unofficial)" if u else "") + v["note"].map(lambda n: f" ({n})" if n else ""))
    same = ["key", "date", "government", "gov_type", "district", "kind", "question", "amount", "renewal", "whole", "left_out"]
    if v.groupby("key")[same].nunique().max().max() > 1:
        raise ValueError("lines with one key must agree on everything but the county and the counts")
    return v.groupby(same, as_index=False, sort=False).agg(county=("county", "first"), codes=("code", lambda c: "|".join(sorted(set(c)))),
                                                          yes=("yes", "sum"), no=("no", "sum"), ref=("ref", "; ".join))


def load() -> pd.DataFrame:
    v = votes()
    out = v["left_out"].ne("")
    for why, d in v[out].groupby("left_out"):
        print(f"left out, {why}: {len(d)} votes, {(d['yes'] > d['no']).sum()} of them with more yes than no")
    v = v[~out].reset_index(drop=True)
    kind = pd.DataFrame([KINDS[k] for k in v["kind"]], columns=["mechanism", "threshold", "purpose", "words"])
    amount = pd.to_numeric(v["amount"], errors="coerce").where(kind["mechanism"].eq("bond"))
    title = kind["words"] + amount.map(lambda a: f", ${a:,.0f}" if a > 0 else "") + v["question"].map(lambda q: f": {q}" if q else "")
    threshold = kind["threshold"].astype(float)
    return pd.DataFrame({
        "source": "last_iowa", "source_ref": v["ref"] + ": " + v["government"] + ", " + title, "state": "IA", "date": v["date"],
        "gov_name": [_government(*x) for x in zip(v["government"], v["gov_type"])], "gov_type": v["gov_type"], "district_kind": v["district"].replace("", pd.NA),
        "county": v["county"], "title": title, "mechanism": kind["mechanism"],
        "purpose": [p if isinstance(p, str) else "schools" if t == "school_district" else purpose_from_text(q)
                    for p, t, q in zip(kind["purpose"], v["gov_type"], v["question"])],
        "new_or_renewal": v["renewal"].replace("", "unknown").where(~kind["mechanism"].eq("bond"), "new"),
        "amount": amount, "amount_kind": amount.notna().map({True: "principal", False: pd.NA}),
        "yes": v["yes"], "no": v["no"], "threshold": threshold, "passed": computed_result(v["yes"], v["no"], threshold), "passed_basis": "computed",
        "covers": _covers(v),
    })


def build():
    save_extra("last_iowa", load(), public=True)


if __name__ == "__main__":
    {"fetch": fetch, "build": build}[sys.argv[1]]()
