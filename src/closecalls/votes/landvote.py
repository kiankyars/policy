"""LandVote: local measures to pay for land conservation and parks, all states, 1988 to now.

Source: Trust for Public Land, LandVote database, https://tpl.quickbase.com/db/ba72nhu5n (public table; its CSV export
includes the vote counts, which the web view hides). (c) Trust for Public Land, all rights reserved: we may use it and
must cite it, but no license lets us pass it on, so the cleaned file is private. Cite as: Trust for Public Land,
LandVote, 2026, www.landvote.org.

Result: the database's own Pass? field ("official" here means stated by the source, not certified by a county). Two
entries are corrected because the law and the later history show they are wrong; see WRONG. Results that a court or a
turnout rule canceled are left without a result, so the validator sets them aside.

Threshold: a simple majority, except as below. A note such as "60% req." agrees with these rules wherever there is one,
save Santa Monica 2006 (the note says majority; the ordinance needed two-thirds, https://ecode360.com/42741001).
  CA  two-thirds for bonds (Const. XVI s.18) and for taxes with a named purpose (XIII A s.4, XIII C s.2): parcel, sales
      and hotel taxes. Majority for charter changes, spending limits, assessments before Prop. 218 (Nov 1996), taxes for
      general purposes and, since City of Fresno v. Fresno Building Healthy Communities (2020), taxes proposed by
      petition. Checked row by row against the California Elections Data Archive.
  WA  three-fifths for bonds, with a 40% turnout condition (RCW 84.52.056), and for levies of park and recreation
      districts (RCW 36.69.145). Majority for levy-lid lifts (RCW 84.55.050), metropolitan park districts, sale taxes.
  IA  three-fifths for bonds (Code 75.1).   MS  three-fifths for bonds (Code 21-33-307).
  ID  two-thirds for bonds (Const. VIII s.3); 60% for resort-city sales taxes (Code 50-1046); two-year levies majority.
  MO  bonds four-sevenths at an April municipal, August primary or November general election, otherwise two-thirds
      (Const. VI s.26).
  NH  bonds two-thirds at town meeting; three-fifths in towns that vote by official ballot (RSA 33:8, from 1999).
  OK  county bonds three-fifths (Const. X s.26); city bonds majority (X s.27; cities passed bonds here at 53 to 60%).
  MT  bonds majority when at least 40% of electors vote; 60% if 30 to 40% do; none below 30% (MCA 7-7-2237, 7-7-4235).
  OR  majority; from 1997 to 2008 property tax measures outside November of even years also needed a 50% turnout.
The other states' rules follow from the results: outside the states above no measure with more than half the votes is
recorded as failing except one (Amity Township PA 2002, unexplained, set aside) and none with less passed.

Left out: state measures, advisory and non-binding questions, and California assessment ballots, where only property
owners vote and their votes are weighted by what they would pay.
Known limits: TPL collects what it hears of, with a bias to measures it supported, so failures may be missed; the text is
TPL's summary, not the ballot's words; 65 measures (2%) have no counts. The rate of the Massachusetts CPA surcharge is a
percent of the property tax bill, not of value.
"""
from __future__ import annotations

import re
import subprocess

import numpy as np
import pandas as pd

from ..geo import RAW, STATE_FIPS, load_govs, place_keys
from ..purpose import purpose_from_text, renewal_from_text
from .common import save

DIR = RAW / "landvote"
FILE = DIR / "measures.csv"
FIELDS = "3.6.7.8.9.11.12.13.14.15.16.17.18.19.20.21.22.23.24.29.30.91.105.172.173.174"

ADVISORY = re.compile(r"\badvis|non-?\s?binding", re.I)
ADVISORY_IDS = {"7739"}                       # Santee CA 1999: "shall the City Council pursue acquiring ..."
OWNER_BALLOTS = {"6073", "6074", "6086", "6087", "7105", "7276", "8035", "9340", "9561", "9757"}
ANNULLED = {"7143": "Greeley CO 1997", "8051": "Missoula County MT 1994, turnout too low", "7250": "Tabernacle NJ 2004",
            "9499": "Upper Dublin PA 2006", "6863": "Charleston County SC 2002, overturned by the court"}
