"""Downloads for the two Washington sources (wa_sos, wa_counties): state results and guides, the school office's lists, and the
pages of King, Pierce, Snohomish and Kitsap counties. One request a second (ten for Pierce and Snohomish, as their robots.txt asks),
files already on disk are skipped, and a full run takes most of a day.  python -m closecalls.votes.wa_fetch state|counties
"""
from __future__ import annotations

import html
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlencode

from ..geo import RAW

UA = "natural-experiments-research/0.1"
STATE, KING, PIERCE, SNOHOMISH, KITSAP = (RAW / f"wa_{n}" for n in ("sos", "king", "pierce", "snohomish", "kitsap"))
RESULTS = "https://results.vote.wa.gov/results"
NEW = "https://results.votewa.gov/cdn/results/washington/export-{day}.json"
GUIDE = "https://voter.votewa.gov/elections"
OLD_GUIDE = "https://eledataweb.votewa.gov/OVG/OnlineVotersGuide"
SCHOOLS = "https://ospi.k12.wa.us/policy-funding/school-apportionment/election-results-school-financing"      # its files are listed in wa_ospi_files.txt
KING_LIST = "https://info.kingcounty.gov/kcelections/vote/Contests/pastballotmeasures.aspx"
KING_PAGE = "https://info.kingcounty.gov/kcelections/Vote/contests/ballotmeasures.aspx"
KING_DATA = "https://data.kingcounty.gov"
PIERCE_SITE, SNOHOMISH_SITE, KITSAP_SITE = "https://www.piercecountywa.gov", "https://www.snohomishcountywa.gov", "https://www.kitsap.gov"
DAYS = """20071106 20080219 20080311 20080422 20080520 20080819 20081104 20090203 20090310 20090428 20090519 20090818 20091103 20100209 20100427
20100518 20100817 20101102 20110208 20110426 20110517 20110816 20111108 20120214 20120417 20120807 20121106 20130212 20130423 20130806 20131105
20140211 20140422 20140805 20141104 20150210 20150428 20150804 20151103 20160209 20160426 20160524 20160802 20161108 20170214 20170425 20170801 20171107
20180213 20180424 20180807 20181106 20190212 20190423 20190806 20191105 20200211 20200310 20200428 20200804 20201103 20210209 20210427 20210803 20211102
20220208 20220426 20220802 20221108 20230214 20230425 20230801 20231107 20240213 20240312 20240423 20240806 20241105 20250211 20250422 20250805 20251104""".split()
GUIDE_KEEP = ("RaceID", "ElectionID", "Name", "MeasureName", "ShortDescription", "BallotTitle", "Jurisdiction", "JurisdictionID", "MultiCounty", "CountyDisplay", "CountyCode")


FAILED = []                                              # addresses that gave no answer, half a file or a server error


def get(url: str, out: Path, wait: float = 1.0) -> bool:
    """Download to `out` unless it is there. A refusal (401, 403, 429) stops the run; a missing page is reported and skipped."""
    if out.exists() and out.stat().st_size > 0:
        return True
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_name(out.name + ".part")
    r = subprocess.run(["curl", "-sS", "-L", "--max-time", "120", "-A", UA, "-o", str(part), "-w", "%{http_code}", url], capture_output=True, text=True)
    code = r.stdout
    time.sleep(wait)
    gone = code == "500" and "MeasureDetail" in url          # so the old guide answers for 23 pages that it lists but does not have
    empty = code == "200" and not (part.exists() and part.stat().st_size)
    if r.returncode or empty or code >= "500" and not gone:
        FAILED.append(url)
    elif code == "200":
        part.rename(out)
        return True
    part.unlink(missing_ok=True)
    if code in ("401", "403", "429"):
        raise SystemExit(f"refused: {url}")
    print("not there", code, url, flush=True)
    return False


def read(f: Path) -> str:
    return open(f, encoding="utf-8-sig", errors="replace").read()


