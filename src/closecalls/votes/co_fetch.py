"""Downloads for the Colorado source: every county's results of every November election since 2012 from the state's results site,
and the three associations' lists that say what each question was about. One request a second (more where a site's robots.txt asks for it),
files already on disk are skipped.  python -m closecalls.votes.co_fetch
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

from ..geo import RAW

UA = "natural-experiments-research/0.1"
DIR = RAW / "co_clarity"
SITE = "https://results.enr.clarityelections.com/CO"
ELECTIONS = {2012: 43032, 2013: 48370, 2014: 53335, 2015: 56800, 2016: 63746, 2017: 71802, 2018: 91808, 2019: 97143, 2020: 105975, 2021: 111056,
             2022: 115903, 2023: 118892, 2024: 122598, 2025: 124409, 2026: 127407}

SHEET = "https://docs.google.com/spreadsheets/d/{}/export?format=xlsx"
_csfp, _cci, _cml = "https://cosfp.org/wp-content/uploads/", "https://ccionline.org/wp-content/uploads/", "https://www.cml.org/docs/default-source/"
LISTS = {   # folder: (seconds between requests, {file: address})
    "csfp": (2, {                                                   # Colorado School Finance Project
        "2026.pdf": _csfp + "Colorado-School-District-Election-Results-2026.pdf", "2025.pdf": _csfp + "Election-Results-2025.pdf", "2024.pdf": _csfp + "Election-Results-2024.pdf",
        "2023.pdf": _csfp + "Election-results-2023.pdf", "2022.pdf": _csfp + "Election-Results-2022-2.pdf",
        "2021.pdf": _csfp + "Colorado-School-District-Elections-2021-Results-Certified-11.29.pdf", "2020.pdf": _csfp + "November-2020-Colorado-School-District-Elections-Results.pdf",
        "2019.pdf": _csfp + "2019-Colorado-School-District-Bond-and-MLO-Election-Results-Paul-Howe.pdf", "2018.pdf": _csfp + "District-Elections-November-2018-FINAL.pdf",
        "2017.pdf": _csfp + "HomeFiles/Election2017/Ballot-Measures-2017-District-Elections-12-01-2017.pdf",
        "2016.pdf": _csfp + "HomeFiles/Election2016/Ballot_Measures_2016_District_Elections_Final_Results.pdf", "2015.pdf": _csfp + "HomeFiles/Election2015/2015_District_Elections_FINAL.pdf",
        "2014.pdf": _csfp + "HomeFiles/Election%202014/BallotMeasure2014DistrictFINAL.pdf", "2013.pdf": _csfp + "HomeFiles/Election%202013/2013%20Ballot%20Election%20FINAL.pdf",
        "2012.pdf": _csfp + "HomeFiles/Election%202012/Ballot_Election_2012_Results_FINAL.pdf", "2011.pdf": _csfp + "HomeFiles/Ballot_Measure_2011_Elections_Final.pdf",
        "2010.pdf": _csfp + "Ballot_Measure_2010_Results-updated-July-2022.pdf",
        "2026.xlsx": SHEET.format("1gcBqo3-5MH_MiSPQLSSsprhphpAHfCcjB3lHcAGb9vE"), "2025.xlsx": SHEET.format("1JUnGSwnWKfOLEenZbjeMZiLrcXaVylHssx4Yu7Scw9Y"),
        "2024.xlsx": SHEET.format("1HZw9H3sT1K16JH9_asCGKnCE_YxXpe6JLXtlo4qob5M"), "2023.xlsx": SHEET.format("1NUI-wQC8fZwqzi_oIS2lfEHkdnLn3kelV-zRHHgb7aQ"),
        "2022.xlsx": SHEET.format("1KLgXUVk056mK3wfGB3vUG4KMp6ifJQLyhj9fHDxfJ3Q")}),
    "cci": (10, {f.rsplit("/", 1)[-1]: _cci + f for f in (           # Colorado Counties, Inc.; the link for 2023 is empty
        "2025/11/2025-election-results-1.xlsx", "2025/02/2022-Official-Election-Results.xlsx", "2025/02/2021-Official-Election-Results.xlsx", "2025/02/2020-Unofficial-Election-Results-.xlsx",
        "2025/02/2019-Election-Results.pdf", "2025/02/2018-Ballot-Results-12-26-18.pdf", "2025/02/2017-Ballot-Results.pdf", "2025/02/2016-Ballot-Results.pdf", "2025/02/2015-Ballot-Results.pdf",
        "2025/02/2014-Ballot-Results-Web.pdf", "2025/02/2013-Ballot-Results.pdf", "2025/02/2012-Election-Results.pdf")}
        | {"2026_sheet.xlsx": SHEET.format("19pywciOGmZBtIYSLLhd2PrOLsf-UwQJj3Fb279bC_yc"), "2024_sheet.xlsx": SHEET.format("15vmD6JiyehC98s81MVE75dn3wi956tIZpE_Cj1S8UyI")}),
    "cml": (120, {f.rsplit("/", 1)[-1].split("?")[0]: _cml + "municipal-elections-results/2026/" + f for f in (       # Colorado Municipal League
        "election-tracking--taxes.pdf?sfvrsn=2a5a18ca_2", "election-tracking---debt.pdf?sfvrsn=90346225_2", "election-tracking---revenue-spending.pdf?sfvrsn=5e7ab91b_2",
        "election-tracking---term-limits.pdf?sfvrsn=3747ed3b_2", "election-tracking--publication-requirements.pdf?sfvrsn=977ccd03_2")}
        | {"sb152_nov22.pdf": _cml + "uploadedfiles/issues/telecommunications/sb-152-municipalities-nov-22.pdf?sfvrsn=42e4a17_2"}),
}


FAILED = []                                              # addresses that gave no answer, half a file or a server error


def get(url: str, out: Path | None = None) -> str:
    """The page's text, or its status when written to a file. A refusal (401, 403, 429) stops the run."""
    r = subprocess.run(["curl", "-sSL", "--compressed", "--max-time", "60", "-A", UA, "-o", str(out) if out else "-", "-w", "\n%{http_code}", url],
                       capture_output=True, text=True, errors="replace")
    time.sleep(1)
    body, code = r.stdout.rsplit("\n", 1)
    if r.returncode or code >= "500":
        FAILED.append(url)
        code = "failed"
    if code in ("401", "403", "429"):
        raise SystemExit(f"refused: {url}")
    return code if out else (body if code == "200" else "")


