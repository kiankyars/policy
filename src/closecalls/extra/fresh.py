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
from scipy.stats import binomtest, norm

from .. import repairs
from ..added import BONDS
from ..after_a_loss import YEARS as TRY_YEARS, second_try
from ..analysis import ADJ, HEADLINES, POWER, RESULTS, ready, run_jobs, sample_new_money
from ..geo import ROOT, load_govs
from ..outcomes_wide import budgets, growth, home_values, traits
from ..panel import load_votes
from ..purpose import lowers_tax
from ..rd import government_day_weights, influence, rd, scramble
from ..school_tests import FIGURES, tests as school_tests
from ..screen import RARE, expected_split, one_per_day, screen
from .common import PRIVATE, PUBLIC
from .fair import five_tests, settle
from .sources import BY_TOWN, RANK

OUT = RESULTS / "extra"
WEEK, TYPO, SHARES = 7, 45, 3.0                  # days between two records of one vote; days a mistyped date may be off; points
ONE_VOTE = 1000, 100                             # ballots and days: the same two counts under any name are one vote
CLOSE, UNLIKELY = 5.0, 0.01                      # the test for missing defeats: points from the line; how rarely chance may do it
SMALL, PER_PUPIL = 10.0, 6.5                     # dollars per resident; residents per pupil, for school districts
GAP = "gap: fresh less study"
OLD_TOO = "all taxes and bonds, renewals too"


# ------------------------------------------------------------------ which votes are fresh
def load_extra(folders=(PUBLIC, PRIVATE)) -> pd.DataFrame:
    """Every extra list, with the study's own rules for labels that follow from the wording."""
    files = [f for folder in folders for f in sorted(folder.glob("*.csv.gz")) if ".rejected." not in f.name]
    v = pd.concat([pd.read_csv(f, parse_dates=["date"], low_memory=False, dtype={"gov_id": str, "county": str, "covers": str}) for f in files], ignore_index=True)
    v["title"], v["year"], v["lowers"] = v["title"].fillna(""), v["date"].dt.year, False
    money = v["is_money"].astype(bool)
    v.loc[money, "lowers"] = v.loc[money, "title"].map(lowers_tax).astype(bool)
    return repairs.relabel(v)


def shows_defeats(v: pd.DataFrame, study: pd.DataFrame) -> tuple[pd.Series, pd.DataFrame]:
    """The plan's first rule: a list enters only if it shows defeats as well as wins. Looks at vote counts only.

    The study's screen looks at small cells, and a short list has too few votes in each to give itself away. So every county in a list is
    held against the rest of its list, and then every list as a whole against the study's own votes. A record is set aside if its defeats are less than a
    third of what is usual for such questions, or if its close votes are split too unevenly, and chance would do that less than once in 100 tries.
    """
    sort = lambda d: d["is_money"].astype(bool).map({True: "money", False: "other"}) + d["new_or_renewal"].eq("renewal").map({True: ", renewal", False: ""})
    lost = lambda d: ~d["passed"].astype(bool)
    good = study[study["usable"]]
    usual = lost(good).groupby(sort(good)).mean()
    sound, log = pd.Series(True, index=v.index), []

    def judge(name, unit, g, expect, split) -> bool:
        near = one_per_day(g[g["margin"].abs() < CLOSE])
        k, won, n = int(lost(g).sum()), int(near["passed"].sum()), len(near)
        rare = k / len(g) < RARE * expect and binomtest(k, len(g), expect, alternative="less").pvalue < UNLIKELY
        p = binomtest(won, n, split).pvalue if n else np.nan
        verdict = "set aside: hardly any defeats" if rare else "set aside: close votes split too unevenly" if p < UNLIKELY else "shows its defeats"
        log.append(dict(source=name, record=unit, measures=len(g), lost=k, usual=round(expect, 3), close_days=n, close_passed=won, expected=round(split, 3), p=p, verdict=verdict))
        return not verdict.startswith("set aside")

    for name, d in v.groupby("source"):
        here, split = lost(d).groupby(sort(d)).mean(), expected_split(one_per_day(d)["margin"], CLOSE)
        for county, g in d[d["covers"].ne("all")].groupby("covers"):
            sound[g.index] = judge(name, county, g, float(sort(g).map(here).mean()), split)
        rest = d[sound[d.index]]
        if not len(rest) or not judge(name, "whole list", rest, float(sort(rest).map(usual).mean()), split):
            sound[d.index] = False
    return sound, pd.DataFrame(log)


