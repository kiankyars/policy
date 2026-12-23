"""Line votes up with outcomes: how much did this place change after its vote, compared with its state?"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

from .geo import ROOT
from .rd import government_day_weights
from .screen import screen

OUT = ROOT / "data" / "interim" / "outcomes"
VOTE_DIRS = [ROOT / "data" / "votes", ROOT / "data" / "interim" / "votes"]


def load_votes(sources: list[str] | None = None) -> pd.DataFrame:
    parts = []
    for folder in VOTE_DIRS:
        for f in sorted(folder.glob("*.csv.gz")):
            if f.name.endswith(".rejected.csv.gz") or (sources and f.name.split(".")[0] not in sources):
                continue
            parts.append(pd.read_csv(f, parse_dates=["date"], low_memory=False, dtype={"gov_id": str, "county": str}))
    v = pd.concat(parts, ignore_index=True)
    v["title"] = v["title"].fillna("")
    v["year"] = v["date"].dt.year
    return v


def drop_repeats(v: pd.DataFrame, national=("landvote",)) -> pd.DataFrame:
    """The national file overlaps the state files. Drop its copy when the same place voted the same share that week."""
    nat = v["source"].isin(national)
    a, b = v[nat], v[~nat][["gov_id", "date", "yes_share"]]
    if a.empty:
        return v
    m = a[["vote_id", "gov_id", "date", "yes_share"]].merge(b, on="gov_id", suffixes=("", "_s"))
    same = ((m["date"] - m["date_s"]).dt.days.abs() <= 7) & ((m["yes_share"] - m["yes_share_s"]).abs() < 0.6)
    return v[~v["vote_id"].isin(m.loc[same, "vote_id"])]


def _mean(stack: np.ndarray, need: int) -> np.ndarray:
    """Average over the first axis where at least `need` values exist, else missing."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        m = np.nanmean(stack, axis=0)
    return np.where(np.isfinite(stack).sum(axis=0) >= need, m, np.nan)


class Series:
    """One outcome as a government-by-period table of logs (or levels), with the state's average change removed."""

    def __init__(self, df: pd.DataFrame, value: str, period: str, monthly: bool, log: bool, min_peers: int = 8):
        d = df[["gov_id", period, value]].dropna()
        if log:
            d = d[d[value] > 0]
        if d.duplicated(["gov_id", period]).any():
            raise ValueError(f"{value}: more than one row per government and period")
        per = d[period]
        t = (per.dt.year * 12 + per.dt.month - 1) if monthly else per.astype(int)
        self.monthly, self.t0, self.n = monthly, int(t.min()), int(t.max() - t.min() + 1)
        self.govs = pd.Index(sorted(d["gov_id"].unique()))
        self.x = np.full((len(self.govs), self.n), np.nan, dtype=np.float64)
        v = d[value].to_numpy(float)
        self.x[self.govs.get_indexer(d["gov_id"]), (t - self.t0).to_numpy(int)] = np.log(v) if log else v
        # Peers: the same kind of government (first letter of the id) in the same state (next two digits).
        self.code, _ = pd.factorize(self.govs.str[:3])
        self.rows = {g: np.flatnonzero(self.code == g) for g in range(self.code.max() + 1)}
        self.min_peers, self._cache = min_peers, {}

    def row(self, gov_id) -> np.ndarray:
        return self.govs.get_indexer(gov_id)

    def col(self, dates: pd.Series) -> np.ndarray:
        """Column of each date; whole numbers are taken as years."""
        if pd.api.types.is_datetime64_any_dtype(dates):
            t = dates.dt.year * 12 + dates.dt.month - 1 if self.monthly else dates.dt.year
        else:
            t = dates
        return (t - self.t0).to_numpy(int)

    def at(self, row: np.ndarray, col: np.ndarray) -> np.ndarray:
        ok = (row >= 0) & (col >= 0) & (col < self.n)
        out = np.full(len(row), np.nan)
        out[ok] = self.x[row[ok], col[ok]]
        return out

    def _less_peers(self, own: np.ndarray, row: np.ndarray, col: np.ndarray, key: tuple, compute) -> np.ndarray:
        """Subtract the average of compute(rows, col) over the state's places of the same kind."""
        out = np.full(len(own), np.nan)
        ok = np.isfinite(own) & (row >= 0)
        pairs, where = np.unique(np.stack([self.code[row[ok]], col[ok]]), axis=1, return_inverse=True)
        means = np.empty(pairs.shape[1])
        for i, (g, a) in enumerate(pairs.T.tolist()):
            k = (g, a, *key)
            if k not in self._cache:
                d = compute(self.rows[g], a)
                d = d[np.isfinite(d)]
                self._cache[k] = float(d.mean()) if len(d) >= self.min_peers else np.nan
            means[i] = self._cache[k]
        out[ok] = own[ok] - means[np.ravel(where)]
        return out

    def _cols(self, rows, a, k):
        return self.x[rows, a + k] if 0 <= a + k < self.n else np.full(len(rows), np.nan)

    def change(self, gov_id: pd.Series, date: pd.Series, start: int, end: int, relative: bool = True) -> np.ndarray:
        """Change from `start` to `end` periods after the vote (negative = before), less the peer average change."""
        row, c = self.row(gov_id), self.col(date)
        d = self.at(row, c + end) - self.at(row, c + start)
        if not relative:
            return d
        return self._less_peers(d, row, c, ("change", start, end),
                                lambda r, a: self._cols(r, a, end) - self._cols(r, a, start))

    def window_mean(self, gov_id, date, first: int, last: int, need: int | None = None) -> np.ndarray:
        row, c = self.row(gov_id), self.col(date)
        return _mean(np.stack([self.at(row, c + k) for k in range(first, last + 1)]), need or last - first + 1)

    def window_change(self, gov_id, date, before: tuple[int, int], after: tuple[int, int], need: int | None = None,
                      relative: bool = True) -> np.ndarray:
        """Mean over the `after` window minus mean over the `before` window, less the same thing for peers."""
        own = self.window_mean(gov_id, date, *after, need) - self.window_mean(gov_id, date, *before, need)
        if not relative:
            return own

        def peers(r, a):
            w = lambda lo, hi: _mean(np.stack([self._cols(r, a, k) for k in range(lo, hi + 1)]), need or hi - lo + 1)
            return w(*after) - w(*before)
        return self._less_peers(own, self.row(gov_id), self.col(date), ("window", before, after, need), peers)


