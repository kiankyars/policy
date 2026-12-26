"""New Hampshire school districts that vote on every article by ballot ("SB2") and stand in no other list of the study: ten of 32.

Where the data come from
    The districts' own web sites and the yearly reports of member towns on archive.org. last_nh_schools_files.csv names every file with its address.
    On the districts' sites (result sheets, marked ballots, warrants, yearly reports)
        Jaffrey-Rindge Cooperative (sau47.org)      2018 to 2023, 2025, 2026: the district clerk's report, with both towns and their total
        Newfound Area (sau4.org)                    2017 to 2026: the count by town and the total; article 4 of 2025 as recounted
        Contoocook Valley (convalsd.net)            2025: yearly report, with nine towns and their total
        Claremont (sau6.org)                        2024, 2025: the tally of the three wards
        Shaker Regional (sau80.org)                 2025, 2026: a ballot with the totals set beside each article
        Madison (sau13.org)                         2023: the same, in the yearly report of January 2024
    In towns' yearly reports
        South Hampton                               2006 to 2011, 2013 to 2015, 2017, 2018, 2021 (the town is the whole district); 2009 as recounted
        Exeter Region Cooperative                   2007, 2016, 2018: the clerk's minutes, in the reports of Brentwood
        Mascenic Regional                           2006, 2007: the count of all three towns, read out at Mason's town meeting, with a few words for each article
        Brookline                                   2020: the ballot with its counts (the town is the whole district)
    The other 22 districts show no such counts to a program that keeps their rules; docs/data/extra_last_nh_schools.md names each of them.

What a vote is
    Under RSA 40:13 a first session in winter discusses and changes the articles, and the voters decide each of them by ballot in March.
    Only the count of the whole district is used: of all its towns or wards. Of the articles, those that raise or set aside money are taken:
    bonds, leases, pay agreements, deposits into reserve funds, purchases, and the yearly operating budget. Left out are questions of rules
    (tax and budget caps, open enrollment, committees, the articles of agreement, leaving the district, land given away), permissions for a
    special meeting if a pay agreement fails, and Madison's share in the budget of its school administrative unit, which the voters of three
    districts decide together. The first session may change an article: the words are those that went on the ballot.

The laws behind the thresholds (percent of yes and no votes)
    bonds and notes    three fifths where every article is voted by ballot (RSA 33:8, https://openjurist.org/state-code/nh/33/33:8)
    everything else    a simple majority (RSA 40:13, https://openjurist.org/state-code/nh/40/40:13)
    What the ballot prints comes first. A district under a tax cap (Newfound, since 2012) needs three fifths for an article that takes its taxes above the
    cap (RSA 32:5-b, https://openjurist.org/state-code/nh/32/32:5-b). Newfound's ballots ask for a majority all the same, and its result sheets call an
    article passed that has one. The list follows them. Only for article 8 of 2026 (880 to 830) could the cap matter.

Kinds of question, amounts, new or not
    As in nh_sb2.py, whose functions are used: the labels come from the words of the article alone. "budget" is the operating budget and money
    that the article takes from the surplus of the year (no tax is raised for it); "property_tax" is every other article that raises money, with
    the sum of its first year; "bond" is a loan, with the sum borrowed. An article for one dollar is "other".

How the counts were read
    By eye from the page pictures, or from the text of the file where it has one (once wrong by two votes, mended from the picture), into last_nh_schools_votes.csv: the count, the parts it is the
    sum of, the printed percentage and result, the file and page, and the words of the article. A second reading is described on the card.

Known limits
    Newfound had seven towns until 2024 and four since: Bridgewater, Groton and Hebron left on 1 July 2025 and could not vote on the budgets of 2025 and 2026. The counts are
    those of all towns that could vote. Jaffrey-Rindge's result of March 2024, Exeter's of 2017 and since 2019, and South Hampton's of 2012, 2016, 2019 and 2020 were not found.
    Where a report prints no word on what passed (Shaker, Claremont, Madison, Contoocook Valley, Exeter, Mascenic, Brookline, most years of South Hampton), the result is computed
    from the count and the threshold. South Hampton's page of 2010 prints "Passed" also beside article 3 with 36 to 67; its word on the result is not used for that day.
    A pay agreement that other school districts must approve, too, is of the kind "other", whichever way the vote here went. In South Hampton that is every
    one: its two staff associations have one agreement with all districts of school administrative unit 21, and it fails in all of them if one says no. The
    ballot of 2018 prints it, and the town's yearly reports say it of 2008, 2010, 2011 and 2014. In 2010 South Hampton said yes, and the money was not raised.
"""
from __future__ import annotations

