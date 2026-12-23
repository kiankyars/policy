"""Could look-alike towns replace close votes? An independent replication of question 5 of the Close Calls plan.

    python3 look_alikes.py --wide wide.parquet --out table.csv [--panels FOLDER] [--govs FILE]

Outcomes, in percent, less the average change of the same kind of government in the same state (townships are a kind of their own,
except in New England, where towns and cities form one kind):
  home values  change in the log index over three years. Zillow city index from 3 months before the vote to 36 after where a place has
               it and its prior trend; else the federal (FHFA) index from the year before to the third year after.
  population   change in log population from the year before the vote to the fifth year after, pulled in to the 1st and 99th percentile
               over all votes. The same two limits are used for places that never voted.

  close votes      the jump at a margin of zero (rdrobust), on every vote and again on just the votes the twin method can use
  naive            yes against no inside one state, kind of government and year
  twins, said no   each yes-town against up to three different no-towns of the same state, kind and year
  twins, not asked each yes-town against up to three places of the same state and kind that had no vote within three years either
                   side of that day (two rules: no question on new money; no money question at all). The same for no-towns.
                   They did not get the money that day, so an unbiased method shows only what their later wins bring.

Twins are nearest on log population, log home value (last census vintage before the vote) and the outcome's own trend over the three
years before ("rich": also income, education, home ownership, age, race and density), within half a standard deviation (root mean
square of the gaps). The distance that remains is taken out by a regression among the matched twins (Abadie and Imbens). Standard
errors allow for any two pairs that share a government. "before" repeats each comparison on the two years BEFORE the matching window
opens, where the answer must be zero.

"gap" is the distance to the close-vote estimate on the same votes, with a standard error for that difference.
"fair_gap" is the distance to what an UNBIASED twin method should show. Losing a vote does not mean getting no money: some losers win
another question on the same ballot or a later vote. "money" says how much more often (in points) the first group got any new money
between the vote and the end of the outcome's window (3 or 5 years) than the group it is compared with. A close loser does so about
one time in three, a place that never asked never. An unbiased method therefore shows, next to places that never asked, MORE than
the jump at zero for yes-towns, and something for no-towns as well: the jump times money(method) / money(close votes).
"votes" are the votes that enter; "matched" those inside the bandwidth, or with a twin; "twins" the governments that serve as one.

From --wide only the columns in USES are read: no outcome column of the study, no count of votes.
"""
import argparse
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from rdrobust import rdrobust

ROOT = Path(__file__).resolve().parents[1]
USES = ["state", "date", "gov_id", "gov_type", "mechanism", "new_or_renewal", "is_money", "lowers", "usable", "margin"]
CELL, DAY = ["state", "gov_type", "year"], ["state", "gov_type", "date"]
NEW_ENGLAND = ["CT", "ME", "MA", "NH", "RI", "VT"]
NEAR, WINDOW, K, CALIPER, PEERS = 5, 1096, 3, 0.5, 8
HORIZON = {"hv": 1096, "pop": 1827}                                                     # days from the vote to the end of the outcome's window
RICH = ["income", "college", "owners", "old", "white", "density"]
OUTCOMES = {"home values, 3 years": "hv", "population, 5 years": "pop"}
# First year from which the lists hold (nearly) every tax or bond vote of that kind of government; as the study has it.
LISTS = {"CA": dict(county=1998, municipality=1998, school_district=1996), "LA": dict(county=1986, municipality=1986, school_district=1986),
         "TX": dict(county=2003, municipality=2003, school_district=1997), "WA": dict(municipality=2008, school_district=2008),
         "OH": dict(school_district=2004), "WI": dict(school_district=1994), "MI": dict(school_district=1996), "OR": dict(school_district=1997)}


