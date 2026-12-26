"""Illinois: taxes, bonds, home rule and other local questions, 1980-2026, from the results that 25 counties publish.

Where the data come from. Illinois has no open statewide list with votes: the state board of elections forbids programs, the state board of education
names outcomes without votes, and the school boards' association prints yearly totals only. These counties publish their own results:
  Clinton      2010-2025  clintonco.illinois.gov, platinumelectionresults.com
  Cook         2020-2024  www.cookcountytreasurer.com, one workbook of all binding money questions with wording, votes and outcome
  DuPage       2011-2026  www.dupageresults.gov
  Hancock      2006-2025  electionstats.hancockcounty-il.gov
  Kane         2012-2026  electionresults.kanecountyil.gov
  Lake         1996-2026  www.lakecountyil.gov, from November 2008 results.enr.clarityelections.com
  LaSalle      2004-2026  www.lasallecountyil.gov
  Macoupin     1972-2026  pastresults.macoupinvotes.gov, results.enr.clarityelections.com
  McLean       2003-2026  www.mcleancountyil.gov, in 2026 results.enr.clarityelections.com
  Montgomery   1981-2023  montgomerycountyil.gov
  Peoria       2006-2026  electionarchive.peoriaelections.gov
  Rock Island  2008-2025  rockislandcountyil.gov
  Sangamon     1998-2026  sccdata.net, from November 2018 results.enr.clarityelections.com
  St. Clair    2000-2026  www.stclaircountyil.gov
  Tazewell     1980-2026  tazewell-il.gov
  Madison 2024-2026, McHenry 2015-2026, Winnebago 2008-2017                                      results.enr.clarityelections.com
  DeKalb 2022-2026, Franklin and Marion 2016-2024, Henry 2017-2025, Pike 2020-2025, Randolph 2016-2026, Wayne 2017-2024  platinumelectionresults.com
il_counties_files.csv names each file with its address, election day and reader (il_counties_read.py). The reader "hand" marks pictures and tables that
no program could read. Their votes were typed by eye into il_counties_labels.csv, 511 lines in all.

Labels. il_counties_labels.csv has one line per question: whose vote, what kind, how much, or why it is left out (`left_out`). The kind comes from the
printed question. Where the paper has a bare name, it comes from the county's sample ballots and notices, from the state board of education's list of
school votes, or from a newspaper found by a web search, and the title says so. "unclear" means that nothing told the kind.

Law: more than half of the votes cast on the question. A tie fails.
  property tax rates   schools 105 ILCS 5/17-3, townships 60 ILCS 1, parks 70 ILCS 1205/5, fire districts 70 ILCS 705/14, mental health 405 ILCS 20/5
  limiting rate        35 ILCS 200/18-190, the state's cap on tax bills (here `levy_limit_override`)
  bonds                schools 105 ILCS 5/19-3
  sales taxes          towns without home rule 65 ILCS 5/8-11-1.1, county public safety and mental health 55 ILCS 5/5-1006.5,
                       school buildings 55 ILCS 5/5-1006.7
  transfer tax         65 ILCS 5/8-3-19
  alcohol              235 ILCS 5/9-2: mostly whether the sale be PROHIBITED, so the title says what a yes does ([yes=prohibits], [yes=allows])
All at https://www.ilga.gov/legislation/ilcs/ilcs.asp. The site could not be opened from here (it sends an incomplete certificate), so the wording was
read in extracts shown by a search engine. The law on libraries, home rule and electricity could not be read at all. Test: Cook, Kane
and St. Clair Counties print the outcome of 204 rows, and all agree with more than half; a tie of 815 to 815 failed. The state board of education's list
of school votes has the same outcome for all 117 rows that it holds too.

Advisory questions are left out. By 10 ILCS 5/28-6 a question that a council or a petition puts without another law behind it has no legal effect. They
were told apart by the words "advisory", "non-binding", "public policy" and "should", and by requests that another government act ("Shall the State of
Illinois ... be asked to"). Questions on cannabis shops and video gambling count as advisory too, because the council decides these by ordinance.

Choices
  - Amounts: a limiting-rate or tax-rate question gives the added rate in mills, a debt service extension base the new yearly sum, a bond its principal.
  - In a primary the same question stands on each party's ballot and on one without a party. The readers add these up.
  - A township's road district has the borders and voters of the township, so its taxes count as the township's.
  - A report shows one county's votes. `covers` names the county, or is "all" where the source says that the whole district is counted: the Treasurer's
    workbook and a few others. add_up() joins the parts of one question that several of these counties counted (34 rows). Other parts are refused by
    the common check or marked "part" in the labels.
  - DuPage's official canvasses also hold the votes of the neighboring counties, but they are offered by a county website that turns programs away. They
    are not used.
  - Chicago, Rockford, Bloomington, Danville, Galesburg, Aurora, Peoria and East St. Louis had election boards of their own, some of them until lately.
    A county's report then lacks the city's votes, so districts that reach into the city are marked "part". Peoria's archive before November 2012 is
    that of the city's board, so there the places that reach outside the city are marked "part".
  - 339 rows come from files that call themselves unofficial (Lake 1996-2008, Sangamon to 2017, Clinton, Henry and Montgomery in part). No official file
    was found for these elections. source_ref says "(unofficial count)".
"""
import sys
from pathlib import Path

