"""St. Clair County, Michigan (Port Huron), 2012 to 2026, Oakland County, Michigan (Pontiac, Royal Oak), 2004 to August 2008, and Macomb
County, Michigan (Mount Clemens, Sterling Heights), 1994 to 1996: the reports that mi_counties.py had left, because they are pictures of
pages or stand on old pages of the county.

Where the votes come from (addresses in last_michigan_scans_files.csv)
  st_clair   the county clerk's canvass reports, February 2012 to August 2021. They are scans without any text. Each vote was read by eye from
             the page and typed into last_michigan_scans_votes.csv with file and page.
  enhanced   the county's results site, November 2020 to November 2026, one JSON file per election. The counts come from there. The site has
             the title of a question, not its words; last_michigan_scans_site.csv names the place and the kind for each title.
  oakland    the county's printed reports, which hold their text. Typed into the same table; a check found every count again on the page.
  macomb     the clerk's canvass reports, August 1994 to November 1996, scans whose text is full of errors. Words, counts and results were
             read by eye from the pages. Three later votes of places on the edge of St. Clair County, which Macomb counted for both sides,
             come from the database that mi_counties.py reads.
  words      the ballot page in the county's scan, or the resolution with which the county board had put its own question on the ballot
             months before (st_clair_board). For August 2024 the regional council's list of all questions of that day
             (data/raw/extra/mi_counties/retried) names the kind where a title does not.

Law (as in mi_counties.py)
  More yes than no wins, a tie fails: taxes Const. art. IX, sec. 6 (https://www.legislature.mi.gov/Laws/MCL?objectName=mcl-Article-IX-6),
  school bonds MCL 380.1351a, sinking funds 380.1212, town bonds 141.2517, charters 117.21. None of these questions needs three fifths.

Choices
  labels     as in mi_counties.py: a renewal or replacement at any rate, also with a little more, is "renewal"; "additional", "new" and
             "increase" and a lone Headlee restoration are "new"; "shall the limit be increased by" and "to create a sinking fund" say
             nothing of what went before and stay "unknown". But when an earlier vote on the same tax had set its years and these were
             about to end or had just ended, or when words older than the count call the tax an old one, it is a "renewal", whoever won.
             Where years lay between the old tax and the vote it stays "unknown". A question whose title names what the money is for, but
             no tax, counts as a tax, by the rule of mi_names.py.
  two sides  A city or district that lies in several counties gets the counts of all added (columns other_yes, other_no, other_from).
             In special school elections all voters of the Memphis and Yale districts vote at places in St. Clair County; Macomb's own
             full lists of those days hold no such question.
  left_out   both tables keep the votes that were read and left out, with the reason: held by a finished list, a part of a district,
             no words, or a tax that also needed a majority in the next township.

Limits: see docs/data/extra_last_michigan_scans.md.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from ..schema import computed_result
from . import web
from .common import save_extra
from .mi_counties import election_day, english

HERE = __file__.removesuffix(".py")
RAW = web.DIR / "last_michigan_scans"
SITE = RAW / "enhanced" / "st.-clair-county-mi"
KIND_OF_AMOUNT = {"bond": "principal", "property_tax": "rate_mills", "levy_limit_override": "rate_mills"}


def fetch() -> None:
    for r in pd.read_csv(f"{HERE}_files.csv").itertuples():
        web.get(r.url, RAW / r.file, seconds=115)


def table(name: str) -> pd.DataFrame:
    """A hand-made table, with a column `ref` that finds each vote again."""
    return pd.read_csv(f"{HERE}_{name}.csv", dtype={"pages": str, "id": str}, keep_default_na=False, na_values={c: [""] for c in ("amount", "other_yes", "other_no")})


def typed() -> pd.DataFrame:
    d = table("votes")
    paper = d["pages"].ne("")
    d["ref"] = d["file"].where(~paper, d["county"].str.lower().str.replace(". ", "_", regex=False) + "/" + d["file"] + ".pdf page " + d["pages"] + ", " + d["label"].str[:90])
    d.loc[d["file"].eq("2005-11-08_royal_oak"), "ref"] += " (headed unofficial)"
    return d


def counts(f: Path) -> dict[str, dict]:
    """{end of the question's id: its counts} from the results site's file of one election."""
    out = {}
    for q in json.loads(f.read_text())["ballotItems"]:
        votes = {english(o["name"]).lower(): o["voteCount"] for o in (q.get("summaryResults") or {}).get("ballotOptions") or []}
        if {"yes", "no"} <= set(votes):
            out[q["id"][-17:]] = {"yes": votes["yes"], "no": votes["no"], "stem": f.stem}
    return out


def site() -> pd.DataFrame:
    held = {i: v for f in sorted(SITE.glob("*.json")) for i, v in counts(f).items()}
    d = table("site")
    d[["yes", "no", "stem"]] = [[held[i][k] for k in ("yes", "no", "stem")] for i in d["id"]]
    d["ref"] = "enhanced st.-clair-county-mi/" + d["stem"] + " " + d["id"]
    return d.assign(county="St. Clair", printed="")


def load() -> pd.DataFrame:
    d = pd.concat([typed(), site()], ignore_index=True)
    d = d[d["left_out"].eq("")].copy()
    both = d["other_yes"].notna()
    d["yes"], d["no"] = d["yes"] + d["other_yes"].fillna(0), d["no"] + d["other_no"].fillna(0)
    d["ref"] = d["ref"].where(~both, d["ref"] + " + " + d["other_from"])
    printed = d["printed"].map({"passed": True, "defeated": False}).where(~both)
    won = computed_result(d["yes"], d["no"], pd.Series(50.0, index=d.index)).astype(bool)
    wrong = d[printed.notna() & printed.ne(won)]
    if len(wrong):
        raise ValueError(f"the report prints another result: {wrong['ref'].tolist()}")
    return pd.DataFrame({
        "source": "last_michigan_scans", "source_ref": d["ref"], "state": "MI", "date": d["date"].map(election_day), "gov_name": d["gov_name"], "gov_type": d["gov_type"],
        "district_kind": d["district_kind"].replace("", None), "county": d["county"], "title": d["label"].where(d["words"].eq(""), d["label"] + ". " + d["words"]),
        "mechanism": d["mechanism"], "purpose": d["purpose"], "new_or_renewal": d["new_or_renewal"], "amount": d["amount"],
        "amount_kind": d["mechanism"].map(KIND_OF_AMOUNT).where(d["amount"].notna()), "yes": d["yes"], "no": d["no"], "threshold": 50.0, "passed": won,
        "passed_basis": np.where(printed.notna(), "official", "computed"), "covers": d["covers"]})


if __name__ == "__main__":
    fetch() if sys.argv[1:] == ["fetch"] else save_extra("last_michigan_scans", load(), public=True)
