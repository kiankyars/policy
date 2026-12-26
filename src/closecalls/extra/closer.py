"""The number that disagrees, with and without the errors that readers found in its votes, and where it sits.

    python -m closecalls.extra.closer             winners drawn by lot, to test the code (files closer_*.csv in data/results/extra/blind)
    python -m closecalls.extra.closer --unblind   the real ones (data/results/extra/real)

The list stands at the end of docs/extra_sources_plan.md ("With and without the errors, and where the number sits"). It was written after the readers had
reported and before any of this was run. The votes they read are in data/extra/readers_votes.csv. No list, label or rule is changed here.

The row that compares votes of one state and year only takes some 280 averages off some 1,400 votes near the line. A later reader found that the usual
interval is too narrow for that. So this one row is also run with winners drawn by lot, 1,000 times (closer_alike_lot.csv).
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from ..analysis import ADJ, ready, run_jobs, sample_new_money
from ..geo import ROOT
from ..panel import county_of
from ..rd import _wls, rd, scramble
from .common import PRIVATE
from .fresh import OUT, by_part, gap
from .why import beside_the_draws

Y, READ, FINANCE = "hv_3", ROOT / "data" / "extra" / "readers_votes.csv", ROOT / "data" / "interim" / "outcomes" / "local_finance.parquet"
HOLES, NEAR, FAR = (0.5, 0.75, 1.0), 1.0, 5.0             # points from the line
DRAWS, SAME = 1000, "compared with votes of the same state and year"


def carried_on(s: pd.DataFrame) -> pd.Series:
    """Votes on a local sales tax in Iowa, not known to be new, in a place that took in such a tax in an earlier year. Iowa allows only one, so they cannot bring a new one."""
    m = pd.read_parquet(FINANCE, columns=["gov_id", "fiscal_year", "sales_tax"])
    first = m[m["sales_tax"] > 0].groupby("gov_id")["fiscal_year"].min()
    return s["state"].eq("IA") & s["mechanism"].eq("sales_tax") & s["new_or_renewal"].ne("new") & (s["gov_id"].map(first) < s["date"].dt.year)


def without_errors(s: pd.DataFrame, study: pd.DataFrame) -> pd.DataFrame:
    """The fresh number, and its gap to the study, without the votes in which a reader found something wrong or could not settle it."""
    read = pd.read_csv(READ)
    flawed, unsettled = (s["vote_id"].isin(read.loc[read["verdict"].eq(x), "vote_id"]) for x in ("wrong", "open"))
    again = carried_on(s)
    rows = []
    for detail, out in (("as planned", flawed & ~flawed), ("without the votes in which something is wrong", flawed), ("also without those in which something is open", flawed | unsettled),
                        ("without every Iowan sales tax that was there before", again), ("without all of these", flawed | unsettled | again)):
        d, inside = s[~out], out & s["margin"].abs().lt(FAR) & s[[Y, *ADJ]].notna().all(axis=1)
        rows.append(dict(detail=detail, left_out=int(out.sum()), left_out_near_the_line=int(inside.sum()), **rd(ready(d, Y, ADJ), Y, covs=ADJ),
                         **{f"gap_{k}": x for k, x in gap(d, study, Y, ADJ).items() if k in ("est", "lo", "hi", "p")}))
    return pd.DataFrame(rows)


def plain_difference(d: pd.DataFrame, y: str = Y, covs=ADJ) -> dict:
    """Winners less losers, no slopes, with the trend before the vote held constant. All votes of a place move together."""
    x = np.column_stack([d["margin"].ge(0).astype(float), np.ones(len(d)), *(d[c] - d[c].mean() for c in covs)])
    est, shares = _wls(d[y].to_numpy(float), x, x, d["w"].to_numpy(float), d["gov_id"])
    se = float(np.sqrt((shares ** 2).sum() * len(shares) / (len(shares) - 1)))
    return dict(y=y, est=est, se=se, lo=est - 1.96 * se, hi=est + 1.96 * se, eff_left=int(d["margin"].lt(0).sum()), eff_right=int(d["margin"].ge(0).sum()))


def at_the_line(samples: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Without the votes nearest to the line, and the plain difference among them and among the others."""
    jobs = [(s[s["margin"].abs() >= x], dict(sample=who, check="without the nearest votes", detail=x), dict(y=Y, covs=ADJ)) for who, s in samples.items() for x in HOLES]
    rows = []
    for who, s in samples.items():
        d = ready(s, Y, ADJ)
        for detail, lo, hi in (("within one point", 0, NEAR), ("from one to five points", NEAR, FAR)):
            rows.append(dict(sample=who, check="plain difference", detail=detail, **plain_difference(d[d["margin"].abs().ge(lo) & d["margin"].abs().lt(hi)])))
    return pd.concat([run_jobs(jobs), pd.DataFrame(rows)], ignore_index=True)


