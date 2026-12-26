"""Places that chose a rule, next to look-alikes that did not: cannabis shops, casinos, smoke-free bars, parking, zoning, broadband, school week.

    python -m closecalls.extra.rules             who chose the rule is dealt out anew within each state, kind of place and date: tries the code
    python -m closecalls.extra.rules --unblind   the real lists

Section 4d of docs/extra_sources_plan.md. The lists come from rules_lists_a.py and rules_lists_b.py, which were written without sight of any
outcome. There is no coin flip here, only the study's look-alike method (twins.py): same state, same kind, same month, up to three places
close in size, home values and trend. Fixed here, before the real run, where the plan leaves room:

- Cities, towns, townships and villages only, and school districts for the school week. A county's rule often holds only outside its cities.
- A place that has the rule already, takes it up within the years counted, or is on the list without a date, is nobody's look-alike.
- So is a place that the list names with a part of the rule only: a smoke-free law for offices, a network of a union of towns, a mere ceiling on parking,
  a cut in parking that only counts car chargers, a plan for new zoning that is no rule yet.
- A smoke-free law counts if both restaurants and bars were smoke-free, from the later of the two days, and if the state had no such law of
  its own within the three years that follow. A county's law that holds in its cities too counts as theirs: such a city is nobody's look-alike, and its
  own later law is not new. Cities that the list names as exceptions are free of it.
- A rule that was given up later counts from its day like any other. A place that had one is nobody's look-alike afterwards.
- A public network counts if it serves homes. Networks for public buildings and businesses alone are shown apart.
- The first school year with four days is year 1, so the last one with five days is the base.
- Neighbors share a housing market, and places that chose a rule often lie close together. So the intervals let all places of a county move together.
"""
from __future__ import annotations

import argparse
import re
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy.stats import norm

from ..analysis import POWER, RESULTS
from ..geo import ROOT, load_govs, place_keys
from ..method_test import BASIC
from ..outcomes_wide import BASE_M, BASE_Y, MIN_COVERAGE, growth, read, traits
from ..panel import Series, winsor
from ..rd import fdr
from ..twins import match_att, naive_gap
from .common import PRIVATE
from .later import TABLES

FOLDERS = [ROOT / "data" / "extra" / "rules", PRIVATE / "rules"]
CELL = ["state", "gov_type", "date"]
UNSURE = "has a shop with this town as its place"        # New Jersey: refused by one of the state's lists, but another one has a shop there. On neither side.
CHARGERS = "only for chargers of electric cars"          # asked of every town by New Jersey's law. No reform of parking, but the town is nobody's look-alike.
HIDDEN = {                                               # had the rule or a part of it, though the list does not say so: nobody's look-alike
    "zoning_reform": {"M2758000"},                       # St. Paul, Minnesota, allowed a second home on a lot in a part of the city in 2016
    "smoke_free": {"M2178672"},                          # Upton, Kentucky, is named in the law of Hardin County, but the Census Bureau files it under Larue County
}


@dataclass
class Outcome:
    name: str
    y: str
    early: str                                    # the same comparison before the matched trend begins; should be zero
    match: list[str]
    years: int                                    # how long a look-alike must stay without the rule
    scale: float = 100.0
    turn: float = 1.0                             # -1 where `early` is an earlier level less the years just before the rule: then every check reads as a change over the years before it


HOME3 = Outcome("home values, 3 years, percent", "hv_3", "hv_early", [*BASIC, "hv_trend"], 3)
HOME5 = Outcome("home values, 5 years, percent", "hv_5", "hv_early", [*BASIC, "hv_trend"], 5)
HOMES = Outcome("new homes per 1,000 residents and year, years 1 to 3", "permits_1to3", "permits_before", [*BASIC, "permits_level"], 3, 1.0, -1.0)
JOBS = Outcome("jobs, 3 years, percent", "jobs_after", "jobs_early", [*BASIC, "jobs_trend"], 3)
SHOPS = Outcome("businesses, 3 years, percent", "businesses_after", "businesses_early", [*BASIC, "businesses_trend"], 3)
SCORES = Outcome("test scores, years 1 to 4, in spreads between districts", "score_after", "score_early", [*BASIC, "score_base"], 4, 1.0, -1.0)


