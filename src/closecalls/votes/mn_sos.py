"""Minnesota: school, city, township and county ballot questions, August 2016 to now.

Source: the Secretary of State's results files, one folder per election day, open to download:
https://electionresultsfiles.sos.mn.gov/20241105/SchoolQuestions.txt and its neighbors. They cover the August and
November elections. Not covered: votes held in February, April or May (many school bond votes), and anything before
August 2016, which the state serves only through a site that turns automated visitors away.

Result: the files give counts, not outcomes, so pass or fail is worked out from the counts and the law
(https://www.revisor.mn.gov/statutes/cite/126C.17 and so on; the vote needed reads the same in the 2016 statutes and now):
  more than half of those voting on the question
      school operating levies   Minn. Stat. 126C.17 subd. 9(d)
      bonds                     475.58 subd. 1
      school capital levies     123B.63 subd. 3
      other local levies        275.73
      sales taxes               297A.99 subd. 3 ("approval by voters")
      forms of government       412.551 (cities), 367.31, 367.03 and 205.075 (towns), 375A.12 (counties)
      alcohol                   340A.416, 340A.504, 340A.602
  60%, school building projects the state reviewed as "unfavorable" (bonds, 123B.70 subd. 4) or not positive (capital
      levies, 123B.63 subd. 3). The ballot does not say so. One case is known, see NEEDS_60.
  51% of votes on the question, city charters, new or amended: 410.11, 410.12 subd. 4 and 7
  five-eighths, a town taking in the land of a dissolved town: 365.45
  two-thirds, giving up a city electric or gas utility: 412.321 subd. 4
How we looked for other 60% cases: published pass/fail lists for 2018, 2019, 2020, 2023, 2024 and 2025, and published
totals for November 2017, August and November 2022, match these results; and of the 139 bonds and capital levies that got
50 to 60%, no other district had to ask for the same project again within three years.
A second condition: many ballots say "If Question 1 is approved, shall ... also be approved?". Such a question has no
effect when the earlier one fails. Those with a majority but no effect are marked not passed, and the validator sets
them aside as contradicting their counts.

Kinds of school question, all paid from property tax:
  operating levy  dollars per pupil above the state formula (levy_limit_override)
  capital levy    a fixed tax rate for equipment, technology or repairs (property_tax)
  bonds           borrowing for buildings (bond)
The ballot must say what a yes means: "voting for a property tax increase" (new) or "voting to renew/extend an existing
... scheduled to expire" (renewal). A question that revokes an authority and approves a larger one is an increase; a no
leaves the old one in place. The title says so.
"""
from __future__ import annotations

import html
import re
import subprocess
import sys
import time

import numpy as np
import pandas as pd

from ..geo import RAW, ROOT
from ..purpose import purpose_from_text
from ..schema import computed_result
from .common import save

DIR = RAW / "mn_sos"
HOST = "https://electionresultsfiles.sos.mn.gov"
DAYS = ("20160809 20161108 20170808 20171107 20180814 20181106 20190813 20191105 20200811 20201103 20210810 20211102 "
        "20220809 20221108 20230808 20231107 20240813 20241105 20250812 20251104 20260811 20261103").split()
COUNTS = ["SchoolQuestions", "SDRaceQuestions", "CityQuestions", "local", "cntyRaceQuestions"]   # they overlap
TABLES = ["BallotQuestions", "SchoolDistTbl", "mcdtbl", "Cntytbl"]

# The district's other name, where the state's short name finds nothing in the national school table. "Ortonville" alone
# finds the district that closed in 2009, not the merged one that voted.
SCHOOL_ALIAS = {"Ortonville": "Ortonville Public Schools",
                "Gibbon-Fairfax-Winthrop": "GFW", "Atwater-Cosmos-Grove City": "A.C.G.C.",
                "Bold": "Bird Island-Olivia-Lake Lillian", "Russell-Tyler-Ruthton": "RTR"}