def _cells(s: pd.DataFrame, h: float, b: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The votes inside the windows whose state and year have two or more of them, and one column of 0 and 1 for each state and year but the first."""
    d = ready(s.assign(cell=s["state"] + s["date"].dt.year.astype(str)), Y, [*ADJ, "cell"])
    d = d[d["margin"].abs() <= max(h, b)]
    d = d[d.groupby("cell")["cell"].transform("size") > 1].reset_index(drop=True)
    return d, pd.get_dummies(d["cell"], prefix="in", drop_first=True, dtype=float)


def same_state_and_year(s: pd.DataFrame, h: float, b: float) -> dict:
    """Votes compared only with votes of the same state and year: one more constant for each state and year with two votes or more."""
    d, cells = _cells(s, h, b)
    return dict(cells=cells.shape[1] + 1, **rd(pd.concat([d, cells], axis=1), Y, covs=[*ADJ, *cells.columns], h=h, b=b))


def alike(samples: dict[str, pd.DataFrame], h: float, b: float) -> pd.DataFrame:
    """The fresh votes and the study's, both in the window of the fresh number: within one state and year, and in the counties that have votes of both near the line."""
    use = {who: s[s[[Y, *ADJ]].notna().all(axis=1)] for who, s in samples.items()}
    home = {who: county_of(s["gov_id"]) for who, s in use.items()}
    near = [set(home[who][use[who]["margin"].abs() <= h].dropna()) for who in use]
    both = set.intersection(*near)
    rows = []
    for who, s in use.items():
        rows.append(dict(sample=who, check=SAME, **same_state_and_year(s, h, b)))
        d = ready(s[home[who].isin(both)], Y, ADJ)
        rows.append(dict(sample=who, check="counties with votes of both sets near the line", cells=len(both), **rd(d, Y, covs=ADJ, h=h, b=b)))
    return pd.DataFrame(rows)


def in_matrices(values: np.ndarray, margin: np.ndarray, w: np.ndarray, place: np.ndarray, h: float, b: float) -> tuple[float, float, float]:
    """(number, middle of the robust interval, its error bar): what `rd` gives for fixed windows, written out in matrices, because `rd` needs a second or more for each draw.
    The first column of `values` is what is measured, the others are held constant."""
    near, wide = (np.clip(1 - np.abs(margin / x), 0, None) / x * w for x in (h, b))
    products, sides = 0, []
    for side in (margin < 0, margin >= 0):
        x, v, k, l = margin[side], values[side], near[side], wide[side]
        curve = np.column_stack([np.ones_like(x), x, x * x])
        line = curve[:, :2]
        line_k, curve_l = line * k[:, None], curve * l[:, None]
        g, gc = np.linalg.inv(line_k.T @ line), np.linalg.inv(curve_l.T @ curve)
        q = line_k - h ** 2 * np.outer(curve_l @ gc[2], line_k.T @ (x / h) ** 2)                   # the line's weights less those of the bend that the wider window shows
        u = line_k.T @ v
        products = products + v[:, 1:].T @ (v * k[:, None]) - u[:, 1:].T @ (g @ u)
        sides.append((g[0] @ u, g[0] @ (q.T @ v), v - curve @ (gc @ (curve_l.T @ v)), q @ g[0], np.unique(place[side], return_inverse=True)[1]))
    take = np.r_[1.0, -(np.linalg.pinv(products[:, 1:], hermitian=True) @ products[:, 0])]
    est, middle = (float((sides[1][i] - sides[0][i]) @ take) for i in (0, 1))
    spread = 0.0
    for _, _, left, q, c in sides:
        n, places = len(c), c.max() + 1
        spread += (np.bincount(c, q * (left @ take)) ** 2).sum() * (n - 1) / (n - 3) * places / (places - 1)
    return est, middle, spread ** 0.5


def alike_by_lot(s: pd.DataFrame, real: dict, h: float, b: float) -> pd.DataFrame:
    """How often does a coin that picks the winners give a number as far from zero as the row on votes of the same state and year?"""
    d, cells = _cells(s, h, b)
    held = np.column_stack([d[ADJ].to_numpy(float), cells.to_numpy()])
    values, w, place = np.column_stack([d[Y].to_numpy(float), held - held.mean(axis=0)]), d["w"].to_numpy(float), pd.factorize(d["gov_id"])[0]
    est, middle, se = in_matrices(values, d["margin"].to_numpy(float), w, place, h, b)
    if not np.allclose([est, middle, se], [real["est"], (real["lo"] + real["hi"]) / 2, real["se"]], rtol=1e-6, atol=1e-9):
        raise ValueError("the matrices do not give the number of the main program")
    drawn = (in_matrices(values, scramble(d[["gov_id", "date", "margin"]], seed=5_000 + i)["margin"].to_numpy(float), w, place, h, b) for i in range(DRAWS))
    return beside_the_draws(pd.DataFrame([dict(est=e, z=m / x) for e, m, x in drawn]), real)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--unblind", action="store_true")
    a = ap.parse_args(argv)
    folder = OUT / ("real" if a.unblind else "blind")
    fresh, study = pd.read_parquet(PRIVATE / f"fresh_{folder.name}.parquet"), pd.read_parquet(ROOT / "data" / "interim" / "wide.parquet")
    if not a.unblind:
        study = scramble(study)

    def out(name, t):
        t.to_csv(folder / f"closer_{name}.csv", index=False)
        print(f"\n== {name}\n{t.round(4).to_string(max_colwidth=60)}", flush=True)

    s, old = sample_new_money(fresh).reset_index(drop=True), sample_new_money(study).reset_index(drop=True)
    main_ = rd(ready(s, Y, ADJ), Y, covs=ADJ)
    h, b = main_["h"], main_["b"]
    samples = {"fresh votes": s, "the study's votes": old}
    out("errors", without_errors(s, old))
    out("line", at_the_line(samples))
    out("parts", by_part(fresh, h=h, b=b))
    same = alike(samples, h, b)
    out("alike", same)
    out("alike_lot", alike_by_lot(s, next(r for r in same.to_dict("records") if r["check"] == SAME and r["sample"] == "fresh votes"), h, b))


if __name__ == "__main__":
    main()
