"""Our Missouri bond votes beside the register of bonds that the State Auditor keeps (https://auditor.mo.gov/Bonds/Index).

    python -m closecalls.extra.mo_auditor_bonds fetch     the index, and the pages of bonds that followed a vote in our lists (about 280 small PDF files)
    python -m closecalls.extra.mo_auditor_bonds build     day and count of the election on each page -> mo_auditor_bonds_pages.csv beside this file,
                                                          and the counts beside ours -> data/extra/second_source/mo_lists_vs_auditor.csv

The register holds every general obligation bond that a local government has issued since 1999: who, when, how much, and on which vote it rests. It has no
bonds paid from revenue and no defeats. So it is a second record of votes that passed, and no source of new ones.

Choices
- A bond belongs to a government by the name of the issuer (mo_auditor_bonds_names.csv, made by hand). Some school districts stand there under a legal name
  that does not say the place, for example "Consolidated School District No. 6" for Fox C-6. Districts elsewhere can have the same one, so a page counts only
  if it names the government's own county, or the county next door that the Sunrise schools reach into.
- Wanted are the pages of bonds registered within three years after a bond vote of the same government in our lists, won or lost, and those in ALSO.
- One issue can hold bonds of several votes, and several issues can rest on one vote. Each vote (government, day, yes, no) counts once.
- Pairs are made by government and day where each record has a single bond question that day, never by the shares. The amount of an issue is not that of a
  question, so amounts of issues are not used.
- On days with several questions a reader paired those that the page itself names, by the number, the amount or the purpose of the question, again without
  the shares (mo_auditor_bonds_by_hand.csv, 16 votes). Three votes of the register have no pair: two of St. Peters of 2006, which only the counts tell
  apart, and Raytown's of November 2022, whose page was looked for because the vote was so close.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

from ..geo import ROOT
from . import web
from .common import SECOND, compare

HERE = Path(__file__).with_suffix("")
FOLDER, LISTS = web.DIR / "mo_auditor_bonds", ("mo_more_counties", "mo_jackson", "mo_st_charles")
INDEX = "https://auditor.mo.gov/Bonds/SearchBonds?page=0&size=20000&SearchIssuedBy=&SearchYearStart=1999&SearchYearEnd=2026"
PAGE = "https://auditor.mo.gov/Bonds/ViewBondPdf/{}"
YEARS = 3
ALSO = {3973: "Reorganized School District R-6, 1999: Festus R-VI or another place?", 4034: "the same", 5719: "Festus R-VI", 6384: "St. Charles County Ambulance District", 6397: "Fox C-6?", 6443: "Fox C-6?",
        6486: "Fox C-6?", 7481: "Rock Township Ambulance District", 7869: "the same", 8386: "Lone Jack Fire Protection District", 8549: "Raytown, registered 40 months after the vote",
        4726: "De Soto 73, left out of our list because the share it needed is in doubt", 5886: "Hillsboro R-III, left out for the same reason", 5904: "the same", 5954: "the same"}
BY_EYE = {4049: [dict(election=pd.Timestamp("1999-04-06"), yes=4700, no=3238)]}      # the text layer of this scan reads "41700j"
COUNTY = re.compile(r"COUNT[YI]\S*\s*:?\s*(?:of\s+)?([A-Z][A-Za-z.,&' ]+?)(?:\s{2,}|\n|$)")
NEXT_DOOR = {"Sunrise R-IX": "St. Francois"}
MONTH = r"(January|February|March|April|May|June|July|August|September|October|November|December)"
DAY = re.compile(MONTH + r"\s*(\d{1,2})\s*[.,]?\s*((?:19|20)\d\d)", re.I)
ROMAN = re.compile(r"(?<![A-Za-z0-9.])(I{1,3}|IV|VI{0,3}|IX|X)\.(?=\s)")
COUNT, GAP = r"[\dlIO][\dlIO.,]*", r"[\s.:\u2026\-\u2013]*"
VOTES = re.compile(rf"(?:\((\d)\)\s*)?Yes{GAP}({COUNT})[\s;:.,\u2026]*No{GAP}({COUNT})", re.I)
TURNED = re.compile(rf"()({COUNT})\s*[-\u2013]\s*Yes[\s;:.,]*({COUNT})\s*[-\u2013]\s*No", re.I)          # "1,311 - YES 803 - NO"


def index() -> pd.DataFrame:
    """One row for each registration."""
    d = pd.DataFrame(json.loads((FOLDER / "index.json").read_text())["data"])
    return pd.DataFrame({"bonds_pk": d["bonds_pk"], "registered": pd.to_datetime(d["registration_date"]), "issuer": d["issued_by"].str.replace(r"\s+", " ", regex=True).str.strip(), "issue": d["amount"]})


def named(reg: pd.DataFrame) -> pd.DataFrame:
    """The registrations of the governments in our lists, with our name of the government."""
    names = pd.read_csv(f"{HERE}_names.csv")
    return pd.concat([reg[reg["issuer"].str.fullmatch(x.issuer, case=False)].assign(gov_name=x.gov_name) for x in names.itertuples()], ignore_index=True)


def ours(refused: bool = False) -> pd.DataFrame:
    """The three Missouri lists; `refused` adds the lines that they leave out because voters across a county line are missing."""
    ends = ("", ".rejected") if refused else ("",)
    d = [pd.read_csv(ROOT / "data" / "extra" / "votes" / f"{n}{e}.csv.gz", low_memory=False, dtype={"gov_id": str, "county": str, "covers": str}) for n in LISTS for e in ends]
    return pd.concat([x for x in d if len(x)], ignore_index=True).assign(date=lambda x: pd.to_datetime(x["date"]))


def wanted() -> pd.DataFrame:
    """The registrations whose pages are read."""
    reg, a = named(index()), ours(refused=True)
    a = a[a["mechanism"].eq("bond") & a["threshold"].gt(50)][["gov_name", "date"]].drop_duplicates()
    m = reg.merge(a, on="gov_name")
    after = m[(m["registered"] > m["date"]) & (m["registered"] <= m["date"] + pd.DateOffset(years=YEARS))]["bonds_pk"]
    return reg[reg["bonds_pk"].isin({*after, *ALSO})].drop_duplicates("bonds_pk").sort_values("bonds_pk")


def fetch() -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    web.get(INDEX, FOLDER / "index.json", least=100_000)
    w = wanted()
    for pk in w["bonds_pk"]:
        web.get(PAGE.format(pk), FOLDER / f"{pk}.pdf", least=1000)
    print(len(w), "pages")


def field(t: str, start: str, end: str) -> str:
    """What stands between two headings, on one line. Scans can lose the blanks in a heading."""
    gap = lambda s: r"\s*".join(map(re.escape, s.split()))
    m = re.search(rf"(?is){gap(start)}\s*[:.]?(.*?)(?={gap(end)})", t)
    return re.sub(r"\s+", " ", m.group(1)).strip() if m else ""


def number(s: str) -> int | None:
    s = re.sub(r"[.,\s]", "", s.replace("l", "1").replace("I", "1").replace("O", "0"))
    return int(s) if s.isdigit() else None


def parts(s: str) -> dict[str, str]:
    """The pieces behind roman numerals, or the whole under an empty name."""
    marks = list(ROMAN.finditer(s))
    return {m.group(1): s[m.end():(marks[i + 1].start() if i + 1 < len(marks) else len(s))] for i, m in enumerate(marks)} if marks else {"": s}


def elections(t: str) -> list[dict]:
    """The votes that a page names: day, yes, no. Nothing for bonds that replace older ones. A count that cannot be read is left empty."""
    days = field(t, "DATE OF ELECTION", "RESULTS")
    results = field(t, "RESULTS", "METHOD OF SALE")
    if not DAY.search(days):
        return []
    days, rows = {k: DAY.search(v) for k, v in parts(re.sub(r"ELECTIO\S*\s*$", "", days)).items()}, []
    named = {m.group().lower(): m for m in days.values() if m}
    for name, piece in parts(results).items():
        day = days.get(name) or (next(iter(named.values())) if len(named) == 1 else None)                 # "I. & II. April 02, 2019" names one day for both
        for m in VOTES.finditer(piece) if VOTES.search(piece) else TURNED.finditer(piece):
            rows.append(dict(election=pd.to_datetime(f"{day.group(1)} {day.group(2)} {day.group(3)}") if day else pd.NaT, yes=number(m.group(2)), no=number(m.group(3))))
    return rows or [dict(election=pd.NaT, yes=None, no=None)]


def text(pdf: Path) -> str:
    return subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout


def read() -> None:
    """Writes one line for each vote on each page, and one without a vote for bonds that replace older ones."""
    out, home = [], ours(refused=True).drop_duplicates("gov_name").set_index("gov_name")["county"].to_dict()
    for r in wanted().itertuples():
        t = text(FOLDER / f"{r.bonds_pk}.pdf")
        c = COUNTY.search(t)
        county = c.group(1).strip() if c else ""
        if county and not any(x in county for x in (home[r.gov_name], NEXT_DOOR.get(r.gov_name, home[r.gov_name]))):
            print(f"{r.bonds_pk}: {r.issuer} is in {county} County, not {r.gov_name}")
            continue
        said = field(t, "DATE OF ELECTION", "METHOD OF SALE")
        for q in BY_EYE.get(r.bonds_pk) or elections(t) or [dict(election=pd.NaT, yes=None, no=None)]:
            out.append(dict(bonds_pk=r.bonds_pk, registered=r.registered.date(), issuer=r.issuer, issue=r.issue, county=county, gov_name=r.gov_name, **q, on_the_page=said[:200]))
    d = pd.DataFrame(out).astype({"yes": "Int64", "no": "Int64"})
    d.to_csv(f"{HERE}_pages.csv", index=False)
    print("no county read:", *sorted(set(d.loc[d["county"].eq(""), "bonds_pk"])))
    print(d["bonds_pk"].nunique(), "pages,", int(d["yes"].notna().sum()), "votes on them; pages without a vote:", int(d["yes"].isna().sum()))


def second() -> pd.DataFrame:
    """The votes of the register, each once."""
    d = pd.read_csv(f"{HERE}_pages.csv", parse_dates=["election"])
    d = d[d["yes"].notna() & d["election"].notna()].sort_values("bonds_pk")
    d["refs"] = d.groupby(["gov_name", "election", "yes", "no"])["bonds_pk"].transform(lambda s: ", ".join(map(str, sorted(set(s)))))
    d = d.drop_duplicates(["gov_name", "election", "yes", "no"])
    kind = ours(refused=True).drop_duplicates("gov_name").set_index("gov_name")
    return pd.DataFrame(dict(state="MO", gov_name=d["gov_name"], gov_type=d["gov_name"].map(kind["gov_type"]), county=d["gov_name"].map(kind["county"]), date=d["election"], mechanism="bond",
                             title="bonds registered as " + d["issuer"], source_ref="auditor.mo.gov, bonds " + d["refs"], yes=d["yes"], no=d["no"], passed=True))


def by_list(a: pd.DataFrame, s: pd.DataFrame) -> pd.DataFrame:
    """Each bond vote of ours that needed more than half, beside whatever the register holds of that government and day: how many of those that passed it
    knows, how many with the very same counts, and how many of those that lost it holds as passed. Here days with several questions count too."""
    a = a[a["mechanism"].eq("bond") & a["threshold"].gt(50)]
    held = s.groupby(["gov_name", "date"])[["yes", "no"]].apply(lambda d: set(zip(d["yes"], d["no"]))).to_dict()
    alone = a.groupby(["gov_name", "date"])["vote_id"].transform("size").eq(1)
    known = [held.get((g, d), set()) for g, d in zip(a["gov_name"], a["date"])]
    a = a.assign(list=a["vote_id"].str.rsplit("-", n=1).str[0], day_known=[bool(k) for k in known], same_counts=[(y, n) in k for y, n, k in zip(a["yes"], a["no"], known)])
    won = a["passed"].astype(bool)
    return a.assign(passed_=won, known=won & a["day_known"], same=won & a["same_counts"], lost=~won, lost_but_registered=~won & (a["same_counts"] | alone & a["day_known"])
                    ).groupby("list")[["passed_", "known", "same", "lost", "lost_but_registered"]].sum()


def by_hand(a: pd.DataFrame, s: pd.DataFrame) -> pd.DataFrame:
    """The pairs of days with several questions, each with the counts that the page gives for this very question."""
    h = pd.read_csv(f"{HERE}_by_hand.csv")
    m = a.merge(h, on="vote_id", validate="one_to_one").merge(s[["gov_name", "date", "yes", "no", "source_ref", "title"]], left_on=["gov_name", "date", "yes_2", "no_2"], right_on=["gov_name", "date", "yes", "no"],
                                                               suffixes=("", "_2_"), validate="one_to_one")
    assert len(m) == len(h), "a count typed by hand is not on the page"
    share = 100 * m["yes_2"] / (m["yes_2"] + m["no_2"])
    return m.assign(yes_share=100 * m["yes"] / (m["yes"] + m["no"]), source_ref_2=m["source_ref_2_"], title_2=m["title_2_"], yes_share_2=share, passed_2=True, vote_id_2="", amount_2=float("nan"),
                    how="the page names the question: " + m["named_by"], same_winner=m["passed"].astype(bool)).assign(points_apart=lambda d: (d["yes_share"] - d["yes_share_2"]).abs())


def pairs() -> pd.DataFrame:
    a, s, name = ours(), second(), "mo_lists_vs_auditor"
    print(by_list(a, s).to_string())
    p = compare(a[a["mechanism"].eq("bond")], s, name)
    p = pd.concat([p, by_hand(a, s)[p.columns]], ignore_index=True).sort_values(["date", "gov_id", "vote_id"])
    p.to_csv(SECOND / f"{name}.csv", index=False)
    print(len(p), "with the days of several questions; same winner in", int(p["same_winner"].sum()), "; same counts in", int((p["yes"].eq(p["yes_2"]) & p["no"].eq(p["no_2"])).sum()))
    return p


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    else:
        read()
        pairs()