def fetch() -> None:
    """Download every file; a 404 means that election had no such questions."""
    failed = 0
    for day in DAYS:
        for name in COUNTS + TABLES:
            out = DIR / day / f"{name}.txt"
            if out.exists():
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            failed += subprocess.run(["bash", str(ROOT / "src/closecalls/fetch.sh"), f"{HOST}/{day}/{name}.txt", str(out)]).returncode == 1       # 2 is a 404
            time.sleep(1.5)
    if failed:
        sys.exit(f"{failed} downloads failed")


def _rows(day: str, name: str) -> list[list[str]]:
    p = DIR / day / f"{name}.txt"
    text = p.read_text(encoding="cp1252") if p.exists() else "<"
    return [] if text.lstrip().startswith("<") else [r.split(";") for r in text.splitlines() if r.strip()]


def _clean(s: str) -> str:
    """The files write ';' as '^' and carry stray HTML."""
    s = html.unescape(html.unescape(s.replace("^", ";")))
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()


def _questions() -> pd.DataFrame:
    """One row per question: counts from the result files, wording from BallotQuestions."""
    found, words = {}, {}
    for day in DAYS:
        for name in COUNTS:
            for r in _rows(day, name):
                if "QUESTION" not in r[4].upper() or r[7].upper() not in ("YES", "NO"):
                    continue                                              # candidates share these files
                key = (day, r[1] if r[3].startswith("04") else "", r[3], r[5])
                if r[11] != r[12]:
                    raise ValueError(f"{day} {r[4]}: only {r[11]} of {r[12]} precincts reported")
                q = found.setdefault(key, {"label": r[4], "file": name})
                if q.setdefault(r[7].lower(), int(r[13])) != int(r[13]):
                    raise ValueError(f"{day} {r[4]}: two files disagree")
        for r in _rows(day, "BallotQuestions"):                           # repeated for each county a place touches
            county, office, place, text = r[0] if r[1].startswith("04") else "", r[1], r[2] or r[3], _clean(r[6])
            both = re.split(r"School District Question 2 (?=[A-Z])", text)
            if len(both) == 2 and text.upper().count("BY VOTING") == 2:   # two ballots of 2019 put both questions here
                text = both[0]
                words[day, county, str(int(office) + 1), place] = ("", both[1])
            words.setdefault((day, county, office, place), (_clean(r[5]), text))
    q = pd.DataFrame([dict(zip(("day", "county_no", "office", "place"), k), **v) for k, v in found.items()])
    w = [words.get(tuple(k), ("", "")) for k in q[["day", "county_no", "office", "place"]].itertuples(index=False)]
    q["heading"], q["wording"] = [a for a, _ in w], [b for _, b in w]
    q["number"] = q["label"].str.extract(r"QUESTION (\d+)", expand=False).astype(int)
    q["kind"] = q["label"].str.extract(r"^(SCHOOL|CITY|TOWNSHIP|COUNTY)", expand=False)
    return q.merge(_missing_words(), how="left", on=["day", "label"])


def _missing_words() -> pd.DataFrame:
    """The state's November 2019 wording file lacks 35 school questions; 22 could be described from other sources."""
    rows = [("20191105", f"SCHOOL DISTRICT QUESTION {n} (ISD #{d})", t) for d, texts in WORDS_2019.items()
            for n, t in enumerate(texts, 1)]
    return pd.DataFrame(rows, columns=["day", "label", "described"])


