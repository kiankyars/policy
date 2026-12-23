"""Everything the analysis plan promises, in one place.

    python -m closecalls.analysis            scrambled margins: for testing the pipeline and the power calculation
    python -m closecalls.analysis --unblind  the real thing

Results go to data/results/blind or data/results/real.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .geo import ROOT
from .outcomes_wide import BUDGET_YEARS, MONTHS, YEARS, build
from .rd import fdr, government_day_weights, rd, scramble
from .screen import density_p, one_per_day

RESULTS = ROOT / "data" / "results"
PURPOSES = ["schools", "roads", "public_safety", "parks_culture", "water_sewer", "general", "health"]
WORKERS = 3
POWER = 2.8                       # an effect this many standard errors wide is found 80% of the time


def sample_new_money(v, incomplete=False):
    """New or increased taxes and bonds from lists that record defeats; `incomplete` adds the lists set aside for losing some."""
    ok = v["usable"] | v["set_aside"] if incomplete else v["usable"]
    return v[ok & v["is_money"] & (v["mechanism"] != "budget") & (v["new_or_renewal"] != "renewal")]


def ready(df, y, covs=(), window=30.0):
    """The rows one estimate uses, with the questions of one government on one day sharing a total weight of one."""
    d = df[list(dict.fromkeys([y, "margin", "gov_id", "date", *covs]))].replace([np.inf, -np.inf], np.nan).dropna()
    d = d[d["margin"].abs() <= window]
    return d.assign(w=government_day_weights(d))


def _job(a):
    df, tag, kw = a
    return {**tag, **rd(df, **kw)}


def run_jobs(jobs, workers=WORKERS):
    slim = []
    for df, tag, kw in jobs:
        if any(c not in df for c in [kw["y"], *(kw.get("covs") or [])]):
            continue
        slim.append((ready(df, kw["y"], kw.get("covs") or []), tag, kw))
    if not slim:
        return pd.DataFrame()
    with ProcessPoolExecutor(workers) as ex:
        t = pd.DataFrame(list(ex.map(_job, slim, chunksize=2)))
    t["smallest_detectable"] = POWER * t["se"]
    return t


ADJ = ["hv_trend"]


def primary_table(v):
    s = sample_new_money(v)
    zero = "should be zero"
    jobs = [
        (s, dict(what="PRIMARY: home values, 3 years", spec="adjusted for prior trend"), dict(y="hv_3", covs=ADJ)),
        (s, dict(what="PRIMARY: home values, 3 years", spec="unadjusted"), dict(y="hv_3")),
        (s, dict(what="Home values, 3 years before", spec=zero), dict(y="hv_-3")),
        (s, dict(what="Home values, 2 years before", spec=zero), dict(y="hv_-2")),
        (s, dict(what="Home values, 1 year", spec="adjusted for prior trend"), dict(y="hv_1", covs=ADJ)),
        (s, dict(what="Home values, 5 years", spec="adjusted for prior trend"), dict(y="hv_5", covs=ADJ)),
        (s, dict(what="Home values, 8 years", spec="adjusted for prior trend"), dict(y="hv_8", covs=ADJ)),
        (s, dict(what="Housing permits per 1,000 people, years 1-3", spec="change from years -3 to -1"), dict(y="permits_1to3")),
        (s, dict(what="Housing permits per 1,000 people, years 4-6", spec="change from years -3 to -1"), dict(y="permits_4to6")),
        (s, dict(what="Housing permits, years 4-6 before", spec=zero), dict(y="permits_before")),
        (s, dict(what="Population, 5 years", spec="adjusted for prior trend"), dict(y="pop_y5", covs=["pop_trend"])),
        (s, dict(what="Population, 3 years before", spec=zero), dict(y="pop_y-3")),
    ]
    return run_jobs(jobs)


def measures_of_value(v):
    """The primary estimate on each home-value index, and where the index describes the government's own homes."""
    s = sample_new_money(v)
    own = s[s["hv_own"] >= 0.8]
    seam = s[~s["date"].between("2009-02-01", "2012-08-31")]
    jobs = [
        (s, dict(index="As planned (Zillow city, else FHFA)"), dict(y="hv_3", covs=ADJ)),
        (s, dict(index="Zillow city only"), dict(y="zc_m36", covs=["zc_trend"])),
        (s, dict(index="FHFA tracts only"), dict(y="fh_y3", covs=["fh_trend"])),
        (s, dict(index="Zillow by ZIP"), dict(y="za_m36", covs=["za_trend"])),
        (own, dict(index="As planned, where 80%+ of the homes measured are the government's own"), dict(y="hv_3", covs=ADJ)),
        (s[s["hv_own"] < 0.8], dict(index="As planned, where the index covers a wider area"), dict(y="hv_3", covs=ADJ)),
        (seam, dict(index="As planned, without votes whose window crosses Zillow's spring 2012 seam"), dict(y="hv_3", covs=ADJ)),
        (s[s["new_or_renewal"] == "new"], dict(index="As planned, measures known to be new"), dict(y="hv_3", covs=ADJ)),
        (s[s["passed_basis"] == "official"], dict(index="As planned, official results only"), dict(y="hv_3", covs=ADJ)),
        (sample_new_money(v, incomplete=True), dict(index="As planned, adding the lists set aside for missing defeats (Massachusetts town elections)"),
         dict(y="hv_3", covs=ADJ)),
    ]
    return run_jobs(jobs)


