"""Wisconsin: questions of counties, cities, villages and towns, from the result reports of the county clerks, 2000 to 2026.

Votes. Wisconsin has no open list of local votes: the study's wi_dpi has only the votes of school districts, and the tax office (Department of
Revenue) names only the levy questions that won. Here each count comes from the result report of a county clerk. Used are the sites whose rules for
programs allow reading them. The card (docs/data/extra_last_wisconsin.md) names every county that was read, and what is missing.

last_wisconsin_votes.csv is a hand-made table with one line for each question and report: file, government, kind, words and counts. load() looks up
each pair of counts in its file and stops if one is not there. Column `read`: "eye" or "scan" where the page is a picture and a program can not find
the counts in it; load() does not test these lines. Lines with the same key are the parts of one vote in two counties and are added up.
Column `words`: "report" where the report itself says what was asked, else the file with the words. Column `left_out`: why a question is not used.
last_wisconsin_files.csv says where each file came from.

    python -m closecalls.extra.last_wisconsin fetch | build | schools

Labels. Most reports print "Referendum" and the name of the place, and nothing more. The words then come from a paper that is older than the count:
the clerk's list of offices and questions for the ballot, the notice with the sample ballot, or a page that the city wrote before the vote. A question
without such words is left out, whoever won. The state's list of levy questions was not used to find any words, because it leaves out the defeats.
A question that asks only for advice (its paper calls it advisory, or it asks what "should" be done and no law ties the council to the answer) raises no
money and is left out. So is a question that a town may have asked for advice, where the paper does not say (road rules, garbage, fire stations).

Law (Wisconsin Statutes).
  levy limit   66.0602(4). A county, city, village or town may raise its property tax only as much as new buildings raised its value. For more it asks
               the voters; the law gives the words of the question. More than half of those who vote decide. The increase can be for one year, for some
               years or for good. The tax office explains it: https://www.revenue.wi.gov/SLFReportscotvc/exceeding-levy-limits-fact-sheet.pdf
               Towns with fewer than 3,000 residents may decide the same in a town meeting (66.0602(5)). No county reports those votes.
  clerks       60.30(1e). A town may let its board appoint the clerk or treasurer, whom the voters elect otherwise, if most voters agree.
  ordinances   9.20 (an ordinance proposed by citizens) and 66.0101 (charter ordinance). More than half.
  county board 59.10(3). Citizens can ask for a vote on a smaller county board. More than half.
  licences     125.05. The voters decide on them in April only, so a vote on another day (Stanfold, November 2022) is left out. More than half.
  candidates   chapter 8. A town can choose its candidates at a primary instead of a caucus, if most voters agree.
A tie loses. 66.0602 was looked up for this list. 60.30(1e) and 125.05 were seen only as a search engine quotes them, and Eau Claire's notice of 2026
names 9.20. The other section numbers are from memory, as the state's site for its laws did not answer.

New or renewal. A question is a renewal if its words say that an old increase goes on (none does), or if the tax office's list of approved increases has
one for the same place, from an earlier vote, that ran out about when the new one was to start (four do). Only lines older than the vote were used, for
winners and losers alike. The others are new money where the words or the title speak of an increase. Where a report prints only "Exceed Levy" or
"Levy Referendum", the table says unknown.
Amount: the increase of the levy in the first year, in dollars a year.
Road projects that Stevens Point put to a binding vote spend money and raise no tax. They are listed as "other", as the study does with such questions.
"""
from __future__ import annotations

import re
import sys
from functools import lru_cache

import pandas as pd
from bs4 import BeautifulSoup

from ..geo import link, load_govs
from ..panel import load_votes
from ..purpose import purpose_from_text
from ..schema import computed_result
from . import web
from .common import NEARLY_ALL, SECOND, compare, save_extra, share_covered
from .ia_ne_text import _run

HERE = __file__.removesuffix(".py")
KINDS = {                                                       # kind: mechanism, purpose (None: from the words), the kind in words
    "levy": ("levy_limit_override", None, "levy above the state limit"),
    "street project": ("other", "roads", "go ahead with a street project"),
    "rail project": ("other", "other", "go ahead with a city project"),
    "clerk": ("governance", "other", "office filled by the town board instead of the voters"),
    "ordinance": ("governance", "other", "city ordinance"),
    "council": ("governance", "other", "size of the council or board"),
    "primary": ("governance", "other", "candidates chosen at a primary instead of a caucus"),
    "atv": ("other", "roads", "all-terrain vehicles on town roads"),
    "fluoride": ("other", "water_sewer", "go on adding fluoride to the city's water"),
    "alcohol": ("alcohol", "other", "sale of alcohol"),
}
DAY = {("S5505250", "2022-11-08"): pd.Timestamp("2022-11-09")}  # Gillett: the study's list has the day after the election