def one_copy(v: pd.DataFrame, sound: pd.Series | None = None) -> pd.DataFrame:
    """Leave one copy of a vote that two extra lists hold, by the study's own signs of a copy, and by the ranks fixed in sources.py.

    As in the study, a copy from a part of a list that fails the screen gives way to one that passes (`sound`), and what the kept copy does not
    know (new or renewed, what for, how much) is taken from the one that goes.
    """
    x = v[["vote_id", "source", "gov_id", "date", "yes", "no", "yes_share", "is_money"]].assign(rank=v["source"].map(RANK))
    if x["rank"].isna().any():
        raise ValueError(f"no rank for {sorted(x.loc[x['rank'].isna(), 'source'].unique())}")
    if sound is not None:
        x["rank"] += np.where(sound.reindex(x.index), 0, 100)
    m = x.merge(x, on=["gov_id", "is_money"], suffixes=("", "_s"))
    m = m[(m["source"] != m["source_s"]) & ((m["rank_s"] < m["rank"]) | ((m["rank_s"] == m["rank"]) & (m["source_s"] < m["source"])))]
    apart, off = (m["date"] - m["date_s"]).dt.days.abs(), (m["yes_share"] - m["yes_share_s"]).abs()
    exact = m["yes"].eq(m["yes_s"]) & m["no"].eq(m["no_s"])
    m = m.assign(off=off, exact=exact)[((apart <= WEEK) & (off < SHARES)) | ((apart <= TYPO) & exact)]
    gone, taken, fill = set(), set(), []
    for r in m.sort_values(["exact", "off", "vote_id", "vote_id_s"], ascending=[False, True, True, True]).itertuples():
        if r.vote_id in gone or r.vote_id_s in gone or (r.vote_id_s, r.source) in taken:
            continue
        gone.add(r.vote_id)
        taken.add((r.vote_id_s, r.source))
        fill.append((r.vote_id_s, r.vote_id))
    if fill:
        v, at = v.copy(), pd.Series(v.index, index=v["vote_id"])
        for keep, lost in ((at[a], at[b]) for a, b in fill):
            for col in ("new_or_renewal", "purpose"):
                if v.at[keep, col] == "unknown" and v.at[lost, col] != "unknown":
                    v.at[keep, col] = v.at[lost, col]
            if pd.isna(v.at[keep, "amount"]) and pd.notna(v.at[lost, "amount"]):
                v.at[keep, "amount"], v.at[keep, "amount_kind"] = v.at[lost, "amount"], v.at[lost, "amount_kind"]
    return v[~v["vote_id"].isin(gone)]


def may_be_known(v: pd.DataFrame, study: pd.DataFrame) -> pd.Series:
    """Questions that the study may have: a money question of the same government within a week of one of the study's, or the same counts within 45 days.
    Lists can also give a vote to another place or a date that is months off: 1,000 ballots or more, split alike in the same state within 100 days, are one vote."""
    names = ["vote_id", "state", "gov_id", "date", "yes", "no", "is_money"]
    old = study.loc[study["gov_id"].notna(), names[1:]].assign(is_money=lambda d: d["is_money"].astype(bool))
    apart = lambda m: (m["date"] - m["date_s"]).dt.days.abs()
    m = v[names].merge(old, on="gov_id", suffixes=("", "_s"))
    same_week = m["is_money"].astype(bool) & m["is_money_s"] & (apart(m) <= WEEK)
    same_counts = m["yes"].eq(m["yes_s"]) & m["no"].eq(m["no_s"]) & (apart(m) <= TYPO)
    x = v.loc[v["yes"] + v["no"] >= ONE_VOTE[0], names].merge(old, on=["state", "yes", "no"], suffixes=("", "_s"))
    return v["vote_id"].isin({*m.loc[same_week | same_counts, "vote_id"], *x.loc[apart(x) <= ONE_VOTE[1], "vote_id"]})


def too_small(v: pd.DataFrame) -> pd.Series:
    """Taxes and bonds of less than $10 per resident. New Hampshire's towns vote each year on sums as small as $5,000 for fireworks. No such sum can
    move home values, and the study's own lists hold hardly any (1 in 100 bonds, 4 in 100 taxes with a known sum)."""
    g = load_govs().drop_duplicates("gov_id").set_index("gov_id")
    people = v["gov_id"].map(g["population"] * np.where(g["kind"].eq("school_district"), PER_PUPIL, 1.0))
    return v["is_money"].astype(bool) & v["amount_kind"].isin(["principal", "annual_levy"]) & (v["amount"].astype(float) < SMALL * people)


