"""Ohio, all 88 counties: local questions with the official votes in the Secretary of State's reports, 2003-2012 and November 2018.

After an election the state used to post lists of the local questions in the whole state: taxes, bond issues, bonds combined
with taxes, other questions (income taxes, charters, zoning, energy buying groups) and liquor options. A district that spans
counties stands once, with its total, under the county where most of its voters live. November 2018 is a workbook.

Where the files come from; read this before publishing anything. The state's site turns programs away, so nothing was asked of
it. The files are copies kept by the public web archive Common Crawl, already on disk from this project's access audit.
oh_sos_files.csv gives each file's original address, the day it was copied and its place in the archive. fetch() downloads
nothing: it prints the addresses to save by hand. The output stays private until a person has approved this route.

Held, 25 elections: May 2003; March, August and November 2004; May, August and November 2005; February, May and November 2006;
February, May, August and November 2007; March and August 2008; May 2009; February and November 2010; February, May and
November 2011; March and November 2012; November 2018.
Missing: every other election (among them November 2008 and 2009, May 2010, all of 2013 to May 2018 and everything after
November 2018), and in these 25 the tax lists of November 2004 and November 2005, the bond and other questions
of May 2006, the taxes and other questions of February 2011 (10 in all), and the counties at the start of the alphabet in two
tax lists that arrived cut off: up to part of Lake County in November 2006, up to part of Clark in November 2007. What is
missing depends on the county and the election, never on the outcome. The state's index pages (ohio_sos_local_issue_file_index.csv
beside the raw files) name workbooks like that of 2018 for 2014-2017, 2019 and 2020; workbook() would read them.

Law: more than half of the votes, for every kind of question (statutes in oh_counties.py). The reports print "Majority vote
required for passage unless otherwise noted" on every page, and note otherwise once: a two-thirds vote on park land in Barberton
in May 2003. Test: the 2018 workbook prints the outcome, and all 1,648 outcomes agree with more than half.

The reports are official but typed by hand. Three tests found 63 wrong or doubtful counts (oh_sos_corrections.csv, each with
its evidence): the same votes printed for two questions, too few or too many votes for the place and the day, and other votes or
another winner in the school boards association's file (oh_osba) or in a county's own report (oh_counties). In 14, two printed
numbers had changed places, mostly those of two neighbouring lines, and one question stood in a second list with its right
votes: these 15 are put right. The other 48 are refused. Before that about 1 count in 100 was wrong and 1 winner in 250.
Misprints that no second source shows remain, mostly outside school questions.

Choices
  - A question that joins a bond issue with a levy stands in two or three lists with the same votes; it is kept once, as a bond.
    Six of May 2006 are known from the tax list only ("with a Bond Issue"); they are bonds too, without an amount.
  - Four county headings are missing in the reports (LOST_HEADING); the alphabet and the places show where the next county begins.
  - The levies of a county's boards (children, seniors, mental health, developmental disabilities) belong to the county, those of
    a township's own fire, police or road district to the township. A library that a school district votes for is a library.
  - A liquor option belongs to its precinct, so gov_name is the precinct and it is never linked to the city.
  - A replacement or substitute levy counts as a renewal. A vote to lower or repeal a tax, or to give residents a tax credit, is "other".
  - About 100 income tax questions of November 2004 ask whether a city may go on taxing the profits of S corporations. They are
    income_tax and renewal, but decide little money: leave them out by title ("S corporation") where the stakes matter.
  - Advisory questions and recalls are left out.
"""
from __future__ import annotations

import functools
import re
import subprocess
import tempfile
import zlib
from pathlib import Path

import numpy as np
import pandas as pd
from rapidfuzz import fuzz

from ..geo import ROOT
from ..schema import computed_result
from .common import save
from .oh_counties import purpose, squash
from .oh_osba import NAMES as CAREER

RAW = ROOT / "data" / "raw" / "oh_sos"
FILES = Path(__file__).with_name("oh_sos_files.csv")
CORRECTIONS = Path(__file__).with_name("oh_sos_corrections.csv")


# ---------------------------------------------------------------- 1. from PDF to text
def repair(b: bytes) -> bytes:
    """A readable PDF from one cut off at 1 MiB: every object that arrived whole, unpacked, with a new index."""
    whole, packed = {}, {}
    for m in re.finditer(rb"(?:^|[\r\n])(\d+) 0 obj\b", b):
        end = b.find(b"endobj", m.end())
        if end > 0:
            whole.setdefault(int(m[1]), b[m.end():end].strip())
    for n, o in list(whole.items()):
        if b"/ObjStm" in o[:400]:                          # several small objects packed into one
            d = zlib.decompressobj().decompress(re.sub(rb"^\r?\n", b"", o[o.find(b"stream") + 6:]))
            first = int(re.search(rb"/First (\d+)", o)[1])
            head = [int(x) for x in d[:first].split()]
            at = head[1::2] + [len(d) - first]
            packed.update({num: d[first + at[j]:first + at[j + 1]].strip() for j, num in enumerate(head[::2])})
            del whole[n]
    objects = {**packed, **whole}
    root, top = next(n for n, o in objects.items() if b"/Catalog" in o), max(objects) + 1
    out, where = bytearray(b"%PDF-1.6\n"), {}
    for n in sorted(objects):
        where[n] = len(out)
        out += b"%d 0 obj\n" % n + objects[n] + b"\nendobj\n"
    index = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % top
    for n in range(1, top):
        out += b"%010d 00000 n \n" % where[n] if n in where else b"0000000000 65535 f \n"
    return bytes(out + b"trailer\n<</Size %d/Root %d 0 R>>\nstartxref\n%d\n%%%%EOF\n" % (top, root, index))


