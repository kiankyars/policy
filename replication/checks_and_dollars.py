"""An independent recomputation of the newest numbers of "Close Calls". Needs pandas, numpy, scipy and rdrobust; imports nothing from the study.

    python3 checks_and_dollars.py --wide WIDE.parquet --out OUT.csv --step design [--study data/results/design]
        step one: the margins of WIDE against facts from before the vote only (no outcome column is opened)
    python3 checks_and_dollars.py --wide WIDE.parquet --out OUT.csv [--study data/results/real]
        step two: the primary estimate, the joint tests, first asks, second tries, per lasting yes, dollars per dollar

From --wide only columns known on election day are read. Everything else comes from --outcomes by vote_id: those columns do not depend on who
won. With --study the study's own files are put beside each number. One process, about two minutes.
"""
import argparse, os, warnings
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
warnings.filterwarnings("ignore")
from rdrobust import rdrobust

BLIND = Path(__file__).resolve().parents[1] / "data/interim/wide_scrambled.parquet"
VOTE = ["vote_id", "state", "date", "gov_id", "gov_type", "mechanism", "purpose", "new_or_renewal", "amount", "amount_kind", "is_money", "lowers",
        "usable", "set_aside", "passed", "margin", "votes_cast"]
TRAITS = {"t_log_pop": "log population at the last census", "log_price": "log home value", "hv_trend": "home value growth before the vote",
          "permits_level": "housing permits per 1,000 people", "t_median_household_income": "income", "t_share_bachelors": "share with a bachelor's degree",
          "t_share_owner_occupied": "share owning their home", "t_share_65plus": "share 65 and older", "t_share_white_nonhispanic": "share white",
          "t_density": "density", "t_vacancy_rate": "vacancy", "log_votes": "log votes cast"}
CHANGES = ["hv_-5", "hv_-3", "hv_-2", "permits_before", "pupils_y-3"]
LATER_COUNTS = ["pop_trend", "pop_y-5", "pop_y-3"]                    # shown, not judged: they hold what later censuses found
HEAD = [("Home values, 3 years", "hv_3", ["hv_trend"]), ("Housing permits per 1,000 people, years 1-3", "permits_1to3", []), ("Population, 5 years", "pop_y5", []),
        ("Total spending, years 1-3", "any_spend_after", []), ("Local tax revenue, years 1-3", "any_tax_after", [])]
AFTER = ["hv_3", "permits_1to3", "pop_y5", "any_spend_after", "any_tax_after", "near_3", "alone_3", "hv_own", "homes_total"]
THREE_YEARS = np.timedelta64(1096, "D")


# ---------------------------------------------------------------- estimators
def sample(d, y, covs=(), window=30.0):
    """Rows with a margin inside the window and nothing missing; the questions of one government on one day share a weight of one."""
    d = d[d.margin.abs().le(window) & np.isfinite(d[[y, *covs]].astype(float)).all(axis=1)].copy()
    d["wt"] = 1 / d.groupby(["gov_id", "date"])["margin"].transform("size")
    return d


def rd(d, y, covs=(), dose=None, h=None):
    d = sample(d, y, [*covs, *([dose] if dose else [])]); x = d.margin.to_numpy()
    if min((x < 0).sum(), (x >= 0).sum()) < 40: return None
    kw = dict(h=h) if h else {}
    if covs: z = d[list(covs)].to_numpy(float); kw["covs"] = z - z.mean(0)
    if dose: kw["fuzzy"] = d[dose].to_numpy(float)
    r = rdrobust(d[y].to_numpy(float), x, cluster=pd.factorize(d.gov_id)[0], weights=d.wt.to_numpy(), all=True, **kw)
    return dict(n=len(d), est=r.coef.iloc[0, 0], se=r.se.iloc[2, 0], lo=r.ci.iloc[2, 0], hi=r.ci.iloc[2, 1], p=r.pv.iloc[2, 0], h=r.bws.iloc[0, 0])