@dataclass
class Rule:
    name: str
    outcomes: list[Outcome]                       # the first one decides
    kinds: tuple[str, ...] = ("municipality", "township")
    pick: str | None = None                       # a column that must be 1 for the rule in its strict sense; the rest is shown as "a smaller reform"
    by_state: bool = False
    rest: str = "smaller reforms"                 # what the others are called
    listed: bool = False                          # the list names every place of the state, yes or no
    says_no: tuple[str, ...] = ()                 # answers in the list that are a real no, so that the place may be a look-alike
    state_law: dict[str, str] = field(default_factory=dict)      # states whose own law brought a like rule to all their cities (California) or the larger ones; shown once more without them


RULES = {
    "cannabis_shops": Rule("Cannabis shops allowed", [HOME3, HOME5], by_state=True, listed=True),
    "casino_refused": Rule("A small casino refused", [HOME3, HOME5], listed=True),
    "smoke_free": Rule("Bars and restaurants smoke-free", [HOME3, SHOPS]),
    "parking": Rule("No parking spaces required", [HOMES, HOME3], pick="full"),
    "zoning_reform": Rule("Zoning opened for more homes", [HOMES, HOME3], says_no=("refused", "not decided"),
                          state_law={"CA": "California", "OR": "Oregon", "WA": "Washington"}),
    "public_broadband": Rule("A public broadband network", [HOME3, JOBS], pick="serves_homes", rest="networks that serve no homes"),
    "four_day_week": Rule("School four days a week", [SCORES, HOME3], kinds=("school_district",), listed=True),
}


def read_list(rule: str) -> pd.DataFrame:
    """One list, from the public folder, the private one, or both (cannabis shops: Michigan's part is not shared)."""
    t = pd.concat([pd.read_csv(p / f"{rule}.csv.gz", dtype={"gov_id": str}, low_memory=False) for p in FOLDERS if (p / f"{rule}.csv.gz").exists()], ignore_index=True)
    t["date"] = pd.to_datetime(t["date"], errors="coerce")
    says = lambda words: t["detail"].astype(str).str.contains(words, regex=False)
    t.loc[says(CHARGERS), "adopted"] = 0
    return t[t["gov_id"].notna() & ~says(UNSURE)]


def smoke_free(t: pd.DataFrame) -> pd.DataFrame:
    """Leave out laws of places whose state had a law for restaurants and bars, or got one within the three years that follow."""
    s = pd.read_csv(next(p / "smoke_free_states.csv" for p in FOLDERS if (p / "smoke_free_states.csv").exists()), parse_dates=["restaurants_date", "bars_date"])
    both = s.set_index("state")[["restaurants_date", "bars_date"]].max(axis=1, skipna=False)
    late = t["state"].map(both) <= t["date"] + pd.DateOffset(years=3)
    return t[~late]


def from_the_county(t: pd.DataFrame, g: pd.DataFrame) -> pd.DataFrame:
    """A county's law that also holds in its cities and towns, as one row for each of them, without the cities that the list names as exceptions."""
    if "whole_county" not in t:
        return pd.DataFrame(columns=["gov_id", "adopted", "date"]).astype({"date": "datetime64[ns]"})
    every = load_govs().drop_duplicates("gov_id").set_index("gov_id")
    law = t[t["whole_county"].eq(1)]
    law = law.assign(county=law["gov_id"].map(every["county_fips"]), free=[exceptions(n) for n in law["name"]])
    d = law[["county", "adopted", "date", "free"]].merge(g[["gov_id", "county"]], on="county")
    held = [place_keys(n)[0] not in free for n, free in zip(d["gov_id"].map(every["name"]), d["free"])]
    return d.loc[np.array(held, bool), ["gov_id", "adopted", "date"]]


def exceptions(name: str) -> set[str]:
    """'Perry County (except the city of Hazard)' -> {'HAZARD'}"""
    m = re.search(r"except the cit(?:y|ies) of ([^)]+)", str(name))
    return {place_keys(n)[0] for n in re.split(r",? and |, ", m[1])} if m else set()


def adopters(rule: str, t: pd.DataFrame, county: pd.DataFrame) -> pd.DataFrame:
    """One row per place: when it took up the rule, in its strict sense if it ever did, else in a smaller one (missing where the list has no date)."""
    yes = t[t["adopted"].eq(1) & t["gov_id"].str[0].isin(["M", "S"])]
    if rule == "smoke_free":
        yes = smoke_free(yes)
        had = pd.to_datetime(yes["gov_id"].map(county[county["adopted"].eq(1)].groupby("gov_id")["date"].min().to_dict()))
        yes = yes[~(had < yes["date"])]
    strict = yes[RULES[rule].pick].fillna(0).eq(1) if RULES[rule].pick else pd.Series(True, index=yes.index)
    return yes.assign(strict=strict).sort_values(["strict", "date"], ascending=[False, True]).drop_duplicates("gov_id")[["gov_id", "date", "strict"]]


