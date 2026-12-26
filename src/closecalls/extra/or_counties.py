"""Local ballot measures in five Oregon counties: Benton, Clackamas, Marion, Washington and Yamhill, 1989 to 2026.

Origin. Each county clerk puts the results of past elections on the county's web site: Benton since May 1990, Clackamas since March 1995,
Marion since November 1989, Washington since March 1998, Yamhill since March 2004. or_counties_files.csv lists every report with its address.
The study has school bonds and levies from Oregon (or_osba); city, county, fire, library, park and road votes are new.
Closed to programs: Multnomah, Linn, Douglas, Jackson, Lane; not reachable: Deschutes, Polk.

How the counts are read. A measure number such as 3-517 begins with the number of the county where it was filed. read_reports() finds each number with
its yes and no count in reports that hold text. Scans were read by eye (or_counties_by_eye.csv, which goes before the program's reading; it also
holds the official recount of Happy Valley's levy 3-462 of 2014). A city or district that lies in two counties has votes in both reports under one
number: load() adds them.

Labels. or_counties_labels.csv gives every measure a place, a title, a kind and, where found, an amount. They come from the voters' pamphlets, the
counties' lists of measures and the headings in the reports. Its column leave_out says why a measure is not used: other counties voted too and
were not read, an advisory vote, a recall, only a small area voted, subject not known.
Kinds. A vote that lets a government borrow is a bond, whatever pays it back. A fee that every household or car owner pays for roads, police or
libraries is another tax; a fee that only users pay is not. A new district that comes with a tax rate is a property tax.
New or renewal. A levy is a renewal where the ballot, the pamphlet or the official notice says that it renews, continues or replaces an earlier one,
also at a higher rate, or where an earlier levy of the same place for the same purpose, of known length and in force, ends just before it. The
column renewal_from names the evidence. A levy on top of a running one is new, and so is one that comes back after a gap. Else it is "unknown".

Threshold. More than half (Oregon Constitution, Article II section 1 and Article IV section 1). From 5 December 1996 to 3 December 2008 a new local
property tax or a bond paid from property taxes also needed half of the registered voters to vote, unless the day was a general election of an even
year; since then this holds only outside May and November (Article XI section 11(8) and 11k, https://www.oregonlegislature.gov/bills_laws/Pages/OrConst.aspx).
Where turnout was below half, or is not known, the vote says nothing about the majority: the title says so, the kind becomes "other" and the result
stays empty, for winners and losers alike, so that the checks leave the vote out. A county's bare word "Pass" does not prove the turnout.

Limits. The reports of Clackamas from March 1995 to May 1999 and five others are headed "unofficial"; the file list and source_ref say so. The counts of a scan are as good as
the eye that read them. Many old headings are too short to tell a new levy from a renewal.
"""
from __future__ import annotations

import html
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

from ..schema import computed_result
from . import web
from .common import save_extra

SOURCE = "or_counties"
RAW = web.DIR / SOURCE
HERE = Path(__file__).parent
FIPS = {"Benton": "41003", "Clackamas": "41005", "Marion": "41047", "Washington": "41067", "Yamhill": "41071"}
HOME = {"2", "3", "24", "34", "36"}            # measures filed in the five counties; the others were mostly voted on elsewhere
NUMBER = re.compile(r"(?<![\d/.])(?<!\d-)0?(\d{1,2})[-–]0?(\d{1,3})[A-Z]?(?!\d|/|-\d|\.\d)")
OPTION = re.compile(r"^(?P<lead>.*?)\b(?P<word>YES|Yes|yes|NO|No|no)\b(?P<rest>(?![. ]*\d+-\d)[ .:_]*[\d,]+.*)$")
CLUTTER = re.compile(r"\bVOTES +PERCENT\b|#/(PCT|RPT)\s+[\d,]+|%/RPT\s+[\d.]+|\(No\. to vote for \d+\)|\(?\bvote for:? *(1|one)\b\)?|"
                     r"\(with [\d,]+ of [\d,]+ precincts counted\)|\brun (date|time)\W*[\d/: ]+[ap]?\.?m?\.?", re.I)
COUNT_LINE = re.compile(r"[\d,]+ +\d*\.\d+ ?%?$")
# school districts that closed in the 1990s: without a J in their number they lay in one county, so its report shows every vote
CLOSED = {"Aumsville SD 11", "Brooks SD 31", "Buena Crest SD 134", "Cloverdale SD 144", "Cottrell SD 107", "Eldriedge SD 60", "Gervais SD 76",
          "North Howell SD 51", "North Santiam SD 126", "Sandy UHS 2", "Silver Crest SD 93", "Sublimity SD 7", "Turner SD 79", "Victor Point SD 42"}
REACH = 22                                     # lines after its number within which a measure's two counts must stand