class Panel:
    """Logs by government and period. change(a, b): own change from a to b periods after an event, less the peers' average."""

    def __init__(self, gov, period, value, govs):
        ok = value.notna().to_numpy() & gov.isin(govs.index).to_numpy()
        gov, period, value = gov[ok], period[ok].to_numpy(int), value[ok].to_numpy(float)
        self.ids, self.t0 = pd.Index(np.sort(gov.unique())), period.min()
        self.x = np.full((len(self.ids), period.max() - self.t0 + 73), np.nan)          # room for votes after the last figure: they have a trend
        self.x[self.ids.get_indexer(gov), period - self.t0] = value
        g = govs.loc[self.ids]
        kind = g["kind"].mask(g["kind"].eq("township") & g["state"].isin(NEW_ENGLAND), "municipality")
        self.group, self.done = pd.factorize(g["state"] + kind)[0], {}

    def table(self, a, b):
        if (a, b) not in self.done:
            n, e = self.x.shape[1], np.arange(self.x.shape[1])
            at = lambda k: np.where((e + k >= 0) & (e + k < n), self.x[:, np.clip(e + k, 0, n - 1)], np.nan)
            d = at(b) - at(a)
            total, count = np.zeros((self.group.max() + 1, n)), np.zeros((self.group.max() + 1, n))
            np.add.at(total, self.group, np.nan_to_num(d))
            np.add.at(count, self.group, ~np.isnan(d))
            self.done[a, b] = d - np.where(count >= PEERS, total / np.maximum(count, 1), np.nan)[self.group]
        return self.done[a, b]

    def change(self, gov, event, a, b):
        d = self.table(a, b)
        row, col = self.ids.get_indexer(gov), np.asarray(event) - self.t0
        ok = (row >= 0) & (col >= 0) & (col < d.shape[1])
        out = np.full(len(row), np.nan)
        out[ok] = d[row[ok], col[ok]]
        return out


class Places:
    """Outcomes, trends, changes before the matching window, and traits, of any government around any date."""

    def __init__(self, folder, govs):
        z = pd.read_parquet(f"{folder}/zhvi_city.parquet", columns=["gov_id", "month", "log_index"])
        f = pd.read_parquet(f"{folder}/hpi_area.parquet", columns=["gov_id", "year", "log_index", "coverage"]).query("coverage >= 0.5")
        p = pd.read_parquet(f"{folder}/population.parquet", columns=["gov_id", "year", "population", "population_linked", "source"])
        p = p.sort_values("source").drop_duplicates(["gov_id", "year"])
        # After 2020 the estimates turn the imputed homes of silent permit offices into people.
        q = pd.read_parquet(f"{folder}/permits.parquet", columns=["gov_id", "year", "units_total", "months_reported"])
        q = q[q["year"].between(2020, 2024) & q["months_reported"].eq(0)].groupby("gov_id")["units_total"].agg(["size", "sum"])
        base = p[p["year"] == 2020].set_index("gov_id")["population"].reindex(q.index)
        fed = q.index[(q["size"] >= 3) & (q["sum"] > 0.01 * base)]
        p = p[~(p["gov_id"].isin(fed) & (p["year"] > 2020)) & (p["population_linked"] > 0)]
        self.zillow = Panel(z["gov_id"], z["month"].dt.year * 12 + z["month"].dt.month, z["log_index"], govs)
        self.fhfa = Panel(f["gov_id"], f["year"], f["log_index"], govs)
        self.people = Panel(p["gov_id"], p["year"], np.log(p["population_linked"]), govs)
        t = pd.read_parquet(f"{folder}/traits.parquet", columns=["gov_id", "vintage", "population", "median_home_value", "median_household_income",
                            "share_bachelors", "share_owner_occupied", "share_65plus", "share_white_nonhispanic", "land_area_sqmi"])
        t = t[t["population"] > 0].reset_index(drop=True)
        log = lambda s: np.log(s.astype(float).where(s > 0))
        self.traits = pd.DataFrame(dict(gov_id=t["gov_id"], vintage=t["vintage"].astype("int64"), lpop=log(t["population"]), lval=log(t["median_home_value"]),
                                        income=log(t["median_household_income"]), college=t["share_bachelors"], owners=t["share_owner_occupied"],
                                        old=t["share_65plus"], white=t["share_white_nonhispanic"],
                                        density=log(t["population"] / t["land_area_sqmi"].where(t["land_area_sqmi"] > 0)))).sort_values("vintage")
        self.limits = {}

    def add(self, d):
        """The first call must hold all votes: it sets the limits to which changes in population are pulled in."""
        d = d.reset_index(drop=True).assign(year=lambda q: q["date"].dt.year.astype("int64"))
        month = d["year"] * 12 + d["date"].dt.month
        z = [self.zillow.change(d["gov_id"], month, a, b) for a, b in ((-3, 36), (-39, -3), (-63, -39))]
        f = [self.fhfa.change(d["gov_id"], d["year"], a, b) for a, b in ((-1, 3), (-4, -1), (-6, -4))]
        use = ~np.isnan(z[0]) & ~np.isnan(z[1])
        for name, zi, fh in zip(("hv", "hv_trend", "hv_before"), z, f):
            d[name] = 100 * np.where(use, zi, fh)
        for name, a, b in (("pop", -1, 5), ("pop_trend", -4, -1), ("pop_before", -6, -4)):
            x = 100 * self.people.change(d["gov_id"], d["year"], a, b)
            self.limits.setdefault(name, np.nanpercentile(x, [1, 99]))
            d[name] = np.clip(x, *self.limits[name])
        q = d[["gov_id", "year"]].assign(i=d.index, last=d["year"] - 1).sort_values("last")       # a vintage that ended before the vote year
        m = pd.merge_asof(q, self.traits, left_on="last", right_on="vintage", by="gov_id").set_index("i").sort_index()
        return pd.concat([d, m[["lpop", "lval", *RICH]]], axis=1)