def window_table(x: np.ndarray, lo: int, hi: int, need: int) -> np.ndarray:
    """For every row and every column e: the mean of columns e+lo..e+hi where at least `need` exist, else missing."""
    ok = np.isfinite(x)
    pad = lambda m: np.concatenate([np.zeros((len(m), 1)), np.cumsum(m, axis=1)], axis=1)
    total, count = pad(np.where(ok, x, 0.0)), pad(ok.astype(float))
    e = np.arange(x.shape[1])
    first, last = np.clip(e + lo, 0, x.shape[1]), np.clip(e + hi + 1, 0, x.shape[1])
    n = count[:, last] - count[:, first]
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(n >= need, (total[:, last] - total[:, first]) / n, np.nan)


class Budget:
    """Money outcomes in percent of the place's own budget before the vote, net of the state average change.

    `year` is the budget year. The vote falls in event year e. A value k years on is
    100 * (x[e+k] - mean of x over e-3..e-1) / (mean of base over e-3..e-1), in constant dollars.
    """

    def __init__(self, df: pd.DataFrame, year: str, base: str, cpi: str, before=(-3, -1), need: int = 2, min_peers: int = 8):
        d = df[df[year].notna()]
        self.year, self.before, self.need, self.min_peers = d[year].astype(int).to_numpy(), before, need, min_peers
        self.df, self.cpi = d, d[cpi].to_numpy(float)
        self.govs = pd.Index(sorted(d["gov_id"].unique()))
        self.row = self.govs.get_indexer(d["gov_id"])
        self.t0, self.n = int(self.year.min()), int(self.year.max() - self.year.min() + 1)
        if pd.DataFrame({"r": self.row, "y": self.year}).duplicated().any():
            raise ValueError("more than one row per government and budget year")
        kind = self.govs.str[:3]
        self.groups = [np.flatnonzero(kind == g) for g in pd.unique(kind)]
        self._tables: dict[str, np.ndarray] = {}
        den = window_table(self.table(base), *before, need)
        self.den = np.where(den > 0, den, np.nan)

    def table(self, col: str) -> np.ndarray:
        if col not in self._tables:
            x = np.full((len(self.govs), self.n), np.nan)
            x[self.row, self.year - self.t0] = self.df[col].to_numpy(float) / self.cpi * 320.0
            self._tables[col] = x
        return self._tables[col]

    def effect(self, col: str, gov_id: pd.Series, event: pd.Series, after: tuple[int, int], need: int = 2,
               winsor_pct: float = 1.0) -> np.ndarray:
        x = self.table(col)
        d = 100 * (window_table(x, *after, min(need, after[1] - after[0] + 1)) - window_table(x, *self.before, self.need)) / self.den
        for r in self.groups:                                 # take off the state's average, with extreme towns pulled in
            g = d[r]
            enough = np.isfinite(g).sum(axis=0) >= self.min_peers
            m = np.full(self.n, np.nan)
            if enough.any():
                lo, hi = np.nanpercentile(g[:, enough], [winsor_pct, 100 - winsor_pct], axis=0)
                m[enough] = np.nanmean(np.clip(g[:, enough], lo, hi), axis=0)
            d[r] = g - m
        row, c = self.govs.get_indexer(gov_id), event.to_numpy(int) - self.t0
        ok = (row >= 0) & (c >= 0) & (c < self.n)
        out = np.full(len(row), np.nan)
        out[ok] = d[row[ok], c[ok]]
        return out


def winsor(x: np.ndarray, pct: float = 1.0) -> np.ndarray:
    if not np.isfinite(x).any():
        return x
    lo, hi = np.nanpercentile(x, [pct, 100 - pct])
    return np.clip(x, lo, hi)


def prepare_votes(sources=None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """All votes, screened for fairness, de-duplicated across sources, weighted by government-day."""
    v, log = screen(drop_repeats(load_votes(sources)))
    v["w"] = government_day_weights(v)
    return v, log
