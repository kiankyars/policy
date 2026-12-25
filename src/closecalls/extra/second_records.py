"""Are the study's vote lists right? Each vote that a second, independent record also holds, side by side.

    python -m closecalls.extra.second_records              how often the two records agree, list by list
    python -m closecalls.extra.second_records --unblind    also the study's main number with the second record's votes put in
    python -m closecalls.extra.second_records --pairs      find the pairs again, for all lists of the study and all new ones, or only for the new lists named after it

common.compare finds the pairs by place, day and kind of question or by the amount, and never by looking at the yes share. They lie in
data/extra/second_source, or in data/interim/extra/second_source where one of the two lists may not be passed on. Some second records
were read by eye and are no lists: towns' yearly reports, school districts' own pages, an association's page. Their files stay as they are,
and so do the notes in *_traced.csv, which say who was right where two records differ. Plan: docs/extra_sources_plan.md, section 2.
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from ..analysis import ADJ, RESULTS, run_jobs, sample_new_money
from ..geo import ROOT
from ..panel import load_votes
from .common import PRIVATE, PUBLIC, SECOND, compare
from .fresh import load_extra
from .sources import LISTS, STUDY

APART = 0.1                                       # points: more than rounding
WORTH_SAYING = 0.4                                # percent: half of the main number's error bar, fixed in the plan


def find_pairs(only: list[str] | None = None) -> None:
    """Each list of the study beside each new list of the same states, and lists beside each other, the study's or new ones, where two of them cover the
    same votes. The second record is the one from the better source. New Jersey's pairs with LandVote were read by eye: its counties seldom print the amount."""
    link = ["gov_id", "linked", "link_how"]
    study, new = load_votes(), load_extra()
    jobs = [("landvote_vs_state_lists", study[study["source"].ne("landvote")], study[study["source"].eq("landvote")], False)]
    jobs += [(f"{a}_vs_{b}", study[study["source"].eq(a)], study[study["source"].eq(b)], False) for a, b in (("oh_osba", "oh_counties"), ("oh_osba", "oh_sos"), ("oh_sos", "oh_counties"))]
    for b, d in new.groupby("source"):
        shared = (PUBLIC / f"{b}.csv.gz").exists()
        jobs += [(f"{a}_vs_{b}", ours, d, not shared) for a, ours in study[study["state"].isin(d["state"].unique())].groupby("source") if (a, b) != ("landvote", "nj_counties")]
        jobs += [(f"{a}_vs_{b}", ours, d, not shared or not (PUBLIC / f"{a}.csv.gz").exists()) for a, ours in new[new["state"].isin(d["state"].unique())].groupby("source") if LISTS[a][0] > LISTS[b][0]]
    for name, ours, other, private in jobs:
        if only and not set(only) & set(name.split("_vs_")):
            continue
        compare(ours, other.drop(columns=link, errors="ignore"), name, private=private)


def pairs() -> pd.DataFrame:
    files = [f for folder in (SECOND, PRIVATE / "second_source") for f in sorted(folder.glob("*.csv")) if not f.stem.endswith(("_traced", "_parts", "summary"))]
    p = pd.concat([pd.read_csv(f, low_memory=False).assign(pair=f.stem) for f in files], ignore_index=True)
    lacks = {"vote_id", "same_winner"} - {*p.columns} or p[["vote_id", "same_winner"]].isna().all().loc[lambda x: x].index.tolist()
    if lacks:
        raise ValueError(f"no {lacks} in the second records")
    return p.assign(source=p["vote_id"].str.rsplit("-", n=1).str[0], differ=~p["same_winner"].astype("boolean").fillna(True).astype(bool))


def traced() -> pd.DataFrame:
    """What looking at both originals showed, for the pairs that did not agree."""
    files = [f for folder in (SECOND, PRIVATE / "second_source") for f in sorted(folder.glob("*_traced.csv"))]
    return pd.concat([pd.read_csv(f).assign(pair=f.stem.removesuffix("_traced")) for f in files], ignore_index=True) if files else pd.DataFrame(columns=["vote_id", "finding", "pair"])