WRONG = {"10559": (60.0, False),              # Sandpoint ID 2021: 52.85%, short of the 60% needed (Bonner County Daily Bee)
         "9896": (60.0, False)}               # Northwest Park & Rec. Dist. 2 WA 2010: 57.5%; asked again in 2011 and 2013
ONE_MEASURE = {"6109": "x", "6110": "x", "6142": "x", "6144": "x", "6145": "x"}   # five counties, one water district

MAJORITY_CA = {
    "7615",                                   # Sonoma County 1990: passed with 55%, before Rider v. San Diego (1991)
    "7079", "6082",                           # Marin 1998, Placer 2000: general taxes, majority in the California archive
    "9444", "10071", "10510",                 # San Luis Obispo general sales tax
    "8036", "8037", "9838",                   # Portola Valley: raises the spending limit, does not levy the tax
    "10505", "10602",                         # Truckee 2020; Los Angeles 2022: majority in the archive
    "10352", "10824", "10840",                # put on the ballot by petition
}
TWO_THIRDS_CA = {"6081", "7133", "7559", "7772", "9456"}   # hotel, utility and bedroom taxes for a named purpose
OTHER_THRESHOLD = {"7433": 60.0, "8054": np.nan}           # Mercer Island WA 2004 (stated); Sacramento County 1994 unknown
NH_TWO_THIRDS_BEFORE = pd.Timestamp("1999-08-17")

SPECIAL = re.compile(r"(parks?|recreation(al)?|open space|forest preserve|conservation|water|flood control|metropolitan|"
                     r"services|facilities|preservation|assessment|tax)[\w .&()'-]* (district|authority|partnership)|"
                     r"metro ?parks|great parks|preservation parks|forest preserve|portland metro|historical parks|"
                     r"whidbey parks|^(lompico|seacliff)$", re.I)
SPECIAL_IDS = {"10043"}                       # Novato: a community facilities district with 642 votes
WATER = re.compile(r"\bwater|drainage|flood", re.I)
COUNTY_NOTE = re.compile(r"((?:St\.? |San |Los |Santa |El |La |Le |Du ?|De |Mc|Mac|Van |New |Prince |Queen |Anne |North |South |"
                         r"West |East |Cape |Fond du |Lac |Box |Jo |Eau |Contra |King |Buena )*[A-Z][A-Za-z'’-]+)"
                         r"(?: County| Co\.| Co\b| Parish)")
STATE_TYPO = {"Ore": "OR"}
NEW_ENGLAND = {"CT", "MA", "ME", "NH", "RI", "VT"}            # their towns count as municipalities
RENAME = {"Peapack-Gladstone Borough": "Peapack and Gladstone Borough", "Loch Arbor Village": "Loch Arbour Village",
          "West Paterson Borough": "Woodland Park Borough",        # renamed 2009
          "South Orange Village Township": "South Orange Village", "Athens-Clarke County": "Clarke County",
          "Denver City and County": "Denver"}
MONEY_RATES = {"sales_tax", "income_tax", "property_tax", "other_tax"}
MECHANISM = {"Bond": "bond", "Property tax": "property_tax", "Sales tax": "sales_tax", "Income tax": "income_tax",
             "Real estate transfer tax": "other_tax"}


def fetch() -> None:
    if FILE.exists():
        return
    DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["curl", "-sS", "-L", "--max-time", "120", "-A", "natural-experiments-research/0.1", "-o", str(FILE), "-G",
         "https://tpl.quickbase.com/db/ba72nhu5n", "--data-urlencode", "a=q", "--data-urlencode", f"clist={FIELDS}",
         "--data-urlencode", "query={'3'.GT.'0'}", "--data-urlencode", "slist=3", "--data-urlencode", "opts=csv",
         "--data-urlencode", "dlta=mog"], check=True)


