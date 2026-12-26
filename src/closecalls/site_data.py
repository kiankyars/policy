"""Gather what the web page shows into site/: results.json, and close_votes.csv with every close vote from the lists that may be shared, the study's
and those collected later (docs/extra_sources.md).

    python -m closecalls.site_data [--blind]

The page holds only aggregated results and the votes themselves. It never shows the outcome of a single place, which is mostly noise.
"""
from __future__ import annotations

import argparse
import json
import re

import numpy as np
import pandas as pd
from rapidfuzz import fuzz

from .analysis import RESULTS, sample_new_money
from .extra.second_records import traced
from .extra.sources import STUDY
from .geo import ROOT, load_govs

SITE = ROOT / "site"
PUBLIC, LATER = ({f.name.split(".")[0] for folder in folders for f in (ROOT / folder).glob("*.csv.gz")} for folders in (["data/votes"], ["data/extra/votes", "data/extra/votes_last"]))
CLOSE = 2.0
# The winner is right, but another count is known: Placerville CA 2014 and Grapevine TX 2017 (docs/pairs.md), Northwest ISD TX 2021 (docs/deviations.md).
OTHER_COUNT = {"ca_ceda-8df27322b1", "tx_brb-9286e60236", "tx_brb-0be471532f"}
SHOWN = ["est", "lo", "hi"]
# What the page draws from each table: the rows, and the columns beside the estimate. Everything else is in data/results/real.
PICTURES = ["hv_3", "sch_capital_after", "permits_1to3", "pop_y5"]
WANTED = {
    "primary": (lambda t: t["y"].isin(PICTURES), ["y", "spec", *SHOWN]),
    "first_stage": (lambda t: t["y"].isin(PICTURES) & t["measure"].eq("all"), ["y", "measure", *SHOWN]),
    "bins": (lambda t: t["outcome"].isin(PICTURES) & (t["margin"].abs() <= 12), ["outcome", "margin", "mean", "se", "n"]),
    "lines": (lambda t: t["outcome"].isin(PICTURES), ["outcome", "h", "at_zero_no", "at_zero_yes", "slope_no", "slope_yes"]),
    "event_study": (lambda t: t["series"].eq("Home values"), ["series", "at", *SHOWN]),
    "first_stage_by_year": (lambda t: t["who"].eq("School districts") & t["measure"].isin(["bonds", "taxes"]), ["who", "measure", "outcome", "at", *SHOWN]),
    "value_per_dollar": (lambda t: t["what"].str.startswith("dollars per dollar"), ["bonds", "what", *SHOWN]),
    "atlas": (lambda t: t["role"].eq("effect"), ["purpose", "outcome", "role", "reading", *SHOWN]),
    "explore": (lambda t: t["est"].notna(), ["question", "outcome", "when", "smallest_detectable", *SHOWN]),
    "method_test": (lambda t: t["outcome"].eq("Home values, 3 years"), ["outcome", "what", "towns", *SHOWN]),
    "look_alike_schools": (lambda t: t["votes"].eq("every state"), ["what", "outcome", "words", *SHOWN]),
    "after_a_loss": (lambda t: t["value"].notna(), ["places", "what", "value"]),
}


def records(t: pd.DataFrame, digits: int = 5) -> list[dict]:
    t = t.copy()
    for c in t.select_dtypes("number"):
        t[c] = t[c].astype(float).round(digits)
    return json.loads(t.to_json(orient="records"))


def short_title(t: str, most: int = 170) -> str:
    """The question as a reader wants it: one line, no list codes, cut between words."""
    t = re.sub(r"\s+", " ", str(t)).strip()
    start = " ".join(t.split()[:5])
    again = t.find(start, len(start)) if len(start) >= 25 else -1       # some lists give the question twice, a short and a long version
    t = t[:again].rstrip(" |:;,-") if again > 0 else t
    first = t.split(" | ")[0].strip()
    t = first if len(first) >= 25 else t.replace(" | ", ": ")
    t = re.sub(r"\s*\[[^\]]*\]", "", t)                          # the Texas list repeats its own code for the purpose in brackets
    if t.isupper():
        t = t[0] + t[1:].lower()
    return t if len(t) <= most else t[:most].rsplit(" ", 1)[0].rstrip(",;:- ") + " …"


def county_name(county, counties) -> str:
    """'Summit' for SUMMIT, Summit County and the like; the counties of a district that lies in several, joined by commas."""
    out = []
    for n in counties.split("|") if isinstance(counties, str) else [county] if isinstance(county, str) else []:
        n = re.sub(r"(?i)\s+(county|parish)$", "", re.sub(r"\s+", " ", n)).strip().title()
        n = re.sub(r"\bMc([a-z])", lambda m: "Mc" + m[1].upper(), re.sub(r"^(St|Saint)\.? ", "St. ", n))
        if n and not any(fuzz.ratio(n, o) >= 88 for o in out):                # the same county under two spellings
            out.append(n)
    return ", ".join(out)


def known_wrong() -> set[str]:
    """Votes whose count a second record proved wrong or incomplete, and later votes in which a reader found a mistake or could not settle who won.
    The lists keep them as they were, since the results were known by then."""
    t, read = traced(), pd.read_csv(ROOT / "data" / "extra" / "readers_votes.csv")
    second = t["finding"].eq("second right") & t["vote_id"].str.rsplit("-", n=1).str[0].isin(STUDY)
    return {*t.loc[second | t["finding"].eq("both partial"), "vote_id"], *read.loc[read["verdict"].eq("wrong") | read["winner"].eq("open"), "vote_id"], *OTHER_COUNT}