def pages(file: str) -> list[list[str]]:
    b = (RAW / file).read_bytes()
    with tempfile.NamedTemporaryFile(suffix=".pdf") as t:
        t.write(b if b"%%EOF" in b[-2048:] else repair(b))
        t.flush()
        s = subprocess.run(["pdftotext", "-layout", t.name, "-"], capture_output=True).stdout.decode("utf8", "replace")
    return [p.replace("\u00a0", " ").split("\n") for p in s.split("\f")]


# ---------------------------------------------------------------- 2. tax, bond, combined and other questions
COUNT = r"(\d{1,3}(?:, ?\d{3})+|\d+)"
VOTES = re.compile(rf"^(.*?)\s*(?<![\d/.,$%-]){COUNT}\s+{COUNT}\s*$")
NO_VOTES = re.compile(r"^(.*?)\s{2,}(?:WITHDR[AE]WN?|REMOVED FROM BALLOT|N/A.*)\s*$|^([A-Z].{8,70}?)\s{20,}[\d,]+\s*$", re.I)
COUNTY = re.compile(r"^\s*([A-Z][A-Z .]+?) COUNTY\b(?: *\(.*\))?(?:\s*[-\u2013]?\s*(?:continued|concluded|cont\b).*)?\s*$")
HEADING = re.compile(r"Compiled by|REPORT OF |^\s*(HELD )?ON [A-Z]+ \d+, ?\d{4}|^\s*ELECTION HELD ON|Issue, Purpose and Political|"
                     r"Political Subdivision|denotes|Majority vote required|color coded|Vote Cast|\bYes\s+No\s*$", re.I)
QUESTION = re.compile(r"^\(?\s*\d*\.?\d+ *mill|^\$|^shall\b|^question\b|^a majority|^\(?\d\) |^(the|an?|to|for|replacement|renewal|additional) ", re.I)


def join(lines) -> str:
    return squash(" ".join(x for x in lines if x))


def ends(line: str) -> bool:
    return bool(re.search(r"[-?.:]\s*$", line)) and not re.search(r"\b(St|Mt|Twp|Inc|Co|Misc)\.\s*$|\([^()]*$", line)


def blocks(file: str, county: str | None, name_last: bool) -> list[dict]:
    """One block per question: its county, the text before the votes, the lines up to the next votes. `pre` holds what
    stands between a county's heading and its first votes. `county` is where a cut-off report begins."""
    out, pre = [], []
    body = pre
    for page, lines in enumerate(pages(file), 1):
        top = next((i for i, l in enumerate(lines) if l.strip()), 0)
        for i, line in enumerate(lines):
            if not line.strip() or (HEADING.search(line) and (i < top + 14 or "denotes" in line)):
                continue
            m = COUNTY.match(line)
            if m:
                if (c := join([m[1]]).title()) != county:
                    county, pre = c, []
                    body = pre
                continue
            if county is None:
                continue
            m, gone = VOTES.match(line), NO_VOTES.match(line)
            if m or gone or (name_last and re.match(r"\s*PROPOSED [A-Z ]+$", line)):
                yes, no = [int(re.sub("[, ]", "", x)) for x in m.groups()[1:]] if m else (None, None)
                first = (m[1] if m else gone and (gone[1] or gone[2]) or line).replace("((", "(")
                body = []
                out.append(dict(page=page, county=county, yes=yes, no=no, first=first.strip(), pre=pre, body=body))
                pre = []
            else:
                body.append(line.strip())
    return out


def questions(file: str, layout: str, county: str | None) -> list[dict]:
    """adds `name` (whose question) and `what` (its text) to every block"""
    out = blocks(file, county, layout == "name last")
    for i, r in enumerate(out):
        b, t = r["body"], lambda: join(name)
        if layout == "name last":                          # 2003 and March 2004: the votes stand on the first line, the name on the last
            last = max([j for j, l in enumerate(b) if ends(l)], default=-1)
            while len(b) - last > 2 and (re.match(r"[a-z&]", b[last + 1]) or QUESTION.match(b[last + 1])):
                last += 1
            r.update(name=join(b[last + 1:]), what=join(r["pre"] + [r["first"]] + b[:last + 1]))
            continue
        if r["pre"] and re.match(r"[\d.]+ mill", r["first"]):    # the votes stand beside the rate, not beside the name
            r["pre"], r["first"], r["body"] = [], join(r["pre"]), [r["first"]] + b
            b = r["body"]
        name = [r["first"]]
        if not re.match("[A-Z0-9]", t()) or t().count(")") > t().count("("):          # the name began on the line before the votes
            before = out[i - 1]["body"] if i and out[i - 1]["county"] == r["county"] else []
            if r["pre"]:
                name = r["pre"] + name
            elif before and not ends(before[-1]):
                name.insert(0, before.pop())
        while b and (not t() or t().count("(") > t().count(")") or re.match(r"\((?! *\d)", b[0]) or re.search(r"[,&-]$", t())):
            if QUESTION.match(b[0]) and t() and t().count("(") <= t().count(")"):
                break
            name.append(b.pop(0))                          # ... or goes on after them
        r["name"] = t()
    for i, r in enumerate(out):
        r.setdefault("what", join(r["body"]))
        if not r["name"] and i + 1 < len(out) and (r["yes"], r["no"]) == (out[i + 1]["yes"], out[i + 1]["no"]):
            r["name"] = out[i + 1]["name"]                 # a bond question printed in two parts, with the votes twice and the name once
    return out


