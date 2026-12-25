"""Everything the analysis plan promises, in one place.

    python -m closecalls.analysis            scrambled margins: for testing the pipeline and the power calculation
    python -m closecalls.analysis --design   step one of the unblinding: real margins against facts from before the vote only
    python -m closecalls.analysis --unblind  step two: the real thing

Results go to data/results/blind, data/results/design or data/results/real.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.stats import norm

from .geo import ROOT
from .outcomes_wide import BUDGET_YEARS, MONTHS, YEARS, build
from .panel import county_of
from .rd import fdr, government_day_weights, influence, joint, per_unit, rd, scramble
from .screen import density_jump, density_p, one_per_day

RESULTS = ROOT / "data" / "results"
PURPOSES = ["schools", "roads", "public_safety", "parks_culture", "water_sewer", "general", "health"]
WORKERS = 3
POWER = 2.8                       # an effect this many standard errors wide is found 80% of the time


def sample_new_money(v, incomplete=False):
    """New or increased taxes and bonds from lists that record defeats; `incomplete` adds the lists set aside for losing some."""
    ok = v["usable"] | v["set_aside"] if incomplete else v["usable"]
    return v[ok & v["is_money"] & (v["mechanism"] != "budget") & (v["new_or_renewal"] != "renewal") & ~v["lowers"]]


def ready(df, y, covs=(), window=30.0):
    """The rows one estimate uses, with the questions of one government on one day sharing a total weight of one."""
    d = df[list(dict.fromkeys([y, "margin", "gov_id", "date", *covs]))].replace([np.inf, -np.inf], np.nan).dropna()
    d = d[d["margin"].abs() <= window]
    return d.assign(w=government_day_weights(d))


def _job(a):
    df, tag, kw = a
    return {**tag, **(per_unit if "size" in kw else rd)(df, **kw)}


def run_jobs(jobs, workers=WORKERS):
    slim = []
    for df, tag, kw in jobs:
        extra = [*(kw.get("covs") or []), *[kw[c] for c in ("dose", "size") if kw.get(c)]]
        if any(c not in df for c in [kw["y"], *extra]):
            continue
        d = ready(df, kw["y"], extra)
        slim.append((d.assign(county=county_of(d["gov_id"])) if kw.get("cluster") == "county" else d, tag, kw))
    if not slim:
        return pd.DataFrame()
    with ProcessPoolExecutor(workers) as ex:
        t = pd.DataFrame(list(ex.map(_job, slim, chunksize=2)))
    t["smallest_detectable"] = POWER * t["se"]
    return t


ADJ = ["hv_trend"]
near = lambda k: ["hv_trend", f"near_{k}", f"alone_{k}"]          # also hold constant what the county's other places of that kind did


def primary_table(v):
    s = sample_new_money(v)
    zero = "should be zero"
    jobs = [
        (s, dict(what="PRIMARY: home values, 3 years", spec="adjusted for prior trend"), dict(y="hv_3", covs=ADJ)),
        (s, dict(what="PRIMARY: home values, 3 years", spec="unadjusted"), dict(y="hv_3")),
        (s, dict(what="PRIMARY: home values, 3 years", spec="also adjusted for neighboring places"), dict(y="hv_3", covs=near(3))),
        (s, dict(what="Home values, 3 years before", spec=zero), dict(y="hv_-3")),
        (s, dict(what="Home values, 3 years before", spec=zero + ", adjusted for neighboring places"), dict(y="hv_-3", covs=near(-3)[1:])),
        (s, dict(what="Home values, 2 years before", spec=zero), dict(y="hv_-2")),
        (s, dict(what="Home values, 1 year", spec="adjusted for prior trend"), dict(y="hv_1", covs=ADJ)),
        (s, dict(what="Home values, 5 years", spec="adjusted for prior trend"), dict(y="hv_5", covs=ADJ)),
        (s, dict(what="Home values, 8 years", spec="adjusted for prior trend"), dict(y="hv_8", covs=ADJ)),
        (s, dict(what="Housing permits per 1,000 people, years 1-3", spec="change from years -3 to -1"), dict(y="permits_1to3")),
        (s, dict(what="Housing permits per 1,000 people, years 1-3", spec="the same, adjusted for the level before"), dict(y="permits_1to3", covs=["permits_level"])),
        (s, dict(what="Housing permits per 1,000 people, years 4-6", spec="change from years -3 to -1"), dict(y="permits_4to6")),
        (s, dict(what="Housing permits per 1,000 people, years 4-6", spec="the same, adjusted for the level before"), dict(y="permits_4to6", covs=["permits_level"])),
        (s, dict(what="Housing permits, years 4-6 before", spec=zero), dict(y="permits_before")),
        (s, dict(what="Population, 5 years", spec="unadjusted"), dict(y="pop_y5")),
        (s, dict(what="Population, 5 years", spec="adjusted for prior trend"), dict(y="pop_y5", covs=["pop_trend"])),
        (s, dict(what="Population, from the census before to the first one 5 or more years after", spec="unadjusted"), dict(y="pop_census")),
        (s, dict(what="Population, 3 years before", spec=zero), dict(y="pop_y-3")),
    ]
    return run_jobs(jobs)


def same_places(v):
    """The three outcomes cover different places: only cities, towns and counties have people and permits. Here on votes with all three."""
    s = sample_new_money(v)
    s = s[s[["hv_3", *ADJ, "permits_1to3", "pop_y5", "pop_trend"]].notna().all(axis=1)]
    return run_jobs([(s, dict(what=name), dict(y=y, covs=covs)) for name, y, covs in HEADLINES[:3]])


def measures_of_value(v):
    """The primary estimate on each home-value index, and where the index describes the government's own homes.

    About one vote in a hundred is in neither the "80%+" nor the "wider area" row: the area of its Zillow city is not known.
    """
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
    for kind, g in [("bonds", s[bond]), ("taxes", s[~bond])]:             # only school districts have yearly accounts for enough votes
        for k, name in MONEY_NAMES.items():
            jobs += [(g, dict(who="School districts", measure=kind, outcome=name, at=j), dict(y=f"sch_{k}_y{j}")) for j in BUDGET_YEARS]
    return table, run_jobs(jobs)


# The planned outcomes: name, column, what the headline version is adjusted for, the second version's adjustment, the same before the vote.
OUTCOMES = [("Home values, 3 years", "hv_3", ADJ, [], "hv_-3"),
            ("New homes permitted per 1,000 people, years 1-3", "permits_1to3", [], ["permits_level"], "permits_before"),
            ("Population, 5 years", "pop_y5", [], ["pop_trend"], "pop_y-3")]


def atlas(v, least=200):
    """The secondary family: permits and population over all purposes, and each purpose on the three planned outcomes.

    A purpose is tested where at least `least` votes within 5 points have the outcome. `reading` follows the rule fixed before the
    unblinding: a finding needs q < 0.10, a second version (with or without the adjustment) that agrees, and nothing before the vote.
    """
    s = sample_new_money(v)
    jobs, small = [], []
    for p in ["all", *PURPOSES]:
        g = s if p == "all" else s[s["purpose"] == p]
        for name, y, covs, other, pre in OUTCOMES[1:] if p == "all" else OUTCOMES:
            close = int((g["margin"].abs() < 5)[g[[y, *covs]].notna().all(axis=1)].sum())
            if close < least:
                small.append((p, name, close))
                continue
            for role, kw in (("effect", dict(y=y, covs=covs)), ("second version", dict(y=y, covs=other)), ("before", dict(y=pre))):
                jobs.append((g, dict(purpose=p, outcome=name, role=role, close_votes=close), kw))
    t = run_jobs(jobs)
    eff = t["role"].eq("effect")
    t.loc[eff, "q"] = fdr(t.loc[eff, "p"])
    by = t.set_index(["purpose", "outcome", "role"])
    for i, r in t[eff].iterrows():
        two, pre = by.loc[(r["purpose"], r["outcome"], "second version")], by.loc[(r["purpose"], r["outcome"], "before")]
        agrees = two["p"] < 0.10 and np.sign(two["est"]) == np.sign(r["est"])
        t.loc[i, "reading"] = "no sign of an effect" if not r["q"] < 0.10 else "finding" if agrees and not pre["p"] < 0.05 else "lead"
    return t, small


BALANCE = {"t_log_pop": "log population at the last census before", "log_price": "log home value", "hv_trend": "home-value trend, 3 years before",
           "permits_level": "homes permitted per 1,000 people",
           "t_median_household_income": "log household income", "t_share_bachelors": "share with a college degree",
           "t_share_owner_occupied": "share of homes owner-occupied", "t_share_65plus": "share aged 65 and over",
           "t_share_white_nonhispanic": "share white, not Hispanic", "t_density": "log people per square mile",
           "t_vacancy_rate": "share of homes vacant"}
# The yearly population estimates spread what a census finds over the decade before it, so a real effect shows up in them before the
# vote. These are printed, but they enter no joint test.
LEAKY = {"pop_trend": "population, change over years -4 to -1", "pop_y-5": "population, change over years -5 to -1",
         "pop_y-3": "population, change over years -3 to -1"}


def balance(v):
    s = sample_new_money(v)
    s = s.assign(log_votes=np.log(s["votes_cast"].astype(float)))
    names = {**BALANCE, "log_votes": "log votes cast", **LEAKY}
    t = run_jobs([(s, dict(trait=lab, sd=float(s[c].std())), dict(y=c)) for c, lab in names.items() if c in s])
    t["est_in_sd"], t["se_in_sd"] = t["est"] / t["sd"], t["se"] / t["sd"]
    return t


# Every headline number: its name, its column and what it is adjusted for. Each goes through every check in the plan.
HEADLINES = [("Home values, 3 years", "hv_3", ADJ), ("Housing permits per 1,000 people, years 1-3", "permits_1to3", []),
             ("Population, 5 years", "pop_y5", []), ("Total spending, years 1-3", "any_spend_after", []),
             ("Local tax revenue, years 1-3", "any_tax_after", [])]


def first_asks(s, days=1096):
    """True for votes of governments that had not asked for new money in the three years before."""
    d, first = s["date"].to_numpy(), np.ones(len(s), bool)
    for idx in s.groupby("gov_id").indices.values():
        gap = d[idx][None, :] - d[idx][:, None]
        first[idx] = ~((gap < np.timedelta64(0, "D")) & (gap >= -np.timedelta64(days, "D"))).any(axis=1)
    return first


def checks(v, y="hv_3", cov=("hv_trend",)):
    s, cov = sample_new_money(v), list(cov)
    base = rd(ready(s, y, cov), y, covs=cov)
    kw = dict(y=y, covs=cov)
    jobs = [(s, dict(check="bandwidth", detail=f"{m:g} x chosen"), {**kw, "h": base["h"] * m, "b": base["b"] * m}) for m in (0.5, 0.75, 1, 1.5, 2)
            if np.isfinite(base["h"])]
    jobs.append((s, dict(check="error bars", detail="clustered by county"), {**kw, "cluster": "county"}))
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
    every = sample_new_money(v.assign(usable=True))
    jobs += [(s[first_asks(s)], dict(check="sample", detail="no new-money vote in the three years before"), kw),
             (every, dict(check="sample", detail="with every list and year on file, whether or not it passed the fairness screen"), kw)]
    jobs.append((s.assign(has=s[y].notna().astype(float)), dict(check="linking", detail="chance of having data on this outcome"), dict(y="has")))
    t = run_jobs(jobs)
    dens = [dict(check="density", detail=label, **density_jump(one_per_day(g)["margin"])) for label, g in
            (("all new taxes and bonds, one question per ballot", s), ("the same before the fairness screen", every), ("votes with this outcome", s[s[y].notna()]))]
    return pd.concat([t, pd.DataFrame(dens)], ignore_index=True)


def _joint_job(a):
    tag, parts = a
    done = []
    for d, y, covs, h in parts:
        h = h or rd(d, y, covs=covs)["h"]
        if np.isfinite(h):
            done.append(influence(d, y, h, covs=covs))
    return {**tag, **joint(mirrored(done) if tag.get("check") == MIRRORED else done)}


FAKE_LINES = (-3, 3, -5, 5, -8, 8)                                         # each fake line stands next to its mirror image
MIRRORED = "fake thresholds"


def mirrored(parts):
    """Adds up the jumps at -c and +c. A bump that winners and losers share, whoever won, cancels: it cannot be the work of a yes."""
    return [(a + b, s.add(t, fill_value=0)) for (a, s), (b, t) in zip(parts[::2], parts[1::2])]


def run_joint(jobs, workers=WORKERS):
    with ProcessPoolExecutor(workers) as ex:
        return pd.DataFrame(list(ex.map(_joint_job, jobs)))


def same_towns_job(s, tag, traits=None):
    """One test of whether any fact from before the vote jumps at the line."""
    names = [c for c in (traits or [*BALANCE, "log_votes"]) if c in s]
    return tag, [(ready(s, c), c, [], None) for c in names]


# What each headline number looked like before the vote, for the credibility rule. Budgets: the third year before against the three before.
PRE = {"hv_3": "hv_-3", "permits_1to3": "permits_before", "pop_y5": "pop_y-3", "any_spend_after": "sch_spend_y-3", "any_tax_after": "sch_tax_y-3"}


def credibility(v, headlines=None, before=None):
    """The plan's sinking checks, one line each per headline number, with the bar fixed before the unblinding: p < 0.01 sinks it.

    Two dozen separate checks at the 5% level fail somewhere two times in three on pure noise, so traits are tested together,
    and so are the fake thresholds. Those are judged by the sums of mirrored lines; the six single lines are printed without a verdict.
    """
    s, before = sample_new_money(v), before or PRE
    s = s.assign(log_votes=np.log(s["votes_cast"].astype(float)))
    single, several, rows, side_of = [], [], [], {}
    for name, y, cov in headlines or HEADLINES:
        r = rd(ready(s, y, cov), y, covs=cov)
        has, h, side_of[name] = s[s[y].notna()], r["h"], np.sign(r["est"])
        single.append((s, dict(headline=name, check="nothing before the vote"), dict(y=before[y])))
        single.append((s.assign(has=s[y].notna().astype(float)), dict(headline=name, check="chance of having data"), dict(y="has")))
        several.append(same_towns_job(has, dict(headline=name, check="same kind of places on both sides")))
        fake = []
        for c in FAKE_LINES:
            side = has[has["margin"] >= 0] if c > 0 else has[has["margin"] < 0]
            fake.append((ready(side.assign(margin=side["margin"] - c), y, cov), y, cov, h))
        several += [(dict(headline=name, check=MIRRORED), fake), (dict(headline=name, check="fake thresholds, one by one"), fake)]
        rows.append(dict(headline=name, check="no pile-up at the line", **density_jump(one_per_day(has)["margin"])))
    t = pd.concat([run_jobs(single), run_joint(several), pd.DataFrame(rows)], ignore_index=True)
    t["verdict"] = np.select([t["check"].eq("fake thresholds, one by one"), t["p"].isna(), t["p"] < 0.01, t["p"] < 0.05],
                             ["not judged", "not tested", "fails", "warning"], "passes")
    # A real change in population shows up before the vote (see LEAKY), so an early jump the same way as the effect is a warning at most.
    leak = t["y"].isin(LEAKY) & (np.sign(t["est"]) == t["headline"].map(side_of)) & t["verdict"].eq("fails")
    t.loc[leak, "verdict"] = "warning"
    return t.sort_values(["headline", "check"], ignore_index=True)


def composition(v, by=("state", "gov_type", "hv_source", "purpose", "mechanism", "threshold")):
    """Whose votes the primary estimate rests on: shares of its weight, and of the governments that ask often."""
    s = sample_new_money(v)
    s = s.assign(first=first_asks(s), days=s.groupby("gov_id")["date"].transform("nunique"), threshold=s["threshold"].round(1))
    s = s[s[["hv_3", *ADJ]].notna().all(axis=1) & (s["margin"].abs() <= 30)]
    s = s.assign(w=government_day_weights(s))
    h = rd(s, "hv_3", covs=ADJ)["h"]
    s = s[s["margin"].abs() < h]
    s["k"] = s["w"] * (1 - s["margin"].abs() / h)
    total = s["k"].sum()
    rows = [dict(by=b, group=str(g), share=k / total, votes=int((s[b] == g).sum())) for b in by for g, k in s.groupby(b)["k"].sum().sort_values(ascending=False).items()]
    often = s["days"] >= 3
    rows += [dict(by="how often", group="places with new-money votes on three or more days on file", share=s.loc[often, "k"].sum() / total, votes=int(often.sum())),
             dict(by="how often", group="no new-money vote in the three years before", share=s.loc[s["first"], "k"].sum() / total, votes=int(s["first"].sum()))]
    return pd.DataFrame(rows)


# Facts from before the vote: the only columns that the first unblinding step may touch, apart from the votes themselves.
BEFORE = {"hv_-5": "home values, change over years -5 to 0", "hv_-3": "home values, change over years -3 to 0",
          "hv_-2": "home values, change over years -2 to 0", "permits_before": "permits, years -6 to -4 against -3 to -1",
          "pupils_y-3": "pupils, change over years -3 to -1"}
VOTE_COLUMNS = ["vote_id", "source", "state", "date", "year", "gov_id", "gov_type", "mechanism", "purpose", "new_or_renewal", "is_money", "lowers",
                "usable", "set_aside", "passed", "passed_basis", "margin", "votes_cast"]


def design(v):
    """Step one of the unblinding: is the coin fair? Real margins against facts from before the vote only."""
    v = v[VOTE_COLUMNS + [c for c in dict.fromkeys([*BALANCE, *BEFORE, *LEAKY]) if c in v]]
    s = sample_new_money(v)
    s = s.assign(log_votes=np.log(s["votes_cast"].astype(float)))
    bond = s["mechanism"].isin(["bond", "debt_exclusion"])
    groups = [("all", "all", s), ("kind of measure", "bonds", s[bond]), ("kind of measure", "taxes", s[~bond]),
              ("result", "official", s[s["passed_basis"] == "official"]), ("result", "computed from the counts", s[s["passed_basis"] != "official"])]
    for by in ("purpose", "gov_type", "source", "state"):
        groups += [(by, k, g) for k, g in s.groupby(by) if (g["margin"].abs() < 5).sum() >= 100]
    groups += [("period", f"{lo}-{hi}", s[s["year"].between(lo, hi)]) for lo, hi in ((1973, 1999), (2000, 2009), (2010, 2016), (2017, 2026))]
    rows = []
    for by, k, g in groups:
        d = one_per_day(g)
        left, right = int((d["margin"].between(-1, 0, inclusive="left")).sum()), int((d["margin"].between(0, 1)).sum())
        j = density_jump(d["margin"])
        rows.append(dict(by=by, group=k, ballots=len(d), close=int((d["margin"].abs() < 5).sum()), lost_by_under_1=left, won_by_under_1=right,
                         jump=j["est"], se_jump=j["se"], p_density=j["p"]))
    dens = pd.DataFrame(rows)
    names = {**BALANCE, **BEFORE, "log_votes": "log votes cast", **LEAKY}
    jobs = [(g, dict(sample=label, trait=lab, sd=float(s[c].std())), dict(y=c)) for c, lab in names.items() if c in s
            for label, g in (("all", s), ("school districts", s[s["gov_type"].eq("school_district")]), ("other governments", s[~s["gov_type"].eq("school_district")]))]
    t = run_jobs(jobs)
    t["est_in_sd"], t["se_in_sd"] = t["est"] / t["sd"], t["se"] / t["sd"]
    t["q"] = t.groupby("sample")["p"].transform(fdr)
    traits, before = [c for c in names if c in BALANCE or c == "log_votes"], [c for c in names if c in BEFORE]
    j = run_joint([same_towns_job(g, dict(sample=label, test=test), cols) for label, g in
                   (("all", s), ("school districts", s[s["gov_type"].eq("school_district")]), ("other governments", s[~s["gov_type"].eq("school_district")]))
                   for test, cols in (("all traits together", traits), ("all changes before the vote together", [c for c in before if g[c].notna().sum() > 2000]))])
    return dens, t, j


def pass_mark(dens, j) -> list[str]:
    """What stops the study after step one, fixed before step one was run: for all votes a density test or a joint test with p < 0.01,
    for a single part of them p < 0.001 (some fifty parts are looked at). An empty list means: go on."""
    stop = [f"number of votes jumps at the line, {r.by} {r.group}: p = {r.p_density:.2g}" for r in dens.itertuples() if r.p_density < (0.01 if r.by == "all" else 0.001)]
    return stop + [f"{r.test}, {r.sample}: p = {r.p:.2g}" for r in j.itertuples() if r.p < (0.01 if r.sample == "all" else 0.001)]


def money_approved(v, days=1096):
    """Bond money the same government's voters approved from the day of each vote until three years later, this vote included."""
    b = v[v["usable"] & v["mechanism"].isin(["bond", "debt_exclusion"]) & v["amount_kind"].eq("principal") & v["amount"].notna() & v["passed"].astype(bool)]
    b = b.sort_values("date")
    total = np.zeros(len(v))
    where = v.groupby("gov_id").indices
    day = v["date"].to_numpy()
    for g, x in b.groupby("gov_id", sort=False):
        i = where[g]
        when, run = x["date"].to_numpy(), np.concatenate([[0], x["amount"].to_numpy(float).cumsum()])
        total[i] = run[np.searchsorted(when, day[i] + np.timedelta64(days, "D"), "right")] - run[np.searchsorted(when, day[i], "left")]
    return pd.Series(total, index=v.index)


