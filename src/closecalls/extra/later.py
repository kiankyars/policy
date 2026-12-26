"""What came after: test scores after school bonds, officers and crimes after votes on police money, crimes after votes on alcohol sales.

    python -m closecalls.extra.later             winners picked by a coin: tries the code, shows how small an effect can be seen
    python -m closecalls.extra.later --unblind   the real votes

Sections 3 and 4 of docs/extra_sources_plan.md. The study's votes and the fresh ones go in together. The two tables come from
test_scores.py and police.py, which were written without sight of any vote. Fixed here, before the real run, where the plan leaves room:

- A window counts if at least half of its years are on file (two of three for police, one of two before a vote on schools).
- Changes in officers and crimes after a vote on police money are in percent of the average of before and after. So a police force that
  is founded or closed counts as 200 percent, not as infinity, and small towns do not outweigh the rest.
- From every change in officers and crimes the average change of the state's places of the same kind is taken off, as in the study.
- A place with several police agencies gets the one with the most officers.
- A force that closes leaves the FBI's tables, and so does one that only stops reporting. The deciding number uses the forces on file. Beside it stands
  the same number with every force of fewer than ten officers counted as closed that leaves both tables, officers and crimes, for good while the rest of
  its state's list stays.
- Where a state changes its high school test, districts with high schools alone jump. So beside each number on test scores stands one that allows for the
  grades a district has.
- Rates per resident after votes on alcohol: places count by their residents, 3,000 at most. With the study's 100,000 some fifteen places carry the
  number, and in trials its interval was too narrow.
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from ..added import BONDS
from ..analysis import POWER, RESULTS, ready, run_jobs, sample_new_money
from ..explore import alcohol as road_deaths_after_alcohol, flip
from ..geo import ROOT
from ..panel import peer_group, window_table, winsor
from ..rd import rd, scramble
from .common import PRIVATE
from .fair import five_tests

TABLES = ROOT / "data" / "interim" / "extra_outcomes"
ALCOHOL = "votes on alcohol sales"
POLICE = r"\bpolic(?:e|ing)\b(?! jur)|\bsheriff|\blaw[ -]?enforcement"         # a Police Jury is a parish government in Louisiana
FORBIDS, TAG = r"\bprohibit|\bforbid|\bban(?:ned|ning)?\b|\brepeal", "yes=prohibits"
TURNED = {"la_sos-2e3d496e22", "la_sos-2fc9e2ecb5"}                # two votes of the study whose titles forbid sales, without the tag
CAP = 3000                                                         # residents: how much one place can count in a rate per resident
SMALL = 10                                                         # officers: a larger police force that leaves the tables has most likely stopped reporting
PUBLISHED = {"score_1to4": 0.04, "score_5to8": 0.08}               # Biasi, Lafortune and Schönholzer (2024), table 3; they count districts by pupils tested
AFTER, BEFORE, EARLIER = (1, 3), (-3, -1), (-6, -4)                # years around a vote on police money or alcohol
EARLY = "years 6 to 4 before (should be zero)"
NAMES = {"officers": "full-time officers", "violent": "violent crimes", "property": "property crimes"}


class Table:
    """One yearly number as places by years, and the votes whose places and years are looked up in it."""

    def __init__(self, t: pd.DataFrame, value: str, gov_id: pd.Series, year: pd.Series, min_peers: int = 8):
        wide = t.pivot(index="gov_id", columns="year", values=value)
        first, last = min(wide.columns.min(), year.min()), max(wide.columns.max(), year.max())
        wide = wide.reindex(columns=range(int(first), int(last) + 1))
        self.x, self.govs, self.min_peers, self.first = wide.to_numpy(float), wide.index, min_peers, int(first)
        self.row, self.col = wide.index.get_indexer(gov_id), (year - first).to_numpy(int)

    def mean(self, span: tuple[int, int], least: int) -> np.ndarray:
        """For every place and year, the average over the years year+span[0] .. year+span[1] where at least `least` are on file."""
        return window_table(self.x, *span, least)

    def less_peers(self, change: np.ndarray) -> np.ndarray:
        """Take off the average change of the state's places of the same kind in the same years; missing where fewer than eight have one."""
        kind, out = peer_group(self.govs), np.full(change.shape, np.nan)
        for k in np.unique(kind):
            d = change[kind == k]
            n = np.isfinite(d).sum(axis=0)
            out[kind == k] = d - np.where(n >= self.min_peers, np.nansum(d, axis=0) / np.maximum(n, 1), np.nan)
        return out

    def at(self, values: np.ndarray) -> np.ndarray:
        """What `values` holds for each vote's place and year."""
        return np.where(self.row >= 0, values[np.maximum(self.row, 0), self.col], np.nan)


