"""Are the study's vote lists right? Each vote that a second, independent record also holds, side by side.

    python -m closecalls.extra.second_records              how often the two records agree, list by list
    python -m closecalls.extra.second_records --unblind    also the study's main number with the second record's votes put in
    python -m closecalls.extra.second_records --pairs      find the pairs again, for all lists of the study and all new ones, or only for the new lists named after it

common.compare finds the pairs by place, day and kind of question or by the amount, and never by looking at the yes share. They lie in
data/extra/second_source, or in data/interim/extra/second_source where one of the two lists may not be passed on. Some second records
were read by eye and are no lists: towns' yearly reports, school districts' own pages, an association's page. Their files stay as they are,
and so do the notes in *_traced.csv, which say who was right where two records differ. Files named *_looked_up.csv hold votes that were picked
because they are close, and whose official count was then looked for one by one (looked_up_summary.csv has them all, found or not). They go into the
main number like all others, but are counted apart: picked votes do not show how often a list is wrong. Plan: docs/extra_sources_plan.md, section 2.
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from ..analysis import ADJ, RESULTS, run_jobs, sample_new_money
from ..geo import ROOT
from ..panel import load_votes
from .common import LAST, PRIVATE, PUBLIC, SECOND, compare, county_shares
from .fresh import load_extra
from .sources import RANK, STUDY

APART = 0.1                                       # points: more than rounding
WORTH_SAYING = 0.4                                # percent: half of the main number's error bar, fixed in the plan
LOOKED_UP = "_looked_up"
COUNTED = ["official count", "recount", "newspaper on the official count"]       # looked-up records that give the final count, not only the winner
USED_BEFORE = {"ca_ceda_vs_debtwatch_all", "tx_brb_comptroller", "wa_sos_vs_school_office"}      # second records from sources that had already helped to mend the study's own lists
BOOKS = {"oh_osba_vs_oh_income_taxes", "oh_sos_vs_oh_income_taxes", "or_osba_vs_or_tax_tables", "or_osba_vs_last_portland_in_force", "tx_brb_vs_debt_table", "mn_sales_taxes_vs_state_lists",
         "ia_sales_taxes_vs_state_sheet", "mo_property_taxes_vs_auditor_rates"}      # books on taxes in force and bonds sold: they have no counts, and a rule says from them who won
EARLY, NEAREST = ["oh_osba", "or_osba"], 0.5      # lists that often print the count of election night; points from the line at which that may name the wrong winner
FILLED_IN, WIDER = ["oh_osba", "or_osba", "tx_brb", "mi_treasury", "landvote", "nd_leg"], 3.0      # lists that can lack one county's votes; points from the line up to which that was looked into


def find_pairs(only: list[str] | None = None) -> None:
    """Each list of the study beside each new list of the same states, and lists beside each other, the study's or new ones, where two of them cover the
    same votes. The second record is the one from the better source. New Jersey's pairs with LandVote were read by eye: its counties seldom print the amount."""
    link = ["gov_id", "linked", "link_how"]
    study, new = load_votes(), load_extra((PUBLIC, PRIVATE, LAST))
    late = study["source"].eq("or_osba") & study["date"].dt.dayofweek.eq(2)                            # 45 votes in Oregon's list are dated a day late, on a Wednesday
    study["date"] = study["date"].where(~late, study["date"] - pd.Timedelta(days=1))
    jobs = [("landvote_vs_state_lists", study[study["source"].ne("landvote")], study[study["source"].eq("landvote")], False)]
    jobs += [(f"{a}_vs_{b}", study[study["source"].eq(a)], study[study["source"].eq(b)], False) for a, b in (("oh_osba", "oh_counties"), ("oh_osba", "oh_sos"), ("oh_sos", "oh_counties"))]
    for b, d in new.groupby("source"):
        shared = not (PRIVATE / f"{b}.csv.gz").exists()
        jobs += [(f"{a}_vs_{b}", ours, d, not shared) for a, ours in study[study["state"].isin(d["state"].unique())].groupby("source") if (a, b) != ("landvote", "nj_counties")]
        jobs += [(f"{a}_vs_{b}", ours, d, not shared or (PRIVATE / f"{a}.csv.gz").exists()) for a, ours in new[new["state"].isin(d["state"].unique())].groupby("source") if RANK[a] > RANK[b]]
    for name, ours, other, private in jobs:
        if only and not set(only) & set(name.split("_vs_")):
            continue
        compare(ours, other.drop(columns=link, errors="ignore"), name, private=private)


