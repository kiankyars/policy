"""Shared last step for every vote source: validate, link to government ids, save, report."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pandas as pd

from ..geo import ROOT, link
from ..schema import finish, report
from .private import cut

PUBLIC = ROOT / "data" / "votes"               # committed: public election records
PRIVATE = ROOT / "data" / "interim" / "votes"  # not committed: the source's terms restrict passing the file on


# Official titles sometimes name a private person: who filed a petition, whose pay or medical bill the town would cover.
# Names of schools, laws and memorials stay.
_PEOPLE = [(r"(?i)[\s,;|(\-]*\bfiled by\b.*", ""),
           (r"((?:Police|Public Safety) Officer),? [A-Z][a-z]+ [A-Z][a-z]+\b", r"\1"),
           (r"to [A-Z][^,]*, the widow of fallen firefighter [^,]*,", "to the widow of a fallen firefighter,")]
_ONLY = re.compile(r"(?i)\bfiled by\s*:?\s+(?!the\b|members\b|specified\b)|medical expenses for|salary increase to|widow of fallen")


def without_names(titles: pd.Series) -> pd.Series:
    """Question titles without the names of private people. Works on the few titles that hold one and leaves all others alone."""
    t = titles.astype("string").fillna("")
    for i in t.index[t.str.contains(_ONLY)]:
        for pattern, new in _PEOPLE:
            t.at[i] = re.sub(pattern, new, t.at[i])
    return t


def curl(out: Path, *args: str) -> None:
    """Download with curl. Only a whole file gets the name `out`, so one that was cut off is asked for again."""
    part = out.with_name(out.name + ".part")
    subprocess.run(["curl", "-fsSL", "--max-time", "180", "-A", "natural-experiments-research/0.1", "-o", str(part), *args], check=True)
    if not part.stat().st_size:
        raise ValueError(f"{out.name}: the site sent an empty file")
    part.rename(out)


def save(source: str, raw: pd.DataFrame, public: bool) -> pd.DataFrame:
    clean, rejected = finish(raw)
    clean = link(clean)
    clean["title"], rejected["title"] = without_names(clean["title"]), without_names(rejected["title"])      # after the ids are made
    clean["title"] = cut(clean)
    folder = PUBLIC if public else PRIVATE
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / f"{source}.csv.gz"
    if out.exists() and len(clean) < len(pd.read_csv(out, usecols=["vote_id"])):
        raise SystemExit(f"{source}: fewer votes than the list on disk. Is a download missing? To replace it anyway, delete {out} first.")
    clean.to_csv(out, index=False)
    rejected.to_csv(folder / f"{source}.rejected.csv.gz", index=False)
    print(f"== {source}\n{report(clean, rejected)}")
    can = clean["gov_type"] != "special_district"
    near = can & (clean["margin"].abs() < 10)
    print(f"linked to a government id: {clean.loc[can, 'linked'].mean():.1%} of {can.sum():,} measures"
          f" (within 10 points: passed {clean.loc[near & clean['passed'], 'linked'].mean():.1%},"
          f" failed {clean.loc[near & ~clean['passed'], 'linked'].mean():.1%})")
    miss = clean[can & ~clean["linked"]].groupby(["gov_name", "link_how"]).size().sort_values(ascending=False)
    if len(miss):
        print("largest unlinked:", "; ".join(f"{n} [{h}] x{k}" for (n, h), k in miss.head(12).items()))
    return clean
