"""The study's main test once more, on votes that played no part in it.

    python -m closecalls.extra.fresh             margins of the fresh votes scrambled: tries the code, shows how small an effect can be seen
    python -m closecalls.extra.fresh --unblind   the real votes

The plan is section 1 of docs/extra_sources_plan.md, written before any of these votes was collected. The study's own votes and
numbers are read here and never changed. Results go to data/results/extra/blind or data/results/extra/real.
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd
from scipy.stats import norm

from .. import repairs
from ..added import BONDS
from ..after_a_loss import YEARS as TRY_YEARS, second_try
from ..analysis import ADJ, HEADLINES, POWER, RESULTS, credibility, ready, run_jobs, sample_new_money
from ..geo import ROOT
from ..outcomes_wide import budgets, home_values, traits
from ..panel import load_votes
from ..purpose import lowers_tax
from ..rd import government_day_weights, influence, rd, scramble
from ..school_tests import tests as school_tests
from ..screen import screen
from .common import PRIVATE, PUBLIC
from .sources import RANK

OUT = RESULTS / "extra"
WEEK, TYPO, SHARES = 7, 45, 3.0                  # days between two records of one vote; days a mistyped date may be off; points
GAP = "gap: fresh less study"


# ------------------------------------------------------------------ which votes are fresh
def load_extra(folders=(PUBLIC, PRIVATE)) -> pd.DataFrame:
    """Every extra list, with the study's own rules for labels that follow from the wording."""
    files = [f for folder in folders for f in sorted(folder.glob("*.csv.gz")) if ".rejected." not in f.name]
    v = pd.concat([pd.read_csv(f, parse_dates=["date"], low_memory=False, dtype={"gov_id": str, "county": str, "covers": str}) for f in files], ignore_index=True)
    v["title"], v["year"], v["lowers"] = v["title"].fillna(""), v["date"].dt.year, False
    money = v["is_money"].astype(bool)
    v.loc[money, "lowers"] = v.loc[money, "title"].map(lowers_tax).astype(bool)
    return repairs.relabel(v)


def one_copy(v: pd.DataFrame) -> pd.DataFrame:
    """Leave one copy of a vote that two extra lists hold, by the study's own signs of a copy, and by the ranks fixed in sources.py."""
    x = v[["vote_id", "source", "gov_id", "date", "yes", "no", "yes_share", "is_money"]].assign(rank=v["source"].map(RANK))
    if x["rank"].isna().any():
        raise ValueError(f"no rank for {sorted(x.loc[x['rank'].isna(), 'source'].unique())}")
    m = x.merge(x, on=["gov_id", "is_money"], suffixes=("", "_s"))
    m = m[(m["source"] != m["source_s"]) & ((m["rank_s"] < m["rank"]) | ((m["rank_s"] == m["rank"]) & (m["source_s"] < m["source"])))]
    apart, off = (m["date"] - m["date_s"]).dt.days.abs(), (m["yes_share"] - m["yes_share_s"]).abs()
    exact = m["yes"].eq(m["yes_s"]) & m["no"].eq(m["no_s"])
    m = m.assign(off=off, exact=exact)[((apart <= WEEK) & (off < SHARES)) | ((apart <= TYPO) & exact)]
    gone, taken = set(), set()
    for r in m.sort_values(["exact", "off", "vote_id", "vote_id_s"], ascending=[False, True, True, True]).itertuples():
        if r.vote_id in gone or r.vote_id_s in gone or (r.vote_id_s, r.source) in taken:
            continue
        gone.add(r.vote_id)
        taken.add((r.vote_id_s, r.source))
    return v[~v["vote_id"].isin(gone)]


def may_be_known(v: pd.DataFrame, study: pd.DataFrame) -> pd.Series:
    """Questions that the study may have: a money question of the same government within a week of one of the study's, or the same counts within 45 days."""
    old = study.loc[study["gov_id"].notna(), ["gov_id", "date", "yes", "no", "is_money"]].assign(is_money=lambda d: d["is_money"].astype(bool))
    m = v[["vote_id", "gov_id", "date", "yes", "no", "is_money"]].merge(old, on="gov_id", suffixes=("", "_s"))
    apart = (m["date"] - m["date_s"]).dt.days.abs()
    same_week = m["is_money"].astype(bool) & m["is_money_s"] & (apart <= WEEK)
    same_counts = m["yes"].eq(m["yes_s"]) & m["no"].eq(m["no_s"]) & (apart <= TYPO)
    return v["vote_id"].isin(m.loc[same_week | same_counts, "vote_id"])


