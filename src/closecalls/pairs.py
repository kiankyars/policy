"""The closest calls: pairs of similar places, one just past the line and one just short of it.

    python -m closecalls.pairs           writes data/results/pairs.csv (not in the repository: some rows come from lists that may not be passed on)

Chosen on votes and on traits known before the vote. No outcome is read, so the pairs cannot have been picked for their
endings. The rule, fixed before any result was seen:

- new or increased taxes and bonds from the main sample, 2004 to 2019, with 300 votes or more;
- both votes within half a point of the line, one on each side (one point for places other than school districts, which are fewer);
- same state, kind of government, purpose and kind of measure (bond or tax), at most two years apart;
- populations within a factor of 1.5 (2 for places other than school districts);
- closest first, counting the votes that would have had to change; each government once;
- twelve pairs of school districts and twelve of cities, towns and counties, with at most two pairs per state in each twelve.

The votes were repaired after the list was drawn up. On the final votes this program picks 18 of the 24 pairs on the page (docs/pairs.md says which).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .analysis import RESULTS, sample_new_money
from .outcomes_wide import traits
from .panel import prepare_votes

N_PAIRS, YEARS_APART = 12, 2


def candidates() -> pd.DataFrame:
    v, _ = prepare_votes()
    v = v[v["gov_type"] != "special_district"].reset_index(drop=True)
    school = v["gov_type"].eq("school_district")
    v.loc[school, "purpose"] = "schools"
    s = sample_new_money(v)
    s = s[(s["margin"].abs() <= np.where(s["gov_type"].eq("school_district"), 0.5, 1.0)) & s["date"].between("2004-01-01", "2019-12-31")
          & (s["votes_cast"] >= 300) & ~s["purpose"].isin(["unknown", "other"])].reset_index(drop=True)
    s = s.assign(**traits(s))
    cast = s["yes"] + s["no"]
    s["short"] = np.ceil((s["yes"] - s["threshold"] / 100 * cast).abs()).clip(lower=1).astype(int)      # votes away from the line
    s["measure"] = np.where(s["mechanism"].isin(["bond", "debt_exclusion"]), "bond", "tax")
    return s


def pairs(s: pd.DataFrame, size: float, n: int = N_PAIRS) -> pd.DataFrame:
    keep = ["vote_id", "source", "gov_id", "gov_name", "county", "date", "title", "mechanism", "amount", "amount_kind", "yes", "no", "threshold", "margin",
            "short", "t_log_pop", "t_median_household_income"]
    key = ["state", "gov_type", "purpose", "measure"]
    m = s.loc[s["margin"] >= 0, key + keep].merge(s.loc[s["margin"] < 0, key + keep], on=key, suffixes=("_yes", "_no"))
    m = m[(m["gov_id_yes"] != m["gov_id_no"]) & ((m["date_yes"] - m["date_no"]).dt.days.abs() <= 366 * YEARS_APART)
          & ((m["t_log_pop_yes"] - m["t_log_pop_no"]).abs() <= np.log(size))]
    m["both_short"] = m["short_yes"] + m["short_no"]
    out, used, states = [], set(), {}
    for r in m.sort_values(["both_short", "vote_id_yes", "vote_id_no"]).to_dict("records"):
        if {r["gov_id_yes"], r["gov_id_no"]} & used or states.get(r["state"], 0) >= 2:
            continue
        out.append(r)
        used |= {r["gov_id_yes"], r["gov_id_no"]}
        states[r["state"]] = states.get(r["state"], 0) + 1
        if len(out) == n:
            break
    return pd.DataFrame(out)


if __name__ == "__main__":
    c = candidates()
    school = c["gov_type"].eq("school_district")
    p = pd.concat([pairs(c[school], 1.5).assign(group="school districts"), pairs(c[~school], 2.0).assign(group="cities, towns and counties")], ignore_index=True)
    p.insert(0, "pair", range(1, len(p) + 1))
    p.to_csv(RESULTS / "pairs.csv", index=False)
    print(len(c), "votes this close;", len(p), "pairs from", p["state"].nunique(), "states")
    for r in p.to_dict("records"):
        print(f"{r['pair']:2} {r['state']} {r['purpose']:13} {r['measure']:4} | YES {r['gov_name_yes'][:30]:30} {str(r['date_yes'])[:10]} {r['yes_yes']:.0f}-{r['no_yes']:.0f} by {r['short_yes']} | "
              f"NO {r['gov_name_no'][:30]:30} {str(r['date_no'])[:10]} {r['yes_no']:.0f}-{r['no_no']:.0f} by {r['short_no']} | {r['title_yes'][:60]} | {r['title_no'][:60]}")
