"""Massachusetts: Proposition 2 1/2 votes on state election ballots that the revenue department's file (ma_dls) lacks.

Why this exists. The state's election results site lists every local question on a November state ballot, 1984 to 2026
(none for 2016 and 2020), so it can test ma_dls, which probably depends on towns reporting their own votes. It holds 281 tax-cap votes. All
181 that match ma_dls on counts have the same result there. But ma_dls lacks mostly defeats:

                              wins on file     defeats on file
  debt votes, 1984 to 2000      57 of 66           1 of 37
  debt votes, 2002 to 2026      68 of 78          30 of 49
  yearly tax votes, all           6 of 6          25 of 45
  within 5 points since 2006    17 of 18          20 of 29

Use. The rows here are the missing ones only, so nothing is counted twice. They are mostly defeats, so never use them on
their own: join them to ma_dls first (the fairness screen lets them through only because each block is small). Together
the two are complete for state election days. Votes at spring town elections cannot be checked this way.

Source: https://electionstats.state.ma.us (pages saved by ma_local). Threshold: more yes than no votes, G.L. c.59 s.21C,
https://malegislature.gov/Laws/GeneralLaws/PartI/TitleIX/Chapter59/Section21C ("a majority of the persons voting
thereon"). Results are computed. A question to "assess an additional" sum is worded the same way for a lasting override
and for a one-year capital purchase; only North Brookfield 2014 (two police cars) names a purchase, and it is the one
labelled capital_exclusion.
"""
from __future__ import annotations

import re
import sys

import numpy as np
import pandas as pd

from ..purpose import purpose_from_text
from . import ma_local
from .common import PUBLIC, save

DLS = PUBLIC / "ma_dls.csv.gz"
# purposes the shared word list gets wrong or leaves open, corrected after reading all 93 questions
PURPOSE = {5430: "public_safety", 5437: "parks_culture", 5529: "general", 5543: "general", 5544: "general",
           5649: "water_sewer", 5655: "other", 5670: "water_sewer", 5735: "general", 5739: "other", 5777: "general",
           5951: "general", 5953: "general", 6039: "general", 6536: "public_safety", 6537: "water_sewer",
           6706: "unknown", 6855: "schools", 7064: "roads", 7075: "general", 7100: "general"}
EXTRA = [5777, 5992]  # two tax-cap votes the site words differently (Uxbridge 1992, Millis 1998)


def ids() -> list[int]:
    listed = {int(i) for i in re.findall(r'id="bq-id-(\d+)"', (ma_local.DIR / "list.html").read_text("utf8", "replace"))}
    return sorted(listed - set(pd.read_csv(ma_local.HERE / "ma_local_labels.csv").id)) + EXTRA


def fetch() -> None:
    ma_local._get(ma_local.LIST, ma_local.DIR / "list.html")
    for i in ids():
        ma_local._get(f"{ma_local.SITE}view/{i}/", ma_local.DIR / "view" / f"{i}.html")


def on_file(dls: pd.DataFrame, town: str, year: int, yes: int, no: int) -> bool:
    """Is this vote in ma_dls, allowing for small differences in counts, one mistyped count, or a wrong year?"""
    t = dls[dls.gov_name.str.upper() == town.upper()]
    s = t[t.year == year]
    near = ((s.yes - yes).abs() <= np.maximum(8, .03 * yes)) & ((s.no - no).abs() <= np.maximum(8, .03 * no))
    moved = ((t.yes - yes).abs() <= np.maximum(3, .01 * yes)) & ((t.no - no).abs() <= np.maximum(3, .01 * no))
    return bool(near.any() or ((s.yes == yes) | (s.no == no)).any() or moved.any())


def load(complete: bool = False) -> pd.DataFrame:
    """The votes missing from ma_dls, or with complete=True every tax-cap vote on the state's site."""
    dls = pd.read_csv(DLS, low_memory=False)
    dls["year"] = pd.to_datetime(dls.date).dt.year
    out = []
    for i in ids():
        path = ma_local.DIR / "view" / f"{i}.html"
        question, _, rows, _ = ma_local.read_page(path)
        year = int(re.search(r"PD43\+\s*(?:»|&raquo;)\s*(\d{4})", path.read_text("utf8", "replace")).group(1))
        (town, yes, no, _, _), = rows
        town, q = ma_local._place(town), question.lower()
        if "required to reduce" in q:
            mech = "other"
        elif "exempt" in q:
            mech = "debt_exclusion"
        else:
            mech = "capital_exclusion" if "purchasing two cruiser" in q else "levy_limit_override"
        amount = re.search(r"\$\s?([\d,]+)", question) if mech != "debt_exclusion" else None
        purpose = re.split(r"for the purposes? of|in order to|to pay (?:for|costs? of)|costs? of", question, maxsplit=1)[-1]
        out.append({"source_ref": f"{ma_local.SITE}view/{i}/", "date": f"{year}-{ma_local.DAYS[year]}", "gov_name": town,
                    "title": question, "mechanism": mech, "purpose": PURPOSE.get(i) or purpose_from_text(purpose, "unknown"),
                    "new_or_renewal": "unknown" if mech == "other" else "new",
                    "amount": float(amount.group(1).replace(",", "")) if amount else None,
                    "yes": yes, "no": no, "on_file": on_file(dls, town, year, yes, no)})
    d = pd.DataFrame(out)
    won = d.yes > d.no
    print("wins on file", (won & d.on_file).sum(), "of", won.sum(), "| defeats on file", (~won & d.on_file).sum(), "of",
          (~won).sum())
    if not complete:
        d = d[~d.on_file]
    d = d.drop(columns="on_file").reset_index(drop=True)
    return d.assign(source="ma_sos_overrides", state="MA", gov_type="municipality", date=pd.to_datetime(d.date),
                    threshold=50.0, passed=d.yes > d.no, passed_basis="computed",
                    amount_kind=np.where(d.amount.isna(), None,
                                         np.where(d.mechanism.eq("capital_exclusion"), "principal", "annual_levy")))


if __name__ == "__main__":
    if "fetch" in sys.argv:
        fetch()
    save("ma_sos_overrides", load(), public=True)