def close_votes(v: pd.DataFrame, later: pd.DataFrame, wrong: set[str] = frozenset()) -> pd.DataFrame:
    """Votes within CLOSE points of the share they needed, from lists that may be shared, closest first. `later` holds the votes found after the study was
    finished. They are in none of its numbers and carry a 1 in the column of that name. Votes in `wrong` are left out, so that nobody looks up a wrong count.

    `by` is the gap between yes and no where half is enough, and otherwise the number of yes votes above or below what was needed.
    """
    s = pd.concat([d[d["source"].isin(lists)].assign(later=k) for k, (d, lists) in enumerate(((sample_new_money(v), PUBLIC), (sample_new_money(later), LATER)))])
    s = s[(s["margin"].abs() <= CLOSE) & s["yes"].notna() & s["no"].notna() & ~s["vote_id"].isin(wrong)].reset_index(drop=True)
    cast = s["yes"] + s["no"]
    half = s["threshold"].sub(50).abs() < 0.01
    needed = s["threshold"].where((s["threshold"] - 200 / 3).abs() > 0.01, 200 / 3)               # two thirds is stored as 66.6667
    s["by"] = np.where(half, (s["yes"] - s["no"]).abs(), np.ceil((s["yes"] - needed / 100 * cast).abs() - 1e-9)).astype(int)
    s["away"] = s["margin"].abs()
    s["date"] = s["date"].dt.strftime("%Y-%m-%d")
    s["title"] = s["title"].map(short_title)
    g = load_govs().drop_duplicates("gov_id").set_index("gov_id")
    s["county"] = [county_name(a, b) for a, b in zip(s["gov_id"].map(g["county"]), s["gov_id"].map(g["counties"]))]
    out = s.sort_values(["by", "away", "date"], ascending=[True, True, False])
    out = out[["state", "county", "gov_name", "gov_type", "date", "purpose", "mechanism", "title", "yes", "no", "threshold", "passed", "by", "later"]].copy()
    out["yes"], out["no"], out["passed"] = out["yes"].astype(int), out["no"].astype(int), out["passed"].astype(int)
    out["threshold"] = out["threshold"].round(2)
    return out


def fresh(blind: bool) -> list[dict]:
    """The main test on votes that the study never used, beside the study's own numbers. See docs/extra_sources.md."""
    t = pd.read_csv(RESULTS / "extra" / ("blind" if blind else "real") / "fresh_numbers.csv")
    return records(t.loc[t["spec"].eq("home values, 3 years") & t["sample"].isin(["study", "fresh", "together"]), ["what", "sample", *SHOWN]])


def closer() -> list[dict]:
    """The later votes looked at more closely: near the line and farther from it, homes in the rest of the county, and without the votes that may hold errors."""
    line, homes, errors = (pd.read_csv(RESULTS / "extra" / "real" / f"{n}.csv") for n in ("closer_line", "around_homes", "closer_errors"))
    line = line[line["sample"].eq("fresh votes") & line["check"].eq("plain difference")].set_index("detail")
    homes = homes[homes["sample"].eq("fresh votes") & homes["window"].eq("chosen for each row") & homes["when"].eq("three years after")].set_index(["index", "what"])
    index = {"Zillow": "Zillow, by ZIP code", "FHFA": "FHFA, by census tract"}
    rows = {"Within one point of the line": line.loc["within one point"], "One to five points from it": line.loc["from one to five points"]}
    rows |= {f"Rest of the county ({k})": homes.loc[(v, "homes in the rest of its county")] for k, v in index.items()}
    rows |= {f"Place minus the rest ({k})": homes.loc[(v, "the place less the rest of its county")] for k, v in index.items()}
    rows["Without errors and open cases"] = errors.set_index("detail").loc["also without those in which something is open"]
    return [dict(name=k, **{c: round(float(r[c]), 5) for c in ("est", "lo", "hi")}) for k, r in rows.items()]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--blind", action="store_true", help="fill the page with scrambled results, to test it")
    a = ap.parse_args()
    folder = RESULTS / ("blind" if a.blind else "real")
    SITE.mkdir(exist_ok=True)
    data = {"blind": a.blind, "facts": json.loads((folder / "facts.json").read_text())}
    for name, (rows, columns) in WANTED.items():
        got = pd.read_csv(folder / f"{name}.csv")
        data[name] = records(got.loc[rows(got), columns])
    data["fresh"], data["closer"] = fresh(a.blind), [] if a.blind else closer()
    (SITE / "results.json").write_text(json.dumps(data, separators=(",", ":")))
    print((SITE / "results.json").stat().st_size // 1024, "KB of results")
    if not a.blind:
        interim = ROOT / "data" / "interim"
        votes = pd.read_parquet(interim / "wide.parquet"), pd.concat([pd.read_parquet(f) for f in (interim / "extra" / "fresh_real.parquet", interim / "extra" / "last_real.parquet") if f.exists()], ignore_index=True)
        close_votes(*votes, known_wrong()).to_csv(SITE / "close_votes.csv", index=False)
        print((SITE / "close_votes.csv").stat().st_size // 1024, "KB of votes")


if __name__ == "__main__":
    main()