# ------------------------------------------------------------------ the reports as lines of text
def pdf_text(path: Path, *args: str) -> str:
    return subprocess.run(["pdftotext", "-layout", *args, str(path), "-"], capture_output=True, text=True, errors="replace").stdout


def printed_page(path: Path) -> str:
    """Printouts of web pages whose left side repeats the list of contests: only what stands to the right of it."""
    boxes = subprocess.run(["pdftotext", "-bbox", str(path), "-"], capture_output=True, text=True).stdout
    left = [float(x) for x in re.findall(r'xMin="([\d.]+)"[^>]*>Completed</word>', boxes) if float(x) > 120]
    if not left:
        return pdf_text(path)
    x = int(min(left)) - 3
    return pdf_text(path, "-x", str(x), "-y", "0", "-W", str(620 - x), "-H", "900")


def web_page(path: Path) -> str:
    """A saved web page as lines, one per table row or paragraph."""
    t = path.read_text(encoding="utf8", errors="replace")
    t = re.sub(r"<(script|style|nav|footer).*?</\1>", " ", t, flags=re.S | re.I)
    if "<table" in t.lower():
        t = re.sub(r"\s+", " ", t)
    t = re.sub(r"</t[dh]>", "   ", t, flags=re.I)
    t = re.sub(r"</(p|div|tr|h\d|li|table)>|<br ?/?>", "\n", t, flags=re.I)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t)).replace("\xa0", " ").replace("\u200b", "")
    # some pages keep a whole list in one paragraph: a new line before each option and after each percentage
    t = re.sub(r" (?=(Yes|YES|No|NO)\b[. ]{8,})", "\n", t)
    return re.sub(r"((?:[. ]{4,}|\. )[\d,]+ +\d*\.\d\d) +(?=\S)", r"\1\n\n", t)


def unfold(page: str) -> list[str]:
    """Lines of a page; where it is printed in two columns, first the left one and then the right one."""
    lines = [l.rstrip() for l in page.split("\n")]
    head = next((l for l in lines if re.search(r"VOTES +PERCENT.*VOTES +PERCENT", l)), None)
    if head is None:
        return lines
    size, first = max(map(len, lines)), head.index("PERCENT") + 7
    used = [sum(len(l) > c and l[c] != " " for l in lines[3:]) for c in range(size)]
    # the gutter: the emptiest column to the right of the first percentages
    cut = min(range(first, min(first + 30, size)), key=lambda c: (used[c] + used[c - 1], c))
    return [l[:cut] for l in lines] + [""] + [l[cut:] for l in lines]


# ------------------------------------------------------------------ votes by measure number
def total(rest: str) -> int:
    """The last count of a line: reports with a column per way of voting print the total last."""
    return int(re.findall(r"(?<![\d.,])\d[\d,]*(?![\d.,]*\.\d|[\d,.]* ?%)", rest)[-1].replace(",", ""))


def numbered(text: str) -> list[tuple[str, int, int]]:
    """Every measure number followed by a yes and a no count, in either order."""
    out, current = [], None
    for line in (CLUTTER.sub(" ", l).strip() for page in text.split("\f") for l in [*unfold(page), ""]):
        option = OPTION.match(line)
        if option and re.search(r"[A-Za-z]{3}", re.sub("(?i)measure", "", option["lead"])):
            option = None                      # "no" inside a sentence
        m = None if option or COUNT_LINE.search(line) else NUMBER.search(line)
        if m and int(m[1]) <= 36 and int(m[2]):
            current = {"number": f"{int(m[1])}-{int(m[2])}", "left": REACH}
        elif current and option and re.search(r"(?<![\d.,])\d[\d,]*(?![\d.,]*\.\d|[\d,.]* ?%)", option["rest"]):
            current.setdefault(option["word"].lower(), total(option["rest"]))
            if {"yes", "no"} <= set(current):
                out.append((current["number"], current["yes"], current["no"]))
                current = None
        if current:
            current["left"] -= 1
            current = current if current["left"] else None
    return out