def pairs() -> pd.DataFrame:
    files = [f for folder in (SECOND, PRIVATE / "second_source") for f in sorted(folder.glob("*.csv")) if not f.stem.endswith(("_traced", "_parts", "summary"))]
    each = [pd.read_csv(f, low_memory=False).drop(columns="finding", errors="ignore").assign(pair=f.stem) for f in files]         # who was right stands in *_traced.csv alone
    for d in each:
        if len(d) and not d.reindex(columns=["vote_id", "same_winner"]).notna().any().all():
            raise ValueError(f"no vote_id or same_winner in {d['pair'].iloc[0]}")
    p = pd.concat(each, ignore_index=True)
    share = lambda yes, no: 100 * p[yes] / (p[yes] + p[no]) if {yes, no} <= {*p.columns} else np.nan                  # a few files have the counts only
    for col, value in (("yes_share", lambda: share("yes", "no")), ("yes_share_2", lambda: share("yes_2", "no_2")), ("margin", lambda: p["yes_share"] - p["threshold"])):
        if {"yes", "yes_2", "threshold"} <= {*p.columns}:
            p[col] = p[col].fillna(value()) if col in p else value()
    return p.assign(source=p["vote_id"].str.rsplit("-", n=1).str[0], differ=~p["same_winner"].astype("boolean").fillna(True).astype(bool))


def traced() -> pd.DataFrame:
    """What looking at both originals showed, for the pairs that did not agree."""
    files = [f for folder in (SECOND, PRIVATE / "second_source") for f in sorted(folder.glob("*_traced.csv"))]
    return pd.concat([pd.read_csv(f).assign(pair=f.stem.removesuffix("_traced")) for f in files], ignore_index=True) if files else pd.DataFrame(columns=["vote_id", "finding", "pair"])


def of_the_study(p: pd.DataFrame, t: pd.DataFrame, used: pd.Series) -> pd.DataFrame:
    """The pairs as seen from the copy of the vote that the study uses (its ids are in `used`), with what a look at the originals showed. Some votes stand
    in two or three lists of the study. Then a pair may be filed under a copy that the study threw out. Where the other half is the copy it kept, the
    pair is turned around. `one` is the same for all copies of a vote."""
    p = p.merge(t.drop_duplicates(["vote_id", "pair"])[["vote_id", "pair", "finding"]], how="left", on=["vote_id", "pair"])
    p[["finding", "vote_id_2"]] = p.reindex(columns=["finding", "vote_id_2"]).fillna("").astype(str)
    of = {}

    def first(x):
        while of.setdefault(x, x) != x:
            x = of[x]
        return x
    for a, b in p.loc[p["vote_id_2"].str.rsplit("-", n=1).str[0].isin(STUDY), ["vote_id", "vote_id_2"]].itertuples(index=False):
        of[first(b)] = first(a)
    p["one"] = p["vote_id"].map(first)
    turn = ~p["vote_id"].isin(used) & p["vote_id_2"].isin(used)
    p["yes_share_2"] = p["yes_share_2"].where(~turn, p["yes_share"])
    p["vote_id"] = p["vote_id"].where(~turn, p["vote_id_2"])
    p.loc[turn, "finding"] = p.loc[turn, "finding"].replace({"study right": "second right", "second right": "study right"})
    return p


def in_all(p: pd.DataFrame) -> pd.DataFrame:
    """How many different votes have a second record, on how many of them it names another winner, and what a closer look showed for these: the study is
    wrong, the study is right, or it could not be settled. The same for votes whose shares lie more than a point apart, few of which were traced. And how
    many votes rest on second records from sources that the study had used before, so that they could hardly show a mistake. And how many were held against
    books on taxes and debts, with how many the book does not fit, and in how many of these the study is wrong."""
    p = p[~p["finding"].str.startswith(("both right", "both partial"))]

    def who_was_right(d):
        f = d.groupby("one")["finding"].agg(set)
        wrong = f.map(lambda x: "second right" in x).astype(bool)
        right = ~wrong & f.map(lambda x: bool(x & {"study right", "ours right"})).astype(bool)
        return f, wrong, right
    other, wrong, right = who_was_right(p[p["differ"]])
    far, far_wrong, far_right = who_was_right(p[p["points_apart"] > 1])
    apart = p.groupby("one")["points_apart"].max().dropna()
    before = p.groupby("one")["pair"].agg(lambda x: set(x) <= USED_BEFORE).astype(bool)
    books = p[p["pair"].isin(BOOKS)]
    no_fit = books.loc[books["differ"], "one"].unique()
    return pd.DataFrame([dict(votes=p["one"].nunique(), other_winner=len(other), wrong_winner=int(wrong.sum()), right_winner=int(right.sum()), not_settled=int((~wrong & ~right).sum()),
                              with_share=len(apart), apart_a_tenth=int((apart > APART).sum()), apart_a_point=len(far), far_study_wrong=int(far_wrong.sum()), far_study_right=int(far_right.sum()),
                              far_open=int((~far_wrong & ~far_right & far.map(lambda x: "cannot tell" in x).astype(bool)).sum()),
                              used_before=int(before.sum()), used_before_wrong=int((wrong & before.reindex(wrong.index)).sum()),
                              books=books["one"].nunique(), books_other_winner=len(no_fit), books_wrong=int(wrong.reindex(no_fit).sum()))])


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


