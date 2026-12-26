"""Shared last step for the extra vote lists: the study's own checks, plus one for counts that cover only part of a government.

A module of this folder has fetch() (downloads through closecalls.extra.web.get) and load(), which returns the columns of
closecalls.schema.RAW_COLUMNS and one more:

covers   "all" where the source shows the votes of the whole government; else the five-digit codes of the counties whose votes
         are in the counts, joined by "|". A county's report leaves out the voters of a city or school district who live across
         the county line, so such a question is refused unless the counties named hold at least 99.5% of the residents.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd

from ..geo import ROOT, STATE_FIPS, link
from ..schema import finish, report
from ..votes.common import without_names
from ..votes.private import cut

PUBLIC = ROOT / "data" / "extra" / "votes"          # committed: public election records
PRIVATE = ROOT / "data" / "interim" / "extra"       # not committed: the source gives no license to pass the list on
LAST = ROOT / "data" / "extra" / "votes_last"       # lists whose names begin with "last_": read after the results were known, and kept apart from the fresh votes
SECOND = ROOT / "data" / "extra" / "second_source"  # the study's votes beside a second record of the same vote
NOT_SHARED = {"co_clarity", "landvote", "nd_leg", "oh_osba", "oh_sos", "or_osba"}      # lists that we may not pass on
NEARLY_ALL = 0.995
SCALE = 10_000                                      # percentages without counts are carried as votes out of 10,000


@lru_cache(maxsize=1)
def county_shares() -> dict[str, dict[str, float]]:
    """How a government's residents are spread over counties, from its census tracts."""
    a = pd.read_parquet(ROOT / "data" / "interim" / "area_weights.parquet", columns=["gov_id", "unit", "unit_id", "weight"])
    a = a[a["unit"].eq("tract")].assign(county=lambda d: d["unit_id"].str[:5])
    s = a.groupby(["gov_id", "county"])["weight"].sum()
    s = s / s.groupby("gov_id").transform("sum")
    out: dict[str, dict[str, float]] = {}
    for (g, c), w in s.items():
        out.setdefault(g, {})[c] = float(w)
    return out


def share_covered(gov_id, covers: str) -> float:
    """Share of the government's residents who live in the counties whose votes were counted; NaN where that is not known."""
    if covers == "all":
        return 1.0
    if not isinstance(gov_id, str):
        return np.nan
    counties = set(str(covers).split("|"))
    if gov_id[0] == "C":
        return float(gov_id[1:] in counties)
    if gov_id in county_shares():
        return sum(w for c, w in county_shares()[gov_id].items() if c in counties)
    return np.nan                                     # for example a school district that has closed: nobody knows here which counties it reached into


def _as_counts(raw: pd.DataFrame, rounding: float) -> pd.DataFrame:
    """Percentages (column yes_share) as votes out of 10,000. Rounding must not put a stated winner on the losing side."""
    share, need, won = raw["yes_share"].astype(float), raw["threshold"].astype(float), raw["passed"].astype("boolean")
    least = need + np.where(np.isclose(need, 50), 0.01, 0.0)
    up = won.fillna(False) & (share < least) & (least - share <= rounding + 1e-9)
    down = ~won.fillna(True) & (share >= need) & (share - need <= rounding + 1e-9)
    share = share.where(~up, least).where(~down, need - 0.01)
    yes = (share * SCALE / 100).round()
    return raw.assign(yes=yes, no=SCALE - yes)


