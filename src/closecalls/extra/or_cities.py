"""Oregon: taxes and bonds of cities and counties of May and November 2022, from the election reports of the League of Oregon Cities.

Votes. After each election since May 2022 the league prints a report with the measures of cities, counties and districts of the whole state: what was
asked, passed or failed, and the counts. The counts are those of the first days ("not yet certified"; the November report is dated 17 November 2022).
or_counties has the official counts of five counties (Benton, Clackamas, Marion, Washington, Yamhill), so their places are left out here. The reports of
2024 to 2026 are not read: three years have not passed since. No report on the elections of 2023 was found on the league's site.

Labels. or_cities_labels.csv says for each measure whose vote it was and what it asked; the counts are read from the reports, whose terms do not let us
pass them on. "Renewal": the words say renew, replace or reauthorize, also at a higher rate. "New": a bond, or the words say impose, create or increase.

Clatsop and Tillamook counties show final counts on their own sites. They replace those of the league, and add the one city tax of 2023. The words of
measures 29-162, 29-163, 29-166 and 29-168 are from the notices of Tillamook County (https://www.tillamookcounty.gov/1020/Election-History), those of
4-215, 4-216 and 4-220 from the voters' pamphlet of Clatsop County (https://www.clatsopcounty.gov/1086/Election-Results---2022). The league files Lane
County's levy for parks, 20-335, under advisory questions; what it asked is from a news report of 21 September 2022, before the vote.
That 7-82 changes a levy which Crook County already had is from the county's public notice of August 2022.

Threshold. More than half (Oregon Constitution, Article II section 1). The rule that half of the voters must take part does not hold in May and November
(Article XI sections 11(8) and 11k, https://www.oregonlegislature.gov/bills_laws/Pages/OrConst.aspx).

    python -m closecalls.extra.or_cities fetch
    python -m closecalls.extra.or_cities build
"""
from __future__ import annotations

import re
import subprocess
import sys

import pandas as pd

from ..schema import computed_result
from . import web
from .common import save_extra

RAW = web.DIR / "or_cities"
LABELS = __file__.removesuffix(".py") + "_labels.csv"
SITE = "https://www.orcities.org/download_file/view/"
FILES = {"2022-05-17.pdf": "2295/1354", "2022-11-08.xlsx": "2573/1484"}
CLATSOP = {"2022-11-08_clatsop.pdf": "1567/November-8-2022-General-Election---Final-Official-Summary",
           "2023-05-16_clatsop.pdf": "1711/May-16-2023-Regular-District-Election---Final-Official-Summary"}
TILLAMOOK = {"2022-11-08_tillamook.html": "2574/2022-November-General-Election",
             "2022-05-17_tillamook.pdf": "DocumentCenter/View/16300/detail_results_final_official_abstract_5172022"}
SCAN = {"Tillamook|Tillamook - Veterans|Tax": (5936, 3643, 0, 422, 10001),   # its page 20, typed by eye: yes, no, over votes, under votes, total
        "Tillamook|Tillamook - Library|Levy": (5966, 3762, 5, 268, 10001),
        "Tillamook|Bay City|Levy": (337, 138, 0, 10, 485)}
MAY = re.compile(r"^(?P<county>[A-Z]\w+) +2022 (?:City|County|Fire) {2,}(?P<name>\S.*?) {2,}(?P<kind>\w+) .*?(?P<result>Pass|Fail) +(?P<yes>[\d,]+) +(?P<share>[\d.]+)% +(?P<no>[\d,]+) ")


def fetch():
    for file, address in FILES.items():
        web.get(SITE + address, RAW / file)
    for file, address in CLATSOP.items():
        web.get("https://www.clatsopcounty.gov/DocumentCenter/View/" + address, RAW / file)
    for file, address in TILLAMOOK.items():
        web.get("https://www.tillamookcounty.gov/" + address, RAW / file)


