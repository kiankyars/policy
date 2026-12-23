"""California: local ballot measures of counties, cities and school districts, 1995 to 2025.

Source: the California Elections Data Archive (CEDA), Sacramento State University, which collects results from the county
election offices for the Secretary of State.
https://scholars.csus.edu/esploro/outputs/dataset/California-Elections-Data-Archive-CEDA/99257830890201671
One workbook a year from 1996. The library does not list 1995; that year is read from the Secretary of State's printed
reports, which CEDA compiled (ca_sos_1995.py). CEDA leaves out most special districts (fire, water, hospital, transit) by design.

Rows. The archive has one row per measure and county, 12,245 in all. Left out here: 692 recalls and advisory questions, and
132 rows named one by one in ca_ceda_fixes.csv (questions of policy that bind nobody, choices between two options, double
entries, counts that are wrong or belong elsewhere, measures with a majority that lost to a competing one). Eleven binding
votes that the archive files as advisory are kept. A measure that spans counties has a row for each. The archive links them
with a common number; we add their votes and describe the measure by its largest county (384 measures). A few links were
missing or wrong; we repaired them where date, letter and question agree.

What is missing. We looked for every city, county, school and college tax and bond on the State Treasurer's list, 1996 to
2025. The archive lacks 33 of 1,689 losses (2.0%) and 28 of 4,014 wins (0.7%). The difference is in city and county votes
(26 of 976 losses, 15 of 1,857 wins); school votes show none to speak of (7 of 713, 13 of 2,157). Ten of the missing losses
and six of the missing wins were within 5 points. Votes on other subjects cannot be checked this way.

Result: worked out from the counts and the threshold (passed_basis "computed"). The archive's own pass or fail is made the
same way from its own required share, so it is no separate evidence and is not used.

Threshold: the share needed by law, of the votes on that question. We found no turnout condition for any of these votes.
  50       More than half. General taxes, which pay into the general fund: for general-law cities and counties since
           Proposition 62 (1986), for all since Proposition 218 (November 1996), which also sent taxes imposed from 1995 on
           to a majority vote within two years. Also charters, ordinances, land use, appropriations limits (Cal. Const.
           art. XIII B s. 4), revenue bonds and lease financing, and assessments put to voters up to November 1996.
  66.6667  Two thirds. Special taxes, that is taxes for a named use (art. XIII A s. 4, 1978; art. XIII C s. 2, 1996), with
           parcel taxes and every tax of a school district; county transport sales taxes too (Guardino, 1995).
           General obligation bonds (art. XVI s. 18, art. XIII A s. 1).
  55       Bonds of school and community college districts under Proposition 39, passed on 7 November 2000; the first here
           are of 6 March 2001. They must list projects, be audited and keep within a tax-rate limit. A district may still
           choose the two-thirds route, and 126 of the bonds here did after 2000.
  50       A special tax put on the ballot by citizens' petition, since California Cannabis Coalition v. City of Upland
           (August 2017). Lawsuits over this ran for years. We count such a tax as passed if it won a majority, also where
           two thirds was at first thought necessary (Fresno P and Oakland AA of 2018, San Diego C of 2020). Proposition
           43 of November 2026, which would have asked two thirds of them from 2027 on, failed.
Read for this:
  State Treasurer, Debt Issuance Primer, with the articles  https://www.treasurer.ca.gov/cdiac/debtpubs/primer.pdf
  Legislative Analyst on Proposition 218    https://lao.ca.gov/1996/120196_prop_218/understanding_prop218_1296.html
  Legislative Analyst on Proposition 39     https://lao.ca.gov/ballot/2000/39_11_2000.html
  Santa Clara County Local Transportation Authority v. Guardino     https://lao.ca.gov/1995/cal_update/cup1095.html
  Citizens' taxes: Legislative Analyst on Proposition 43  https://lao.ca.gov/ballot/2026/prop43-110326.pdf ,
    San Francisco C 2018  https://courts.ca.gov/opinions/archive/A158645.PDF ,
    Fresno P 2018  https://courts.ca.gov/opinions/archive/F080264.PDF ,
    San Diego C 2020  https://courts.ca.gov/opinions/archive/D080199.PDF (sent back on whether citizens really proposed it)

The archive's column REQ states the share (M, F or T), but is wrong at times. We changed it for 243 measures; for 64 the
result changes. Each change is a line of ca_ceda_fixes.csv with its reason. How we tested the outcome:
- School bonds, 55% or two thirds: against city-finance reports 2003-2024; against the tax-rate limit the question states;
  and by asking who came back. Of 974 bonds we count as passed with 55 to 66.7% only 3% returned to the voters within 30
  months; of 47 we count as failed in that range 79% did. Bonds approved per year equal the State Treasurer's published
  numbers to within three in every year but 2016 (1,684 against 1,696 in all).
- Sales taxes: 441 that we count as passed appear in the state's list of tax rates within 15 months. None that we count as
  failed does, except through a later vote.

Errors in the counts. The archive sometimes has yes and no the wrong way round, because results pages put the winner first.
69 rows were turned back and the counts of 19 corrected on outside evidence (county results, State Treasurer, city lists).
Two in three rows now have an outside figure that agrees; among the majority votes that have none, we expect about 40 more
reversals in 1,790, some five of them taxes.

new_or_renewal: a tax that goes on at the same or a lower rate is a renewal, at a higher rate new. Votes to go on spending
above the state's appropriations limit are renewals. Questions that only cut a tax or earmark an existing one are "other".
"""
from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd

