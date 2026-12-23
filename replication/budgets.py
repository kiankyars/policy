#!/usr/bin/env python3
"""Close Calls, public money: does a narrow yes change the budget? An independent replication of first_stage.csv and
first_stage_by_year.csv, written from docs/deviations.md (final definitions, 23 December 2026).

    python3 budgets.py --wide VOTES.parquet --out ESTIMATES.csv [--save-outcomes OUTCOMES.parquet]

Reads only vote columns from --wide (never its outcome columns), the budget panels from --panels and the kinds of governments from
--govs, and does the rest itself. It does not import the study's code. Nothing here is random.

Outcome    100 * (mean of x after the vote - mean of x before) / (mean of total spending before), in constant dollars. The average
           of the same quantity over all places of the same kind and state and the same event year is taken off (at least 8 places;
           values pulled in to the 1st and 99th percentiles of their own cell). Townships are a kind of their own except in New
           England. Over all votes, the result is pulled in to its 1st and 99th percentiles.
Event year School districts: the school year (named by its autumn) in which the vote fell. Others: the budget year (named by the
           calendar year in which the books close) in which the vote fell; the closing month is that of the place's record nearest
           to the vote.
Windows    Schools, NY, PA, CA: years -3..-1 and +1..+3, two values each; school borrowing 0..+3, three values. MA: one value
           before, two after. Census: -5..-1 and +1..+5, one value each. town_* takes the state's own accounts where they give a
           value, else the Census; any_* takes the school series for school districts and town_* for the rest.
Left out   Records marked suspect or with an unsure closing month; Census tax figures whose share of spending is under a tenth of
           what it was within six years before and within six years after; school years whose running costs are under a quarter of
           the neighboring years'; charter operators.
           No budget outcome at all for Iowa's county-wide school sales taxes and New York's library votes of school districts;
           none from the state accounts for Massachusetts Community Preservation votes.
Sample     New money: usable, is_money, mechanism not "budget", new_or_renewal not "renewal", not lowers, |margin| <= 30.
Estimate   rdrobust: local linear, triangular kernel, mserd bandwidth, clustered by gov_id. Questions of one government on one day
           share a weight of one. Reported: conventional estimate; robust bias-corrected standard error, interval and p-value.
           Nothing is estimated with fewer than 40 votes on a side, or fewer than 30 on a side inside the bandwidth.

Rows with variant = "as defined" follow the study. A school tax total is missing if an absent item was worth over a tenth of the tax in
the neighboring years and the total falls short by a tenth. A second variant is the checker's:
  pulled in at 0.2%        extremes pulled in to the 0.2nd and 99.8th percentiles instead of the 1st and 99th. The 1% rule caps about 3 in
                           100 school-bond votes at the top and almost none at the bottom, which hides part of a true effect.
"""
import argparse
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from rdrobust import rdrobust

ROOT = Path(__file__).resolve().parents[1]
VOTE_COLUMNS = ["vote_id", "source", "state", "date", "gov_id", "gov_type", "title", "mechanism", "new_or_renewal", "is_money", "lowers", "usable", "margin"]
SCHOOL = dict(tax="tax", spend="exp_total", current="exp_current", capital="exp_capital", debt="debt_end", state_aid="rev_state")
TOWN = dict(tax="taxes_total", spend="exp_total", capital="exp_capital", debt="debt_outstanding")
MASS = dict(tax="levy_total", spend="exp_total", debt="debt_outstanding")
NAMES = dict(tax="Local tax revenue", spend="Total spending", current="Running costs", capital="Building and equipment",
             borrowed="New borrowing", debt="Debt outstanding", state_aid="State aid")
LOCAL_TAXES = ["rev_property_tax", "rev_local_or_state", "rev_parent_government", "rev_sales_tax", "rev_utility_tax", "rev_income_tax", "rev_other_tax"]
NEW_ENGLAND = {"09", "23", "25", "33", "44", "50"}