# ---------------------------------------------------------------- 3. whose question it is
SPELLING = [  # slips in the reports, and places the government list spells another way: (pattern, county or None, name)
    (r"^Hamiton\b", None, "Hamilton"), (r"^Aurburn\b", None, "Auburn"), (r"^Plesant\b", None, "Pleasant"), (r"^Someford\b", None, "Somerford"),
    (r"^Frankiln\b", None, "Franklin"), (r"^Lennox\b", None, "Lenox"), (r"^Harden County", None, "Hardin County"), (r"^Swancreek\b", None, "Swan Creek"),
    (r"^Shortcreek\b", None, "Short Creek"), (r"^LaGrange Township", None, "La Grange Township"), (r"^Charleston\b", "Portage", "Charlestown"),
    (r"^Sugar ?creek Township", "Allen|Putnam|Tuscarawas|Wayne", "Sugar Creek Township"), (r"^Gloria Glens$", None, "Gloria Glens Park"),
    (r"^New Matamoras$", None, "Matamoras"), (r"^Buckeye$", "Licking", "Buckeye Lake"), (r"^Loudonville-Perry ", None, "Loudonville-Perrysville "),
    (r"^Uniontown Police District", "Stark", "Lake Township"), (r"^Mental Health and Recovery Services$", "Lucas", "Lucas County"),
    (r"^Vermilion Township", "Ashland", "Vermillion Township"), (r"^Vermillion Township", "Erie", "Vermilion Township"), (r"^Lakewood$", "Logan", "Lakeview"),
    (r"^Plain Local", "Franklin", "New Albany-Plain Local"), (r"^Salesville$", "Guernsey", "Salesville Village"), (r"^Monroe County$", "Mercer", "Mercer County"),
    (r"^Blackcreek\b", None, "Black Creek"), (r"^Saltlick\b", None, "Salt Lick"), (r"^Corning [AB]$", "Perry", "Corning"),
    (r"^Hilliard Township", "Knox", "Hilliar Township"), (r"^Union City$", "Montgomery", "Union"), (r"^Lancaster City Parks$", "Fairfield", "Lancaster"),
    (r"^Indian Hill( Village)?$", "Hamilton", "City of The Village of Indian Hill")]
LOST_HEADING = {  # the line naming the next county is missing in the report: (date, report, county above) -> (first place after the gap, its county)
    ("2005-11-08", "other", "Delaware"): ("Groton", "Erie"), ("2006-05-02", "tax", "Brown"): ("Lemon", "Butler"),
    ("2007-11-06", "tax", "Scioto"): ("Bettsville", "Seneca"), ("2011-11-08", "tax", "Pickaway"): ("Benton", "Pike")}
CENTERS = [  # career centers under the legal name of their joint vocational school district
    (r"^Apollo", "Apollo JVSD"), (r"^Vantage", "Vantage JVSD"), (r"^Medina County", "Medina County JVSD"), (r"^Columbiana( County)? Career", "Columbiana County JVSD"),
    (r"^(C-TEC|Career & Technology Education)", "Licking County JVSD"), (r"^Mid[- ]East", "Mid-East Ohio JVSD"), (r"^Miami Valley", "Miami Valley Career Tech JVSD"),
    (r"^Cuyahoga Valley", "Cuyahoga Valley JVSD"), (r"^Scioto County", "Scioto County JVSD"), (r"^Auburn", "Auburn JVSD"), (r"^Great Oaks", "Great Oaks Inst of Technology")]
FULL_NAME = r"^(Union|Grove|Junction|Plain|Pleasant|Quaker|Beach) City$|^(Bay|Mayfield|Indian Hill) Village$"          # part of the name, not the kind of place
SPECIAL = [(r"transit|transportation", "transit"), (r"port authority", "port"), (r"community college|state college", "community_college"), (r"librar", "library"),
           (r"cemeter|memorial park$", "cemetery"), (r"parks?\b|recreation|olander|natatorium", "park"), (r"road district", "road"), (r"police|soil", "other"),
           (r"fire|ambulance|\bems\b|rescue|emergency|medical district", "fire"), (r"hospital", "hospital"), (r"water|sewer|conservancy", "water_sewer")]
SCHOOL = re.compile(r"Schol|School|Local District$|\bLSD\b|\bCSD\b|\bEVSD\b|\bJVSD\b|Vocational|\bCareer|\bVSD\b")
BOARD = re.compile(  # agencies of a county, whose levies are the county's
    r"^(?!Four|Tri|Joint|Clinton-|Marion-)((?:Van )?[A-Z]\w+) (?:County|Co\.?)\b.*(\bBo?a?r?d\b|BODD|MR.?DD|Retard|Disabilit|Child|Senior|Aging|Older|Sheriff|"
    r"Jail|Home|Hospital|ADAMH|Alcohol|Mental|Human Services|COSI|Center|Program|Hills|Marca|EMS|Fairview|Historical|Extension|Tubercul|Clinic|Job (&|and) Family)", re.I)
PLACE = r"(?:Township|Twp|City|Village|County|District|LSD|CSD|E?VSD|JVSD|Schools?|Library|Authority|Center|Municipality)\b"


def subject(raw: str) -> tuple[str, str]:
    """'Proposed Municipal Income Tax - Polk Village' -> heading and place"""
    parts = re.split(r"\s+[-\u2013]+\s*|\s*[-\u2013]+\s+|(?<=\))\s*[-\u2013]+", raw)
    for i, part in enumerate(parts):
        if i and re.search(PLACE, part):
            return " - ".join(parts[:i]), " - ".join(parts[i:])
    if re.search(PLACE, parts[0]) and not re.match("Propos|Referendum|Advisory|Recall|Adoption", raw):
        return "", raw                                     # only the name of a school district
    m = re.match(r"(.*(?:\)|\bPlan|\bTax|\bOrdinance|\bAmendment|\d)) ([A-Z][a-z].*)$", raw)
    if m and re.search(PLACE, m[2]):
        return m[1], m[2]
    return (" - ".join(parts[:-1]), parts[-1]) if len(parts) > 1 else (raw, "")