def event_study(v):
    s = sample_new_money(v)
    jobs = [(s, dict(series="Home values", at=k), dict(y=f"hv_{k}")) for k in (-5, -4, -3, -2, 1, 2, 3, 4, 5, 6, 7, 8)]
    jobs += [(s, dict(series="Zillow city", at=m / 12), dict(y=f"zc_m{m}")) for m in MONTHS]
    jobs += [(s, dict(series="Zillow by ZIP", at=m / 12), dict(y=f"za_m{m}")) for m in MONTHS]
    jobs += [(s, dict(series="FHFA tract", at=k), dict(y=f"fh_y{k}")) for k in YEARS]
    jobs += [(s, dict(series="Population", at=k), dict(y=f"pop_y{k}")) for k in YEARS]
    return run_jobs(jobs)


MONEY_NAMES = dict(tax="Local tax revenue", spend="Total spending", current="Running costs", capital="Building and equipment",
                   borrowed="New borrowing", debt="Debt outstanding", state_aid="State aid")


def first_stage(v):
    """Did a narrow yes change the budget? Percent of the budget before the vote, average of years 1 to 3."""
    s = sample_new_money(v)
    bond = s["mechanism"].isin(["bond", "debt_exclusion"])
    jobs = []
    for who, tag in [("All with yearly or five-yearly accounts", "any"), ("School districts", "sch"), ("Cities, towns and counties", "town")]:
        for kind, g in [("all", s), ("bonds", s[bond]), ("taxes", s[~bond])]:
            for k, name in MONEY_NAMES.items():
                jobs.append((g, dict(who=who, measure=kind, outcome=name), dict(y=f"{tag}_{k}_after")))
    jobs += [(s, dict(who="School districts", measure="all", outcome="Pupils, 3 years (log)"), dict(y="pupils_y3")),
             (s, dict(who="School districts", measure="all", outcome="Pupils, 3 years before (log)"), dict(y="pupils_y-3")),
             (s, dict(who="School districts", measure="all", outcome="Pupils per teacher"), dict(y="pupils_per_teacher_after"))]
    table = run_jobs(jobs)
    jobs = []
    for tag, who in (("sch", "School districts"), ("ma", "Massachusetts towns")):
        for kind, g in [("bonds", s[bond]), ("taxes", s[~bond])]:
            for k, name in MONEY_NAMES.items():
                jobs += [(g, dict(who=who, measure=kind, outcome=name, at=j), dict(y=f"{tag}_{k}_y{j}")) for j in BUDGET_YEARS]
    return table, run_jobs(jobs)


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
        for name, y, covs, pre in [("Home values, 3 years", "hv_3", ADJ, "hv_-3"),
                                   ("New homes permitted per 1,000 people, years 1-3", "permits_1to3", [], "permits_before"),
                                   ("Population, 5 years", "pop_y5", ["pop_trend"], "pop_y-3")]:
            jobs.append((g, dict(purpose=p, outcome=name, role="effect", close_votes=close), dict(y=y, covs=covs)))
            jobs.append((g, dict(purpose=p, outcome=name, role="before", close_votes=close), dict(y=pre)))
    t = run_jobs(jobs)
    eff = t["role"].eq("effect")
    t.loc[eff, "q"] = fdr(t.loc[eff, "p"])
    return t, small


