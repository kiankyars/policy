"""Are the error bars honest? Run the estimator on many scrambled versions of the real data, where the truth is zero.

    python -m closecalls.calibrate 200
    python -m closecalls.calibrate 200 --neighbors
    python -m closecalls.calibrate 400 --joint

With honest 95% intervals about 5% of the scrambled runs "find" something. Writes data/results/calibration.csv.
The usual scrambling tosses one coin per government and day. `--neighbors` is a harsher test: every vote in a county on
one day gets the same coin, as if neighbors always chose alike, while they share a housing market. It writes
calibration_neighbors.csv, with error bars clustered by government and by county. `--joint` does the same for the tests that
decide whether a headline number is credible and for the dollars-per-dollar estimate (calibration_joint.csv).
Reads the scrambled file only, so it says nothing about real results.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .analysis import ADJ, BALANCE, HEADLINES, RESULTS, near, ready, sample_new_money
from .geo import ROOT
from .panel import county_of
from .rd import influence, joint, per_unit, rd

# label: outcome, covariates
SPECS = {"home values, 3 years": ("hv_3", ADJ), "home values, 3 years, unadjusted": ("hv_3", []), "home values, 3 years, neighbors too": ("hv_3", near(3)),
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
    label, y, covs, seed0, n, neighbors = a
    d = pd.read_parquet(CACHE, columns=list(dict.fromkeys(["margin", "gov_id", "county", "date", y, *covs])))
    county = d["county"]
    d = ready(d, y, covs)
    d = d.assign(county=county.loc[d.index]).reset_index(drop=True)
    day = d.groupby(["county" if neighbors else "gov_id", "date"]).ngroup().to_numpy()
    out = []
    for s in range(seed0, seed0 + n):
        x = d.assign(margin=(d["margin"].abs() if neighbors else d["margin"]).to_numpy() * _coins(d, s, day))
        for cluster in (("gov_id", "county") if neighbors else ("gov_id",)):
            r = rd(x, y, covs=covs, cluster=cluster)
            out.append(dict(outcome=label, clustered_by=cluster, seed=s, est=r["est"], se=r["se"], p=r["p"], h=r["h"]))
    return out


def summary(t, order):
    g = t.groupby(["outcome", "clustered_by"])
    s = pd.DataFrame({"runs": g.size(), "false_alarms": g["p"].apply(lambda p: (p < 0.05).mean()), "at_1_percent": g["p"].apply(lambda p: (p < 0.01).mean()),
                      "true_spread": g["est"].std(), "stated_error": g["se"].median(), "average": g["est"].mean()}).reindex(order, level=0)
    s["stated_over_true"] = s["stated_error"] / s["true_spread"]
    return s.reset_index()


def main(n=200, only=None, neighbors=False):
    v = pd.read_parquet(ROOT / "data" / "interim" / "wide_scrambled.parquet")
    want = {k: (y, c) for k, (y, c) in SPECS.items() if (not only or k in only or y in only) and y in v}
    v = sample_new_money(v)
    v = v.assign(county=county_of(v["gov_id"]))
    v[list(dict.fromkeys(["margin", "gov_id", "county", "date", *(x for y, c in want.values() for x in [y, *c])]))].reset_index(drop=True).to_parquet(CACHE)
    jobs = [(k, y, c, s, 10, neighbors) for s in range(1, n + 1, 10) for k, (y, c) in want.items()]
    with ProcessPoolExecutor(3) as ex:
        t = pd.DataFrame([r for b in ex.map(_run, jobs) for r in b])
    s = summary(t, list(want))
    s.to_csv(RESULTS / ("calibration_neighbors.csv" if neighbors else "calibration.csv"), index=False)
    print(s.round(4).to_string())


def _joint_run(seeds):
    """The checks that decide whether a headline number is credible, and the dollars per dollar, for some of the scrambles."""
    from .analysis import FAKE_LINES, bonds_with_dose, mirrored
    v = pd.read_parquet(ROOT / "data" / "interim" / "wide_scrambled.parquet")
    s, b = sample_new_money(v), bonds_with_dose(v)
    s = s.assign(log_votes=np.log(s["votes_cast"].astype(float)))
    day, rows = s.groupby(["gov_id", "date"]).ngroup().to_numpy(), []
    for seed in seeds:
        x = s.assign(margin=s["margin"] * _coins(s, seed, day))
        for name, y, cov in HEADLINES:
            has = x[x[y].notna()]
            rows.append(dict(outcome=f"traits together: {name}", seed=seed, **joint([influence(ready(has, c), c, JOINT_H[name, c]) for c in TRAITS if np.isfinite(JOINT_H[name, c])])))
            fake = []
            for c in FAKE_LINES:
                side = has[has["margin"] >= 0] if c > 0 else has[has["margin"] < 0]
                fake.append(influence(ready(side.assign(margin=side["margin"] - c), y, cov), y, JOINT_H[name, y], covs=cov))
            rows.append(dict(outcome=f"mirrored fake thresholds: {name}", seed=seed, **joint(mirrored(fake))))
        z = b.assign(margin=x["margin"].reindex(b.index))
        for label, covs in (("dollars asked, by size", ADJ), ("dollars asked, by size, neighbors too", [*ADJ, "near_100", "alone_3"])):
            rows.append(dict(outcome=label, seed=seed, **per_unit(ready(z, "home_change", [*covs, "size_seen"]), "home_change", "size_seen", JOINT_H["dollars", "h"], covs=covs)))
    return rows


TRAITS, JOINT_H = [*BALANCE, "log_votes"], {}


def joint_main(n=400):
    """All of this at the bandwidths chosen on the scrambled file, so each run takes a second rather than minutes."""
    v = pd.read_parquet(ROOT / "data" / "interim" / "wide_scrambled.parquet")
    s = sample_new_money(v)
    s = s.assign(log_votes=np.log(s["votes_cast"].astype(float)))
    for name, y, cov in HEADLINES:
        has = s[s[y].notna()]
        JOINT_H.update({(name, y): rd(ready(s, y, cov), y, covs=cov)["h"], **{(name, c): rd(ready(has, c), c)["h"] for c in TRAITS}})
    JOINT_H["dollars", "h"] = JOINT_H[HEADLINES[0][0], "hv_3"]
    with ProcessPoolExecutor(3) as ex:                                     # the workers are forked, so they know the bandwidths
        t = pd.DataFrame([r for part in ex.map(_joint_run, np.array_split(np.arange(1, n + 1), 24)) for r in part]).assign(clustered_by="gov_id")
    s = summary(t, list(dict.fromkeys(t["outcome"])))
    s.to_csv(RESULTS / "calibration_joint.csv", index=False)
    print(s.round(4).to_string())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="?", type=int, default=200)
    ap.add_argument("outcomes", nargs="*")
    ap.add_argument("--neighbors", action="store_true")
    ap.add_argument("--joint", action="store_true")
    a = ap.parse_args()
    joint_main(a.runs) if a.joint else main(a.runs, set(a.outcomes), a.neighbors)