from ..geo import RAW
from ..purpose import purpose_from_text
from ..schema import MONEY, computed_result
from . import ca_sos_1995
from .common import save

DIR = RAW / "ca_ceda"
FIXES = Path(__file__).with_name("ca_ceda_fixes.csv")
YEARS = range(1995, 2026)
CSUS = "https://scholars.csus.edu/view/{kind}?instCode=01CALS_USL&filePid={pid}&download=true"
PID_2025 = 13306594370001671          # the file of each earlier year has an id 10,000,000 higher
PID_CODEBOOK = 13306594360001671


def fetch() -> None:
    """Download what is missing, one file every five seconds as the library asks of robots.

    A plain GET, not fetch.sh: the library passes each request on to a signed storage link that is valid for GET only and
    answers 403 to the HEAD request with which fetch.sh begins.
    """
    want = {f"CEDA_{y}_Dataset.xlsx": CSUS.format(kind="fileRedirect", pid=PID_2025 + (2025 - y) * 10_000_000)
            for y in YEARS if y != 1995}
    want["CEDA_Codebook_2026.pdf"] = CSUS.format(kind="pdfCoverPage", pid=PID_CODEBOOK)
    ca_sos_1995.fetch()
    DIR.mkdir(parents=True, exist_ok=True)
    for name, url in want.items():
        if (DIR / name).exists():
            continue
        part = DIR / f"{name}.part"
        subprocess.run(["curl", "-fsSL", "--max-time", "180", "-A", "natural-experiments-research/0.1", "-o", str(part), url], check=True)
        if part.read_bytes()[:4] not in (b"PK\x03\x04", b"%PDF"):      # xlsx, pdf
            raise ValueError(f"{name}: the server sent something else, look at {part}")
        part.rename(DIR / name)
        time.sleep(5)