def not_asked(votes, asked, govs, places):
    """Every government of the same state and kind without a question in `asked` within three years of each vote date."""
    day = lambda s: s.to_numpy().astype("datetime64[D]").astype(int)
    ids = govs.reset_index()
    parts = []
    for (state, kind), v in votes.groupby(["state", "gov_type"]):
        pool = pd.Index(ids.loc[(ids["state"] == state) & (ids["kind"] == kind), "gov_id"])
        q = asked[asked["gov_id"].isin(pool)]
        row, when = pool.get_indexer(q["gov_id"]), day(q["date"])
        for date in np.sort(v["date"].unique()):
            free = np.ones(len(pool), bool)
            free[row[np.abs(when - np.datetime64(date, "D").astype(int)) <= WINDOW]] = False
            parts.append(pd.DataFrame({"gov_id": pool[free], "state": state, "gov_type": kind, "date": pd.Timestamp(date)}))
    return places.add(pd.concat(parts, ignore_index=True))


def got_money(d, wins, days):
    """1 where the government wins any new-money question from the day in `d` until `days` later, this day included."""
    names = pd.Index(wins["gov_id"].unique())
    day = lambda s: s.to_numpy().astype("datetime64[D]").astype("int64") + 100_000
    keys = np.sort(names.get_indexer(wins["gov_id"]) * 1_000_000 + day(wins["date"]))
    gov, start = names.get_indexer(d["gov_id"]), day(d["date"])
    any_ = np.searchsorted(keys, gov * 1_000_000 + start + days, "right") > np.searchsorted(keys, gov * 1_000_000 + start, "left")
    return np.where(gov >= 0, any_, False).astype(float)


def day_weights(d):
    return 1 / d.groupby(["gov_id", "date"])["gov_id"].transform("size")


def close_votes(d, y):
    """The jump at zero, with each government's share in the estimate (`score`) for the covariance with the twin estimate."""
    d = d[d["margin"].abs() <= 30].dropna(subset=[y, f"{y}_trend"])
    x, v, w, c = d["margin"].to_numpy(), d[y].to_numpy(), day_weights(d).to_numpy(), d[[f"{y}_trend"]] - d[f"{y}_trend"].mean()
    r = rdrobust(v, x, kernel="triangular", p=1, all=True, covs=c, cluster=pd.factorize(d["gov_id"])[0], weights=w)
    h = float(r.bws.iloc[0, 0])
    k, up = np.clip(1 - np.abs(x) / h, 0, None) * w, (x >= 0).astype(float)
    Z = np.column_stack([up, np.ones(len(x)), x, x * up, c.to_numpy()])
    A = np.linalg.pinv(Z.T @ (Z * k[:, None]))
    b = A @ (Z.T @ (k * v))
    money = A[0] @ (Z.T @ (k * d[f"{y}_money"].to_numpy()))
    score = pd.Series((Z @ A[0]) * k * (v - Z @ b), index=d["gov_id"].to_numpy()).groupby(level=0).sum()
    return dict(est=float(r.coef.iloc[0, 0]), se=float(r.se.iloc[2, 0]), lo=float(r.ci.iloc[2, 0]), hi=float(r.ci.iloc[2, 1]),
                money=100 * money, votes=len(x), matched=int((np.abs(x) <= h).sum())), score