def _mechanism(kind: str, comment: str, text: str) -> str:
    if kind == "Property tax" and re.search(r"of (existing |real )?property tax revenue|set aside|earmark", text, re.I):
        return "budget"                                        # Hawaii: a share of the present tax, not a new one
    if kind in MECHANISM:
        return MECHANISM[kind]
    c = f"{comment} {text}".lower()
    if "parcel tax" in c or "millage" in c:
        return "property_tax"
    if "sales tax" in c or "use tax" in comment.lower():
        return "other_tax" if "materials" in c else "sales_tax"
    if "tabor" in c or "excess tax revenue" in c:
        return "levy_limit_override"
    if "property and income" in c or "income and property" in c:
        return "income_tax" if re.search(r"earned income", text, re.I) else "property_tax"
    if re.search(r"assessment|utility|lodging|occupancy|meals|resort|privilege|bedroom", c):
        return "other_tax"
    if re.search(r"appropriat|general fund", c):
        return "budget"
    return "other"


def _threshold(r) -> float:
    rid, st, mech, com = r["id"], r["state"], r["mechanism"], r["comment"].lower()
    if rid in WRONG:
        return WRONG[rid][0]
    if rid in OTHER_THRESHOLD:
        return OTHER_THRESHOLD[rid]
    if st == "CA":
        if rid in MAJORITY_CA:
            return 50.0
        special = mech in ("bond", "sales_tax", "property_tax") or rid in TWO_THIRDS_CA
        return 200 / 3 if special else 50.0
    if mech != "bond":
        return 60.0 if st == "ID" and mech == "sales_tax" else 50.0
    if st in ("WA", "IA", "MS"):
        return 60.0
    if st == "ID":
        return 200 / 3
    if st == "OK":
        return 60.0 if r["gov_type"] == "county" else 50.0
    if st == "MO":
        d = r["date"]
        regular = d.month == 4 or d.month == 8 or (d.month == 11 and d.year % 2 == 0)
        return 400 / 7 if regular else 200 / 3
    if st == "NH":
        return 60.0 if r["date"] >= NH_TWO_THIRDS_BEFORE and r["official_ballot"] else 200 / 3
    return 50.0


_PER = r"(?:\s*(?:/|per)\s*(?:every )?\$?\s*([\d,]+)(?! ?(?:residen|parcel|unit)))?"
_RANGE = re.compile(r"\d\s*(?:cents?|mills?|%)?\s*(?:to|-|or)\s*\.?\d[\d.]*\s*-?\s*(?:cent|mill|%|percent)", re.I)
_WORDS = [(r"\bthree[- ]quarters?", ".75"), (r"\bone[- ]quarter", ".25"), (r"\bone[- ]half", ".5"), (r"\bone[- ]eighth", ".125"),
          (r"\b(\d+)/(\d+)(?:ths?|th)?(?! of)", lambda m: str(round(int(m[1]) / int(m[2]), 5)) if int(m[2]) else m[0]),
          (r"(\d+)/(\d+)(?:ths?)? of", lambda m: str(round(int(m[1]) / int(m[2]), 5)) + " of"), ("¢", " cents"),
          (r"(\d)\s+of\s+(?:one|1|a)[ -]?(%|percent|cent|mill)", r"\1 \2"),
          (r"\bhalf[- ]cent", ".5 cent")]


