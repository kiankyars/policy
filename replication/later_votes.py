"""The main number for the votes found after the study was finished, computed by a second program that shares no code with the study.

    python replication/later_votes.py --data data/interim

It reads the linked votes with their home values. The bandwidth and the robust interval come from the package
rdrobust. The jump itself is computed a second time with plain least squares. Compare with data/results/extra/real/fresh_numbers.csv and last_numbers.csv.
"""
import argparse
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from rdrobust import rdrobust

Y, BEFORE = "hv_3", "hv_trend"                  # change in home values over three years after the vote, less other places of the state; the same over the three years before


def main_sample(v):
    """New or increased taxes and bonds from lists that pass the fairness screen."""
    keep = v["usable"].astype(bool) & v["is_money"].astype(bool) & v["mechanism"].ne("budget") & ~v["lowers"].astype(bool) & v["new_or_renewal"].ne("renewal")
    d = v.loc[keep, ["margin", "gov_id", "date", Y, BEFORE]]
    d = d[np.isfinite(d[["margin", Y, BEFORE]].to_numpy(float)).all(axis=1) & d["margin"].abs().le(30)].copy()
    d["w"] = 1 / d.groupby(["gov_id", "date"])["gov_id"].transform("size")                         # questions of one place on one day share a weight of one
    return d


def estimate(d):
    """Local line on each side, triangular weights, window by smallest mean squared error, interval corrected for bias, errors by place."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = rdrobust(d[Y].to_numpy(float), d["margin"].to_numpy(float), c=0, p=1, kernel="triangular", all=True, covs=d[[BEFORE]] - d[[BEFORE]].mean(),
                     cluster=pd.factorize(d["gov_id"])[0], weights=d["w"].to_numpy(float))
    window = float(r.bws.iloc[0, 0])
    near = d.loc[d["margin"].abs().le(window), "margin"]
    few = min(near.lt(0).sum(), near.ge(0).sum()) < 30              # the study gives no number for so few votes: the interval would be too narrow
    return dict(votes=len(d), est=float(r.coef.iloc[0, 0]), lo=float(r.ci.iloc[2, 0]), hi=float(r.ci.iloc[2, 1]), p=float(r.pv.iloc[2, 0]), se=float(r.se.iloc[2, 0]), window=window, few=few)


def pull(d, h):
    """(the jump by plain least squares in the window h, what each place adds to its error)"""
    d = d[d["margin"].abs() < h]
    x, yes, before = d["margin"].to_numpy(float) / h, d["margin"].ge(0).to_numpy(float), (d[BEFORE] - d[BEFORE].mean()).to_numpy(float)
    X, k = np.column_stack([yes, np.ones(len(d)), x, x * yes, before]), d["w"].to_numpy(float) * (1 - np.abs(x))
    inverse = np.linalg.inv((X * k[:, None]).T @ X)
    beta = inverse @ ((X * k[:, None]).T @ d[Y].to_numpy(float))
    share = ((X * k[:, None]) @ inverse[0]) * (d[Y].to_numpy(float) - X @ beta)
    return float(beta[0]), pd.Series(share).groupby(d["gov_id"].to_numpy()).sum()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/interim", type=Path)
    a = ap.parse_args()
    files = {"study": a.data / "wide.parquet", "fresh": a.data / "extra" / "fresh_real.parquet", "last": a.data / "extra" / "last_real.parquet"}
    s = {name: main_sample(pd.read_parquet(f)) for name, f in files.items() if f.exists()}

    def joined(*names):
        d = pd.concat([s[n] for n in names], ignore_index=True)
        return d.assign(w=1 / d.groupby(["gov_id", "date"])["gov_id"].transform("size"))
    s["fresh and study"] = joined("fresh", "study")
    if "last" in s:
        s["fresh and last"], s["all three"] = joined("fresh", "last"), joined("study", "fresh", "last")
    got = {name: estimate(d) for name, d in s.items()}
    percent = lambda x: f"{100 * x:+6.2f}"
    for name, r in got.items():
        print(f"{name:20s} {r['votes']:6,} votes  {percent(r['est'])} ({percent(r['lo'])} to {percent(r['hi'])})  p {r['p']:.4f}  window {r['window']:.2f}  by plain least squares {percent(pull(s[name], r['window'])[0])}"
              + ("  too few votes: the study gives no number" if r["few"] else ""))
    for name in ("fresh", "last", "fresh and last"):
        if name in got:                          # places found on both sides tie the two errors together
            r, o = got[name], got["study"]
            both = pd.concat([pull(s[name], r["window"])[1], pull(s["study"], o["window"])[1]], axis=1).fillna(0)
            tie = (both[0] * both[1]).sum() / np.sqrt((both[0] ** 2).sum() * (both[1] ** 2).sum())
            se = np.sqrt(r["se"] ** 2 + o["se"] ** 2 - 2 * tie * r["se"] * o["se"])
            middle = (r["lo"] + r["hi"]) / 2 - (o["lo"] + o["hi"]) / 2
            print(f"{name} less study: {percent(r['est'] - o['est'])} ({percent(middle - 1.96 * se)} to {percent(middle + 1.96 * se)})")


if __name__ == "__main__":
    main()