_LIST = " (kind from the rural education association's list of results)"
WORDS_2019 = {   # district number: its questions in order, in our words
    112: ["Operating levy increase, about $550 per student a year (Fox 9)",
          "Bonds for a new elementary school, repairs and a bus garage. If School District Question 1 is approved. (Fox 9)",
          "Renewal of expiring capital levy for school security and technology (Fox 9)"],
    435: ["Bonds" + _LIST],
    518: ["Bonds in an amount of $26.7 million for a new intermediate school (Fox 9)",
          "Bonds in an amount of $7 million for third-grade space at the new school. If School District Question 1 is "
          "approved. (Fox 9)", "Bonds in an amount of $14 million to refinance the district's 2017A debt (Fox 9)"],
    599: ["Changing authorized use of about $770,000 in remaining bond proceeds (KROX)"],
    600: ["Bonds not to exceed $3,695,000 for remodeling and expansion of Fisher School (KROX)"],
    743: ["Operating levy increase" + _LIST], 748: ["Operating levy increase" + _LIST],
    858: ["Bonds, first of two questions totaling $18.5 million (KROC)",
          "Bonds, second of two questions totaling $18.5 million (KROC)"],
    877: ["Operating levy increase" + _LIST], 2125: ["Operating levy increase" + _LIST],
    2137: ["Operating levy increase" + _LIST], 2164: ["Bonds" + _LIST], 2365: ["Bonds" + _LIST],
    2805: ["Bonds in an amount of $38,585,000 for safety, heating, classrooms and renovations (KRFO)",
           "Bonds in an amount of $3,350,000 to turn the old Mazeppa gym into a cafeteria. If School District Question 1 is "
           "approved. (KRFO)", "Bonds in an amount of $4,945,000 for a Zumbrota gym, track and ball fields. If School "
           "District Question 1 is approved. (KRFO)"],
    2854: ["Bonds" + _LIST],
}


def _places() -> dict:
    """Names and counties by the state's codes: schools by number, cities and towns by FIPS code, counties by number."""
    out: dict = {}
    for day in DAYS:                                                      # later files win
        for no, name, _, county in _rows(day, "SchoolDistTbl"):
            special = (no, county) in (("0001", "Hennepin"), ("0006", "Dakota"))   # Aitkin's district is also number 1
            place = out.setdefault(("SCHOOL", special, no), {"counties": []})
            place["name"] = _school_name(name)
            if county not in place["counties"]:
                place["counties"].append(county)
        for _, county, fips, _name in _rows(day, "mcdtbl"):
            c = out.setdefault(("PLACE", fips), [])
            if county not in c:
                c.append(county)
        for no, name, _ in _rows(day, "Cntytbl"):
            out["COUNTY", no] = name
    return out


def _school_name(s: str) -> str:
    s = re.sub(r"\bMc([a-z])", lambda m: "Mc" + m[1].upper(), s.strip().title()) if s.isupper() else s.strip()
    return {"Maccray": "MACCRAY", "Isd 728": "Elk River"}.get(s, s)


# --- what each question is -------------------------------------------------------------------------------------------

_NUM = r"(?:nos?\.?|number|#)?\s*(\d|I\b)"
_NEEDS = re.compile(r"(?:\bif\b|provided that|(?:contingent|conditional) (?:up)?on(?: the)?(?: passage of| approval of)?)"
                    r"(?P<body>[^.?]{0,90}?\bquestions?\b[^.?]{0,45}?)(?:(?:is|are|be) (?:also )?approved|pass|\?|\.|$)", re.I)


def needs(text: str, own: int) -> set[int]:
    """Numbers of the other questions that must also pass for this one to count."""
    t = re.sub(r"\bNos?\.\s*", "", text)                                  # "No. 1" would end the sentence
    out = set()
    for m in _NEEDS.finditer(t):
        if re.search(r"\b(one|two|this|multiple|any|either)\b[^.]{0,25}question", m["body"], re.I):
            continue                                                      # "if one or both are approved, a single tax"
        body = re.split(r"question", m["body"], maxsplit=1, flags=re.I)[1]
        out |= {1 if d == "I" else int(d) for d in re.findall(r"(?<![\d,.$])(\d|I)(?![\d,.]*\d)\b", body)}
    return {n for n in out if n < own}


