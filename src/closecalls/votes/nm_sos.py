"""New Mexico: local ballot questions, November 2014 to November 2026.

nm_sos    The Secretary of State's official results files, one per election: the general elections of even years, the regular local elections of November in
          odd years (from 2019) and the municipal elections of March 2022 and 2026. Each question has its words (the first 500 or so characters) and the
          total for the whole government; a countywide question prints no place and ends with the county's name. Recounts of 2021, 2023 and 2025 are already in the totals.
School districts voted in February of odd years until 2019 and towns in March of even years until 2018, each run by its own clerk; and districts may hold
extra elections by mail in between. None of those votes are here.

Threshold. More than half of those voting on the question, for every kind of question here:
  debt of counties, school districts and towns   Constitution, article IX, sections 10, 11 and 12
  property taxes above the constitutional limit  article VIII, section 2 ("at least a majority ... voting on such proposition")
  school building and improvement taxes, gross receipts taxes, liquor questions   NMSA 1978 22-18-2, 22-25-7, 60-5A; all quoted in Laws 2019, chapter 212
https://sos.nm.gov/wp-content/uploads/2025/01/NM_Constitution_-2025-for-SOS.pdf   https://www.nmlegis.gov/Sessions/19%20Regular/final/HB0407.pdf
Results are computed from the counts.

Gross receipts taxes are the state's sales taxes. A school "capital improvements" tax (up to 2 mills) lasts six years or fewer and is then asked again: it is
"renewal" where the question says continue, or where the same tax passed in this table when it was last asked; "unknown" otherwise.
"""
from __future__ import annotations

import csv
import io
import re
import unicodedata
from functools import lru_cache

import numpy as np
import pandas as pd

from ..geo import GOVS, RAW
from ..purpose import purpose_from_text
from ..schema import computed_result
from .common import save

DIR = RAW / "nm_sos"
_ = re.IGNORECASE
URL = "https://electionresults.sos.nm.gov/resultsCSV.aspx?text=All&type=STATE&map=CTY&eid={}"
RESULTS = {"2014-11-04": 2, "2016-11-08": 84, "2018-11-06": 2698, "2019-11-05": 2747, "2020-11-03": 2782, "2021-11-02": 2796, "2022-03-01": 2799, "2022-11-08": 2838,
           "2023-11-07": 2858, "2024-11-05": 2882, "2025-11-04": 2897, "2026-03-03": 2901, "2026-11-03": 2917}


def fetch() -> None:
    """The results files."""
    import subprocess
    import time
    DIR.mkdir(parents=True, exist_ok=True)
    for e in RESULTS.values():
        f = DIR / f"nm_{e}_STATE.csv"
        if not f.exists():
            subprocess.run(["curl", "-sSL", "--fail", "--max-time", "100", "-A", "natural-experiments-research/0.1", "-o", str(f), URL.format(e)], check=True)
            time.sleep(1)


plain = lambda s: re.sub(r"\s+", " ", unicodedata.normalize("NFKD", str(s).replace("¼", " 1/4").replace("½", " 1/2")).encode("ascii", "ignore").decode()).strip()
NOT_LOCAL = re.compile(r"Capital Projects General Obligation Bond Act|^BOND QUESTION [A-D]$|^(?:PROPOSED )?CONSTITUTIONAL AMENDMENT|be retained|judicial retention", _)


def results() -> pd.DataFrame:
    """One row per question. Columns of the files: number, words, party, place, ..., choice, ..., votes."""
    out = {}
    for date, e in RESULTS.items():
        for x in list(csv.reader(io.StringIO((DIR / f"nm_{e}_STATE.csv").read_text(encoding="utf-8-sig", errors="replace"))))[1:]:
            side, text, place = {"YES": "yes", "FOR": "yes", "NO": "no", "AGAINST": "no"}.get(x[5].strip().upper()), plain(x[1]), plain(x[3]).upper()
            if side and not NOT_LOCAL.search(text):
                if county := re.search(r" - ([A-Z][A-Za-z ]+) - \1$", text):
                    place, text = place or "COUNTY OF " + county.group(1).upper(), text[:county.start()]
                out.setdefault((date, x[0], place, text), {})[side] = int(x[7].replace(",", ""))
    return pd.DataFrame([dict(source="nm_sos", date=d, ref=f"question {i}", place=a, text=t, **v) for (d, i, a, t), v in out.items()])


