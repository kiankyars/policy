"""The study's lists of California, Washington and Colorado beside other records of the same votes.

    treasurer  ca_ceda and every line of the State Treasurer's DebtWatch file since 1995 (percentages only, so `common.compare` cannot take it)
    sonoma     ca_ceda and Sonoma County's own election database, 2009 to 2024: https://electionstats.sonomacounty.ca.gov/
    king       wa_sos and King County's precinct results, November elections of 2016 and of 2018 to 2025: https://data.kingcounty.gov/
    schools    wa_sos and the reports of the state's school office on bonds and taxes of school districts, 2012 to 2025 (percentages only):
               https://ospi.k12.wa.us/policy-funding/school-apportionment/school-publications/property-tax-levies
    boulder    co_clarity and Boulder County's own official results of November 2013 and November 2021
    league     co_clarity and the Colorado Municipal League's lists of taxes and debts, which print pass or fail and no votes: https://www.cml.org/

A partner is chosen by place, day and the letter or number of the question, or where each record has one question of that place on that day.
Sonoma County's database gives most questions a name and no letter. There the words of the question decide.
Shares never choose a partner: that would hide the errors we are looking for. Each function writes `<list of the study>_vs_<record>.csv` to
data/extra/second_source; pairs of co_clarity go to data/interim/extra/second_source, since that list may not be passed on. What we found where
two records differ stands in the files `..._traced.csv`, written by hand. Boulder County has taken its page of 2021 off its site, so `fetch` cannot
get it again: put the saved copy at data/raw/extra/co_boulder/2021C.html.

    python -m closecalls.extra.west_records fetch | build
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import urllib.parse

import numpy as np
import pandas as pd
from rapidfuzz import fuzz

from ..panel import load_votes
from . import ca_debtwatch, web
from .common import PRIVATE, SECOND, link

KING = {2016: "b27z-cdmk", 2018: "ghxg-x8xz", 2019: "xmnh-jvpd", 2020: "2824-fjrn", 2021: "4qrf-rjar", 2022: "u2qf-rdct", 2023: "wbb4-8cse", 2024: "uuda-pmuy",
        2025: "rkie-6y8x"}
SONOMA = [(2005, 2012), (2013, 2018), (2019, 2026)]
SCHOOLS = {**{y: [f"{m}/1463{k}{y % 100}forposting.xlsx" for k in ("gf", "bi", "tvf", "cp")] for y, m in ((2026, "2026-04"), (2025, "2025-06"), (2024, "2024-11"), (2023, "2023-11"), (2022, "2023-08"),
                                                                                                          (2021, "2023-08"), (2020, "2023-08"))},
           2019: [f"2023-08/1463{k}19.pdf" for k in ("gf", "bi", "tvf", "cp")], 2018: [f"2023-08/1463{k}.pdf" for k in ("gf", "bi", "tvf", "cp")], 2017: ["2023-08/levy17.pdf"], 2016: ["2023-08/levy16.pdf"]}
LEAGUE = {"tax": "election-tracking--taxes", "debt": "election-tracking---debt"}
_FILLER = re.compile(r"\b(unified|union|joint|elementary|high|school|schools|district|dist|city|town|of|the|county|no|fire|protection|community|college|and)\b|[^a-z0-9 ]")
_YEAR = re.compile(r"[-/ ]?(19|20)\d\d$")


def fetch() -> None:
    for a, b in SONOMA:
        ask = {"global": {"years": {"from": a, "to": b}}, "ballotQuestions": {"text": "", "types": [], "number": "", "divisions": []}, "voterStats": False, "stages": [],
               "specialElectionsOnly": False}
        q = urllib.parse.quote(json.dumps(ask, separators=(",", ":")), safe="")
        web.get(f"https://sonomaca.elstats.civera.com/api/download_search.csv?search={q}&division_type=grand_total", web.DIR / "ca_sonoma" / f"q_{a}_{b}.csv", "-L")
    for year, i in KING.items():
        q = "$select=race,countertype as t,countergroup as g,sum(sumofcount::number) as votes&$group=race,countertype,countergroup&$limit=20000"
        web.get(f"https://data.kingcounty.gov/resource/{i}.json?" + urllib.parse.quote(q, safe="$=&,"), web.DIR / "wa_king" / f"sum_{year}.json", "-g")
    for year, files in SCHOOLS.items():
        for f in files:
            web.get(f"https://ospi.k12.wa.us/sites/default/files/{f}", web.DIR / "wa_ospi" / f"{year}_{f.split('/')[1]}")
    for name in LEAGUE.values():
        web.get(f"https://www.cml.org/docs/default-source/municipal-elections-results/2026/{name}.pdf", web.DIR / "co_cml" / f"{name}.pdf", "-L")
    web.get("https://assets.bouldercounty.gov/wp-content/uploads/2017/06/2013-election-official-results.pdf", web.DIR / "co_boulder" / "2013.pdf", "-L")


def plain(name: str) -> str:
    return " ".join(_FILLER.sub(" ", name.lower()).split())


def letter(text) -> str:
    return _YEAR.sub("", re.sub(r"(?i)^prop(osition)?\s*|^measure\s*", "", str(text)).strip().upper())


def study(source: str) -> pd.DataFrame:
    v = load_votes([source])
    v["date"] = pd.to_datetime(v["date"])
    v["letter"] = v["source_ref"].str.extract(r"\(Measure ([^)]*)\)")[0].fillna("").map(letter)
    return v


def met(share: pd.Series, need: pd.Series) -> np.ndarray:
    return np.where(np.isclose(need, 50), share > 50, share >= need - 0.005)


def once(t: pd.DataFrame, key: list[str]) -> pd.DataFrame:
    return t[~t.duplicated(key, keep=False)]


def write(m: pd.DataFrame, name: str, folder=SECOND) -> pd.DataFrame:
    m = m.sort_values(["date", "gov_name", "vote_id"])
    m = m.assign(**{c: m[c].str[:150] for c in ("title", "title_2") if c in m})
    m.to_csv(folder / f"{name}.csv", index=False)
    print(f"{name}: {len(m):,} pairs, {m['is_money'].sum():,} taxes and bonds, {(~m['same_winner'].astype(bool)).sum()} with a different winner", end="")
    if "points_apart" in m:
        p = m["points_apart"]
        print(f", within 0.1 point {(p <= 0.1).mean():.1%}, within 1 point {(p <= 1).mean():.1%}", end="")
    print()
    return m


def counted(m: pd.DataFrame) -> pd.DataFrame:
    """Shares and winners of pairs that have votes on both sides."""
    a, b = 100 * m["yes"] / (m["yes"] + m["no"]), 100 * m["yes_2"] / (m["yes_2"] + m["no_2"])
    return m.assign(points_apart=(a - b).abs(), same_winner=met(a, m["threshold"]) == met(b, m["threshold"]))


# ---------------------------------------------------------------- California: the State Treasurer
def treasurer() -> pd.DataFrame:
    d = ca_debtwatch.rows()
    d = d[d["date"] >= "1995-02-28"].drop_duplicates(["date", "name", "letter", "yes", "words"]).reset_index(drop=True)
    places = [ca_debtwatch.place(n, c) for n, c in zip(d["name"], d["county"])]
    d["gov_name"], d["gov_type"], d["district_kind"] = zip(*places)
    d["source_ref"] = [f"{t:%Y-%m-%d} {n}, {('Measure ' + x) if x else 'no letter'} (line {r})" for t, n, x, r in zip(d["date"], d["name"], d["letter"], d["row"])]
    d = d.assign(state="CA", title=d["words"] + " (" + d["purpose"] + ")", yes_share=d["yes"].astype(float), threshold=d["need"].map(ca_debtwatch.NEED), letter=d["letter"].map(letter))
    d["passed"] = np.where(d["result"].isin(["Pass", "Fail"]), d["result"].eq("Pass"), met(d["yes_share"], d["threshold"]))          # three lines have no result
    d = link(d)
    a = study("ca_ceda")
    a = a[a["is_money"].astype(bool) & a["gov_id"].notna()]
    cols = ["gov_id", "date", "letter", "source_ref", "title", "yes_share", "passed", "threshold"]
    a, b = a[[*cols, "vote_id", "gov_name", "yes", "no", "margin", "is_money", "county"]], d[[*cols, "gov_name", "county"]].rename(columns={"gov_name": "gov_2", "county": "county_2"})
    key = ["gov_id", "date", "letter"]
    m = [once(a[a["letter"].ne("")], key).merge(once(b[b["letter"].ne("")], key), on=key, suffixes=("", "_2")).assign(how="same letter")]
    alone = once(a, key[:2]).merge(once(b, key[:2]), on=key[:2], suffixes=("", "_2"))
    m.append(alone[~alone["vote_id"].isin(m[0]["vote_id"])].assign(how="one question in each"))
    done = pd.concat(m)
    m.append(near(a[~a["vote_id"].isin(done["vote_id"])], b[~b["source_ref"].isin(done["source_ref_2"])]))
    m = pd.concat(m, ignore_index=True)
    m = m.assign(points_apart=(m["yes_share"] - m["yes_share_2"]).abs(), same_winner=m["passed"].astype(bool) == m["passed_2"].astype(bool))
    return write(m.drop(columns=["letter", "letter_2", "gov_2", "county_2"], errors="ignore"), "ca_ceda_vs_debtwatch_all")


def near(a: pd.DataFrame, b: pd.DataFrame) -> pd.DataFrame:
    """Pairs that the file has under a slightly other name or day: same county and letter, much the same name, at most 40 days apart."""
    first = lambda s: s.fillna("").str.split(r"[;,]").str[0].str.replace(" County", "").str.strip().str.lower()        # noqa: E731
    m = a[a["letter"].ne("")].assign(c=first(a["county"])).merge(b[b["letter"].ne("")].assign(c=first(b["county_2"])), on=["c", "letter"], suffixes=("", "_2"))
    m["days"] = (m["date"] - m["date_2"]).abs().dt.days
    m = m[m["days"] <= 40]
    m["alike"] = [fuzz.token_set_ratio(plain(x), plain(y)) for x, y in zip(m["gov_name"], m["gov_2"])]
    m = m[m["alike"] >= 88].sort_values(["days", "alike"], ascending=[True, False]).drop_duplicates("vote_id").drop_duplicates("source_ref_2")
    return m.drop(columns=["c", "days", "alike", "date_2", "gov_id_2"]).assign(how="near name or day")


# ---------------------------------------------------------------- California: Sonoma County
def sonoma_votes() -> pd.DataFrame:
    """One row per measure. A way of voting (by mail, at the polls) has its own row, unless each repeats the total."""
    q = pd.concat([pd.read_csv(web.DIR / "ca_sonoma" / f"q_{a}_{b}.csv", dtype=str) for a, b in SONOMA])
    q = q[q["question_type"].isin(["Measure", "Bond Measure"]) & q["candidate_name"].isin(["Yes", "No"])]
    q = q.assign(votes=pd.to_numeric(q["votes"], errors="coerce"), way=q["vote_channel"].fillna("all"))
    rows = []
    for contest, g in q.groupby("contest_id"):
        t = g.pivot_table(index="way", columns="candidate_name", values="votes", aggfunc="first")
        if set(t.columns) != {"Yes", "No"}:
            continue
        total = t[t.index.str.contains("Total")]
        t = total.iloc[:1] if len(total) else t.iloc[:1] if len(t) > 1 and (t.nunique() == 1).all() else t
        r, words = g.iloc[0], " ".join(g["question_text"].iloc[0].split())
        found = re.search(r"\bMeasure\s+([A-Z]{1,3})\b", words, re.I)
        rows.append(dict(date=pd.Timestamp(r["election_date"][:10]), letter=found[1].upper() if found else "", place=r["district_name"], type=r["district_type"], words=words, yes_2=t["Yes"].sum(),
                         no_2=t["No"].sum(), source_ref_2=f"Sonoma County election database {r['election_date'][:10]}, contest {contest}, {words[:60]}"))
    s = pd.DataFrame(rows)
    kinds = {"City": "municipality", "Town": "municipality", "County": "county", "School District": "school_district", "School Improvement District": "school_district"}
    return s[(s["yes_2"] + s["no_2"]) > 0].assign(kind=s["type"].map(kinds).fillna("special_district"))


def fits(words: str, title: str, place: str) -> float:
    """How many of the words by which the database names a question stand in the question itself, from 0 to 1. Words count as equal with the same first five letters."""
    stems = lambda s: {w[:5] for w in re.findall(r"[a-z]{3,}", s.lower())}        # noqa: E731
    w = stems(words) - stems(place) - {"simpl", "major", "vote", "pass", "city", "town", "count", "measu", "distr", "schoo", "the", "and", "for", "adjus", "issue"}
    return len(w & stems(title)) / len(w) if w else 0.0


def sonoma() -> pd.DataFrame:
    a = study("ca_ceda")
    level = lambda s: "high" if re.search(r"(?i)\bhigh\b", s) else "elementary" if re.search(r"(?i)\belementary\b", s) else ""        # noqa: E731
    a = a[(a["date"] >= "2009-01-01") & (a["county"].fillna("").str.contains("Sonoma") | a["source_ref"].str.contains("Sonoma County"))]
    a = a.assign(kind=a["gov_type"].where(a["gov_type"].isin(["municipality", "county", "school_district"]), "special_district"))
    m = a.merge(sonoma_votes(), on=["date", "kind"], suffixes=("", "_2"))
    m["alike"] = [100 if k == "county" else fuzz.token_set_ratio(plain(x), plain(y)) for k, x, y in zip(m["kind"], m["gov_name"], m["place"])]
    m = m[(m["alike"] >= 85) & np.array([not (x and y and x != y) for x, y in zip(m["gov_name"].map(level), (m["place"] + " " + m["words"]).map(level))])]
    same = m[m["letter"].ne("") & m["letter"].eq(m["letter_2"])].assign(how="same letter")
    rest = m[~m["vote_id"].isin(same["vote_id"]) & ~m["source_ref_2"].isin(same["source_ref_2"]) & m["letter_2"].eq("")]
    alone = once(rest, ["vote_id"]).pipe(once, ["source_ref_2"]).assign(how="one question in each")
    rest = rest[~rest["vote_id"].isin(alone["vote_id"])]
    rest = rest.assign(fit=[fits(*x) for x in zip(rest["words"], rest["title"], rest["place"])])
    best = lambda k: rest["fit"].eq(rest.groupby(k)["fit"].transform("max")) & rest.groupby(k)["fit"].transform(lambda x: x.eq(x.max()).sum()).eq(1)       # noqa: E731
    m = pd.concat([same, alone, rest[best("vote_id") & best("source_ref_2") & (rest["fit"] >= 0.5)].assign(how="same words")])
    cols = ["vote_id", "date", "gov_name", "source_ref", "yes", "no", "threshold", "is_money", "source_ref_2", "yes_2", "no_2", "how"]
    return write(counted(m[cols]), "ca_ceda_vs_sonoma_county")


# ---------------------------------------------------------------- Washington: King County
def king_votes() -> pd.DataFrame:
    rows = []
    for year in KING:
        d = pd.DataFrame(json.loads((web.DIR / "wa_king" / f"sum_{year}.json").read_text()))
        d = d[d["g"].eq("Total")].assign(votes=lambda x: pd.to_numeric(x["votes"], errors="coerce"), t=lambda x: x["t"].astype(str).str.strip().str.lower())
        for race, g in d.groupby("race"):
            s = g.groupby("t")["votes"].sum()
            pair = next(((y, n) for y, n in (("yes", "no"), ("approved", "rejected"), ("for", "against")) if y in s and n in s), None)
            if pair:
                rows.append(dict(year=year, race=race, yes_2=int(s[pair[0]]), no_2=int(s[pair[1]])))
    return pd.DataFrame(rows)


def number(text: str) -> str:
    found = re.search(r"(?:Proposition|Prop\.?|Amendment|Measure|Referendum|Initiative)\s*(?:No\.?)?\s*(\d+)", text)
    return found[1] if found else "1"


def king() -> pd.DataFrame:
    a, b = study("wa_sos"), king_votes()
    a = a[a["date"].dt.month.eq(11) & (a["county"].fillna("").str.contains("King") | a["gov_name"].eq("Sound Transit"))]
    kind = lambda t: "amendment" if "Amendment" in t else "initiative" if "Initiative" in t or "Referendum" in t else "proposition"          # noqa: E731
    b = b[~b["race"].str.match(r"(?i)initiative|referendum|senate|house|state|advisory|substitute|engrossed") & ~b["race"].str.contains("Advisory|King County (?:Init|Ref|Sen)")]
    b["place"] = b["race"].str.replace(r"\s*(Local |Citizen |Charter )?(Proposition|Amendment|Initiative|Referendum).*$", "", regex=True)
    tidy = lambda s: " ".join(re.sub(r"\b(no|number|city|town|of|the|and|protection|public|proposed|king county(?= \w))\b|[^a-z0-9 ]", " ", s.lower().replace("&", " ")).split())   # noqa: E731
    m = a.assign(year=a["date"].dt.year, n=a["title"].map(number), what=a["title"].str[:60].map(kind)).merge(b.assign(n=b["race"].map(number), what=b["race"].map(kind)), on=["year", "n", "what"])
    m["alike"] = [fuzz.token_sort_ratio(tidy(x), re.sub(r"(school district)\s+\d+", r"\1", tidy(y))) for x, y in zip(m["gov_name"], m["place"])]
    m = m[m["alike"] >= 85].sort_values("alike", ascending=False).drop_duplicates("vote_id").drop_duplicates(["year", "race"])
    m["source_ref_2"] = "King County election results " + m["date"].astype(str).str[:10] + ", " + m["race"]
    return write(counted(m[["vote_id", "date", "gov_name", "title", "source_ref", "yes", "no", "threshold", "is_money", "source_ref_2", "yes_2", "no_2"]]), "wa_sos_vs_king_county")


# ---------------------------------------------------------------- Washington: the state's school office
def school_votes() -> pd.DataFrame:
    """One row per vote of a school district: place, day (up to 2018 only the month), kind of question, percent yes, and whether the amount stands under
    success or failure. Taxes for running costs are listed under each year in which they are collected, so most of them come up more than once."""
    rows = []
    for year, files in SCHOOLS.items():
        for f in files:
            path = web.DIR / "wa_ospi" / f"{year}_{f.split('/')[1]}"
            if path.suffix == ".xlsx":
                d = pd.read_excel(path, header=None)
                top = d.index[d[0].eq("County")][0]
                name = {i: str(x).lower() for i, x in d.loc[top].items()}
                at = {k: next(i for i, x in name.items() if re.search(w, x)) for k, w in dict(code="ccddd", place="district", day="date", won="success|pass", lost="^levy fail|sum of fail|failure", yes="percent|% yes").items()}
                kind = re.search(r"1463(gf|bi|tvf|cp)", path.name)[1]
                for r in d.loc[top + 1:].itertuples(index=False):
                    if re.fullmatch(r"\d{5}", str(r[at["code"]])) and str(r[at["code"]]) != "00000" and pd.notna(r[at["yes"]]) and r[at["yes"]] > 0:
                        won, lost = (pd.to_numeric(r[at[k]], errors="coerce") > 0 for k in ("won", "lost"))
                        rows.append((year, kind, str(r[at["code"]]), str(r[at["place"]]), pd.Timestamp(r[at["day"]]), 100 * float(r[at["yes"]]), True if won and not lost else False if lost and not won else None))
                continue
            text, kind, edge = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, check=True).stdout, "", None
            for line in text.splitlines():
                if m := re.search(r"Report 1463-(GFSUM|GF|BI|TVF|CP)\s*$", line):
                    kind, edge = m[1].lower(), None
                elif re.search(r"Success\s+Failure|Success.*Votes", line):
                    edge = (line.index("Success") + 7 + line.index("Failure") + 7) / 2 if "Failure" in line else None
                m = re.match(r"(?:[A-Z .]*?|\s*[A-Z][A-Za-z .]*?)\s*(\d{5})\s+(.+?)\s+(?:\d+\s+)?([A-Z][a-z]{2})-(\d\d)\s+(.*?)([\d.]+)%\s*$", line)
                if m and kind in ("gf", "bi", "tvf", "cp"):
                    sums = [x.end() for x in re.finditer(r"\d[\d,]{3,}\d", line[m.start(5):m.end(5)])]
                    won = None if edge is None or len(sums) != 1 else m.start(5) + sums[0] <= edge
                    rows.append((year, kind, m[1], m[2], pd.Timestamp(f"{m[3]} 20{m[4]}"), float(m[6]), won))
    d = pd.DataFrame(rows, columns=["report", "kind", "code", "place", "day", "yes_share_2", "passed_2"])
    d["yes_share_2"] = d["yes_share_2"].where(d["yes_share_2"] <= 100)                       # three slips of the report
    return d


def purpose_of(title: str, mechanism: str) -> str:
    """The school office's four kinds: bonds, and taxes for running costs, for buildings and equipment, and for buses. "" where the ballot does not say."""
    if mechanism == "bond":
        return "bi"
    kinds = {"tvf": r"transportation|\bbus", "cp": r"capital|techn|facilit|building|repair|safety|modern|construct", "gf": r"program|operat|maint|m ?& ?o|ep ?& ?o|enrich|learning|excess|general fund|support"}
    found = {k for k, w in kinds.items() if re.search(w, title, re.I)}
    return "tvf" if "tvf" in found else "gf" if found == {"gf"} else "cp" if found == {"cp"} else ""


