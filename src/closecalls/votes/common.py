"""Shared last step for every vote source: validate, link to government ids, save, report."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from ..geo import ROOT, link
from ..schema import finish, report

PUBLIC = ROOT / "data" / "votes"               # committed: public election records
PRIVATE = ROOT / "data" / "interim" / "votes"  # not committed: the source's terms restrict passing the file on


def save(source: str, raw: pd.DataFrame, public: bool) -> pd.DataFrame:
    clean, rejected = finish(raw)
    clean = link(clean)
    folder = PUBLIC if public else PRIVATE
    folder.mkdir(parents=True, exist_ok=True)
    clean.to_csv(folder / f"{source}.csv.gz", index=False)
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