def naive(d, y):
    d = d.dropna(subset=[y])
    less = lambda s: s - (s * d["w"]).groupby([d[c] for c in CELL]).transform("sum") / d.groupby(CELL)["w"].transform("sum")
    x, v = less((d["margin"] >= 0).astype(float)), less(d[y])
    b, sxx = (d["w"] * x * v).sum() / (d["w"] * x * x).sum(), (d["w"] * x * x).sum()
    se = np.sqrt(((d["w"] * x * (v - b * x)).groupby(d["gov_id"]).sum() ** 2).sum()) / sxx
    return dict(est=b, se=se, lo=b - 1.96 * se, hi=b + 1.96 * se, votes=len(d), matched=len(d))


def twins(towns, pool, exact, y, traits):
    """Average gap between towns and their twins; returns the result and each government's share in it."""
    need = [y, f"{y}_before", *traits]
    towns, pool = towns.dropna(subset=need).reset_index(drop=True), pool.dropna(subset=need).reset_index(drop=True)
    X, P = towns[traits].to_numpy(float), pool[traits].to_numpy(float)
    sd = np.concatenate([X, P]).std(axis=0)
    X, P = X / sd, P / sd
    code, names = pd.factorize(np.concatenate([towns["gov_id"], pool["gov_id"]]))
    me, other, cells, found = code[:len(X)], code[len(X):], pool.groupby(exact).indices, []
    for key, rows in towns.groupby(exact).indices.items():
        near = cells.get(key, np.array([], int))
        for i in rows:
            j = near[other[near] != me[i]]                                             # a town is never its own twin
            gap = np.sqrt(((P[j] - X[i]) ** 2).mean(axis=1))
            j, gap = j[gap <= CALIPER], gap[gap <= CALIPER]
            j = j[np.argsort(gap, kind="stable")]
            j = j[np.sort(np.unique(other[j], return_index=True)[1])][:K]              # three different governments, not three rows
            found += [(i, m, 1 / len(j)) for m in j]
    i, j, share = (np.array(a) for a in zip(*found))
    w = towns["w"].to_numpy()[i] * share
    w = w / w.sum()
    use = np.bincount(j, w, len(P))
    at, s = use > 0, np.sqrt(use[use > 0])[:, None]
    out, score = dict(votes=len(X), matched=len(np.unique(i)), twins=len(np.unique(other[j]))), None
    out["money"] = 100 * (w * (towns[f"{y}_money"].to_numpy()[i] - pool[f"{y}_money"].to_numpy()[j])).sum()
    for tag, col in (("", y), ("before_", f"{y}_before")):
        slope = np.linalg.lstsq(np.column_stack([np.ones(at.sum()), P[at]]) * s, pool[col].to_numpy()[at] * s[:, 0], rcond=None)[0][1:]
        d = towns[col].to_numpy()[i] - pool[col].to_numpy()[j] - (X[i] - P[j]) @ slope
        est = (w * d).sum()
        u = w * (d - est)
        by_gov = np.bincount(me[i], u, len(names)) + np.bincount(other[j], u, len(names))
        a, b = np.minimum(me[i], other[j]), np.maximum(me[i], other[j])
        same = pd.Series(u).groupby(a * len(names) + b).sum()
        se = np.sqrt((by_gov ** 2).sum() - (same ** 2).sum())                          # any two pairs that share a government
        out.update({f"{tag}est": est, f"{tag}se": se, f"{tag}lo": est - 1.96 * se, f"{tag}hi": est + 1.96 * se})
        score = pd.Series(by_gov, index=names) if score is None else score
    return out, score


def difference(result, score, bench, times=1.0):
    """A method's answer less `times` the close-vote answer, and its standard error; the two share towns."""
    both = pd.concat([score, bench[1]], axis=1).fillna(0)
    var = result["se"] ** 2 + (times * bench[0]["se"]) ** 2 - 2 * times * (both[0] * both[1]).sum()
    return result["est"] - times * bench[0]["est"], np.sqrt(max(var, 0))