def place_name(raw: str) -> str:
    """the name without counties, companions and other remarks"""
    s = re.split(r"\$ ?\d", raw)[0]
    while (t := re.sub(r"\([^()]*\)", " ", s)) != s:
        s = t
    s = squash(re.sub(r"[()]", " ", s))
    s = re.sub(r"\s*[-\u2013]*\s*(?:(?:\d|Two|a|an)\s+)?\b(Bond Issues?|Income Tax|Property Tax|Tax Levy|CONVERSION LEVY|with a? ?(tax|bond)).*$", "", s, flags=re.I)
    s = re.sub(r"\b(Towns?s?hip|TOWNSHIP|township|Twp)\b\.?", "Township", s)
    s = re.sub(r",\s*(in)?corporated & unincorporated areas?$|,? unincorporated areas?$", "", s)
    s = re.sub(r"\b(village|city|fire|district)\b", lambda m: m[1].title(), s)
    return squash(re.sub(r" ?,(?=\S| )", ", ", s)).strip(" -,;")


def school(s: str) -> str:
    """'Buckeye Central LSD' -> 'Buckeye Central Local'"""
    for pat, to in [(r"\bDis\w*ct\b", "District"), (r"\bL\.?S\.?D\b\.?", "Local"), (r"\bE\.?V\.?S\.?D\b\.?", "Exempted Village"), (r"\bC\.?S\.?D\b\.?", "City"),
                    (r"\b(Joint )?Vocational (School( District)?|S\.? ?D\.?)(?!\w)|\bVSD\b", "JVSD"), (r"\b(Public )?Scho+ls?( District)?\b|\bS ?D\b|\bDistrict$", " "),
                    (r"\bExempted JVSD\b", "Exempted Village"), (r"\bVillage Exempted\b|\bExempt(ed)?( Village)?\b", "Exempted Village"), (r"\bCo\.", "County"), (r"\bLOCAL\b", "Local"), (r"-? I+$", "")]:
        s = re.sub(pat, to, s, flags=re.I if pat != r"\bCo\." else 0)
    s = squash(s).strip(" -,")
    if re.search(r"JVSD|Career|C-TEC", s):
        s = next((n for p, n in CENTERS if re.search(p, s)), CAREER.get(s, s))
    return s


@functools.cache
def listed() -> dict:
    """places of the federal list by county and name without spaces: 'Saltcreek Township' is 'Salt Creek' in Hocking County, 'Saltcreek' in Pickaway"""
    g = pd.read_parquet(ROOT / "data" / "interim" / "govs.parquet", columns=["state", "kind", "name", "county"])
    g = g[(g["state"] == "OH") & g["kind"].isin(["municipality", "township"]) & g["name"].str.contains(r"^(?:CITY|VILLAGE|TOWNSHIP) OF ")]
    names = g["name"].str.replace(r"^(?:CITY|VILLAGE|TOWNSHIP) OF ", "", regex=True)
    return {(k, c.upper(), re.sub("[^A-Z]", "", n)): n.title() for k, c, n in zip(g["kind"], g["county"], names)}


def as_listed(name: str, gov_type: str, county: str) -> str:
    bare = re.sub(" Township$", "", name)
    found = listed().get((gov_type, county.upper(), re.sub("[^A-Z]", "", bare.upper())))
    if not found or found.upper() == bare.upper():
        return name
    return found + name[len(bare):]


def spelled(s: str, county: str) -> str:
    for pat, where, to in SPELLING:
        if where is None or county in where.split("|"):
            s = re.sub(pat, to, s)
    return s


def whose(raw: str, county: str) -> tuple[str, str, str | None]:
    """government, its type, kind of special district"""
    if "Put-In-Bay" in raw and re.search(r"\bonly\b", raw):    # the islands of the township vote on their own levies
        return "Put-In-Bay Township, " + squash(re.sub(r".*(?:\(|- )(.*?) only.*", r"\1", raw)), "special_district", "other"
    name, gov_type, kind = sort_out(spelled(place_name(raw), county), county)
    return as_listed(spelled(name, county), gov_type, county), gov_type, kind


def library(raw: str, what: str) -> str | None:
    """the library a school district votes for: a separate board, which gets the money"""
    if re.search(r"Librar", raw) or re.search(r"[A-Z][\w.]+ (?:[A-Z][\w.]+ )*Librar|of the library", what):
        m = re.search(r"(?:(?<=\()|(?<=the )|(?<=of )|(?<=for ))((?:(?!The |For )[A-Z][\w.'&-]*\s+)+Librar(?:y|ies)\b(?: (?:Association|District) (?:of [A-Z]\w+)?)?)", raw + " | " + what)
        return m[1].strip() if m and m[1] != "Public Library" else re.split(r" (?:City|Local|Exempted|Village|School)", place_name(raw))[0] + " Public Library"
    return None


