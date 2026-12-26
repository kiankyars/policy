"""Two numbers came out against what we expected. How firm are they, and where do they come from?

    python -m closecalls.extra.why homes      home values: the fresh votes disagree with the study (files why_*.csv)
    python -m closecalls.extra.why scores     test scores: lower in the first four years after a school bond (files why_scores_*.csv)

Both lists of checks stand at the end of docs/extra_sources_plan.md ("After the new votes had disagreed" and "The test scores after school
bonds"). They were written down and committed after the numbers themselves had been seen, and before any of this was run. Nothing here changes a
list, a label or a rule. Results go to data/results/extra/real.
"""
from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from ..added import BONDS
from ..analysis import ADJ, WORKERS, checks, event_study, measures_of_value, near, ready, run_jobs, sample_new_money
from ..geo import ROOT, load_govs
from ..rd import influence, rd, scramble
from .common import PRIVATE
from .fresh import OUT
from .later import TABLES, Table, all_votes, percent, scores

Y, DRAWS, TOP_PLACES, TOP_VOTES = "hv_3", 2000, 10, 60
REAL = OUT / "real"
PERIODS = [1979, 1998, 2004, 2009, 2014, 2018, 2030]
DIVISIONS = {"New England": "CT ME MA NH RI VT", "Middle Atlantic": "NJ NY PA", "East North Central": "IL IN MI OH WI", "West North Central": "IA KS MN MO NE ND SD",
             "South Atlantic": "DE FL GA MD NC SC VA WV DC", "East South Central": "AL KY MS TN", "West South Central": "AR LA OK TX", "Mountain": "AZ CO ID MT NV NM UT WY", "Pacific": "AK CA HI OR WA"}
MOST = 25.0                       # no vote of the study may count more than this many times its usual weight


def _draw(a):
    s, y, covs, seed = a
    r = rd(scramble(s, seed=seed), y, covs=covs)
    return dict(seed=seed, est=r["est"], z=((r["lo"] + r["hi"]) / 2) / r["se"])


def by_lot(s: pd.DataFrame, real: dict, y: str = Y, covs=ADJ) -> pd.DataFrame:
    """How often does a coin that picks the winners give a number as far from zero as the real one?"""
    slim = ready(s, y, covs)
    with ProcessPoolExecutor(WORKERS) as ex:
        d = pd.DataFrame(list(ex.map(_draw, ((slim, y, covs, 1_000 + i) for i in range(DRAWS)), chunksize=20)))
    return beside_the_draws(d, real)


def beside_the_draws(d: pd.DataFrame, real: dict) -> pd.DataFrame:
    """The real number beside those that a coin gives (columns est and z, the middle of the interval in standard errors)."""
    d = d[d["est"].notna()]
    z = ((real["lo"] + real["hi"]) / 2) / real["se"]
    one_in = lambda hit: (int(hit.sum()) + 1) / (len(d) + 1)              # the real result counts as one draw, so the share is never zero
    return pd.DataFrame([dict(draws=len(d), number=real["est"], as_far_from_zero=one_in(d["est"].abs() >= abs(real["est"])), distance=z,
                              interval_as_far_from_zero=one_in(d["z"].abs() >= abs(z)), interval_leaves_out_zero=float((d["z"].abs() > 1.96).mean()),
                              spread_of_the_draws=float(d["est"].std()))])


def traits(v: pd.DataFrame, enough: pd.Index) -> pd.DataFrame:
    """What the mix is made of. A state with few votes in the study is taken together with its part of the country."""
    g = load_govs().drop_duplicates("gov_id").set_index("gov_id")
    people = v["gov_id"].map(g["population"] * np.where(g["kind"].eq("school_district"), 6.5, 1.0))
    part = {s: name for name, states in DIVISIONS.items() for s in states.split()}
    bond = np.where(v["mechanism"].isin(BONDS), "bond", "tax")
    return pd.DataFrame({"where": np.where(v["state"].isin(enough), v["state"], v["state"].map(part)), "kind": v["gov_type"].astype(str) + ", " + bond,
                         "years": pd.cut(v["year"], PERIODS).astype(str), "size": pd.cut(people.fillna(people.median()), [-1, 1000, 3000, 10000, 30000, 1e9]).astype(str)}, index=v.index)


def same_mix(study: pd.DataFrame, fresh: pd.DataFrame, use=("where", "kind", "years", "size")) -> tuple[pd.Series, pd.DataFrame]:
    """Weights that give the study's votes the same shares of states, kinds, years and sizes as the fresh ones, and how well that works."""
    few = study["state"].value_counts()
    a, b = traits(study, few.index[few >= 100]), traits(fresh, few.index[few >= 100])
    old, new = study["w"].astype(float), fresh["w"].astype(float)
    w = old.copy()
    for c in use:
        w[~a[c].isin(b[c].unique())] = 0.0
    for _ in range(200):
        for c in use:
            want, have = new.groupby(b[c]).sum() / new.sum(), w.groupby(a[c]).sum() / w.sum()
            w = w * a[c].map(want / have).fillna(0.0).astype(float)
        w = np.minimum(w / w.sum(), MOST * old / old.sum())
    w = w / w.sum() * old.sum()
    rows = []
    for c in use:
        want, before, after = (d.groupby(t[c]).sum() / d.sum() for d, t in ((new, b), (old, a), (w, a)))
        rows += [dict(trait=c, group=g, fresh=want[g], study=before.get(g, 0.0), study_weighted=after.get(g, 0.0)) for g in want.index]
    return w, pd.DataFrame(rows)


def out(name: str, t: pd.DataFrame) -> None:
    t.to_csv(REAL / f"why_{name}.csv", index=False)
    print(f"\n== {name}\n{t.round(4).to_string(max_colwidth=70)}", flush=True)