def numbered_table(path: Path) -> list[tuple[str, int, int]]:
    """Pages of 2000 to 2003: a block of table rows whose first cells, read downwards, hold the words and the options."""
    text = path.read_text(encoding="utf8", errors="replace")
    rows = [[re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", c)).replace("\xa0", " ")).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S | re.I)]
            for r in re.findall(r"<tr[^>]*>(.*?)</tr>", text, re.S | re.I)]
    out, number, votes = [], "", {}
    for cells in filter(any, rows):
        m = re.search(r"\bM(?:ea|eas|easure)?\.? ?0?(\d{1,2})-0?(\d{1,3})\b", cells[0])
        if m:
            number, votes = f"{int(m[1])}-{int(m[2])}", {}
        option = next((o[1] for c in cells if (o := re.search(r"\b(YES|NO)$", c))), None)
        figures = [c for c in cells[1:] if re.fullmatch(r"[\d,]+", c)]
        if number and option and figures:
            votes.setdefault(option, int(figures[0].replace(",", "")))
            if len(votes) == 2:
                out.append((number, votes["YES"], votes["NO"]))
                number, votes = "", {}
    return out


READERS = {"text": lambda f: numbered(pdf_text(f)), "print": lambda f: numbered(printed_page(f)), "page": lambda f: numbered(web_page(f)),
           "plain": lambda f: numbered(f.read_text(encoding="latin-1")), "table": numbered_table}


def read_reports() -> pd.DataFrame:
    """Votes by county, day and measure number. Counts read by eye replace those of the reader."""
    files = pd.read_csv(HERE / "or_counties_files.csv", dtype=str)
    rows = [(f.county, f.date, number, yes, no, f.file, "") for f in files.itertuples() if f.kind != "scan"
            for number, yes, no in READERS[f.kind](RAW / f.county / f.file)]
    read = pd.DataFrame(rows, columns=["county", "date", "number", "yes", "no", "file", "also"])
    eye = pd.read_csv(HERE / "or_counties_by_eye.csv", dtype=str).fillna("").astype({"yes": int, "no": int})
    key = ["county", "date", "number"]
    read = read[~pd.MultiIndex.from_frame(read[key]).isin(pd.MultiIndex.from_frame(eye[key]))]
    # one number can stand for two votes (the city and the land to be joined) or in two reports of one day: the larger is kept
    read = read.assign(cast=read["yes"] + read["no"]).sort_values("cast", ascending=False, kind="stable").drop_duplicates(key).drop(columns="cast")
    return pd.concat([read, eye[read.columns]], ignore_index=True)


def fetch() -> None:
    for f in pd.read_csv(HERE / "or_counties_files.csv", dtype=str).itertuples():
        web.get(f.url, RAW / f.county / f.file)


# ------------------------------------------------------------------ one row per measure
def whole_measures() -> pd.DataFrame:
    """The counts of all counties read, added up by day and measure number."""
    read = read_reports()
    read = read[read["number"].str.split("-").str[0].isin(HOME)].reset_index(drop=True)
    files = pd.read_csv(HERE / "or_counties_files.csv", dtype=str).fillna("")
    old = set(files.loc[files["unofficial"].eq("yes"), "county"] + " " + files.loc[files["unofficial"].eq("yes"), "file"])
    read["ref"] = read["county"] + " " + read["file"]
    read["ref"] += read["ref"].isin(old).map({True: " (unofficial)", False: ""})
    read["covers"] = read["county"].map(FIPS) + read["also"].map(lambda c: f"|{c}" if c else "")
    return read.groupby(["date", "number"], as_index=False).agg(yes=("yes", "sum"), no=("no", "sum"), county=("county", " and ".join),
                                                              ref=("ref", " + ".join), covers=("covers", "|".join))


def load() -> pd.DataFrame:
    labels = pd.read_csv(HERE / "or_counties_labels.csv", dtype=str).fillna({"leave_out": "", "turnout_rule": "", "title": ""})
    m = whole_measures().merge(labels, on=["date", "number"], how="outer", validate="one_to_one", indicator=True)
    if not m["_merge"].eq("both").all():
        raise ValueError(f"counts without a label, or a label without counts: {m.loc[m['_merge'].ne('both'), ['date', 'number']].values.tolist()[:10]}")
    m = m[m["leave_out"].eq("")].reset_index(drop=True)
    unsure = m["turnout_rule"].isin(["below half", "not known"])
    m["title"] += m["turnout_rule"].map({"below half": " [turnout below half: fails by law]", "not known": " [turnout not known]"}).fillna("")
    m["mechanism"] = m["mechanism"].mask(unsure, "other")
    m["source"], m["state"], m["threshold"] = SOURCE, "OR", 50.0
    m["covers"] = m["covers"].mask(m["gov_name"].isin(CLOSED), "all")
    m["source_ref"] = m["date"] + " " + m["number_is"].fillna(m["number"]) + ": " + m["ref"]
    official = m["official"].map({"passed": True, "failed": False}).astype("boolean")
    m["passed"] = official.fillna(computed_result(m["yes"], m["no"], m["threshold"]).astype("boolean")).mask(unsure)
    m["passed_basis"] = official.notna().map({True: "official", False: "computed"})
    m["purpose"], m["new_or_renewal"] = m["purpose"].fillna("unknown"), m["new_or_renewal"].fillna("unknown")
    return m


if __name__ == "__main__":
    if "fetch" in sys.argv[1:]:
        fetch()
    if "build" in sys.argv[1:]:
        save_extra(SOURCE, load(), public=True)
