"""Indiana: local referendums, 2009 to May 2026, from the state's own files.

Votes. Two kinds of files of the Indiana Election Division:
  summary  one PDF a year, 2009 to 2018, with the question, the votes and the counties where a school corporation lies in more than one
           (www.in.gov/sos/elections/election-commission/election-results; indianavoters.in.gov/PublicContent/Historical).
  export   one CSV a year, from 2018 on (indianavoters.in.gov/ENRHistorical, "Export Referendums"). It adds the counties up, except where
           two counties entered the question separately: those rows are added here.
Votes of 2018 come from the export, because the summary of that year names one county only for corporations that lie in several. The summary is used
for Goshen, where the export has the two questions the other way round (Indiana University's list agrees with the summary), and for Hamilton,
Cannelton and Hancock County, where the export has only a part.
in_referendums_votes.csv lists every local question in these files: whose vote it is, in which counties it was counted, and why a vote is left out.
in_referendums_files.csv lists the files and their addresses. The terms of IN.gov rule out heavy use of scripts, so fetch() only names what is missing.

Threshold. More than half of those who vote on the question, for every kind and every year. A tie fails.
  operating and safety levies  "If a majority of the individuals who voted in the referendum voted "yes"" (Indiana Code 20-46-1-17, 20-46-9)
  bonds and leases             "if a majority of the eligible voters voting on the public question vote in favor" (6-1.1-20-3.6(g))
  https://iga.in.gov/laws/2024/ic/titles/20 and https://iga.in.gov/laws/2024/ic/titles/6
Only the summary of 2009 prints results.

Kinds. A question about a building project is a bond, whatever its words. Since 2021 the ballot asks "increase property taxes paid to the school
corporation by homeowners and businesses?" for projects too, but it goes on "may issue bonds or enter into a lease", and that debt is what the voters
allow or refuse. Operating and safety levies are property_tax.

New or renewal. "Continue to impose" and "replacing the existing referendum levy" are renewals, and so are bonds that refund old ones. The words of other
levy questions do not say whether an earlier levy is about to end. They are "unknown" where the same voters had approved a levy in the nine years before
(a levy runs for eight years at most), else "new". Building projects are new.

Amounts. A levy's highest rate in mills (one cent per $100 is 0.1 mill). Many ballots since 2021 give percentages only, and then there is no amount.
A building project's highest cost, as principal.
"""
from __future__ import annotations

import re
import subprocess
import sys

import pandas as pd

from ..geo import load_govs
from ..purpose import purpose_from_text
from ..schema import computed_result
from . import web
from .common import save_extra

DIR = web.DIR / "in_referendums"
HERE = __file__.removesuffix(".py")
MONTH = "January|February|March|April|May|June|July|August|September|October|November|December"
DATE = re.compile(rf"(?:\d{{1,2}} (?:{MONTH})|(?:{MONTH}),? \d{{1,2}}),? ?\d{{4}}\b")
COUNT = re.compile(r"(yes|no)\b[\s_.:]*(\d[\d,. ]*?)( \d+(\.\d+)?%)?_*", re.I)
RESULT = re.compile(r"(Not )?Approved")
TOTAL = re.compile(r"(grand )?totals?\b[_\s\d,]*", re.I)
ASKS = re.compile(r"[“\"”] ?|Shall |For the |Should |Do you |Is it ")
# The export does not double the quotation marks inside a question, and questions run over several lines: a record is known by its end.
RECORD = re.compile(r'"?(?P<place>.*?)"?,"?(?P<election>(?:[A-Z][a-z]+ \d{1,2}, )?\d{4}[^",]*)"?,[^,]*,(?P<text>.*),(?P<yes>[\d,]*),(?P<no>[\d,]*)', re.S)
NOT_LOCAL = re.compile(r"be retained in office|Shall (Judge|Justice) |the Constitution of the State of Indiana")
BOND = re.compile(r"\bbonds?\b|enter into a lease|lease rental", re.I)
RENEWAL = re.compile(r"\bcontinue to (impose|increase)|(replac|repeal)ing the (existing|expiring) referendum|\brefunding bonds", re.I)
COST = re.compile(r"\bcosts? [^$]{0,90}\$ ?([\d,]{7,})", re.I)
RATE = re.compile(r"\$ ?([0-2]?\.\d+)")
DATES = {"May 5, 2025": "May 6, 2025"}              # the export's day is a Monday; the election was held on the Tuesday
CLOSED = {"West Clark Community Schools"}           # closed in 2020, so its area is not in the census data; its question of 2017 says "Clark County, Indiana"


def fetch():
    for r in pd.read_csv(f"{HERE}_files.csv").itertuples():
        if not (DIR / r.file).exists():
            print(f"missing: {r.file} from {r.url}")


def _number(s: str) -> int:
    return int(re.sub(r"\D", "", s) or 0)