def fresh_votes() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(votes, what the fairness screen did, how many questions each step left by list)"""
    v = load_extra()
    steps = {"in the list": v}
    v = v[v["gov_id"].notna() & ~v["gov_id"].astype(str).str.startswith("X") & v["gov_type"].ne("special_district")]
    steps["of a city, town, county or school district that we can identify"] = v
    steps["one copy of each"] = v = one_copy(v)
    steps["not in the study"] = v = v[~may_be_known(v, load_votes())]
    v, log = screen(v)
    v = v[~repairs.zone_only(v)].copy()
    v["w"] = government_day_weights(v)
    steps["new taxes and bonds that pass the fairness screen"] = s = sample_new_money(v)
    steps["of these, within five points"] = s[s["margin"].abs() < 5]
    count = pd.DataFrame({k: d["source"].value_counts() for k, d in steps.items()}).fillna(0).astype(int)
    return v, log, count.rename_axis("source").reset_index()


def with_outcomes(fresh: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(study, fresh) with outcomes. Both go through the study's functions in one table, so that extreme values are pulled in at the same limits."""
    study = pd.read_parquet(ROOT / "data" / "interim" / "wide.parquet")
    names = [c for c in study.columns if c in fresh.columns]
    both = pd.concat([study[names].assign(fresh=False), fresh[names].assign(fresh=True)], ignore_index=True)
    both.loc[both["gov_type"].eq("school_district"), "purpose"] = "schools"
    cols = {}
    for part in (home_values, budgets, traits):
        cols.update(part(both))
    both = pd.concat([both, pd.DataFrame(cols, index=both.index)], axis=1)
    old = both[~both["fresh"]].reset_index(drop=True)
    if not np.allclose(old["hv_3"], study["hv_3"].reset_index(drop=True), equal_nan=True):
        raise ValueError("the study's own home values came out differently")
    return old, both[both["fresh"]].reset_index(drop=True)


# ------------------------------------------------------------------ the numbers
def gap(a: pd.DataFrame, b: pd.DataFrame, y: str, covs) -> dict:
    """The jump in `a` less the jump in `b`, with an interval that allows for governments found in both."""
    a, b = ready(a, y, covs), ready(b, y, covs)
    ra, rb = rd(a, y, covs=covs), rd(b, y, covs=covs)
    if not (np.isfinite(ra["est"]) and np.isfinite(rb["est"])):
        return dict(y=y, est=np.nan, lo=np.nan, hi=np.nan, p=np.nan, se=np.nan)
    shares = pd.concat([influence(d, y, r["h"], covs=covs)[1] for d, r in ((a, ra), (b, rb))], axis=1).fillna(0)
    go_together = float((shares.iloc[:, 0] * shares.iloc[:, 1]).sum() / np.sqrt((shares ** 2).sum().prod()))      # correlation through places in both
    se = float(np.sqrt(max(0.0, ra["se"] ** 2 + rb["se"] ** 2 - 2 * go_together * ra["se"] * rb["se"])))
    middle = (ra["lo"] + ra["hi"]) / 2 - (rb["lo"] + rb["hi"]) / 2                   # like rd(): the interval belongs to the corrected estimate
    return dict(y=y, est=ra["est"] - rb["est"], lo=middle - 1.96 * se, hi=middle + 1.96 * se, p=float(2 * norm.sf(abs(middle) / se)) if se else np.nan, se=se, go_together=go_together,
                eff_left=ra["eff_left"], eff_right=ra["eff_right"], smallest_detectable=POWER * se)


