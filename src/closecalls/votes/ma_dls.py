"""Massachusetts: town votes on Proposition 2 1/2 overrides and exclusions, 1982 to now.

Source: Division of Local Services, public Excel exports of its Votes reports. State law caps how fast a town's
property tax can grow; a town that wants more must win a ballot question, by simple majority.
  override             raises the cap for good
  debt exclusion       lifts it for the life of a loan
  capital exclusion    lifts it for one year
  stabilization        an override that pays into a named savings fund
  underride            lowers the cap (kept, but not counted as a tax increase)
Known limits: before 1992 most dates give only the month (recorded as the 1st). Failed debt exclusions look
under-reported: 89% of those on file passed, against 42% of overrides. See the density check.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import requests

from ..geo import RAW
from ..purpose import purpose_from_text
from .common import save

DIR = RAW / "ma_dls"
URL = ("https://dlsgateway.dor.state.ma.us/reports/rdPage.aspx?rdReport={report}&rdReportFormat=NativeExcel"
       "&rdExportTableID={table}&rdExportFilename={file}&rdShowGridlines=True&rdExcelOutputFormat=Excel2007")
FILES = {
    "OverrideUnderride": ("levy_limit_override", "Yes Votes", "No Votes"),
    "Stabilization": ("levy_limit_override", "Yes Votes", "No Votes"),
    "Capital": ("capital_exclusion", "Yes Votes", "No Votes"),
    "DebtExclusionVotes": ("debt_exclusion", "Number Yes", "Number No"),
}
DEPARTMENT = {
    "SCHOOL": "schools", "PUBLIC SAFETY": "public_safety", "CULTURE AND RECREATION": "parks_culture",
    "HEALTH AND HUMAN SERVICE": "health", "PUBLIC WORKS & FACILITIES": "roads", "PUBLIC WORKS AND FACILITIES": "roads",
    "GENERAL OPERATING": "general", "GENERAL GOVERNMENT": "general", "EMPLOYEE BENEFITS": "general", "FUNDS": "general",
    "PRE-PROPOSITION 2 1/2 DEBT": "general",
}


def fetch() -> None:
    DIR.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        out = DIR / f"{name}.xlsx"
        if out.exists():
            continue
        r = requests.get(URL.format(report=f"Votes.Prop2_5.{name}", table="tblProp2_5Votes", file=name), timeout=120,
                         headers={"User-Agent": "natural-experiments-research/0.1"})
        r.raise_for_status()
        if r.content[:2] != b"PK":                       # an error page instead of a workbook
            raise RuntimeError(f"{name}: not a workbook")
        out.write_bytes(r.content)


def load() -> pd.DataFrame:
    parts = []
    for name, (mech, yes, no) in FILES.items():
        d = pd.read_excel(DIR / f"{name}.xlsx")
        dept = d["Department"].astype("string").str.upper().str.strip()
        num = lambda c: pd.to_numeric(d[c].astype("string").str.replace(",", ""), errors="coerce")
        under = d["Vote Type"].eq("Underride") if "Vote Type" in d else pd.Series(False, index=d.index)
        date = pd.to_datetime(d["Vote Date"])
        parts.append(pd.DataFrame({
            "source": "ma_dls", "source_ref": [f"{name}.xlsx row {i + 2}" for i in d.index], "state": "MA", "date": date,
            "gov_name": d["Municipality"], "gov_type": "municipality", "title": d["Description"],
            "mechanism": [("other" if u else mech) for u in under],
            "purpose": [purpose_from_text(t, DEPARTMENT.get(p, "unknown")) for t, p in zip(d["Description"], dept)],
            "new_or_renewal": ["unknown" if u else "new" for u in under],
            "amount": pd.to_numeric(d["Amount"], errors="coerce") if "Amount" in d else pd.NA,
            "amount_kind": "annual_levy" if mech == "levy_limit_override" else ("principal" if "Amount" in d else "unknown"),
            "yes": num(yes), "no": num(no), "threshold": 50.0,
            "passed": d["Win / Loss"].astype("string").str.upper().str.strip().map({"WIN": True, "LOSS": False}),
            "passed_basis": "official",
        }))
    return pd.concat(parts, ignore_index=True)


if __name__ == "__main__":
    if "fetch" in sys.argv:
        fetch()
    save("ma_dls", load(), public=True)
