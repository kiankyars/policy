"""Minnesota: questions of the cities of Minneapolis and Duluth and of their school districts, 1997 to 2015, from the two cities' own pages.

Votes. The study's mn_sos has Minnesota's local questions since August 2016, from the files of the Secretary of State, whose sites are closed to us.
Of 245 sites of counties, cities and school districts that were tried, only these two cities show counts of questions from before that month.
Minneapolis has pages for 1993, 1997 and each year since 2000, with the words of every question, the count and who won. Duluth has the reports of its
city clerk since 1999, which print "Question 1" and no more. The card (docs/data/extra_last_minnesota.md) says which sites were tried and what is missing.

last_minnesota_votes.csv is a hand-made table with one line for each question of the two sites: file, government, kind, words and count. load() looks up
each count in its file and stops if it is not there. Column `read` is "scan" where the page is a picture; load() does not test these lines.
Column `words`: "report" where the page quotes the ballot, else a paper from before the count that says what is asked. `left_out`: why a question is
not used. `said`: the page says who won, and load() checks that against the count.
last_minnesota_files.csv says where each file came from.

    python -m closecalls.extra.last_minnesota fetch | build | second

Law (Minnesota Statutes).
  schools      126C.17, subdivision 9. More than half of those who vote on the question must agree that the district raises more for its running costs.
  bonds        475.58, subdivision 1. More than half of those who vote on the question.
  city taxes   275.73. More than half of those who vote on the question.
  charter      410.12, subdivision 4. At least 51 percent of the votes on the question. But 410.121 (since 1969) asks for 55 percent to change the rules
               of a charter that forbid the sale of liquor or wine in some areas. Charter Amendments 173 and 175 changed Minneapolis's rules on liquor
               and wine. The city's own page names 55 percent for the next change of these rules, in 2018.

New or renewal. "Renew the expiring authority" is a renewal, also where the sum rises with prices. "Revoke the existing authority and approve the increase"
is new, and the title says that it replaces an older one. mn_sos does the same.
"""
from __future__ import annotations

import sys

import pandas as pd

from ..geo import link
from ..panel import load_votes
from ..schema import computed_result
from . import web
from .common import SECOND, compare, save_extra
from .last_wisconsin import _numbers

HERE = __file__.removesuffix(".py")
CODES = {"Hennepin": "27053", "St. Louis": "27137"}
KINDS = {                                                       # kind: mechanism, how the title begins
    "bond": ("bond", "Bonds, $140 million: "),
    "operating levy": ("levy_limit_override", "Operating levy, renewal: "),
    "larger levy": ("levy_limit_override", "Operating levy, replaces existing authority: "),
    "school levy": ("property_tax", "School levy (which kind is not told), "),
    "city levy": ("property_tax", "City property tax for "),
    "charter": ("governance", ""),
    "school board": ("governance", ""),
    "alcohol": ("alcohol", ""),
}


def fetch():
    for f, url in pd.read_csv(f"{HERE}_files.csv").values:
        web.get(url, web.DIR / f)


def _found(v: pd.DataFrame) -> pd.DataFrame:
    """The table, if every count that a program can read is in its file."""
    lost = [f"{r.file}: {r.yes} to {r.no}" for r in v.itertuples() if not getattr(r, "read", "") and not any({str(r.yes), str(r.no)} <= n for n in _numbers(r.file))]
    if lost:
        raise ValueError(f"{len(lost)} counts are not in their files: {lost[:12]}")
    return v


def votes() -> pd.DataFrame:
    v = _found(pd.read_csv(f"{HERE}_votes.csv", keep_default_na=False))
    v["passed"] = computed_result(v["yes"], v["no"], v["needed"].astype(float))
    wrong = v[v["said"].ne("") & v["said"].ne(v["passed"].map({True: "passed", False: "failed"}))]
    if len(wrong):
        raise ValueError(f"the page names another winner: {wrong[['date', 'question', 'said']].to_dict('records')}")
    return v