def bonds_with_dose(v):
    """New bonds with a known amount: `size` and `dose` are the money asked and the money approved within three years, in percent of
    the value of all homes. The index often covers a wider area than the government, so both are also scaled to what it can show."""
    s = sample_new_money(v.assign(approved=money_approved(v)))
    s = s[s["mechanism"].isin(["bond", "debt_exclusion"]) & s["amount_kind"].eq("principal") & s["amount"].notna() & (s["homes_total"] > 0)].copy()
    s["size"] = 100 * s["amount"] / s["homes_total"]
    s = s[s["size"] < 30]                                        # a bond worth a third of all homes is a wrong amount or a wrong place
    seen = s["hv_own"].fillna(s["hv_own"].mean()).clip(0, 1)
    s["dose_own"] = (100 * s["approved"] / s["homes_total"]).clip(upper=30)
    s["dose"], s["size_seen"], s["home_change"] = seen * s["dose_own"], seen * s["size"], 100 * s["hv_3"]
    s["near_100"] = 100 * s["near_3"]
    return s


VALUE_WORDS = ["worth more than residents paid", "worth less than residents paid", "about what residents paid", "not wasted, perhaps worth more than residents paid"]


def value_per_dollar(v):
    """Dollars by which homes gain or lose for every dollar of bonds that a narrow yes adds.

    The dose is the bond money approved from this vote until three years later, so a second try that succeeds counts for the losing
    side. Buyers who find the projects worth their taxes leave prices alone: zero. If the money were burned, homes would lose the
    share of the tax that falls on them, 0.4 to 0.6 dollars per dollar.
    """
    s = bonds_with_dose(v)
    school = s["gov_type"].eq("school_district")
    big = s["size"] >= s.loc[s["margin"].abs() < 5, "size"].median()
    h = rd(ready(s, "home_change", ADJ), "home_change", covs=ADJ)["h"]
    jobs = []
    for who, g in [("all bonds", s), ("school bonds", s[school]), ("other bonds", s[~school]), ("larger bonds", s[big]), ("smaller bonds", s[~big])]:
        tag = dict(bonds=who, typical_size=float(g.loc[g["margin"].abs() < 5, "size"].median()), mean_size=float(g.loc[g["margin"].abs() < 5, "size"].mean()))
        jobs += [(g, dict(tag, what="home values, percent"), dict(y="home_change", covs=ADJ)),
                 (g, dict(tag, what="money approved within 3 years, percent of the value of homes"), dict(y="dose_own")),
                 (g, dict(tag, what="the same money, percent of the value of the homes that the index covers"), dict(y="dose")),
                 (g, dict(tag, what="dollars of home value per dollar approved"), dict(y="home_change", covs=ADJ, dose="dose")),
                 (g, dict(tag, what="dollars per dollar, using the size of each bond"), dict(y="home_change", covs=ADJ, dose="dose", size="size_seen", h=h)),
                 (g, dict(tag, what="dollars per dollar, using size and also adjusted for neighboring places"),
                  dict(y="home_change", covs=[*ADJ, "near_100", "alone_3"], dose="dose", size="size_seen", h=h))]
    t = run_jobs(jobs)
    # The wording was fixed before the unblinding: burned money would show as -0.4 or less.
    money = t["what"].str.contains("dollar")
    t.loc[money, "reading"] = np.select([t["lo"] > 0, t["hi"] < 0, (t["lo"] > -0.4) & (t["hi"] < 0.4), t["lo"] > -0.4], VALUE_WORDS, "cannot tell")[money]
    return t