def after_school_bonds() -> None:
    """The checks on test scores in years 1 to 4 after a school bond."""
    y, v = "score_1to4", all_votes(True)
    v = scores(v[v["gov_type"].eq("school_district") & v["mechanism"].isin(BONDS)].reset_index(drop=True))
    t, year = pd.read_parquet(TABLES / "test_scores.parquet"), v["date"].dt.year - (v["date"].dt.month < 7)
    for name in ("score", "score_read", "score_math", "tested"):
        x = Table(t[t[name].notna()], name, v["gov_id"], year)
        base = x.mean((-1, 0), 1)
        if name == "tested":
            v["tested_1to4"] = x.at(x.less_peers(percent(x.mean((1, 4), 2), base)))
        elif name == "score":
            for k in range(-4, 10):
                v[f"in_{k}"] = x.at(x.mean((k, k), 1) - base)
        else:
            v[name] = x.at(x.mean((1, 4), 2) - base)
    s = sample_new_money(v)
    out("scores_checks", checks(v, y, ()))                                                                 # 1
    fresh = s["vote_id"].isin(pd.read_parquet(PRIVATE / "fresh_real.parquet", columns=["vote_id"])["vote_id"])
    jobs = [(s[~fresh], dict(check="old and fresh votes apart", detail="the study's votes"), dict(y=y)), (s[fresh], dict(check="old and fresh votes apart", detail="the fresh votes"), dict(y=y)),    # 2
            (s, dict(check="one subject", detail="reading"), dict(y="score_read")), (s, dict(check="one subject", detail="math"), dict(y="score_math")),                                       # 3
            (s, dict(check="earlier scores held constant", detail="years 3 to 2 before the vote"), dict(y=y, covs=["score_before"])),
            (s, dict(check="who is tested", detail="number of pupils tested, percent, years 1 to 4"), dict(y="tested_1to4"))]                                                                 # 6
    out("scores_more", run_jobs(jobs))
    out("scores_years", run_jobs([(s, dict(at=k), dict(y=f"in_{k}")) for k in range(-4, 10)]))              # 5
    out("scores_lot", by_lot(s, rd(ready(s, y), y), y, []))                                                # 4


def homes() -> None:
    study = pd.read_parquet(ROOT / "data" / "interim" / "wide.parquet")
    fresh = pd.read_parquet(PRIVATE / "fresh_real.parquet")
    s, old = sample_new_money(fresh).reset_index(drop=True), sample_new_money(study).reset_index(drop=True)
    kw = dict(y=Y, covs=ADJ)
    a, b = rd(ready(s, Y, ADJ), **kw), rd(ready(old, Y, ADJ), **kw)

    out("checks", checks(fresh))                                                                           # 1
    jobs = [(s, dict(check="window", detail="fresh votes, the study's window"), {**kw, "h": b["h"], "b": b["b"]}),              # 2
            (old, dict(check="window", detail="the study, the window of the fresh votes"), {**kw, "h": a["h"], "b": a["b"]})]
    has = s[s[Y].notna()]
    for name in has["source"].value_counts().index:                                                        # 3
        jobs.append((s[s["source"].ne(name)], dict(check="without one list", detail=name), kw))
    d = ready(s, Y, ADJ)
    pull = influence(d, Y, a["h"], covs=ADJ)[1].abs().sort_values(ascending=False)
    jobs.append((s[~s["gov_id"].isin(pull.index[:TOP_PLACES])], dict(check="without the places that move it most", detail=f"{TOP_PLACES} places"), kw))
    jobs.append((s, dict(check="other yardstick", detail="the county's other places taken into account"), dict(y=Y, covs=near(3))))     # 4
    out("more", run_jobs(jobs))
    out("yardsticks", measures_of_value(fresh))
    out("years", event_study(fresh).query("series == 'Home values'"))                                      # 6
    near_the_line = lambda x: x[x["margin"].abs().le(30) & x[[Y, *ADJ]].notna().all(axis=1)].reset_index(drop=True)
    o, n = near_the_line(old), near_the_line(s)                                                            # 7
    rows = []
    for label, use in (("states, kinds, years and sizes", ("where", "kind", "years", "size")), ("states alone", ("where",)), ("kinds, years and sizes", ("kind", "years", "size"))):
        w, mix = same_mix(o, n, use)
        x = o.assign(w=w)[w.gt(0).to_numpy()]                              # straight to rd(): run_jobs() would put the usual weights back
        rows.append(dict(check="the study's votes with the mix of the fresh ones", detail=label, worth=float(w.sum() ** 2 / (w ** 2).sum()), **rd(x, **kw)))
        if len(use) == 4:
            out("mix", mix)
    out("same_mix", pd.DataFrame(rows))
    out("lot", by_lot(s, a))                                                                               # 5
    votes = influence(d.assign(vote=s.loc[d.index, "vote_id"]) if "vote_id" not in d else d, Y, a["h"], covs=ADJ, cluster="vote" if "vote_id" not in d else "vote_id", degree=1)[1]    # 8
    top = votes.abs().sort_values(ascending=False).head(TOP_VOTES).index
    keep = ["vote_id", "source", "source_ref", "date", "state", "gov_name", "gov_type", "gov_id", "title", "yes", "no", "yes_share", "threshold", "margin", "passed", "hv_source", "hv_trend", Y]
    t = s.set_index("vote_id", drop=False).loc[top, [c for c in keep if c in s]].assign(pull=votes[top].to_numpy())
    t.to_csv(PRIVATE / "why_votes.csv", index=False)


if __name__ == "__main__":
    for part in sys.argv[1:] or ["homes", "scores"]:
        {"homes": homes, "scores": after_school_bonds}[part]()