def scores(v: pd.DataFrame) -> pd.DataFrame:
    """Test scores in the spread between districts. A school year is named by its autumn; the base is that of the vote and the one before."""
    t, cols = pd.read_parquet(TABLES / "test_scores.parquet"), {}
    for tag, column in (("score", "score"), ("same_grades", "score_same_grades")):
        x = Table(t[t[column].notna()], column, v["gov_id"], v["date"].dt.year - (v["date"].dt.month < 7))
        base = x.mean((-1, 0), 1)
        cols |= {f"{tag}_1to4": x.at(x.mean((1, 4), 2) - base), f"{tag}_5to8": x.at(x.mean((5, 8), 2) - base), f"{tag}_before": x.at(x.mean((-3, -2), 1) - base)}
    return v.assign(**cols)


def freer(a: pd.DataFrame) -> pd.DataFrame:
    """Votes on alcohol, turned so that a positive margin is the freer choice. A question that forbids must say so in its title with a tag."""
    title = a["title"].fillna("")
    tagged = title.str.contains(TAG, regex=False)
    unclear = a[title.str.contains(FORBIDS, case=False, regex=True) & ~tagged & ~title.str.contains("yes=", regex=False)]
    if len(unclear):
        raise ValueError(f"{len(unclear)} votes on alcohol speak of forbidding but do not say what a yes does, for example {unclear['source'].iloc[0]}: {unclear['title'].iloc[0]}")
    return flip(a, tagged)


def percent(after: np.ndarray, before: np.ndarray) -> np.ndarray:
    middle = (after + before) / 2
    return np.where(middle > 0, 100 * (after - before) / np.where(middle > 0, middle, 1), np.nan)


def agencies() -> pd.DataFrame:
    """One police agency per place: the one with the most officers."""
    t = pd.read_parquet(TABLES / "police.parquet")
    size = t.groupby(["gov_id", "agency"])["officers"].mean().fillna(0).sort_values(ascending=False).reset_index().drop_duplicates("gov_id")
    return t.merge(size[["gov_id", "agency"]], on=["gov_id", "agency"])


def with_closed(t: pd.DataFrame) -> pd.DataFrame:
    """Zero officers for a small force from the year after its last report, in years in which the FBI has reports from its state, if it has been gone for
    three years or more. Not counted as closed is a force whose crimes are still printed later, one of ten officers or more (these seldom close, but
    some stop reporting), and one that left together with a tenth of its state's list."""
    staff, seen = t[t["officers_reported"].astype(bool)], t.groupby("gov_id")["year"].max()
    size = staff.assign(state=staff["gov_id"].str[1:3]).groupby(["state", "year"])["gov_id"].nunique()
    years = {s: x.index.get_level_values("year").to_numpy() for s, x in size.groupby(level="state")}
    rows = []
    for g, end, officers in staff.sort_values("year").drop_duplicates("gov_id", keep="last")[["gov_id", "year", "officers"]].itertuples(index=False):
        s = g[1:3]
        after = years[s][years[s] > end]
        if seen[g] <= end and officers < SMALL and len(after) and after[-1] >= end + 3 and size[s, after[0]] > 0.9 * size[s, end]:
            rows += [(g, y, 0.0) for y in after]
    return pd.concat([staff[["gov_id", "year", "officers"]], pd.DataFrame(rows, columns=["gov_id", "year", "officers"])], ignore_index=True)


def police(v: pd.DataFrame) -> pd.DataFrame:
    """Officers and crimes, in percent of the average of before and after."""
    t = agencies()
    staff, full, cols = t[t["officers_reported"].astype(bool)], t[t["months_reported"].eq(12)], {}
    for name, d in (("officers", staff), ("with_closed", with_closed(t).rename(columns={"officers": "with_closed"})), ("violent", full), ("property", full)):
        x = Table(d, name, v["gov_id"], v["date"].dt.year)
        before = x.mean(BEFORE, 2)
        cols[f"{name}_after"], cols[f"{name}_early"] = (x.at(x.less_peers(percent(x.mean(span, 2), before))) for span in (AFTER, EARLIER))
    return v.assign(**cols)


def crimes_after_alcohol(v: pd.DataFrame) -> list[dict]:
    """Crimes per 1,000 residents after a vote on alcohol sales. Places count by their residents, 3,000 at most."""
    a = freer(v[v["usable"] & v["mechanism"].eq("alcohol")]).assign(people=lambda d: np.exp(d["log_pop"]).clip(upper=CAP) / 1000)
    t = agencies()
    t = t[t["months_reported"].eq(12) & (t["population"] >= 100)]
    rows = []
    for name in ("violent", "property"):
        x = Table(t.assign(rate=1000 * t[name] / t["population"]), "rate", a["gov_id"], a["date"].dt.year)
        before = x.mean(BEFORE, 2)
        for span, when in ((AFTER, "years 1 to 3"), (EARLIER, "years 6 to 4 before (should be zero)")):
            d = ready(a.assign(y=winsor(x.at(x.less_peers(x.mean(span, 2) - before)))), "y", ["people"])
            r = rd(d.assign(w=d["w"] * d["people"]), "y")
            level, people = x.at(before), a["people"].fillna(0).to_numpy()
            rows.append(dict(sample=ALCOHOL, what=f"{NAMES[name]} per 1,000 residents, {when}", **r, smallest_detectable=POWER * r["se"],
                             usual=float(np.average(level[np.isfinite(level)], weights=people[np.isfinite(level)]))))
    return rows


