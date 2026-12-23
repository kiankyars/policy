"""Wisconsin: school district referendums, June 1990 to now.

Source: Wisconsin Department of Public Instruction (DPI), School Financial Services. District clerks must certify every
referendum result to DPI within ten days of the vote. DPI publishes the register twice, and both copies are used:
  WiSFPR       the live "School District Referenda Report", 1990 to now, with official results
  old export   "Custom Referenda Reporting", frozen at the end of 2023. It leaves out ten districts that have since
               merged or closed (about 40 rows) but keeps nine rows the live report has lost, and it gives the
               amount as put to voters.

Three kinds of question:
  issue debt                 borrow for buildings and equipment (ch. 67)                   -> bond
  recurring                  raise the district's revenue limit for good (s. 121.91)       -> levy_limit_override
  non-recurring              raise it for a stated number of years                         -> levy_limit_override

Threshold: a simple majority, for the whole period.
  s. 67.05(6a)(a)2.: the resolution "shall not be effective unless adopted by a majority of the school district electors
  voting at the referendum"          https://docs.legis.wisconsin.gov/document/statutes/67.05(6a)
  s. 121.91(3)(a): the limit is increased "by the amount approved by a majority of those voting on the question"
                                     https://docs.legis.wisconsin.gov/document/statutes/121.91(3)
  Test: DPI's stated result agrees with "more than half" for every one of the 4,200-odd questions with counts, and the
  single exact tie (Ripon, 4 April 2006, 910 to 910) is recorded as failed.

Known limits: 47 failures and one pass of 1993-1998 (43 of them in 1996 and 1997) have a result but no counts, so close
votes of those two years are missing mostly from the failing side. Revenue limits began in 1993-94, so there are no such
questions before 1994 (bar one). Few questions are on file for 1990 to 1993, and the register may be incomplete then.
"""
from __future__ import annotations

import json
import re
import subprocess
import time

import numpy as np
import pandas as pd

from ..geo import RAW
from .common import save

DIR = RAW / "wi_dpi"
LIVE = "https://sfs.dpi.wi.gov/wisfpr/SchoolDistrictReferendaReport/ReadReport"
LIVE_FORM = ("AgencyCode=&CESA=&ReferendaFromDate=1970-01-01&ReferendaToDate=2035-12-31&ByDistrictOrByCESA=False"
             + "".join(f"&ReferendumTypes[]={t}" for t in ("ID", "RR", "R1", "R2", "NR"))
             + "".join(f"&ReferendumOutcomes[]={t}" for t in ("BV", "PV", "FV", "EC")))
OLD = "https://sfs.dpi.wi.gov/Referenda/CustomReporting.aspx"
AGENT = "natural-experiments-research/0.1"
KIND = {"ID": "Issue debt", "RR": "Recurring revenue limit increase", "R1": "Recurring revenue limit increase",
        "R2": "Recurring revenue limit increase", "NR": "Non-recurring revenue limit increase"}
# Yearly amounts read from the ballot wording where DPI's schedule was keyed in differently (referendum id: dollars).
BY_WORDING = {
    4163: 800_000,      # Lake Country 2025: "$800,000 per year" for five years, keyed as 4,000,000 in one year
    3024: 400_000,      # Siren 2023: $400,000 a year for three years, keyed with a fourth entry holding the total
    3918: 2_000_000,    # River Ridge 2024: running totals keyed as additions; "for a total of $2,000,000"
}
# The question's own words say that it carries on an authority voters had approved before.
_RENEW = re.compile(r"\brenew(?!able)|reclassif|revenue limit renewal|previously approved (?:by referendum|in \w+,? \d{4})|"
                    r"programs? approved in \w* ?\d{4}|continuing the \d{4}(?: and \d{4})? approvals?|"
                    r"continue (?:to exceed the revenue|the approval)|replac\w+ (?:the )?(?:expiring|existing) (?:referendum|authority)",
                    re.I)


def fetch() -> None:
    """Download both copies."""
    if all((DIR / name).exists() for name in ("wisfpr_all.json", "custom_reporting_all.xls")):
        return
    import requests
    from bs4 import BeautifulSoup
    DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run(["curl", "-fsS", "-m", "120", "--retry", "4", "--retry-all-errors", "-A", AGENT, "-H", "X-Requested-With: XMLHttpRequest",
                    "-o", str(DIR / "wisfpr_all.json"), "--data", LIVE_FORM, LIVE], check=True)

    def fields(html):
        b, d = BeautifulSoup(html, "lxml"), {}
        for i in b.find_all("input"):
            if i.get("name") and i.get("type") not in ("submit", "image") and not (
                    i.get("type") in ("checkbox", "radio") and not i.has_attr("checked")):
                d[i["name"]] = i.get("value") or ("on" if i.get("type") == "checkbox" else "")
        for x in b.find_all("select"):
            o = x.find("option", selected=True) or x.find("option")
            if o:
                d[x["name"]] = o.get("value")
        return d

    s, p = requests.Session(), "ctl00$MainContent$"
    s.headers["User-Agent"] = AGENT
    d = fields(s.get(OLD, timeout=60).text)
    d.update({p + "rblDistrict": "Districts by CESA", p + "ddlCESA": "All", p + "txtFromDate": "01/01/1970",
              p + "txtToDate": "12/31/2035", p + "btnSearch": "Search"})
    d.update({p + c: "on" for c in ("chkIssueDebt", "chkPassed", "chkRecurring", "chkFailed", "chkNonRecurring", "chkCancelled",
                                    "chkShowDetailedDescription")})
    time.sleep(1)
    d = fields(s.post(OLD, data=d, timeout=180).text)
    d.update({"__EVENTTARGET": p + "lnkbExcel", "__EVENTARGUMENT": ""})
    time.sleep(1)
    r = s.post(OLD, data=d, timeout=180)
    r.raise_for_status()
    if not r.content.startswith(b"\xd0\xcf\x11\xe0"):
        raise RuntimeError("the old export did not come back as an Excel file")
    (DIR / "custom_reporting_all.xls").write_bytes(r.content)


