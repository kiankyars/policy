"""New Jersey: school bonds, extra school taxes and town questions, 2013-2026, from the result pages of eight counties.

Where the data come from. Atlantic, Burlington, Cumberland, Essex, Mercer, Ocean, Passaic and Somerset counties publish their results at
results.enr.clarityelections.com/NJ/<County>/. `elections.json` lists the elections, `<id>/<version>/reports/summary.zip` holds one line per choice
with the county's count. The other counties have an empty list there, no list, or (Warren) only primaries.

What the files leave out. They name a question, but hardly ever say what it asked ("Question No. 1"). nj_counties_labels.csv says it for every
contest whose subject could be found: district, kind, amount, and where that is known from (mostly the New Jersey School Boards Association's lists of
results). A contest without a line there is left out, as are statewide questions and questions known to be advisory. Counts are always the county's.
Burlington's contest of October 2022 names no place at all; the precincts in the county's second file show that it is Mansfield Township's.

Law. School bonds pass with more yes than no (N.J.S.A. 18A:24-23), and so do the yearly April votes on the school tax (N.J.S.A. 18A:22-33). Extra
school taxes above the state's 2% cap need a plain majority since the law of 2010 (N.J.S.A. 18A:7F-39; before that 60%); no vote here is older. Open
space taxes and other town questions: plain majority (N.J.S.A. 40:12-15.7).

Limits. A district that reaches into another county is not complete here: Pinelands Regional (Bass River lies in Burlington County) and Watchung
Hills Regional (Long Hill lies in Morris County). `covers` names the county, and the common check leaves those votes out.
"""
from __future__ import annotations

import csv
import io
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from ..purpose import purpose_from_text
from ..schema import computed_result
from . import web
from .common import save_extra

SOURCE = "nj_counties"
D = web.DIR / SOURCE
SITE = "https://results.enr.clarityelections.com/NJ"
LABELS = Path(__file__).with_name("nj_counties_labels.csv")
COUNTIES = ["Atlantic", "Burlington", "Cape_May", "Cumberland", "Essex", "Gloucester", "Hudson", "Mercer", "Middlesex", "Monmouth", "Morris", "Ocean", "Passaic", "Somerset", "Union", "Warren"]
WRONG_DAY = {"122845": "2024-11-05"}           # Mercer's list says 5 December for the general election of 2024
AMOUNT_KIND = {"bond": "principal", "levy_limit_override": "annual_levy"}


def fetch() -> None:
    for c in COUNTIES:
        web.get(f"{SITE}/{c}/elections.json", D / "lists" / f"{c}.json")
    for c, i, _, name in elections():
        if "primary" in name.lower():
            continue
        try:
            version = web.get(f"{SITE}/{c}/{i}/current_ver.txt", D / "ver" / f"{c}_{i}.txt").read_text().strip()
            web.get(f"{SITE}/{c}/{i}/{version}/reports/summary.zip", D / "zip" / f"{c}_{i}.zip")
        except ValueError as e:                # four Passaic elections answer 404
            print("missing:", c, i, name, e)


def elections() -> list[tuple[str, str, str, str]]:
    """(county, number, day, name) of every election in the counties' lists."""
    out = []
    for f in sorted((D / "lists").glob("*.json")):
        for x in json.loads(f.read_text(encoding="utf-8-sig")):
            day = pd.to_datetime(x["Date"].split()[0], format="%m/%d/%Y").strftime("%Y-%m-%d")
            out.append((f.stem, x["EID"], WRONG_DAY.get(x["EID"], day), x["ElectionName"]))
    return out


def _text(f: Path) -> str:
    with zipfile.ZipFile(f) as z:
        raw = z.read(z.namelist()[0])
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252")


def contests(f: Path) -> pd.DataFrame:
    """Every yes/no contest of one election, with the county's totals."""
    rows = [{k.strip().lower(): (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(io.StringIO(_text(f)))]
    q: dict[str, dict] = {}
    for r in rows:
        c = q.setdefault(r["contest name"], {"ballots": r.get("ballots cast"), "over": r.get("over votes"), "under": r.get("under votes"),
                                             "places": next(v for k, v in r.items() if k.endswith("total") and k.startswith("num")),
                                             "reported": next(v for k, v in r.items() if k.endswith("rptg"))})
        side = re.fullmatch(r"\W*(yes|no)(/\S+)?\W*", r["choice name"], re.I)
        if side:
            c[side[1].lower()] = c.get(side[1].lower(), 0) + int(r["total votes"])
    d = pd.DataFrame([dict(contest=k, **v) for k, v in q.items() if "yes" in v and "no" in v])
    return d.assign(county=f.stem.rsplit("_", 1)[0], election=f.stem.rsplit("_", 1)[1])


def questions() -> pd.DataFrame:
    """All yes/no contests of the counties, with the name without its "(Vote For 1)"."""
    d = pd.concat([contests(f) for f in sorted((D / "zip").glob("*.zip"))], ignore_index=True)
    d["contest"] = d["contest"].str.replace(r"\s*\(Vote [Ff]or 1\)\s*$", "", regex=True).str.strip()
    day = {(c, i): x for c, i, x, _ in elections()}
    return d.assign(date=[day[k] for k in zip(d["county"], d["election"])])


def load() -> pd.DataFrame:
    q, lab = questions(), pd.read_csv(LABELS, dtype=str, keep_default_na=False)
    # "~name" stands for any contest of that election with the name in it: the yearly questions of the April elections.
    out = []
    for r in lab.itertuples():
        here = q[q["county"].eq(r.county) & q["election"].eq(r.election)]
        part = here[here["contest"].str.contains(r.contest[1:], case=False, regex=False) if r.contest.startswith("~") else here["contest"].eq(r.contest)]
        if len(part) != 1 and not (r.contest.startswith("~") and part.empty):
            raise ValueError(f"label fits {len(part)} contests: {r}")
        out += [dict(r._asdict(), printed=p.contest, yes=p.yes, no=p.no, date=p.date) for p in part.itertuples()]
    d = pd.DataFrame(out).drop(columns="Index")
    school = d["gov_type"].eq("school_district")
    amount = pd.to_numeric(d["amount"])
    return pd.DataFrame(dict(
        source=SOURCE, source_ref=[f"{SITE}/{c}/{i}/ {p}" for c, i, p in zip(d["county"], d["election"], d["printed"])], state="NJ", date=d["date"], gov_name=d["gov_name"], gov_type=d["gov_type"],
        district_kind=None, county=d["county"], title=d["title"] + " [" + d["printed"] + "]", mechanism=d["mechanism"], purpose=np.where(school, "schools", [purpose_from_text(t) for t in d["title"]]),
        new_or_renewal=d["new_or_renewal"], amount=amount, amount_kind=np.where(amount.notna(), d["mechanism"].map(AMOUNT_KIND).fillna("unknown"), None),
        yes=d["yes"].astype(float), no=d["no"].astype(float), threshold=50.0, passed=computed_result(d["yes"], d["no"], 50.0), passed_basis="computed", covers=d["covers"]))


if __name__ == "__main__":
    {"fetch": fetch, "build": lambda: save_extra(SOURCE, load(), public=True)}[sys.argv[1]]()