def read_year(year: int) -> pd.DataFrame:
    """One year's measures, one row per county, with the same column names every year."""
    name, sheet = f"CEDA_{year}_Dataset.xlsx", f"Measures {year}"
    d = ca_sos_1995.read() if year == 1995 else pd.read_excel(DIR / name, sheet_name=sheet, dtype=object)
    d.columns = [str(c).strip().upper() for c in d.columns]
    d = d.rename(columns={"M/R": "MEASTYPE", "TYPECODE": "RECTYPE", "TYPENAME": "RECTYPENAME", "TOPNAME": "RECTOPNAME"})
    n = len(d)
    blank = pd.Series([None] * n, index=d.index, dtype=object)
    get = lambda c: d[c] if c in d else blank
    text = lambda c: get(c).map(lambda v: re.sub(r"[\s\u200b\ufeff]+", " ", str(v)).strip() if pd.notna(v) else "")
    num = lambda c: pd.to_numeric(get(c), errors="coerce")
    when = lambda v: pd.Timestamp("1899-12-30") + pd.Timedelta(days=int(v)) if isinstance(v, (int, float)) else pd.Timestamp(v)
    row = pd.Series(range(2, n + 2), index=d.index)
    key = [str(int(m)) if pd.notna(m) else f"{year}-r{r}" for m, r in zip(num("MEASID"), row)]
    if year == 1995:
        key, name = list(d["KEY"]), d["FILE"]
    linked = num("MULTI_CO").eq(1)
    return pd.DataFrame({
        "key": key, "file": name, "row": row, "year": year, "jur": num("JUR"), "csd": num("CSD").eq(1),
        "county": text("CNTYNAME"), "date": get("DATE").map(when), "place": text("PLACE"), "letter": text("LTR"),
        "measure": text("MEASTYPE").str.upper(), "type": text("RECTYPENAME"), "topic": text("RECTOPNAME"),
        "text": text("BALQUEST"), "yes": num("YES"), "no": num("NO"), "req": text("REQ").str.upper(),
        "group": [f"{year}-{int(m)}" if k and pd.notna(m) else "" for k, m in zip(linked, num("MULTI_MEASID"))],
    })


# ---- names -------------------------------------------------------------------------------------------------------
_COUNTY = {"ELDORADO": "EL DORADO", "TOULUMNE": "TUOLUMNE", "TUOLOMNE": "TUOLUMNE", "SAN BERNADINO": "SAN BERNARDINO",
           "SAN BERARDINO": "SAN BERNARDINO", "STANISALAUS": "STANISLAUS"}
_SPELL = [(r"\bFairfied\b", "Fairfield"), (r"\bMilipitas\b", "Milpitas"), (r"\bSan Beunaventura\b", "San Buenaventura"),
          (r"\bSebastapol\b", "Sebastopol"), (r"\bSan Ber(n|r)adino\b|\bSan Berardino\b", "San Bernardino"),
          (r"\bTahoe-Trukee\b", "Tahoe-Truckee"), (r"\b(Lemore|Leemoore)\b", "Lemoore"), (r"\bSeguoia\b", "Sequoia"),
          (r"\bHamiltion\b", "Hamilton"), (r"\bTehachipi\b", "Tehachapi"), (r"^King$", "King City"),
          (r"\bRancho Palos Verde\b", "Rancho Palos Verdes"), (r"\bHerber\b", "Heber"), (r"\bOro Lama\b", "Oro Loma"),
          (r"\bPotola\b", "Portola"), (r"\bCochella\b", "Coachella"), (r"\bSolano Beach\b", "Solana Beach"),
          (r"\bEl[ae]m\w*$", "Elementary"), (r"\bUnfied$|\bUnifieid$", "Unified"), (r"\bJt\b\.?", "Joint"), (r"\bBellvue\b", "Bellevue"),
          (r"\bFols(m|o M)\b", "Folsom"), (r"\bLa Mesa-Springs\b", "La Mesa-Spring"), (r"\bCyamaca\b", "Cuyamaca"),
          (r"\bObsipo\b", "Obispo"), (r"\b(Comm\.|Co\.) ?(Community )?College\b", "Community College"),
          (r"^Twenty-Nine Palms\b", "Twentynine Palms"), (r"^City Of ", ""), (r"^Paso Robles$", "El Paso de Robles (Paso Robles)"),
          (r"\bCañada\b", "Canada"), (r"^Bryron\b", "Byron"), (r"^Buelton\b", "Buellton"), (r"^Milbrae\b", "Millbrae"), (r"\bMc(\w)", lambda m: "Mc" + m[1].upper())]
_PROPOSED = re.compile(r"[\s\-/,]*(\((pr|p|prop|proposed)\b[^)]*\)?|-\s*p(roposed)?|\bproposed)\s*$", re.I)


def _title(s: str) -> str:
    """Names typed in capitals, written as names."""
    return re.sub(r"\b(Of|And|The|De|Del|La)\b(?!^)", lambda m: m[0] if m.start() == 0 else m[0].lower() if m[0] in ("Of", "And", "The")
                  else m[0], s.title()) if s.isupper() else s