def schools() -> pd.DataFrame:
    a = pd.concat([study("wa_sos"), study("wa_counties")])
    a = a[a["gov_type"].eq("school_district") & a["is_money"].astype(bool) & a["gov_id"].notna() & a["date"].between("2012-02-01", "2025-12-31")]
    a["kind"] = [purpose_of(t, m) for t, m in zip(a["title"], a["mechanism"])]
    d = school_votes()
    # In one report a district can have two questions of one kind on one day. Which is which cannot be told without the shares, so these stay out.
    several = d.drop_duplicates(["report", "kind", "code", "day", "yes_share_2"]).groupby(["kind", "code", "day"])["report"].transform(lambda y: y.duplicated(keep=False).any())
    d = d.assign(several=several.reindex(d.index)).sort_values("report")
    d["several"] = d.groupby(["kind", "code", "day"])["several"].transform("max").astype(bool)
    d = d.drop_duplicates(["kind", "code", "day"], keep="last")
    places = d.drop_duplicates("code")[["code", "place"]]
    places = link(places.assign(state="WA", gov_type="school_district", district_kind="", county="", gov_name=places["place"].str.replace(r"\s*School District.*", "", regex=True) + " School District", date=pd.Timestamp("2016-11-08")))
    d = d.merge(places[["code", "gov_id"]], on="code")
    d["month"], a["month"] = d["day"].dt.strftime("%Y-%m"), a["date"].dt.strftime("%Y-%m")
    key = ["gov_id", "month", "kind"]
    alone = once(a[a["kind"].ne("")], key).merge(once(d[~d["several"]], key), on=key).assign(how="one question of that kind in each")
    rest = lambda x: x.assign(tax=x["kind"].ne("bi"))[lambda y: y["tax"]]                    # noqa: E731
    left, right = rest(a[~a["vote_id"].isin(alone["vote_id"])]), rest(d.merge(alone[["code", "month", "kind"]], how="left", on=["code", "month", "kind"], indicator=True).query("_merge == 'left_only'"))
    more = once(left, key[:2]).drop(columns="kind").merge(once(right[~right["several"]], key[:2]), on=key[:2]).assign(how="the only other tax in each")
    m = pd.concat([alone, more], ignore_index=True)
    share = 100 * m["yes"] / (m["yes"] + m["no"])
    won = pd.Series(met(m["yes_share_2"], m["threshold"]), index=m.index)
    m["passed_2"] = m["passed_2"].where(m["passed_2"].notna(), won).astype(bool)
    m = m.assign(points_apart=(share - m["yes_share_2"]).abs(), same_winner=m["passed"].astype(bool) == m["passed_2"],
                 source_ref_2="state school office, report 1463-" + m["kind"].str.upper() + " of " + m["report"].astype(str) + ", " + m["code"] + " " + m["place"] + ", " + m["month"])
    print(f"schools: {len(a):,} school votes of the study from February 2012 to 2025, {len(d):,} in the reports, {d['gov_id'].isna().sum()} of these without a place")
    return write(m[["vote_id", "date", "gov_name", "title", "source_ref", "yes", "no", "threshold", "is_money", "passed", "source_ref_2", "yes_share_2", "passed_2", "how", "points_apart", "same_winner"]], "wa_sos_vs_school_office")