PUBLISHED = [
    # who, which votes, our outcome, their estimate and standard error in percent. Written down before our own results were visible.
    ("Cellini, Ferreira and Rothstein (2008), California, 1987-2006", "CA", 2006, [3], 5.8, 2.2),
    ("Cellini, Ferreira and Rothstein (2008), California, 1987-2006", "CA", 2006, [1, 2, 3, 4, 5, 6], 4.1, 2.4),
    # Index points with 1989 = 100, divided by the average level of the index in their data (168.9)
    ("Biasi, Lafortune and Schoenholzer (2024), 29 states, 1990-2017", None, 2017, [1, 2, 3, 4], 100 * 2.447 / 168.9, 100 * 1.343 / 168.9),
    ("Biasi, Lafortune and Schoenholzer (2024), 29 states, 1990-2017", None, 2017, [5, 6, 7, 8], 100 * 7.085 / 168.9, 100 * 2.097 / 168.9),
]


def benchmarks(v):
    """Our estimates for school bonds beside published ones, on the votes and years nearest to theirs."""
    s = sample_new_money(v)
    s = s[s["gov_type"].eq("school_district") & s["mechanism"].eq("bond")]
    jobs = []
    for who, state, last, years, theirs, their_se in PUBLISHED:
        g = s[(s["date"].dt.year <= last) & (s["state"].eq(state) if state else True)]
        g = g.assign(y_=100 * g[[f"hv_{k}" for k in years]].mean(axis=1, skipna=False))
        span = f"year {years[0]}" if len(years) == 1 else f"years {years[0]} to {years[-1]}"
        jobs.append((g, dict(study=who, when=span, published=theirs, published_se=their_se), dict(y="y_", covs=ADJ)))
    t = run_jobs(jobs)
    t["gap"] = t["est"] - t["published"]
    t["p_gap"] = 2 * norm.sf((t["gap"] / np.hypot(t["se"], t["published_se"])).abs())
    return t.assign(y=t["when"])