def sort_out(s: str, county: str) -> tuple[str, str, str | None]:
    if re.search(r"\b(Board|Bd)\.? of .* of [A-Z]\w+ County$|^(Hope Services|Marion Board of (Mental|Devel)|Elderly United)|\bCOSI\b", s):
        return f"{county} County", "county", None
    if re.fullmatch(r"(?:Van )?[A-Z]\w+ County", s):
        return s, "county", None
    m = re.fullmatch(r"([A-Z][\w. '-]*?),? (Township|City|Village) of(?: .*)?|([A-Z][\w. '-]*?), (Township|City|Village)", s)
    if m:
        name, kind = m[1] or m[3], m[2] or m[4]
        return (f"{name} Township", "township", None) if kind == "Township" else (name, "municipality", None)
    if re.fullmatch(r"[A-Z][\w.'-]+(?: [A-Z][\w.'-]+){0,2} Township", s):
        return s, "township", None
    if re.search(r"School Financing District|Educational Service", s):
        return s, "special_district", "other"
    if SCHOOL.search(s) and not re.search(r"Librar|MR.?DD|Marca", s):
        return school(s), "school_district", None
    m = re.search(r"^.*?(?:School District|City|Village|Local School) ?(?:-|for|for the|)(?: the)? ((?:Bell|Port|Del|Kirt|Way|Pub)\w*.*Library.*)$", s)
    if m:                                                  # a school district or city votes for its library
        return m[1] if not m[1].startswith("Public") else re.split(r" (?:City|Local|Village)", s)[0] + " " + m[1], "special_district", "library"
    if re.search(r"Librar", s) or re.search(r"Health (District|Department)|Board of Health", s):
        return s, "special_district", "library" if "Librar" in s else "other"
    m = BOARD.match(s)
    if m and not re.search(r"Park|Fire|Ambulance|Medical District", s):
        return f"{m[1]} County", "county", None
    m = re.fullmatch(r"((?!Rural|Tri |Twin |East Musk|West Musk|The |Russia Fire)[A-Z][\w. ']*?) Township,?"
                     r"(?: (?:& \1 Village|& Village|I+|(?:- )?District(?: \d)?|- (?!Joint).*|.*(?:Fire|Police|Road|Ambulance|Waste|Waste Disposal) (?:District|Dept)\b.*))?", s)
    if m and not re.search(r"Joint|Union Cemetery", s):    # also a township's own fire, police or road district
        return f"{m[1]} Township", "township", None
    m = re.fullmatch(r"([A-Z][\w. '/-]+?) (City|Village|Municipality)", s)
    if m:
        return s if re.search(FULL_NAME, s) else m[1], "municipality", None
    if re.fullmatch(r"[A-Z][\w.'-]+(?: [A-Z][\w.'-]+){0,2}", s) and not re.search(r"District|Board|System|ADAMH|Authority|Services|Department|Cemeter|Metro ?[Pp]arks|College", s):
        return s, "municipality", None                     # 'Huber Heights'
    return s, "special_district", next((k for p, k in SPECIAL if re.search(p, s, re.I)), "other")


# ---------------------------------------------------------------- 4. what is asked
def mechanism(kind: str, head: str, text: str) -> str:
    """kind: which report; head: 'Proposed Zoning Amendment'; text: the question"""
    if kind == "bond" or (kind == "combined" and re.search(r"bond|^combo|\$ ?[\d,]{7,} ?\([\d.]+ mills?\) for [23]\d years", head + text, re.I)):
        return "bond"                                      # only bonds run for 20 years and more
    if kind == "combined":
        return "income_tax" if re.search("income tax", head + text, re.I) else "property_tax"
    if kind == "tax":
        return "sales_tax" if re.search(r"sales (&|and) use|sales tax", text, re.I) else "property_tax"
    h = head.lower()
    if re.search(r"decrease|repeal of (school |municipal )?(income|tax|permissive|school tax)|repeal .*tax", h):
        return "other"                                     # asks voters to lower or end a tax
    if re.search(r"aggregation|economic development|contract", h):
        return "other"
    if re.search(r"excise|license tax|lodging|permissive tax", h):
        return "other_tax"
    if re.search(r"sales", h):
        return "sales_tax"
    if re.search(r"\btax\b|municipal income", h):
        return "income_tax"
    if re.search(r"zoning|rezon", h):
        return "land_use"
    if re.search(r"charter|home rule|self-government|merger|annex|surrender|disincorp|\bterms?\b|council|organizing|legislative authority|plan of gov", h):
        if re.search(r"\d ?mills?\b", text) and re.search(r"levy|tax", text, re.I) and not re.search(r"limitation|in excess of the ten", text, re.I):
            return "property_tax"                          # some cities levy a tax through their charter
        return "governance"
    t = text.lower()
    ends = (r"repeal(ing)? (of )?(a |the |ordinance [\d-]+ establishing a )?((existing|municipal|village|city|voter approved|income|[\d.]+(%| mill)) )*tax\b|"
            r"(reinstat|re-establish|allow)\w* .{0,80}\bcredit|provide (a 100% resident income tax credit|an income tax rebate)")
    for pat, m in [(r"aggregat|smok", "other"), (ends, "other"), (r"marijuana|marihuana|cannabis", "cannabis"), (r"zon(e|ing)|rezon|planned unit|reclassif", "land_use"),
                   (r"income tax|levy (up)?on income|tax on income|tax credit", "income_tax"), (r"sales (&|and) use|sales tax", "sales_tax"), (r"\bbonds\b", "bond"),
                   (r"motor vehicle license|excise|per year charge|9-1-1|monthly charge|lodging", "other_tax"),
                   (r"charter|surrender|merge|annex|form of government|council|corporate powers", "governance"), (r"\bmills?\b", "property_tax")]:
        if re.search(pat, t):
            return m
    return "other"


def tidy_text(what: str) -> str:
    s = re.sub(r"\bmills? */ ?s\b", "mills", what)
    s = re.sub(r"\$ +(?=\d)", "$", re.sub(r"\( +", "(", re.sub(r" +([,)])", r"\1", s)))
    return re.sub(r"\s*-\s*$", "", squash(s))