plain = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def state() -> None:
    from .wa_sos import CODES, COUNTIES, GUIDE_DAYS, OLD_DAYS, slug
    FAILED.clear()
    for day in DAYS:
        if day < "20120807":
            for c in COUNTIES:                                                           # one file per county until 2012
                get(f"{RESULTS}/{day}/export/{day}_{c.replace(' ', '')}.csv", STATE / "early" / day / f"{day}_{c.replace(' ', '')}.csv")
        else:
            get(f"{RESULTS}/{day}/export/{day}_AllCounties.csv", STATE / "allcounties" / f"{day}.csv")
        for c in COUNTIES:                                                               # turnout, and the race numbers that counties share
            f = STATE / "county_pages" / f"{day}_{slug(c)}.html"
            if get(f"{RESULTS}/{day}/{slug(c)}", f):
                for block in re.findall(r'(?s)<table>\s*<tr class="RaceName">.*?</table>', read(f)):
                    n = re.search(r"(?:Breakdown|Precincts)-(\d+)\.html", block)
                    if n and "Multi-county race" in block:
                        get(f"{RESULTS}/{day}/{slug(c)}/Breakdown-{n.group(1)}.html", STATE / "breakdown" / f"{day}_{n.group(1)}.html")
    for day in ("20260210", "20260428", "20260804", "20261103"):
        get(NEW.format(day=day), STATE / "json" / f"{day}.json")
    for url in Path(__file__).with_name("wa_ospi_files.txt").read_text().split():
        get(url, STATE / "ospi" / url.rsplit("/", 1)[1])

    for e in GUIDE_DAYS:                                                                 # ballot texts, November 2019 on
        for c in range(1, 40):
            f = STATE / "guide" / "lists" / f"{e}_{c:02d}.json"
            if not get(f"{GUIDE}/voterguide.ashx?e={e}&la=en&c={c:02d}&p=XX", f):
                continue
            for cat in json.loads(read(f)).get("Categories") or []:
                for r in cat["Races"] if cat["CategoryCode"] == "MEA" else []:
                    out = STATE / "guide" / "measures" / f"{r['RaceID']}.json"
                    if r.get("Jurisdiction") == "Local" and not out.exists() and get(f"{GUIDE}/measure.ashx?m={r['RaceID']}&e={e}&la=en&c={c:02d}", out):
                        j = json.loads(read(out))
                        j = j[0] if isinstance(j, list) else j
                        json.dump({k: j.get(k) for k in GUIDE_KEEP}, open(out, "w", encoding="utf-8"))       # campaign contacts are not kept
    for e in OLD_DAYS:                                                                   # ballot texts, April 2008 to August 2019
        for c in CODES:
            f = STATE / "guide_old" / "lists" / f"{e}_{c}.html"
            if not get(f"{OLD_GUIDE}/Measures?electionId={e}&countyCode={c}&ismyVote=False&electionTitle=x", f):
                continue
            for part in re.split(r'<div class="TreeLevel1">', read(f))[1:]:
                head = plain(part.split("</div>")[0])
                for i in [] if re.match(r"(State Measures|Advisory Votes|Proposed Amendments? to the)", head) else re.findall(r"fnGetMeasureDetail\('(\d+)'\)", part):
                    out, page = STATE / "guide_old" / "measures" / f"{i}.json", STATE / "guide_old" / "page.html"
                    if not out.exists():
                        page.unlink(missing_ok=True)
                        if get(f"{OLD_GUIDE}/MeasureDetail?measureId={i}", page):
                            b = re.search(r'id="BallotTitle\d+".*?<p>(.*?)</p>', read(page), re.S)
                            out.parent.mkdir(exist_ok=True)
                            json.dump({"id": i, "election": e, "county": c, "jurisdiction": head, "ballot": plain(b.group(1)) if b else ""}, open(out, "w", encoding="utf-8"))
    if FAILED:
        sys.exit(f"{len(FAILED)} downloads failed")


def _king_page(s: str) -> tuple[str, str]:
    """(text, requirement) of one of King County's measure pages."""
    t = plain(re.sub(r"(?s)<(script|style).*?</\1>", " ", s))
    need = re.search(r"Requirements for measure passage\s*(.{0,200}?)\s*(\d* ?en-US|Questions about|Contact|$)", t)
    return t, need.group(1) if need else ""


