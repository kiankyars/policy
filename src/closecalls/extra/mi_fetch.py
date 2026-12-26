"""Downloads for mi_counties.py. Every address is one that the counties' own pages use and that their rules leave open."""
from __future__ import annotations

import json
import re
import tempfile
from pathlib import Path
from urllib.parse import quote

import pandas as pd

from ..geo import RAW
from . import web

DIR = RAW / "extra" / "mi_counties"
HERE = Path(__file__).parent
CLARITY = "https://results.enr.clarityelections.com/MI"
ENHANCED = "https://app.enhancedvoting.com/results/public/api"
REPORTS = "https://app.enhancedvoting.com/cdn/results"
ELSTATS = {"kent": ("https://kentmi.elstats.civera.com", "https://electionstats.kentcountymi.gov"), "macomb": ("https://pastelections.macombgov.org",) * 2}
WASHTENAW = "https://electionarchive.washtenaw.org"
ALL_QUESTIONS = {"global": {"years": {"from": 1990, "to": 2026}}, "ballotQuestions": {"text": "", "types": [], "number": "", "divisions": []}, "voterStats": False, "stages": [],
                 "specialElectionsOnly": False}
WORDS = """query SearchContests($filters: SearchFilters!, $pagination: Pagination!) { search(filters: $filters, pagination: $pagination) {
 meta { currentPage totalPages totalResults } results { id ballotQuestionId ballotQuestion { id questionText questionNickname questionDetails questionNumber type { id name pctWinThreshold isRecall } }
 event { id startDate type { id name } } } } }"""


def files(reader: str) -> pd.DataFrame:
    return pd.read_csv(HERE / "mi_counties_files.csv", dtype=str, keep_default_na=False).query("reader == @reader")


def clarity(report: str = "summary", ending: str = "", only: set[str] | None = None) -> None:
    """report "detailxml" with ending "_detail" holds the precincts."""
    for r in files("clarity").itertuples():
        stem = f"{r.county.replace(' ', '_')}_{r.address}"
        if only is None or stem in only:
            base = f"{CLARITY}/{r.county.replace(' ', '_')}/{r.address}"
            version = web.get(f"{base}/current_ver.txt", DIR / "clarity" / f"{stem}.txt").read_text().strip()
            web.get(f"{base}/{version}/reports/{report}.zip", DIR / "clarity" / f"{stem}{ending}.zip")


def elections(county: str) -> dict[str, str]:
    """{name of our file: name of the election on the site}"""
    listed = json.loads(web.get(f"{ENHANCED}/jurisdictions/{county}", DIR / "enhanced" / f"{county}.json").read_text())["elections"]
    return {f"{e['electionDate'][:10]}_{re.sub('[^A-Za-z0-9_-]', '_', e['publicElectionId'])}": e["publicElectionId"] for e in listed}


def enhanced() -> None:
    """The results as data; for elections before November 2020 only a report that hangs on the election."""
    for county in files("enhanced")["address"].unique():
        for stem, name in elections(county).items():
            j = json.loads(web.get(f"{ENHANCED}/elections/{county}/{quote(name)}/data", DIR / "enhanced" / county / f"{stem}.json", seconds=110).read_text())
            for blob in [r["blobName"] for c in j["election"]["publicReportCategories"] or [] for r in c["reports"] if not j["ballotItems"]]:
                web.get(f"{REPORTS}/{j['jurisdiction']['id']}/{quote(blob)}", DIR / "enhanced" / county / f"{stem}.{blob.rsplit('.', 1)[1].lower()}", seconds=110)


def precincts() -> None:
    """The precinct tables behind mi_counties_whole.csv: they show which reports hold the votes of other counties too."""
    refs = pd.read_csv(HERE / "mi_counties_whole.csv")["ref"].str.split(" ")
    clarity("detailxml", "_detail", {r[1] for r in refs if r[0] == "clarity"})
    for r in refs:
        if r[0] in ELSTATS:
            web.get(f"{ELSTATS[r[0]][0]}/api/download_contest/{r[2]}_table.csv?split_party=false&division_type=7", DIR / r[0] / "precincts" / f"{r[2]}.csv")
        elif r[0] == "enhanced":
            county, stem = r[1].split("/")
            items = json.loads((DIR / "enhanced" / county / f"{stem}.json").read_text())["ballotItems"]
            i = next(q["id"] for q in items if q["id"].endswith(r[2]))
            web.get(f"{ENHANCED}/elections/{county}/{quote(elections(county)[stem])}/data/ballot-item/{i}", DIR / "enhanced" / "items" / f"{i}.json")


def export(county: str, first: int, last: int, division: str, name: str) -> None:
    """The site's own export of all questions between two years; division 7 is the precinct."""
    asked = ALL_QUESTIONS | {"global": {"years": {"from": first, "to": last}}}
    web.get(f"{ELSTATS[county][0]}/api/download_search.csv?search={quote(json.dumps(asked, separators=(',', ':')))}&division_type={division}", DIR / county / name, seconds=115)


def elstats(county: str) -> None:
    site = ELSTATS[county][1]
    export(county, 1990, 2026, "grand_total", "questions_grand_total.csv")
    for year in range(2002, 2019) if county == "kent" else ():
        export(county, year, year, "7", f"precincts_{year}.csv")
    page, last = 1, 1
    while page <= last:
        body = {"operationName": "SearchContests", "variables": {"pagination": {"page": page, "size": 100}, "filters": ALL_QUESTIONS}, "query": WORDS}
        with tempfile.NamedTemporaryFile("w", suffix=".json") as f:
            f.write(json.dumps(body))
            f.flush()
            got = web.get(f"{site}/api/graphql_pr", DIR / county / f"words_{page}.json", "-H", "Content-Type: application/json", "--data-binary", f"@{f.name}")
        last = json.loads(got.read_text())["data"]["search"]["meta"]["totalPages"]
        page += 1


def washtenaw() -> None:
    listed = web.get(f"{WASHTENAW}/ballot_questions/", DIR / "washtenaw" / "ballot_questions.html").read_bytes().decode("utf8", "replace")
    for i in dict.fromkeys(re.findall(r"contest-id-(\d+)", listed)):
        web.get(f"{WASHTENAW}/ballot_questions/view/{i}/", DIR / "washtenaw" / "q" / f"{i}.html")


def archive() -> None:
    """The reports on five counties' own pages, and the scans that were typed by hand (mi_counties_typed.csv)."""
    for r in pd.concat([files("archive"), files("scan")]).itertuples():
        web.get(r.address, DIR / r.file)