def _school(heading: str, text: str) -> tuple[str, str]:
    """(kind of question, mechanism)."""
    t = f"{heading}. {text}"
    if re.search(r"member (school )?board|board (members|of directors) (be|to be) elected|election district", t, re.I):
        return "School board", "governance"
    if re.search(r"(change|changing|use) (in |of |the )*(authorized use|(remaining |certain )*bond proceeds)|remaining proceeds",
                 t, re.I) and not re.search(r"approving bond issue", heading, re.I):
        return "Use of leftover bond money", "other"
    bond = re.search(r"\bbonds?\b(?! proceeds)|indebtedness", t, re.I)
    capital = re.search(r"capital projects? (levy|referendum)|capital levy", t, re.I)
    operating = re.search(r"referendum revenue|referendum levy|general education revenue|per pupil|operating (levy|referendum)",
                          t, re.I)
    if bond:
        return ("Bonds and capital levy" if capital else "Bonds"), "bond"
    if capital:
        return "Capital levy", "property_tax"
    if operating:
        return "Operating levy", "levy_limit_override"
    return ("School question", "other") if t.strip(" .") else ("School question, kind not known (no wording in the "
                                                               "state's file)", "other")


def _new_or_renewal(text: str) -> str:
    """What the ballot itself says a yes means."""
    if re.search(r"voting (to|for)[^.]{0,30}\b(extend|renew|renewal|extension|continue)", text, re.I):
        return "renewal"
    if re.search(r"voting for (a|an)[^.]{0,30}tax increase", text, re.I):
        return "new"
    if re.search(r"renewal of (a portion of )?(the )?(school district.?s? )?(expiring|existing)|would renew|proposed to renew",
                 text, re.I):
        return "renewal"
    return "new"


_PARTS = {"half": 1 / 2, "quarter": 1 / 4, "eighths": 1 / 8}


def _rate(text: str) -> float:
    """A sales tax rate in percent, if the ballot gives only one."""
    t = re.sub(r"[\u00ad\u2010-\u2015]", "-", text).replace("½", "1/2").replace("haIf", "half")
    t = re.sub(r"\(?\b(?:one|three|five)[- ]+(?:half|quarter|eighths)\b[^.?;]{0,3}(?=percent|cent|of|per)|half(?=[- ](?:cent|percent))",
               lambda m: f" {_worded(m[0])} ", t, flags=re.I)
    t = re.sub(r"one and (0\.\d+)", lambda m: str(1 + float(m[1])), re.sub(r"\s+", " ", t))
    t = re.sub(r"(?<![\d/.])(\d) ?/ ?(\d)(?! ?/)", lambda m: str(int(m[1]) / int(m[2])), t)
    t = re.sub(r"\bone (\(1\) )?percent", "1 percent", re.sub(r"(\d[\d.]*) ?-? ?of[- ](one|1) ?(percent|%)", r"\1 percent", t))
    found = {round(float(x), 4) for x in re.findall(r"(?<![\d.,/$])(\d?\.?\d+)\)? ?(?:%|percent)", t)}
    found = {x for x in found if 0.1 <= x <= 2}
    return found.pop() if len(found) == 1 else np.nan


def _worded(s: str) -> float:
    n = {"o": 1, "t": 3, "f": 5}[s.strip(" (").lower()[0]] if re.match(r"\W*(one|three|five)", s, re.I) else 1
    return n * next(v for k, v in _PARTS.items() if k in s.lower())


def _dollars(text: str, rx: str) -> float:
    m = re.search(rx + r"[^$\d]{0,60}\$? ?(?P<n>\d{1,3}(?:,\d{3})+(?:\.\d\d)?(?!,?\d)|(?<=\$)\d+(?:\.\d+)?(?! ?[,\d]))(?P<m>\s*million)?",
                  text, re.I)
    return float(m["n"].replace(",", "")) * (1e6 if m["m"] else 1) if m else np.nan


def _amount(mech: str, text: str) -> tuple[float, str]:
    if mech == "bond":
        a = _dollars(text, r"(not[- ]to[- ]exceed|(maximum|principal|aggregate) amount of|in (the|an) amount( of)?|up to)")
        return (a, "principal") if a >= 1000 else (np.nan, "unknown")
    if mech == "property_tax":
        a = _dollars(text, r"(w(ill|ould) r(ai|i)se|providing|levy property taxes in the amount|aggregate amount|annual(ly)?)")
        return (a, "annual_levy") if a >= 1000 else (np.nan, "unknown")
    if mech == "sales_tax":
        a = _rate(text)
        return (a, "rate_percent") if a == a else (np.nan, "unknown")
    return np.nan, "unknown"


