"""Are the error bars honest? Run the estimator on many scrambled versions of the real data, where the truth is zero.

    python -m closecalls.calibrate 200

With honest 95% intervals about 5% of the scrambled runs "find" something. Writes data/results/calibration.csv.
Reads the scrambled file only, so it says nothing about real results.
"""
from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .analysis import RESULTS, ready, sample_new_money
from .geo import ROOT
from .rd import rd

OUTCOMES = {"hv_3": ["hv_trend"], "zc_m36": ["zc_trend"], "permits_1to3": [], "pop_y5": ["pop_trend"], "any_tax_after": [], "any_spend_after": [],
            "any_capital_after": [], "any_debt_after": [], "sch_borrowed_after": [], "sch_spend_after": [], "town_spend_after": [], "t_density": []}


def _run(a):
    y, covs, seed0, n = a
    d = ready(pd.read_parquet(ROOT / "data" / "interim" / "calibration.parquet", columns=["margin", "gov_id", "date", y, *covs]), y, covs).reset_index(drop=True)
    day = d.groupby(["gov_id", "date"]).ngroup().to_numpy()
    out = []
    for s in range(seed0, seed0 + n):
        coin = np.random.default_rng(s).choice([-1.0, 1.0], size=day.max() + 1)
        r = rd(d.assign(margin=d["margin"].to_numpy() * coin[day]), y, covs=covs)
        out.append(dict(outcome=y, seed=s, est=r["est"], se=r["se"], p=r["p"], h=r["h"]))
    return out


def main(n=200, only=None):
    v = pd.read_parquet(ROOT / "data" / "interim" / "wide_scrambled.parquet")
    want = {y: c for y, c in OUTCOMES.items() if (not only or y in only) and y in v}
    sample_new_money(v)[["margin", "gov_id", "date", *dict.fromkeys([*want, *(c for k in want.values() for c in k)])]].to_parquet(
        ROOT / "data" / "interim" / "calibration.parquet")
    jobs = [(y, c, s, 10) for s in range(1, n + 1, 10) for y, c in want.items()]
    with ProcessPoolExecutor(3) as ex:
        t = pd.DataFrame([r for b in ex.map(_run, jobs) for r in b])
    g = t.groupby("outcome")
    s = pd.DataFrame({"runs": g.size(), "false_alarms": g["p"].apply(lambda p: (p < 0.05).mean()), "at_1_percent": g["p"].apply(lambda p: (p < 0.01).mean()),
                      "true_spread": g["est"].std(), "stated_error": g["se"].median(), "average": g["est"].mean()}).reindex(list(want))
    s["stated_over_true"] = s["stated_error"] / s["true_spread"]
    s.reset_index().to_csv(RESULTS / "calibration.csv", index=False)
    print(s.round(4).to_string())


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 200, set(sys.argv[2:]))
