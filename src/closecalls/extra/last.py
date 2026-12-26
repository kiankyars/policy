"""The last votes: open county archives that nobody had read until the results of the fresh votes were known.

    python -m closecalls.extra.last             winners drawn by lot: tries the code, shows how small an effect can be seen
    python -m closecalls.extra.last --unblind   the real votes

The plan is the block "The last votes" in docs/extra_sources_plan.md. These votes stay a set of their own: nothing here changes the fresh
votes, their numbers or what they decide. Results go to data/results/extra/blind or data/results/extra/real.
"""
from __future__ import annotations

import argparse

import pandas as pd

from .. import repairs
from ..analysis import ADJ, HEADLINES, ready, run_jobs, sample_new_money
from ..geo import ROOT
from ..panel import load_votes
from ..rd import government_day_weights, rd, scramble
from ..screen import screen
from .common import LAST, PRIVATE
from .fair import five_tests
from .fresh import CLOSE, OUT, gap, load_extra, may_be_known, one_copy, shows_defeats, too_small, with_outcomes
from .why import by_lot

WHAT = "all new taxes and bonds"


def last_votes() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(votes, which records show their defeats, how many questions each step left by list), by the rules of fresh.fresh_votes.

    A vote that the study or any fresh list may have is left out here, even where that list does not use it.
    """
    v = load_extra((LAST,))
    steps = {"in the list": v}
    v = v[v["gov_id"].notna() & ~v["gov_id"].astype(str).str.startswith("X") & v["gov_type"].ne("special_district")]
    steps["of a city, town, county or school district that we can identify"] = v
    sound, records = shows_defeats(v, pd.read_parquet(ROOT / "data" / "interim" / "wide.parquet", columns=["usable", "is_money", "new_or_renewal", "passed"]))
    steps["from a record that shows its defeats"] = v = v[sound]
    steps["one copy of each"] = v = one_copy(v, screen(v)[0]["usable"])
    for known in (load_votes(), load_extra()):
        v = v[~may_be_known(v, known)]
    steps["in no list of the study or of the fresh votes"] = v
    v = screen(v)[0]
    v = v[~repairs.zone_only(v) & ~too_small(v)].copy()
    v["w"] = government_day_weights(v)
    steps["new taxes and bonds, large enough, that pass the fairness screen"] = s = sample_new_money(v)
    steps["of these, within five points"] = s[s["margin"].abs() < CLOSE]
    count = pd.DataFrame({k: d["source"].value_counts() for k, d in steps.items()}).fillna(0).astype(int)
    return v, records, count.rename_axis("source").reset_index()


def numbers(study: pd.DataFrame, fresh: pd.DataFrame, last: pd.DataFrame) -> pd.DataFrame:
    """The main number for the last votes, for the fresh and the last together, and for all three sets, each beside its gap to the study."""
    old, new, end = (sample_new_money(d) for d in (study, fresh, last))
    later = pd.concat([new, end], ignore_index=True)
    samples = {"last": end, "fresh": new, "fresh and last": later, "study": old, "all three": pd.concat([old, later], ignore_index=True)}
    jobs = [(s, dict(what=WHAT, sample=name, spec=spec), kw) for name, s in samples.items()
            for spec, kw in (("home values, 3 years", dict(y="hv_3", covs=ADJ)), ("home values, 3 years before (should be zero)", dict(y="hv_-3")))]
    gaps = [dict(what=WHAT, sample=f"gap: {name} less study", spec="home values, 3 years", **gap(samples[name], old, "hv_3", ADJ)) for name in ("last", "fresh and last")]
    return pd.concat([run_jobs(jobs), pd.DataFrame(gaps)], ignore_index=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--unblind", action="store_true")
    a = ap.parse_args(argv)
    folder = OUT / ("real" if a.unblind else "blind")
    folder.mkdir(parents=True, exist_ok=True)

    def out(name, t):
        t.to_csv(folder / f"{name}.csv", index=False)
        print(f"\n== {name}\n{t.round(4).to_string(max_colwidth=50)}")

    votes, records, count = last_votes()
    out("last_count", count)
    records.to_csv(folder / "last_records.csv", index=False)
    study, last = with_outcomes(votes)
    fresh = pd.read_parquet(PRIVATE / "fresh_real.parquet")
    if not a.unblind:
        last = scramble(last).drop(columns=[c for c in ("yes", "no", "yes_share") if c in last])
        last["passed"] = last["margin"] >= 0
    last.to_parquet(PRIVATE / f"last_{folder.name}.parquet", index=False)
    out("last_numbers", numbers(study, fresh, last))
    s = sample_new_money(last)
    out("last_lot", by_lot(s, rd(ready(s, "hv_3", ADJ), "hv_3", covs=ADJ)))                  # with so few votes the interval alone says too much
    out("last_tests", five_tests(last, HEADLINES[:1]))


if __name__ == "__main__":
    main()