def new_or_renewal(mech: str, text: str) -> str:
    if mech == "bond":
        return "new"
    if mech not in ("property_tax", "income_tax", "sales_tax", "other_tax"):
        return "unknown"
    said = re.findall(r"\bmills?\b[ /s]*\(?(additional|renewal|replacement|substitute)", text, re.I)
    if said:                                               # '1.5 mills additional', '2 mills (replacement)'
        return "new" if {x.lower() for x in said} == {"additional"} else "renewal"
    if re.search(r"\brenew|\breplacement(?! schedule)|\breplaced (by|with)|\(extension\)|\breplac(e|ing) (the |an? |of )*(exist|current|present|expir|\d)|substitut|continuation|\bcontinued\b|continue (the|a|an|to)\b|expiring|"
                 r"extension of (the |an? )*(exist|current|present|additional|\d|tax|levy|income|municipal income)|extend(ed|ing)?\b.{0,20}(tax|levy|period)|conversion", text, re.I):
        return "renewal"
    return "new" if re.search(r"additional|increas|\bimpos|\blevied|\blevy\b|\bnew\b|for a|proposing", text, re.I) else "unknown"


def amount(mech: str, text: str) -> tuple[float, str]:
    """the rate or the principal, only where the text states exactly one, or says what the total comes to"""
    if mech == "bond":
        v = {float(x.replace(",", "")) for x in re.findall(r"\$ ?([\d,]{6,}(?:\.\d\d)?)", text)}
        return (v.pop(), "principal") if len(v) == 1 else (np.nan, "unknown")
    if mech == "property_tax":
        m = re.search(r"(?:constitute|total(?:ing)?)(?: a (?:tax|levy|total))?(?: of)? (\d*\.?\d+) mill", text)
        v = {float(m[1])} if m else {float(x) for x in re.findall(r"(?<![\d.])(\d*\.?\d+) ?mills?\b", text)}
        return (v.pop(), "rate_mills") if len(v) == 1 else (np.nan, "unknown")
    if mech in ("income_tax", "sales_tax"):
        t = re.sub(r"(\d)[- ](\d)/(\d)", lambda m: f"{int(m[1]) + int(m[2]) / int(m[3]):g}", text)
        t = re.sub(r"(?<!\d)(\d)/(\d)(?=\s*(of (one|1) ?)?(%|per ?cent))", lambda m: f"{int(m[1]) / int(m[2]):g}", t)
        v = {float(x) for x in re.findall(r"(?<![\d.])(\d*\.?\d+) ?(?:%|per ?cent)", t)}
        return (v.pop(), "rate_percent") if len(v) == 1 else (np.nan, "unknown")
    return np.nan, "unknown"


# ---------------------------------------------------------------- 5. the three kinds of file
def reports(files: pd.DataFrame) -> pd.DataFrame:
    out = []
    for x in files[files["layout"].str.startswith("name")].itertuples():
        after = None
        for q in questions(x.file, x.layout, x.first_county or None):
            raw, what = q["name"], q["what"]
            first, true = LOST_HEADING.get((x.date, x.kind, q["county"]), ("-", None))
            after = true if first in raw or (after and true) else None
            q["county"] = after or q["county"]
            if x.kind != "other":
                head, place = "", raw
            elif x.layout == "name last":
                m = re.match(r"((?:[^a-z]|\([^)]*\))+?)\s*(?=(?:[A-Z][a-z]|\Z))", what)
                head, place = (m[1] if m else ""), raw
            else:
                head, place = subject(raw)
            out.append(dict(date=x.date, kind=x.kind, file=x.file, page=q["page"], county=q["county"], yes=q["yes"], no=q["no"], raw=raw, head=head,
                            place=place, what=tidy_text(what)))
    return pd.DataFrame(out)


LIQUOR = re.compile(r"^(?P<county>[A-Z][A-Z .]{2,}?(?=  ))?\s*\*?\s*(?P<where>\S.*?)??\s*(?P<form>Form\s*5?\s*-?.*?)\s{2,}(?:(?P<yes>[\d,]+)\s+(?P<no>[\d,]+)|\S.*)\s*$")


def liquor(files: pd.DataFrame) -> pd.DataFrame:
    """local options: one precinct decides whether alcohol may be sold, often in one named shop or restaurant"""
    out = []
    for x in files[files["layout"] == "liquor"].itertuples():
        county = where = None
        for page, lines in enumerate(pages(x.file), 1):
            for line in lines:
                m = LIQUOR.match(line)
                if not m or not re.search(r"\d|WITH", line.split("Form")[1]):
                    continue
                county, where = (m["county"] or county or "").title(), m["where"] or where
                n = [float(m[c].replace(",", "")) if m[c] else np.nan for c in ("yes", "no")]
                out.append(dict(date=x.date, kind="liquor", file=x.file, page=page, county=county, yes=n[0], no=n[1], raw=where, form=squash(m["form"])))
    return pd.DataFrame(out)


def place_2018(county: str, name: str, kind: str) -> str:
    name = re.sub(r"\s*- (I+|#\d)$", "", name)
    if kind == "County" and (name in (county, "County") or not re.search("Librar|Health|Alcohol|Financing", name)):
        return f"{county} County"
    return f"{name} {kind}" if kind in ("Township", "Village", "City") and not re.search("Librar|District|" + kind, name) else name


