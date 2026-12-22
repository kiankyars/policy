"""The look-alike method: compare each yes-town with its most similar no-town, as an analyst without vote margins would.

This is a fair version of what is normally done: exact match on state and year, nearest neighbours on size, home
value and prior trend, a caliper that throws away poor matches, and bias correction for what distance remains
(Abadie and Imbens). Its answers are then held against the close-vote estimate.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def match_att(treated: pd.DataFrame, pool: pd.DataFrame, y: str, covs: list[str], exact: list[str], k: int = 3,
              caliper: float = 0.5, extra: tuple[str, ...] = (), n_boot: int = 200, seed: int = 1) -> dict:
    """Average effect on the treated. `extra` outcomes (such as the pre-vote change) use the same matched pairs."""
    ys = [y, *extra]
    need = ["gov_id", *exact, *covs, *ys]
    a = treated[need + ["w"]].replace([np.inf, -np.inf], np.nan).dropna().reset_index(drop=True)
    b = pool[need].replace([np.inf, -np.inf], np.nan).dropna().reset_index(drop=True)
    res = dict(y=y, n_treated=len(a), n_pool=len(b), n_matched=0)
    if len(a) < 30 or len(b) < 30:
        return res
    both = pd.concat([a[covs], b[covs]])
    mu, sd = both.mean(), both.std().replace(0, 1)
    A, B = ((a[covs] - mu) / sd).to_numpy(), ((b[covs] - mu) / sd).to_numpy()
    # slope of the outcome on the traits among the untreated, for the bias correction
    X = np.column_stack([np.ones(len(b)), B])
    beta = {v: np.linalg.lstsq(X, b[v].to_numpy(), rcond=None)[0][1:] for v in ys}
    cells = b.groupby(exact).indices
    out = {v: np.full(len(a), np.nan) for v in ys}
    gap = np.full(len(a), np.nan)
    ga, gb = a["gov_id"].to_numpy(), b["gov_id"].to_numpy()
    akeys = list(a[exact].itertuples(index=False, name=None))
    for i, key in enumerate(akeys):
        idx = cells.get(key if len(exact) > 1 else (key[0],), cells.get(key[0]) if len(exact) == 1 else None)
        if idx is None:
            continue
        idx = idx[gb[idx] != ga[i]]                      # a town is never its own twin
        if not len(idx):
            continue
        dist = np.sqrt(((B[idx] - A[i]) ** 2).mean(axis=1))
        near = np.argsort(dist, kind="stable")[:k]
        near = near[dist[near] <= caliper]
        if not len(near):
            continue
        j = idx[near]
        gap[i] = dist[near].mean()
        for v in ys:
            adj = b[v].to_numpy()[j] + (A[i] - B[j]) @ beta[v]
            out[v][i] = a[v].to_numpy()[i] - adj.mean()
    ok = np.isfinite(out[y])
    res["n_matched"] = int(ok.sum())
    if ok.sum() < 30:
        return res
    w = a["w"].to_numpy()[ok]
    codes = pd.factorize(ga[ok])[0]
    rng = np.random.default_rng(seed)
    G = codes.max() + 1
    draws = rng.multinomial(G, np.full(G, 1 / G), size=n_boot)      # resample towns, not rows
    for v in ys:
        d = out[v][ok]
        est = float(np.average(d, weights=w))
        num, den = np.bincount(codes, w * d, G), np.bincount(codes, w, G)
        boot = (draws @ num) / (draws @ den)
        se = float(boot.std(ddof=1))
        tag = "" if v == y else f"_{v}"
        res.update({f"est{tag}": est, f"se{tag}": se, f"lo{tag}": est - 1.96 * se, f"hi{tag}": est + 1.96 * se})
    res["mean_gap"] = float(np.nanmean(gap))
    return res


def naive_gap(df: pd.DataFrame, y: str, exact: list[str]) -> dict:
    """Passed minus failed within state and year, no other adjustment, clustered by town."""
    import statsmodels.api as sm
    d = df[["gov_id", "passed", "w", y, *exact]].replace([np.inf, -np.inf], np.nan).dropna()
    g = d.groupby(exact)
    wsum = g["w"].transform("sum")
    dm = lambda s: s - (s * d["w"]).groupby([d[c] for c in exact]).transform("sum") / wsum
    x = dm(d["passed"].astype(float))
    m = sm.WLS(dm(d[y]), x, weights=d["w"]).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(d["gov_id"])[0]})
    lo, hi = m.conf_int().iloc[0]
    return dict(y=y, est=float(m.params.iloc[0]), se=float(m.bse.iloc[0]), lo=float(lo), hi=float(hi),
                n_treated=int(d["passed"].sum()), n_pool=int((~d["passed"]).sum()), n_matched=len(d))