def share_needed(v):
    """Does a yes do more where more than half had to agree? Theory says so: a project that just wins two thirds pleases more people."""
    s = sample_new_money(v)
    school = s["gov_type"].eq("school_district") & s["mechanism"].eq("bond")
    many = s["threshold"] > 50.5
    jobs = [(g, dict(sample=who, rule=rule), dict(y=y, covs=ADJ if y == "hv_3" else [])) for y in ("hv_3", "hv_-3")
            for who, k in (("all", s["margin"].notna()), ("school bonds", school)) for rule, g in (("simple majority", s[k & ~many]), ("55% to two thirds", s[k & many]))]
    t = run_jobs(jobs)
    gap = []
    for (y, who), g in t.groupby(["y", "sample"], sort=False):
        a, b = (g[g["rule"] == r].iloc[0] for r in ("55% to two thirds", "simple majority"))
        se = float(np.hypot(a["se"], b["se"]))
        gap.append(dict(sample=who, rule="difference", y=y, est=a["est"] - b["est"], se=se, lo=a["est"] - b["est"] - 1.96 * se,
                        hi=a["est"] - b["est"] + 1.96 * se, p=float(2 * norm.sf(abs(a["est"] - b["est"]) / se)), smallest_detectable=POWER * se))
    return pd.concat([t, pd.DataFrame(gap)], ignore_index=True)