# ---------------------------------------------------------------- who asks
@lru_cache(None)
def school_names() -> list[str]:
    g = pd.read_parquet(GOVS)
    n = g[g["state"].eq("NM") & g["kind"].eq("school_district")]["name"]
    return sorted({x for x in n if not re.search(r"SCH|\*|CORRECTIONS|JUVENILE|PSYC|HANDICAP|SEQUOYAH", x)}, key=len, reverse=True)


FLOOD = [(r"^AMAFCA|ALBUQUERQUE METRO|^GENERAL OBLIGATION FLOOD CONTROL", "Albuquerque Metropolitan"), (r"^SSCAFCA|SOUTHERN SANDOVAL", "Southern Sandoval County"), (r"^ESCAFCA|EASTERN SANDOVAL", "Eastern Sandoval County")]
OTHER = [("community_college", r"COLLEGE|UNIVERSITY|\bUNM\b"), ("hospital", r"HOSPITAL"), ("water_sewer", r"WATER & SAN"), ("other", r"SOIL"), ("transit", r"TRANSIT")]
TOWNS = {"ALAMO CITY DISTRICT- ALL": "Alamogordo", "ANGEL FIRE MUNICIPALITY 600": "Angel Fire", "EAGLE NEST MUNICIPALITY 509": "Eagle Nest", "SANTA FE CITY": "Santa Fe", "HAGERMAN": "Hagerman", "MAGDALENA": "Magdalena",
         "LOS RANCHOS DE ALBUQUERQUE": "Los Ranchos De Albuquerque", "MUNICIPAL DISTRICT 113": "Deming", "MUNICIPAL DISTRICT 207": "Vaughn", "MUNICIPAL DISTRICT 031": "Mosquero", "LORDSBURG 110": "Lordsburg"}
SCHOOLS = [(r"^BLOOM ED.*", "BLOOMFIELD"), (r"^FARM ED.*", "FARMINGTON"), (r"^HONDO\b.*", "HONDO VALLEY"), (r"^JEMEZ MOUNTAINS?\b.*", "JEMEZ MTN"), (r"^SILVER\b.*", "SILVER CITY")]


def who(place: str, kind: str, text: str) -> tuple[str | None, str | None, str]:
    """(kind of government, kind of district, name)"""
    for rx, name in FLOOD:
        if re.search(rx, place) or kind == "County" and re.search(rx, text.upper()):
            return "special_district", "water_sewer", f"{name} Arroyo Flood Control Authority"
    if text.startswith("Alb. "):                                                                  # a city question filed under its county
        return "municipality", None, "Albuquerque"
    p = re.sub(r"\s+(NO\.? ?)?\d+( \(CITY\))?$", "", place).strip()
    asks = "HOSPITAL" in p and re.search(r"Shall (?:the )?(?:County of|Board of Commission(?:er)?s of) ([A-Z][a-z]+)", text)                # a county's question printed under its hospital's name
    if kind == "County" or p.startswith("COUNTY OF ") or asks:
        return "county", None, (asks.group(1) if asks else p.replace("COUNTY OF ", "").title()) + " County"
    town = re.match(r"(?:CITY|TOWN|VILLAGE) OF (.+?)(?: MUNICIPAL DISTRICT)?$", p) or re.match(r"(.+?) MUNICIPAL DISTRICT$", p)
    if town or place in TOWNS or kind in ("City", "Town", "Village"):
        return "municipality", None, TOWNS.get(place) or (town.group(1) if town else p).title()
    for k, rx in OTHER:
        if re.search(rx, f"{p} {kind.upper()}"):
            return "special_district", k, p.title() + ("" if re.search(rx, p) else f" {kind}")
    s = next((new for rx, new in SCHOOLS if re.match(rx, p)), p)
    name = next((n for n in school_names() if s.startswith(n)), None)
    return ("school_district", None, name.title()) if name else (None, None, place)


