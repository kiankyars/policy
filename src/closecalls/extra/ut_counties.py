"""Local questions in the result archives of Salt Lake, Weber and Washington counties, Utah, 1996 to 2022.

The study's list ut_questions starts in 2023, so nothing here overlaps it. Of the votes before 2023 the study had only
the bonds and taxes for land and parks in its land list; eight of those are here too. The counts were typed in by eye from the counties' reports, scans among them, into
ut_counties_votes.csv; the printed share is checked in load(). A line with an entry in left_out is a question whose
words nobody could find, a count that does not cover the whole place, or a question that is no tax or bond.

The reports often print only "Proposition 1". Words and amounts then come from pages named in known_from, most of them
lists and newsletters of the Utah Taxpayers Association. All were written before the votes or name winners and losers alike.

    python -m closecalls.extra.ut_counties fetch
    python -m closecalls.extra.ut_counties build
"""
from __future__ import annotations

import sys

import pandas as pd

from ..schema import computed_result
from . import web
from .common import save_extra

HERE = __file__.removesuffix(".py")
CODE = {"Salt Lake": "49035", "Weber": "49057", "Washington": "49053"}
AMOUNT = {"bond": "principal", "sales_tax": "rate_percent", "property_tax": "rate_mills"}


def fetch():
    for r in pd.read_csv(f"{HERE}_files.csv").itertuples():
        web.get(r.url, web.DIR / "ut_counties" / r.file)


def load() -> pd.DataFrame:
    d = pd.read_csv(f"{HERE}_votes.csv")
    if (off := (100 * d["yes"] / (d["yes"] + d["no"]) - d["share"]).abs() > 0.03).any():
        raise ValueError(f"the counts do not give the printed share:\n{d[off].to_string()}")
    d = d[d["left_out"].isna()].copy()
    return d.assign(source="ut_counties", source_ref=d["file"] + ": " + d["gov_name"] + ", " + d["title"], state="UT",
                    covers=d["county"].map(CODE), amount_kind=d["mechanism"].map(AMOUNT).where(d["amount"].notna()),
                    threshold=50.0, passed=computed_result(d["yes"], d["no"], pd.Series(50.0, index=d.index)),
                    passed_basis="computed")


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    else:
        save_extra("ut_counties", load(), public=True)
