"""The close-vote estimator: the jump in an outcome where the vote margin crosses zero."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from scipy.stats import chi2, norm

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    from rdrobust import rdrobust


def government_day_weights(df: pd.DataFrame, by=("gov_id", "date")) -> pd.Series:
    """Questions one government asked on one day share a total weight of one."""
    return 1.0 / df.groupby(list(by))[by[0]].transform("size")


def rd(df: pd.DataFrame, y: str, x: str = "margin", covs=None, cluster: str | None = "gov_id",
       weights: str | None = "w", h: float | None = None, b: float | None = None, window: float = 30.0, min_side: int = 40, min_inside: int = 30, dose: str | None = None) -> dict:
    """Local linear estimate with robust bias-corrected inference (Calonico, Cattaneo and Titiunik).

    Returns the conventional point estimate and the robust interval and p-value. Votes more than `window`
    points from the line never enter: they say nothing about close calls and slow the bandwidth search.
    With `dose`, the result is the jump in y per unit of the jump in the dose (a fuzzy design).
    No estimate is given with fewer than `min_side` votes on a side or `min_inside` inside the bandwidth: the error bars would be too short.
    """
    covs = list(covs or [])
    cols = [c for c in dict.fromkeys([y, x, *covs, cluster, weights, dose]) if c]
    d = df[cols].replace([np.inf, -np.inf], np.nan).dropna()
    d = d[d[x].abs() <= window]
    left, right = int((d[x] < 0).sum()), int((d[x] >= 0).sum())
    out = dict(y=y, n=len(d), n_left=left, n_right=right, est=np.nan, se=np.nan, lo=np.nan, hi=np.nan, p=np.nan,
               h=np.nan, b=np.nan, eff_left=0, eff_right=0)
    if min(left, right) < min_side or d[y].nunique() < 2:              # an outcome that is the same everywhere has no jump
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
        kw["h"], kw["b"] = h, b or h
    if dose:
        kw["fuzzy"] = d[dose].to_numpy(float)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            r = rdrobust(d[y].to_numpy(float), d[x].to_numpy(float), **kw)
        except Exception as e:
            if "Not enough variability" not in str(e):
                raise
            return out                                                  # too few votes near the line to choose a bandwidth
    hh = float(np.ravel(r.bws.loc["h"])[0])
    out.update(est=float(r.coef.iloc[0, 0]), se=float(r.se.iloc[2, 0]), lo=float(r.ci.iloc[2, 0]),
               hi=float(r.ci.iloc[2, 1]), p=float(r.pv.iloc[2, 0]), h=hh, b=float(np.ravel(r.bws.loc["b"])[0]),
               eff_left=int(((d[x] < 0) & (d[x] >= -hh)).sum()), eff_right=int(((d[x] >= 0) & (d[x] <= hh)).sum()))
    if min(out["eff_left"], out["eff_right"]) < min_inside:
        out.update(est=np.nan, se=np.nan, lo=np.nan, hi=np.nan, p=np.nan)
    return out


def _wls(y, exog, instruments, k, groups):
    """First coefficient of a weighted (instrumented) regression and what each cluster adds to its error."""
    a = np.linalg.inv((instruments * k[:, None]).T @ exog)
    b = a @ ((instruments * k[:, None]).T @ y)
    share = ((instruments * k[:, None]) @ a[0]) * (y - exog @ b)
    return float(b[0]), pd.Series(share).groupby(np.asarray(groups)).sum()


def influence(df: pd.DataFrame, y: str, h: float, x: str = "margin", covs=None, cluster: str = "gov_id", weights: str = "w", degree: int = 2):
    """The jump in y by least squares within h, with each cluster's share of its error.

    A curve on each side inside the bandwidth chosen for straight lines gives the same robust test as `rd` does with b = h.
    Because the shares are kept, jumps in several outcomes can be tested together (`joint`).
    """
    covs = list(covs or [])
    d = df[list(dict.fromkeys([y, x, *covs, cluster, weights]))].replace([np.inf, -np.inf], np.nan).dropna()
    d = d[d[x].abs() < h]
    m = d[x].to_numpy(float) / h
    yes = (m >= 0).astype(float)
    curve = [c for j in range(1, degree + 1) for c in (m ** j, m ** j * yes)]
    e = np.column_stack([yes, np.ones(len(d)), *curve, *[d[c].to_numpy(float) for c in covs]])
    return _wls(d[y].to_numpy(float), e, e, d[weights].to_numpy(float) * (1 - np.abs(m)), d[cluster])


def joint(parts) -> dict:
    """One test of whether all these jumps are zero, allowing for everything they have in common. `parts` come from `influence`."""
    est = np.array([e for e, _ in parts])
    s = pd.concat([i for _, i in parts], axis=1).fillna(0).to_numpy()
    cov = s.T @ s * len(s) / (len(s) - 1)
    stat = float(est @ np.linalg.solve(cov, est))
    return dict(chi2=stat, df=len(est), p=float(chi2.sf(stat, len(est))))


def per_unit(df: pd.DataFrame, y: str, size: str, h: float, dose: str | None = None, x: str = "margin", covs=None,
             cluster: str = "gov_id", weights: str = "w") -> dict:
    """What one more unit of dose does to y, using that a narrow yes to a large measure is a larger dose than one to a small measure.

    Straight lines within h, all free to vary with the size of the measure, and nothing at size zero: a bond of no money does
    nothing. That is what makes it sharper than a plain jump. With `dose`, size times narrow yes is the instrument for the dose.
    """
    covs = list(covs or [])
    d = df[list(dict.fromkeys([c for c in [y, x, size, dose, *covs, cluster, weights] if c]))].replace([np.inf, -np.inf], np.nan).dropna()
    d = d[d[x].abs() < h]
    out = dict(y=y, n=len(d), n_left=int((d[x] < 0).sum()), n_right=int((d[x] >= 0).sum()), est=np.nan, se=np.nan, lo=np.nan, hi=np.nan, p=np.nan,
               h=h, b=np.nan, eff_left=int((d[x] < 0).sum()), eff_right=int((d[x] >= 0).sum()))
    if min(out["n_left"], out["n_right"]) < 40:
        return out
    m, c = d[x].to_numpy(float) / h, d[size].to_numpy(float)
    yes = (m >= 0).astype(float)
    rest = [np.ones(len(d)), m, m * yes, c, c * m, c * m * yes, *[d[z].to_numpy(float) for z in covs]]
    push = c * yes
    e, z = np.column_stack([d[dose].to_numpy(float) if dose else push, *rest]), np.column_stack([push, *rest])
    est, shares = _wls(d[y].to_numpy(float), e, z, d[weights].to_numpy(float) * (1 - np.abs(m)), d[cluster])
    se = float(np.sqrt((shares ** 2).sum() * len(shares) / (len(shares) - 1)))
    out.update(est=est, se=se, lo=est - 1.96 * se, hi=est + 1.96 * se, p=float(2 * norm.sf(abs(est) / se)))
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
    """Benjamini-Hochberg q-values; missing p-values stay missing and do not count toward the family."""
    q = pd.Series(np.nan, index=p.index)
    ok = p.dropna().sort_values()
    if len(ok):
        v = (ok * len(ok) / np.arange(1, len(ok) + 1))[::-1].cummin()[::-1].clip(upper=1)
        q.loc[v.index] = v
    return q