def looked_up(p: pd.DataFrame, asked: pd.DataFrame) -> pd.DataFrame:
    """The votes whose official count was looked for one by one: how many, for how many another record names the winner, for how many of these it has the final
    count, and how many have another winner. `asked` has all of them and says why each was picked (`picked`: "nearest" to the line, or a place in "several"
    counties) and what was found (`kind`). `p` has the pairs that were found."""
    p = p[~p["finding"].str.startswith("both right")].drop_duplicates("vote_id")
    found = asked[["vote_id", "picked", "source", "kind"]].merge(p[["vote_id", "differ", "finding"]], on="vote_id")
    found = found.assign(wrong=found["differ"] & found["finding"].eq("second right"), counted=found["kind"].isin(COUNTED))
    found = found.groupby(["picked", "source"]).agg(found=("vote_id", "size"), counted=("counted", "sum"), other_winner=("differ", "sum"), wrong_winner=("wrong", "sum"))
    return asked.groupby(["picked", "source"]).size().rename("asked").to_frame().join(found).fillna(0).astype(int).reset_index()


# Final counts of votes whose winner another source had settled (docs/deviations.md). They came to light too late for the pair files. Yes, no.
FOUND_LATER = {"tx_brb-6f2a110f49": (1764, 1819), "oh_osba-38e44fb380": (1742, 1992), "oh_osba-cdd4fc9e26": (538, 536)}


def differing(p: pd.DataFrame) -> pd.Series:
    """The share of yes votes in the second record, by vote, wherever the two records differ. It is empty where both have the same share, or the second
    has none, and yet name another winner: then something else decided, such as a turnout rule. Left aside are pairs of which a look at the originals
    showed that the study is right, or that they are two different questions."""
    settled = p["finding"].str.startswith(("study right", "ours right", "both right", "both partial"))
    p = p.assign(sure=p["finding"].eq("second right"))[~settled & ((p["points_apart"] > APART) | p["differ"])]
    p = p.sort_values(["sure", "points_apart"], ascending=[False, True]).drop_duplicates("vote_id").set_index("vote_id")
    later = pd.Series({k: 100 * yes / (yes + no) for k, (yes, no) in FOUND_LATER.items() if k in p.index}, dtype=float)
    return p["yes_share_2"].where(p["points_apart"] > APART).fillna(later)


def other_line(p: pd.DataFrame) -> pd.Series:
    """The share that was needed as the second record has it, by vote, where it is another one than in the study. Left aside are pairs that a closer look has settled for the study."""
    settled = p["finding"].str.startswith(("study right", "ours right", "both right", "both partial"))
    return p[~settled & ((p["threshold_2"] - p["threshold"]).abs() > 0.5)].drop_duplicates("vote_id").set_index("vote_id")["threshold_2"]


def may_lack_a_county(s: pd.DataFrame, confirmed: pd.Series, shares: dict[str, dict[str, float]]) -> pd.Series:
    """Close votes that nobody else confirms, from lists that others fill in, in places with more than 5% of their residents in a second county.
    Before 2005 the school districts of Michigan ran their own elections and counted all their voters."""
    several = s["gov_id"].map(lambda g: max(shares[g].values()) < 0.95 * sum(shares[g].values()) if g in shares else False).astype(bool)
    own_count = s["source"].eq("mi_treasury") & (pd.to_datetime(s["date"]).dt.year < 2005)
    return s["source"].isin(FILLED_IN) & (s["margin"].abs() <= WIDER) & several & ~own_count & ~s["vote_id"].isin(confirmed)