BALANCE = {"log_pop": "log population", "log_price": "log home value", "hv_trend": "home-value trend, 3 years before",
           "pop_trend": "population trend, 3 years before", "permits_level": "homes permitted per 1,000 people",
           "t_median_household_income": "log household income", "t_share_bachelors": "share with a college degree",
           "t_share_owner_occupied": "share of homes owner-occupied", "t_share_65plus": "share aged 65 and over",
           "t_share_white_nonhispanic": "share white, not Hispanic", "t_density": "log people per square mile",
           "t_vacancy_rate": "share of homes vacant"}


def balance(v):
    s = sample_new_money(v)
    s = s.assign(log_votes=np.log(s["votes_cast"].astype(float)))
    names = {**BALANCE, "log_votes": "log votes cast"}
    t = run_jobs([(s, dict(trait=lab, sd=float(s[c].std())), dict(y=c)) for c, lab in names.items() if c in s])
    t["est_in_sd"], t["se_in_sd"] = t["est"] / t["sd"], t["se"] / t["sd"]
    return t


def checks(v, y="hv_3", cov=("hv_trend",)):
    s, cov = sample_new_money(v), list(cov)
    base = rd(ready(s, y, cov), y, covs=cov)
    kw = dict(y=y, covs=cov)
    jobs = [(s, dict(check="bandwidth", detail=f"{m:g} x chosen"), {**kw, "h": base["h"] * m}) for m in (0.5, 0.75, 1, 1.5, 2)
            if np.isfinite(base["h"])]
    jobs.append((s[s["margin"].abs() >= 0.25], dict(check="doughnut", detail="drop votes within 0.25 points"), kw))
    for c in (-8, -5, -3, 3, 5, 8):
        side = s[s["margin"] >= 0] if c > 0 else s[s["margin"] < 0]      # only votes with the same true result
        jobs.append((side.assign(margin=side["margin"] - c), dict(check="fake threshold", detail=f"{c:+d} points"), kw))
    for st in s.loc[s[y].notna() & (s["margin"].abs() < 5), "state"].value_counts().head(12).index:
        jobs.append((s[s["state"] != st], dict(check="leave one state out", detail=st), kw))
        jobs.append((s[s["state"] == st], dict(check="one state alone", detail=st), kw))
    for g in ("municipality", "school_district", "county", "township"):
        jobs.append((s[s["gov_type"] == g], dict(check="kind of government", detail=g), kw))
    bond = s["mechanism"].isin(["bond", "debt_exclusion"])
    jobs += [(s[bond], dict(check="kind of measure", detail="bonds"), kw), (s[~bond], dict(check="kind of measure", detail="taxes"), kw)]
    for lo, hi in ((1980, 2002), (2003, 2009), (2010, 2016), (2017, 2023)):
        jobs.append((s[s["year"].between(lo, hi)], dict(check="period", detail=f"{lo}-{hi}"), kw))
    near = s.assign(has=s[y].notna().astype(float))
    jobs.append((near, dict(check="linking", detail="chance of having home-value data"), dict(y="has")))
    t = run_jobs(jobs)
    d = one_per_day(s)
    dens = pd.DataFrame([dict(check="density", detail="all new taxes and bonds, one question per ballot", p=density_p(d["margin"]), n=len(d),
                              eff_left=int(((d.margin < 0) & (d.margin > -1)).sum()), eff_right=int(((d.margin > 0) & (d.margin < 1)).sum()))])
    return pd.concat([t, dens], ignore_index=True)


def second_tries(v):
    """After a narrow no, how often does the same government ask again for the same purpose, and win?"""
    s = v[v["usable"] & v["is_money"] & (v["mechanism"] != "budget")].sort_values(["gov_id", "purpose", "date"], ignore_index=True)
    dt, ok = s["date"].to_numpy(), s["passed"].to_numpy()
    again, won = np.zeros(len(s), bool), np.zeros(len(s), bool)
    limit = np.timedelta64(1096, "D")
    for idx in s.groupby(["gov_id", "purpose"], sort=False).indices.values():
        for a in idx:
            later = idx[(dt[idx] > dt[a]) & (dt[idx] <= dt[a] + limit)]
            again[a], won[a] = len(later) > 0, ok[later].any()
    s = s.assign(asked_again=again.astype(float), won_later=won.astype(float), won_within_3y=(ok | won).astype(float))
    s = s[(s["date"] <= s["date"].max() - limit) & (s["new_or_renewal"] != "renewal")]
    names = ["asked_again", "won_later", "won_within_3y"]
    near = s[s["margin"].abs() < 2]
    tab = near.groupby("passed")[names].mean().assign(n=near.groupby("passed").size())
    return tab.reset_index(), run_jobs([(s, dict(outcome=c), dict(y=c)) for c in names]), s


