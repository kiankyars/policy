"""The set of defensible versions, written down before any of them was run on the real votes (apart from those the study itself reports)."""
import numpy as np, pandas as pd
from load import load
from fast import arrays, Version

YEARS = range(1, 9)
COLUMNS = [*[f"hv_{k}" for k in YEARS], "hv_trend", "hv_-3", "near_3", "alone_3", "zc_m36", "zc_trend", "za_m36", "za_trend", "fh_y3", "fh_trend", "hv_own", "t_log_pop", "homes_total", "amount",
           "votes_cast", "log_price", "t_median_household_income", "t_share_bachelors", "t_share_owner_occupied", "t_share_65plus", "t_share_white_nonhispanic", "t_density", "t_vacancy_rate", "threshold"]


def prepare():
    s = load()
    for c in COLUMNS:
        s[c] = s[c].astype(float)
    s["turnout"] = s["votes_cast"] / np.exp(s["t_log_pop"])
    s["log_homes"] = np.log(s["homes_total"].where(s["homes_total"] > 0))
    s["hv_mean_1to4"], s["hv_mean_5to8"] = s[[f"hv_{k}" for k in (1, 2, 3, 4)]].mean(axis=1, skipna=False), s[[f"hv_{k}" for k in (5, 6, 7, 8)]].mean(axis=1, skipna=False)
    s["bond"] = s["mechanism"].isin(["bond", "debt_exclusion"])
    s["size"] = np.where(s["bond"] & s["amount_kind"].eq("principal"), 100 * s["amount"] / s["homes_total"], np.nan)
    # no new-money question in the three years before
    d, quiet = s["date"].to_numpy(), np.ones(len(s), bool)
    for idx in s.groupby("gov_id").indices.values():
        gap = d[idx][None, :] - d[idx][:, None]
        quiet[idx] = ~((gap < np.timedelta64(0, "D")) & (gap >= -np.timedelta64(1096, "D"))).any(axis=1)
    s["quiet"] = quiet
    s["november"] = np.where((s["date"].dt.month == 11) & (s["date"].dt.year % 2 == 0), "even November", np.where(s["date"].dt.month == 11, "odd November", "other day"))
    A = arrays(s, [*COLUMNS, "turnout", "log_homes", "hv_mean_1to4", "hv_mean_5to8", "size"])
    return s, A


def thirds(s, col, base):
    """Cut points at a third and two thirds, worked out on the close votes that enter the main estimate."""
    x = s.loc[base & (s["margin"].abs() < 9), col]
    lo, hi = x.quantile([1 / 3, 2 / 3])
    return {"low": s[col] <= lo, "middle": (s[col] > lo) & (s[col] <= hi), "high": s[col] > hi}, lo, hi


def samples(s):
    base = s["hv_3"].notna() & s["hv_trend"].notna()
    pop = np.exp(s["t_log_pop"])
    out = {}
    out["first vote day of a government on file"] = s["first_day"]
    out["no new-money vote in the three years before"] = pd.Series(s["quiet"])
    out["government asked one question that day"] = s["asked_that_day"].eq(1)
    out["no other question in the county that day"] = s["county_that_day"].eq(1)
    out["first vote day and one question"] = s["first_day"] & s["asked_that_day"].eq(1)
    out["under 5,000 people"], out["5,000 to 25,000 people"], out["over 25,000 people"] = pop < 5000, pop.between(5000, 25000), pop > 25000
    for name, col in (("turnout", "turnout"), ("votes cast", "votes_cast"), ("value of all homes", "homes_total")):
        t, lo, hi = thirds(s, col, base)
        for k in ("low", "middle", "high"):
            if not (name == "votes cast" and k == "middle"):
                out[f"{name}, {k} third"] = t[k]
    for a, b in ((1980, 1999), (2000, 2009), (2010, 2019), (2020, 2026)):
        out[f"votes of {a} to {b}"] = s["year"].between(a, b)
    for r in ("Northeast", "Midwest", "South", "West"):
        out[f"region {r}"] = s["region"].eq(r)
    for g in ("school_district", "municipality", "county", "township"):
        out[f"government {g}"] = s["gov_type"].eq(g)
    out["bonds"], out["taxes"] = s["bond"], ~s["bond"]
    for m in ("property_tax", "sales_tax", "levy_limit_override", "income_tax", "other_tax"):
        out[f"measure {m}"] = s["mechanism"].eq(m)
    t, lo, hi = thirds(s, "size", base & s["bond"])
    for k in ("low", "middle", "high"):
        out[f"bond size, {k} third"] = t[k]
    out["simple majority"], out["more than a majority needed"] = s["threshold"] < 50.5, s["threshold"] > 50.5
    out["known to be new"] = s["new_or_renewal"].eq("new")
    out["official results"] = s["passed_basis"].eq("official")
    out["index covers mostly the place itself"] = s["hv_own"] >= 0.8
    return {k: v.fillna(False).to_numpy(bool) for k, v in out.items()}


