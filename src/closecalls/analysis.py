"""Everything the analysis plan promises, in one place.

    python -m closecalls.analysis            scrambled margins: for testing the pipeline and the power calculation
    python -m closecalls.analysis --unblind  the real thing

Results go to data/results/blind or data/results/real.
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .geo import ROOT
from .panel import OUT, Series, prepare_votes, winsor
from .rd import fdr, rd, scramble
from .screen import density_p, one_per_day

RESULTS = ROOT / "data" / "results"
MONTHS = [-60, -48, -36, -24, -12, 0, 12, 24, 36, 48, 60, 72, 84, 96]
YEARS = [-5, -4, -3, -2, 0, 1, 2, 3, 4, 5, 6, 7, 8]
PURPOSES = ["schools", "roads", "public_safety", "parks_culture", "water_sewer", "general", "health"]
BASE_M, BASE_Y = -3, -1


def _read(name):
    f = OUT / f"{name}.parquet"
    return pd.read_parquet(f) if f.exists() else None


def build() -> tuple[pd.DataFrame, pd.DataFrame]:
    """One row per measure with every outcome attached. Knows nothing about which side won."""
    v, log = prepare_votes()
    v = v[v["gov_type"] != "special_district"].copy()
    gid, date = v["gov_id"], v["date"]
    cols = {}

    def monthly(name, value, tag, log_=True):
        d = _read(name)
        if d is None:
            return
        s = Series(d, value, "month", monthly=True, log=log_)
        for m in MONTHS:
            cols[f"{tag}_m{m}"] = s.change(gid, date, BASE_M, m)
        cols[f"{tag}_trend"] = s.change(gid, date, -39, BASE_M)
        base = s.at(s.govs.get_indexer(gid), s.col(date) + BASE_M)
        cols[f"{tag}_level"] = base

    monthly("zhvi_city", "zhvi", "zc")
    monthly("zhvi_area", "log_index", "za", log_=False)

    d = _read("hpi_area")
    if d is not None:
        s = Series(d, "log_index", "year", monthly=False, log=False)
        for k in YEARS:
            cols[f"fh_y{k}"] = s.change(gid, date, BASE_Y, k)
        cols["fh_trend"] = s.change(gid, date, -4, BASE_Y)

    d = _read("population")
    pop = None
    if d is not None:
        d = d.sort_values("source").drop_duplicates(["gov_id", "year"])
        s = Series(d, "population", "year", monthly=False, log=True)
        for k in YEARS:
            cols[f"pop_y{k}"] = s.change(gid, date, BASE_Y, k)
        cols["pop_trend"] = s.change(gid, date, -4, BASE_Y)
        pop = np.exp(s.at(s.govs.get_indexer(gid), s.col(date) + BASE_Y))
        cols["log_pop"] = np.log(pop)

    d = _read("permits")
    if d is not None and pop is not None:
        p = d.merge(_read("population").sort_values("source").drop_duplicates(["gov_id", "year"])[["gov_id", "year", "population"]],
                    on=["gov_id", "year"], how="inner")
        p = p[p["population"] >= 100]
        p["rate"] = 1000 * p["units_total"] / p["population"]
        s = Series(p, "rate", "year", monthly=False, log=False)
        cols["permits_1to3"] = winsor(s.window_change(gid, date, (-3, -1), (1, 3)))
        cols["permits_4to6"] = winsor(s.window_change(gid, date, (-3, -1), (4, 6)))
        cols["permits_before"] = winsor(s.window_change(gid, date, (-3, -1), (-6, -4)))
        cols["permits_level"] = winsor(s.window_mean(gid, date, -3, -1))

    v = pd.concat([v, pd.DataFrame(cols, index=v.index)], axis=1)

    # Home values as the plan defines them: Zillow by city for cities and towns, FHFA tract index where that is missing.
    if {"zc_m36", "fh_y3"} <= set(v):
        has = v["zc_m36"].notna() & v["zc_trend"].notna()
        for m, k in [(-36, -3), (-24, -2), (12, 1), (24, 2), (36, 3), (48, 4), (60, 5)]:
            v[f"hv_{k}"] = np.where(has, v[f"zc_m{m}"], v[f"fh_y{k}"])
        v["hv_trend"] = np.where(has, v["zc_trend"], v["fh_trend"])
        v["hv_source"] = np.where(has, "zillow city", np.where(v["fh_y3"].notna(), "fhfa tract", None))
    return v, log


def sample_new_money(v):
    return v[v["usable"] & v["is_money"] & (v["mechanism"] != "budget") & (v["new_or_renewal"] != "renewal")]


def _job(a):
    df, tag, kw = a
    return {**tag, **rd(df, **kw)}


def run_jobs(jobs, workers=3):
    slim = []
    for df, tag, kw in jobs:
        cols = {kw["y"], kw.get("x", "margin"), *(kw.get("covs") or []), kw.get("cluster", "gov_id"), kw.get("weights", "w")}
        slim.append((df[[c for c in cols if c]].dropna(), tag, kw))
    with ProcessPoolExecutor(workers) as ex:
        return pd.DataFrame(list(ex.map(_job, slim, chunksize=4)))


def primary_table(v):
    s = sample_new_money(v)
    jobs = [
        (s, dict(what="PRIMARY: home values, 3 years", spec="adjusted for prior trend"), dict(y="hv_3", covs=["hv_trend"])),
        (s, dict(what="PRIMARY: home values, 3 years", spec="unadjusted"), dict(y="hv_3")),
        (s, dict(what="Before the vote: 3 years earlier", spec="should be zero"), dict(y="hv_-3")),
        (s, dict(what="Before the vote: 2 years earlier", spec="should be zero"), dict(y="hv_-2")),
        (s, dict(what="Home values, 5 years", spec="adjusted for prior trend"), dict(y="hv_5", covs=["hv_trend"])),
        (s, dict(what="Home values, 1 year", spec="adjusted for prior trend"), dict(y="hv_1", covs=["hv_trend"])),
        (s, dict(what="Zillow city only", spec="adjusted"), dict(y="zc_m36", covs=["zc_trend"])),
        (s, dict(what="Zillow by ZIP, all kinds", spec="adjusted"), dict(y="za_m36", covs=["za_trend"])),
        (s, dict(what="FHFA tract, all kinds and years", spec="adjusted"), dict(y="fh_y3", covs=["fh_trend"])),
        (s, dict(what="Housing permits per 1,000 people, years 1-3", spec="change"), dict(y="permits_1to3")),
        (s, dict(what="Permits before the vote", spec="should be zero"), dict(y="permits_before")),
        (s, dict(what="Population, 5 years", spec="adjusted for prior trend"), dict(y="pop_y5", covs=["pop_trend"])),
        (s, dict(what="Population before the vote", spec="should be zero"), dict(y="pop_y-3")),
    ]
    return run_jobs([j for j in jobs if j[2]["y"] in v])


def event_study(v):
    s = sample_new_money(v)
    jobs = [(s, dict(series="Zillow city", at=m / 12), dict(y=f"zc_m{m}")) for m in MONTHS]
    jobs += [(s, dict(series="Zillow by ZIP", at=m / 12), dict(y=f"za_m{m}")) for m in MONTHS]
    jobs += [(s, dict(series="FHFA tract", at=k), dict(y=f"fh_y{k}")) for k in YEARS]
    jobs += [(s, dict(series="Population", at=k), dict(y=f"pop_y{k}")) for k in YEARS]
    return run_jobs([j for j in jobs if j[2]["y"] in v])


def atlas(v):
    """The secondary family: each purpose with enough close votes, on the three planned outcomes."""
    s = sample_new_money(v)
    jobs, small = [], []
    for p in PURPOSES:
        g = s[s["purpose"] == p]
        close = int((g["margin"].abs() < 5).sum())
        if close < 200:
            small.append((p, close))
            continue
        for name, y, covs, pre in [("Home values, 3 years", "hv_3", ["hv_trend"], "hv_-3"),
                                   ("New housing per 1,000 people, years 1-3", "permits_1to3", [], "permits_before"),
                                   ("Population, 5 years", "pop_y5", ["pop_trend"], "pop_y-3")]:
            if y in v:
                jobs.append((g, dict(purpose=p, outcome=name, role="effect", close_votes=close), dict(y=y, covs=covs)))
                jobs.append((g, dict(purpose=p, outcome=name, role="before", close_votes=close), dict(y=pre)))
    t = run_jobs(jobs)
    eff = t["role"].eq("effect")
    t.loc[eff, "q"] = fdr(t.loc[eff, "p"])
    return t, small


def checks(v):
    s = sample_new_money(v)
    y, cov = "hv_3", ["hv_trend"]
    base = rd(s, y, covs=cov)
    jobs = [(s, dict(check="bandwidth", detail=f"{m:g} x chosen"), dict(y=y, covs=cov, h=base["h"] * m)) for m in (0.5, 0.75, 1, 1.5, 2)
            if np.isfinite(base["h"])]
    jobs.append((s[s["margin"].abs() >= 0.25], dict(check="doughnut", detail="drop within 0.25 points"), dict(y=y, covs=cov)))
    for c in (-8, -5, -3, 3, 5, 8):
        side = s[s["margin"] >= 0] if c > 0 else s[s["margin"] < 0]      # only votes with the same true result
        jobs.append((side.assign(margin=side["margin"] - c), dict(check="fake threshold", detail=f"{c:+d} points"), dict(y=y, covs=cov)))
    for st in s.loc[s[y].notna(), "state"].value_counts().head(12).index:
        jobs.append((s[s["state"] != st], dict(check="leave one state out", detail=st), dict(y=y, covs=cov)))
    for g in ("municipality", "school_district", "county", "township"):
        jobs.append((s[s["gov_type"] == g], dict(check="kind of government", detail=g), dict(y=y, covs=cov)))
    for lo, hi in ((1982, 2002), (2003, 2009), (2010, 2016), (2017, 2023)):
        jobs.append((s[s["year"].between(lo, hi)], dict(check="period", detail=f"{lo}-{hi}"), dict(y=y, covs=cov)))
    near = s.assign(has=s[y].notna().astype(float))
    jobs.append((near, dict(check="linking", detail="chance of having home-value data"), dict(y="has")))
    for c, lab in [("log_pop", "log population"), ("zc_level", "log home value"), ("hv_trend", "prior home-value trend"),
                   ("permits_level", "prior permits"), ("pop_trend", "prior population trend"), ("votes_cast", "votes cast (log)")]:
        if c in s:
            jobs.append((s.assign(_c=np.log(s[c]) if c == "votes_cast" else s[c]), dict(check="same towns on both sides", detail=lab), dict(y="_c")))
    t = run_jobs(jobs)
    d = one_per_day(s)
    dens = pd.DataFrame([dict(check="density", detail="all new money, one question per ballot", p=density_p(d["margin"]), n=len(d),
                              eff_left=int(((d.margin < 0) & (d.margin > -1)).sum()), eff_right=int(((d.margin > 0) & (d.margin < 1)).sum()))])
    return pd.concat([t, dens], ignore_index=True)


def second_tries(v):
    """After a narrow no, how often does the same government ask again for the same purpose, and win?"""
    s = v[v["usable"] & v["is_money"] & (v["mechanism"] != "budget")].sort_values("date")
    rows = []
    for key, g in s.groupby(["gov_id", "purpose"], sort=False):
        dt, ok = g["date"].to_numpy(), g["passed"].to_numpy()
        for i in range(len(g)):
            later = (dt > dt[i]) & (dt <= dt[i] + np.timedelta64(1096, "D"))
            rows.append((g["vote_id"].iloc[i], bool(later.any()), bool(ok[later].any()), bool(ok[i] or ok[later].any())))
    r = pd.DataFrame(rows, columns=["vote_id", "asked_again", "won_later", "won_within_3y"])
    s = s.merge(r, on="vote_id")
    s = s[s["date"] <= s["date"].max() - pd.Timedelta(days=1096)]
    near = s[s["margin"].abs() < 2]
    tab = near.groupby("passed")[["asked_again", "won_later", "won_within_3y"]].mean().assign(n=near.groupby("passed").size())
    for c in ("asked_again", "won_later", "won_within_3y"):
        s[c] = s[c].astype(float)
    jump = run_jobs([(s, dict(outcome=c), dict(y=c)) for c in ("asked_again", "won_later", "won_within_3y")])
    return tab.reset_index(), jump


def bins(v, y, width=1.0, lim=15):
    """Averages by margin, for pictures."""
    s = sample_new_money(v)
    d = s[["margin", "w", y]].dropna()
    d = d[d["margin"].abs() < lim]
    b = np.floor(d["margin"] / width) * width + width / 2
    g = d.assign(b=b, wy=d["w"] * d[y]).groupby("b")
    return pd.DataFrame({"margin": g.size().index, "mean": (g["wy"].sum() / g["w"].sum()).to_numpy(), "n": g.size().to_numpy()})


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--unblind", action="store_true")
    a = ap.parse_args(argv)
    v, log = build()
    folder = RESULTS / ("real" if a.unblind else "blind")
    folder.mkdir(parents=True, exist_ok=True)
    if not a.unblind:
        v = scramble(v)
        v["passed"] = v["margin"] >= 0
    v.to_parquet(ROOT / "data" / "interim" / f"analysis_{'real' if a.unblind else 'blind'}.parquet", index=False)
    log.to_csv(RESULTS / "fairness_screen.csv", index=False)
    s = sample_new_money(v)
    facts = dict(measures=len(v), usable=int(v["usable"].sum()), new_money=len(s), within_2=int((s.margin.abs() < 2).sum()),
                 within_5=int((s.margin.abs() < 5).sum()), governments=int(s.gov_id.nunique()), states=int(s.state.nunique()),
                 with_home_values=int(s["hv_3"].notna().sum()) if "hv_3" in s else 0)
    (folder / "facts.json").write_text(json.dumps(facts, indent=1))
    print(json.dumps(facts))
    primary_table(v).to_csv(folder / "primary.csv", index=False)
    event_study(v).to_csv(folder / "event_study.csv", index=False)
    t, small = atlas(v)
    t.to_csv(folder / "atlas.csv", index=False)
    print("purposes with too few close votes:", small)
    checks(v).to_csv(folder / "checks.csv", index=False)
    tab, jump = second_tries(v)
    tab.to_csv(folder / "second_tries.csv", index=False)
    jump.to_csv(folder / "second_tries_jump.csv", index=False)
    if "hv_3" in v:
        bins(v, "hv_3").to_csv(folder / "bins_hv3.csv", index=False)


if __name__ == "__main__":
    sys.exit(main())
