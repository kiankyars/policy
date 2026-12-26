"""Ohio's school income taxes: did the tax come? The study's two statewide lists of Ohio, oh_osba and oh_sos, beside the state's own table of these taxes.

    python -m closecalls.extra.oh_income_taxes fetch | build

Ohio's tax department publishes every income tax of a school district since 1983 with its first day, its last day and its rate (a table in its tool The
Finder, https://thefinder.tax.ohio.gov). A tax that the voters allow starts on 1 January after the vote. So for a district that had none, the table
says who won, without any count.

The rule looks at no count and no winner. A question is used if the district had no such tax in the year of the vote, and if the list holds all election
days that came later in that year: on a day that it lacks, another question could have brought the tax. No tax in the next year means that every question
of the year lost. A tax in the next year means that the last question of the year won and the ones before it lost, since a district that has won does not ask
again. Years with two questions on that last day are left out, and so are questions to end a tax.

The pairs have a winner and no counts. They go to data/interim/extra/second_source, because oh_osba may not be passed on. What we found where the two
disagree stands beside them in ..._traced.csv, written by hand.
"""
from __future__ import annotations

import sys

import duckdb
import pandas as pd

from ..geo import RAW
from ..panel import load_votes
from . import web
from .common import PRIVATE

TABLE = web.DIR / "oh_income_taxes" / "OHSDRateTable.csv"
URL = "https://thefinder.tax.ohio.gov/api/file-downloads/content?target=%2Ffinder%2Fapi%2Fv1%2Ftax-rates%2Fdownloads%2FSD%2FOHSDRateTable.csv"
LISTS = ["oh_osba", "oh_sos"]
KEEP = ["gov_id", "date", "source_ref", "title", "yes", "no", "yes_share", "passed", "amount", "vote_id", "source", "gov_name", "threshold", "margin"]


def fetch() -> None:
    web.get(URL, TABLE, "-L")


def rates() -> tuple[dict[tuple[str, int], float], int]:
    """Percent of income, by the state's number of the district and the year, and the last year whose new taxes the table has."""
    t = pd.read_csv(TABLE, header=None, names=["start", "end", "irn", "number", "name", "rate"], dtype=str)
    out: dict[tuple[str, int], float] = {}
    for start, end, irn, rate in t[["start", "end", "irn", "rate"]].itertuples(index=False):
        for year in range(int(start[:4]), min(int(end[:4]), 2030) + 1):
            out[irn, year] = out.get((irn, year), 0) + 100 * float(rate)
    return out, int(t["start"].str[:4].max())


def numbers() -> pd.Series:
    """The state's number of each school district (IRN), from the federal directory of 2010 or later, by gov_id."""
    f = RAW / "edu" / "lea_directory.csv"
    d = duckdb.sql(f"select 'S' || lpad(leaid, 7, '0') gov_id, max_by(right(state_leaid, 6), year::int) irn from read_csv('{f}', all_varchar=true) where fips = '39' and year::int >= 2010 group by 1").df()
    return d.set_index("gov_id")["irn"]


def questions() -> pd.DataFrame:
    """The income tax questions of school districts, with the rate in the year of the vote and in the next one."""
    v = load_votes()
    v["date"] = pd.to_datetime(v["date"])
    v = v[v["source"].isin([*LISTS, "oh_counties"])]
    held = {s: set(d["date"]) for s, d in v.groupby("source")}
    days = sorted(set().union(*held.values()))
    v = v[v["source"].isin(LISTS) & v["mechanism"].eq("income_tax") & v["gov_id"].astype(str).str.startswith("S") & ~v["lowers"]].copy()
    (table, newest), irn = rates(), v["gov_id"].map(numbers())
    v = v[irn.notna() & (v["date"].dt.year < newest)].copy()
    v["before"], v["after"] = ([table.get((i, d.year + k), 0.0) for i, d in zip(irn[v.index], v["date"])] for k in (0, 1))
    v["lacks_a_day"] = [any(x > d and x.year == d.year and x not in held[s] for x in days) for s, d in zip(v["source"], v["date"])]
    return v


def build() -> None:
    v = questions()
    v["year"] = v["date"].dt.year
    new = v[v["before"].eq(0) & ~v["lacks_a_day"]].copy()
    last = new.groupby(["source", "gov_id", "year"])["date"].transform("max").eq(new["date"])
    new["n_last"] = last.groupby([new["source"], new["gov_id"], new["year"]]).transform("sum")
    came = new["after"].gt(0)
    new = new[~came | new["n_last"].eq(1)].assign(passed_2=lambda d: came[d.index] & last[d.index])
    new["title_2"] = [f"income tax of {a:g} percent from 1 January {y + 1}" if a else f"no income tax in {y + 1}" for a, y in zip(new["after"], new["year"])]
    new = new.assign(source_ref_2="Ohio Department of Taxation, table of school district income tax rates (OHSDRateTable.csv)", how="tax in the year after the vote", same_winner=lambda d: d["passed_2"].eq(d["passed"].astype(bool)))
    for s, d in new.groupby("source"):
        d[KEEP + ["source_ref_2", "title_2", "passed_2", "how", "same_winner"]].to_csv(PRIVATE / "second_source" / f"{s}_vs_oh_income_taxes.csv", index=False)
        won = d["passed"].astype(bool)
        print(f"{s}: {len(d)} questions of districts without such a tax; won {won.sum()}, of them fit {(won & d['same_winner']).sum()}; lost {(~won).sum()}, of them fit {(~won & d['same_winner']).sum()}")
        print(d.loc[~d["same_winner"], ["vote_id", "gov_name", "date", "yes", "no", "passed", "title_2"]].to_string(index=False))
    had = v[v["before"].gt(0) & v["passed"].astype(bool) & v["new_or_renewal"].eq("new")]
    print("called new and won, in districts that had such a tax:", had.groupby("source").agg(votes=("vote_id", "size"), rate_did_not_rise=("after", lambda a: int((a <= had.loc[a.index, "before"] + 1e-6).sum()))).to_dict("index"))


if __name__ == "__main__":
    {"fetch": fetch, "build": build}[sys.argv[1]]()