def county_name(s: str) -> str:
    u = re.sub(r"\s+COUNTY$", "", s.upper().strip())
    return _COUNTY.get(u, u).title() + " County" if u else ""


def gov_name(place: str, kind: str, county: str) -> str:
    s = _PROPOSED.sub("", _title(place.replace("`", "'"))).strip(" ,-")
    for rx, to in _SPELL:
        s = re.sub(rx, to, s)
    if kind == "county":
        return county
    if kind == "school_district":
        s = re.sub(r"\bSchools?( Dist(rict|\.)?)?$|\bSc?h?o?o?$|\bDist(rict|\.)?$", "", s).strip(" ,-")
        return s if re.search(r"College|Office", s) else s + " School District"
    if kind == "special_district":
        s = re.sub(r"\bCsd\b|\bCommunity (Services? )?(Sd|Servic\w*)( Dist(rict)?)?$|\bCommunity Services( Dist(rict)?)?$",
                   "Community Services District", re.sub(r"\bCsas?\b", "County Service Area", s))
        s = re.sub(rf"^({county.removesuffix(' County')}|County)[ -]+(?=County Service Area)", "", s)
        s = re.sub(r"\bCounty Service Area(?: Area)?,? ?(?:#|-|No\.?)? ?#? ?([A-Z]-\d+\w?|\d[\w-]*)\b", r"County Service Area No. \1", s)
        s = re.sub(r"(No\. [\w-]+),? ?\(?(Zone \w+)\)?$", r"\1, \2", s)
    return re.sub(r"(?<=\w )(Of|And|The)\b", lambda m: m[0].lower(), s)


# ---- what kind of measure ----------------------------------------------------------------------------------------
_TYPE = {"GO BOND": "bond", "REVENUE BOND": "bond", "BONDS": "bond", "MELLO/ROOS BOND": "bond", "PROPERTY TAX": "property_tax",
         "SALES TAX": "sales_tax", "BUSINESS TAX": "other_tax", "TRANSIENT OCCUPANCY TAX": "other_tax", "UTILITY TAX": "other_tax",
         "MISCELLANEOUS TAX": "other_tax", "DEVELOPMENT TAX": "other_tax", "GASOLINE TAX": "other_tax", "TAXES": "other_tax",
         "GANN LIMIT": "budget"}
_TOPIC = [("land use", "land_use"), ("housing: affordable", "land_use"), ("governance", "governance"), ("education", "governance"),
          ("revenues: voter approval", "governance")]
_CANNABIS = re.compile(r"cannabis|marijuana", re.I)
_LAND = re.compile(r"general plan|zoning|rezon|growth (management|control|limit|boundar)|urban (growth|limit)|building heights?|height limit|"
                   r"specific plan|dwelling units? per|subdivision map|development agreement|land use designation|"
                   r"residential development|annexation of", re.I)


def mechanism(kind: str, topic: str, text: str) -> str:
    if kind in _TYPE:
        if kind == "MELLO/ROOS BOND" and not re.search(r"\bbond", text, re.I):
            return "property_tax"
        if kind in ("MISCELLANEOUS TAX", "TAXES"):
            if re.search(r"transactions and use tax|sales tax", text, re.I):
                return "sales_tax"
            if re.search(r"parcel tax|per parcel|each parcel|per (dwelling|residential) unit", text, re.I):
                return "property_tax"
        return _TYPE[kind]
    if _CANNABIS.search(text) and not topic.lower().startswith(("revenues", "governance")):
        return "cannabis"
    for start, mech in _TOPIC:
        if topic.lower().startswith(start):
            return mech
    return "land_use" if _LAND.search(text) else "other"


# ---- new or renewal ----------------------------------------------------------------------------------------------
# A first reading. Every question where it may mislead was read by eye; ca_ceda_fixes.csv holds the differences.
_KEEP = re.compile(r"\brenew(?!able)|\bre-?(authoriz|enact|adopt|establish)|\breinstat|\b(replac|continu|exten[ds]|retain|maintain|validat|ratif|"
                   r"confirm|preserv)\w*\b[^.;?]{0,90}?\b(existing|expiring|current\w*|voter[- ]approved|previously|tax(es)?|levy|assessment|"
                   r"charge|surcharge|Measure [A-Z]+)\b|\b(existing|expiring|current\w*|voter[- ]approved)\b[^.;?]{0,60}\b(tax(es)?|levy|"
                   r"assessment|surcharge|Measure [A-Z]+)\b[^?]{0,120}\b(continu|exten[ds]|renew|expir)", re.I)