def save_extra(source: str, raw: pd.DataFrame, public: bool, percent_only: float | None = None, lost_above: str | None = None) -> pd.DataFrame:
    """Check, link and save. `percent_only` is the rounding error of the printed percentages, for sources without counts.

    Where a law asks for a minimum turnout, a question can win its majority and still fail. The checks throw such a vote out, while the ones that
    simply lost on the same low turnout would stay, and the list would show too many defeats. So both must go: leave `passed` empty for every question
    under such a rule whose turnout was too low, or not known, whoever won (votes/or_osba.py does so). `lost_above` says why, if there is another reason.
    """
    if percent_only is not None and percent_only > 0.0501:
        raise ValueError("percentages without a decimal: too coarse for close votes (docs/extra_sources_plan.md, section 1)")
    bad = raw.loc[~raw["covers"].astype(str).str.fullmatch(r"all|\d{5}(\|\d{5})*"), "covers"].unique()
    if len(bad):
        raise ValueError(f"covers must be 'all' or county codes joined by '|': {bad[:5]}")
    wrong = raw[~raw["covers"].astype(str).str[:2].isin(["al", *STATE_FIPS.values()])]
    if len(wrong):
        raise ValueError(f"no such state code in covers: {wrong['covers'].unique()[:5]}")
    if percent_only is not None:
        raw = _as_counts(raw, percent_only)
    raw = raw.reset_index(drop=True)
    refs = raw["source_ref"].astype(str)
    if refs.duplicated().any():
        raise ValueError(f"source_ref must say which row it is: {refs[refs.duplicated()].iloc[:3].tolist()}")
    clean, rejected = finish(raw)
    odd = rejected[rejected["reason"].astype(str).str.startswith("official result contradicts") & (rejected["margin"] >= 0)]
    if len(odd) and not lost_above:
        r = odd.iloc[0]
        raise ValueError(f"{source}: {len(odd)} questions had enough yes votes and are marked as lost, for example {r['gov_name']}, {r['date']:%Y-%m-%d}, {r['yes']:.0f} to {r['no']:.0f}. "
                         "Is there a turnout rule? See the note in common.save_extra. If not, say why with lost_above='...'.")
    covers = raw.assign(source_ref=refs).set_index("source_ref")["covers"]
    clean, rejected = (d.assign(covers=d["source_ref"].astype(str).map(covers)) for d in (clean, rejected))
    clean = link(clean)
    seen = pd.Series([share_covered(g, c) for g, c in zip(clean["gov_id"], clean["covers"])], index=clean.index)
    own = clean["gov_type"].ne("special_district") & clean["gov_id"].notna() & ~clean["gov_id"].astype(str).str.startswith("X")
    part = own & clean["covers"].ne("all") & ~(seen >= NEARLY_ALL)
    rejected = pd.concat([rejected, clean[part].assign(reason=np.where(seen[part].isna(), "not known whether other counties voted too", "only some of the government's voters"))],
                         ignore_index=True)
    clean = clean[~part].reset_index(drop=True)
    clean["title"], rejected["title"] = without_names(clean["title"]), without_names(rejected["title"])
    clean["title"] = cut(clean)
    if percent_only is not None:
        for d in (clean, rejected):
            d[["yes", "no", "votes_cast"]] = np.nan
    folder = LAST if source.startswith("last_") else PUBLIC if public else PRIVATE
    folder.mkdir(parents=True, exist_ok=True)
    for d, end in ((clean, ""), (rejected, ".rejected")):
        d.to_csv(folder / f"{source}{end}.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})      # without the time, so that a second build gives the same bytes
    print(f"== {source}\n{report(clean, rejected)}")
    can = clean["gov_type"].ne("special_district")
    print(f"linked to a government id: {clean.loc[can, 'linked'].mean():.1%} of {can.sum():,} questions")
    miss = clean[can & ~clean["linked"]].groupby(["state", "gov_name", "gov_type", "link_how"]).size().sort_values(ascending=False)
    if len(miss):
        print("largest unlinked:", "; ".join(f"{s} {n} ({t}) [{h}] x{k}" for (s, n, t, h), k in miss.head(15).items()))
    return clean


# ------------------------------------------------------------------ the same vote in two records
def yes_in_percent(d: pd.DataFrame) -> pd.Series:
    """From the counts of a record where it has them, else the percentage it prints. Some lists have counts for a part of their votes, or for none."""
    printed = pd.to_numeric(d["yes_share"], errors="coerce") if "yes_share" in d else pd.Series(np.nan, index=d.index)
    return (100 * d["yes"].astype(float) / (d["yes"].astype(float) + d["no"].astype(float))).fillna(printed) if "yes" in d else printed


def compare(ours: pd.DataFrame, other: pd.DataFrame, name: str, private: bool = False) -> pd.DataFrame:
    """The study's votes beside a second record of the same votes. Saves the pairs to data/extra/second_source/<name>.csv, or to
    data/interim/extra/second_source where one of the two lists may not be passed on (`private`, or a list named in NOT_SHARED).

    `other` needs state, date, gov_name, gov_type, county (may be empty), title, source_ref, and yes and no or yes_share; passed and
    amount if known. A pair is safe where place, day and kind of question (money or not) single out one question in each record, or
    where the amounts do. Shares are never used to choose a partner: that would hide the errors we are looking for.
    """
    money = {"property_tax", "bond", "levy_limit_override", "debt_exclusion", "capital_exclusion", "sales_tax", "income_tax", "other_tax", "budget"}
    b = other.copy().reset_index(drop=True)
    b["date"] = pd.to_datetime(b["date"])
    b = link(b)
    b["yes_share"] = yes_in_percent(b)
    for c in ("yes", "no", "passed", "amount"):
        if c not in b:
            b[c] = np.nan
    b["_money"] = b["mechanism"].isin(money) if "mechanism" in b else True
    a = ours[ours["gov_id"].notna()].assign(_money=lambda d: d["is_money"].astype(bool))
    a, b = (d.assign(_n=d.groupby(["gov_id", "date", "_money"])["gov_id"].transform("size")) for d in (a, b[b["gov_id"].notna()]))
    b["vote_id_2"] = b["vote_id"] if "vote_id" in b else ""                                     # its own id, where the second record comes from a list too
    cols = ["gov_id", "date", "_money", "_n", "source_ref", "title", "yes", "no", "yes_share", "passed", "amount"]
    m = a[[*cols, "vote_id", "source", "gov_name", "threshold", "margin"]].merge(b[[*cols, "vote_id_2"]], on=["gov_id", "date", "_money"], suffixes=("", "_2"))
    m["how"] = np.where((m["_n"] == 1) & (m["_n_2"] == 1), "one question in each", "")
    x, y = pd.to_numeric(m["amount"], errors="coerce"), pd.to_numeric(m["amount_2"], errors="coerce")
    same = (x > 0) & np.isclose(x, y, rtol=0.002)
    alone = same & (same.groupby(m["vote_id"]).transform("sum") == 1) & (same.groupby(m["source_ref_2"]).transform("sum") == 1)
    m.loc[alone & m["how"].eq(""), "how"] = "same amount"
    # The Massachusetts revenue list has no preservation surcharges: such a question on the same day is another one.
    m.loc[m["source"].eq("ma_dls") & m["title_2"].astype(str).str.contains("Community Preservation"), "how"] = ""
    m = m[m["how"].ne("")].drop(columns=["_money", "_n", "_n_2"])
    m["points_apart"] = (m["yes_share"] - m["yes_share_2"]).abs()
    met = np.where(np.isclose(m["threshold"], 50), m["yes_share_2"] > 50, m["yes_share_2"] >= m["threshold"] - 0.005)
    m["passed_2"] = m["passed_2"].astype("boolean").where(m["passed_2"].notna(), pd.Series(met, index=m.index).where(m["yes_share_2"].notna()).astype("boolean"))
    m["same_winner"] = m["passed"].astype("boolean") == m["passed_2"]
    if m.empty:
        print(f"{name}: no vote found in both")
        return m
    folder = PRIVATE / "second_source" if private or NOT_SHARED & {*m["source"], *b.get("source", [])} else SECOND
    folder.mkdir(parents=True, exist_ok=True)
    m = m.sort_values(["date", "gov_id", "vote_id"])
    m.to_csv(folder / f"{name}.csv", index=False)
    s = m["points_apart"].dropna()
    print(f"{name}: {len(m):,} votes found in both; same winner {m['same_winner'].mean():.2%} ({(~m['same_winner'].fillna(True)).sum()} differ); "
          f"share within 0.1 point {(s <= 0.1).mean():.1%}, within 1 point {(s <= 1).mean():.1%}, {(s > 1).sum()} further apart")
    return m