def _rate(text: str, mech: str, state: str) -> tuple[float, str]:
    """The tax rate in mills (dollars per $1,000 of value) or percent, when the summary states exactly one.

    New Jersey quotes property tax rates per $100 of value, so there "2 cents" alone means 0.2 mills.
    """
    t = re.sub(r"[()]", " ", text)
    for a, b in _WORDS:
        t = re.sub(a, b, t, flags=re.I)
    if _RANGE.search(t):
        return np.nan, "unknown"
    found = set()
    if mech == "property_tax":
        for m in re.finditer(r"(\$)?\s?(\d*\.?\d+)\s*-?\s*(cents?\b|mills?\b)?" + _PER, t, re.I):
            v, unit, per = float(m[2]), (m[3] or "").lower(), m[4]
            per = float(per.replace(",", "")) if per else None
            if unit.startswith("mill"):
                found.add(round(v, 5))
            elif unit.startswith("cent") and (per in (100, 1000) or (per is None and state == "NJ")):
                if v >= .1 or per == 1000:                     # ".02 cents per $100" is a slip for two cents
                    found.add(round(v / 100 * 1000 / (per or 100), 5))
            elif not unit and per in (100, 1000) and (m[1] or v < 1):
                found.add(round(v * 1000 / per, 5))
        if found:                                              # below 0.01 mills the unit is a slip
            return (found.pop(), "rate_mills") if len(found) == 1 and min(found) >= .01 else (np.nan, "unknown")
    for m in re.finditer(r"(\d*\.?\d+)\s*-?\s*(%|percent|cents?\b)", t, re.I):
        if mech != "property_tax" or not m[2].lower().startswith("cent"):
            found.add(round(float(m[1]), 5))
    if mech in MONEY_RATES and len(found) == 1 and .01 <= max(found) <= 10:
        v = found.pop()
        if mech != "property_tax" or state == "MA":
            return v, "rate_percent"
        if state == "IL" and v < 1:                            # Illinois quotes property tax rates as a percent of value
            return round(10 * v, 5), "rate_mills"
    return np.nan, "unknown"


def _places() -> dict:
    g = load_govs()
    g = g[g["kind"].isin(["municipality", "township"])]
    return {r.gov_id: (r.kind, r.county, set(place_keys(r.name))) for r in g.itertuples(index=False)}


