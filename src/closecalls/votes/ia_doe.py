"""Iowa: county votes on a sales tax for school buildings, August 1998 to January 2008.

Source: the Iowa Department of Education's "Local Option Sales and Services Tax for School Infrastructure, Effective Date and
Percent of Tax by County", a workbook linked as "History of local option elections" on
https://educate.iowa.gov/pk-12/operation-support/school-facilities/funding. One row per county election: date, tax rate,
P (pass) or NP (not pass), votes for and against, and the date the tax starts.

The question: a countywide tax of up to 1% for ten years. The money goes to the school districts by number of pupils.

Threshold: a majority of those voting on the question, 50%. Iowa Code 422E.2, "only after an election at which a majority of
those voting on the question favors imposition"; the same words in every edition read (1999, 2001, 2003 and their supplements)
and, after the chapter was renumbered, in 423E.2 of 2005 to 2008. An extension needs the same majority.
  https://www.legis.iowa.gov/DOCS/IACODE/1999/422E/2.html   https://www.legis.iowa.gov/docs/code/2005/423E.2.pdf
  Test: all 140 official results fit, down to 49.97% (failed) and 50.11% (passed).

What a vote means:
- A county could ask again, and all 22 failed votes were followed by a yes. By February 2007 all 99 counties had the tax,
  and in July 2008 the state replaced it with a statewide 1% tax. A narrow loss was a delay of months to years.
- A second yes in the same county extends the tax and is marked as a renewal. The first tax was still running.

Known gaps: the list stops in January 2008. A report by the Legislative Services Agency of December 2007 names 24 counties
that had voted to extend; this list has 18 of them by then and lacks Benton, Delaware, Greene, Grundy, Hardin, Monona and
Wright (it has Clayton's vote of May 2007, which the report does not count). First votes look complete.
  https://www.legis.iowa.gov/docs/publications/IR/6423.pdf
"""
from __future__ import annotations

import subprocess

import pandas as pd

from ..geo import RAW
from .common import save

FILE = RAW / "ia_doe" / "local_option_history.xls"
URL = "https://educate.iowa.gov/media/1488/download?inline"
COLUMNS = ["no", "county_no", "county", "date", "rate", "result", "yes", "no_votes", "yes_share", "no_share", "starts"]


def fetch() -> None:
    if FILE.exists():
        return
    FILE.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["curl", "-fsSL", "-m", "120", "--retry", "4", "--retry-all-errors", "-A", "natural-experiments-research/0.1",
                    "-o", str(FILE), URL], check=True)


def load() -> pd.DataFrame:
    d = pd.read_excel(FILE, header=None, names=COLUMNS)
    d = d[pd.to_numeric(d["county_no"], errors="coerce").notna()].reset_index(drop=True)   # below the headings
    if len(d) != 140 or not d["result"].str.strip().isin(["P", "NP"]).all():
        raise ValueError("the workbook changed: read it again")
    d["county"] = d["county"].str.strip().replace({"Blackhawk": "Black Hawk"})
    d["date"] = pd.to_datetime(d["date"])
    d["passed"] = d["result"].str.strip().eq("P")
    d = d.sort_values(["county", "date"], kind="stable")
    had_it = d.groupby("county")["passed"].transform(lambda p: p.shift(fill_value=False).cummax()).astype(bool)
    percent = (d["rate"].astype(float) * 100).round(4)
    title = "Local option sales tax for school infrastructure, " + percent.map("{:g}%".format)
    return pd.DataFrame({
        "source": "ia_doe", "source_ref": "row " + d["no"].astype(int).astype(str), "state": "IA", "date": d["date"],
        "gov_name": d["county"], "gov_type": "county", "district_kind": None, "county": d["county"],
        "title": title.where(~had_it, title + " (extends the tax already in place)"),
        "mechanism": "sales_tax", "purpose": "schools", "new_or_renewal": had_it.map({True: "renewal", False: "new"}),
        "amount": percent, "amount_kind": "rate_percent", "yes": d["yes"].astype(float), "no": d["no_votes"].astype(float),
        "threshold": 50.0, "passed": d["passed"], "passed_basis": "official"}).sort_values("date", kind="stable")


if __name__ == "__main__":
    save("ia_doe", load(), public=True)                 # a state agency's election record
