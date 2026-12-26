"""Write docs/all_sources.md from data/extra/all_sources.csv: every source ever tried, and what became of it.

    python -m closecalls.extra.all_sources

The CSV was written by hand from the notes of the agents who tried the sources. Its column `fate` is one of the keys of FATES.
"""
from __future__ import annotations

import re

import pandas as pd

from ..geo import ROOT
from .common import NOT_SHARED

FATES = {"S": "Used in the study", "X": "Used in the extra checks", "H": "Used to check or to label", "N": "Open, not used", "P": "Needs a person", "C": "Closed to programs",
         "G": "Gone or never found"}
MEANS = {"S": "Votes, outcomes or links between places in the study itself.",
         "X": "New in December 2026. The study's numbers do not rest on them. See [`extra_sources.md`](extra_sources.md).",
         "H": "Read to check other data, to label a question or to trace a pair of towns.",
         "N": "We could read it. The last column says why we left it out.",
         "P": "An account, a key, money, terms that only a person can accept, a request to an office, or leave for something that this session may not do.",
         "C": "A robots file (the rules that a site sets for programs), the terms or a check for browsers keep programs out, or the site refused them or gave no answer. We did not try to get around that.",
         "G": "Taken offline, or looked for and not found."}
CARDS = (dict.fromkeys(("cannabis_shops", "casino_refused", "four_day_week"), "extra_rules_a")
         | dict.fromkeys(("smoke_free", "parking", "zoning_reform", "public_broadband"), "extra_rules_b") | {"oh_web_archive": "extra_oh_more_counties"})
CLOSED = NOT_SHARED | {"az_stifel", "fl_taxwatch", "in_referendums", "oh_web_archive", "or_cities"}       # lists that may not be passed on: they are marked wherever they are named


def linked(why: str) -> str:
    """The name of a list or table becomes a link to its card in docs/data. CARDS has the names that share a card. Lists that may not be passed on get a mark."""
    def card(m: re.Match) -> str:
        mark = " (not shared)" if m[2] or m[1] in CLOSED else ""
        for name in (f"votes_{m[1]}", f"extra_{m[1]}", m[1], CARDS.get(m[1])):
            if (ROOT / "docs" / "data" / f"{name}.md").exists():
                return f"[`{m[1]}`](data/{name}.md){mark}"
        return f"`{m[1]}`{mark}"
    return re.sub(r"`(\w+)`( \(not shared\))?", card, why)


def page(d: pd.DataFrame) -> str:
    cell = lambda x: str(x).replace("|", "/").strip()
    count = d["fate"].value_counts()
    out = ["# Every source we tried", "", f"{len(d)} sources, and what became of each. The table was made on 26 December 2026. Links lead to the place where we found a source, or tried to. "
           + linked("Names such as `wa_sos` are our own lists and tables. Each leads to a page that describes it. \"Not shared\" marks a list that we may not pass on."), "",
           "| What became of it | Sources | What that means |", "|---|--:|---|", *[f"| {name} | {count.get(k, 0)} | {MEANS[k]} |" for k, name in FATES.items()], ""]
    for group, g in d.groupby("group", sort=False):
        out += [f"## {group}", "", "| Source | What it holds | Years | What became of it |", "|---|---|---|---|"]
        for r in g.fillna("").itertuples():
            name = f"[{cell(r.name)}]({r.link})" if r.link else cell(r.name)
            out.append(f"| {name} | {cell(r.holds)} | {cell(r.years)} | **{FATES[r.fate]}.** {linked(cell(r.why))} |".replace("  ", " "))
        out.append("")
    return "\n".join(out)


def load() -> pd.DataFrame:
    d = pd.read_csv(ROOT / "data" / "extra" / "all_sources.csv", dtype=str).fillna("")
    if d["id"].duplicated().any() or d["name"].duplicated().any() or set(d["fate"]) - set(FATES) or d[["id", "group", "name", "holds", "why"]].eq("").any().any():
        raise ValueError("all_sources.csv: a source twice, an unknown fate or an empty cell")
    return d


if __name__ == "__main__":
    text = page(load())
    (ROOT / "docs" / "all_sources.md").write_text(text)
    print(text.split("\n## ")[0])