def candidates(rule: str, t: pd.DataFrame) -> pd.DataFrame:
    """Every place that could be compared: those with the rule on their own date, and at each such date the other places of the same state and kind."""
    r = RULES[rule]
    g = load_govs().drop_duplicates("gov_id")
    g = g[g["kind"].isin(r.kinds)][["gov_id", "state", "kind", "county_fips"]].rename(columns={"kind": "gov_type", "county_fips": "county"})
    g["county"] = g["county"].fillna(g["gov_id"])
    if r.listed:
        g = g[g["gov_id"].isin(t["gov_id"])]
    county = from_the_county(t, g)
    yes, known = adopters(rule, t, county), pd.concat([t, county], ignore_index=True)
    any_rule = known[known["adopted"].eq(1)].groupby("gov_id")["date"].agg(since="min", undated=lambda d: d.isna().any())
    d = yes[yes["date"].notna()].merge(g, on="gov_id")
    d["date"] = d["date"].dt.to_period("M").dt.to_timestamp()                            # look-alikes are taken at the same month
    others = d[["state", "gov_type", "date"]].drop_duplicates().merge(g, on=["state", "gov_type"])
    a_no = known["answer"].isin(r.says_no) if r.says_no else pd.Series(False, index=known.index)
    partly = set() if r.listed else set(known.loc[known["adopted"].ne(1) & ~a_no, "gov_id"])
    others = others[~others["gov_id"].isin(set(any_rule.index[any_rule["undated"]]) | partly | HIDDEN.get(rule, set()))]
    since = others["gov_id"].map(any_rule["since"])                                      # the first rule of any size, also one that came with the state's law
    others["free_years"] = ((since - others["date"]).dt.days / 365.25).fillna(99.0)      # years until the place takes up the rule itself
    others = others[others["free_years"] > 2.9]
    return pd.concat([d.assign(adopted=1, free_years=99.0), others.assign(adopted=0, strict=False)], ignore_index=True)


def homes(q: pd.DataFrame, years: set[int]) -> dict:
    """The study's home values (outcomes_wide.home_values), but only for the years asked for: there can be a hundred thousand rows here."""
    gid, date = q["gov_id"], q["date"]
    tract = read("hpi_area")
    city = Series(read("zhvi_city"), "log_index", "month", monthly=True, log=False)
    tract = Series(tract[tract["coverage"] >= MIN_COVERAGE], "log_index", "year", monthly=False, log=False)
    trend = city.change(gid, date, -39, BASE_M)
    has = np.isfinite(trend) & np.isfinite(city.change(gid, date, BASE_M, 36))
    return {**{f"hv_{k}": np.where(has, city.change(gid, date, BASE_M, 12 * k), tract.change(gid, date, BASE_Y, k)) for k in years},
            "hv_trend": np.where(has, trend, tract.change(gid, date, -4, BASE_Y)),
            "hv_early": np.where(has, city.change(gid, date, -63, -39), tract.change(gid, date, -6, -4))}


def zip_columns(q: pd.DataFrame) -> dict:
    t, cols = pd.read_parquet(TABLES / "zip_outcomes.parquet"), {}
    for m in ("jobs", "businesses"):
        s = Series(t[t["measure"].eq(m)], "value", "year", monthly=False, log=False)
        for tag, a, b in (("after", -1, 3), ("trend", -4, -1), ("early", -6, -4)):
            cols[f"{m}_{tag}"] = winsor(s.change(q["gov_id"], q["date"], a, b))
    return cols


def score_columns(q: pd.DataFrame) -> dict:
    """Year 0 is the last school year before the rule; school years carry the year in which they begin."""
    t = pd.read_parquet(TABLES / "test_scores.parquet")
    s = Series(t[t["score"].notna()], "score", "year", monthly=False, log=False)
    last = (q["date"] - pd.Timedelta(days=1)).pipe(lambda d: d.dt.year - (d.dt.month < 7))
    base = s.window_mean(q["gov_id"], last, -1, 0, need=1)
    return dict(score_base=base, score_after=winsor(s.window_mean(q["gov_id"], last, 1, 4, need=2) - base),
                score_early=winsor(s.window_mean(q["gov_id"], last, -3, -2, need=1) - base))