import pandas as pd

from ..schema import RAW_COLUMNS, computed_result
from . import web
from .common import save_extra
from .il_counties_read import JUDGE, READERS

HERE = Path(__file__).parent
RAW = web.DIR / "il_counties"
NEW = {"bond", "property_tax", "levy_limit_override", "sales_tax", "other_tax"}


def fetch() -> None:
    """Download every report that is not on disk. The address of a Clarity report holds the number of its last count, so that is asked first."""
    for f in files().itertuples():
        out, url = RAW / f.file, f.url
        try:
            if "/IL/" in url:
                version = web.get(f"{url}/current_ver.txt", out.with_suffix(".ver")).read_text().strip()
                url = f"{url}/{version}/" + ("json/en/summary.json" if out.suffix == ".json" else "reports/summary.zip")
            web.get(url, out)
        except (web.Refused, ValueError) as why:
            print(f.file, why)


def files() -> pd.DataFrame:
    return pd.read_csv(HERE / "il_counties_files.csv", dtype=str).fillna("")


def questions() -> pd.DataFrame:
    """Every question with its votes and its label. A question that a program reads and nobody has labeled stops the build."""
    labels = pd.read_csv(HERE / "il_counties_labels.csv", dtype=str).fillna("")
    typed = labels["yes"].ne("")
    read = [(f.file, str(item), yes, no) for f in files().itertuples() if f.reader in READERS
            for item, words, yes, no in READERS[f.reader](RAW / f.file) if not JUDGE.search(words)]
    read = pd.DataFrame(read, columns=["file", "item", "yes", "no"]).drop_duplicates(["file", "item"])
    d = labels[~typed].drop(columns=["yes", "no"]).merge(read, on=["file", "item"], how="outer", indicator=True, validate="1:1")
    lost = d[d["_merge"] != "both"]
    if len(lost):
        raise ValueError(f"{len(lost)} questions without a label or without votes, such as {lost[['file', 'item', '_merge']].head().values.tolist()}")
    d = pd.concat([d.drop(columns="_merge"), labels[typed]]).merge(files()[["file", "county", "fips", "note"]], on="file", validate="m:1")
    return d.astype({"yes": int, "no": int})


def add_up(d: pd.DataFrame) -> pd.DataFrame:
    """The parts that several counties counted of one question become one row. The labels give such parts the same key."""
    key = d["question"].where(d["question"].ne(""), d["file"] + d["item"])
    out = []
    for _, g in d.groupby([d["date"], d["gov_name"], key], sort=False):
        first = g.sort_values("yes", ascending=False).iloc[0].copy()
        first["yes"], first["no"] = g["yes"].sum(), g["no"].sum()
        first["covers"] = "all" if "all" in set(g["covers"]) else "|".join(sorted(set(g["covers"])))
        first["source_ref"] = " + ".join(f"{f}, question {i}" + (f" ({n} count)" if n else "") for f, i, n in zip(g["file"], g["item"], g["note"]))
        out.append(first)
    return pd.DataFrame(out)


def load() -> pd.DataFrame:
    d = questions()
    d = d[d["left_out"].eq("")].copy()
    d["covers"] = d["covers"].where(d["covers"].ne(""), d["fips"])
    d = add_up(d).assign(source="il_counties", state="IL", threshold=50.0)
    d["amount"] = pd.to_numeric(d["amount"])
    d["amount_kind"] = d["amount_kind"].replace("", "unknown")
    d["new_or_renewal"] = ["new" if m in NEW else "unknown" for m in d["mechanism"]]
    printed = d["official"].ne("")
    d["passed"] = d["official"].eq("passed").where(printed, computed_result(d["yes"], d["no"], d["threshold"]))
    d["passed_basis"] = printed.map({True: "official", False: "computed"})
    return d[[*RAW_COLUMNS, "covers"]].reset_index(drop=True)


if __name__ == "__main__":
    {"fetch": fetch, "build": lambda: save_extra("il_counties", load(), public=True)}[sys.argv[1]]()