# ---------------------------------------------------------------- Colorado: Boulder County
def boulder() -> pd.DataFrame:
    """Every vote of co_clarity in Boulder County on two days. The county prints a head line for each question, then the votes for and against."""
    folder, key = web.DIR / "co_boulder", lambda s: re.sub(r"[^A-Z0-9]|REFERRED|\bNO\b\.?", "", re.sub(r"\bNO\.", "", s.upper()))         # noqa: E731
    subprocess.run(["pdftotext", "-layout", str(folder / "2013.pdf"), str(folder / "2013.txt")], check=True)
    page = re.sub(r"(?s)<script.*?</script>|<style.*?</style>|&nbsp;", "", (folder / "2021C.html").read_text(errors="replace"))
    text = {2013: (folder / "2013.txt").read_text(errors="replace"), 2021: re.sub(r"<[^>]+>", " ", re.sub(r"\s*</t[dh]>\s*", "  ", page))}
    a, rows = study("co_clarity"), []
    a = a[a["date"].isin(pd.to_datetime(["2013-11-05", "2021-11-02"])) & a["source_ref"].str.split(":").str[0].str.contains("Boulder")]
    for r in a.itertuples():
        lines = [" ".join(x.split()) for x in text[r.date.year].splitlines() if x.strip()]
        name = key(r.source_ref.split(": ", 1)[1])
        at = [i for i, x in enumerate(lines) if key(x).startswith(name) or key(" ".join(lines[i:i + 2])).startswith(name)]
        count = {}
        for x in re.finditer(r"(?i)\b(YES|FOR|NO|AGAINST)\b(?:/\w+)?(?: THE MEASURE)? ([\d,]+)\b", " ".join(lines[at[-1]:at[-1] + 12]) if at else ""):
            count.setdefault("yes_2" if x[1].upper() in ("YES", "FOR") else "no_2", int(x[2].replace(",", "")))
        rows.append(dict(vote_id=r.vote_id, source_ref_2=f"Boulder County, official results of {r.date:%Y-%m-%d}, {r.source_ref.split(': ', 1)[1]}", **count))
    m = a.merge(pd.DataFrame(rows), on="vote_id")
    print(f"boulder: {len(a)} votes, {m['yes_2'].notna().sum()} found; not found:", m.loc[m["yes_2"].isna() | m["no_2"].isna(), "source_ref"].tolist())
    m = m[m["yes_2"].notna() & m["no_2"].notna()]
    cols = ["vote_id", "date", "gov_name", "title", "source_ref", "yes", "no", "threshold", "is_money", "source_ref_2", "yes_2", "no_2"]
    return write(counted(m[cols]), "co_clarity_vs_boulder_county", PRIVATE / "second_source")