def second_tries(v, days=1096):
    """After a narrow no, how often does the same government ask again for a new tax or bond for the same purpose, and win?

    Renewals do not count as a second try: keeping an old tax is not the same as winning the new one. `wins_3y` counts every
    new-money question the place wins within three years, for any purpose, this one included.
    """
    s = sample_new_money(v).sort_values(["gov_id", "purpose", "date"], ignore_index=True)
    dt, ok, purpose = s["date"].to_numpy(), s["passed"].to_numpy(bool), s["purpose"].to_numpy()
    again, won, wins = np.zeros(len(s), bool), np.zeros(len(s), bool), np.zeros(len(s))
    limit = np.timedelta64(days, "D")
    for idx in s.groupby("gov_id", sort=False).indices.values():
        gap = dt[idx][None, :] - dt[idx][:, None]                          # row: this vote, column: another of the same government
        later = (gap > np.timedelta64(0, "D")) & (gap <= limit)
        wins[idx] = ok[idx] + later @ ok[idx].astype(float)
        same = later & (purpose[idx][None, :] == purpose[idx][:, None])
        again[idx], won[idx] = same.any(axis=1), (same & ok[idx][None, :]).any(axis=1)
    s = s.assign(asked_again=again.astype(float), won_later=won.astype(float), won_within_3y=(ok | won).astype(float), wins_3y=wins)
    s = s[s["date"] <= s["date"].max() - limit]
    names = ["asked_again", "won_later", "won_within_3y", "wins_3y"]
    near = s[s["margin"].abs() < 2]
    school = near["gov_type"].eq("school_district")
    tab = pd.concat([g.groupby("passed")[names].mean().assign(n=g.groupby("passed").size(), places=who) for who, g in
                     (("all", near), ("school districts", near[school]), ("cities, towns and counties", near[~school]))])
    has = s[s[["hv_3", *ADJ]].notna().all(axis=1)]                         # the votes behind the primary estimate
    return tab.reset_index(), run_jobs([(s, dict(outcome=c, sample="all"), dict(y=c)) for c in names]
                                       + [(has, dict(outcome=c, sample="votes with home values"), dict(y=c)) for c in names]), s


