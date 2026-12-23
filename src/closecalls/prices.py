"""US consumer prices by month: CPI-U, all items, city average, not seasonally adjusted, 1982-84 = 100.

The Bureau of Labor Statistics makes the index but its servers limit scripts, so this is the copy that the OECD republishes.
The OECD sets 2015 to 100; the average of 1982 to 1984 brings it back to the usual base. October 2025 was never published.
"""
from __future__ import annotations

import subprocess

import pandas as pd

from .geo import RAW

FILE = RAW / "cpi_u" / "cpi_oecd.csv"
URL = ("https://sdmx.oecd.org/public/rest/data/OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,1.0/USA.M.N.CPI.IX._T.N._Z"
       "?startPeriod=1955-01&dimensionAtObservation=AllDimensions&format=csvfile")


def fetch() -> None:
    if not FILE.exists():
        FILE.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["curl", "-fsSL", "--max-time", "60", "-A", "natural-experiments-research/0.1", "-o", str(FILE), URL], check=True)


def monthly() -> pd.Series:
    fetch()
    d = pd.read_csv(FILE, usecols=["TIME_PERIOD", "OBS_VALUE"]).sort_values("TIME_PERIOD")
    s = pd.Series(d["OBS_VALUE"].to_numpy(float), index=pd.PeriodIndex(d["TIME_PERIOD"], freq="M"))
    return s / s["1982-01":"1984-12"].mean() * 100
