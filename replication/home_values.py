"""Close Calls: independent replication of the home-value results.

Takes a file of votes, builds every home-value outcome from the index panels, and estimates the jump at the line between a
narrow no and a narrow yes. It shares no code with the study and ignores the outcome columns in the file it is given.

    python home_values.py --wide wide_scrambled.parquet --out home_values.csv [--county name] [--panels DIR] [--govs FILE] [--only primary,measure]

--county says how places are put into counties, for the neighbor version and for errors clustered by county: by county code (the
default), or by county name as an early version of the study did. By name, a county's school districts ("Bibb County") are apart
from its cities ("BIBB"), and 27 school districts are apart from the others of their county.

Outcomes, all in logs and all net of the average change over the same period among places of the same kind in the same state (at
least 8 with data). The kinds are counties, school districts, and cities; townships are a kind of their own except in New England.
    zc_m{m}   Zillow city index, from 3 months before the month of the vote to m months after it; zc_trend: month -39 to -3
    za_m{m}   the same with Zillow's ZIP index averaged up to the government, where at least half of its homes are covered
    fh_y{k}   FHFA index, from the year before the vote to k years after it, coverage >= 0.5; fh_trend: year -4 to -1
    hv_{k}    zc where both zc_m36 and zc_trend exist, else fh; the same choice for every horizon of a vote
    hv_early  the two years before the trend begins: month -63 to -39, or year -6 to -4
    near_{k}  the mean of hv_{k} over the other places in the same county whose id starts with the same letter, measured over the
              same period on the same index, where at least two have it; else 0, and then alone_{k} = 1

Sample: usable new or increased taxes and bonds. Questions one government asks on one day share a total weight of one.
Estimate: rdrobust, local linear, triangular kernel, default bandwidth, clustered by government. est is the conventional
estimate; se, lo, hi and p are the robust bias-corrected ones. est_hand and se_hand repeat est and se with plain weighted least
squares at rdrobust's bandwidths, so nothing but the bandwidth choice rests on that package. (Tested with rdrobust 2.1.3.)
No estimate is given with fewer than 40 votes on a side or 30 inside the bandwidth.
"""
import argparse
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    from rdrobust import rdrobust

ROOT = Path(__file__).resolve().parents[1]
VOTE = ["vote_id", "state", "date", "gov_id", "gov_type", "mechanism", "new_or_renewal", "is_money", "lowers", "usable", "set_aside",
        "passed_basis", "margin"]
ALSO = ["permits_1to3", "pop_y5", "pop_trend"]
MONTHS = [-60, -48, -36, -24, -12, 0, 12, 24, 36, 48, 60, 72, 84, 96]
YEARS = [-5, -4, -3, -2, 0, 1, 2, 3, 4, 5, 6, 7, 8]
WINDOW, PEERS, COVERAGE, NEIGHBOURS = 30.0, 8, 0.5, 2
NEW_ENGLAND = {"09", "23", "25", "33", "44", "50"}


def months(date):
    return (date.dt.year * 12 + date.dt.month - 1).astype("int64")


def years(date):
    return date.dt.year.astype("int64")


def table(folder, name, period, clock, covered=False):
    """One index as a government x period table of log_index."""
    keep = [("coverage", ">=", COVERAGE)] if covered else None
    d = pd.read_parquet(f"{folder}/{name}.parquet", columns=["gov_id", period, "log_index"], filters=keep)
    d["t"] = clock(d[period]) if period == "month" else d[period].astype("int64")
    m = d.pivot(index="gov_id", columns="t", values="log_index")
    return m.reindex(columns=range(m.columns.min(), m.columns.max() + 1))


