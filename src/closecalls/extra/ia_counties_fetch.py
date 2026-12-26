"""Download the election papers of the Iowa county sites that share one website template (ia_counties_sites.csv).

Each site lists its past elections; each election has a page with its result files, sample ballots and, often, the full words of
its public measures. Everything lands in data/raw/extra/ia_counties/<county>/: past.html, info/ (the pages), results/ and measures/
(papers with the words of a measure). Sample ballots are many and are not taken here; the few that were needed are in ia_counties_files.csv.
"""
from __future__ import annotations

import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import unquote, urljoin

import pandas as pd
from bs4 import BeautifulSoup

from . import web

DIR = web.DIR / "ia_counties"
SITES = Path(__file__).with_name("ia_counties_sites.csv")
PAGE = re.compile(r"/(?:elections/(?:info/)?|details/)[A-Za-z0-9_-]+_\d{4}_\d\d_\d\d(?=[/#?]|$)")


def folder(county: str) -> Path:
    return DIR / county.lower().replace(" ", "_")


def links(page: Path, base: str) -> list[tuple[str, str]]:
    """(text, address) of every link on a saved page"""
    s = BeautifulSoup(page.read_text(encoding="utf8", errors="replace"), "lxml")
    return [(a.get_text(" ", strip=True), urljoin(base, a["href"].strip())) for a in s.find_all("a", href=True)]


def name(url: str) -> str:
    return unquote(url.split("#")[0].split("?")[0].rstrip("/").rsplit("/", 1)[1])


def fetch_site(county: str, host: str, listing: str) -> list[str]:
    """One site; returns what went wrong. The first refusal ends the visit."""
    bad: list[str] = []
    try:
        _fetch_site(county, host, listing, bad)
    except web.Refused as e:
        bad.append(f"{county}\tleft alone\t{str(e)[:150]}")
    return bad


def _fetch_site(county: str, host: str, listing: str, bad: list[str]) -> None:
    base, d, wanted = f"https://{host}/", folder(county), {}

    def take(url: str, out: Path) -> bool:
        try:
            web.get(url.split("#")[0].replace(" ", "%20"), out, seconds=110)
            return True
        except ValueError as e:                             # a dead link
            bad.append(f"{county}\t{url}\t{str(e)[:150]}")
            return False

    if not take(base + listing + "/", d / "past.html"):
        return
    found = links(d / "past.html", base)
    for path in dict.fromkeys(m[0] for _, u in found if (m := PAGE.search(u))):
        page = d / "info" / (path.rsplit("/", 1)[1] + ".html")
        if take(base + path[1:] + "/", page):
            found += links(page, base)
    for text, url in found:
        if "/files/election_results/" in url and "http" not in url[8:] and not re.search("primary", url, re.I):
            wanted[url] = d / "results" / name(url)
        elif re.search(r"/files/", url) and "/sample_ballots/" not in url and re.search(r"measure|language|proposition", text + url, re.I):
            wanted[url] = d / "measures" / name(url)
    for url, out in wanted.items():
        take(url, out)


def fetch(*only: str) -> None:
    sites = [r for r in pd.read_csv(SITES).itertuples(index=False) if not only or r.county in only]
    with ThreadPoolExecutor(8) as pool:
        for bad in pool.map(lambda r: fetch_site(r.county, r.host, r.listing), sites):
            print("\n".join(bad), end="\n" if bad else "", flush=True)


if __name__ == "__main__":
    fetch(*sys.argv[1:])
