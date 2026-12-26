"""New Mexico: county questions of the general elections of 2004 to 2012, from the state's statistics database.

The study's own list (votes/nm_sos.py) comes from the state's results site, which starts in November 2014. The database goes further back
(https://electionstats.sos.nm.gov). Its search file names the questions, with a heading of a few words. The votes come from the table by county of each
question. The search file has counts too, split by the way the votes were cast, but they are not whole: often one way of voting is missing, or the votes of
other places are added in. The tables by county give the same totals as the question's own page.

The questions of 2004 are filed under the state, not under the county. One of them can stand for the same tax in several counties: then every county is a vote
of its own. Flood control and transit authorities are special districts, and their counties are added.

The headings are too short for a program. nm_older_labels.csv says for each question what it is and why. One question is left out: its heading, on liquor
licenses, does not say what a yes does.

Threshold. More than half, for county debt and for county taxes: the same laws as in votes/nm_sos.py. Results are computed from the counts.
"""
from __future__ import annotations

import csv
import json
import sys
from urllib.parse import quote

import pandas as pd

from ..schema import computed_result
from . import web
from .common import save_extra

DIR = web.DIR / "nm_older"
YEARS = [(2004, 2007), (2008, 2013)]
AMAFCA = "Albuquerque Metropolitan Arroyo Flood Control Authority"
AREA = {4345: AMAFCA, 4933: AMAFCA, 1617: AMAFCA, 3224: AMAFCA, 15197: AMAFCA,
        4498: "Southern Sandoval County Arroyo Flood Control Authority", 1626: "Southern Sandoval County Arroyo Flood Control Authority",
        1627: "Eastern Sandoval County Arroyo Flood Control Authority", 1620: "North Central Regional Transit District", 5100: "Rio Metro Regional Transit District"}
CITY = {4346: "Albuquerque", 4347: "Albuquerque", 15199: "Albuquerque", 15206: "Albuquerque"}


def fetch() -> None:
    for first, last in YEARS:
        search = {"global": {"years": {"from": first, "to": last}}, "ballotQuestions": {"text": "", "types": [], "number": "", "divisions": []}, "voterStats": False, "stages": [],
                  "specialElectionsOnly": False}
        web.get("https://nm.elstats.civera.com/api/download_search.csv?search=" + quote(json.dumps(search, separators=(",", ":"))) + "&division_type=grand_total",
                DIR / f"nm_{first}_{last}.csv", seconds=120, least=10_000)
    for c in questions()["contest_id"]:
        web.get(f"https://nm.elstats.civera.com/api/download_contest/{c}_table.csv?split_party=false&division_type=118", DIR / "parts" / f"{c}_118.csv")


def questions() -> pd.DataFrame:
    """The local questions: one row per question."""
    d = pd.concat([pd.read_csv(DIR / f"nm_{a}_{b}.csv", dtype=str) for a, b in YEARS], ignore_index=True)
    of_state = d["question_type"].isin(["Constitutional Amendment", "Bond Question", "Bond Issue"]) | d["question_text"].fillna("").str.fullmatch(r"Bond Question [A-D]")
    d = d[d["question_type"].ne("Judicial Retention") & ~(d["district_type"].eq("State") & of_state)].drop_duplicates("contest_id")
    return d.assign(contest_id=d["contest_id"].astype(int), date=d["election_date"].str[:10])[["contest_id", "date"]].reset_index(drop=True)


def by_county(contest: int) -> list[dict]:
    head, _blank, *rows = csv.reader((DIR / "parts" / f"{contest}_118.csv").open(encoding="utf-8-sig"))
    out = [dict(contest_id=contest, county=r[1], **{k: int(r[head.index(name)].replace(",", "")) for k, name in [("yes", "Yes"), ("no", "No"), ("cast", "Total Votes Cast")]})
           for r in rows if r and r[0] == "County"]
    if not out or any(r["yes"] + r["no"] != r["cast"] for r in out):
        raise ValueError(f"contest {contest}: no counties, or yes and no do not add up to the votes cast")
    return out


def load() -> pd.DataFrame:
    q = questions()
    words = pd.read_csv(__file__.replace(".py", "_labels.csv"), sep="|").set_index("contest_id")
    if set(q["contest_id"]) != set(words.index):
        raise ValueError(f"questions without a label, or labels without a question: {sorted(set(q['contest_id']) ^ set(words.index))}")
    q = q.join(words, on="contest_id")
    print("left out:", q.loc[q["kind"].eq("out"), ["date", "title", "why"]].to_dict("records"))
    q = q[q["kind"].ne("out")].merge(pd.DataFrame([r for c in q["contest_id"] for r in by_county(c)]), on="contest_id")
    area, city = q["contest_id"].map(AREA), q["contest_id"].map(CITY)
    several = q["contest_id"].isin(q.loc[area.isna(), "contest_id"][lambda c: c.duplicated()])
    q["place"] = area.fillna(city).fillna(q["county"] + " County")
    q["gov_type"] = "county"
    q["gov_type"] = q["gov_type"].mask(area.notna(), "special_district").mask(city.notna(), "municipality")
    q["ref"] = q["date"] + " contest " + q["contest_id"].astype(str) + (" " + q["county"]).where(several, "")
    q["county"] = q["county"].where(area.isna())
    flood = area.fillna("").str.contains("Flood")
    q["district_kind"] = flood.map({True: "water_sewer", False: "transit"}).where(area.notna())
    q["kind"] = q["kind"].mask(q["kind"].eq("special"), flood.map({True: "bond", False: "sales_tax"}))
    q = q.groupby("ref", sort=False).agg({"yes": "sum", "no": "sum", **{c: "first" for c in ["date", "place", "gov_type", "district_kind", "county", "title", "kind", "purpose", "new"]}}).reset_index()
    return pd.DataFrame({
        "source": "nm_older", "source_ref": q["ref"], "state": "NM", "date": q["date"], "gov_name": q["place"], "gov_type": q["gov_type"], "district_kind": q["district_kind"],
        "county": q["county"], "title": q["title"], "mechanism": q["kind"], "purpose": q["purpose"], "new_or_renewal": q["new"], "amount": None, "amount_kind": "unknown",
        "yes": q["yes"], "no": q["no"], "threshold": 50.0, "passed": computed_result(q["yes"], q["no"], 50.0), "passed_basis": "computed", "covers": "all"})


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    else:
        save_extra("nm_older", load(), public=True)
