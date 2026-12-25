"""The look-alike method: compare each yes-town with its most similar no-town, as an analyst without vote margins would.

This is a fair version of what is normally done: exact match on state and year, nearest neighbors on size, home value and
prior trend, a caliper that throws away poor matches, and a correction for what distance remains (Abadie and Imbens). One town
can serve as the twin of many, so its noise counts as many times: the error bars allow for any two pairs that share a town.
Its answers are then held against the close-vote estimate.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def match_att(treated: pd.DataFrame, pool: pd.DataFrame, y: str, covs: list[str], exact: list[str], k: int = 3,
              caliper: float = 0.5, extra: tuple[str, ...] = (), dose: str | None = None, area: str | None = None) -> tuple[dict, pd.Series | None]:
    """Average effect on the treated, and each town's share in its error. `extra` outcomes (the change before the vote) use the same pairs,
    and so does `dose`: how much more often the treated got what the outcome responds to. With `area` there is also an error, `se_area`,
    that lets all towns of one area (a county, say) move together."""
    ys = [y, *extra]
    need = list(dict.fromkeys(["gov_id", *exact, *covs, *ys, *([dose] if dose else []), *([area] if area else [])]))
    a = treated[[*need, "w"]].replace([np.inf, -np.inf], np.nan).dropna().reset_index(drop=True)
    b = pool[need].replace([np.inf, -np.inf], np.nan).dropna().reset_index(drop=True)
    res = dict(y=y, n_treated=len(a), n_pool=len(b), n_matched=0)
    if len(a) < 30 or len(b) < 30:
        return res, None
    sd = pd.concat([a[covs], b[covs]]).std().replace(0, 1)
    A, B = (a[covs] / sd).to_numpy(float), (b[covs] / sd).to_numpy(float)
    code, names = pd.factorize(np.concatenate([a["gov_id"], b["gov_id"]]))
    me, other = code[:len(a)], code[len(a):]
    cells, pairs = b.groupby(exact).indices, []
    for key, rows in a.groupby(exact).indices.items():
        inside = cells.get(key, np.array([], int))
        for i in rows:
            j = inside[other[inside] != me[i]]                                    # a town is never its own twin
            gap = np.sqrt(((B[j] - A[i]) ** 2).mean(axis=1))
            j, gap = j[gap <= caliper], gap[gap <= caliper]
            order = np.argsort(gap, kind="stable")
            order = order[np.sort(np.unique(other[j[order]], return_index=True)[1])][:k]      # three different towns, not three rows
            pairs += [(i, j[o], gap[o], 1 / len(order)) for o in order]
    if not pairs:
        return res, None
    i, j, gap, share = (np.array(z) for z in zip(*pairs))
    res.update(n_matched=len(np.unique(i)), n_twins=len(np.unique(other[j])))
    if res["n_matched"] < 30:
        return res, None
    w = a["w"].to_numpy(float)[i] * share
    w = w / w.sum()
    used = np.bincount(j, w, len(b))
    at, root = used > 0, np.sqrt(used[used > 0])[:, None]
    score = None
    if area:
        where = pd.factorize(np.concatenate([a[area], b[area]]))[0]
        here, there, areas = where[:len(a)][i], where[len(a):][j], where.max() + 1
    if dose:
        res["dose"] = float((w * (a[dose].to_numpy(float)[i] - b[dose].to_numpy(float)[j])).sum())
    for v in ys:
        # slope of the outcome on the traits among the twins, to take out the distance that remains
        slope = np.linalg.lstsq(np.column_stack([np.ones(at.sum()), B[at]]) * root, b[v].to_numpy(float)[at] * root[:, 0], rcond=None)[0][1:]
        d = a[v].to_numpy(float)[i] - b[v].to_numpy(float)[j] - (A[i] - B[j]) @ slope
        est = float((w * d).sum())
        u = w * (d - est)
        by_town = np.bincount(me[i], u, len(names)) + np.bincount(other[j], u, len(names))
        same_pair = pd.Series(u).groupby(np.minimum(me[i], other[j]) * len(names) + np.maximum(me[i], other[j])).sum()
        se = float(np.sqrt(max((by_town ** 2).sum() - (same_pair ** 2).sum(), 0)))
        tag = "" if v == y else f"_{v}"
        res.update({f"est{tag}": est, f"se{tag}": se, f"lo{tag}": est - 1.96 * se, f"hi{tag}": est + 1.96 * se})
        if area:
            apart = np.where(here == there, 0, u)                                # a pair inside one area counts once
            by_area = np.bincount(here, u, areas) + np.bincount(there, apart, areas)
            two_areas = pd.Series(apart).groupby(np.minimum(here, there) * areas + np.maximum(here, there)).sum()
            res[f"se_area{tag}"] = float(np.sqrt(max((by_area ** 2).sum() - (two_areas ** 2).sum(), 0)))
        score = pd.Series(by_town, index=names) if score is None else score
    res["mean_gap"] = float(np.average(gap, weights=w))
    return res, score


def naive_gap(df: pd.DataFrame, y: str, exact: list[str], share: bool = False, area: str = "gov_id"):
    """Passed minus failed within state and year, no other adjustment, clustered by town (or by `area`). With `share`, also each town's share in the error."""
    import statsmodels.api as sm
    d = df[list(dict.fromkeys(["gov_id", area, "passed", "w", y, *exact]))].replace([np.inf, -np.inf], np.nan).dropna()
    g = d.groupby(exact)
    wsum = g["w"].transform("sum")
    dm = lambda s: s - (s * d["w"]).groupby([d[c] for c in exact]).transform("sum") / wsum
    x = dm(d["passed"].astype(float))
    m = sm.WLS(dm(d[y]), x, weights=d["w"]).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(d[area])[0]})
    lo, hi = m.conf_int().iloc[0]
    out = dict(y=y, est=float(m.params.iloc[0]), se=float(m.bse.iloc[0]), lo=float(lo), hi=float(hi),
               n_treated=int(d["passed"].sum()), n_pool=int((~d["passed"]).sum()), n_matched=len(d))
    if not share:
        return out
    u = d["w"] * x * m.resid / (d["w"] * x ** 2).sum()
    return out, u.groupby(d["gov_id"]).sum()
