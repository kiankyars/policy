"""Line votes up with outcomes: how much did this place change after its vote, compared with its state?"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

from . import repairs
from .geo import ROOT, load_govs
from .purpose import lowers_tax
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
    v["lowers"] = False
    money = v["is_money"].astype(bool)
    v.loc[money, "lowers"] = v.loc[money, "title"].map(lowers_tax).astype(bool)
    return repairs.apply(repairs.relabel(v)).reset_index(drop=True)


# Lists that overlap, best first. Where two hold the same vote, the better one's copy stays.
OHIO = ("oh_sos", "oh_counties", "oh_osba")                 # state results, county reports, the school boards' typed list
NATIONAL = "landvote"


def drop_repeats(v: pd.DataFrame, sound: pd.Series | None = None, gap: float = 3.0, days: int = 7) -> pd.DataFrame:
    """Leave one copy of a vote that two lists hold.

    A copy is a question of the same place and kind in the same week whose yes share is within three points, or one with
    identical counts within 45 days (a mistyped date). Copies are paired one to one, closest shares first, so two questions on
    one ballot stay two. Where each Ohio list has a single question, 99 in 100 copies are within 2.2 points and none disagrees
    about the winner.

    `sound` marks votes from lists that passed the fairness screen. Where only one copy is sound, that one stays: a list that
    lacks defeats must not take the wins out of a list that has both. What the kept copy does not know (new or renewed, what
    for) is taken from the one that goes.
    """
    x = v.loc[v["gov_id"].notna(), ["vote_id", "source", "gov_id", "date", "yes", "no", "yes_share", "is_money", "title"]]
    rank = {**{s: 0 for s in x["source"].unique()}, **{s: i for i, s in enumerate(OHIO)}, NATIONAL: 9}
    x = x.assign(rank=x["source"].map(rank))
    if sound is not None:
        x["rank"] += np.where(sound.reindex(x.index), 0, 100)
    many = x[x["source"].isin([*OHIO, NATIONAL])]
    m = pd.concat([many.merge(x, on=["gov_id", "is_money"], suffixes=("", "_s")), x.merge(many, on=["gov_id", "is_money"], suffixes=("", "_s"))])
    m = m.drop_duplicates(["vote_id", "vote_id_s"])
    # The Massachusetts revenue list has no preservation surcharges: a like share there is another question.
    cpa = "Community Preservation Act"
    other = ((m["source_s"] == "ma_dls") & m["title"].str.contains(cpa)) | ((m["source"] == "ma_dls") & m["title_s"].str.contains(cpa))
    ohio = m["source"].isin(OHIO) & m["source_s"].isin(OHIO)
    national = m["source"].eq(NATIONAL) != m["source_s"].eq(NATIONAL)
    m = m[(m["rank_s"] < m["rank"]) & (m["source"] != m["source_s"]) & (ohio | national) & ~other]
    m["gap"] = (m["yes_share"] - m["yes_share_s"]).abs()
    apart = (m["date"] - m["date_s"]).dt.days.abs()
    m["exact"] = (m["yes"] == m["yes_s"]) & (m["no"] == m["no_s"])
    m = m[((apart <= days) & (m["gap"] < gap)) | ((apart <= 45) & m["exact"])]
    gone, taken, fill = set(), set(), []
    for r in m.sort_values(["exact", "gap", "vote_id", "vote_id_s"], ascending=[False, True, True, True]).itertuples():
        if r.vote_id in gone or r.vote_id_s in gone or (r.vote_id_s, r.source) in taken:
            continue
        gone.add(r.vote_id)
        taken.add((r.vote_id_s, r.source))
        fill.append((r.vote_id_s, r.vote_id))
    if fill:
        v, at = v.copy(), pd.Series(v.index, index=v["vote_id"])
        keep, lost = (at[[p[i] for p in fill]].to_numpy() for i in (0, 1))
        for col in ("new_or_renewal", "purpose"):
            known = v.loc[lost, col].to_numpy()
            take = v.loc[keep, col].eq("unknown").to_numpy() & (known != "unknown")
            v.loc[keep[take], col] = known[take]
    return v[~v["vote_id"].isin(gone)]


def county_of(gov_id: pd.Series) -> pd.Series:
    """The county code of a government; the government itself where the code is missing or belongs to another state.

    Names will not do: school districts write "Contra Costa County" where cities write "CONTRA COSTA".
    """
    g = load_govs().dropna(subset=["county_fips"]).drop_duplicates("gov_id").set_index("gov_id")["county_fips"].astype(str)
    c = gov_id.map(g)
    return c.where(c.str[:2].eq(gov_id.str[1:3]), gov_id)


NEW_ENGLAND = ("09", "23", "25", "33", "44", "50")


def peer_group(gov_id: pd.Index) -> np.ndarray:
    """A code for the state and kind of each government: the places whose average change is taken off.

    Townships are apart from cities, as they pay for different things, except in New England, where a town does what a city does.
    """
    gov_id = pd.Index(gov_id).astype(str)
    g = load_govs().drop_duplicates("gov_id").set_index("gov_id")["kind"]
    town = pd.Series(gov_id.map(g)).eq("township").to_numpy() & ~gov_id.str[1:3].isin(NEW_ENGLAND)
    return pd.factorize(gov_id.str[:3] + np.where(town, "t", ""))[0]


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
        self.code = peer_group(self.govs)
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

    def nearby(self, gov_id: pd.Series, date: pd.Series, start: int, end: int, least: int = 2) -> np.ndarray:
        """The same number as `change`, averaged over the county's other places of that kind; missing where fewer than `least` have it."""
        if not hasattr(self, "near"):
            self.near = pd.factorize(self.govs.str[0] + county_of(pd.Series(self.govs)).to_numpy())[0]
        row, c = self.row(gov_id), self.col(date)
        out = np.full(len(row), np.nan)
        kinds, places, everyone = self.code.max() + 1, self.near.max() + 1, np.arange(len(self.govs))
        for a in np.unique(c[row >= 0]):
            d = self._cols(everyone, a, end) - self._cols(everyone, a, start)
            ok = np.isfinite(d)
            if not ok.any():
                continue
            with np.errstate(invalid="ignore", divide="ignore"):
                n = np.bincount(self.code[ok], minlength=kinds)
                d = d - np.where(n >= self.min_peers, np.bincount(self.code[ok], d[ok], minlength=kinds) / n, np.nan)[self.code]
                ok = np.isfinite(d)
                total, count = np.bincount(self.near[ok], d[ok], minlength=places), np.bincount(self.near[ok], minlength=places)
                i = np.flatnonzero((c == a) & (row >= 0))
                r = row[i]
                others = count[self.near[r]] - ok[r]
                out[i] = np.where(others >= least, (total[self.near[r]] - np.where(ok[r], d[r], 0)) / others, np.nan)
        return out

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
        kind = peer_group(self.govs)
        self.groups = [np.flatnonzero(kind == g) for g in range(kind.max() + 1)]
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
    v = load_votes(sources)
    first, _ = screen(v)
    v, log = screen(drop_repeats(v, sound=first["usable"]))
    v = v[v["gov_id"].notna() & ~v["gov_id"].astype(str).str.startswith("X") & ~repairs.zone_only(v)].copy()
    v["w"] = government_day_weights(v)
    return v, log