_RAISE = re.compile(r"\b(increas|rais)(e|es|ing|ed)\b[^.;?]{0,60}(\btax\b|\brate|\blevy|cent\b|percent|%|per parcel)|"
                    r"\bfrom\b[^.;?]{0,40}(%|percent|cents?|\$[\d.,]+)[^.;?]{0,25}\bto\b[^.;?]{0,25}(%|percent|cents?|\$?\d)", re.I)
_FLAT = re.compile(r"without (an? )?(increas|rais)\w+[^.;?]{0,60}|\b(no|not) (an? )?(new |net |tax |rate )*increas\w*[^.;?]{0,40}|"
                   r"not raise[^.;?]{0,40}|limits? (be |by )?increas\w+|increas\w+ [^.;?]{0,25}(appropriations?|spending|gann) limit", re.I)
_REISSUE = re.compile(r"\bre-?authoriz|to replace bonds previously", re.I)


def new_or_renewal(mech: str, text: str) -> str:
    """A tax that goes on at the same rate is a renewal; one that goes on at a higher rate is new."""
    if mech == "budget":
        return "renewal"            # a vote to go on spending taxes already approved, above the state's spending cap
    if mech == "bond":
        return "renewal" if _REISSUE.search(text) else "new"
    if mech in ("property_tax", "sales_tax", "other_tax"):
        return "renewal" if _KEEP.search(text) and not _RAISE.search(_FLAT.sub(" ", text)) else "new"
    return "unknown"


# ---- purpose -----------------------------------------------------------------------------------------------------
_SERVICE = [(r"^education", "schools"), (r"^safety|jails", "public_safety"), (r"health", "health"), (r"^transport", "roads"),
            (r"librar|parks|museum|zoo|sports|open space", "parks_culture"),
            (r"^general services: (water|wastewater|flood|solid)", "water_sewer"), (r"social/welfare", "health"), (r"^housing|tourism", "other")]


def purpose(row) -> str:
    """What the money is for. A California tax that needs only a majority is by law a general tax, whatever services it names;
    the exception since 2017 is a tax put on the ballot by petition, which may be earmarked and still need only a majority."""
    if row.gov_type == "school_district" or row.district_kind == "community_college":
        return "schools"
    topic = next((p for rx, p in _SERVICE if re.search(rx, row.topic, re.I)), "")
    if row.mechanism not in MONEY:
        return topic or "other"
    if row.threshold == 50 and row.mechanism not in ("bond", "budget") and not row.petition and row.gov_type in ("county", "municipality"):
        return "general"
    # The archive's coders read each question, so a topic that names one service beats the word rules, which take a library's
    # "homework help" for schools. Its one-word topics, and "museums", used for streets and drains in 1996 and 1997, are only a fallback.
    words = purpose_from_text(row.title, "")
    exact = re.search(r":|^housing", row.topic, re.I) and "Museum" not in row.topic
    return topic if topic and (exact or words in ("", "general", "schools")) else words or "general"


# ---- amounts -----------------------------------------------------------------------------------------------------
_NUM = r"\$ ?(\d{1,3}(?:,\d{3})+(?:\.\d\d?)?|\d+(?:\.\d+)?|\.\d+)(?!\.?[\d,]*\d) ?(million|billion|m\b|b\b)?"
_BONDS = [re.compile(_NUM + r"[^$?;]{0,70}?\b(?:bonds?\b|bonded|indebtedness)", re.I),
          re.compile(r"\b(?:bonds?|bonded|indebtedness|principal)\b[^$?;]{0,130}?" + _NUM, re.I)]
