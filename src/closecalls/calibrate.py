"""Are the error bars honest? Run the estimator on many scrambled versions of the real data, where the truth is zero.

    python -m closecalls.calibrate 200
    python -m closecalls.calibrate 200 --neighbours
    python -m closecalls.calibrate 400 --joint

With honest 95% intervals about 5% of the scrambled runs "find" something. Writes data/results/calibration.csv.
The usual scrambling tosses one coin per government and day. `--neighbours` is a harsher test: every vote in a county on
one day gets the same coin, as if neighbours always chose alike, while they share a housing market. It writes
calibration_neighbours.csv, with error bars clustered by government and by county. `--joint` does the same for the tests that
look at many facts at once and for the dollars-per-dollar estimate (calibration_joint.csv).
Reads the scrambled file only, so it says nothing about real results.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .analysis import ADJ, BALANCE, RESULTS, near, ready, sample_new_money
from .geo import ROOT
from .panel import county_of
from .rd import influence, joint, per_unit, rd

# label: outcome, covariates
SPECS = {"home values, 3 years": ("hv_3", ADJ), "home values, 3 years, unadjusted": ("hv_3", []), "home values, 3 years, neighbours too": ("hv_3", near(3)),
         "home values, 3 years, Zillow only": ("zc_m36", ["zc_trend"]),
         "permits, years 1-3": ("permits_1to3", []), "permits, years 1-3, adjusted": ("permits_1to3", ["permits_level"]),
         "population, 5 years": ("pop_y5", []), "population, 5 years, adjusted": ("pop_y5", ["pop_trend"]), "population, census to census": ("pop_census", []),
         "local tax": ("any_tax_after", []), "total spending": ("any_spend_after", []), "building": ("any_capital_after", []), "debt": ("any_debt_after", []),
         "school borrowing": ("sch_borrowed_after", []), "school spending": ("sch_spend_after", []), "town spending": ("town_spend_after", []),
         "people per square mile (a trait)": ("t_density", [])}
CACHE = ROOT / "data" / "interim" / "calibration.parquet"


def _coins(d, seed, by):
    return np.random.default_rng(seed).choice([-1.0, 1.0], size=by.max() + 1)[by]


def _run(a):
    label, y, covs, seed0, n, neighbours = a
    d = pd.read_parquet(CACHE, columns=list(dict.fromkeys(["margin", "gov_id", "county", "date", y, *covs])))
    county = d["county"]
    d = ready(d, y, covs)
    d = d.assign(county=county.loc[d.index]).reset_index(drop=True)
    day = d.groupby(["county" if neighbours else "gov_id", "date"]).ngroup().to_numpy()
    out = []
    for s in range(seed0, seed0 + n):
        x = d.assign(margin=(d["margin"].abs() if neighbours else d["margin"]).to_numpy() * _coins(d, s, day))
        for cluster in (("gov_id", "county") if neighbours else ("gov_id",)):
            r = rd(x, y, covs=covs, cluster=cluster)
            out.append(dict(outcome=label, clustered_by=cluster, seed=s, est=r["est"], se=r["se"], p=r["p"], h=r["h"]))
    return out


def summary(t, order):
    g = t.groupby(["outcome", "clustered_by"])
    s = pd.DataFrame({"runs": g.size(), "false_alarms": g["p"].apply(lambda p: (p < 0.05).mean()), "at_1_percent": g["p"].apply(lambda p: (p < 0.01).mean()),
                      "true_spread": g["est"].std(), "stated_error": g["se"].median(), "average": g["est"].mean()}).reindex(order, level=0)
    s["stated_over_true"] = s["stated_error"] / s["true_spread"]
    return s.reset_index()


def main(n=200, only=None, neighbours=False):
    v = pd.read_parquet(ROOT / "data" / "interim" / "wide_scrambled.parquet")
    want = {k: (y, c) for k, (y, c) in SPECS.items() if (not only or k in only or y in only) and y in v}
    v = sample_new_money(v)
    v = v.assign(county=county_of(v["gov_id"]))
    v[list(dict.fromkeys(["margin", "gov_id", "county", "date", *(x for y, c in want.values() for x in [y, *c])]))].reset_index(drop=True).to_parquet(CACHE)
    jobs = [(k, y, c, s, 10, neighbours) for s in range(1, n + 1, 10) for k, (y, c) in want.items()]
    with ProcessPoolExecutor(3) as ex:
        t = pd.DataFrame([r for b in ex.map(_run, jobs) for r in b])
    s = summary(t, list(want))
    s.to_csv(RESULTS / ("calibration_neighbours.csv" if neighbours else "calibration.csv"), index=False)
    print(s.round(4).to_string())


def joint_main(n=400):
    """All of this at the bandwidths chosen on the scrambled file, so each run takes a second rather than minutes."""
    from .analysis import bonds_with_dose
    v = pd.read_parquet(ROOT / "data" / "interim" / "wide_scrambled.parquet")
    s = sample_new_money(v)
    s = s.assign(log_votes=np.log(s["votes_cast"].astype(float)))
    h0 = rd(ready(s, "hv_3", ADJ), "hv_3", covs=ADJ)["h"]
    traits = [(c, rd(ready(s, c), c)["h"]) for c in [*BALANCE, "log_votes"] if c in s]
    b = bonds_with_dose(v)
    day = s.groupby(["gov_id", "date"]).ngroup()
    rows = []
    for seed in range(1, n + 1):
        x = s.assign(margin=s["margin"] * _coins(s, seed, day.to_numpy()))
        rows.append(dict(outcome="thirteen traits together", seed=seed, **joint([influence(ready(x, c), c, h) for c, h in traits])))
        fake = []
        for c in (-8, -5, -3, 3, 5, 8):
            side = x[x["margin"] >= 0] if c > 0 else x[x["margin"] < 0]
            fake.append(influence(ready(side.assign(margin=side["margin"] - c), "hv_3", ADJ), "hv_3", h0, covs=ADJ))
        rows.append(dict(outcome="six fake thresholds together", seed=seed, **joint(fake)))
        z = b.assign(margin=x["margin"].reindex(b.index))
        for label, covs in (("dollars asked, by size", ADJ), ("dollars asked, by size, neighbours too", [*ADJ, "near_100", "alone_3"])):
            rows.append(dict(outcome=label, seed=seed, **per_unit(ready(z, "home_change", [*covs, "size_seen"]), "home_change", "size_seen", h0, covs=covs)))
    t = pd.DataFrame(rows).assign(clustered_by="gov_id")
    s = summary(t, list(dict.fromkeys(t["outcome"])))
    s.to_csv(RESULTS / "calibration_joint.csv", index=False)
    print(s.round(4).to_string())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="?", type=int, default=200)
    ap.add_argument("outcomes", nargs="*")
    ap.add_argument("--neighbours", action="store_true")
    ap.add_argument("--joint", action="store_true")
    a = ap.parse_args()
    joint_main(a.runs) if a.joint else main(a.runs, set(a.outcomes), a.neighbours)