def _schedule(text) -> list[tuple[int, float]]:
    """'2007-2008  385000.00,2008-2009  800000.00' -> [(2007, 385000.0), (2008, 800000.0)]"""
    found = re.findall(r"(\d{4})-\d{4}\s+([\d.]+)", text) if isinstance(text, str) else []
    return sorted((int(a), float(b)) for a, b in found)


def _clean(text) -> str:
    return re.sub(r"\s+", " ", str(text)).strip() if isinstance(text, str) else ""


def _name(agency: str) -> str:
    n = re.sub(r"\s*\(\d{4}\)\s*$", "", agency)
    return re.sub(r"\s+School District$", "", n).strip()


def _read() -> pd.DataFrame:
    """Both copies as one table, one row per DPI record, dates and amounts settled between them."""
    n = pd.DataFrame(json.loads((DIR / "wisfpr_all.json").read_text(encoding="utf-8"))["Data"])
    n = n[n["AgencyName"].notna()]                      # codes 9991-9999 are DPI's own test entries
    n = pd.DataFrame({
        "ref": "WiSFPR referendum id " + n["ReferendumId"].astype(str), "code": n["AgencyCode"], "name": n["AgencyName"].map(_name),
        "date": pd.to_datetime(n["VoteDate"]), "type": n["ReferendumTypeCode"], "amount": n["Amount"],
        "sched": n["AnnualAmount"].map(_schedule), "yes": n["YesVotes"], "no": n["NoVotes"],
        "status": n["ReferendumStatusCode"].map({"PV": "Passed", "FV": "Failed"}),
        "brief": n["BriefDescription"].map(_clean), "full": n["FullDescription"].map(_clean)})
    o = pd.read_excel(DIR / "custom_reporting_all.xls", dtype=object)
    o = o[o["District"].notna()]                        # Crystal Reports leaves blank spacer rows
    o = pd.DataFrame({
        "ref": [f"custom_reporting_all.xls row {i + 2}" for i in o.index], "code": o["District"].astype(str).str.zfill(4),
        "name": o["District Name"].map(_clean), "date": pd.to_datetime(o["Vote Date"]),
        "type": o["Type"].str[:2].map({"Is": "ID", "RR": "RR", "NR": "NR"}),
        "amount": pd.to_numeric(o["Total Amount"], errors="coerce"),
        "yes": pd.to_numeric(o["Yes"], errors="coerce").fillna(0).astype(int),
        "no": pd.to_numeric(o["No"], errors="coerce").fillna(0).astype(int),
        "status": o["Result"].where(o["Result"].isin(["Passed", "Failed"])),
        "brief": o["Brief Description"].map(_clean), "full": o["Actual Wording"].map(_clean)}).reset_index(drop=True)

    # Pair the two copies on district, kind and counts. Dates are compared separately: one differs by a day.
    key = ["code", "type", "yes", "no", "date"]
    for d in (n, o):
        d["k"] = d.sort_values(["amount", "brief"]).groupby(key).cumcount()
    m = n.merge(o[key + ["k", "amount"]].rename(columns={"amount": "old_total"}), on=key + ["k"], how="left")
    both = o.merge(n[key + ["k", "ref"]].rename(columns={"ref": "live"}), on=key + ["k"], how="left")
    extra = both[both["live"].isna()].drop(columns="live")
    # Bristol #1, 5 April 2022 (the spring election): the live report has 4 April, the old export the right day.
    moved = extra.merge(m[["code", "type", "yes", "no", "date", "ref"]], on=["code", "type", "yes", "no"], suffixes=("", "_live"))
    moved = moved[(moved["date"] - moved["date_live"]).abs() <= pd.Timedelta(days=3)]
    for r in moved.itertuples():
        m.loc[m["ref"] == r.ref_live, ["date", "old_total"]] = [r.date, r.amount]
    extra = extra[~extra["ref"].isin(moved["ref"])].assign(old_total=lambda d: d["amount"])
    extra["sched"] = [[] for _ in range(len(extra))]
    return pd.concat([m, extra], ignore_index=True).drop(columns="k")


