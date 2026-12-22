"""The close-vote estimator: the jump in an outcome where the vote margin crosses zero."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    from rdrobust import rdrobust


def government_day_weights(df: pd.DataFrame, by=("gov_id", "date")) -> pd.Series:
    """Questions one government asked on one day share a total weight of one."""
    return 1.0 / df.groupby(list(by))[by[0]].transform("size")


def rd(df: pd.DataFrame, y: str, x: str = "margin", covs=None, cluster: str | None = "gov_id",
       weights: str | None = "w", h: float | None = None, window: float = 30.0, min_side: int = 40) -> dict:
    """Local linear estimate with robust bias-corrected inference (Calonico, Cattaneo and Titiunik).

    Returns the conventional point estimate and the robust interval and p-value. Votes more than `window`
    points from the line never enter: they say nothing about close calls and slow the bandwidth search.
    """
    covs = list(covs or [])
    cols = [c for c in dict.fromkeys([y, x, *covs, cluster, weights]) if c]
    d = df[cols].replace([np.inf, -np.inf], np.nan).dropna()
    d = d[d[x].abs() <= window]
    left, right = int((d[x] < 0).sum()), int((d[x] >= 0).sum())
    out = dict(y=y, n=len(d), n_left=left, n_right=right, est=np.nan, se=np.nan, lo=np.nan, hi=np.nan, p=np.nan,
               h=np.nan, b=np.nan, eff_left=0, eff_right=0)
    if min(left, right) < min_side:
        return out
    kw = dict(c=0, p=1, kernel="triangular", all=True)
    if covs:
        # centring keeps the intercepts readable and does not change the jump
        kw["covs"] = d[covs] - d[covs].mean()
    if cluster:
        kw["cluster"] = d[cluster].astype("category").cat.codes.to_numpy()
    if weights:
        kw["weights"] = d[weights].to_numpy(float)
    if h:
        kw["h"] = h
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = rdrobust(d[y].to_numpy(float), d[x].to_numpy(float), **kw)
    hh = float(np.ravel(r.bws.loc["h"])[0])
    out.update(est=float(r.coef.iloc[0, 0]), se=float(r.se.iloc[2, 0]), lo=float(r.ci.iloc[2, 0]),
               hi=float(r.ci.iloc[2, 1]), p=float(r.pv.iloc[2, 0]), h=hh, b=float(np.ravel(r.bws.loc["b"])[0]),
               eff_left=int(((d[x] < 0) & (d[x] >= -hh)).sum()), eff_right=int(((d[x] >= 0) & (d[x] <= hh)).sum()))
    return out


def scramble(df: pd.DataFrame, x: str = "margin", by=("gov_id", "date"), seed: int = 20261222) -> pd.DataFrame:
    """Blinding: flip the sign of every margin at random, one coin per government-day.

    Distances from the line, and so sample sizes and noise, are unchanged. Any real effect is destroyed.
    """
    rng = np.random.default_rng(seed)
    g = df.groupby(list(by), sort=True).ngroup().to_numpy()
    flip = rng.choice([-1.0, 1.0], size=g.max() + 1)
    return df.assign(**{x: df[x].to_numpy() * flip[g]})


def fdr(p: pd.Series) -> pd.Series:
    """Benjamini-Hochberg q-values; missing p-values stay missing and do not count towards the family."""
    q = pd.Series(np.nan, index=p.index)
    ok = p.dropna().sort_values()
    if len(ok):
        v = (ok * len(ok) / np.arange(1, len(ok) + 1))[::-1].cummin()[::-1].clip(upper=1)
        q.loc[v.index] = v
    return q