def jump_scores(d, y, h, covs=()):
    """The jump of a curve (a parabola on each side, triangular weights inside h: a straight line minus its bias when both bandwidths are h)
    and each government's share of its error. Returns (jump, Series by gov_id whose summed squares are the variance)."""
    d = d[d.margin.abs() < h]; x = d.margin.to_numpy() / h; k = d.wt.to_numpy() * (1 - np.abs(x)); T = (x >= 0) * 1.0
    F = np.column_stack([T, np.ones(len(x)), x, x * T, x * x, x * x * T])
    P = np.column_stack([np.ones(len(x)), x, x * T])                                      # covariates are taken out with straight lines, as rdrobust does
    Y = d[y].to_numpy(float)
    if covs:
        Z = d[list(covs)].to_numpy(float); rk = np.sqrt(k)[:, None]
        out = lambda a: a - P @ np.linalg.lstsq(P * rk, a * rk, rcond=None)[0]
        ry, rz = out(Y[:, None])[:, 0], out(Z)
        Y = Y - Z @ np.linalg.solve((rz.T * k) @ rz, (rz.T * k) @ ry)
    A = np.linalg.inv((F.T * k) @ F); b = A @ ((F.T * k) @ Y); u = Y - F @ b
    s = pd.Series(((F * (k * u)[:, None]) @ A)[:, 0]).groupby(d.gov_id.to_numpy()).sum()
    return b[0], s


def joint(parts, L=None):
    """Chi-square test that all jumps (or the combinations L of them) are zero; a government in several of them counts as one cluster."""
    t = np.array([p[0] for p in parts]); S = pd.concat([p[1] for p in parts], axis=1).fillna(0).to_numpy(); G = len(S)
    if L is not None: t, S = L @ t, S @ L.T
    c = float(t @ np.linalg.solve(S.T @ S * G / (G - 1), t)); return dict(chi2=c, df=len(t), p=float(stats.chi2.sf(c, len(t))))


def tsls(d, y, dose, size, h, covs=()):
    """Two-stage least squares inside h: size x winning moves the dose; size has its own level and slopes, all bonds share a level and slopes."""
    d = sample(d, y, [*covs, dose, size]); d = d[d.margin.abs() < h]
    x = d.margin.to_numpy() / h; T = (x >= 0) * 1.0; c = d[size].to_numpy(float); k = np.sqrt(d.wt.to_numpy() * (1 - np.abs(x)))[:, None]
    ex = np.column_stack([np.ones(len(d)), x, x * T, c, c * x, c * x * T, *[d[z].to_numpy(float) for z in covs]]) * k
    z, D, Y = (c * T) * k[:, 0], d[dose].to_numpy(float) * k[:, 0], d[y].to_numpy(float) * k[:, 0]
    out = lambda a: a - ex @ np.linalg.lstsq(ex, a, rcond=None)[0]
    z, D, Y = out(z), out(D), out(Y); est = (z @ Y) / (z @ D)
    s = pd.Series(z * (Y - est * D)).groupby(d.gov_id.to_numpy()).sum(); G = len(s); se = np.sqrt((s ** 2).sum() * G / (G - 1)) / abs(z @ D)
    return dict(n=len(d), est=est, se=se, lo=est - 1.96 * se, hi=est + 1.96 * se, p=2 * stats.norm.sf(abs(est / se)), h=h)


# ---------------------------------------------------------------- the sample and the histories
def new_money(v): return v[v.usable & v.is_money & (v.mechanism != "budget") & (v.new_or_renewal != "renewal") & ~v.lowers]


def later_wins(s):
    """Same government, new money, within three years: same purpose asked again, same purpose won, and all wins counted, this vote included."""
    G = {g: (x.date.to_numpy(), x.purpose.to_numpy(), x.passed.to_numpy(bool)) for g, x in s.groupby("gov_id")}; rows = []
    for g, t, p, ok in zip(s.gov_id, s.date.to_numpy(), s.purpose, s.passed):
        T, P, W = G[g]; later = (T > t) & (T <= t + THREE_YEARS); same = later & (P == p)
        rows.append((same.any(), (same & W).any(), ok or (same & W).any(), (later & W).sum() + ok))
    return s.assign(**{c: np.array([r[i] for r in rows], float) for i, c in enumerate(["asked_again", "won_later", "won_within_3y", "wins_3y"])})


def no_ask_before(s):
    G = {g: x.date.to_numpy() for g, x in s.groupby("gov_id")}
    return np.array([not ((G[g] < t) & (G[g] >= t - THREE_YEARS)).any() for g, t in zip(s.gov_id, s.date.to_numpy())])