def fresh_votes() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(votes, which records show their defeats, what the fairness screen did, how many questions each step left by list)"""
    v = load_extra()
    steps = {"in the list": v}
    v = v[v["gov_id"].notna() & ~v["gov_id"].astype(str).str.startswith("X") & v["gov_type"].ne("special_district")]
    steps["of a city, town, county or school district that we can identify"] = v
    sound, records = shows_defeats(v, pd.read_parquet(ROOT / "data" / "interim" / "wide.parquet", columns=["usable", "is_money", "new_or_renewal", "passed"]))
    steps["from a record that shows its defeats"] = v = v[sound]
    steps["one copy of each"] = v = one_copy(v, screen(v)[0]["usable"])
    steps["not in the study"] = v = v[~may_be_known(v, load_votes())]
    v, log = screen(v)
    v = v[~repairs.zone_only(v) & ~too_small(v)].copy()
    v["w"] = government_day_weights(v)
    steps["new taxes and bonds, large enough, that pass the fairness screen"] = s = sample_new_money(v)
    steps["of these, within five points"] = s[s["margin"].abs() < 5]
    count = pd.DataFrame({k: d["source"].value_counts() for k, d in steps.items()}).fillna(0).astype(int)
    return v, records, log, count.rename_axis("source").reset_index()


def with_outcomes(fresh: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(study, fresh) with outcomes. The fresh votes go through the study's functions together with the study's, so that extreme values are pulled in at
    the same limits. The study's own rows stay as they are, so that its numbers here are the published ones."""
    study = pd.read_parquet(ROOT / "data" / "interim" / "wide.parquet")
    names = [c for c in study.columns if c in fresh.columns]
    both = pd.concat([study[names].assign(fresh=False), fresh[names].assign(fresh=True)], ignore_index=True)
    both.loc[both["gov_type"].eq("school_district"), "purpose"] = "schools"
    cols = {}
    for part in (home_values, budgets, growth, traits):
        cols.update(part(both))
    both = pd.concat([both, pd.DataFrame(cols, index=both.index)], axis=1)
    old = both[~both["fresh"]].reset_index(drop=True)
    if not np.allclose(old["hv_3"], study["hv_3"].reset_index(drop=True), equal_nan=True):
        raise ValueError("the study's own home values came out differently")
    return study.reset_index(drop=True), both[both["fresh"]].reset_index(drop=True)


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


def with_renewals(v: pd.DataFrame) -> pd.DataFrame:
    """New and old taxes and bonds alike. That a question renews an old tax is sometimes learned only after the vote. Here no such label matters."""
    return v[v["usable"] & v["is_money"] & v["mechanism"].ne("budget") & ~v["lowers"]]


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
    samples = {"fresh": with_renewals(fresh), "study": with_renewals(study), "together": with_renewals(pd.concat([study, fresh], ignore_index=True))}
    jobs += [(s, dict(what=OLD_TOO, sample=name, spec="home values, 3 years"), dict(y="hv_3", covs=ADJ)) for name, s in samples.items()]
    rows.append(dict(what=OLD_TOO, sample=GAP, spec="home values, 3 years", **gap(samples["fresh"], samples["study"], "hv_3", ADJ)))
    return pd.concat([run_jobs(jobs), pd.DataFrame(rows)], ignore_index=True)


def by_part(fresh: pd.DataFrame, **window) -> pd.DataFrame:
    """The deciding number by list, kind of place and kind of measure. For the curious: too few votes to decide anything. Each part chooses its own window unless one (h and b) is given."""
    s = sample_new_money(fresh)
    cuts = [(col, g, s[s[col].eq(g)]) for col in ("source", "state", "gov_type") for g in s[col].value_counts().index]
    bond = s["mechanism"].isin(BONDS)
    new = s["new_or_renewal"].eq("new")
    cuts += [("kind", "bonds", s[bond]), ("kind", "taxes", s[~bond]), ("label", "known to be new", s[new]), ("label", "not known whether new or renewed", s[~new])]
    return run_jobs([(d, dict(by=by, group=g), dict(y="hv_3", covs=ADJ, **window)) for by, g, d in cuts])