def by_list(p: pd.DataFrame, t: pd.DataFrame) -> pd.DataFrame:
    """One line per list, the study's and the extra ones. A vote with several second records counts once, by its worst one. Some records name the
    winner and no counts: they say nothing on how far apart the shares are."""
    not_a_pair = {(v, k) for v, k, f in zip(t["vote_id"], t["pair"], t["finding"]) if str(f).startswith(("both right", "both partial"))}
    p = p[[(v, k) not in not_a_pair for v, k in zip(p["vote_id"], p["pair"])]]
    one = p.sort_values(["differ", "points_apart"], ascending=False).drop_duplicates("vote_id")
    near = one[one["margin"].abs() < 5]
    f = lambda d: pd.Series(dict(votes=len(d), other_winner=int(d["differ"].sum()), with_share=int(d["points_apart"].notna().sum()),
                                 within_a_tenth=(d["points_apart"].dropna() <= APART).mean(), within_a_point=(d["points_apart"].dropna() <= 1).mean()))
    out = one.groupby("source")[["differ", "points_apart"]].apply(f)
    out = out.join(near.groupby("source").agg(close=("vote_id", "size"), close_other_winner=("differ", "sum")))
    wrong = t[t["finding"].eq("second right")].merge(p[["vote_id", "pair", "source", "differ"]], on=["vote_id", "pair"]).drop_duplicates("vote_id")
    known = t.loc[t["finding"].astype(str).str.startswith(("second right", "study right", "ours right", "both")), "vote_id"]
    out["other_winner_not_traced"] = one[one["differ"] & ~one["vote_id"].isin(known)].groupby("source").size()
    out["study_found_wrong"] = wrong.groupby("source").size()
    out["of_them_wrong_winner"] = wrong[wrong["differ"]].groupby("source").size()
    counts = [c for c in out if not c.startswith("within")]
    out[counts] = out[counts].fillna(0)
    return out.reset_index().assign(in_study=lambda d: d["source"].isin(STUDY))


def differing(p: pd.DataFrame, t: pd.DataFrame) -> pd.Series:
    """The share of yes votes in the second record, by vote, wherever the two records differ. It is empty where both have the same share, or the second
    has none, and yet name another winner: then something else decided, such as a turnout rule. Left aside are pairs of which a look at the originals
    showed that the study is right, or that they are two different questions."""
    known = p[["vote_id", "pair"]].merge(t.drop_duplicates(["vote_id", "pair"]), how="left", on=["vote_id", "pair"])["finding"].astype(str).to_numpy()
    settled = pd.Series(known).str.startswith(("study right", "ours right", "both right", "both partial")).to_numpy()
    p = p.assign(sure=known == "second right")[~settled & ((p["points_apart"] > APART) | p["differ"]).to_numpy()]
    p = p.sort_values(["sure", "points_apart"], ascending=[False, True]).drop_duplicates("vote_id").set_index("vote_id")
    return p["yes_share_2"].where(p["points_apart"] > APART)


def main_number(p: pd.DataFrame, t: pd.DataFrame) -> pd.DataFrame:
    """The study's main number as it stands, with the second record's share where the two differ, and without the votes on which they differ."""
    v = pd.read_parquet(ROOT / "data" / "interim" / "wide.parquet")
    s = sample_new_money(v)
    shares = differing(p, t)
    hit = s["vote_id"].isin(shares.index)
    other = s["vote_id"].map(shares) - s["threshold"]
    kw = dict(y="hv_3", covs=ADJ)
    second = s.assign(margin=np.where(hit, other, s["margin"]))
    t = run_jobs([(s, dict(votes_used="as in the study"), kw), (second[second["margin"].notna()], dict(votes_used="the second record where the two differ"), kw),
                  (s[~hit], dict(votes_used="without the votes on which the two differ"), kw)])
    t[["est", "se", "lo", "hi"]] *= 100
    return t.assign(votes_that_differ=int(hit.sum()), moves_by=t["est"] - t["est"].iloc[0], worth_saying=(t["est"] - t["est"].iloc[0]).abs() > WORTH_SAYING)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--unblind", action="store_true")
    ap.add_argument("--pairs", nargs="*", metavar="LIST")
    a = ap.parse_args(argv)
    if a.pairs is not None:
        return find_pairs(a.pairs)
    folder = RESULTS / "extra" / "real"
    folder.mkdir(parents=True, exist_ok=True)
    p, t = pairs(), traced()
    out = by_list(p, t)
    out.to_csv(folder / "second_records.csv", index=False)
    print(out.round(3).to_string())
    if a.unblind:
        m = main_number(p, t)
        m.to_csv(folder / "second_records_main.csv", index=False)
        print(m.round(3).to_string())


if __name__ == "__main__":
    main()