class Index:
    """A government x period table that knows which places are of one kind and which lie in one county."""

    def __init__(self, frame, govs):
        self.x, self.first, self.ids = frame.to_numpy(), int(frame.columns[0]), frame.index
        known = govs.reindex(frame.index)
        town = (known["kind"] == "township") & ~frame.index.str[1:3].isin(NEW_ENGLAND)
        self.kind = pd.factorize(frame.index.str[:3] + np.where(town, "+", ""))[0]
        home = known["home"].astype(object).where(known["home"].notna(), "only " + frame.index)         # no county on file: no neighbors
        self.area = pd.factorize(frame.index.str[:3] + "|" + home.astype(str))[0]

    def net(self, t, start, end):
        """Change from t + start to t + end of every place, less the mean change of its kind."""
        a, b = t + start - self.first, t + end - self.first
        if min(a, b) < 0 or max(a, b) >= self.x.shape[1]:
            return np.full(len(self.x), np.nan)
        d = self.x[:, b] - self.x[:, a]
        g = pd.Series(d).groupby(self.kind)
        return d - g.transform("mean").where(g.transform("count") >= PEERS).to_numpy()

    def change(self, gov, when, start, end, near=False):
        """The net change for each vote; with near=True also the mean net change of the county's other places of that letter."""
        row, when = self.ids.get_indexer(gov), when.to_numpy()
        own, other = np.full(len(gov), np.nan), np.full(len(gov), np.nan)
        for t in np.unique(when):
            i = np.flatnonzero((when == t) & (row >= 0))
            d = self.net(t, start, end)
            if not len(i) or not np.isfinite(d).any():
                continue
            own[i] = d[row[i]]
            if near:
                s = pd.Series(d).groupby(self.area)
                total, count = s.transform("sum").to_numpy(), s.transform("count").to_numpy()
                me = np.isfinite(d)
                n = count - me
                with np.errstate(invalid="ignore", divide="ignore"):
                    mean = np.where(n >= NEIGHBOURS, (total - np.where(me, d, 0)) / n, np.nan)
                other[i] = mean[row[i]]
        return (own, other) if near else own


def outcomes(v, folder, govs_file, zips=True, by_name=False):
    govs = pd.read_parquet(govs_file, columns=["gov_id", "kind", "county", "county_fips"]).drop_duplicates("gov_id").set_index("gov_id")
    govs["home"] = govs.index.str[1:3] + "-" + govs["county"] if by_name else govs["county_fips"]
    gov, m, y, o = v["gov_id"], months(v["date"]), years(v["date"]), {}
    if zips:
        area = Index(table(folder, "zhvi_area", "month", months, covered=True), govs)
        o |= {f"za_m{k}": area.change(gov, m, -3, k) for k in MONTHS}
        o["za_trend"] = area.change(gov, m, -39, -3)
        del area
    city, fhfa = Index(table(folder, "zhvi_city", "month", months), govs), Index(table(folder, "hpi_area", "year", years, covered=True), govs)
    near = {}
    for k in MONTHS:
        o[f"zc_m{k}"], near["z", k] = city.change(gov, m, -3, k, near=True)
    for k in YEARS:
        o[f"fh_y{k}"], near["f", k] = fhfa.change(gov, y, -1, k, near=True)
    o["zc_trend"], o["fh_trend"] = city.change(gov, m, -39, -3), fhfa.change(gov, y, -4, -1)
    zillow = np.isfinite(o["zc_m36"]) & np.isfinite(o["zc_trend"])
    for k in YEARS:
        if k != 0:
            o[f"hv_{k}"] = np.where(zillow, o[f"zc_m{12 * k}"], o[f"fh_y{k}"])
            z = np.where(zillow, near["z", 12 * k], near["f", k])
            o[f"near_{k}"], o[f"alone_{k}"] = np.where(np.isfinite(z), z, 0.0), np.where(np.isfinite(z), 0.0, 1.0)
    o["hv_trend"] = np.where(zillow, o["zc_trend"], o["fh_trend"])
    o["hv_early"] = np.where(zillow, city.change(gov, m, -63, -39), fhfa.change(gov, y, -6, -4))
    # Share of the homes behind the index that are the government's own.
    one = lambda name, col: gov.map(pd.read_parquet(f"{folder}/{name}.parquet", columns=["gov_id", col])
                                    .drop_duplicates("gov_id").set_index("gov_id")[col]).to_numpy(float)
    o["hv_own"] = np.where(zillow, np.minimum(1, 1 / one("zhvi_city", "area_ratio")), one("hpi_area", "own_share"))
    o["home"] = gov.map(govs["home"]).astype(object).where(gov.map(govs["home"]).notna(), gov)
    # Of the county's other places in the index, the share that won new money on the same day.
    pool = pd.Series(1, pd.MultiIndex.from_arrays([city.ids.union(fhfa.ids).str[0], govs["home"].reindex(city.ids.union(fhfa.ids))])).groupby(level=[0, 1]).size()
    won = v.loc[new_money(v) & v["usable"] & (v["margin"] >= 0), ["gov_id", "date"]].drop_duplicates()
    won = won.assign(n=1, letter=won["gov_id"].str[0], home=won["gov_id"].map(govs["home"]))
    key = pd.MultiIndex.from_arrays([gov.str[0], gov.map(govs["home"]), v["date"]])
    winners = won.groupby(["letter", "home", "date"])["n"].sum().reindex(key).fillna(0).to_numpy()
    me = won.set_index(["gov_id", "date"])["n"].reindex(pd.MultiIndex.from_arrays([gov, v["date"]])).fillna(0).to_numpy()
    others = pool.reindex(key.droplevel(2)).to_numpy(float) - 1
    o["neighbors_won"] = np.where((others >= NEIGHBOURS) & (o["alone_3"] == 0), np.minimum(1, (winners - me) / np.maximum(others, 1)), np.nan)
    return pd.concat([v, pd.DataFrame(o, index=v.index)], axis=1)