def load() -> pd.DataFrame:
    d = pd.read_csv(FILE, dtype=str, encoding="cp1252", encoding_errors="replace").fillna("")
    d = d.map(lambda s: re.sub(r"\s+", " ", s).strip())
    d = d[d["Jurisdiction Type"] != "State"].reset_index(drop=True)
    d = d.rename(columns={"Record ID#": "id", '"Other" Comment': "comment"})
    text = d["Description"] + " " + d["Notes"] + " " + d["comment"]
    drop = text.str.contains(ADVISORY) | d["id"].isin(ADVISORY_IDS | OWNER_BALLOTS)
    d = d[~drop].reset_index(drop=True)

    num = lambda s: pd.to_numeric(s.str.replace(r"[$,]", "", regex=True), errors="coerce")
    d["state"] = d["State"].replace(STATE_TYPO)
    d["date"] = pd.to_datetime(d["Date"], format="%m-%d-%Y")
    d["yes"], d["no"] = num(d["# Votes Yes"]), num(d["# Votes No"])
    robbinsville = (d["Jurisdiction Name"] == "Washington Township") & d["Related Code - FIPS DB"].str.startswith("34021")
    d["Jurisdiction Name"] = d["Jurisdiction Name"].replace(RENAME).mask(robbinsville, "Robbinsville Township")  # renamed 2007

    # The source gives a census code for most places: county (5 digits), place (7) or county + township or town (10).
    code, places = d["Related Code - FIPS DB"], _places()
    counties = load_govs().query("kind == 'county'").set_index("county_fips")["county"].to_dict()
    kinds, county = [], []
    for name, typ, st, c, note, rid in zip(d["Jurisdiction Name"], d["Jurisdiction Type"], d["state"], code, d["Notes"], d["id"]):
        good = c[:2] == STATE_FIPS[st]
        hit = places.get("M" + c[:2] + c[-5:]) if good and len(c) in (7, 10) else None
        if hit and not hit[2] & set(place_keys(name)):
            hit = None                                        # the code belongs to another place
        named = {m.strip() for m in COUNTY_NOTE.findall(note)}
        if good and len(c) in (5, 10):
            county.append(counties.get(c[:5]))
        elif hit and len(named) != 1:
            county.append(hit[1])
        else:
            county.append(named.pop() if len(named) == 1 else None)
        if SPECIAL.search(name) or rid in SPECIAL_IDS:
            kinds.append("special_district")
        elif typ == "County" and name not in ("Jacksonville", "Denver"):
            kinds.append("county")
        elif st in NEW_ENGLAND:
            kinds.append("municipality")
        elif hit:
            kinds.append(hit[0])
        elif re.search(r"\btownship$", name, re.I) or (st in ("NY", "WI", "MN") and len(c) == 10):
            kinds.append("township")
        else:
            kinds.append("municipality")
    d["gov_type"], d["county"] = kinds, county
    d["district_kind"] = [None if k != "special_district" else ("water_sewer" if WATER.search(n) else "park")
                          for k, n in zip(d["gov_type"], d["Jurisdiction Name"])]

    d["mechanism"] = [_mechanism(*x) for x in zip(d["Finance Mechanism"], d["comment"], d["Description"])]
    d["official_ballot"] = d["Notes"].str.contains(r"60 percent|60%|3/5", case=False, regex=True) | (d["date"].dt.month == 3)
    d["threshold"] = d.apply(_threshold, axis=1)
    passed = d["Pass?"].str.lower().map({"yes": True, "no": False}).astype("object")
    basis = pd.Series("official", index=d.index)
    for i, rid in d["id"].items():
        if rid in WRONG:
            passed[i], basis[i] = WRONG[rid][1], "computed"
        if rid in ANNULLED:
            passed[i] = pd.NA
    d["passed"], d["passed_basis"] = passed, basis

    # Every measure here is about land and parks. The words decide only where most of the money goes elsewhere.
    share = num(d["Conservation Funds at Stake"]) / num(d["Total Funds at Stake"])
    clean = d["Description"].str.replace(r"environmental\w*|bridge|bunker hill road", " ", case=False, regex=True)
    other = [purpose_from_text(t, "parks_culture") for t in clean]
    water_only = d["Purpose"].str.contains("watershed", case=False) & ~d["Purpose"].str.contains("open|rec|park|farm|wild|hist", case=False)
    d["purpose"] = [o if (s < .5 or w) and o != "unknown" else "parks_culture" for o, s, w in zip(other, share, water_only)]

    words = d["Description"].str.replace(r"[()]", " ", regex=True)
    renew = pd.Series([renewal_from_text(t) for t in words])
    renew[words.str.contains(r"\bextension\b|\breplacement|\bre-?establish", case=False, regex=True)] = "renewal"
    start = words.str.contains(r"\b(?:establish|create|creation|dedicate)", case=False, regex=True)
    cpa = (d["state"] == "MA") & words.str.contains("surcharge", case=False)
    d["new_or_renewal"] = np.where(renew == "renewal", "renewal",
                                   np.where((renew == "new") | start | cpa | (d["mechanism"] == "bond"), "new", "unknown"))

    rate = [_rate(*x) for x in zip(d["Description"], d["mechanism"], d["state"])]
    bond = d["mechanism"] == "bond"
    d["amount"] = np.where(bond, num(d["Total Funds at Stake"]), [r[0] for r in rate])
    d["amount_kind"] = np.where(bond, "principal", [r[1] for r in rate])

    blank = (d["Finance Mechanism"] + " (" + d["comment"] + ") for " + d["Purpose"].replace("", "open space") + ". " + d["Notes"])
    d["title"] = np.where(d["Description"] != "", d["Description"], blank.str.replace(" ()", "", regex=False).str.replace("Bond for Bond", "Bond"))
    d["source"], d["source_ref"], d["gov_name"] = "landvote", "LandVote record " + d["id"], d["Jurisdiction Name"]

    # One district, five county rows: add them up.
    part = d["id"].isin(ONE_MEASURE)
    if part.any():
        one = d[part].iloc[0].copy()
        one["yes"], one["no"] = d.loc[part, "yes"].sum(), d.loc[part, "no"].sum()
        one["source_ref"] = "LandVote records " + "+".join(d.loc[part, "id"])
        one["gov_name"], one["gov_type"], one["district_kind"] = "Lower Arkansas Valley Water Conservancy District", "special_district", "water_sewer"
        one["county"], one["purpose"], one["passed_basis"] = None, "water_sewer", "computed"
        d = pd.concat([d[~part], one.to_frame().T], ignore_index=True)
    return d


if __name__ == "__main__":
    if not FILE.exists():
        fetch()
    save("landvote", load(), public=False)