def bonds(v):
    kind = v.mechanism.isin(["bond", "debt_exclusion"]) & v.amount_kind.eq("principal") & v.amount.notna()
    won = v[v.usable & kind & v.passed]; G = {g: (x.date.to_numpy(), x.amount.to_numpy(float)) for g, x in won.groupby("gov_id")}
    s = new_money(v); s = s[kind.loc[s.index] & (s.homes_total > 0)].copy()
    money = [A[(T >= t) & (T <= t + THREE_YEARS)].sum() if g in G else 0.0 for g, t in zip(s.gov_id, s.date.to_numpy()) for T, A in [G.get(g, (np.array([], "M8[ns]"), np.array([])))]]
    s["size"] = 100 * s.amount / s.homes_total; s["dose"] = np.minimum(30, 100 * np.array(money) / s.homes_total); s = s[s["size"] < 30].copy()
    own = s.hv_own.fillna(s.hv_own.mean()).clip(0, 1); s["all_of_it"] = s["dose"]; s["dose"] *= own; s["S"] = own * s["size"]
    return s.assign(home_change=100 * s.hv_3, near_100=100 * s.near_3)


def words(r):
    if r["lo"] > 0: return "worth more than residents paid"
    if r["hi"] < 0: return "worth less than residents paid"
    if r["lo"] > -0.4 and r["hi"] < 0.4: return "about what residents paid"
    return "not wasted, perhaps worth more than residents paid" if r["lo"] > -0.4 else "cannot tell"


# ---------------------------------------------------------------- the parts of the report
def switch(v, wide, outcomes):
    """Votes only: is this the same sample as the scrambled one, with nothing but the side of the line changed?"""
    b = pd.read_parquet(outcomes, columns=VOTE); m = v[VOTE].merge(b, on="vote_id", how="outer", suffixes=("", "_b"), indicator=True); both = m[m["_merge"] == "both"]
    add("switch", "votes in both files", n=len(both)); add("switch", "votes only in the file handed in", n=int((m["_merge"] == "left_only").sum())); add("switch", "votes only in the scrambled file", n=int((m["_merge"] == "right_only").sum()))
    add("switch", "votes whose recorded result is not the side of the line they are on", n=int((v.passed.astype(bool) != (v.margin >= 0)).sum()))
    gap = (both.margin.abs() - both.margin_b.abs()).abs(); add("switch", "votes whose distance from the line differs by more than 0.00001", n=int((gap > 1e-5).sum()))
    for c in VOTE:
        if c in ("vote_id", "margin", "passed"): continue
        diff = (both[c] != both[c + "_b"]) & ~(both[c].isna() & both[c + "_b"].isna())
        if diff.any(): add("switch", f"votes whose {c} differs", n=int(diff.sum()))
    s = new_money(both); f = s.assign(flip=(np.sign(s.margin) != np.sign(s.margin_b))).groupby(["gov_id", "date"]).flip.mean()
    add("switch", "share of government-days on the other side than in the scrambled file", n=len(f), est=float(f.mean()), note=f"{int(((f > 0) & (f < 1)).sum())} days are split")


def side_counts(s):
    d = s.assign(a=s.margin.abs()).sort_values(["a", "vote_id"]).drop_duplicates(["gov_id", "date"])
    for w in (0.5, 1, 2):
        no, yes = int(d.margin.between(-w, 0, inclusive="left").sum()), int(d.margin.between(0, w, inclusive="left").sum())
        add("design", f"ballots won against lost by less than {w} points", n=no + yes, est=yes / max(1, no + yes), p=float(stats.binomtest(yes, no + yes).pvalue), note=f"{no} lost, {yes} won")


def design(s):
    side_counts(s); school = s.gov_type.eq("school_district")
    for tag, g in (("all", s), ("school districts", s[school]), ("other governments", s[~school])):
        J = {}
        for c in [*TRAITS, *CHANGES, *LATER_COUNTS]:
            r = rd(g, c)
            if r is None: continue
            add("design", c, group=tag, **r); J[c] = jump_scores(sample(g, c), c, r["h"])
        enough = lambda cs: [c for c in cs if c in J and (c in TRAITS or g[c].notna().sum() > 2000)]
        for what, cs in (("all traits together", TRAITS), ("all changes before the vote together", CHANGES)):
            add("design", what, group=tag, **joint([J[c] for c in enough(cs)]))