# dollar figures in a bond question that are not its size: tax rates, yearly payments, state grants, ranges
_GAP = r"(?:(?!issu|bond|borrow|indebted|authoriz|interest|\b(?:by|shall)\b)[^$?;]){0,45}?"
_NOT_SIZE = re.compile(
    r"(?:" + _NUM + r" ?)?(?:per|/|each) ?\$ ?[\d,]+(?:\.\d+)?|" + _NUM + r" ?(?:/|per |[-–] ?\$)|" + _NUM + _GAP + r"\b(?:annually|per year|a year|each year|yearly|state)\b|"
    r"\b(?:annual(?:ly)?|average|raising|generating|qualify (?:the district )?for|state|grants?)\b" + _GAP + _NUM, re.I)
_YEARLY = re.compile(_NUM + r"[^$?;]{0,60}?(?:\bannual|per year|/ ?year|\ba year|each year|yearly)(?=([^$?;]{0,30}))", re.I)
_BRINGS_IN = re.compile(r"rais|generat|provid|yield|revenue|produc|collect|fund|renew|total|estimat|approximat", re.I)
_NOT_TOTAL = re.compile(r"\bper (?!year)|/ ?parcel|\beach (?!year)|gross receipts|reduc", re.I)       # a rate, a cap or a tax cut
_RANGE = re.compile(r"\$ ?[\d.,]+ ?(?:million|billion|m|b)? ?(?:to|and|or|[-–]) ?$", re.I)
_WORDS = {"one": 1, "two": 2, "three": 3, "five": 5, "seven": 7, "half": .5, "quarter": .25, "eighth": .125, "eight": .125, "tenth": .1}
_FRACTION = {"½": .5, "¼": .25, "¾": .75, "⅛": .125, "⅜": .375, "⅝": .625}
_RATE = re.compile(r"(?<![\d./])(?P<dec>\d?\.\d+|\d(?![\d/,]))(?: ?\([^)]*\))? ?-?(?:%|percent|cents?\b|¢)|"
                   r"(?P<frac>\d ?/ ?\d+|[½¼¾⅛⅜⅝])(?: ?\([^)]*\))? ?-?(?:of (?:one|1|a) ?-?)?(?:%|percent|cents?\b|¢)|"
                   r"\b(?P<word>(?:one|three|five|seven)?[- ]{0,2}(?:half|quarters?|fourths?|eighth?s?|tenths?)|one|two)(?: ?\([^)]*\))?[- ]?(?:of[- ](?:one|1|a)[- ]?)?(?:\(?1\)? ?)?"
                   r"(?:%|percent|cents?\b)", re.I)


def _dollars(m) -> float:
    number, unit = m[1], (m[2] or " ")[0].lower()
    x = float(number.replace(",", ""))
    return x if x >= 1e6 else x * {"m": 1e6, "b": 1e9}.get(unit, 1)        # "$31,460,000 million" is a slip of the pen


_MIXED = re.compile(r"\b(one|two|1|2)(?: and (?:an? )?|[- ]?)([½¼¾⅛⅜⅝]|(?:one|three)[- ](?:half|quarters?|eighths?)\b|[13]/[248]\b)", re.I)


def _mixed(m) -> str:
    """'1½' or 'one and one-half' as a decimal."""
    f = re.split(r"[- /]", m[2].lower().rstrip("s"))
    part = _FRACTION.get(m[2]) or (int(f[0]) / int(f[1]) if f[0].isdigit() else _WORDS[f[0]] * _WORDS[f[1]])
    return f"{(1 if m[1].lower() in ('1', 'one') else 2) + part:g}"


def sales_rate(text: str):
    """The added rate in percentage points, if the question names just one."""
    found = []
    for m in _RATE.finditer(_MIXED.sub(_mixed, text)):
        if m["dec"]:
            x = float(m["dec"])
        elif m["frac"]:
            f = m["frac"].replace(" ", "")
            x = _FRACTION.get(f) or int(f.split("/")[0]) / max(int(f.split("/")[1]), 1)
        else:
            w = re.split(r"[- ]+", m["word"].lower().rstrip("s").replace("fourth", "quarter").strip("- "))
            x = _WORDS.get(w[0], 0) if len(w) == 1 else _WORDS[w[0]] * _WORDS[w[1]]
        if 0.05 <= x <= 2:
            found.append(round(x, 4))
    return found[0] if found and len(set(found)) == 1 else None


