"""What would settle it: which votes a later test can use, and how much it can see.

    python -m closecalls.extra.settle      files settle_votes.csv and settle_strength.csv in data/results/extra/real (about two minutes)

The test stands in docs/extra_sources_plan.md ("What would settle it"): new taxes and bonds held so late that no index of home values shows the third year after
the vote, each place measured against the rest of its county, in windows of 5 and of 9 points, with and without the votes within one point of the line. It
confirms a fall if all four intervals lie below zero. It speaks against a fall as large as 3% if the interval of either window lies wholly above -3%.

How much can it see? The votes of the test borrow their home values from older votes, drawn by lot, so what follows a vote has nothing to do with who won. Then a fall
of a known size is put on the winners and the test is run. This uses the days, places and margins of the later votes, and nothing of what followed them.
"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from ..analysis import ADJ, POWER, WORKERS, ready, sample_new_money
from ..geo import ROOT
from ..rd import rd
from .around import add_rest
from .common import PRIVATE
from .fresh import OUT

START = "2023-12-01"                                      # on 26 December 2026 the monthly index ends in November 2026: from here on no third year is on file
ENDS = {"2024-12-31": 2027, "2025-12-31": 2028, "2026-12-31": 2029}        # last day of the votes, and the year at whose end their three years are over
SPANS = {"window of 5 points": 5.0, "window of 9 points": 9.0}
NEAR, DRAWS, FALLS = 1.0, 400, (0.0, 0.01, 0.02, 0.03, 0.05)
AFTER, TREND = "main_gap_after", "main_gap_trend"         # the place less the rest of its county, index as in the main number


def all_sets() -> pd.DataFrame:
    """New taxes and bonds of the study and of the fresh lists, with the home values of the place less those of the rest of its county."""
    rest = {u: pd.read_parquet(PRIVATE / f"rest_{u}.parquet") for u in ("tract", "zip")}
    keep = ["gov_id", "gov_type", "state", "date", "margin", "passed", "hv_3", "hv_source", "zc_trend", "za_m36", *ADJ]
    both = [pd.read_parquet(f) for f in (ROOT / "data" / "interim" / "wide.parquet", PRIVATE / "fresh_real.parquet")]
    return pd.concat([add_rest(sample_new_money(v)[keep].reset_index(drop=True), rest) for v in both], ignore_index=True)


def second_windows() -> dict[str, float]:
    """The wider window that the interval needs, as many times the first one as in the main numbers."""
    n = pd.read_csv(OUT / "real" / "fresh_numbers.csv").query("what == 'all new taxes and bonds' and spec == 'home values, 3 years'").set_index("sample")
    return {name: h * n.loc[who, "b"] / n.loc[who, "h"] for (name, h), who in zip(SPANS.items(), ("fresh", "study"))}


def _tries(a) -> list[dict]:
    """The test on borrowed home values. A fall of any size moves number and interval alike, so one run serves for all sizes."""
    votes, lent, wide, seeds = a
    rows = []
    day = pd.factorize(votes["gov_id"] + votes["date"].astype(str))[0]                      # questions of one place on one day share what follows
    for seed in seeds:
        rng = np.random.default_rng(seed)
        got = lent.iloc[rng.integers(0, len(lent), day.max() + 1)][[AFTER, TREND]].to_numpy()[day]
        d = votes.assign(**{AFTER: got[:, 0], TREND: got[:, 1]})
        for name, h in SPANS.items():
            for without in (0.0, NEAR):
                r = rd(ready(d[d["margin"].abs() >= without], AFTER, [TREND]), AFTER, covs=[TREND], h=h, b=wide[name])
                rows.append(dict(seed=seed, window=name, without=without, **{k: r[k] for k in ("est", "se", "lo", "hi", "eff_left", "eff_right")}))
    return rows


def strength(votes: pd.DataFrame, lent: pd.DataFrame, wide: dict[str, float]) -> pd.DataFrame:
    """How often the test would confirm a true fall of each size, and how often it would speak against one of 3 percent."""
    with ProcessPoolExecutor(WORKERS) as ex:
        t = pd.DataFrame([r for part in ex.map(_tries, ((votes, lent, wide, range(i, DRAWS, WORKERS * 4)) for i in range(WORKERS * 4))) for r in part])
    lo, hi = (t.pivot(index="seed", columns=["window", "without"], values=k) for k in ("lo", "hi"))
    whole = [(w, 0.0) for w in SPANS]
    used = t[t["without"].eq(0)].groupby("window")[["eff_left", "eff_right"]].first().sum(axis=1)
    see = t[t["without"].eq(0)].groupby("window")["se"].mean() * POWER
    return pd.DataFrame([dict(true_fall=x, confirmed=float((hi - x < 0).all(axis=1).mean()), speaks_against_3=float((lo[whole] - x > -0.03).any(axis=1).mean()),
                              **{f"votes in the {w}": int(used[w]) for w in SPANS}, **{f"seen in 4 of 5 tries, {w}": float(see[w]) for w in SPANS}) for x in FALLS])


def main():
    v = all_sets()
    known = v[~v["gov_type"].eq("county") & v[[AFTER, TREND]].notna().all(axis=1) & v["margin"].abs().lt(9) & v["date"].lt(START)]
    print(f"{len(known):,} older votes lend their home values")
    wide, counts, rows = second_windows(), [], []
    for end, over in ENDS.items():
        d = v[v["date"].between(START, end)]
        close, near = d[d["margin"].abs() < 5], d[~d["gov_type"].eq("county") & d[TREND].notna()].reset_index(drop=True)
        counts.append(dict(first=START, last=end, over_at_the_end_of=over, close_votes=len(close), known_already=int((close["hv_3"].notna() | close[AFTER].notna() | close["za_m36"].notna()).sum()),
                           with_both_indexes=int(near["margin"].abs().lt(5).sum())))
        rows.append(strength(near, known, wide).assign(last=end))
    for name, t in dict(votes=pd.DataFrame(counts), strength=pd.concat(rows, ignore_index=True)).items():
        t.to_csv(OUT / "real" / f"settle_{name}.csv", index=False)
        print(f"\n== {name}\n{t.round(3).to_string()}")


if __name__ == "__main__":
    main()