def load() -> pd.DataFrame:
    v = votes()
    out = v["left_out"].ne("")
    print("left out, and how many of them won:")
    print(v[out].groupby("left_out")["passed"].agg(questions="size", won="sum").to_string())
    v = v[~out].reset_index(drop=True)
    title = v["kind"].map(lambda k: KINDS[k][1]) + v["question"]
    words = v["words"].map(lambda w: "" if w == "report" else f"; words of the question: {w}")
    return pd.DataFrame({
        "source": "last_minnesota",
        "source_ref": v["file"] + v["unofficial"].map(lambda u: " (unofficial)" if u else "") + words + v["note"].map(lambda n: f" ({n})" if n else "") + ": " + v["government"] + ", " + title,
        "state": "MN", "date": v["date"], "gov_name": v["government"], "gov_type": v["gov_type"], "district_kind": pd.NA, "county": v["county"],
        "title": title, "mechanism": v["kind"].map(lambda k: KINDS[k][0]), "purpose": v["purpose"].replace("", "other"), "new_or_renewal": v["renewal"].replace("", "unknown"),
        "amount": pd.to_numeric(v["amount"], errors="coerce"), "amount_kind": v["kind"].map(lambda k: "principal" if k == "bond" else pd.NA),
        "yes": v["yes"], "no": v["no"], "threshold": v["needed"].astype(float), "passed": v["passed"],
        "passed_basis": v["said"].map(lambda s: "official" if s else "computed"), "covers": v["county"].map(CODES),
    })


def build():
    save_extra("last_minnesota", load(), public=True)


def second() -> pd.DataFrame:
    """The study's votes (mn_sos) beside the counts that cities and Anoka County print themselves: last_minnesota_second.csv.

    A pair is safe where each record has one question of the place that day. Else the title or the number of the question singles out the partner: the
    state's list carries both. Shares and winners were not used. Duluth's page of 2018 counts the voters of the city but not those of the towns in the
    same school district, so its three questions stand in a file of their own.
    """
    study = load_votes(["mn_sos"])
    t = _found(pd.read_csv(f"{HERE}_second.csv", keep_default_na=False))
    t = t.assign(state="MN", county="", gov_name=t["government"], title=t["question"], passed=pd.NA, amount=float("nan"),
                 source_ref=t["file"] + t["unofficial"].map(lambda u: " (unofficial)" if u else "") + ": " + t["government"] + ", " + t["question"])
    whole = t[t["part"].eq("")]
    m = compare(study, whole, "mn_sos_vs_last_minnesota")
    more = []
    for q in link(t.assign(date=pd.to_datetime(t["date"]))).itertuples():
        if q.source_ref in set(m["source_ref_2"]):
            continue
        ours = study[study["gov_id"].eq(q.gov_id) & study["date"].eq(q.date)]
        text = ours["source_ref"].str.upper() + " | " + ours["title"].str.upper()
        ours = ours[text.str.contains(q.question.upper(), regex=False)]
        if len(ours) != 1:
            print("not paired:", q.source_ref, len(ours))
            continue
        r, share = ours.iloc[0].to_dict(), 100 * q.yes / (q.yes + q.no)
        won = share > 50 if r["threshold"] == 50 else share >= r["threshold"]
        more.append({c: r[c] for c in m.columns if c in r} | {"source_ref_2": q.source_ref, "title_2": q.title, "yes_2": q.yes, "no_2": q.no, "yes_share_2": share, "passed_2": won,
                                                              "same_winner": bool(r["passed"]) == won, "points_apart": abs(r["yes_share"] - share), "how": "same title or number of the question"})
    m = pd.concat([m, pd.DataFrame(more)], ignore_index=True).sort_values(["date", "gov_id", "vote_id"])
    part = m["source_ref_2"].isin(t.loc[t["part"].ne(""), "source_ref"])
    m[~part].to_csv(SECOND / "mn_sos_vs_last_minnesota.csv", index=False)
    m[part].to_csv(SECOND / "mn_sos_vs_last_minnesota_parts.csv", index=False)
    for name, d in (("whole place", m[~part]), ("part of the place", m[part])):
        near = d["margin"].abs() < 5
        print(f"{name}: {len(d)} votes, {int(d['same_winner'].sum())} with the same winner; within 5 points {near.sum()}, same winner {int(d.loc[near, 'same_winner'].sum())}; "
              f"equal counts {(d['yes'].eq(d['yes_2']) & d['no'].eq(d['no_2'])).sum()}")
    return m


if __name__ == "__main__":
    {"fetch": fetch, "build": build, "second": second}[sys.argv[1]]()