def _levy(r) -> float:
    """Yearly amount of one revenue-limit authority, or NaN when DPI's entry and the wording leave it open."""
    ref = int(r.ref.rsplit(" ", 1)[1]) if r.ref.startswith("WiSFPR") else 0
    if ref in BY_WORDING:
        return BY_WORDING[ref]
    parts = [v for _, v in r.sched]
    ballot = r.old_total if r.old_total == r.old_total else np.nan
    if r.type == "NR":                                  # so many dollars in each of the listed years: their average
        return (ballot if ballot == ballot else sum(parts)) / len(parts) if parts else np.nan
    if len(parts) <= 1:
        return ballot if ballot == ballot else r.amount
    # Recurring, phased in: each year adds to the last, so the lasting amount is the sum. A few entries repeat one amount
    # or list running totals instead, so take the sum only where the wording bears it out.
    total = ballot if ballot == ballot else r.amount
    words = f"{r.brief} {r.full}"
    stated = f"{total:,.0f}" in words or f"${total / 1e6:g} million" in words
    return total if total and (stated or re.search(r"\badditional\b", words, re.I)) else np.nan


def _amount(g: pd.DataFrame) -> tuple[float, str]:
    """Dollars at stake in one question. Debt: the principal. Revenue limits: the yearly amount once fully phased in."""
    debt = g[g["type"] == "ID"]
    if len(debt):
        a = debt["old_total"].fillna(debt["amount"])
        return float(a.drop_duplicates().sum()) or np.nan, "principal"
    if len(g) > 1 and not g["sched"].str.len().all():
        return np.nan, "unknown"                        # parts of one question without years: could be sums or repeats
    total = sum(_levy(r) for r in g.itertuples())
    return (total, "annual_levy") if total > 0 else (np.nan, "unknown")


def _title(g: pd.DataFrame) -> str:
    out = []
    for r in g.itertuples():
        label = KIND[r.type]
        if r.type == "NR" and r.sched:
            a, b = r.sched[0][0], r.sched[-1][0]
            label += f", {a}-{(a + 1) % 100:02d}" + (f" to {b}-{(b + 1) % 100:02d}" if b > a else "")
        words = r.brief if len(r.brief) > 3 else r.full
        out.append(f"{label}: {words}" if words else label)
    return " + ".join(dict.fromkeys(out))


def load() -> pd.DataFrame:
    d = _read()
    d = d[d["status"].notna()].copy()                   # drops canceled and not-yet-held votes
    d["voted"] = d["yes"] + d["no"] > 0

    # One ballot question can hold two authorities (so much for good, plus so much for three years) or one per school
    # year. DPI then enters it once per part, each with the same counts. Same district, day, yes and no = one question.
    d["q"] = np.where(d["voted"], d["code"] + d["date"].dt.strftime("%Y%m%d") + "|" + d["yes"].astype(str) + "|" + d["no"].astype(str),
                      d["ref"])

    # Authority that voters had granted earlier for a limited time, by district: (vote date, last school year).
    nr = d[(d["type"] == "NR") & (d["status"] == "Passed") & (d["sched"].str.len() > 0)]
    ended: dict[str, list] = {}
    for r in nr.itertuples():
        ended.setdefault(r.code, []).append((r.date, r.sched[-1][0]))
    levy_questions = d[d["type"] != "ID"].groupby(["code", "date"])["q"].nunique()
    undated = d[(d["type"] == "NR") & (d["status"] == "Passed") & (d["sched"].str.len() == 0)].groupby("code")["date"].min()

    rows = []
    for _, g in d.sort_values(["type", "ref"]).groupby("q", sort=False):
        r, debt = g.iloc[0], (g["type"] == "ID").any()
        words = " ".join(g["brief"] + " " + g["full"])
        if debt:
            status = "new"
        elif _RENEW.search(words):
            status = "renewal"
        else:
            firsts = [s[0][0] for s in g["sched"] if s]
            first = min(firsts) if firsts else r["date"].year
            expiring = any(day < r["date"] and last == first - 1 for day, last in ended.get(r["code"], []))
            if expiring:
                # Several revenue questions on one day: the source does not say which of them carries the old one on.
                status = "renewal" if levy_questions[(r["code"], r["date"])] == 1 else "unknown"
            else:
                status = "unknown" if r["code"] in undated.index and undated[r["code"]] < r["date"] and first <= 2005 else "new"
        amount, kind = _amount(g)
        rows.append({
            "source": "wi_dpi", "source_ref": "; ".join(g["ref"]), "state": "WI", "date": r["date"], "gov_name": r["name"],
            "gov_type": "school_district", "title": _title(g), "mechanism": "bond" if debt else "levy_limit_override",
            "purpose": "schools",                       # every question is a school district's own; the words never add more
            "new_or_renewal": status, "amount": amount, "amount_kind": kind,
            "yes": r["yes"] if r["voted"] else np.nan, "no": r["no"] if r["voted"] else np.nan,
            "threshold": 50.0, "passed": r["status"] == "Passed", "passed_basis": "official"})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    save("wi_dpi", load(), public=True)