def _local(kind: str, heading: str, text: str) -> tuple[str, float]:
    """(mechanism, threshold) of a city, town or county question."""
    t = f"{heading}. {text}"
    charter = kind == "CITY" and re.search(r"\bcharter\b", t, re.I) and re.search(r"\b(amend|adopt|revis|repeal)", t, re.I)
    pct = 51.0 if charter else 50.0
    if re.search(r"transfer ownership of their entire municipal electric utility", t, re.I):
        return "governance", 200 / 3
    if re.search(r"annex the unorganized", t, re.I):
        return "governance", 62.5
    if re.search(r"liquor|alcohol", t, re.I) and not re.search(r"net proceeds", t, re.I):
        return "alcohol", pct
    if re.search(r"sales (and|&|or) (use|excise) tax|sales tax", t, re.I):
        return "sales_tax", pct
    if re.search(r"\bbonds?\b", t, re.I) and not charter:
        return "bond", pct
    if re.search(r"property tax levy|special (tax )?levy|levy property tax|levy taxes|parks fund levy", t, re.I):
        return "property_tax", pct
    if charter and not re.search(r"\brents?\b|citation", t, re.I):
        return "governance", pct
    if re.search(r"vacat(e|ion) |building code", heading, re.I):
        return "other", pct
    if re.search(r"option(al)? (plan )?[\"“”]?[abcd]\b|plan a\b|plan of government|appoint|term of office|terms? (for|of|be)|"
                 r"\bterms\b|general election|change in form|form of government|commission (be )?abolished|abolish|"
                 r"jurisdiction over|transfer water utility|dissol|combining of|supervisor|mail in ballots|"
                 r"year of (the )?city elections|city elections", t, re.I):
        return "governance", pct
    return "other", pct


_RENEWS = re.compile(r"\bextend(ing)? (the |its |a |an )?(existing |current )?(sales|one|half|local)|extension of (the )?"
                     r"(existing|current|one|local|sales)|continue (to collect|(the )?existing)|maintain(ing)? the existing|"
                     r"remain unchanged|without (rate increase|increasing the current)", re.I)
_ENDS = re.compile(r"\b(be (repealed|abolished|dissolved|abandoned)|discontinue (operating|mosquito)|amended to repeal|"
                   r"(water|utility) .{0,40}be abolished)", re.I)


def _purpose(mech: str, heading: str, text: str) -> str:
    """The shared rulebook, after rewording what misleads it: Veterans Park is a park, and cities here run no schools."""
    def plain(s: str) -> str:
        s = re.sub(r"\bveterans?\b|\bsenior(?= cent)|memorial", " ", s, flags=re.I)
        s = re.sub(r"\b(arenas?|ice (garden|sheet|rink)s?|civic center|aquatics?|athletic|swimming|nature center|creek corridor|"
                   r"pavilion|gymnas\w+)\b", "recreation", s, flags=re.I)
        s = re.sub(r"justice center", "jail", s, flags=re.I)
        return s if re.search(r"early (learning|care)", s, re.I) else re.sub(r"\b(school|educat|student)\w*", " ", s, flags=re.I)
    if mech in ("governance", "alcohol"):                                 # about who decides, or about licenses
        return "public_safety" if re.search(r"police", f"{heading} {text}", re.I) else "other"
    if re.search(r"child care|building code|\brents?\b", heading, re.I):
        return "other"
    p = purpose_from_text(plain(heading), "")
    return p if p not in ("", "general") else purpose_from_text(plain(f"{heading}. {text}"), "other")


SKIP = {("20220809", "Two Harbors"): "a recall", ("20241105", "Baytown Twp"): "a non-binding recommendation",
        # Ending a civil service board takes a majority, or two-thirds of everyone voting if it replaced a police
        # commission (Minn. Stat. 44.16). Which applies here could not be established, and it decides the 2026 result.
        ("20201103", "Waite Park"): "threshold unknown", ("20261103", "Waite Park"): "threshold unknown"}