def workbook(files: pd.DataFrame) -> pd.DataFrame:
    """November 2018: a table with the state's own 'Passed' or 'Failed'"""
    x = files[files["layout"] == "workbook"].iloc[0]
    d = pd.read_excel(RAW / x["file"], header=1, dtype=object)
    d["row"] = d.index + 3
    d = d[d["County"].notna()].copy()
    text = lambda c: d[c].map(lambda v: "" if pd.isna(v) or str(v).strip() in ("N/A", "nan") else squash(str(v)))
    kind, more, what = text("Question Type"), text("Description"), text("Purpose")
    rate, pct, dollars = (pd.to_numeric(text(c), errors="coerce") for c in ("Millage", "Percent", "Dollar Amount"))
    length = text("Length of Levy in Years or Continuing Period of Time (CPT)")
    say = [f"{k}: {w}" + (f" ({m})" if m else "") + (f", {r:g} mills" if r > 0 else "") + (f", {100 * p:g}%" if p > 0 else "") + (f", ${a:,.0f}" if a > 0 else "") +
           (f", {y} years" if y.isdigit() else f", {y}" if y else "") for k, w, m, r, p, a, y in zip(kind, what, more, rate, pct, dollars, length)]
    report = kind.map({"Levy": "tax", "Combo": "combined", "Bond": "bond", "Bond Issue": "bond", "Liquor Option": "liquor"}).fillna("other")
    return pd.DataFrame(dict(
        date=x["date"], kind=report, file=x["file"], page=d["row"], county=d["County"].str.strip(), yes=d["Votes For"], no=d["Votes Against"],
        raw=text("Subdivision Name"), head=np.where(kind.eq("Miscellaneous") | kind.str.startswith("Initi"), what, kind), form="",
        place=[place_2018(c, n, k) for c, n, k in zip(d["County"].str.strip(), text("Subdivision Name"), text("Subdivision Type"))],
        what=say, result=text("Outcome").str.lower().map({"passed": True, "failed": False}),
        new=more.map(lambda m: "renewal" if re.search("Renew|Replace|Substitut|Continu", m) else "new" if "Add" in m else ""),
        amount=np.select([report.isin(["bond", "combined"]), rate > 0, pct > 0], [dollars, rate, 100 * pct], np.nan)))


FIXED = {  # lines printed on top of each other, or no subject: (date, yes, no) -> heading, place, question
    ("2008-03-04", 3591, 2086): ("Proposed Zoning Amendment", "Broadview Heights City", "Shall parcels 583-27-045, 583-27-046 & 583-27-047 presently zoned "
                                 "C-3 (Office Space) be rezoned to A-1 (Single Family Residential)?"),
    ("2011-11-08", 166, 286): ("Proposed Referendum on Ordinance 2011-05", "New Paris Village", "Shall the proposed ordinance #2011-05, levying an income tax on "
                               "qualifying wages, commission & other compensation earned or received, & on net profits, be adopted?"),
    # the state's workbook has only "Charter amendment" for these; the subject is in Lake County's official report
    ("2018-11-06", 1972, 711): ("Charter amendment", "Mentor-on-the-Lake City", "1.5 mills tax for police"),
    ("2018-11-06", 2047, 636): ("Charter amendment", "Mentor-on-the-Lake City", "1.1 mills tax for fire protection"),
    ("2018-11-06", 1957, 731): ("Charter amendment", "Mentor-on-the-Lake City", "1.2 mills tax for roads"),
    ("2018-11-06", 2200, 3254): ("Charter amendment, municipal income tax", "Willowick City", "Article IX, Section 9.3")}
MISNAMED = {  # printed under another name than the text or the county's own report gives: (date, yes, no) -> whose question it is
    ("2006-11-07", 12878, 4896): "Lorain City", ("2011-11-08", 7000, 8141): "Lorain City", ("2006-11-07", 1275, 837): "Tri-County Joint Fire District",
    ("2006-11-07", 5963, 6833): "Fort Meigs Union Cemetery", ("2007-11-06", 477, 172): "Edon Union Cemetery", ("2018-11-06", 862, 391): "Athens Township",
    ("2007-11-06", 394, 174): "Middlefield Village", ("2007-11-06", 196, 99): "Middlefield Township"}    # exchanged: see the rates of 2012
KIND_2018 = {"property_tax": "rate_mills", "income_tax": "rate_percent", "sales_tax": "rate_percent", "bond": "principal"}       # the workbook's own columns
TELLING = ["bond", "income_tax", "sales_tax", "property_tax", "other_tax", "cannabis", "land_use", "governance", "other"]


def same_place(a: str, b: str) -> bool:
    return fuzz.ratio(re.sub("[^a-z]", "", a.lower()), re.sub("[^a-z]", "", b.lower())) >= 85


def merge(d: pd.DataFrame) -> pd.DataFrame:
    """A question that combines a bond issue with a levy or an income tax stands in two or three reports, with the same votes: keep one row"""
    drop = []
    for _, x in d[d["kind"] != "liquor"].groupby(["date", "yes", "no"]):
        rows = sorted(x.index, key=lambda i: (TELLING.index(d.at[i, "mech"]), i))
        for n, i in enumerate(rows):
            for j in rows[n + 1:]:
                if i in drop or j in drop or not same_place(d.at[i, "gov_name"], d.at[j, "gov_name"]):
                    continue
                apart = d.at[i, "file"] != d.at[j, "file"] and d.at[i, "yes"] + d.at[i, "no"] >= 100
                twice = d.at[i, "file"] == d.at[j, "file"] and (d.at[i, "kind"] == "bond" or d.at[i, "what"] == d.at[j, "what"])
                if apart or twice:
                    drop.append(j)
                    if d.at[j, "what"] not in d.at[i, "what"]:
                        d.at[i, "what"] += " + " + squash(d.at[j, "head"] + " " + d.at[j, "what"])
                        d.at[i, "together"] = True
    for i in d.index.difference(drop):                      # the levy of a question that is in the bond list with slightly other votes, or whose bond list is missing
        if d.at[i, "kind"] == "tax" and re.search(r"with (an?|\d) bond issue", d.at[i, "raw"], re.I):
            if ((d["kind"] == "bond") & (d["date"] == d.at[i, "date"]) & (d["gov_name"] == d.at[i, "gov_name"])).any():
                drop.append(i)
            else:
                d.at[i, "mech"] = "bond"
    return d.drop(index=drop)


