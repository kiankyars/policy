"""Votes on dissolving New York villages, 2003 to 2021, from the appendix of a report by the Rockefeller Institute of Government (State University of New York).

Source: "Village Dissolution in New York and Ohio" (January 2022), pages 33 to 36: https://rockinst.org/wp-content/uploads/2022/01/OH-NY-Village-Dissolutions-001.pdf.
One table holds the votes for dissolving, one the votes against it, each with village, county, year, law and the two counts.

Law. A majority of the votes cast in the village decides: Village Law article 19 until 2010, and General Municipal Law article 17-A (the "Empowerment Act",
sections 780 to 785) since 21 March 2010; voters may also force a second vote on the finished plan (section 785, "permissive referendum").
https://www.nysenate.gov/legislation/laws/GMU/A17-A

Choices.
- The table prints the larger number first in some rows and the smaller in others. Which side won is known from the table a vote stands in, so the larger number
  is always given to the winner.
- Only the year is printed. ny_dissolutions_days.csv gives the day where a newspaper or public body states it, with the source; elsewhere the date is 1 July of the year.
  The same file corrects one count (Port Henry 2015, printed 190-71, was 190-171) and one year (Harrisville voted in 2018, not 2019).
- A yes ends the village as a government. These are governance questions, not money, although taxes are what the campaigns were about.
- A village that ended is gone from the register of governments. Often a town of the same name lies around it, and the name would lead there. build() cuts these links:
  a town is another government, and only villages that said yes would get one.

Check of the winners: the Department of State lists every village dissolved, with the day (https://dos.ny.gov/restructure-local-government). check() compares the two.
"""
from __future__ import annotations

import html
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

from ..geo import load_govs, norm
from . import web
from .common import PUBLIC, save_extra

SOURCE = "ny_dissolutions"
D = web.DIR / SOURCE
PDF = "https://rockinst.org/wp-content/uploads/2022/01/OH-NY-Village-Dissolutions-001.pdf"
STATE_LIST = "https://dos.ny.gov/restructure-local-government"
DAYS = Path(__file__).with_name("ny_dissolutions_days.csv")            # village, year, plan (1 = second vote), day, larger and smaller count if the report is wrong, where
_YEAR = re.compile(r"\b(20[012]\d)\b +(Article 19|Empowerment Act|Referendum|erendum|(?= ))")
_COUNTS = re.compile(r"\(([\d,]+) ?[–-] ?([\d,]+)\)")
_HEAD = re.compile(r"New York|Village \(Town\)|Year of|successfully dissolved|^\W*\d*\W*$")


def fetch() -> None:
    web.get(PDF, D / "rockefeller_2022.pdf")
    web.get(STATE_LIST, D / "dos_villages.html")


def table() -> pd.DataFrame:
    """One row per vote, in the order of the report."""
    text = subprocess.run(["pdftotext", "-layout", "-f", "33", "-l", "36", str(D / "rockefeller_2022.pdf"), "-"], capture_output=True, text=True, check=True).stdout
    out, won, village, row = [], True, "", None
    for line in text.split("\n"):
        if "Dissolutions Rejected" in line:
            won = False
        year, counts = _YEAR.search(line), _COUNTS.search(line)
        left = line[:30].strip()
        if left and not left.startswith("(") and not _HEAD.search(line) and not year:
            village = left
        if year:
            row = dict(village=village, county=line[22:year.start()].strip(), year=int(year[1]), law=year[2], won=won)
        if counts and row:
            a, b = (int(x.replace(",", "")) for x in counts.groups())
            out.append(dict(row, more=max(a, b), less=min(a, b), printed=counts[0].strip("()").replace("–", "-")))
            row = None
    return pd.DataFrame(out)


def dissolved() -> dict[str, pd.Timestamp]:
    """The state's list: village -> day on which it ceased to exist."""
    t = html.unescape(re.sub(r"<[^>]+>", "|", (D / "dos_villages.html").read_text(errors="replace")))
    cells = [c.strip() for c in t[t.index("Villages Dissolved Since"):t.index("Villages Incorporated Since")].split("|") if c.strip()]
    return {cells[i - 2]: pd.Timestamp(c) for i, c in enumerate(cells) if re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", c)}


def load() -> pd.DataFrame:
    t = table()
    plan = t["village"].str.endswith("**")                              # the second vote, on the plan
    t["village"] = t["village"].str.strip("* ").replace({"Victory /Victory Mills": "Victory", "Greenwich (Greenwhich/": "Greenwich", "Forrestville": "Forestville"})
    t["plan"] = plan
    t["county"] = t["county"].replace("", pd.NA).fillna(t["village"].map(t[t["county"].ne("")].drop_duplicates("village").set_index("village")["county"]))
    t["county"] = t["county"].str.split("/").str[0].replace("Onadaga", "Onondaga")
    days = pd.read_csv(DAYS, dtype={"plan": int})
    t = t.merge(days.assign(plan=days["plan"].eq(1)), on=["village", "year", "plan"], how="left")
    day = pd.to_datetime(t["day"].fillna(t["year"].astype(str) + "-07-01"))
    t["more"], t["less"] = t["larger"].fillna(t["more"]), t["smaller"].fillna(t["less"])
    title = "Shall the village be dissolved?" + t["plan"].map({True: " (second vote, on the plan)", False: ""})
    ref = "rockefeller_2022.pdf appendix: " + t["village"] + " " + t["year"].astype(str) + " " + t["printed"] + t["day"].isna().map({True: " (only the year is known)", False: ""})
    return pd.DataFrame(dict(
        source=SOURCE, source_ref=ref, state="NY", date=day, gov_name=t["village"], gov_type="municipality", county=t["county"], title=title, mechanism="governance", purpose="general",
        new_or_renewal="unknown", amount=pd.NA, amount_kind=pd.NA, yes=t["more"].where(t["won"], t["less"]), no=t["less"].where(t["won"], t["more"]), threshold=50.0,
        passed=t["won"], passed_basis="official", covers="all"))


def build() -> None:
    d, g = save_extra(SOURCE, load(), public=True), load_govs()
    town = d["gov_id"].isin(g.loc[g["kind"].eq("township"), "gov_id"])
    d.loc[town, "gov_id"] = "XNY|municipality|" + d["gov_name"].map(norm) + "|" + d["county"].map(norm)
    d.loc[town, "link_how"], d.loc[town, "linked"] = "only a town of this name is left", False
    d.to_csv(PUBLIC / f"{SOURCE}.csv.gz", index=False)
    print(f"links to a town cut: {town.sum()} votes; linked now: {d['linked'].sum()} of {len(d)}")


def check() -> None:
    """Every village that voted to dissolve should be on the state's list, and none that voted against should have gone without a later yes."""
    v, gone = load(), dissolved()
    v["gone"] = pd.to_datetime(v["gov_name"].map(gone))
    last = v.sort_values("date").groupby("gov_name").tail(1)
    print("last vote yes:", int(last["passed"].sum()), "on the state's list:", int(last.loc[last["passed"], "gone"].notna().sum()), "| not listed:", last.loc[last["passed"] & last["gone"].isna(), "source_ref"].tolist())
    print("last vote no:", int((~last["passed"]).sum()), "on the state's list all the same:", last.loc[~last["passed"] & last["gone"].notna(), "source_ref"].tolist())
    print("gone before the year of the yes ended:", last.loc[last["passed"] & (last["gone"].dt.year < last["date"].dt.year), "source_ref"].tolist())


if __name__ == "__main__":
    {"fetch": fetch, "build": build, "check": check}[sys.argv[1]]()