def numbers(study: pd.DataFrame, fresh: pd.DataFrame) -> pd.DataFrame:
    old, new = sample_new_money(study), sample_new_money(fresh)
    both = pd.concat([old, new], ignore_index=True)
    bonds = lambda s: s[s["gov_type"].eq("school_district") & s["mechanism"].isin(BONDS)]
    rows, jobs = [], []
    for what, pick in (("all new taxes and bonds", lambda s: s), ("school bonds", bonds)):
        samples = {"fresh": pick(new), "study": pick(old), "together": pick(both)}
        for name, s in samples.items():
            tag = dict(what=what, sample=name)
            jobs += [(s, dict(**tag, spec="home values, 3 years"), dict(y="hv_3", covs=ADJ)),
                     (s, dict(**tag, spec="home values, 3 years, not adjusted"), dict(y="hv_3")),
                     (s, dict(**tag, spec="home values, 3 years before (should be zero)"), dict(y="hv_-3")),
                     (s, dict(**tag, spec="home values, 5 years"), dict(y="hv_5", covs=ADJ)),
                     (s, dict(**tag, spec="home values, 8 years"), dict(y="hv_8", covs=ADJ))]
            if what == "school bonds":
                jobs += [(s, dict(**tag, spec=f"building, year {k}"), dict(y=f"sch_capital_y{k}")) for k in (1, 2)]
        for spec, y, covs in (("home values, 3 years", "hv_3", ADJ), ("building, year 1", "sch_capital_y1", []), ("building, year 2", "sch_capital_y2", [])):
            if spec.startswith("home") or what == "school bonds":
                rows.append(dict(what=what, sample=GAP, spec=spec, **gap(samples["fresh"], samples["study"], y, covs)))
    return pd.concat([run_jobs(jobs), pd.DataFrame(rows)], ignore_index=True)


def by_part(fresh: pd.DataFrame) -> pd.DataFrame:
    """The deciding number by list, kind of place and kind of measure. For the curious: too few votes to decide anything."""
    s = sample_new_money(fresh)
    cuts = [(col, g, s[s[col].eq(g)]) for col in ("source", "state", "gov_type") for g in s[col].value_counts().index]
    bond = s["mechanism"].isin(BONDS)
    new = s["new_or_renewal"].eq("new")
    cuts += [("kind", "bonds", s[bond]), ("kind", "taxes", s[~bond]), ("label", "known to be new", s[new]), ("label", "not known whether new or renewed", s[~new])]
    return run_jobs([(d, dict(by=by, group=g), dict(y="hv_3", covs=ADJ)) for by, g, d in cuts])


def after_a_loss(study: pd.DataFrame, fresh: pd.DataFrame) -> pd.DataFrame:
    """Fresh taxes and bonds that lost by less than five points: how many were followed by a win for the same purpose within three years.
    Later votes come from old and fresh lists alike. A list that ends too early to show three more years is left out."""
    names = [c for c in study.columns if c in fresh.columns]
    t = second_try(pd.concat([study[names], fresh[names]], ignore_index=True))
    source = fresh.set_index("vote_id")["source"]
    t = t[t["vote_id"].isin(source.index)].assign(source=lambda d: d["vote_id"].map(source))
    ends = fresh.groupby("source")["date"].max() - pd.DateOffset(years=TRY_YEARS)
    t = t[t["date"] <= t["source"].map(ends)]
    school = t["gov_type"].eq("school_district")
    rows = []
    for who, g in (("all", t), ("school districts", t[school]), ("cities, towns and counties", t[~school])):
        rows.append(dict(places=who, lost=len(g), asked_again=g["asked"].mean(), won_within_3_years=g["won_later"].mean(),
                         next_tries=int(g["asked"].sum()), next_tries_won=g.loc[g["asked"], "passed_next"].astype(bool).mean()))
    return pd.DataFrame(rows)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--unblind", action="store_true")
    a = ap.parse_args(argv)
    folder = OUT / ("real" if a.unblind else "blind")
    folder.mkdir(parents=True, exist_ok=True)

    def out(name, t):
        t.to_csv(folder / f"{name}.csv", index=False)
        print(f"\n== {name}\n{t.round(4).to_string(max_colwidth=50)}")

    votes, log, count = fresh_votes()
    out("fresh_count", count)
    log.to_csv(folder / "fresh_screen.csv", index=False)
    study, fresh = with_outcomes(votes)
    if not a.unblind:
        fresh = scramble(fresh)
        fresh["passed"] = fresh["margin"] >= 0
    fresh.to_parquet(PRIVATE / f"fresh_{folder.name}.parquet", index=False)
    out("fresh_numbers", numbers(study, fresh))
    out("fresh_tests", credibility(fresh, HEADLINES[:1]))
    s = sample_new_money(fresh)
    out("fresh_school_tests", school_tests(s[s["gov_type"].eq("school_district") & s["mechanism"].isin(BONDS)]))
    out("fresh_parts", by_part(fresh))
    out("fresh_after_a_loss", after_a_loss(study, fresh))


if __name__ == "__main__":
    main()
