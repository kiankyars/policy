"""South Dakota: the few local questions on the state's results site, 2012 to 2026.

The Secretary of State (https://electionresults.sd.gov) shows a local question only where the town or the school district voted together with its county. That leaves 43 questions in 20
elections. Each election has one page for local races and questions ("mun") and one each for questions of schools, cities and counties. The counts stand in the page itself.
sd_results_labels.csv says for each question what it is; the source's own words are long and are shortened there.

Threshold. Bonds need 60% (South Dakota Codified Laws 6-8B-2, https://sdlegislature.gov/Statutes/6-8B-2). An ordinance, a resolution or a decision to go beyond the tax limit that was
referred to the voters (9-20-6 and 10-12-43) needs more than half: those laws name no other share. Results are computed from the counts.

One question is out because the source gives no words. The bond vote of the Brookings schools in 2022 is listed as two questions, one for each county, and added up here.
"""
from __future__ import annotations

import html
import re
import sys

import pandas as pd

from ..schema import computed_result
from . import web
from .common import save_extra

DIR = web.DIR / "sd_results"
SITE = "https://electionresults.sd.gov/resultsSW.aspx?type={}&map=CTY&eid={}"
ELECTIONS = {5: "2012-11-06", 61: "2013-11-12", 68: "2014-04-08", 11: "2014-06-03", 67: "2014-11-04", 102: "2015-06-02", 177: "2016-06-07", 178: "2016-11-08", 220: "2017-06-06", 290: "2018-06-05",
             291: "2018-11-06", 362: "2020-06-02", 422: "2020-11-03", 463: "2021-06-08", 470: "2022-06-07", 471: "2022-11-08", 651: "2024-06-04", 684: "2024-11-05", 773: "2026-06-02", 801: "2026-07-28"}
PAGES = ("mun", "SBQ", "MBQ", "CBQ")


def fetch() -> None:
    for e in ELECTIONS:
        for p in PAGES:
            web.get(SITE.format(p, e), DIR / f"{p}_{e}.html")


def lines(page: str) -> list[str]:
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", page)
    s = re.sub(r"(?i)<(br|/tr|/p|/div|/h\d|/li|/table)[^>]*>", "\n", s)
    return [x for x in (re.sub(r"\s+", " ", x).strip() for x in html.unescape(re.sub(r"<[^>]+>", " ", s)).split("\n")) if x]


def questions() -> pd.DataFrame:
    out = []
    for e, day in ELECTIONS.items():
        for p in PAGES:
            x = lines((DIR / f"{p}_{e}.html").read_text(encoding="utf8", errors="replace"))
            shown = re.search(r"[A-Z][a-z]+ \d{1,2}, 20\d\d", " ".join(x))
            if pd.Timestamp(shown.group(0)) != pd.Timestamp(day):
                raise ValueError(f"election {e} is of {shown.group(0)}, not {day}")
            for i, word in enumerate(x):
                if word == "Yes" and x[i + 2] == "No":
                    top = max(j for j in range(i) if x[j] == "Follow This Contest")
                    out.append((e, day, x[top - 1], int(x[i + 1].replace(",", "")), int(x[i + 3].replace(",", ""))))
    return pd.DataFrame(out, columns=["eid", "date", "words", "yes", "no"]).drop_duplicates()


def load() -> pd.DataFrame:
    words = pd.read_csv(__file__.replace(".py", "_labels.csv"), sep="|")
    q = questions().merge(words, on=["eid", "yes", "no"], how="outer", validate="1:1", indicator=True)
    if not q["_merge"].eq("both").all():
        raise ValueError(f"questions without a label, or labels without a question:\n{q[q['_merge'].ne('both')]}")
    q = q[q["unit"].ne("out")]
    q[["yes", "no"]] = q.groupby(["eid", "place", q["title"].where(q["unit"].ne("other half") & ~(q["eid"].eq(470)), "bonds")])[["yes", "no"]].transform("sum")
    q = q[q["unit"].ne("other half")].reset_index(drop=True)
    return pd.DataFrame({
        "source": "sd_results", "source_ref": "election " + q["eid"].astype(str) + ": " + q["words"].str[:80] + " " + q["yes"].astype(str), "state": "SD", "date": q["date"], "gov_name": q["place"],
        "gov_type": q["unit"], "district_kind": None, "county": None, "title": q["title"], "mechanism": q["kind"], "purpose": q["purpose"], "new_or_renewal": q["new"], "amount": q["amount"],
        "amount_kind": q["amount"].isna().map({True: "unknown", False: "principal"}).where(q["kind"].ne("levy_limit_override"), "annual_levy"), "yes": q["yes"], "no": q["no"],
        "threshold": q["threshold"].astype(float), "passed": computed_result(q["yes"], q["no"], q["threshold"].astype(float)), "passed_basis": "computed", "covers": "all"})


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    else:
        save_extra("sd_results", load(), public=True)