def settings(state_id: int) -> dict:
    """{county: (election id, version)} from the state page's settings, where it has them."""
    f = DIR / "settings" / f"{state_id}.json"
    if not f.exists():
        version = get(f"{SITE}/{state_id}/current_ver.txt").strip()
        s = get(f"{SITE}/{state_id}/{version}/json/en/electionsettings.json") if version.isdigit() else ""
        if not s.lstrip("\ufeff").startswith("{"):
            return {}
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(s, encoding="utf-8")
    j = json.load(open(f, encoding="utf-8-sig", errors="replace"))
    return {p[0]: (int(p[1]), p[2]) for p in (c.split("|") for c in j["settings"]["electiondetails"].get("participatingcounties") or [])}


def fetch_lists() -> None:
    for folder, (pause, files) in LISTS.items():
        for name, url in files.items():
            out = DIR / "lists" / folder / name
            if not out.exists():
                out.parent.mkdir(parents=True, exist_ok=True)
                part = out.with_suffix(".part")
                code = get(url, part)
                if code == "200" and part.read_bytes()[:2] in (b"PK", b"%P"):
                    part.rename(out)
                part.unlink(missing_ok=True)
                print(folder, name, code, flush=True)
                time.sleep(pause)


def fetch() -> None:
    fetch_lists()
    offset = {c: i - ELECTIONS[2018] for c, (i, _v) in settings(ELECTIONS[2018]).items()}       # each county's number follows the state's by a fixed step
    for year, state_id in ELECTIONS.items():
        listed = settings(state_id)
        for c in sorted(offset):
            out = DIR / "counties" / str(year) / f"{c}.zip"
            if out.exists() or out.with_suffix(".json").exists():
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            i, version = listed.get(c, (state_id + offset[c], ""))
            version = version or get(f"{SITE}/{c}/{i}/current_ver.txt").strip()
            code = get(f"{SITE}/{c}/{i}/{version}/reports/summary.zip", out.with_suffix(".part")) if version.isdigit() else "no version"
            part = out.with_suffix(".part")
            if code == "200" and part.read_bytes()[:2] == b"PK":
                part.rename(out)
            else:
                part.unlink(missing_ok=True)
                for name in ("json/en/summary.json", "json/sum.json") if version.isdigit() else ():       # Boulder, once El Paso: only the page's own data
                    s = get(f"{SITE}/{c}/{i}/{version}/{name}")
                    if s.lstrip("\ufeff").startswith(("[", "{")):
                        out.with_suffix(".json").write_text(s, encoding="utf-8")
                        code += f", {name} kept"
                        break
            print(year, c, i, version, code, flush=True)
    if FAILED:
        sys.exit(f"{len(FAILED)} downloads failed")


if __name__ == "__main__":
    fetch()
