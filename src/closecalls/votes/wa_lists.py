"""What two Washington counties themselves said each local measure needed in order to pass.

Before each election Pierce County (2007 to 2018) and Snohomish County (2008 to 2013) published a list of the local measures with a
short description and the "validation requirement": "Simple Majority", "Minimum turnout of 1,991 and at least 60% Yes vote",
"188 YES votes plus a 60% favorable margin". Since 2019 Pierce County prints the same on a two-page sheet, "Election at a Glance" (some
sheets of 2020 to 2022 leave the requirement out). King County prints it on its page for each measure (read in wa_sos.king_guide).
These lists are the best evidence there is on the share a measure needed, so wa_sos and wa_counties use them ahead of their own rules,
and they test those rules where the rules are used alone.

  Pierce     https://www.piercecountywa.gov/337/Past-Elections (one page a year; the lists are PDFs in its document center)
  Snohomish  https://www.snohomishcountywa.gov/Archive.aspx?AMID=36 (one page per election)
Both sites ask robots to wait ten seconds between requests, and the downloads in wa_fetch.py do.
"""
from __future__ import annotations

import html
import json
import re
import subprocess
from datetime import datetime

import numpy as np
import pandas as pd

from ..geo import RAW

PIERCE, SNOHOMISH = RAW / "wa_pierce", RAW / "wa_snohomish"
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"


def plain(x) -> str:
    s = html.unescape(re.sub(r"<[^>]+>", " ", str(x or ""))).replace("\u2010", "-").replace("\u2011", "-").replace("\u2013", "-").replace("\u2019", "'")
    return re.sub(r"\s+", " ", s).strip()


def share(words: str) -> float:
    """The share needed, in a county's own words. 0 means the vote was advisory; empty means the words do not say."""
    w = plain(words).lower()
    if "advisory" in w:
        return 0.0
    if re.search(r"\b60 ?(%|percent)|min\w+um (number )?of [\d,]+ yes", w):
        return 60.0
    return 50.0 if re.search(r"^\W*(a )?(simple )?majority|requires majority|simple\s+majority", w) else np.nan


def least(words: str) -> tuple[float, float]:
    """(smallest number of votes on the measure, smallest number of yes votes) where the county prints one."""
    w = plain(words).lower()
    n = lambda m: float(m.group(1).replace(",", "")) if m else np.nan
    votes = re.search(r"turnout (?:of|equal to)(?: no less than| at least| a minimum of)? ([\d,]*\d)(?![\d,]* ?%)|(?<!\d)([\d,]*\d) total votes", w)
    votes = float((votes.group(1) or votes.group(2)).replace(",", "")) if votes else np.nan
    return votes, n(re.search(r"(?<![\d,])([\d,]*\d) yes votes", w))


def _day(words: str) -> str:
    m = re.search(rf"({MONTHS}|Nov\.) (\d{{1,2}}), ?(\d{{4}})", words)
    return datetime.strptime(" ".join(m.groups()).replace("Nov.", "November"), "%B %d %Y").strftime("%Y%m%d") if m else ""


def snohomish() -> list[dict]:
    names = {i: plain(t) for i, t in re.findall(r'(?s)<a[^>]+href="[^"]*ADID=(\d+)[^"]*"[^>]*>(.*?)</a>', open(SNOHOMISH / "index.html", encoding="utf-8", errors="replace").read())}
    out = []
    for f in sorted((SNOHOMISH / "pages").glob("*.html")):
        s = open(f, encoding="utf-8", errors="replace").read()
        k = s.find("Validation Requirements")
        if k < 0 or "Canvass" in names.get(f.stem, ""):
            continue
        for tr in re.findall(r"(?s)<tr.*?</tr>", s[s.rfind("<table", 0, k):s.find("</table>", k)]):
            c = [plain(x) for x in re.findall(r"(?s)<t[dh].*?</t[dh]>", tr)]
            if len(c) >= 3 and c[2] and c[0].lower() != "entity":
                out.append(dict(day=_day(names[f.stem]), county="Snohomish", who=c[0].replace("Lynwood", "Lynnwood"), what=c[1], need=c[2], ref=f"Snohomish County archive page {f.stem}"))
    return out


NEED = re.compile(r"(?i)^\W*(simple majority|(requires |at least )?[\d,]+ (total|yes) votes.*|.*\b60 ?% (favorable )?(majority|margin).*)$")
STARTS = re.compile(r"(?i)^\W*(city|town|fire|valley|east pierce|pierce county|school|metropolitan|key pen|peninsula|proposed|gig harbor|yelm|auburn|franklin|sound|public|hospital|\w+ school)")