def per_lasting_yes(s, jump):
    """The primary effect per measure that would not have passed within three years anyway: the jump in value over the jump in ever passing."""
    r = run_jobs([(s, dict(what="Home values, 3 years, effect of winning this vote"), dict(y="hv_3", covs=ADJ))]).iloc[0].to_dict()
    j = jump.set_index("outcome").loc["won_within_3y"]
    return pd.DataFrame([r, dict(what="The same, per place that would otherwise still have said no after three years", est=r["est"] / j["est"],
                                 se=r["se"] / j["est"], lo=r["lo"] / j["est"], hi=r["hi"] / j["est"], p=r["p"], n=r["n"])])


def bins(s, y, width=1.0, lim=15):
    """Averages by margin, for pictures."""
    d = ready(s, y, window=lim)
    b = np.floor(d["margin"] / width) * width + width / 2
    g = d.assign(b=b, wy=d["w"] * d[y], wyy=d["w"] * d[y] ** 2).groupby("b")
    w = g["w"].sum()
    m = g["wy"].sum() / w
    sd = np.sqrt((g["wyy"].sum() / w - m ** 2).clip(lower=0))
    return pd.DataFrame({"margin": w.index, "mean": m.to_numpy(), "se": (sd / np.sqrt(w)).to_numpy(), "n": g.size().to_numpy()})


def facts(v) -> dict:
    s = sample_new_money(v)
    near = lambda d, k: int((d["margin"].abs() < k).sum())
    return dict(measures=len(v), usable=int(v["usable"].sum()), set_aside=int(v["set_aside"].sum()), new_money=len(s), within_1=near(s, 1), within_2=near(s, 2), within_5=near(s, 5),
                governments=int(s["gov_id"].nunique()), states=int(s["state"].nunique()), first=str(s["date"].min().date()),
                last=str(s["date"].max().date()), with_home_values=int(s["hv_3"].notna().sum()),
                with_home_values_within_5=near(s[s["hv_3"].notna()], 5), with_permits_within_5=near(s[s["permits_1to3"].notna()], 5),
                with_population_within_5=near(s[s["pop_y5"].notna()], 5), with_budgets_within_5=near(s[s["any_spend_after"].notna()], 5))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--unblind", action="store_true")
    ap.add_argument("--seed", type=int, default=20261222, help="which scrambling to use when blind")
    a = ap.parse_args(argv)
    t0 = time.time()
    say = lambda m: print(f"[{time.time() - t0:5.0f}s] {m}", flush=True)
    cache = ROOT / "data" / "interim" / "wide.parquet"
    v, log = build()
    folder = RESULTS / ("real" if a.unblind else "blind")
    folder.mkdir(parents=True, exist_ok=True)
    log.to_csv(RESULTS / "fairness_screen.csv", index=False)
    if not a.unblind:
        v = scramble(v, seed=a.seed)
        v["passed"] = v["margin"] >= 0
        cache = cache.with_name("wide_scrambled.parquet")
    v.to_parquet(cache, index=False)
    f = facts(v)
    (folder / "facts.json").write_text(json.dumps(f, indent=1))
    say(json.dumps(f))

    def out(name, t):
        t.to_csv(folder / f"{name}.csv", index=False)
        say(f"{name}: {len(t)} rows")
    out("primary", primary_table(v))
    out("measures_of_value", measures_of_value(v))
    t, by_year = first_stage(v)
    out("first_stage", t)
    out("first_stage_by_year", by_year)
    out("event_study", event_study(v))
    t, small = atlas(v)
    out("atlas", t)
    say(f"purposes with too few close votes: {small}")
    out("balance", balance(v))
    out("checks", checks(v))
    tab, jump, asked = second_tries(v)
    out("second_tries", tab)
    out("second_tries_jump", jump)
    out("per_lasting_yes", per_lasting_yes(asked, jump))
    s = sample_new_money(v)
    out("bins", pd.concat([bins(s, y).assign(outcome=y) for y in ("hv_3", "hv_-3", "permits_1to3", "pop_y5", "any_spend_after", "sch_spend_after")
                           if y in s], ignore_index=True))


if __name__ == "__main__":
    sys.exit(main())