def versions(s, A):
    rows = []
    add = lambda family, name, **kw: rows.append(dict(family=family, name=name, **kw))
    T = ("hv_trend",)
    for h in (2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15):                                                         # 176: all votes, year 3
        for degree in (1, 2):
            for covs in (T, ()):
                for clip in (None, 1.0):
                    for cluster in ("gov", "county"):
                        add("all votes, year 3", "all", y="hv_3", h=h, degree=degree, covs=covs, clip=clip, cluster=cluster)
    shapes = ((5, 1), (9, 1), (9, 2))
    for k in YEARS:                                                                                         # 42: other years
        if k != 3:
            for h, degree in shapes:
                for covs in (T, ()):
                    add("other years", f"year {k}", y=f"hv_{k}", h=h, degree=degree, covs=covs)
    for h, degree in shapes:                                                                                 # other data
        for y, t, name in (("zc_m36", "zc_trend", "Zillow city"), ("za_m36", "za_trend", "Zillow ZIP"), ("fh_y3", "fh_trend", "FHFA tracts")):
            for covs in ((t,), ()):
                add("other home-value data", name, y=y, h=h, degree=degree, covs=covs)
    for name, mask in samples(s).items():
        for h, degree in shapes:
            add("part of the votes", name, y="hv_3", h=h, degree=degree, covs=T, mask=mask)
    for h, degree in shapes:                                                                                 # other ways to count and adjust
        add("other estimators", "neighbors held constant", y="hv_3", h=h, degree=degree, covs=("hv_trend", "near_3", "alone_3"))
        add("other estimators", "every question counts one", y="hv_3", h=h, degree=degree, covs=T, weights="one")
        add("other estimators", "flat weights in the window", y="hv_3", h=h, degree=degree, covs=T, kernel="uni")
        add("other estimators", "without votes within 0.25 points", y="hv_3", h=h, degree=degree, covs=T, doughnut=0.25)
        add("other estimators", "outer 5 percent pulled in", y="hv_3", h=h, degree=degree, covs=T, clip=5.0)
    add("other estimators", "the study's own: line within 9.0, curve within 15.7, robust", y="hv_3", h=8.986102277284957, b=15.680156459746161, covs=T)
    add("other estimators", "the study's own, by county", y="hv_3", h=8.986102277284957, b=15.680156459746161, covs=T, cluster="county")
    return rows


def build(rows, A):
    out = []
    for r in rows:
        kw = {k: r[k] for k in r if k not in ("family", "name")}
        y, covs = kw.pop("y"), kw.pop("covs")
        out.append(Version(A, y, covs, **kw))
    return out


if __name__ == "__main__":
    s, A = prepare()
    rows = versions(s, A)
    print(len(rows), pd.Series([r["family"] for r in rows]).value_counts().to_string())
    for k, m in samples(s).items():
        x = m & s["hv_3"].notna().to_numpy() & s["hv_trend"].notna().to_numpy()
        print(f"{k:45s} {(x & (s['margin'].abs() < 9).to_numpy()).sum():6d} {(x & (s['margin'].abs() < 5).to_numpy()).sum():6d}")