def fetch():
    for f, url in pd.read_csv(f"{HERE}_files.csv").values:
        web.get(url, web.DIR / f)


@lru_cache(maxsize=None)
def _numbers(file: str) -> list[set[str]]:
    """The whole numbers on each page of a report. 1,234 is read as 1234; shares like 56.12 are no counts."""
    path = web.DIR / file
    head = path.read_bytes()[:4]
    if head == b"%PDF":
        sheets = _run("pdftotext", "-layout", str(path), "-").split("\f")
    elif head[:2] in (b"PK", b"\xd0\xcf"):                      # some workbooks carry the name of a PDF
        sheets = [" ".join(re.sub(r"\.0$", "", str(x)) for x in s.to_numpy().ravel() if pd.notna(x)) for s in pd.read_excel(path.open("rb"), sheet_name=None, header=None).values()]
    else:
        text = path.read_text(encoding="utf-8", errors="replace")
        sheets = [BeautifulSoup(text, "lxml").get_text(" ") if "<html" in text[:3000].lower() else text]
    return [set(re.findall(r"\d+", re.sub(r"\d+[.,]\d+", " ", re.sub(r"(?<=\d),(?=\d{3}\b)", "", s)))) for s in sheets]


def votes() -> pd.DataFrame:
    """The table, checked against the reports, one row for each question."""
    v = pd.read_csv(f"{HERE}_votes.csv", dtype=str, keep_default_na=False)
    lost = [f"{r.file}: {r.yes} to {r.no}" for r in v.itertuples() if not r.read and not any({r.yes, r.no} <= n for n in _numbers(r.file))]
    if lost:
        raise ValueError(f"{len(lost)} counts are not in their files: {lost[:12]}")
    fips = {r.county: r.county_fips for r in load_govs().query("state == 'WI' and kind == 'county'").itertuples()}
    v = v.assign(code=v["county"].str.upper().str.replace(".", "").map(fips), yes=v["yes"].astype(int), no=v["no"].astype(int),
                 ref=v["file"] + v["read"].map(lambda r: " (a picture, read by eye)" if r else "") + v["unofficial"].map(lambda u: " (unofficial)" if u else ""))
    if v["code"].isna().any():
        raise ValueError(f"no such county: {v.loc[v['code'].isna(), 'county'].unique()}")
    same = ["key", "date", "government", "gov_type", "kind", "question", "amount", "renewal", "purpose", "words", "note", "left_out"]
    if v.groupby("key")[same].nunique().max().max() > 1:
        raise ValueError("lines with one key must agree on everything but the county and the counts")
    return v.groupby(same, as_index=False, sort=False).agg(county=("county", "first"), codes=("code", lambda c: "|".join(sorted(set(c)))),
                                                          yes=("yes", "sum"), no=("no", "sum"), ref=("ref", "; ".join))


def load() -> pd.DataFrame:
    v = votes()
    out, passed = v["left_out"].ne(""), computed_result(v["yes"], v["no"], pd.Series(50.0, index=v.index))
    print("left out, and how many of them won:")
    print(pd.DataFrame({"questions": out[out], "won": passed[out]}).groupby(v["left_out"][out]).sum().to_string())
    v, passed = v[~out].reset_index(drop=True), passed[~out].reset_index(drop=True)
    kind = pd.DataFrame([KINDS[k] for k in v["kind"]], columns=["mechanism", "purpose", "words"])
    amount, levy = pd.to_numeric(v["amount"], errors="coerce"), v["kind"].eq("levy")
    title = kind["words"] + [f", ${a:,.0f}{' a year' if y else ''}" if a > 0 else "" for a, y in zip(amount, levy)] + v["question"].map(lambda q: f": {q}" if q else "")
    words = v["words"].map(lambda w: "" if w == "report" else f"; words of the question: {w}")
    return pd.DataFrame({
        "source": "last_wisconsin", "source_ref": v["ref"] + words + v["note"].map(lambda n: f" ({n})" if n else "") + ": " + v["government"] + ", " + title,
        "state": "WI", "date": v["date"], "gov_name": v["government"], "gov_type": v["gov_type"], "district_kind": pd.NA, "county": v["county"],
        "title": title, "mechanism": kind["mechanism"], "purpose": [typed or (p if isinstance(p, str) else purpose_from_text(q)) for typed, p, q in zip(v["purpose"], kind["purpose"], v["question"])],
        "new_or_renewal": v["renewal"].where(levy, "unknown"), "amount": amount,
        "amount_kind": [pd.NA if pd.isna(a) else "annual_levy" if y else "unknown" for a, y in zip(amount, levy)],
        "yes": v["yes"], "no": v["no"], "threshold": 50.0, "passed": passed, "passed_basis": "computed", "covers": v["codes"],
    })


