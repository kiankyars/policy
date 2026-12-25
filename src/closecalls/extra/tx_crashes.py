"""Road crashes in Texas cities by year, 2003 to 2025: with someone killed or hurt, all, and with a driver who had been drinking.

    python -m closecalls.extra.tx_crashes fetch     the state's yearly tables, PDF files: data/raw/extra/tx_crashes
    python -m closecalls.extra.tx_crashes build     data/interim/extra_outcomes/tx_crashes.parquet
    python -m closecalls.extra.tx_crashes check     sums against the printed totals and the state, links, police that fell silent, largest jumps

Source. Texas Department of Transportation, "Texas Motor Vehicle Traffic Crash Facts". Two tables a year: "Crashes and Injuries: Cities and
Towns" and "DUI (Alcohol) Crashes and Injuries: Cities and Towns". They count the reports that police officers send to the state. Police report
a crash in which someone was hurt or killed, or in which one person's property lost $1,000 or more. tx_crashes_files.csv has the addresses.

The columns added up. The tables count each crash once, by its worst injury.
    injury_crashes   2003-2009: Fatal + Serious Injury + Other Injury Crashes
                     2010 on:   Fatal + Suspected Serious + Non-Incapacitating (from 2012 "Suspected Minor") + Possible Injury Crashes
                     The names changed in 2010, the sum did not: "serious" had two kinds until 2009, "other" is the old name for "possible".
    all_crashes      Total Crashes. It also has crashes without injury, and those where the police did not say (3 to 5 in 100)
    killed           Fatalities: people who died within 30 days
    drinking_...     the same two sums from the second table: a driver had alcohol in the blood or, the officer wrote, had been drinking. Drugs do not count

A city that is not printed. The tables leave out every place without a crash report, and never print a zero.
    Second table: no crash with a drinking driver. The share of cities missing is what chance gives.
    First table:  for a small place it means no crash, and we put zeros (printed = False). For a larger one it means that its police sent in no
                  reports, or, in 2003-2005, that the older list of places did not have it. Then there is no row. See real_zeros().

too_low marks printed numbers that are far below what the city has in the years around, mostly because its police sent in few reports. See usual().

Limits: docs/data/extra_tx_crashes.md
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import poisson

from ..geo import ROOT, load_govs, match_one, norm
from . import web

HERE, DIR = Path(__file__).parent, web.DIR / "tx_crashes"
OUT = ROOT / "data" / "interim" / "extra_outcomes" / "tx_crashes.parquet"
PEOPLE = ROOT / "data" / "interim" / "outcomes" / "population.parquet"
YEARS, NEW_COLUMNS = range(2003, 2026), 2010
AROUND = 5                                 # years on either side that a year is compared with
ZERO_ODDS, LOW_ODDS = 0.01, 0.001          # below these, chance does not explain an empty year, or a low one
NUMBER = re.compile(r"\d{1,3}(,\d{3})*")
NOT_ROWS = re.compile(r"Information contained|processed by|Effective with|Page \d|City or Town|City$")
SUMS = ["injury_crashes", "all_crashes", "killed", "drinking_crashes", "drinking_injury_crashes"]


def fetch() -> None:
    """ftp.txdot.gov does not send one of the certificates that its own rests on. We add that public certificate to the usual ones; the check stays on."""
    usual = os.environ.get("CURL_CA_BUNDLE", "/etc/ssl/certs/ca-certificates.crt")
    with tempfile.NamedTemporaryFile("w", suffix=".pem") as more:
        more.write(Path(usual).read_text() + (HERE / "tx_crashes_digicert.pem").read_text())
        more.flush()
        for f in pd.read_csv(HERE / "tx_crashes_files.csv").itertuples():
            os.environ["CURL_CA_BUNDLE"] = more.name if "//ftp.txdot.gov/" in f.url else usual
            web.get(f.url, DIR / f"{f.year}_{f.table}.pdf", least=1000)
    os.environ["CURL_CA_BUNDLE"] = usual


def rows(year: int, kind: str) -> list[tuple[str, list[int]]]:
    """Every row of one table: the name and its numbers, 9 until 2009 and 13 from 2010. A long name stands above and below its numbers."""
    text = subprocess.run(["pdftotext", "-layout", str(DIR / f"{year}_{kind}.pdf"), "-"], capture_output=True, text=True, check=True).stdout
    lines = [s for s in map(str.strip, text.splitlines()) if s and not NOT_ROWS.match(s)]
    n, out = (9 if year < NEW_COLUMNS else 13), []
    for i, line in enumerate(lines):
        w = line.split()
        if len(w) >= n and all(NUMBER.fullmatch(x) for x in w[-n:]):
            name = " ".join(w[:-n]) or f"{lines[i - 1]} {lines[i + 1]}".replace("- ", "-")
            out.append((name, [int(x.replace(",", "")) for x in w[-n:]]))
    return out


def table(kind: str, years=YEARS) -> pd.DataFrame:
    out = []
    for y in years:
        hurt = [0, 2, 4] if y < NEW_COLUMNS else [0, 2, 4, 6]
        out += [(y, name, sum(v[i] for i in hurt), v[-1], v[1]) for name, v in rows(y, kind)]
    return pd.DataFrame(out, columns=["year", "name", "injury", "all", "killed"])


def link(names) -> dict[str, str | None]:
    """Printed name -> government. "RENO (PARKER, TARRANT)" must be a city of that name in one of these counties. Doubtful names stay without a link."""
    own = pd.read_csv(HERE / "tx_crashes_names.csv", dtype=str, keep_default_na=False).set_index("name")["gov_id"]
    county, out = load_govs().drop_duplicates("gov_id").set_index("gov_id")["county"], {}
    for name in names:
        place, _, where = name.rstrip(")").partition(" (")
        gov = own[name] or None if name in own.index else match_one("TX", "municipality", place, where or None, fuzzy=False)[0]
        if gov and where and name not in own.index and norm(county[gov]) not in [norm(c) for c in where.split(",")]:
            gov = None
        out[name] = gov
    return out


def real_zeros(n: pd.Series) -> list[int]:
    """The empty years of a city that can be zeros. A run of k empty years is believed if chance can explain it: N crashes in the m years around
    it (five on either side) would all miss the k years with odds of (m / (m + k)) ** N."""
    empty, out = n.isna(), []
    for _, run in n[empty].groupby((~empty).cumsum()[empty]):
        first, last = run.index[0], run.index[-1]
        around = n[(n.index >= first - AROUND) & (n.index <= last + AROUND)].drop(run.index)
        if len(around) and (len(around) / (len(around) + len(run))) ** around.sum() >= ZERO_ODDS:
            out += list(run.index)
    return out


def usual(n: pd.DataFrame, people: pd.DataFrame) -> pd.DataFrame:
    """The crashes a city would expect in a year: the upper quarter of the ten years around it, as a number or per resident, whichever is less.
    The upper quarter, because police often stay silent for several years; per resident too, because some cities doubled in ten years."""
    out = {}
    for y in n.columns:
        around = [t for t in n.columns if 0 < abs(t - y) <= AROUND]
        out[y] = np.fmin(n[around].quantile(0.75, axis=1), (n / people)[around].quantile(0.75, axis=1) * people[y])
    return pd.DataFrame(out)


def printed() -> pd.DataFrame:
    """The rows of both tables side by side, with the government of each name."""
    a, b = (table(k).query("name != 'Total'") for k in ("cities", "cities_alcohol"))
    d = a.merge(b, on=["year", "name"], how="outer", suffixes=("", "_b"), validate="1:1")
    assert d["all"].notna().all(), "a place in the second table that is not in the first"
    d = d.drop(columns="killed_b").set_axis(["year", "city", *SUMS[:3], "drinking_injury_crashes", "drinking_crashes"], axis=1).fillna(0)
    return d.assign(gov_id=d["city"].map(link(d["city"].unique())))


def build() -> None:
    d = printed()
    maybe = pd.read_csv(HERE / "tx_crashes_names.csv", dtype=str, keep_default_na=False).set_index("name")["maybe"].str.split()
    doubt = {(g, y) for name, y in zip(d["city"], d["year"]) for g in maybe.get(name, [])}
    d = d.dropna(subset="gov_id").sort_values("all_crashes", ascending=False)
    d = d.groupby(["gov_id", "year"]).agg({"city": " + ".join, **dict.fromkeys(SUMS, "sum")}).reset_index()      # Liberty stands under two names

    p = pd.read_parquet(PEOPLE, columns=["gov_id", "year", "population"])
    p = p[p["gov_id"].isin(d["gov_id"]) & p["year"].isin(YEARS)]
    d = p.merge(d, on=["gov_id", "year"], how="left").sort_values(["gov_id", "year"])         # a place has a population from the time it is a city
    d["printed"] = d["city"].notna()
    zero = {(g, y) for g, r in d.groupby("gov_id") for y in real_zeros(r.set_index("year")["all_crashes"])} - doubt
    keep = d["printed"] | np.array([k in zero for k in zip(d["gov_id"], d["year"])])
    unknown = d[~keep]
    d = d[keep].copy()
    d[SUMS] = d[SUMS].fillna(0).astype(int)
    d["city"] = d.groupby("gov_id")["city"].transform(lambda s: s.ffill().bfill())

    n, people = (d.pivot(index="gov_id", columns="year", values=c) for c in ("all_crashes", "population"))
    expect = usual(n, people)
    low = (n < expect / 2) & (poisson.cdf(n.fillna(0), expect.fillna(0)) < LOW_ODDS)
    d["too_low"] = [low.at[g, y] for g, y in zip(d["gov_id"], d["year"])]
    unknown, d = pd.concat([unknown, d[d["too_low"] & ~d["printed"]]]), d[d["printed"] | ~d["too_low"]]
    unknown = unknown[unknown["gov_id"].isin(d["gov_id"])]                                    # Corral City and Dennis are not printed once they are cities

    d = d[["gov_id", "year", "city", *SUMS, "population", "printed", "too_low"]].reset_index(drop=True).astype({"year": int})
    assert not d.duplicated(["gov_id", "year"]).any() and d.notna().all().all()
    assert (d["injury_crashes"] <= d["all_crashes"]).all() and (d["drinking_injury_crashes"] <= d["drinking_crashes"]).all()
    assert (d["drinking_crashes"] <= d["all_crashes"]).all() and (d["drinking_injury_crashes"] <= d["injury_crashes"]).all()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    d.to_parquet(OUT, index=False)
    print(f"{len(d):,} rows, {d['gov_id'].nunique():,} cities, {d['year'].min()}-{d['year'].max()}; {(~d['printed']).sum():,} zeros for years not printed; "
          f"{len(unknown):,} city-years left out as unknown; {d['too_low'].sum():,} marked too low")
    print(d.groupby("year")[[*SUMS, "printed", "too_low"]].sum().join(d.groupby("year").size().rename("rows")).join(
        unknown.groupby("year").size().rename("unknown")).to_string())


def police(d: pd.DataFrame) -> pd.Series:
    """Reports that a city's own police sent in, by city and year from 2010 on (the state's table by agency). A force that is missing sent none."""
    a = table("agency", range(NEW_COLUMNS, YEARS[-1] + 1))
    a["force"] = a["name"].str.extract(r"^(.*?)(?: CITY)? (?:PD|DPS|MARSHAL'?S? OFFICE|PUBLIC SAFETY DEPT)$")[0]
    sent = a.dropna(subset="force").groupby(["force", "year"])["all"].sum().unstack().fillna(0)
    names = d.sort_values("year").groupby("gov_id")["city"].last().str.upper().str.replace(r" \(.*", "", regex=True)
    names = names[names.isin(sent.index)]
    return sent.reindex(names).set_axis(names.index).stack()


def check() -> None:
    d, t = pd.read_parquet(OUT), {k: table(k) for k in ("cities", "cities_alcohol", "counties", "counties_alcohol")}
    said = {k: x[x["name"] == "Total"].set_index("year")[["injury", "all", "killed"]] for k, x in t.items()}
    added = {k: x[x["name"] != "Total"].groupby("year")[["injury", "all", "killed"]].sum() for k, x in t.items()}
    for k in t:
        print(f"{k}: years in which the places do not add up to the printed total: {added[k].ne(said[k]).any(axis=1).sum()}")
    print("\nPlaces as a share of the state's crashes; and, of the crashes in places, the share in this table")
    ours = d.groupby("year")[SUMS].sum()
    x = pd.DataFrame({"all": said["cities"]["all"] / said["counties"]["all"], "injury": said["cities"]["injury"] / said["counties"]["injury"],
                      "drinking": said["cities_alcohol"]["all"] / said["counties_alcohol"]["all"], "all, here": ours["all_crashes"] / said["cities"]["all"],
                      "injury, here": ours["injury_crashes"] / said["cities"]["injury"], "drinking, here": ours["drinking_crashes"] / said["cities_alcohol"]["all"]})
    a = t["cities"].query("name != 'Total'")
    a = a.assign(gov=a["name"].map(link(a["name"].unique())))
    print(x.round(3).join(a.groupby("year").agg(places=("name", "size"), linked=("gov", "nunique"))).to_string())
    print("\nPlaces without a link, by crashes since 2006:", a[a["gov"].isna() & (a["year"] >= 2006)].groupby("name")["all"].sum().nlargest(15).to_dict())

    d = d.set_index(["gov_id", "year"])
    own = police(d.reset_index())
    most = own[own > 0].groupby(level=0).quantile(0.75)
    q = (own / most.reindex(own.index, level=0)).reindex(d.index).dropna()
    q = q[q.index.get_level_values(0).isin(own[own > 0].groupby(level=0).size().loc[lambda s: s >= 5].index)]
    print("\nCities with their own police in the table by agency, 2010 on: share of years in which it sent in less than half its usual number of reports")
    print((q < 0.5).groupby(d["too_low"].reindex(q.index)).agg(["mean", "size"]).round(3).to_string())

    print("\nLargest changes from one year to the next, cities of 5,000 or more, 30 crashes or more in one of the years")
    b = d[d["printed"] & (d["population"] >= 5000)]
    before = b.rename(index=lambda y: y + 1, level="year")
    j = b.join(before[["all_crashes", "injury_crashes", "too_low"]], rsuffix="_before", how="inner")
    j = j[j[["all_crashes", "all_crashes_before"]].max(axis=1) >= 30]
    j["times"] = np.exp(np.log((j["all_crashes"] + 0.5) / (j["all_crashes_before"] + 0.5)).abs())
    j["police"], j["police_before"] = own.reindex(j.index), own.reindex([(g, y - 1) for g, y in j.index]).to_numpy()
    print(j.nlargest(25, "times")[["city", "population", "all_crashes_before", "all_crashes", "injury_crashes_before", "injury_crashes", "times", "police_before",
                                   "police", "too_low_before", "too_low"]].round(1).to_string())


if __name__ == "__main__":
    {"fetch": fetch, "build": build, "check": check}[sys.argv[1]]()