def per_lasting_yes(s, jump):
    """The primary effect per measure that would not have passed anyway: the jump in home values over the jump in measures won within three years.

    The plan divided by the jump in ever passing. That overstates: a place that would have won later still gets one more win from this vote.
    Only votes that lie three years or more before the end of the lists count, so the first row differs a little from the primary estimate.
    """
    r = run_jobs([(s, dict(what="Home values, 3 years, effect of winning this vote"), dict(y="hv_3", covs=ADJ))]).iloc[0].to_dict()
    j = jump[jump["sample"].eq("votes with home values")].set_index("outcome")["est"]
    scaled = lambda what, by: dict(what=what, est=r["est"] / by, se=r["se"] / by, lo=r["lo"] / by, hi=r["hi"] / by, p=r["p"], n=r["n"], divided_by=by)
    return pd.DataFrame([r, scaled("The same, per extra measure won within three years", j["wins_3y"]),
                         scaled("As first planned: per place that would otherwise still have said no after three years", j["won_within_3y"])])


def lines(s, y, covs=()):
    """The two fitted lines behind an estimate, for pictures: value at the line and slope on each side, and the covariate's coefficients."""
    d = ready(s, y, covs)
    h = rd(d, y, covs=list(covs))["h"]
    d = d[d["margin"].abs() < h]
    won, x = (d["margin"] >= 0).to_numpy(float), d["margin"].to_numpy(float)
    z = (d[list(covs)] - ready(s, y, covs)[list(covs)].mean()).to_numpy(float)
    k = np.sqrt(d["w"].to_numpy(float) * (1 - np.abs(x) / h))
    m = np.column_stack([1 - won, won, x * (1 - won), x * won, z])
    b = np.linalg.lstsq(m * k[:, None], d[y].to_numpy(float) * k, rcond=None)[0]
    return dict(outcome=y, h=h, at_zero_no=b[0], at_zero_yes=b[1], slope_no=b[2], slope_yes=b[3], **{f"coef_{c}": v for c, v in zip(covs, b[4:])})