# ---------------------------------------------------------------- what is asked
def mechanism(text: str, qtype: str) -> str:
    t, head = f"{text} {qtype}", text[:220]
    if re.search(r"advisory question", f"{text[:90]} {qtype}", _):
        return "advisory"
    if re.search(r"charter|proposition ?: |amendment of dedication|dedication (?:change|of|update)|re-?dedicate|amended use|formation|unification|be established|procedure|appointment|funding requirement|"
                 r"adopt the following amendments|increased to five members", head, _):
        return "governance"
    if re.search(r"revenue bonds", text[:60], _):
        return "bond"
    if re.search(r"gross receipts? tax|fire (?:protection )?excise|excise tax.{0,160}\bgross\b", text[:400], _):
        return "sales_tax"
    if re.search(r"liquor (?:excise )?tax|excise tax", head, _):
        return "other_tax"
    if re.search(r"liquor|alcohol|beer|sunday sales|local option (?:question|district)|restaurant licen", head, _):
        return "alcohol"
    if re.search(r"\bbonds?\b|general obligation", head, _):
        return "bond"
    if re.search(r"gross receipts|\bgrt\b|transit tax|spaceport tax|economic development tax|countywide emergency communications|tax authorization", t, _):
        return "sales_tax"
    if re.search(r"\bmill\b|\bmill?s\b|property tax|hospital tax|capital (?:improvements?|outlay)|buildings? (?:tax|act)|\bmill? levy|school improvement act|per each \$1,000", t, _):
        return "property_tax"
    return "bond" if re.search(r"bond", qtype, _) else "other"


def purpose(text: str, gov_type: str, sort: str | None) -> str:
    """The heading first: the long texts mention much else."""
    fixed = "schools" if gov_type == "school_district" else {"community_college": "schools", "hospital": "health", "transit": "roads", "water_sewer": "water_sewer"}.get(sort)
    if fixed or sort == "other":
        return fixed or "other"
    head, colon, rest = text.partition(":")
    for t in ([head, text] if colon else [text]):
        first = re.search(r"\b(roads?|streets?|transportation|transit)\b|(flood|storm|sewer|st\. sew)|(athletic|fairground|farmland|open space|quality.of.life)|"
                          r"(hospital|medical|liquor excise)|(affordable housing|public housing|redevelopment|energy and water conservation|economic development)|"
                          r"(necessary public buildings)|(fire protection|emergency communications|law enforcement|public safety|police)", t, _)
        what = ["roads", "water_sewer", "parks_culture", "health", "other", "general", "public_safety"][first.lastindex - 1] if first else purpose_from_text(t)
        if what not in ("unknown", "general"):
            return what
    return what


AGAIN = re.compile(r"\bcontinu(?!e to provide|e providing|ing work)\w*|\brenew(?!able)|\bre-?authoriz|\bre-?impos|\bextend|\bextension", _)
NUM = r"([\d,]*\.?\d+)"
PARTS = {"one-sixteenth": .0625, "one-eighth": .125, "one-fourth": .25, "one-quarter": .25, "three-eighths": .375, "one-half": .5, "1/16": .0625, "1/8": .125, "1/4": .25, "3/8": .375, "1/2": .5}