def by_hand(x, y, z, w, g, h, b):
    """The jump at zero and its robust cluster error: a line on each side at bandwidth h, less the bias a parabola at b shows."""
    yz, sides = np.column_stack([y, z]), []
    for side in (x < 0, x >= 0):
        i = side & (np.abs(x) < max(h, b))
        u, d, near, wide = x[i], yz[i], w[i] * np.clip(1 - np.abs(x[i]) / h, 0, None), w[i] * np.clip(1 - np.abs(x[i]) / b, 0, None)
        line, curve = np.vander(u, 2, increasing=True), np.vander(u, 3, increasing=True)
        fit1 = np.linalg.solve(line.T * near @ line, line.T * near)            # rows: intercept, slope
        fit2 = np.linalg.solve(curve.T * wide @ curve, curve.T * wide)         # rows: intercept, slope, curvature
        res = d - line @ (fit1 @ d)
        push = fit1[0] - (fit1[0] @ u ** 2) * fit2[2]                          # each vote's weight in the bias-corrected intercept
        sides.append((fit1[0] @ d, res.T * near @ res, push[:, None] * (d - curve @ (fit2 @ d)), g[i]))
    s = sides[0][1] + sides[1][1]
    q = np.concatenate([[1.0], -np.linalg.pinv(s[1:, 1:]) @ s[1:, 0]])         # common slopes on the covariates
    var = 0.0
    for _, _, e, who in sides:
        n, sums = len(who), pd.Series(e @ q).groupby(who).sum()
        var += (sums ** 2).sum() * (n - 1) / (n - 3) * len(sums) / (len(sums) - 1)
    return (sides[1][0] - sides[0][0]) @ q, np.sqrt(var), q[1:] * -1


def estimate(s, y, covs=(), h=None, b=None, cluster="gov_id", full=False):
    covs = list(covs)
    d = s[list(dict.fromkeys(["margin", "gov_id", "date", y, *covs, cluster]))].dropna()
    d = d[d["margin"].abs() <= WINDOW]
    w, g = (1 / d.groupby(["gov_id", "date"])[y].transform("size")).to_numpy(), pd.factorize(d[cluster])[0]
    x, out, z = d["margin"].to_numpy(), d[y].to_numpy(float), (d[covs] - d[covs].mean()).to_numpy(float)
    left, right = int((x < 0).sum()), int((x >= 0).sum())
    r = dict(y=y, n=len(d), n_left=left, n_right=right)
    if min(left, right) < 40:
        return r
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        f = rdrobust(out, x, kernel="triangular", p=1, all=True, covs=z if covs else None, weights=w, cluster=g, **(dict(h=h, b=b) if h else {}))
    h, b = f.bws.iloc[0, 0], f.bws.iloc[1, 0]
    inside = int(((x < 0) & (x >= -h)).sum()), int(((x >= 0) & (x <= h)).sum())
    if min(inside) >= 30:
        r |= dict(est=f.coef.iloc[0, 0], se=f.se.iloc[2, 0], lo=f.ci.iloc[2, 0], hi=f.ci.iloc[2, 1], p=f.pv.iloc[2, 0])
        r["est_hand"], r["se_hand"], slope = by_hand(x, out, z, w, g, h, b)
        r |= {f"slope_{i + 1}": c for i, c in enumerate(slope)}
    return r | dict(h=h, b=b, eff_left=inside[0], eff_right=inside[1])


def new_money(v):
    return v["is_money"] & (v["mechanism"] != "budget") & (v["new_or_renewal"] != "renewal") & ~v["lowers"]