def fakes(s, name, y, cov, h):
    """Six false thresholds, and the same data without their sign: a bump at a distance from the line that winners and losers share is not made by winning."""
    has = s[s[y].notna()]; J = []
    for c in (-8, -5, -3, 3, 5, 8):
        J.append(jump_scores(sample((has[has.margin >= 0] if c > 0 else has[has.margin < 0]).assign(margin=lambda d: d.margin - c), y, cov), y, h, cov))
    add("credibility", "fake thresholds, one by one", group=name, **joint(J))
    L = np.array([[0, 0, 1, 1, 0, 0], [0, 1, 0, 0, 1, 0], [1, 0, 0, 0, 0, 1]], float)      # a bump shared by both sides cancels in these sums
    add("credibility", "fake thresholds", group=name, **joint(J, L))
    for c in (3, 5, 8):
        e, sc = jump_scores(sample(has.assign(margin=has.margin.abs() - c), y, cov), y, h, cov); G = len(sc); se = np.sqrt((sc ** 2).sum() * G / (G - 1))
        add("credibility", f"without the sign of the margin: jump at {c} points from the line", group=name, est=e, se=se, p=2 * stats.norm.sf(abs(e / se)), h=h)


def results(v):
    s = new_money(v).assign(log_votes=lambda d: np.log(d.votes_cast.astype(float))); s["first"] = no_ask_before(s)
    for name, y, cov in HEAD:
        r = rd(s, y, cov); add("headline", name, group="as planned", **r)
        if cov: add("headline", name, group="unadjusted", **rd(s, y))
        add("headline", name, group="no new-money vote in the three years before", **rd(s[s["first"]], y, cov))
        has = s[s[y].notna()]; J = []
        for c in TRAITS: J.append(jump_scores(sample(has, c), c, rd(has, c)["h"]))
        add("credibility", "same kind of places on both sides", group=name, **joint(J)); fakes(s, name, y, cov, r["h"])
    t = later_wins(s); t = t[t.date <= t.date.max() - THREE_YEARS]; near = t[t.margin.abs() < 2]; W = {}
    for side, g in near.groupby("passed"):
        for c in ("asked_again", "won_later", "won_within_3y", "wins_3y"): add("second tries", c, group="won by under 2 points" if side else "lost by under 2 points", n=len(g), est=float(g[c].mean()))
    home = t[t[["hv_3", "hv_trend"]].notna().all(axis=1)]
    for tag, g in (("all", t), ("votes with home values", home)):
        for c in ("asked_again", "won_later", "won_within_3y", "wins_3y"): W[tag, c] = rd(g, c); add("second tries, jump", c, group=tag, **W[tag, c])
    r = rd(home, "hv_3", ["hv_trend"])
    for tag, k in (("this vote", 1), ("per extra measure won", W["votes with home values", "wins_3y"]["est"]), ("per place that would still have said no", W["votes with home values", "won_within_3y"]["est"])):
        add("per lasting yes", tag, n=r["n"], p=r["p"], h=r["h"], **{c: r[c] / k for c in ("est", "se", "lo", "hi")})
    b = bonds(v); big = b["size"] >= b.loc[b.margin.abs() < 5, "size"].median(); school = b.gov_type.eq("school_district"); T = ["hv_trend"]; h = rd(b, "home_change", T)["h"]
    for who, g in (("all bonds", b), ("school bonds", b[school]), ("other bonds", b[~school]), ("larger bonds", b[big]), ("smaller bonds", b[~big])):
        add("dollars", "home values, percent", group=who, **rd(g, "home_change", T)); add("dollars", "money approved within 3 years, percent of the value of homes", group=who, **rd(g, "all_of_it"))
        add("dollars", "the same money, percent of the value of the homes that the index covers", group=who, **rd(g, "dose"))
        for what, r in (("dollars of home value per dollar approved", rd(g, "home_change", T, dose="dose")), ("dollars per dollar, using the size of each bond", tsls(g, "home_change", "dose", "S", h, T)),
                        ("dollars per dollar, using size and also adjusted for neighboring places", tsls(g, "home_change", "dose", "S", h, [*T, "near_100", "alone_3"]))):
            add("dollars", what, group=who, words=words(r), **r)