def _pierce_pdf(f) -> list[dict]:
    import pdfplumber
    out = []
    with pdfplumber.open(f) as p:
        first = plain(p.pages[0].extract_text())
        day = _day(first)
        if not re.search(r"(?i)required|to pass|simple majority", first):
            return []
        for q in p.pages:                                                     # to 2016: a ruled table of district, description, requirement
            for t in q.extract_tables():
                for r in t:
                    c = [plain(x) for x in r if plain(x)]
                    if len(c) >= 3 and re.search(r"(?i)simple|majority|yes|votes|60", c[-1]) and not re.match(r"(?i)required|state of wash", c[0]):
                        out.append(dict(day=day, who=c[0], what=" ".join(c[1:-1]), need=c[-1]))
        if out:
            return [r | dict(county="Pierce", ref=f"Pierce County document {f.stem[5:]}") for r in out]
        who, block = "", []
        for q in p.pages:                                                     # 2016 to 2018: a plain list, in the left half of the page or across it
            half = q.crop((0, 0, q.width * 0.53, q.height)) if "at-a-Glance" in first or "at‐a‐Glance" in (p.pages[0].extract_text() or "") else q
            for line in (half.extract_text() or "").split("\n"):
                line = re.sub(r"^[\s•o*]+(?=[A-Z\d])", "", plain(line))
                if re.match(r"(?i)local special elections|special elections?\b|propositions:|release schedule", line):
                    block = []
                elif NEED.match(line):
                    words = " ".join(block)
                    m = re.search(r"(?i)[\s\-]*\b(prop(osition)?s?\.? ?(no\.)? ?\d+|(?<= - )(?=\w))", words)
                    head = words[:m.start()].strip(" -") if m else words
                    who = head if head and m else (who if re.match(r"(?i)prop", words) else head)
                    if who and not re.search(r"(?i)initiative \d|advisory vote \d|state measures|charter amendments", words):
                        out.append(dict(day=day, who=who, what=words[m.start():].strip(" -") if m else words, need=line))
                    block = []
                elif not line.startswith("("):
                    block = [line] if STARTS.match(line) and not re.match(r"(?i)\W*prop", line) else block + [line]
    if "February 13, 2018" in first or not day:
        day = _day(first) or day
    return [r | dict(county="Pierce", ref=f"Pierce County document {f.stem[5:]}") for r in out]