# ---------------------------------------------------------------- Colorado: the Municipal League
def league_marks(kind: str) -> pd.DataFrame:
    """Each "pass" or "fail" of one list with its town and year. The year is that of the nearest column head."""
    pdf = web.DIR / "co_cml" / f"{LEAGUE[kind]}.pdf"
    subprocess.run(["pdftotext", "-tsv", str(pdf), str(pdf.with_suffix(".tsv"))], check=True)
    d = pd.read_csv(pdf.with_suffix(".tsv"), sep="\t", quoting=3, keep_default_na=False, dtype={"text": str})
    d = d[~d["text"].str.startswith("###") & d["text"].str.strip().ne("")]
    rows, town = [], ""
    for _, g in d.groupby("page_num"):
        g = g.assign(mid=g["left"] + g["width"] / 2)
        years = g[g["text"].str.fullmatch(r"199\d|20[0-2]\d")]
        top = years["top"].round().value_counts().index[0]
        head = years[(years["top"] - top).abs() < 3]
        body = g[g["top"] > top + 5]
        edge, start = body["left"].min(), head["mid"].min() - 12
        second = body[(body["left"] > edge + 20) & (body["mid"] < start)]["left"].round().value_counts().index[0] - 2                     # where the words begin
        names = body[body["left"] < edge + 12]
        for w in body[body["text"].str.lower().str.fullmatch(r"(pass|fail)(ed|es)?") & (body["mid"] > start)].itertuples():
            above = names[names["top"] <= w.top + 3]
            if len(above):
                line = body[((body["top"] - above["top"].max()).abs() < 3) & (body["left"] < second)]
                town = " ".join(line.sort_values("left")["text"])
            words = body[((body["top"] - w.top).abs() < 3) & (body["left"] >= second) & (body["mid"] < start)].sort_values("left")["text"]
            rows.append(dict(gov_name=town, year=int(head.loc[(head["mid"] - w.mid).abs().idxmin(), "text"]), won=w.text.lower().startswith("pass"), words=" ".join(words), kind=kind))
    return pd.DataFrame(rows)