def correct(out: pd.DataFrame) -> tuple[pd.DataFrame, list]:
    """misprinted counts: put right where the true ones are known, blank otherwise, with a note in source_ref; and which rows these are"""
    fix = pd.read_csv(CORRECTIONS)
    where = {k: i for i, k in enumerate(zip(fix["date"], fix["name"], fix["yes"], fix["no"]))}
    used, rows = set(), []
    for i, k in zip(out.index, zip(out["date"], out["gov_name"], out["yes"], out["no"])):
        if k in where and out.at[i, "mechanism"] != "alcohol":
            f = fix.iloc[where[k]]
            used.add(k)
            rows.append(i)
            out.loc[i, ["yes", "no"]] = f["true_yes"], f["true_no"]
            out.at[i, "source_ref"] += f" (printed {f['yes']}-{f['no']}: {f['why']})"
    if len(used) < len(where):
        raise ValueError(f"corrections that fit no question: {set(where) - used}")
    return out, rows


def load() -> pd.DataFrame:
    files = pd.read_csv(FILES, dtype=str, keep_default_na=False)
    d = pd.concat([reports(files), liquor(files), workbook(files)], ignore_index=True)
    d = d[~(d["yes"].isna() & d["no"].isna())].copy()                                       # withdrawn before the election
    for c in ("yes", "no"):
        d[c] = pd.to_numeric(d[c])
    for i, k in zip(d.index, zip(d["date"], d["yes"], d["no"])):
        if k in FIXED:
            d.loc[i, ["head", "place", "what"]] = FIXED[k]
        if k in MISNAMED:
            d.loc[i, "place"] = MISNAMED[k]
    for c in ("raw", "head", "place", "what", "form", "new"):
        d[c] = d[c].fillna("")
    d["county"] = d["county"].replace({"Vanwert": "Van Wert", "Montgonery": "Montgomery"})
    advice = d["head"].str.contains(r"advisory|recall", case=False) & ~d["head"].str.contains("charter", case=False)
    d = d[~advice & ~d["what"].str.contains("allowed to continue as|be removed from office of", case=False)].copy()
    wet = d["kind"].eq("liquor")
    who = [(f"{squash(re.split(r' - |--', r)[0])} (liquor option precinct)", "special_district", "other") if w else whose(p, c)
           for w, r, p, c in zip(wet, d["raw"], d["place"], d["county"])]
    for n, (r, w, (name, gov_type, _)) in enumerate(zip(d["raw"], d["what"], who)):
        if gov_type == "school_district" and (lib := library(r, w)):
            who[n] = lib, "special_district", "library"
    d["gov_name"], d["gov_type"], d["district_kind"] = zip(*who)
    d.loc[(d["gov_name"] == "Crestview Local") & (d["county"] == "Richland"), "county"] = "Ashland"          # the county of the federal list
    d = d[~(d["gov_name"].isin(["Fort Meigs Union Cemetery", "Edon Union Cemetery"]) & d.duplicated(["date", "gov_name", "yes", "no"]))].copy()   # printed for both members
    wet = d["kind"].eq("liquor")
    d["mech"] = ["alcohol" if w else mechanism(k, h, t) for w, k, h, t in zip(wet, d["kind"], d["head"], d["what"])]
    d["together"] = d["kind"].eq("combined")
    d = merge(d)
    wet = d["kind"].eq("liquor")
    text = [squash(f"{n} {h} {t}").upper() for n, h, t in zip(d["raw"], d["head"], d["what"])]
    title = [f"Local option: {r}" + (f" ({f})" if f else "") if w else squash(f"{h + ': ' if h and h not in t else ''}{t}") + f" [{r}]"
             for w, r, f, h, t in zip(wet, d["raw"], d["form"], d["head"], d["what"])]
    asked = [(a, KIND_2018.get(m, "unknown")) if a > 0 else amount(m, t) if m != "bond" or y != "2018-11-06" else (np.nan, "unknown")
             for m, t, y, a in zip(d["mech"], d["what"], d["date"], d["amount"])]
    out = pd.DataFrame(dict(
        source="oh_sos", source_ref=d["file"].str.replace(".pdf", "", regex=False) + " p" + d["page"].astype(int).astype(str), state="OH", date=d["date"], gov_name=d["gov_name"],
        gov_type=d["gov_type"], district_kind=d["district_kind"], county=d["county"], title=title, mechanism=d["mech"],
        purpose=["general" if m == "governance" else purpose(t, m, g, n, k) for t, m, g, n, k in zip(text, d["mech"], d["gov_type"], d["gov_name"], d["district_kind"])],
        new_or_renewal=[n or new_or_renewal(m, t) if m not in ("alcohol", "bond") else {"bond": "new"}.get(m, "unknown") for n, m, t in zip(d["new"], d["mech"], d["what"])],
        amount=[a for a, _ in asked], amount_kind=[k for _, k in asked],
        yes=d["yes"], no=d["no"], threshold=[200 / 3 if "2/3 majority affirmative vote" in t else 50.0 for t in title]))
    out, misprinted = correct(out)
    said = d["result"].mask(d.index.isin(misprinted))                                       # an outcome printed beside wrong counts falls with them
    out["passed"] = said.where(said.notna(), computed_result(out["yes"], out["no"], out["threshold"]))
    out["passed_basis"] = np.where(said.notna(), "official", "computed")
    return out.reset_index(drop=True)


def fetch() -> None:
    """The state's site turns programs away, so this only says which files are missing on disk and where a person can save them from."""
    for x in pd.read_csv(FILES, dtype=str, keep_default_na=False).itertuples():
        if not (RAW / x.file).exists():
            print(f"save by hand: {x.url} -> {RAW / x.file}")


if __name__ == "__main__":
    save("oh_sos", load(), public=False)