def pierce() -> list[dict]:
    """Reading the PDFs takes a minute, so the result is kept beside them."""
    done = PIERCE / "requirements.json"
    if not done.exists():
        out = [r for f in sorted((PIERCE / "docs").glob("*.pdf")) if f.stem < "2019" and f.stat().st_size < 3e6 for r in _pierce_pdf(f)]
        json.dump(out, open(done, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    return json.load(open(done, encoding="utf-8"))


ASKED = re.compile(r"(simple majority|(?:[\d,]+ (?:total )?votes?,? (?:plus|and) (?:an? )?)?60 ?% ?(?:favorable )?majority)(?: (?:needed|required) to pass)?", re.I)
PANELS = {"2024_135859": (0, [(.335, .68)]), "2025_143173": (0, [(.335, .68)]), "2025_145194": (0, [(.335, .68)]), "2026_156071": (0, [(.335, .68)]),
          "2024_137975": (1, [(0, .5)]), "2024_140125": (1, [(0, .5), (.5, 1)])}          # sheets printed in columns: page and where the columns lie
WHO = r"(?i)\W*(city|town|fire|valley|(east|west|central|south) pierce|graham|orting|yelm|auburn|sumner|puyallup|eatonville|clover|carbonado|metro|parks?|pierce|tacoma|steilacoom|school|public)"


def _panel(f) -> str:
    """The text of one sheet, column by column."""
    if f.stem not in PANELS:
        return subprocess.run(["pdftotext", str(f), "-"], capture_output=True, text=True).stdout
    import pdfplumber
    page, columns = PANELS[f.stem]
    with pdfplumber.open(f) as p:
        q = p.pages[page]
        top = min(w["top"] for w in q.extract_words() if re.match(r"(?i)special|BALLOT", w["text"]) and w["top"] > q.height * .3) if page else 0
        return "ON THE BALLOT\n" + "\n".join(q.crop((a * q.width, top, b * q.width, q.height)).extract_text() or "" for a, b in columns)


def glance() -> list[dict]:
    """Pierce County's "Election at a Glance" sheets since 2019, in the four layouts it has used."""
    out = []
    for f in sorted((PIERCE / "docs").glob("*.pdf")):
        if f.stem < "2019" or f.stat().st_size > 5e6:
            continue
        raw = _panel(f)
        k = raw.find("ON THE BALLOT")
        front = subprocess.run(["pdftotext", str(f), "-"], capture_output=True, text=True).stdout
        dates = [d for d in re.findall(r"[A-Z]{3,9} \d{1,2}, 20\d\d", raw[max(k, 0):] + front) if d[-4:] == f.stem[:4] and _day(d.title())]
        if not dates:                                                         # some sheets give the day without the year
            dates = [f"{m} {d}, {f.stem[:4]}" for m, d in re.findall(r"\b(FEBRUARY|MARCH|APRIL|AUGUST|NOVEMBER) (\d{1,2})\b", front)]
        if k < 0 or not dates or not ASKED.search(raw[k:]):
            continue
        day, rows = _day(dates[-1].title() if f.stem in PANELS else dates[0].title()), []
        lines = [plain(x).strip(" \u2022") for x in raw[k:].split("\n")[1:]]
        lines = [x for x in lines if x and not re.match(r"(?i)visit pierce", x)]
        if sum("....." in x for x in lines) > 1:                              # who ........ requirement, with the subject on the next lines
            for i, x in enumerate(lines):
                if "....." in x:
                    who, need = (y.strip(" .") for y in re.split(r"\.{5}[. ]*", x, maxsplit=1))
                    if re.match(r"(?i)of |school district\W*$|parks?\b|& ", who):       # large capitals break the name over two lines
                        who = f"{lines[i - 1]} {who}"
                        if rows and rows[-1]["what"].endswith(lines[i - 1]):
                            rows[-1]["what"] = rows[-1]["what"][:-len(lines[i - 1])].strip()
                    rows.append(dict(who=who, what="", need=need))
                elif rows and not rows[-1]["need"]:
                    rows[-1]["need"] = x
                elif rows:
                    rows[-1]["what"] = f"{rows[-1]['what']} {x}".strip()
        elif f.stem in PANELS or "Prop 1 - " in raw:                          # a name on its own line, then the subject, then the requirement
            who, block = "", []
            for x in lines:
                m = ASKED.search(x)
                if not m:
                    block.append(x)
                    continue
                block = [y for y in [*block, x[:m.start()].strip(" -")] if y]
                heads = [i for i, y in enumerate(block) if re.match(WHO, y) and not re.match(r"(?i)prop|charter|school districts?$|park and rec\w+ fac", y)]
                if heads:
                    who, block = block[heads[0]], block[heads[0] + 1:]
                if who and (heads or block):
                    rows.append(dict(who=who, what=" ".join(block), need=m.group(0)))
                block = []
        else:                                                                 # who - what, requirement; or who, then a line per proposition
            words, a, who = " ".join(lines), 0, ""
            for m in ASKED.finditer(words):
                c = re.sub(r"(?i)^.*(special elections?|school districts|cities (&|and) towns)\W+", "", words[a:m.start()]).strip(" -.")
                a = m.end()
                cut = re.search(r"(?i)\W+(?=prop(osition)?\b)| - | (?=(multi|single)-? ?year)", c)
                if cut and cut.start() == 0 or re.match(r"(?i)prop", c):
                    what = c
                else:
                    who, what = (c[:cut.start()], c[cut.end():]) if cut else (c, c)
                rows.append(dict(who=who, what=what, need=m.group(0)))
        out += [r | dict(who=re.sub(r"(?i)\bfpd\b", "Fire District", r["who"]), day=day, county="Pierce", ref=f"Pierce County document {f.stem[5:]}") for r in rows]
    return [r for r in out if len(r["who"]) < 90]


def lists() -> pd.DataFrame:
    """Both counties' lists: day, county, who, what, need (words), share, votes (least number of votes), yes (least number of yes votes)."""
    d = pd.DataFrame(pierce() + glance() + snohomish())
    d["who"] = d["who"].str.replace(r"\(?\d{3}\)? ?\d{3}-\d{2,4}\*?|\(\d{3}\)|\d{3}-\d\d$", "", regex=True).str.strip(" *")
    d["share"] = d["need"].map(share)
    d.loc[(d["who"] + " " + d["what"]).str.contains("advisory", case=False), "share"] = 0.0
    d["votes"], d["yes"] = zip(*d["need"].map(least))
    d["number"] = [(re.search(r"(?i)\b(?:prop\w*|amendment|vote)\.? ?(?:No\.?)? ?(\d+|[A-C]\b)", f"{a} {b[:160]}") or [None, ""])[1] for a, b in zip(d["who"], d["what"])]
    return d.reset_index(drop=True)
