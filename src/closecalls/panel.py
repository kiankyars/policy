"""Line votes up with outcomes: how much did this place change after its vote, compared with its state?"""
from __future__ import annotations

from pathlib import Path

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


class Series:
    """One outcome as a government-by-period table of logs (or levels), with the state's average change removed."""

    def __init__(self, df: pd.DataFrame, value: str, period: str, monthly: bool, log: bool, min_peers: int = 8,
                 peers: str = "state"):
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
        self.group = self.govs.str[:3] if peers == "state" else self.govs.map(peers)
        self.rows = {g: np.flatnonzero(self.group == g) for g in pd.unique(self.group)}
        self.min_peers, self._cache = min_peers, {}

    def col(self, dates: pd.Series) -> np.ndarray:
        t = dates.dt.year * 12 + dates.dt.month - 1 if self.monthly else dates.dt.year
        return (t - self.t0).to_numpy(int)

    def at(self, row: np.ndarray, col: np.ndarray) -> np.ndarray:
        ok = (row >= 0) & (col >= 0) & (col < self.n)
        out = np.full(len(row), np.nan)
        out[ok] = self.x[row[ok], col[ok]]
        return out

    def _peer_change(self, g, a: int, b: int) -> float:
        key = (g, a, b)
        if key not in self._cache:
            m = np.nan
            if 0 <= a < self.n and 0 <= b < self.n:
                r = self.rows.get(g, np.array([], int))
                diff = self.x[r, b] - self.x[r, a]
                diff = diff[np.isfinite(diff)]
                if len(diff) >= self.min_peers:
                    m = float(diff.mean())
            self._cache[key] = m
        return self._cache[key]

    def change(self, gov_id: pd.Series, date: pd.Series, start: int, end: int, relative: bool = True) -> np.ndarray:
        """Change from `start` to `end` periods after the vote (negative = before), less the peer average change."""
        row, c = self.govs.get_indexer(gov_id), self.col(date)
        d = self.at(row, c + end) - self.at(row, c + start)
        if relative:
            grp = np.where(row >= 0, self.group.to_numpy()[np.maximum(row, 0)], None)
            d = d - np.array([self._peer_change(g, a + start, a + end) if g is not None else np.nan
                              for g, a in zip(grp, c)])
        return d

    def window_mean(self, gov_id, date, first: int, last: int) -> np.ndarray:
        row, c = self.govs.get_indexer(gov_id), self.col(date)
        return np.mean([self.at(row, c + k) for k in range(first, last + 1)], axis=0)

    def window_change(self, gov_id, date, before: tuple[int, int], after: tuple[int, int]) -> np.ndarray:
        """Mean over the `after` window minus mean over the `before` window, less the same thing for peers."""
        own = self.window_mean(gov_id, date, *after) - self.window_mean(gov_id, date, *before)
        row, c = self.govs.get_indexer(gov_id), self.col(date)
        out = np.full(len(own), np.nan)
        cache = {}
        for i in np.flatnonzero(np.isfinite(own)):
            g, a = self.group[row[i]], c[i]
            if (g, a) not in cache:
                r = self.rows[g]
                lo = [self.x[r, a + k] for k in range(before[0], before[1] + 1)]
                hi = [self.x[r, a + k] for k in range(after[0], after[1] + 1)]
                diff = np.mean(hi, axis=0) - np.mean(lo, axis=0)
                diff = diff[np.isfinite(diff)]
                cache[g, a] = diff.mean() if len(diff) >= self.min_peers else np.nan
            out[i] = own[i] - cache[g, a]
        return out


def winsor(x: np.ndarray, pct: float = 1.0) -> np.ndarray:
    lo, hi = np.nanpercentile(x, [pct, 100 - pct])
    return np.clip(x, lo, hi)


def prepare_votes(sources=None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """All votes, screened for fairness, de-duplicated across sources, weighted by government-day."""
    v, log = screen(drop_repeats(load_votes(sources)))
    v["w"] = government_day_weights(v)
    return v, log