def groups(v: pd.DataFrame) -> dict:
    """The samples of the plan, all from lists that pass the fairness screen."""
    new, any_money = sample_new_money(v), v[v["usable"] & v["is_money"] & v["mechanism"].ne("budget") & ~v["lowers"]]
    school, bond = new["gov_type"].eq("school_district"), new["mechanism"].isin(BONDS)
    names_police = lambda d: d[d["gov_type"].isin(["municipality", "township", "county"]) & d["title"].fillna("").str.contains(POLICE, case=False, regex=True)]
    return {"school bonds": new[school & bond], "other new school taxes": new[school & ~bond],
            "new money for police": names_police(new), "new or renewed money for police": names_police(any_money)}


def estimates(v: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    freer(v[v["usable"] & v["mechanism"].eq("alcohol")])                 # stops here, before the long part, if a title does not say what a yes does
    g = groups(v)
    jobs, tests = [], []
    for who in ("school bonds", "other new school taxes"):
        d = scores(g[who])
        for y, what in (("score_1to4", "test scores, years 1 to 4"), ("score_5to8", "test scores, years 5 to 8"), ("score_before", "test scores, years 3 to 2 before (should be zero)"),
                        ("same_grades_1to4", "test scores, years 1 to 4, allowing for the grades a district has"), ("same_grades_5to8", "test scores, years 5 to 8, allowing for the grades a district has")):
            jobs.append((d, dict(sample=who, what=what, published=PUBLISHED.get(y, np.nan) if who == "school bonds" else np.nan), dict(y=y)))
        heads = [("Test scores, years 1 to 4", "score_1to4", []), ("Test scores, years 5 to 8", "score_5to8", [])]
        tests.append(five_tests(d, heads, {"score_1to4": "score_before", "score_5to8": "score_before"}).assign(sample=who))
    for who in ("new money for police", "new or renewed money for police"):
        d = police(g[who])
        for y, what in (NAMES | {"with_closed": "full-time officers, forces that left the tables counted as closed"}).items():
            jobs += [(d, dict(sample=who, what=f"{what}, years 1 to 3"), dict(y=f"{y}_after")), (d, dict(sample=who, what=f"{what}, {EARLY}"), dict(y=f"{y}_early"))]
        if who == "new money for police":
            tests.append(five_tests(d, [("Full-time officers, years 1 to 3", "officers_after", [])], {"officers_after": "officers_early"}).assign(sample=who))
    deaths = [dict(sample=ALCOHOL, what=f"{r['outcome'][0].lower()}{r['outcome'][1:]}, {EARLY if r['when'] == 'before the vote' else r['when']}", **{k: x for k, x in r.items() if k not in ("question", "outcome", "when")})
              for r in road_deaths_after_alcohol(v)]
    t = pd.concat([run_jobs(jobs), pd.DataFrame(crimes_after_alcohol(v) + deaths)], ignore_index=True)
    t["holds_published"] = np.where(t["published"].notna() & t["lo"].notna(), (t["lo"] <= t["published"]) & (t["published"] <= t["hi"]), None)
    return t, pd.concat(tests, ignore_index=True)


def all_votes(unblind: bool) -> pd.DataFrame:
    """The study's votes and the fresh ones in one table; without `unblind` a coin picks the winners."""
    fresh = pd.read_parquet(PRIVATE / f"fresh_{'real' if unblind else 'blind'}.parquet")
    study = pd.read_parquet(ROOT / "data" / "interim" / "wide.parquet")
    names = [c for c in study.columns if c in fresh.columns]
    v = pd.concat([study[names], fresh[names]], ignore_index=True)
    if not unblind:
        v = scramble(v)
        v["passed"] = v["margin"] >= 0
    v["title"] = v["title"].fillna("") + np.where(v["vote_id"].isin(TURNED), f" [{TAG}]", "")
    return v[~(v["mechanism"].eq("alcohol") & v["title"].str.startswith("A yes ends it"))].reset_index(drop=True)      # a town closes its own liquor store: neither freer nor stricter


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--unblind", action="store_true")
    a = ap.parse_args(argv)
    folder = RESULTS / "extra" / ("real" if a.unblind else "blind")
    folder.mkdir(parents=True, exist_ok=True)
    v = all_votes(a.unblind)
    t, tests = estimates(v)
    for name, d in (("later", t), ("later_tests", tests)):
        d.to_csv(folder / f"{name}.csv", index=False)
        print(f"\n== {name}\n{d.round(3).to_string(max_colwidth=60)}")


if __name__ == "__main__":
    main()