def amount(mech: str, text: str):
    """(amount, kind) only where the question states it plainly."""
    t = re.sub(r"\$(\d[\d.,]*) ?[-–] ?(million|billion)", r"$\1 \2", text.replace("\u2044", "/"))
    t = re.sub(r"(?<![$\d.,])(\d[\d.]*) (million|billion) dollars", r"$\1 \2", t, flags=re.I)
    if mech == "bond":
        t = _NOT_SIZE.sub(" ", t)
        found = {_dollars(m) for m in re.finditer(_NUM, t, re.I)}
        size = [x for x in found if 50_000 <= x <= 2e10]
        if len(size) != 1:
            size = [x for x in (_dollars(m) for rx in _BONDS for m in rx.finditer(t)) if 50_000 <= x <= 2e10][:1]
        if size:
            return size[0], "principal"
    if mech == "sales_tax" and sales_rate(t):
        return sales_rate(t), "rate_percent"
    if mech in ("property_tax", "sales_tax", "other_tax"):
        for m in _YEARLY.finditer(t):
            before = t[max(0, m.start() - 70):m.start()]
            if _dollars(m) >= 2_000 and _BRINGS_IN.search(before + m[0] + m[3]) and not _NOT_TOTAL.search(m[0] + m[3]) and not _RANGE.search(before):
                return _dollars(m), "annual_levy"
    return None, None


# ---- putting it together -----------------------------------------------------------------------------------------
SHARE = {"M": 50.0, "F": 55.0, "T": 66.6667}
OUT_OF_SCOPE = "recall or advisory question"
_ADVISORY = re.compile(r"^\W*advisory (?:vote|measure|question)", re.I)
_KIND = {"roads": "road", "public_safety": "fire", "parks_culture": "park", "water_sewer": "water_sewer", "health": "hospital"}


def corrected(verbose: bool = False) -> pd.DataFrame:
    """All years, with the reviewed corrections applied and out-of-scope rows marked in the column `drop`."""
    d = pd.concat([read_year(y) for y in YEARS], ignore_index=True)
    d["drop"] = ""
    recall = d["measure"].isin(["R", "RECALL"]) | d["type"].str.contains("recall", case=False)
    advisory = d["measure"].isin(["A", "ADVISORY"]) | d["type"].str.contains("advisory", case=False) | d["req"].eq("A") | \
        d["text"].str.contains(_ADVISORY)
    d.loc[recall | advisory, "drop"] = OUT_OF_SCOPE
    for c in ("threshold", "gov_type", "district_kind", "mechanism", "purpose", "new_or_renewal", "title", "gov_name"):
        d[c] = pd.Series([None] * len(d), dtype=object)
    d["cut"] = d["petition"] = False
    raw_text = d["text"].copy()
    fixes = pd.read_csv(FIXES, dtype=str, keep_default_na=False)
    at = {}
    for i, k in enumerate(zip(d["key"], d["place"], d["letter"])):
        at.setdefault(k, i)
    first = {k: i for i, k in reversed(list(enumerate(d["key"])))}
    for f in fixes.itertuples():
        i = at[(f.key, f.place, f.letter)]          # a KeyError here means the archive changed under us
        if f.field == "swap":
            yes, no = d.at[i, "yes"], d.at[i, "no"]      # by value: assigning one pair of columns to the other overwrites both
            d.at[i, "yes"], d.at[i, "no"] = no, yes
        elif f.field in ("yes", "no", "threshold"):
            d.at[i, f.field] = float(f.value)
        elif f.field == "date":
            d.at[i, "date"] = pd.Timestamp(f.value)
        elif f.field == "drop":
            d.at[i, "drop"] = f.reason
        elif f.field == "keep":                          # a binding vote that the archive files as advisory
            d.at[i, "drop"], d.at[i, "text"] = "", re.sub(r"^\(advisory\) *", "", d.at[i, "text"], flags=re.I)
        elif f.field == "cut":
            d.at[i, "cut"] = True
        elif f.field == "text_of":
            d.at[i, "text"] = raw_text[first[f.value]]
        else:
            d.at[i, {"place": "gov_name"}.get(f.field, f.field)] = f.value
        if f.field == "threshold" and "initiative" in f.reason:
            d.at[i, "petition"] = True
    return d