# 52% yes was not enough: "needed 60% passage due to unfavorable review" (mreavoice.org, November 2020). It asked again in 2021.
NEEDS_60 = {("20201103", "Red Rock Central", 2): 60.0}
AMOUNTS = {("20221108", "Duluth"): 4_236_821}                             # the new levy; the text names the old one first
PLACE_ALIAS = {"Minnetonka Beach": "City of Village of Minnetonka Beach"}  # its name in the Census list


def load() -> pd.DataFrame:
    q, names = _questions(), _places()
    where = q["label"].str.extract(r"\((.+)\)$", expand=False)
    q = q[[(d, w) not in SKIP for d, w in zip(q["day"], where)]].reset_index(drop=True)
    out = []
    for r in q.itertuples():
        inside = re.sub(r"^.*?\((.+)\)$", r"\1", r.label)
        text = r.wording or (r.described if isinstance(r.described, str) else "")
        if r.kind == "SCHOOL":
            place = names["SCHOOL", "SSD" in inside, r.place]
            name, county, gov = place["name"], "/".join(place["counties"]), "school_district"
            label, mech = _school(r.heading, text)
            pct, purpose, nr = NEEDS_60.get((r.day, name, r.number), 50.0), "schools", _new_or_renewal(f"{r.heading}. {text}")
            if mech in ("governance", "other") or not text:
                nr = "unknown"
            head = {"renewal": f"{label}, renewal", "new": label}.get(nr, label)
            if nr == "new" and re.search(r"\brevok(e|ing) (the |its |a portion of |an? )*(school district.?s? )*existing", f"{r.heading} {text}", re.I):
                head = f"{label}, replaces existing authority"
        else:
            gov = {"CITY": "municipality", "TOWNSHIP": "township", "COUNTY": "county"}[r.kind]
            name = names["COUNTY", r.county_no] if r.kind == "COUNTY" else re.sub(r" Twp$", "", inside)
            county = name if r.kind == "COUNTY" else "/".join(names.get(("PLACE", r.place), []))
            mech, pct = _local(r.kind, r.heading, text)
            purpose = _purpose(mech, r.heading, text)
            nr, head = "unknown", "A yes ends it" if _ENDS.search(f"{r.heading}. {text}") else ""
            if mech in ("sales_tax", "bond", "property_tax"):
                nr = "renewal" if mech != "bond" and _RENEWS.search(f"{r.heading}. {text}") else "new"
        amount, amount_kind = _amount(mech, text)
        if (r.day, name) in AMOUNTS and mech == "property_tax":
            amount = AMOUNTS[r.day, name]
        title = ": ".join(x for x in (head, " - ".join(x for x in (r.heading, text) if x)) if x)
        out.append(dict(
            source="mn_sos", source_ref=f"{r.day}/{r.file}.txt {r.label}" + (f" county {r.county_no}" if r.county_no else ""),
            state="MN", date=pd.Timestamp(r.day), gov_name=(SCHOOL_ALIAS | PLACE_ALIAS).get(name, name), gov_type=gov, county=county,
            title=title, mechanism=mech, purpose=purpose, new_or_renewal=nr, amount=amount, amount_kind=amount_kind,
            yes=r.yes, no=r.no, threshold=pct, passed_basis="computed", number=r.number, place=r.place or r.county_no,
            needs=needs(f"{r.heading}. {text}", r.number)))
    d = pd.DataFrame(out)
    d["passed"] = computed_result(d["yes"], d["no"], d["threshold"]).to_numpy()
    won = {(r.date, r.gov_type, r.place, r.number): r.passed for r in d.itertuples()}
    for r in d[d["needs"].str.len() > 0].sort_values("number").itertuples():
        if not all(won.get((r.date, r.gov_type, r.place, n), True) for n in r.needs):
            d.loc[r.Index, "passed"] = won[r.date, r.gov_type, r.place, r.number] = False
    return d


if __name__ == "__main__":
    if "fetch" in sys.argv:
        fetch()
    save("mn_sos", load(), public=True)