def no_ask_before(s, days=1096):
    """No other new-money vote of the same government in the `days` before."""
    d = s[["gov_id", "date"]].drop_duplicates().sort_values(["gov_id", "date"])
    last = d.groupby("gov_id")["date"].shift(1)
    recent = d.assign(recent=(d["date"] - last).dt.days <= days).set_index(["gov_id", "date"])["recent"]
    return ~recent.reindex(pd.MultiIndex.from_frame(s[["gov_id", "date"]])).to_numpy(bool)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--wide", required=True, help="one row per vote; only the vote columns are read")
    a.add_argument("--out", required=True, help="CSV to write")
    a.add_argument("--panels", default=ROOT / "data/interim/outcomes", help="folder of the index panels")
    a.add_argument("--govs", default=ROOT / "data/interim/govs.parquet", help="the list of governments (kind and county)")
    a.add_argument("--county", choices=["code", "name"], default="code", help="how places are put into counties")
    a.add_argument("--same-places", action="store_true", help="add the row on votes that also have permits and population: reads from the file only whether those exist")
    a.add_argument("--only", default="", help="comma-separated: primary, measure, event study, check, extra")
    a.add_argument("--keep", default="", help="also write the outcomes, one row per vote, to this parquet file")
    a = a.parse_args()
    t0, only = time.time(), set(filter(None, a.only.split(",")))
    want = lambda name: not only or name in only
    v = outcomes(pd.read_parquet(a.wide, columns=VOTE), a.panels, a.govs, zips=want("measure") or want("event study"), by_name=a.county == "name")
    if a.keep:
        v.to_parquet(a.keep, index=False)
    print(f"[{time.time() - t0:.0f}s] outcomes built for {len(v):,} votes", flush=True)
    asks = new_money(v)
    s, listed, every = v[asks & v["usable"]], v[asks & (v["usable"] | v["set_aside"])], v[asks & ~v["set_aside"]]
    seam, bond = s["date"].between("2009-02-01", "2012-08-31"), s["mechanism"].isin(["bond", "debt_exclusion"])
    adj, near = ["hv_trend"], lambda k: [f"near_{k}", f"alone_{k}"]
    first = estimate(s, "hv_3", adj)

    jobs = [("primary", "home values, 3 years, adjusted for prior trend", s, "hv_3", adj, {}),
            ("primary", "home values, 3 years, unadjusted", s, "hv_3", [], {}),
            ("primary", "home values, 3 years, also adjusted for neighboring places", s, "hv_3", adj + near(3), {}),
            ("primary", "3 years before (should be zero)", s, "hv_-3", [], {}),
            ("primary", "3 years before (should be zero), adjusted for neighboring places", s, "hv_-3", near(-3), {}),
            ("primary", "2 years before (should be zero)", s, "hv_-2", [], {}),
            ("primary", "1 year, adjusted", s, "hv_1", adj, {}),
            ("primary", "5 years, adjusted", s, "hv_5", adj, {}),
            ("primary", "8 years, adjusted", s, "hv_8", adj, {}),
            ("measure", "as planned", s, "hv_3", adj, {}),
            ("measure", "Zillow city only", s, "zc_m36", ["zc_trend"], {}),
            ("measure", "FHFA tracts only", s, "fh_y3", ["fh_trend"], {}),
            ("measure", "Zillow by ZIP", s, "za_m36", ["za_trend"], {}),
            ("measure", "80%+ of the homes are the government's own", s[s["hv_own"] >= 0.8], "hv_3", adj, {}),
            ("measure", "index covers a wider area", s[s["hv_own"] < 0.8], "hv_3", adj, {}),
            ("measure", "without windows across spring 2012", s[~seam], "hv_3", adj, {}),
            ("measure", "known to be new", s[s["new_or_renewal"] == "new"], "hv_3", adj, {}),
            ("measure", "official results only", s[s["passed_basis"] == "official"], "hv_3", adj, {}),
            ("measure", "with the lists set aside", listed, "hv_3", adj, {})]
    jobs += [("event study", "home values", s, f"hv_{k}", [], {}) for k in YEARS if k != 0]
    jobs += [("event study", name, s, f"{tag}_m{k}", [], {}) for tag, name in (("zc", "Zillow city"), ("za", "Zillow by ZIP")) for k in MONTHS]
    jobs += [("event study", "FHFA tract", s, f"fh_y{k}", [], {}) for k in YEARS]

    check = lambda what, d, y="hv_3", c=adj, **kw: jobs.append(("check", what, d, y, c, kw))
    for f in (0.5, 0.75, 1, 1.5, 2):
        check(f"bandwidth: {f:g} x chosen", s, h=first["h"] * f, b=first["b"] * f)
    check("error bars: clustered by county", s, cluster="home")
    check("doughnut: drop votes within 0.25 points", s[s["margin"].abs() >= 0.25])
    for c in (-8, -5, -3, 3, 5, 8):
        d = s[s["margin"] >= 0] if c > 0 else s[s["margin"] < 0]
        check(f"fake threshold: {c:+d} points", d.assign(margin=d["margin"] - c))
    for st in s.loc[s["hv_3"].notna() & (s["margin"].abs() < 5), "state"].value_counts().index[:12]:
        check(f"leave one state out: {st}", s[s["state"] != st])
        check(f"one state alone: {st}", s[s["state"] == st])
    for k in ("municipality", "school_district", "county", "township"):
        check(f"kind of government: {k}", s[s["gov_type"] == k])
    check("kind of measure: bonds", s[bond])
    check("kind of measure: taxes", s[~bond])
    for lo, hi in ((1980, 2002), (2003, 2009), (2010, 2016), (2017, 2023)):
        check(f"period: {lo}-{hi}", s[s["date"].dt.year.between(lo, hi)])
    check("sample: no new-money vote in the three years before", s[no_ask_before(s)])
    check("sample: with the lists and years that failed the fairness screen", every)
    check("sample: every list, those set aside and those that failed the screen", v[asks])
    check("linking: chance of having data on this outcome", s.assign(has=s["hv_3"].notna().astype(float)), "has", [])

    jobs += [("extra", "exact ties (margin 0) left out", s[s["margin"] != 0], "hv_3", adj, {}),
             ("extra", "one question a day only: the closest", s.assign(a=s["margin"].abs()).sort_values(["a", "vote_id"]).drop_duplicates(["gov_id", "date"]), "hv_3", adj, {}),
             ("extra", "neighbor version, clustered by county", s, "hv_3", adj + near(3), dict(cluster="home")),
             ("extra", "neighbor version, 1 year", s, "hv_1", adj + near(1), {}),
             ("extra", "neighbor version, 5 years", s, "hv_5", adj + near(5), {}),
             ("extra", "neighbor version, 8 years", s, "hv_8", adj + near(8), {}),
             ("extra", "what the neighbors' own values did (should be zero unless effects spill over)", s[s["alone_3"] == 0], "near_3", [], dict(cluster="home")),
             ("extra", "share of the neighbors that won new money the same day (should be zero)", s, "neighbors_won", [], dict(cluster="home")),
             ("extra", "two years before the trend begins (should be zero)", s, "hv_early", [], {})]
    if a.same_places:
        has = pd.read_parquet(a.wide, columns=ALSO).notna().all(axis=1).to_numpy()
        jobs.append(("same places", "home values, on votes that also have permits and population", s[has[s.index] & s["hv_trend"].notna()], "hv_3", adj, {}))
    rows = []
    for kind, what, d, y, covs, kw in jobs:
        if want(kind):
            rows.append(dict(table=kind, what=what, **estimate(d, y, covs, **kw)))
            if len(rows) % 20 == 0:
                print(f"[{time.time() - t0:.0f}s] {len(rows)} estimates", flush=True)
                pd.DataFrame(rows).to_csv(a.out, index=False)
    t = pd.DataFrame(rows)
    t.to_csv(a.out, index=False)

    print(f"{len(s):,} new taxes and bonds, {s['gov_id'].nunique():,} governments; {s['hv_3'].notna().sum():,} with home values")
    show = t[t["table"] != "event study"].assign(**{c: t[c].round(4) for c in ("est", "se", "lo", "hi", "p")}, h=t["h"].round(2))
    print(show[["what", "n", "est", "se", "lo", "hi", "p", "h", "eff_left", "eff_right"]].to_string(index=False))
    print(f"largest gap between rdrobust and the regressions by hand: estimate {(t['est'] - t['est_hand']).abs().max():.1e}, "
          f"standard error {(t['se'] - t['se_hand']).abs().max():.1e}")


if __name__ == "__main__":
    sys.exit(main())