# ---------------------------------------------------------------- outcomes
def pull_in(x, share=.01):
    """Values beyond the 1st and 99th percentiles (or the given share at each end) are set to those percentiles."""
    return x.clip(x.quantile(share), x.quantile(1 - share), axis=1) if isinstance(x, pd.DataFrame) else x.clip(x.quantile(share), x.quantile(1 - share))


def cells(govs, township):
    """State and kind; townships apart from cities outside New England."""
    g = pd.Index(govs)
    return pd.Index([i[:3] + ("t" if i in township and i[1:3] not in NEW_ENGLAND else "") for i in g])


def window_mean(m, first_year, a, b, need):
    """Mean of matrix columns (years) a..b, missing where fewer than `need` years have a value."""
    cols = [y - first_year for y in range(a, b + 1) if 0 <= y - first_year < m.shape[1]]
    part = m[:, cols]
    n = np.isfinite(part).sum(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(n >= max(need, 1), np.nansum(part, 1) / n, np.nan)


def outcomes(votes, event, panel, year, price, series, prefix, before, after, township, singles=(), least=8, share=.01):
    """One row per vote, one column per outcome. `before` and `after` are (first year, last year, values needed)."""
    p = panel.dropna(subset=[year]).drop_duplicates(["gov_id", year])
    y = p[year].astype(int).to_numpy()
    govs, first = np.sort(p.gov_id.unique()), y.min()
    row, col = np.searchsorted(govs, p.gov_id), y - first
    real = {}
    for name, column in {**series, "spend": series.get("spend", "exp_total")}.items():
        real[name] = np.full((len(govs), y.max() - first + 1), np.nan)
        real[name][row, col] = (p[column] / p[price]).to_numpy(float)
    cell = cells(govs, township)
    windows = {"after": after, **{f"y{k}": (k, k, 1) for k in singles}}
    mine = votes.gov_id.isin(govs) & event.between(first, y.max())       # event years within the panel
    parts = []
    for e in sorted(event[mine].unique()):
        old = {n: window_mean(m, first, e + before[0], e + before[1], before[2]) for n, m in real.items()}
        budget = np.where(old["spend"] > 0, old["spend"], np.nan)
        change = pd.DataFrame({f"{prefix}_{n}_{k}": 100 * (window_mean(real[n], first, e + a, e + b, need) - old[n]) / budget
                               for n in series for k, (a, b, need) in windows.items()}, index=govs)
        by = change.groupby(cell)
        low, high, n = by.quantile(.01), by.quantile(.99), by.count()
        average = change.clip(low.loc[cell].set_index(change.index), high.loc[cell].set_index(change.index)).groupby(cell).mean().where(n >= least)
        v = votes.index[mine & (event == e)]
        parts.append((change - average.loc[cell].to_numpy()).loc[votes.gov_id[v]].set_index(v))
    return pull_in(pd.concat(parts), share).reindex(votes.index)


def closing_month(panel, votes):
    """Month in which the books closed in the place's record nearest to the vote (the earlier record in a tie, December where unknown)."""
    m = votes[["gov_id", "date"]].rename_axis("i").reset_index().merge(panel[["gov_id", "fy_end"]].dropna(), on="gov_id")
    m["gap"] = (m.fy_end - m.date).abs()
    near = m.sort_values(["i", "gap", "fy_end"]).drop_duplicates("i").set_index("i")
    return near.fy_end.dt.month.reindex(votes.index).fillna(12)


def part_years(p, both_sides=False):
    """School years whose running costs are under a quarter of those of the neighboring records. The study's code also drops a
    district's first or last record on the evidence of its one neighbor; with both_sides=True two neighbors are needed."""
    x = p.sort_values(["gov_id", "year"])
    g = x.groupby("gov_id").exp_current
    a, b = g.shift(1), g.shift(-1)
    low = (x.exp_current < .25 * a) & (x.exp_current < .25 * b)
    if not both_sides:
        low |= (x.exp_current < .25 * a) & b.isna() | (x.exp_current < .25 * b) & a.isna()
    return low.reindex(p.index)


def vanishing_tax(p, years=6, least=.1):
    """Tax figures whose share of spending is under a tenth of its largest value in the six years before and in the six after."""
    x = p.loc[p.exp_total > 0, ["gov_id", "fiscal_year", "taxes_total", "exp_total"]]
    x = x.assign(share=x.taxes_total / x.exp_total, fy=x.fiscal_year.astype(int)).dropna(subset=["share"])
    m = x[["gov_id", "fy", "share"]].rename_axis("i").reset_index().merge(x[["gov_id", "fy", "share"]], on="gov_id", suffixes=("", "_o"))
    gap = m.fy_o - m.fy
    before = m[gap.between(-years, -1)].groupby("i").share_o.max()
    after = m[gap.between(1, years)].groupby("i").share_o.max()
    share = x.share
    low = (share < least * before.reindex(x.index)) & (share < least * after.reindex(x.index))
    return low.reindex(p.index, fill_value=False)


def short_totals(s):
    """School years whose tax total lacks an item that was over a tenth of the tax in the years on either side, and falls short of them by a tenth."""
    x = s.sort_values(["gov_id", "year"])
    g, price = x.groupby("gov_id"), x.groupby("gov_id").cpi_u
    beside = lambda c: pd.concat([g[c].shift(k) / price.shift(k) * x.cpi_u for k in (-1, 1)], axis=1).mean(axis=1)
    total, lost = beside("tax"), sum(beside(c).where(x[c].isna(), 0).fillna(0) for c in LOCAL_TAXES)
    return (x.tax.notna() & (lost > .1 * total) & (x.tax < .9 * total)).reindex(s.index)


def build(votes, panels, govs, both_sides=False, least=8, dips=True, parts=True, share=.01, whole_totals=False):
    """All budget outcomes for all votes."""
    read = lambda name: panels[name] if isinstance(panels, dict) else pd.read_parquet(f"{panels}/{name}.parquet")
    township = set(govs.gov_id[govs.kind.eq("township")])
    year, month, state = votes.date.dt.year, votes.date.dt.month, votes.state
    is_school = votes.gov_type.eq("school_district")
    three, single = ((-3, -1, 2), (1, 3, 2)), range(-3, 7)

    s = read("school_finance")
    s = s[~s.charter.fillna(False).astype(bool)]
    if parts:
        s = s[~part_years(s, both_sides)]
    s = s.assign(tax=s[LOCAL_TAXES].sum(axis=1, min_count=1))
    if whole_totals:
        s = s.assign(tax=s.tax.mask(short_totals(s)))
    v = votes[is_school]
    school_year = (year - (month <= 6))[is_school]
    out = [outcomes(v, school_year, s, "year", "cpi_u", SCHOOL, "sch", *three, township, singles=single, least=least, share=share),
           outcomes(v, school_year, s, "year", "cpi_u", dict(borrowed="debt_issued"), "sch", (-3, -1, 2), (0, 3, 3), township, singles=single, least=least, share=share)]

    v = votes[~is_school & state.eq("MA")]
    if len(v):
        out.append(outcomes(v, (year + (month >= 7))[v.index], read("ma_finance"), "fiscal_year", "cpi_u", MASS, "ma", (-3, -1, 1), (1, 3, 2), township, singles=single, least=least, share=share))
        surcharge = votes.title.fillna("").str.lower().str.contains("community preservation") & state.eq("MA")
        out[-1] = out[-1].where(~surcharge[out[-1].index])
    for name, prefix, where in [("local_finance_ny", "ny", state.eq("NY")), ("local_finance_pa", "pa", state.eq("PA")),
                                ("local_finance_ca", "ca", state.eq("CA")), ("local_finance", "cog", state.notna())]:
        p = read(name)
        p = p[p.fiscal_year.notna() & ~p.suspect.fillna(False).astype(bool)]
        windows = three
        if prefix == "cog":
            p, windows = p[p.fy_end_sure.fillna(False).astype(bool) & p.exp_total.notna()].drop_duplicates(["gov_id", "fiscal_year"]), ((-5, -1, 1), (1, 5, 1))
            if dips:
                p = p.assign(taxes_total=p.taxes_total.mask(vanishing_tax(p)))
        v = votes[~is_school & where]
        if not len(v):
            continue
        series = {k: c for k, c in TOWN.items() if c in p}
        out.append(outcomes(v, (year + (month > closing_month(p, votes)))[v.index], p, "fiscal_year", "cpi_u_fiscal_year", series, prefix, *windows, township, least=least, share=share))

    d = pd.concat(out, axis=1).reindex(votes.index)
    title = votes.title.fillna("").str.lower()
    other_body = votes.source.eq("ia_doe") & votes.gov_type.eq("county") | state.eq("NY") & is_school & title.str.contains("librar")
    d = d.where(~other_body)
    for n in TOWN:
        d[f"town_{n}_after"] = d[[c for c in (f"{k}_{n}_after" for k in ("ma", "ny", "pa", "ca", "cog")) if c in d]].bfill(axis=1).iloc[:, 0]
        d[f"any_{n}_after"] = d[f"sch_{n}_after"].where(is_school, d[f"town_{n}_after"])
    return pd.concat([d, pupils(votes, school_year, read("school_enrollment"), township).where(~other_body)], axis=1)


def pupils(votes, school_year, e, township):
    """Pupils: change in log enrolment from the year before the vote, only where the count means the same thing in both years. Pupils per
    teacher: mean of years 1 to 3 less mean of years -3 to -1, two values each, ratios outside 5 to 40 left out. Less the state average."""
    e = e[~e.charter.fillna(False).astype(bool) & (e.enrollment > 0)]
    ratio = (e.enrollment / e.teachers_fte).where(e.teachers_fte > 0)
    e = e.assign(level=np.log(e.enrollment), ratio=ratio.where(ratio.between(5, 40)))
    years = range(int(e.year.min()) - 9, int(e.year.max()) + 10)
    t = {c: e.pivot(index="gov_id", columns="year", values=c).reindex(columns=years) for c in ("level", "segment", "ratio")}
    at = lambda name, k: t[name].shift(-k, axis=1).astype(float)

    def net(x):
        by = x.groupby(x.index.str[:3])
        return (x - by.transform("mean")).where(by.transform("count") >= 8)

    def mean(a, b):
        w = np.stack([at("ratio", k).to_numpy() for k in range(a, b + 1)])
        n = np.isfinite(w).sum(0)
        return pd.DataFrame(np.where(n >= 2, np.nansum(w, 0) / np.maximum(n, 1), np.nan), t["ratio"].index, t["ratio"].columns)

    table = {f"pupils_y{k}": net(at("level", k) - at("level", -1)).where(at("segment", k) == at("segment", -1)) for k in (-3, 3, 5)}
    table["pupils_per_teacher_after"] = net(mean(1, 3) - mean(-3, -1))
    v = votes.loc[school_year.index]
    out = {}
    for n, x in table.items():
        r, c = x.index.get_indexer(v.gov_id), x.columns.get_indexer(school_year)
        out[n] = pd.Series(np.where((r >= 0) & (c >= 0), x.to_numpy()[r, c], np.nan), v.index)
    return pd.DataFrame(out).reindex(votes.index)


# ---------------------------------------------------------------- estimates
def jump(d, y, h=None, b=None, min_side=40, min_inside=30):
    """The jump in y where the margin crosses zero."""
    d = d.loc[d[y].notna() & (d.margin.abs() <= 30), ["gov_id", "date", "margin", y]]
    left, right = int((d.margin < 0).sum()), int((d.margin >= 0).sum())
    r = dict(n=len(d), n_left=left, n_right=right)
    if min(left, right) < min_side:
        return r
    weight = 1 / d.groupby(["gov_id", "date"]).margin.transform("size")
    fixed = {} if h is None else dict(h=h, b=b)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        f = rdrobust(d[y].to_numpy(), d.margin.to_numpy(), p=1, kernel="triangular", all=True, cluster=pd.factorize(d.gov_id)[0], weights=weight.to_numpy(), **fixed)
    h, b = float(f.bws.iloc[0, 0]), float(f.bws.iloc[1, 0])
    inside = dict(eff_left=int(d.margin.between(-h, 0, inclusive="left").sum()), eff_right=int(d.margin.between(0, h).sum()))
    if min(inside.values()) < min_inside:
        return r | dict(h=h, b=b) | inside
    return r | dict(est=float(f.coef.iloc[0, 0]), se=float(f.se.iloc[2, 0]), lo=float(f.ci.iloc[2, 0]), hi=float(f.ci.iloc[2, 1]), p=float(f.pv.iloc[2, 0]),
                    h=h, b=b) | inside


def estimates(votes, d, variant="as defined", only=None):
    """Every row of the study's two first-stage tables, or only the averages over the years after the vote for the outcomes in `only`."""
    v = pd.concat([votes, d], axis=1)
    v = v[v.usable & v.is_money & v.mechanism.ne("budget") & v.new_or_renewal.ne("renewal") & ~v.lowers]
    bond, school = v.mechanism.isin(["bond", "debt_exclusion"]), v.gov_type.eq("school_district")
    measures = dict(all=v.margin.notna(), bonds=bond, taxes=~bond)
    rows = []

    def add(who, where, measure, name, y, at="after"):
        if only is None or at == "after" and name in only:
            rows.append(dict(variant=variant, who=who, measure=measure, outcome=name, at=at, y=y) | jump(v[where & measures[measure]], y))

    for who, where, prefix, names in [("All with yearly or five-yearly accounts", v.margin.notna(), "any", TOWN),
                                      ("School districts", school, "sch", NAMES), ("Cities, towns and counties", ~school, "town", TOWN)]:
        for measure in measures:
            for n in names:
                add(who, where, measure, NAMES[n], f"{prefix}_{n}_after")
    for name, y in [("Pupils, 3 years (log)", "pupils_y3"), ("Pupils, 3 years before (log)", "pupils_y-3"), ("Pupils per teacher", "pupils_per_teacher_after")]:
        add("School districts", school, "all", name, y)
    for measure in ("bonds", "taxes"):
        for n in NAMES:
            for k in range(-3, 7):
                add("School districts", school, measure, NAMES[n], f"sch_{n}_y{k}", at=k)
    return pd.DataFrame(rows)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--wide", required=True, help="file with one row per vote; only vote columns are read")
    a.add_argument("--out", required=True, help="where to write the estimates (csv)")
    a.add_argument("--panels", default=ROOT / "data/interim/outcomes", help="folder with the budget panels")
    a.add_argument("--govs", default=ROOT / "data/interim/govs.parquet", help="list of governments with their kind")
    a.add_argument("--save-outcomes", help="also write vote_id and all outcomes built here (parquet)")
    a.add_argument("--no-estimates", action="store_true")
    a = a.parse_args()
    votes = pd.read_parquet(a.wide, columns=VOTE_COLUMNS).reset_index(drop=True)
    votes["date"] = pd.to_datetime(votes.date)
    govs = pd.read_parquet(a.govs, columns=["gov_id", "kind"]).drop_duplicates("gov_id")
    d = build(votes, a.panels, govs, whole_totals=True)
    if a.save_outcomes:
        pd.concat([votes.vote_id, d], axis=1).to_parquet(a.save_outcomes)
    if a.no_estimates:
        return
    t = pd.concat([estimates(votes, d),
                   estimates(votes, build(votes, a.panels, govs, share=.002, whole_totals=True), "pulled in at 0.2%", list(NAMES.values()))], ignore_index=True)
    t.to_csv(a.out, index=False)
    print(t[t["at"].eq("after")][["variant", "who", "measure", "outcome", "n", "est", "se", "lo", "hi", "p", "h"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