import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from . import web
from .common import save_extra
from .nh_sb2 import add_result, dollars, frame, kind_of, question

SOURCE = "last_nh_schools"
D = web.DIR / SOURCE
HERE = Path(__file__).parent
VOTES = HERE / "last_nh_schools_votes.csv"         # one line per vote: count, parts, printed percentage, result and need, file and page, words
FILES = HERE / "last_nh_schools_files.csv"         # file, kind (drive, web, text), address or Drive id, pages kept, what it is


def from_drive(file_id: str, out: Path) -> None:
    """A public file on Google Drive by the ways that its robots file leaves open: the page of the file, the viewer that the page names, and the
    PDF that the viewer names. The direct download address is closed to programs and not used."""
    page = web.get(f"https://drive.google.com/file/d/{file_id}/view", out.with_suffix(".html"))
    text = page.read_text(encoding="utf8", errors="replace").encode().decode("unicode_escape", errors="replace")
    viewer = re.search(r"https://drive\.google\.com/viewer/upload\?ds=[\w\-=%.]+(?:&[\w=&%.\-]+)?", text)
    if not viewer:
        raise ValueError(f"no viewer address in the page of {file_id}")
    answer = web.get(viewer[0], out.with_suffix(".json"))
    web.get(json.loads("{" + answer.read_text().split("{", 1)[1])["pdf"], out, seconds=100)
    page.unlink(), answer.unlink()


def fetch() -> None:
    """Downloads the files, one after the other. A site that refuses is written down and left."""
    for f in pd.read_csv(FILES, dtype=str, keep_default_na=False).itertuples():
        out = D / ("txt" if f.kind == "text" else "drive") / f.file
        if out.exists():
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        try:
            from_drive(f.address, out) if f.kind == "drive" else web.get(f.address, out)
        except web.Refused as e:
            print("refused", f.file, e)
            continue
        if f.pages:                                                  # of a large report only the pages with the result are kept
            a, b = f.pages.split("-")
            parts = [out.with_name(f"{out.stem}_{p}.pdf") for p in range(int(a), int(b) + 1)]
            subprocess.run(["pdfseparate", "-f", a, "-l", b, str(out), str(out.with_name(f"{out.stem}_%d.pdf"))], check=True, stderr=subprocess.DEVNULL)
            subprocess.run(["pdfunite", *map(str, parts), str(out)], check=True, stderr=subprocess.DEVNULL)
            for p in parts:
                p.unlink()


ELSEWHERE = r"must be approved by the voters of the school districts of|Seacoast Education"        # the second: South Hampton's two staff associations


def label(q: str, words: str) -> tuple[str, float, str | None]:
    """(mechanism, amount, kind of amount): kind_of of nh_sb2.py with two additions. Mason's reports give an article only a few words, too few for the
    patterns there; and of an operating budget the sum proposed is wanted, the first in the article, never the default budget that follows it."""
    if re.search(ELSEWHERE, words):                                       # the vote here does not decide: other districts must agree, too
        return "other", np.nan, None
    sums = [v for v in dollars(words) if v >= 100]
    if len(words) < 60:
        return ("budget", np.nan, None) if words in ("Budget", "Operating Budget") else ("property_tax", sums[0] if sums else np.nan, "annual_levy" if sums else None)
    kind, amount, what = kind_of(q, words)
    if kind == "budget" and re.search(r"as an operating budget", q):
        amount = next(v for v in sums if v >= 1_000_000)
    return kind, amount, what


def votes() -> pd.DataFrame:
    """The typed votes with kind, amount, threshold and result."""
    d = pd.read_csv(VOTES, dtype={"art": str, "words": str, "printed": str, "page": "Int64", "line": "Int64"})
    d["q"] = [w if len(w) < 60 else question(w) for w in d["words"]]
    d["mechanism"], d["amount"], d["amount_kind"] = zip(*(label(q, w) for q, w in zip(d["q"], d["words"])))
    d = d.assign(name=d["who"], item=d["file"], day=[datetime.date.fromisoformat(x) for x in d["day"]], side="school", outcome=d["printed"].fillna(""), beside="",
                 need_printed=d["need"].where(d["need"] > 50))
    return add_result(d)


def load() -> pd.DataFrame:
    d = votes()
    if d["clash"].any():
        raise ValueError("printed result and count do not fit:\n" + d.loc[d["clash"], ["name", "day", "art", "yes", "no", "printed", "threshold"]].to_string())
    return frame(d).assign(source=SOURCE)


if __name__ == "__main__":
    if sys.argv[1:] == ["fetch"]:
        fetch()
    else:
        save_extra(SOURCE, load(), public=True)