# ---------------------------------------------------------------- the study's numbers beside ours
def compare(t, folder):
    f = lambda n: pd.read_csv(os.path.join(folder, n)) if os.path.exists(os.path.join(folder, n)) else None
    K = {}
    def keep(part, what, group, q): K[part, what, group] = q
    if (x := f("primary.csv")) is not None:
        x = x[x.what.str.startswith("PRIMARY")]
        for q in x.itertuples(): keep("headline", HEAD[0][0], {"adjusted for prior trend": "as planned"}.get(q.spec, q.spec), q)
    if (x := f("checks.csv")) is not None:
        for q in x[x.detail == "no new-money vote in the three years before"].itertuples(): keep("headline", q.headline, q.detail, q)
    if (x := f("credibility.csv")) is not None:
        for q in x.itertuples(): keep("credibility", q.check, q.headline, q)
    if (x := f("second_tries.csv")) is not None:
        for _, q in (x[x.places == "all"] if "places" in x else x).iterrows():
            for c in ("asked_again", "won_later", "won_within_3y", "wins_3y"): keep("second tries", c, "won by under 2 points" if q.passed else "lost by under 2 points", pd.Series(dict(est=q[c])))
    if (x := f("second_tries_jump.csv")) is not None:
        for q in x.itertuples(): keep("second tries, jump", q.outcome, q.sample, q)
    if (x := f("per_lasting_yes.csv")) is not None:
        for k, q in zip(("this vote", "per extra measure won", "per place that would still have said no"), x.itertuples()): keep("per lasting yes", k, "", q)
    if (x := f("value_per_dollar.csv")) is not None:
        for q in x.itertuples(): keep("dollars", q.what, q.bonds, q)
    if (x := f("before_the_vote.csv")) is not None:
        for q in x.itertuples(): keep("design", q.y, q.sample, q)
    if (x := f("joint_tests.csv")) is not None:
        for q in x.itertuples(): keep("design", q.test, q.sample, q)
    g = lambda q, c: getattr(q, c, np.nan) if q is not None else np.nan
    qs = [K.get((r.part, r.what, r.group)) for r in t.itertuples()]
    for c in ("est", "se", "p", "chi2"): t["study_" + c] = [g(q, c) for q in qs]
    t["study_words"] = [g(q, "reading") for q in qs]
    near = lambda a, b, tol: np.isclose(a, b, rtol=tol, atol=1e-7)
    ok = np.where(t.study_chi2.notna(), near(t.chi2, t.study_chi2, .01), near(t.est, t.study_est, 1e-4) & (t.study_se.isna() | near(t.se, t.study_se, 1e-3)))
    t["agrees"] = np.where(t.study_est.isna() & t.study_chi2.isna(), "", np.where(ok & (t.study_words.isna() | (t.words == t.study_words)), "yes", "NO"))
    return t


ROWS = []
def add(part, what, group="", **k): ROWS.append(dict(part=part, what=what, group=group, **k))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--wide", required=True); ap.add_argument("--out", required=True); ap.add_argument("--step", choices=["design", "results"], default="results")
    ap.add_argument("--outcomes", default=BLIND); ap.add_argument("--study"); a = ap.parse_args()
    v = pd.read_parquet(a.wide, columns=VOTE); before = [c for c in [*TRAITS, *CHANGES, *LATER_COUNTS] if c != "log_votes"]
    o = pd.read_parquet(a.outcomes, columns=["vote_id", *before, *(AFTER if a.step == "results" else [])]); assert o.vote_id.is_unique and v.vote_id.is_unique
    v = v.merge(o, on="vote_id", how="left"); v["passed"] = v.passed.astype(bool)
    switch(v, a.wide, a.outcomes)
    if a.step == "design": design(new_money(v).assign(log_votes=lambda d: np.log(d.votes_cast.astype(float))))
    else: results(v)
    t = pd.DataFrame(ROWS).reindex(columns=["part", "what", "group", "n", "est", "se", "lo", "hi", "p", "h", "chi2", "df", "words", "note"])
    if a.study: t = compare(t, a.study)
    t.to_csv(a.out, index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 30, "display.max_rows", 500, "display.max_colwidth", 70): print(t.drop(columns=["lo", "hi"]).round(5).to_string())
    if a.study: print("\nbeside the study's files:", t.agrees.value_counts().to_dict())