def build():
    save_extra("last_wisconsin", load(), public=True)


def schools() -> pd.DataFrame:
    """The study's school votes (wi_dpi) beside the counts in the same reports: last_wisconsin_schools.csv, typed before wi_dpi was opened.

    The reports of St. Croix, Oconto, Eau Claire, Pierce, Juneau, Vilas and Ozaukee counties, nearly all of election night. A report has the voters of
    its own county only; the parts of two counties are added up where both were read. A pair is safe where each record has one question of the district
    that day, or the amounts agree, or one question is left in each after the others of the day were paired by their amounts. On days with two questions
    and no amounts no partner is chosen; if all questions of the day have one winner in both records, the pair says that and no more.
    """
    study = load_votes(["wi_dpi"])
    t = pd.read_csv(f"{HERE}_schools.csv", dtype={"county": str}, parse_dates=["date"])
    lost = [f"{r.file}: {r.yes} to {r.no}" for r in t.itertuples() if not any({str(r.yes), str(r.no)} <= n for n in _numbers(r.file))]
    print(f"{len(t)} lines, counts not found in their files: {lost}")
    t = t.groupby(["date", "government", "question"], as_index=False).agg(yes=("yes", "sum"), no=("no", "sum"), amount=("amount", "max"), county=("county", "|".join), file=("file", "; ".join))
    t = t.assign(state="WI", gov_name=t["government"], gov_type="school_district", mechanism="levy_limit_override", title=t["question"], source_ref=t["file"] + " : " + t["government"] + ", " + t["question"])
    m = compare(study, t.assign(county="", passed=t["yes"] > t["no"]), "wi_dpi_vs_last_wisconsin")
    codes, more = dict(zip(t["source_ref"], t["county"])), []
    ids = link(t.assign(county=""))
    for (gov, day), theirs in ids[~ids["source_ref"].isin(m["source_ref_2"])].groupby(["gov_id", "date"]):
        ours, won = study[study["gov_id"].eq(gov) & study["date"].eq(DAY.get((gov, f"{day:%Y-%m-%d}"), day)) & ~study["vote_id"].isin(m["vote_id"])], set(theirs["yes"] > theirs["no"])
        if len(ours) == len(theirs) == 1:
            r, q = ours.iloc[0].to_dict(), theirs.iloc[0]
            share = 100 * q["yes"] / (q["yes"] + q["no"])
            more.append({c: r[c] for c in m.columns if c in r} | {"source_ref_2": q["source_ref"], "title_2": q["title"], "yes_2": q["yes"], "no_2": q["no"], "yes_share_2": share, "passed_2": won == {True},
                                                                  "same_winner": bool(r["passed"]) == (won == {True}), "points_apart": abs(r["yes_share"] - share), "how": "the only one left that day in each"})
        elif len(ours) == len(theirs) and len(won) == 1:
            seen = "; ".join(f"{q}: {y} to {n}" for q, y, n in zip(theirs["question"], theirs["yes"], theirs["no"]))
            for r in ours.to_dict("records"):
                more.append({c: r[c] for c in m.columns if c in r} | {"source_ref_2": theirs["source_ref"].iloc[0], "title_2": seen, "passed_2": won == {True}, "same_winner": bool(r["passed"]) == (won == {True}),
                                                                      "how": f"{len(ours)} questions that day with one winner, so no partner is needed"})
        else:
            print("not paired:", theirs["government"].iloc[0], day.date(), len(ours), "in the list,", len(theirs), "in the reports")
    m = pd.concat([m, pd.DataFrame(more)], ignore_index=True).sort_values(["date", "gov_id", "vote_id"])
    seen = pd.Series([share_covered(g, codes[s]) for g, s in zip(m["gov_id"], m["source_ref_2"])], index=m.index)
    whole = seen >= NEARLY_ALL
    m[whole].to_csv(SECOND / "wi_dpi_vs_last_wisconsin.csv", index=False)
    m[~whole].assign(share_of_residents_counted=seen.round(3)).to_csv(SECOND / "wi_dpi_vs_last_wisconsin_parts.csv", index=False)
    for name, d in (("whole district", m[whole]), ("part of the district", m[~whole])):
        near = d["margin"].abs() < 5
        print(f"{name}: {len(d)} votes, {int(d['same_winner'].sum())} with the same winner; within 5 points {near.sum()}, same winner {int(d.loc[near, 'same_winner'].sum())}; "
              f"with counts {d['yes_2'].notna().sum()}, equal {(d['yes'].eq(d['yes_2']) & d['no'].eq(d['no_2'])).sum()}, within 1 point {(d['points_apart'] <= 1).sum()}")
    return m


if __name__ == "__main__":
    {"fetch": fetch, "build": build, "schools": schools}[sys.argv[1]]()