def bins(s, y, covs=(), width=1.0, lim=15):
    """Averages by margin, for pictures, less what the covariates explain."""
    d = ready(s, y, covs, window=lim)
    if covs:
        full, fit = ready(s, y, covs), lines(s, y, covs)
        d = d.assign(**{y: d[y] - sum(fit[f"coef_{c}"] * (d[c] - full[c].mean()) for c in covs)})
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
    ap.add_argument("--design", action="store_true", help="step one of the unblinding: real margins against facts from before the vote only")
    ap.add_argument("--seed", type=int, default=20261222, help="which scrambling to use when blind")
    a = ap.parse_args(argv)
    t0 = time.time()
    say = lambda m: print(f"[{time.time() - t0:5.0f}s] {m}", flush=True)
    cache = ROOT / "data" / "interim" / "wide.parquet"
    v, log = build()
    if a.design:
        folder = RESULTS / "design"
        folder.mkdir(parents=True, exist_ok=True)
        dens, t, j = design(v)
        j.to_csv(folder / "joint_tests.csv", index=False)
        print(j.round(4).to_string(), "\n")
        dens.to_csv(folder / "density.csv", index=False)
        t.to_csv(folder / "before_the_vote.csv", index=False)
        print(dens.round(4).to_string(), "\n")
        print(t[["sample", "trait", "n", "est", "se", "p", "q", "est_in_sd"]].round(4).to_string())
        stop = pass_mark(dens, j)
        (folder / "verdict.json").write_text(json.dumps(dict(go_on=not stop, reasons=stop), indent=1))
        print("\nSTEP ONE:", "go on" if not stop else "STOP. " + "; ".join(stop))
        return
    folder = RESULTS / ("real" if a.unblind else "blind")
    folder.mkdir(parents=True, exist_ok=True)
    log.to_csv(RESULTS / "fairness_screen.csv", index=False)
    if not a.unblind:
        v = scramble(v, seed=a.seed).drop(columns=["yes", "no", "yes_share"])          # the counts would give the real result away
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
    out("same_places", same_places(v))
    out("composition", composition(v))
    t, by_year = first_stage(v)
    out("first_stage", t)
    out("first_stage_by_year", by_year)
    out("event_study", event_study(v))
    t, small = atlas(v)
    out("atlas", t)
    say(f"too few close votes with data: {small}")
    out("value_per_dollar", value_per_dollar(v))
    out("share_needed", share_needed(v))
    out("benchmarks", benchmarks(v))
    out("balance", balance(v))
    out("checks", pd.concat([checks(v, y, cov).assign(headline=name) for name, y, cov in HEADLINES], ignore_index=True))
    out("credibility", credibility(v))
    tab, jump, asked = second_tries(v)
    out("second_tries", tab)
    out("second_tries_jump", jump)
    out("per_lasting_yes", per_lasting_yes(asked, jump))
    s = sample_new_money(v)
    pictures = [("hv_3", ADJ), ("hv_-3", []), ("permits_1to3", []), ("pop_y5", []), ("any_spend_after", []), ("any_tax_after", []),
                ("sch_spend_after", []), ("sch_borrowed_after", []), ("sch_capital_after", [])]
    out("bins", pd.concat([bins(s, y, c).assign(outcome=y) for y, c in pictures if y in s], ignore_index=True))
    out("lines", pd.DataFrame([lines(s, y, c) for y, c in pictures if y in s]))


if __name__ == "__main__":
    sys.exit(main())