def watched(lost: pd.DataFrame, every: pd.DataFrame) -> pd.Series:
    """Would we have seen a second try? Yes, if the same record (a county's reports; else the whole list) goes on for three more years. Lists read from the
    yearly reports of single towns need that town's report for each of the three."""
    town = every["source"].isin(BY_TOWN)
    key = every["source"] + " " + np.where(town, every["gov_id"], every["covers"])
    key_of, last = pd.Series(key.to_numpy(), index=every["vote_id"]), every.groupby(key)["date"].max()
    years = every.assign(y=every["date"].dt.year).groupby(key)["y"].agg(set)
    k = lost["vote_id"].map(key_of)
    goes_on = lost["date"] <= k.map(last) - pd.DateOffset(years=TRY_YEARS)
    each_year = [{d.year + i for i in range(1, TRY_YEARS + 1)} <= years[u] for u, d in zip(k, lost["date"])]
    return goes_on & (np.array(each_year, bool) | ~lost["vote_id"].map(pd.Series(town.to_numpy(), index=every["vote_id"])).astype(bool))


def after_a_loss(study: pd.DataFrame, fresh: pd.DataFrame, every: pd.DataFrame) -> pd.DataFrame:
    """Fresh taxes and bonds that lost by less than five points: how many were followed by a win for the same purpose within three years.
    Later votes come from old and fresh lists alike. `every` holds all questions of the extra lists: it tells how long a record goes on."""
    names = [c for c in study.columns if c in fresh.columns]
    t = second_try(pd.concat([study[names], fresh[names]], ignore_index=True))
    t = t[t["vote_id"].isin(fresh["vote_id"])]
    t, lost = t[watched(t, every)], sample_new_money(fresh)
    lost, rows = lost[lost["margin"].between(-5, 0, inclusive="neither")], []
    for who, pick in (("all", lambda d: d), ("school districts", lambda d: d[d["gov_type"].eq("school_district")]), ("cities, towns and counties", lambda d: d[d["gov_type"].ne("school_district")])):
        g = pick(t)
        rows.append(dict(places=who, all_lost=len(pick(lost)), lost=len(g), asked_again=g["asked"].mean(), won_within_3_years=g["won_later"].mean(),
                         next_tries=int(g["asked"].sum()), next_tries_won=g.loc[g["asked"], "passed_next"].astype(bool).mean()))
    return pd.DataFrame(rows)


def hush(t: pd.DataFrame, lists=None) -> pd.DataFrame:
    """Leaves out who won in small groups from lists that may not be passed on. There a count of one or two votes would give single votes away."""
    lists = {f.name.split(".")[0] for f in PRIVATE.glob("*.csv.gz")} if lists is None else lists
    t, ours = t.copy(), t["source"].isin(lists)
    for won, of in (("lost", "measures"), ("close_passed", "close_days"), ("p", "close_days")):
        if won in t:
            t[won] = t[won].mask(ours & t[of].between(1, 4))
    return t


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--unblind", action="store_true")
    a = ap.parse_args(argv)
    folder = OUT / ("real" if a.unblind else "blind")
    folder.mkdir(parents=True, exist_ok=True)

    def out(name, t):
        t.to_csv(folder / f"{name}.csv", index=False)
        print(f"\n== {name}\n{t.round(4).to_string(max_colwidth=50)}")

    votes, records, log, count = fresh_votes()
    out("fresh_count", count)
    hush(records).to_csv(folder / "fresh_records.csv", index=False)
    hush(log[log["measures"].gt(0)]).to_csv(folder / "fresh_screen.csv", index=False)
    study, fresh = with_outcomes(votes)
    if not a.unblind:
        fresh = scramble(fresh).drop(columns=[c for c in ("yes", "no", "yes_share") if c in fresh])        # the counts would give the real result away
        fresh["passed"] = fresh["margin"] >= 0
    fresh.to_parquet(PRIVATE / f"fresh_{folder.name}.parquet", index=False)
    out("fresh_numbers", numbers(study, fresh))
    out("fresh_tests", five_tests(fresh, HEADLINES[:1]))
    s = sample_new_money(fresh)
    bonds = s[s["gov_type"].eq("school_district") & s["mechanism"].isin(BONDS)]
    out("fresh_school_tests", settle(school_tests(bonds), {name: bonds[bonds[y].notna()] for name, y in FIGURES}, "figure"))
    out("fresh_parts", by_part(fresh))
    out("fresh_after_a_loss", after_a_loss(study, fresh, load_extra()))


if __name__ == "__main__":
    main()