def compare(name, y, v, votes, new, money, govs, places):
    rows, near = [], v["margin"].abs() < NEAR
    basic, yes = ["lpop", "lval", f"{y}_trend"], v["margin"] >= 0
    listed = v["listed"]

    def add(where, what, result, score=None, bench=None, plain=True):
        if bench is not None:
            times = result["money"] / bench[0]["money"]
            if plain:
                result["gap"], result["gap_se"] = difference(result, score, bench)
            result["fair_answer"] = times * bench[0]["est"]
            result["fair_gap"], result["fair_gap_se"] = difference(result, score, bench, times)
        rows.append(dict(outcome=name, places=where, comparison=what, **result))

    for where, part in (("every place", listed | True), ("complete lists", listed)):
        add(where, "close votes, all with an outcome", close_votes(v[part], y)[0])
        add(where, "naive: yes against no", naive(v[part], y))
        for label, traits in (("basic", basic), ("rich", basic + RICH)):
            u = part & v[[y, f"{y}_before", *traits]].notna().all(axis=1)
            bench = close_votes(v[u], y)
            add(where, f"close votes, those that {label} matching can use", bench[0])
            for tag, some in (("", u), (", close votes only", u & near)):
                add(where, f"twins that said no, {label}{tag}", *twins(v[some & yes], v[some & ~yes], CELL, y, traits), bench)
    for rule, asked in (("on new money", votes[new]), ("on money", votes[money])):
        has = listed & v[[y, f"{y}_before", *basic]].notna().all(axis=1)
        pool = not_asked(v[has], asked, govs, places)
        pool[f"{y}_money"] = got_money(pool, v[yes], HORIZON[y])
        for label, traits in (("basic", basic), ("rich", basic + RICH)):
            u = listed & v[[y, f"{y}_before", *traits]].notna().all(axis=1)
            bench = close_votes(v[u], y)
            for who, some in (("yes-towns", yes), ("narrow yes-towns", yes & near), ("narrow no-towns", ~yes & near), ("all no-towns", ~yes)):
                add(where, f"twins with no question {rule}, {label}: {who}", *twins(v[u & some], pool, DAY, y, traits),
                    bench, plain="yes" in who)
    # Narrow no-towns that get new money after all: on a later day within three years (as the study counts), or from the same ballot on.
    s = v[listed]
    won = s[s["margin"] >= 0].groupby("gov_id")["date"].agg(list)
    no = s[(s["margin"] < 0) & (s["margin"] > -NEAR) & s[y].notna()]
    p = np.mean([any(0 < (x - d).days <= WINDOW for x in won.get(g, [])) for g, d in zip(no["gov_id"], no["date"])])
    add(where, "share of narrow no-towns that win another vote on a later day within three years", dict(est=100 * p, votes=len(no)))
    for days, label in ((0, "that win another question on the same ballot"), (WINDOW, "with any win from the same ballot to three years later")):
        add(where, f"share of narrow no-towns {label}", dict(est=100 * got_money(no, v[yes], days).mean(), votes=len(no)))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--wide", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--panels", default=ROOT / "data/interim/outcomes")
    ap.add_argument("--govs", default=ROOT / "data/interim/govs.parquet")
    a = ap.parse_args()
    warnings.filterwarnings("ignore")
    govs = pd.read_parquet(a.govs, columns=["gov_id", "state", "kind"]).drop_duplicates("gov_id").set_index("gov_id")
    places = Places(a.panels, govs)
    votes = places.add(pd.read_parquet(a.wide, columns=USES))
    money = votes["is_money"] & (votes["mechanism"] != "budget")
    new = money & (votes["new_or_renewal"] != "renewal")
    v = votes[votes["usable"] & new & ~votes["lowers"]].reset_index(drop=True)
    v["w"] = day_weights(v)
    first = np.array([LISTS.get(s, {}).get(k, 9999) for s, k in zip(v["state"], v["gov_type"])])
    v["listed"] = (v["year"] - 3 >= first) & (v["year"] <= 2024)
    for y, days in HORIZON.items():
        v[f"{y}_money"] = got_money(v, v[v["margin"] >= 0], days)
    t = pd.DataFrame([r for name, y in OUTCOMES.items() for r in compare(name, y, v, votes, new, money, govs, places)])
    t.to_csv(a.out, index=False)
    show, count = ["est", "se", "lo", "hi", "before_est", "before_se", "gap", "gap_se", "money", "fair_answer", "fair_gap", "fair_gap_se"], ["votes", "matched", "twins"]
    t[show], t[count] = t[show].round(3), t[count].astype("Int64")
    print("Percent.\n" + t[["outcome", "places", "comparison", *show, *count]].to_string(index=False, na_rep="", max_colwidth=75))


if __name__ == "__main__":
    main()