def with_outcomes(q: pd.DataFrame, r: Rule) -> pd.DataFrame:
    q = q.reset_index(drop=True)
    want = {c for o in r.outcomes for c in (o.y, o.early, *o.match)}
    cols = {**homes(q, {o.years for o in r.outcomes if o.y.startswith("hv_")}), **traits(q)}
    if want & {"permits_1to3"}:
        cols |= growth(q)
    if want & {"jobs_after", "businesses_after"}:
        cols |= zip_columns(q)
    if want & {"score_after"}:
        cols |= score_columns(q)
    return pd.concat([q, pd.DataFrame({k: v for k, v in cols.items() if k in want}, index=q.index)], axis=1).assign(w=1.0)


def deal_anew(q: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Within each state, kind and month, the same number of places as really chose the rule, drawn by lot."""
    r = np.random.default_rng(seed).random(len(q))
    rank = pd.Series(r, index=q.index).groupby([q[c] for c in CELL]).rank(method="first")
    return q.assign(adopted=(rank <= q.groupby(CELL)["adopted"].transform("sum")).astype(int), strict=True)


def compare(d: pd.DataFrame, o: Outcome, seed: int | None = None) -> dict:
    """With a seed, who has the rule is dealt out anew. That comes after the places that take it up within the years counted are dropped: dropping only
    those among the undrawn would let a part of the real difference show in the trial."""
    d = d[d["free_years"] > o.years - 0.1]
    if seed is not None:
        d = deal_anew(d, seed)
    m, _ = match_att(d[d["adopted"] == 1], d[d["adopted"] == 0], o.y, o.match, CELL, extra=(o.early,), area="county")
    out = dict(chose=int((d["adopted"] == 1).sum()), with_numbers=m["n_treated"], n_matched=m["n_matched"], n_twins=m.get("n_twins", 0))
    if "est" not in m:
        return out
    for tag, name in (("", ""), (f"_{o.early}", "_before")):
        est, se = m[f"est{tag}"] * (o.turn if tag else 1.0), m[f"se_area{tag}"]
        out |= {f"est{name}": o.scale * est, f"se{name}": o.scale * se, f"lo{name}": o.scale * (est - 1.96 * se), f"hi{name}": o.scale * (est + 1.96 * se),
                f"p{name}": float(2 * norm.sf(abs(est) / se)) if se > 0 else np.nan}
    plain = naive_gap(d.assign(passed=d["adopted"] == 1), o.y, CELL, area="county")
    return out | dict(smallest_detectable=POWER * out["se"], unmatched_est=o.scale * plain["est"], unmatched_lo=o.scale * plain["lo"], unmatched_hi=o.scale * plain["hi"])


def reading(r) -> str:
    if r["n_matched"] < 30:
        return "too few to say"
    if not r["q"] < 0.05:
        return "no clear difference"
    return "a hint" if r["p_before"] > 0.05 else "a difference, but its own check fails"


def one_rule(key: str, blind: bool, seed: int) -> list[dict]:
    r = RULES[key]
    q = with_outcomes(candidates(key, read_list(key)), r)
    groups = [("", q[(q["adopted"] == 0) | q["strict"]])]
    if r.pick:
        groups.append((r.rest, q[(q["adopted"] == 0) | ~q["strict"]]))
    if r.state_law:
        *first, last = r.state_law.values()
        groups.append((f"without {', '.join(first)} and {last}", q[~q["state"].isin(r.state_law)]))
    if r.by_state:
        groups += [(s, q[q["state"].eq(s)]) for s in sorted(q["state"].unique())]
    return [dict(rule=key, name=r.name, who=who, outcome=o.name, decides=i == 0 and who == "", **compare(d, o, seed if blind else None)) for who, d in groups for i, o in enumerate(r.outcomes)]


def results(blind: bool, seed: int = 20261225, workers: int = 3) -> pd.DataFrame:
    with ProcessPoolExecutor(workers) as ex:
        t = pd.DataFrame([row for rows in ex.map(one_rule, RULES, [blind] * len(RULES), [seed] * len(RULES)) for row in rows])
    t["q"] = np.nan
    t.loc[t["decides"], "q"] = fdr(t.loc[t["decides"], "p"])
    return t.assign(reading=[reading(x) if x["decides"] else "" for x in t.to_dict("records")])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--unblind", action="store_true")
    a = ap.parse_args(argv)
    t = results(not a.unblind)
    folder = RESULTS / "extra" / ("real" if a.unblind else "blind")
    folder.mkdir(parents=True, exist_ok=True)
    t.to_csv(folder / "rules.csv", index=False)
    print(t.drop(columns=["name"]).round(3).to_string(max_colwidth=46))


if __name__ == "__main__":
    main()
