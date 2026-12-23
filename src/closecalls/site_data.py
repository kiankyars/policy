"""Gather what the web page shows into site/: results.json, and close_votes.csv with every close vote from public lists.

    python -m closecalls.site_data [--blind]

The page holds only aggregated results and the votes themselves. It never shows the outcome of a single place, which is mostly noise.
"""
from __future__ import annotations

import argparse
import json
import re

import numpy as np
import pandas as pd

from .analysis import RESULTS, sample_new_money
from .geo import ROOT

SITE = ROOT / "site"
PUBLIC = {f.name.split(".")[0] for f in (ROOT / "data" / "votes").glob("*.csv.gz")}
CLOSE = 2.0


def records(t: pd.DataFrame, digits: int = 5) -> list[dict]:
    t = t.copy()
    for c in t.select_dtypes("number"):
        t[c] = t[c].astype(float).round(digits)
    return json.loads(t.to_json(orient="records"))


def short_title(t: str, most: int = 170) -> str:
    """The question as a reader wants it: one line, no list codes, cut between words."""
    t = re.sub(r"\s+", " ", str(t)).strip()
    first = t.split(" | ")[0].strip()
    t = first if len(first) >= 25 else t.replace(" | ", ": ")
    t = re.sub(r"\s*\[[^\]]*\]", "", t)                          # the Texas list repeats its own code for the purpose in brackets
    if t.isupper():
        t = t[0] + t[1:].lower()
    return t if len(t) <= most else t[:most].rsplit(" ", 1)[0].rstrip(",;:- ") + " …"


def close_votes(v: pd.DataFrame) -> pd.DataFrame:
    """Votes within CLOSE points of the share they needed, from lists that may be shared, closest first.

    `by` is the gap between yes and no where half is enough, and otherwise the number of yes votes above or below what was needed.
    """
    s = sample_new_money(v)
    s = s[(s["margin"].abs() <= CLOSE) & s["source"].isin(PUBLIC) & s["yes"].notna() & s["no"].notna()].copy()
    cast = s["yes"] + s["no"]
    half = s["threshold"].sub(50).abs() < 0.01
    needed = s["threshold"].where((s["threshold"] - 200 / 3).abs() > 0.01, 200 / 3)               # two thirds is stored as 66.6667
    s["by"] = np.where(half, (s["yes"] - s["no"]).abs(), np.ceil((s["yes"] - needed / 100 * cast).abs() - 1e-9)).astype(int)
    s["away"] = s["margin"].abs()
    s["date"] = s["date"].dt.strftime("%Y-%m-%d")
    s["title"] = s["title"].map(short_title)
    out = s.sort_values(["by", "away", "date"], ascending=[True, True, False])
    out = out[["state", "gov_name", "gov_type", "date", "purpose", "mechanism", "title", "yes", "no", "threshold", "passed", "by"]].copy()
    out["yes"], out["no"], out["passed"] = out["yes"].astype(int), out["no"].astype(int), out["passed"].astype(int)
    out["threshold"] = out["threshold"].round(2)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--blind", action="store_true", help="fill the page with scrambled results, to test it")
    a = ap.parse_args()
    folder = RESULTS / ("blind" if a.blind else "real")
    SITE.mkdir(exist_ok=True)
    data = {"blind": a.blind, "facts": json.loads((folder / "facts.json").read_text())}
    for name in ("primary", "same_places", "measures_of_value", "event_study", "first_stage", "first_stage_by_year", "atlas", "balance", "checks", "credibility", "composition", "bins", "lines",
                 "second_tries", "second_tries_jump", "per_lasting_yes", "value_per_dollar", "share_needed", "benchmarks", "published_recipe", "method_test", "explore", "after_a_loss"):
        f = folder / f"{name}.csv"
        if f.exists():
            data[name] = records(pd.read_csv(f))
    (SITE / "results.json").write_text(json.dumps(data, separators=(",", ":")))
    print((SITE / "results.json").stat().st_size // 1024, "KB of results")
    if not a.blind:
        close_votes(pd.read_parquet(ROOT / "data" / "interim" / "wide.parquet")).to_csv(SITE / "close_votes.csv", index=False)
        print((SITE / "close_votes.csv").stat().st_size // 1024, "KB of votes")


if __name__ == "__main__":
    main()