def load() -> pd.DataFrame:
    d = corrected()
    d = d[d["drop"].eq("")].copy()
    d["threshold"] = pd.to_numeric(d["threshold"]).fillna(d["req"].map(SHARE))
    d["county"] = d["county"].map(county_name)
    d["text"] = d["title"].where(d["title"].notna(), d["text"])
    d["title"] = d["text"].where(d["text"].ne(""), d["type"] + " (" + d["topic"] + ")")

    college = d["place"].str.contains(r"Community College|Junior College|College Of The Sequoias|Shasta College|Jt\. Comm", case=False)
    own = d["place"].str.upper().str.replace(r"\s+COUNTY$", "", regex=True).eq(d["county"].str.upper().str.replace(" COUNTY", ""))
    kind = d["jur"].map({1: "county", 2: "municipality", 3: "school_district"})
    kind = kind.mask(d["csd"] | (d["jur"].eq(1) & ~own & d["gov_name"].isna()) | (d["jur"].eq(3) & college), "special_district")
    kind = kind.mask(d["place"].eq("San Francisco"), "municipality")
    d["gov_type"] = d["gov_type"].where(d["gov_type"].notna(), kind)
    d["mechanism"] = d["mechanism"].where(d["mechanism"].notna(), [mechanism(k.upper(), t, x) for k, t, x in zip(d["type"], d["topic"], d["text"])])
    d["new_or_renewal"] = d["new_or_renewal"].where(d["new_or_renewal"].notna(), [new_or_renewal(m, x) for m, x in zip(d["mechanism"], d["text"])])
    d.loc[d["cut"], ["mechanism", "new_or_renewal"]] = ["other", "unknown"]
    d["district_kind"] = d["district_kind"].where(d["district_kind"].notna(), ["community_college" if c and k == "special_district" else ""
                                                                              for c, k in zip(college, d["gov_type"])])
    d["purpose"] = [r.purpose if isinstance(r.purpose, str) else purpose(r) for r in d.itertuples()]
    blank = d["gov_type"].eq("special_district") & d["district_kind"].eq("")
    d.loc[blank, "district_kind"] = ["library" if re.search("librar", t, re.I) else _KIND.get(p, "other") for t, p in zip(d["title"][blank], d["purpose"][blank])]
    d["gov_name"] = [gov_name(n if isinstance(n, str) else p, k, c) for n, p, k, c in zip(d["gov_name"], d["place"], d["gov_type"], d["county"])]
    amounts = [amount(m, t) for m, t in zip(d["mechanism"], d["text"])]
    d["amount"], d["amount_kind"] = [a for a, _ in amounts], [k for _, k in amounts]

    # A measure that spans counties: the archive links the rows; add their votes and describe it by its largest county.
    d["ref"] = d["file"] + " " + d["key"].map(lambda k: f"table 1.1 row {k.split('-')[2]}" if k.startswith("1995-") else f"row {k.split('-r')[1]}" if "-r" in k else f"MeasID {k}") + " (Measure " + d["letter"] + ")"
    d["unit"] = d["group"].where(d["group"].ne(""), "row " + d.index.astype(str))
    d["cast"] = d["yes"] + d["no"]
    d = d.sort_values(["unit", "cast"], ascending=[True, False], kind="stable")
    g = d.groupby("unit", sort=False)
    out = g.first()
    out["yes"], out["no"] = g["yes"].sum(min_count=1), g["no"].sum(min_count=1)
    others = g.apply(lambda x: "; ".join(f"{k} {c}" for k, c in zip(x["key"][1:], x["county"][1:])), include_groups=False)
    out["source_ref"] = out["ref"] + others.map(lambda s: f" + {s}" if s else "")
    out["passed"] = computed_result(out["yes"], out["no"], out["threshold"]).where(out["cast"].notna())
    out["source"], out["state"], out["passed_basis"] = "ca_ceda", "CA", "computed"
    return out.sort_values("ref").reset_index(drop=True)


if __name__ == "__main__":
    if "fetch" in sys.argv:
        fetch()
    save("ca_ceda", load(), public=True)