def league() -> pd.DataFrame:
    """Towns and years with the same number of taxes, or of debts, in both. The league does not say which mark belongs to which question on the
    ballot. So a vote is kept only where it stands alone or where the league gives all questions of the town and year the same mark."""
    a = study("co_clarity")
    a = a[a["gov_type"].eq("municipality") & a["is_money"].astype(bool) & a["mechanism"].ne("levy_limit_override")]
    a = a.assign(year=a["date"].dt.year, kind=np.where(a["mechanism"].eq("bond"), "debt", "tax"), gov_name=a["gov_name"].str.strip())
    key = ["gov_name", "year", "kind"]
    b = pd.concat([league_marks(k) for k in LEAGUE]).groupby(key).agg(n_2=("won", "size"), won_2=("won", "sum"), words=("words", "; ".join)).reset_index()
    a["n"] = a.groupby(key)["vote_id"].transform("size")
    m = a.merge(b, on=key)
    print(f"league: {len(m[key].drop_duplicates()):,} towns and years in both, the same number of questions in {len(m.loc[m['n'].eq(m['n_2']), key].drop_duplicates()):,}")
    m = m[m["n"].eq(m["n_2"]) & (m["won_2"].eq(0) | m["won_2"].eq(m["n_2"]))]
    m["passed_2"] = m["won_2"].gt(0)
    m = m.assign(same_winner=m["passed"].astype(bool).eq(m["passed_2"]), source_ref_2="Colorado Municipal League, list of " + m["kind"] + ", " + m["gov_name"] + ", " + m["year"].astype(str) + ": " + m["words"])
    cols = ["vote_id", "date", "gov_name", "title", "yes", "no", "passed", "is_money", "source_ref_2", "passed_2", "n", "same_winner"]
    return write(m[cols], "co_clarity_vs_cml", PRIVATE / "second_source")


if __name__ == "__main__":
    if sys.argv[1:] == ["fetch"]:
        fetch()
    elif sys.argv[1:] == ["build"]:
        for step in (treasurer, sonoma, king, schools, boulder, league):
            step()
    else:
        sys.exit("usage: python -m closecalls.extra.west_records fetch | build")