def amount(mech: str, text: str) -> tuple[float | None, str | None]:
    f = lambda m: float(m.group(1).replace(",", ""))
    text = re.sub(r"(?<=\d)[, ]+(?=000\b)", ",", text)                                            # "$10, 000, 000"
    if mech == "bond" and (m := re.search(r"(?:not (?:to )?exceed(?:ing)?|up to|issue|amount of)[^$]{0,60}\$ ?" + NUM, text, _)):
        v = f(m) * (1e6 if re.match(r"\s*million", text[m.end():], _) else 1)
        return (v, "principal") if v >= 10000 else (None, None)
    if mech == "property_tax":
        if m := re.search(r"\b(\d) 1/([24])\)? mill", text, _):
            return int(m.group(1)) + 1 / int(m.group(2)), "rate_mills"
        m = re.search(r"\$ ?" + NUM + r"[^$]{0,45}(?:per|each|every|on)[^$]{0,45}\$1,?000", text, _) or re.search(r"(?:\(|\$|\b)" + NUM + r"\)? ?mill?s?\b", text, _)
        if m and 0 < f(m) <= 20:
            return f(m), "rate_mills"
    if mech == "sales_tax":
        if (m := re.search(r"\b" + NUM.replace("*", "{0,3}", 1) + r" ?%", " " + text)) and 0.01 <= f(m) < 1:
            return f(m), "rate_percent"
        for word, v in PARTS.items():
            if re.search(rf"(?<![\d/]){word.replace('-', '[- ]')}\)?(?: of)? ?(?:one )?(?:\([\d/]+\) )?(?:percent|%)", text, _):
                return v, "rate_percent"
    return None, None


def load() -> pd.DataFrame:
    d = results().assign(kind="", qtype="")
    rows, gone = [], {}
    for r in d.itertuples():
        label = re.match(r"((?:bond|municipal|gross receipts tax|property tax|tax)? ?question) ?: ", r.text, _)                    # a kind printed before the heading; not always right
        text, kind = (r.text[label.end():], label.group(1)) if label else (r.text, r.qtype)
        mech = mechanism(text, kind)
        gov_type, sort, name = who(r.place, r.kind, text)
        why = "advisory" if mech == "advisory" else "no government" if gov_type is None else "one side missing" if not (r.yes == r.yes and r.no == r.no) else ""
        if why:
            gone.setdefault(why, []).append(f"{r.date[:4]} {r.place}: {text[:40]}")
            continue
        value, unit = amount(mech, text)
        rows.append(dict(source=r.source, source_ref=f"{r.date} {r.ref}", state="NM", date=r.date, gov_name=name, gov_type=gov_type, district_kind=sort, county=None,
                         title=(text or f"{r.qtype} (the source gives no heading)") + (f" [{r.qtype}]" if r.qtype and text and r.qtype.lower() not in text.lower() else ""),
                         mechanism=mech, purpose=purpose(re.sub(rf"\b(?:(?:city|town|village) of )?{re.escape(name)}\b", " ", text, flags=_), gov_type, sort),
                         new_or_renewal="new" if mech == "bond" or re.search(r"\bestablish a levy", text, _) else "unknown" if mech in ("governance", "alcohol", "other") or not AGAIN.search(text) else "renewal",
                         amount=value, amount_kind=unit, yes=int(r.yes), no=int(r.no), threshold=50.0))
    print("left out:", {k: (len(v), v[:12]) for k, v in gone.items()})
    d = pd.DataFrame(rows)
    d["passed"] = computed_result(d["yes"], d["no"], d["threshold"])
    d["passed_basis"] = "computed"
    return asked_again(d)


def asked_again(d: pd.DataFrame) -> pd.DataFrame:
    """A property tax asked for again when the one voters passed runs out (six years for schools, eight for hospitals) is a renewal, whatever its words."""
    taxes = d[d["mechanism"].eq("property_tax")]
    family = np.where(taxes["gov_type"].eq("school_district"), np.where(taxes["title"].str[:200].str.contains(r"building", case=False), "buildings", "improvements"), taxes["purpose"])
    for _k, x in taxes.groupby([taxes["gov_type"], taxes["gov_name"], family]):
        for i, r in x.iterrows():
            years = (pd.Timestamp(r["date"]) - pd.to_datetime(x["date"])).dt.days / 365.25
            if (x["passed"].astype(bool) & years.between(1, 6.1 if r["gov_type"] == "school_district" else 8.1)).any():
                d.loc[i, "new_or_renewal"] = "renewal"
    return d


if __name__ == "__main__":
    table = load()
    save("nm_sos", table, public=True)