def main_number(p: pd.DataFrame, v: pd.DataFrame) -> pd.DataFrame:
    """The study's main number as it stands, with the second record's share where the two differ, without the votes on which they differ, and without
    the votes whose winner is less certain and that nobody else confirms: the nearest ones of the two school boards associations, and close ones that may lack a county.
    Then with only the wrong winners put right, or left out where nothing but the winner is known, and with the share that the second record says was needed.
    Where both records name the same winner and the second one's own numbers say otherwise, those numbers are a slip, and the study's row stays."""
    s = sample_new_money(v)
    shares, wrong, needed = differing(p), differing(p[p["differ"] & p["finding"].eq("second right")]), other_line(p)
    hit, bad, line = (s["vote_id"].isin(x.index) for x in (shares, wrong, needed))
    alone = s["source"].isin(EARLY) & (s["margin"].abs() <= NEAREST) & ~s["vote_id"].isin(p["vote_id"])
    lacking = may_lack_a_county(s, p["vote_id"], county_shares())
    other, righted, moved = s["vote_id"].map(shares) - s["threshold"], s["vote_id"].map(wrong) - s["threshold"], s["margin"] + s["threshold"] - s["vote_id"].map(needed)
    same = ~s["vote_id"].isin(p.loc[p["differ"], "vote_id"])
    slip = lambda margin: same & ((margin >= 0) != (s["margin"] >= 0))
    kw = dict(y="hv_3", covs=ADJ)
    put, line = hit & ~slip(other), line & ~slip(moved)
    second, mended, lines = (s.assign(margin=np.where(which, margin, s["margin"])) for which, margin in ((put, other), (bad, righted), (line, moved)))
    t = run_jobs([(s, dict(votes_used="as in the study"), kw), (second[second["margin"].notna()], dict(votes_used="the second record where the two differ"), kw),
                  (s[~hit], dict(votes_used="without the votes on which the two differ"), kw),
                  (s[~alone], dict(votes_used="without the nearest votes that only a school boards association counts"), kw),
                  (s[~lacking], dict(votes_used="without close votes that may lack a county and that nobody else confirms"), kw),
                  (mended[mended["margin"].notna()], dict(votes_used="only the wrong winners put right, or left out where no count is known"), kw),
                  (lines, dict(votes_used="the share that was needed as the second record has it"), kw)])
    t[["est", "se", "lo", "hi"]] *= 100
    known = s[bad & s[["hv_3", *ADJ]].notna().all(axis=1)]["vote_id"]                       # what became of the wrong winners in the row on them
    same_share = known[known.map(wrong).isna()].isin(p.loc[p["points_apart"].le(APART), "vote_id"])
    fate = dict(put_right=int(known.map(wrong).notna().sum()), failed_by_a_rule=int(same_share.sum()), no_count=int((~same_share).sum()), no_home_values=int(bad.sum() - len(known)))
    row = t["votes_used"].str.startswith("only the wrong winners")
    t = t.assign(**{k: pd.Series(n, index=t.index[row]) for k, n in fate.items()})
    return t.assign(votes_changed=[int(x.sum()) for x in (hit & False, put, hit, alone, lacking, bad, line)], moves_by=t["est"] - t["est"].iloc[0], worth_saying=(t["est"] - t["est"].iloc[0]).abs() > WORTH_SAYING)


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
    p["margin"] = p["margin"].fillna(p["vote_id"].map(pd.concat([load_votes(), load_extra((PUBLIC, PRIVATE, LAST))]).drop_duplicates("vote_id").set_index("vote_id")["margin"]))      # a few files say only who won
    picked = lambda d: d["pair"].str.endswith(LOOKED_UP)
    out = by_list(p[~picked(p)], t)
    out.to_csv(folder / "second_records.csv", index=False)
    v = pd.read_parquet(ROOT / "data" / "interim" / "wide.parquet", columns=None if a.unblind else ["vote_id"])
    p = of_the_study(p[p["source"].isin(STUDY)], t, v["vote_id"])
    asked = pd.read_csv(PRIVATE / "second_source" / "looked_up_summary.csv")
    also = int(asked["vote_id"].map(dict(zip(p["vote_id"], p["one"]))).isin(p.loc[~picked(p), "one"]).sum())
    total, near = in_all(p[~picked(p)]).assign(wrong_winner_with_looked_up=in_all(p)["wrong_winner"], looked_up=len(asked), looked_up_also_above=also), looked_up(p[picked(p)], asked)
    total.to_csv(folder / "second_records_total.csv", index=False)
    near.to_csv(folder / "second_records_looked_up.csv", index=False)
    print(out.round(3).to_string(), total.to_string(index=False), near.to_string(index=False), sep="\n\n")
    if a.unblind:
        m = main_number(p, v)
        m.to_csv(folder / "second_records_main.csv", index=False)
        print(m.round(3).to_string())


if __name__ == "__main__":
    main()
