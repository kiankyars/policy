"""Corrections to votes that the sources themselves got wrong, or that the word rules misread.

`repairs.csv` holds one line per vote, checked by hand against titles, counts, population and other lists. A line names its
vote by source, date, place and both counts, because row numbers change when a list is parsed again. All of it was written
before any vote was compared with an outcome.

fix   drop       the count is wrong, or belongs to another place
      drop one   the same question entered twice: one copy stays
      gov        the vote belongs to another government (value = its id)
      label      new_or_renewal should be the value
      lowers     a yes lowers the tax
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from .geo import ROOT, load_govs

FILE = Path(__file__).with_name("repairs.csv")
KEY = ["source", "date", "gov_id", "yes", "no"]

# A bond that only swaps old debt for new raises no new money.
_SWAP = re.compile(r"\brefund(?:ing)?\b|\brefinanc", re.I)
_WORK = re.compile(r"\b(?:construct|build(?!ing debt)|acqui|improv|renovat|equip|purchas|repair|remodel|addition|expan|upgrad|replac|install|moderni[sz]|"
                   r"rehab|provid|maintain|facilit|gym|field|roof|boiler|technolog|street|road|sidewalk|water|park|librar)", re.I)
# Ohio's school levy "for the necessary requirements of the district" by law takes the place of an existing one.
_SUBSTITUTE = re.compile(r"^(?:tax levy|levy)?[ -]*necessary requirements", re.I)
_OSBA_RENEWAL = re.compile(r"\((?:renewal/(?:decrease|reduction|replacement)|replacement - renewal|substitute - renewal)\)", re.I)
# Votes held in a zone of the place. Where hardly anybody could vote, the result cannot stand for the whole place.
_ZONE = re.compile(r"(?:community|school) facilit(?:y|ies) (?:improvement )?district|\bCFD\b|improvement district (?:no|number|#)|\bzone (?:no|number|#|[A-Z1-9]\b)", re.I)
ZONE_TURNOUT = 0.06


def apply(v: pd.DataFrame, file: Path = FILE) -> pd.DataFrame:
    """Carry out the repairs for the sources present. Every line must match exactly one vote ("drop one": two)."""
    r = pd.read_csv(file, dtype={"gov_id": str, "value": str}, parse_dates=["date"])
    r = r[r["source"].isin(v["source"].unique())].reset_index(names="line")
    hit = r.merge(v[KEY].reset_index(names="row"), how="left", on=KEY)
    found = hit.groupby("line")["row"].count()
    want = r.set_index("line")["fix"].eq("drop one").map({True: 2, False: 1})
    if (found != want).any():
        raise ValueError("repairs that do not match their vote:\n" + r.set_index("line")[found != want].to_string())
    v, kind = v.copy(), load_govs().drop_duplicates("gov_id").set_index("gov_id")
    for x in hit[hit["fix"].eq("gov")].itertuples():
        g = kind.loc[x.value]
        v.loc[x.row, ["gov_id", "gov_type", "county"]] = [x.value, g["kind"], g["county"]]
    for x in hit[hit["fix"].eq("label")].itertuples():
        v.loc[x.row, "new_or_renewal"] = x.value
    v.loc[hit.loc[hit["fix"].eq("lowers"), "row"], "lowers"] = True
    gone = [*hit.loc[hit["fix"].eq("drop"), "row"], *hit[hit["fix"].eq("drop one")].groupby("line")["row"].max()]
    return v.drop(index=gone)


def relabel(v: pd.DataFrame) -> pd.DataFrame:
    """Labels that follow from the wording, for lists that bring labels of their own."""
    v, money = v.copy(), v["is_money"].astype(bool)
    title = v["title"]
    swap = money & v["mechanism"].eq("bond") & title.str.contains(_SWAP) & ~title.str.contains(_WORK)
    osba = v["source"].eq("oh_osba") & (title.str.contains(_SUBSTITUTE) | title.str.contains(_OSBA_RENEWAL))
    v.loc[swap | osba, "new_or_renewal"] = "renewal"
    # The yearly budget of a library that a New York school district collects for.
    v.loc[money & v["source"].eq("ny_nysed") & title.str.contains(r"librar.*budget|budget.*librar", case=False), "mechanism"] = "budget"
    return v


def population_then(v: pd.DataFrame) -> pd.Series:
    """Residents of the place in the year nearest to the vote."""
    f = ROOT / "data" / "interim" / "outcomes" / "traits.parquet"
    t = pd.read_parquet(f, columns=["gov_id", "vintage", "population"]).dropna().astype({"vintage": "int64"}).sort_values("vintage")
    q = v[["gov_id", "date"]].assign(vintage=v["date"].dt.year.astype("int64")).dropna(subset=["gov_id"]).reset_index(names="row").sort_values("vintage")
    m = pd.merge_asof(q, t, on="vintage", by="gov_id", direction="nearest")
    return m.set_index("row")["population"].reindex(v.index)


def zone_only(v: pd.DataFrame) -> pd.Series:
    """Votes in a named zone in which fewer than six ballots were cast per hundred residents of the whole place."""
    named = v["title"].str.contains(_ZONE)
    return named & (v["votes_cast"] < ZONE_TURNOUT * population_then(v)).fillna(False).astype(bool)
