"""What places do after a narrow loss: how soon they ask again, for how much, and how the next try ends.

    python -m closecalls.after_a_loss [--unblind]

This describes votes; it is not an experiment. A place that comes back with a smaller request may differ from one that repeats
the old one, so the win rates say what usually happens, not what a smaller request would do. Later votes that a list may have
missed count as "did not ask", which makes the shares too low. Later votes of unknown kind count as new, though some are
renewals, which makes them too high.
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd
import statsmodels.api as sm

from .analysis import RESULTS, sample_new_money
from .geo import ROOT

YEARS, CLOSE = 3, 5.0
DEBT = ["bond", "debt_exclusion"]
SAME = 0.05                                                    # a request within five percent of the old one is "the same"


def second_try(v: pd.DataFrame) -> pd.DataFrame:
    """One row per government and day on which a new tax or bond narrowly lost, with the next question for the same purpose.

    Where several questions lost that day, the closest one counts; where several were asked on the next day, the one closest in size.
    """
    s = sample_new_money(v)
    s = s.assign(size=np.log(s["amount"].where(s["amount"] > 0).astype(float)))
    lost = s[~s["passed"] & (s["margin"] > -CLOSE)].sort_values("margin", ascending=False).drop_duplicates(["gov_id", "date"])
    won_that_day = s[s["passed"]].groupby(["gov_id", "date", "purpose"]).size().rename("won_too").reset_index()
    lost = lost.merge(won_that_day, how="left", on=["gov_id", "date", "purpose"])
    lost = lost[lost["won_too"].isna()]                         # another question for the same purpose won: nothing to try again
    lost = lost[lost["date"] <= s["date"].max() - pd.DateOffset(years=YEARS)]
    cols = ["gov_id", "purpose", "mechanism", "amount_kind", "new_or_renewal", "date", "size", "passed", "margin"]
    p = lost[["vote_id", "state", "gov_type", *cols]].merge(s[cols], on=["gov_id", "purpose"], suffixes=("", "_next"))
    p = p[(p["date_next"] > p["date"]) & (p["date_next"] <= p["date"] + pd.DateOffset(years=YEARS))]
    won_later = p.groupby("vote_id")["passed_next"].any()
    kind = p["mechanism"].isin(DEBT).eq(p["mechanism_next"].isin(DEBT))       # a bond after a bond, a tax after a tax
    won_same_kind = (p["passed_next"].astype(bool) & kind).groupby(p["vote_id"]).any()
    won_known_new = (p["passed_next"].astype(bool) & p["new_or_renewal_next"].eq("new")).groupby(p["vote_id"]).any()
    comparable = p["mechanism"].eq(p["mechanism_next"]) & p["amount_kind"].eq(p["amount_kind_next"])
    p["change"] = np.where(comparable, np.expm1(p["size_next"] - p["size"]), np.nan)
    p = p.assign(far=p["change"].abs().fillna(np.inf)).sort_values(["date_next", "far"]).drop_duplicates("vote_id")
    out = lost[["vote_id", "gov_id", "state", "gov_type", "purpose", "mechanism", "date", "margin"]].merge(
        p[["vote_id", "date_next", "passed_next", "margin_next", "change"]], how="left", on="vote_id")
    out["asked"] = out["date_next"].notna()
    out["won_later"] = out["vote_id"].map(won_later).eq(True)   # any later question for the same purpose, not only the next one
    out["won_same_kind"] = out["vote_id"].map(won_same_kind).eq(True)
    out["won_known_new"] = out["vote_id"].map(won_known_new).eq(True)
    out["months"] = (out["date_next"] - out["date"]).dt.days / 30.44
    out["request"] = np.select([out["change"] < -SAME, out["change"] <= SAME, out["change"] > SAME], ["smaller", "the same", "larger"], "size not known")
    return out


def describe(t: pd.DataFrame) -> pd.DataFrame:
    rows = []
    add = lambda what, x, n, unit="share": rows.append(dict(what=what, value=float(x), unit=unit, n=int(n)))
    a = t[t["asked"]]
    add(f"share that ask again within {YEARS} years", t["asked"].mean(), len(t))
    add("share that ask again within one year", (t["months"] <= 12.5).mean(), len(t))
    add(f"share that win the next question within {YEARS} years", (t["asked"] & t["passed_next"].eq(True)).mean(), len(t))
    add(f"share that win any later question within {YEARS} years", t["won_later"].mean(), len(t))
    add(f"share that win any later question of the same kind within {YEARS} years", t["won_same_kind"].mean(), len(t))
    add(f"share that win any later question known to be new within {YEARS} years", t["won_known_new"].mean(), len(t))
    add("months until the next question, median", a["months"].median(), len(a), "months")
    add("share of next tries that win", a["passed_next"].astype(bool).mean(), len(a))
    add("points gained at the next try, average", (a["margin_next"] - a["margin"]).mean(), len(a), "points")
    for k in ("smaller", "the same", "larger", "size not known"):
        g = a[a["request"].eq(k)]
        if len(g) >= 30:
            add(f"request {k}: share of next tries", len(g) / len(a), len(g))
            add(f"request {k}: share that win", g["passed_next"].astype(bool).mean(), len(g))
    for name, g in (("within 6 months", a[a["months"] <= 6]), ("6 to 12 months", a[(a["months"] > 6) & (a["months"] <= 12.5)]), ("later", a[a["months"] > 12.5])):
        if len(g) >= 30:
            add(f"next try {name}: share that win", g["passed_next"].astype(bool).mean(), len(g))
    return pd.DataFrame(rows)


def adjusted(t: pd.DataFrame) -> pd.DataFrame:
    """Added after the results were visible: does another amount still go with a better chance among similar first losses?

    Difference in the share of next tries that win, against repeating the same amount, for bonds and for taxes: as it stands, and
    holding constant how close the first vote was, the months in between, the state, the kind of government and tax, and the period.
    """
    rows = []
    for kind, bond in (("bonds", True), ("taxes", False)):
        a = t[t["asked"] & t["request"].isin(["the same", "smaller", "larger"]) & t["mechanism"].isin(DEBT).eq(bond)]
        other = pd.DataFrame({k: a["request"].eq(k) for k in ("smaller", "larger")}, dtype=float)
        like = pd.get_dummies(a[["state", "gov_type", "mechanism"]].assign(period=(a["date_next"].dt.year // 5).astype(str)), drop_first=True)
        held = pd.concat([a[["margin", "months"]], like], axis=1).astype(float)
        for how, x in (("as it stands", other), ("among similar first losses", pd.concat([other, held], axis=1))):
            fit = sm.OLS(a["passed_next"].astype(float), sm.add_constant(x)).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(a["gov_id"])[0]})
            for k in other:
                lo, hi = fit.conf_int().loc[k]
                rows.append(dict(kind=kind, request=k, comparison=how, difference=fit.params[k], lo=lo, hi=hi, p=fit.pvalues[k], n=int(a["request"].isin([k, "the same"]).sum())))
    return pd.DataFrame(rows)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--unblind", action="store_true")
    a = ap.parse_args(argv)
    v = pd.read_parquet(ROOT / "data" / "interim" / ("wide.parquet" if a.unblind else "wide_scrambled.parquet"))
    folder = RESULTS / ("real" if a.unblind else "blind")
    t = second_try(v)
    school, bond = t["gov_type"].eq("school_district"), t["mechanism"].isin(DEBT)
    groups = [("all", t), ("school districts", t[school]), ("cities, towns and counties", t[~school]), ("all, bonds", t[bond]), ("all, taxes", t[~bond]),
              ("Ohio", t[t["state"].eq("OH")]), ("all but Ohio", t[~t["state"].eq("OH")])]
    out = pd.concat([describe(g).assign(places=who) for who, g in groups], ignore_index=True)
    out.to_csv(folder / "after_a_loss.csv", index=False)
    more = adjusted(t)
    more.to_csv(folder / "after_a_loss_adjusted.csv", index=False)
    print(out.round(3).to_string(), more.round(3).to_string(), sep="\n")


if __name__ == "__main__":
    main()