def text(file: str) -> str:
    return subprocess.run(["pdftotext", "-layout", str(RAW / file), "-"], capture_output=True, text=True).stdout


def final() -> pd.DataFrame:
    """The final counts of Clatsop and Tillamook counties, by date and number of the measure."""
    found = [(f[:10], *m) for f in CLATSOP for m in re.findall(r"Measure (\d+-\d+) [^\n]*\n\s*Vote For 1\s+TOTAL\s+Yes\s+([\d,]+)\s+No\s+([\d,]+)", text(f))]
    for f in [f for f in TILLAMOOK if f.endswith(".html")]:
        page = re.sub(r"(?:<[^>]*>|&nbsp;|\s)+", " ", (RAW / f).read_text(errors="replace"))
        found += [(f[:10], *m) for m in re.findall(r"(29-\d+) (?:(?!29-\d).)*?% of Total Yes ([\d,]+) No ([\d,]+)", page)]
    if not all(sum(v[:4]) == v[4] for v in SCAN.values()):
        raise ValueError("a typed count does not add up")
    found += [("2022-05-17", key, *map(str, v[:2])) for key, v in SCAN.items()]
    d = pd.DataFrame(found, columns=["date", "key", "final_yes", "final_no"])
    return d.assign(**{c: d[c].str.replace(",", "").astype(int) for c in ("final_yes", "final_no")})


def measures(file: str) -> pd.DataFrame:
    """One line per measure: key, words, result, yes, no, printed share of yes. Two printed shares are wrong and are taken from the share of no."""
    if file.endswith(".xlsx"):
        d = pd.read_excel(RAW / file, header=None, dtype=str).fillna("")
        d = d[d[0].str.fullmatch(r"\s*\d+-\d+\*?\s*")]
        d = pd.DataFrame(dict(key=d[0].str.strip(" *"), words=d[5].str.strip(), result=d[6].str.strip(), yes=d[7], no=d[9], share=d[8].where(~d[0].str.strip(" *").isin(["23-68", "24-474"]), (100 - pd.to_numeric(d[10], errors="coerce")).astype(str))))
    else:
        d = pd.DataFrame([m.groupdict() for line in text(file).split("\n") if (m := MAY.match(line + " "))])
        d = d.assign(key=d["county"] + "|" + d["name"] + "|" + d["kind"], words="")
    for c in ("yes", "no"):
        d[c] = d[c].str.replace(r"[,.]", "", regex=True).astype(int)                 # a few thousands are set off by a point
    return d.assign(file=file, share=d["share"].astype(float))[["file", "key", "words", "result", "yes", "no", "share"]]


def load() -> pd.DataFrame:
    d, m = pd.read_csv(LABELS), pd.concat([measures(f) for f in FILES])
    d = d.merge(m[m["key"].isin(d["key"])], on=["file", "key"], how="left", validate="one_to_one").assign(date=d["file"].str[:10], threshold=50.0)
    d = d.merge(final(), on=["date", "key"], how="left", validate="one_to_one")
    won = computed_result(d["yes"], d["no"], d["threshold"])
    fits = (100 * d["yes"] / (d["yes"] + d["no"]) - d["share"]).abs().le(0.06) & d["result"].eq("Pass").eq(won.eq(True))
    if (bad := ~fits & (d["file"].isin(FILES) | d["final_yes"].isna())).any():
        raise ValueError(f"missing, or count, share and result do not fit:\n{d[bad].to_string()}")
    d = d.assign(yes=d["final_yes"].fillna(d["yes"]), no=d["final_no"].fillna(d["no"]))
    return d.assign(source="or_cities", source_ref=d["file"] + ": " + d["key"] + d["final_yes"].notna().map({True: ", final count of the county", False: ""}),
                    state="OR", county="", title=d["title"].fillna(d["words"]),
                    passed=computed_result(d["yes"], d["no"], d["threshold"]), passed_basis="computed")


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    else:
        save_extra("or_cities", load(), public=False)