# ---------------------------------------------------------------- the files
def summary(year: int) -> pd.DataFrame:
    """One year's PDF. An entry is a heading (place, counties, day), the question, and yes and no, by county where there are several."""
    pages = subprocess.run(["pdftotext", "-layout", str(DIR / "pdf" / f"{year}.pdf"), "-"], capture_output=True, text=True, check=True).stdout
    entries, words = [], []
    for line in (re.sub(r"\s+", " ", x).strip() for x in pages.replace("\f", "\n").split("\n")):
        count = COUNT.fullmatch(line)
        if RESULT.fullmatch(line):
            entries[-1]["printed"] = not line.startswith("Not")
        elif not count:
            if not re.fullmatch(r"[\d,_ ]*", line):
                words.append(line)
        elif count[1].lower() == "yes":
            if not entries or any("?" in w or DATE.match(w) for w in words):
                entries.append(dict(words=words, parts=[], printed=None))
            entries[-1]["parts"].append(dict(of=words[-1] if words else "", yes=_number(count[2]), no=0))
            words = []
        else:
            entries[-1]["parts"][-1]["no"] = _number(count[2])
    out = []
    for e in entries:
        w, own = e["words"], [p for p in e["parts"] if not TOTAL.fullmatch(p["of"])] or e["parts"]
        day = max((k for k, x in enumerate(w) if DATE.match(x)), default=0)
        asks = next((k for k in range(day + 1, len(w)) if ASKS.match(w[k])), len(w) - 1)
        end = max((k for k in range(asks, len(w)) if re.search(r"[?”\"]", w[k])), default=len(w) - 1)
        out.append(dict(date=" ".join(DATE.findall(w[day])), place=" / ".join(w[:asks]), text=" ".join(w[asks:end + 1]),
                        yes=sum(p["yes"] for p in own), no=sum(p["no"] for p in own), printed=e["printed"], parts=[tuple(p.values()) for p in e["parts"]]))
    return pd.DataFrame(out, index=range(1, len(out) + 1))


def export(file: str) -> pd.DataFrame:
    """One export of the state's system: a year, or a year and a county."""
    text = (DIR / file).read_text(encoding="utf-8-sig", errors="replace").replace("\r", "")
    out, record = [], ""
    for line in text.split("\n")[1:]:
        record = f"{record} {line}".strip()
        if m := RECORD.fullmatch(record):
            out.append(dict(date=" ".join(DATE.findall(m["election"])), place=m["place"], text=re.sub(r"\s+", " ", m["text"]).strip(' "“”'),
                            yes=_number(m["yes"]), no=_number(m["no"]), printed=None))
            record = ""
    if record:
        raise ValueError(f"{file}: unread end {record[:100]}")
    return pd.DataFrame(out, index=range(1, len(out) + 1))


# ---------------------------------------------------------------- the votes
def _amount(text: str, kind: str):
    """The highest cost of a project, or a levy's highest rate per $1,000 of value (the ballot gives it per $100; where it falls "from $a to $b", the last)."""
    if kind == "bond":
        return max((float(x.replace(",", "")) for x in COST.findall(text)), default=None)
    rates = [round(10 * float(x), 4) for x in RATE.findall(text)]
    return None if not rates else rates[-1] if re.search(r"from \$", text, re.I) else max(rates)


def _county_key(name: str) -> str:
    return re.sub(r" COUNTY$|\W", "", name.upper())


def load() -> pd.DataFrame:
    votes = pd.read_csv(f"{HERE}_votes.csv", dtype=str).fillna("")
    fips = {_county_key(r.county): r.county_fips for r in load_govs().query("state == 'IN' and kind == 'school_district'").dropna(subset="county").itertuples()}
    out = []
    for file, d in votes.groupby("file", sort=False):
        kind, year = file.split()
        t = summary(int(year)) if kind == "summary" else export(f"csv/{year}.csv")
        listed = {int(k) for rows in d["rows"] for k in rows.split("|")}
        local = set(t.index[~t["text"].str.contains(NOT_LOCAL)])
        if file != "summary 2018" and local != listed:
            raise ValueError(f"{file}: not in the list {sorted(local - listed)}, not a local question {sorted(listed - local)}")
        for v in d[d["left_out"].eq("")].itertuples():
            rows = t.loc[[int(k) for k in v.rows.split("|")]]
            r, counties = rows.iloc[0], v.counties.split("|")
            mechanism = v.kind or ("bond" if BOND.search(r.text) else "property_tax")
            out.append(dict(source_ref=f"{file}, row {v.rows}", date=DATES.get(r.date, r.date), gov_name=v.gov_name, gov_type=v.gov_type, district_kind=v.district_kind,
                            county=", ".join(counties), covers="all" if kind == "export" and int(year) >= 2019 or v.gov_name in CLOSED else "|".join(fips[_county_key(c)] for c in counties), title=v.title or r.text, mechanism=mechanism, purpose=v.purpose,
                            new_or_renewal=v.renewal or ("renewal" if RENEWAL.search(r.text) else ""), amount=v.amount or _amount(r.text, mechanism),
                            yes=rows["yes"].sum(), no=rows["no"].sum(), printed=r.printed))
    d = pd.DataFrame(out).assign(source="in_referendums", state="IN", threshold=50.0)
    d["date"] = pd.to_datetime(d["date"], format="mixed")
    computed = computed_result(d["yes"], d["no"], d["threshold"])
    d["passed"] = d["printed"].astype("boolean").fillna(computed)
    d["passed_basis"] = d["printed"].isna().map({True: "computed", False: "official"})
    d["purpose"] = [p or ("schools" if t == "school_district" else purpose_from_text(x)) for p, t, x in zip(d["purpose"], d["gov_type"], d["title"])]
    d["amount_kind"] = d["mechanism"].map({"bond": "principal", "property_tax": "rate_mills", "income_tax": "rate_percent"}).where(d["amount"].notna())
    levies = d[d["mechanism"].eq("property_tax") & d["passed"]]
    for i in d.index[d["new_or_renewal"].eq("")]:
        v = d.loc[i]
        before = levies[levies["gov_name"].eq(v["gov_name"]) & (levies["date"] < v["date"]) & (levies["date"] > v["date"] - pd.DateOffset(years=9))]
        d.loc[i, "new_or_renewal"] = "new" if v["mechanism"] == "bond" or v["mechanism"] == "property_tax" and before.empty else "unknown"
    return d


if __name__ == "__main__":
    if "fetch" in sys.argv:
        fetch()
    if "build" in sys.argv:
        save_extra("in_referendums", load(), public=False)