def counties() -> None:
    from .wa_counties import KING_FILES, PIERCE_RESULTS
    FAILED.clear()
    get(KING_LIST, KING / "past_measures.html")
    day = ""
    index = []
    for m in re.finditer(r'(?s)<b>\s*([A-Z][a-z]+ \d+, \d{4})\s*[^<]*</b>|<a id="(\d+)" href="([^"]*)"[^>]*>(.*?)</a>', read(KING / "past_measures.html")):
        if m.group(1):
            day = m.group(1)
        else:
            index.append({"cid": m.group(2), "day": day, "label": plain(m.group(4)), "state": "ballotmeasures" not in m.group(3)})
    json.dump(index, open(KING / "index.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    cids = [x["cid"] for x in index if not x["state"]] + [str(i) for i in range(31865, 31891)]                 # the last 26 are November 2008
    for cid in cids:
        out, page = KING / "measures_old" / f"{cid}.json", KING / "page.html"
        page.unlink(missing_ok=True)
        if not out.exists() and not list((KING / "measures").glob(f"*_{cid}.json")) and get(f"{KING_PAGE}?cid={cid}", page):
            t, need = _king_page(read(page))
            m = re.search(r"((?:January|February|March|April|May|June|July|August|September|October|November|December) \d+, \d{4}) \S+(?: \S+){0,3}? [Ee]lection (.{20,3000})", t)
            if m:
                body = re.split(r"(?i)explanatory statement|statement in favor|statement for|complete text of measure|requirements for measure", m.group(2))[0]
                out.parent.mkdir(exist_ok=True)
                json.dump({"cid": cid, "day": m.group(1), "text": body, "need": need}, open(out, "w", encoding="utf-8"))
    for name in KING_FILES:                                                              # precinct canvasses, added up over precincts by the server
        i, about = name.split("_")[1], KING / "canvass" / f"{name}_columns.json"
        if get(f"{KING_DATA}/api/views/{i}/columns.json", about):
            cols = [c["fieldName"] for c in json.loads(read(about))]
            pick = lambda *want: next((c for c in cols if c.lower() in want), None)
            race = next(c for c in cols if "race" in c.lower())
            what, group = pick("countertype", "counttype", "counter_type", "count_type", "candidate"), pick("countergroup", "counter_group")
            n = pick("sumofcount", "count", "sum_of_count", "sumofcount_1") or next(c for c in cols if "count" in c.lower() and c != what and "group" not in c.lower())
            by = ",".join(f"`{c}`" for c in (race, what, group) if c)
            get(f"{KING_DATA}/resource/{i}.csv?" + urlencode({"$select": f"{by},sum(`{n}`) as votes", "$group": by, "$limit": 50000}), KING / "canvass" / f"{name}.csv")

    get(f"{KITSAP_SITE}/auditor/Pages/ElectionArchives.aspx", KITSAP / "archive.html")                       # official results of every election since 1998
    page = html.unescape(read(KITSAP / "archive.html"))
    for m in re.finditer(r'(?s)<a [^>]*href="(/auditor/[^"]+)"[^>]*>((?:(?!</a>).)*(?:Kitsap Results|Sample Ballot|Ballot Measure)(?:(?!</a>).)*)</a>', page):
        day = re.findall(r"(?:Election|Primary),([A-Z][a-z]{2})[a-z]*\.?(\d+),(\d{4})", re.sub(r"<[^>]+>|\u200b|\s", "", page[:m.start()]))[-1]    # the heading above
        day = f"{day[2]}{MONTHS.index(day[0]) + 1:02d}{int(day[1]):02d}"
        kind = "results" if "Results" in m.group(2) else "ballots"                                              # sample ballots, for the words of the measures
        if kind == "results" or day < "20130801" or day == "20260210":
            get(KITSAP_SITE + m.group(1), KITSAP / kind / f"{day}.{'pdf' if m.group(1).lower().endswith('pdf') else 'html'}")

    get(f"{SNOHOMISH_SITE}/Archive.aspx?AMID=36", SNOHOMISH / "index.html", 10)
    for i, t in re.findall(r'(?s)<a[^>]+href="[^"]*ADID=(\d+)[^"]*"[^>]*>(.*?)</a>', read(SNOHOMISH / "index.html")):
        y = re.search(r"\b(20\d\d)\b", plain(t))
        if y and "2007" <= y.group(1) <= "2013":
            get(f"{SNOHOMISH_SITE}/Archive.aspx?ADID={i}", SNOHOMISH / "pages" / f"{i}.html", 10)
    for n in ("20071106_1623", "20080219_1580", "20080311_1568", "20080520_1557", "20080819_1503", "20081104_1392", "20090310_1322"):
        get(f"{SNOHOMISH_SITE}/DocumentCenter/View/{n[9:]}", SNOHOMISH / "results" / f"{n}.pdf", 10)

    get(f"{PIERCE_SITE}/337/Past-Elections", PIERCE / "pages" / "index.html", 10)
    for url, y in dict.fromkeys(re.findall(r'href="(/\d+/_?(20\d\d)[^"]*)"', read(PIERCE / "pages" / "index.html"))):
        if y < "2007" or not get(PIERCE_SITE + url, PIERCE / "pages" / f"{y}.html", 10):
            continue
        for old, n, name, t in re.findall(r'(?s)<a[^>]+href="[^"]*DocumentCenter/(Home/)?View/(\d+)([^"]*)"[^>]*>(.*?)</a>', read(PIERCE / "pages" / f"{y}.html")):
            if re.search(r"(?i)valid|requirement|official election results", plain(t)) or "glance" in name.lower():
                get(f"{PIERCE_SITE}/DocumentCenter/{old}View/{n}", PIERCE / "docs" / f"{y}_{'H' if old else ''}{n}.pdf", 10)
    for n in [*PIERCE_RESULTS.values(), "2019_81369", "2021_102430", "2021_106836", "2021_107886"]:          # results, voters' pamphlets
        get(f"{PIERCE_SITE}/DocumentCenter/View/{n[5:]}", PIERCE / "docs" / f"{n}.pdf", 10)
    if FAILED:
        sys.exit(f"{len(FAILED)} downloads failed")


if __name__ == "__main__":
    {"state": state, "counties": counties}[sys.argv[1]]()
