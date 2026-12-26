"""Florida: local questions from the results pages of the county supervisors of elections, 2006 to 2026.

Votes. Every county runs its own elections. Two sites hold most of the results:
  enr.electionsfl.org                 one page per county and election; the page lists every contest with its totals
  results.enr.clarityelections.com    Martin County only: one CSV of totals per election
fl_counties_files.csv lists the elections. Nobody publishes a list of the pages of the first site. Their numbers were gathered from a search engine and from
links on county sites, and for Palm Beach, Miami-Dade, Sarasota, Escambia and Lake the numbers beside known ones were tried as well. An election can be missing.

Labels. The pages give a short title and the names of the two choices, never the question itself. fl_counties_votes.csv therefore says by hand, for every
question on taxes and debt, whose vote it is, what it was about, and new or renewal. The facts behind these labels: the choices ("for the half-cent tax"),
the state's history of county sales taxes (Local Government Financial Information Handbook 2025, pages 155 to 158, https://edr.state.fl.us), earlier
votes on the same tax, and TaxWatch's reports on local referendums (https://floridataxwatch.org). Other questions (charters, land, alcohol) are sorted by
the words of their titles; where the title does not name the place or the subject they are left out (most of those without a place are judges listed by name only).
An ordinance named only by its number says nothing about the subject.

New or renewal. One rule for every tax: a tax of the same government that takes the place of one about to end is a renewal, also at a higher rate. A tax that is
raised while the old one still has years to run is new, and so is one that comes back after it had ended.

Threshold. More than half, for every kind of vote in this list. A tie fails.
  bonds           "a majority of the votes cast" (Florida Statutes 100.281 and 100.201; constitution, article VII, section 12)
  school millage  "a majority of the electors participating in the election vote in favor" (1011.73)
  sales tax       "a majority of the electors of the county voting in a referendum" (212.055)
  hotel tax       "a majority of the electors voting on the question" (125.0104(6)(c))
  children's services councils   "a majority vote of those electors voting on the question" (125.901(1))
  https://www.flsenate.gov/Laws/Statutes/2024/100.281, .../1011.73, .../212.055, .../125.0104 and .../125.901
The three fifths that Florida asks for are for amendments of the state constitution, which are not in this list. A city or county charter may ask for more
than half for its own changes; that is not checked here and touches only the kind "governance".

Kinds. A yes that lets a city or county exempt new firms from the property tax lowers a tax: "other". The law prescribes the names of the two choices for this
question ("Yes, for authority to grant exemptions", Florida Statutes 196.1995), so it is known even where the title says nothing. A question on how a council may
borrow is governance. Children's services councils and fire districts are special districts of their own.

Parts. Longboat Key lies in Manatee and Sarasota County, and so does the Englewood fire district in Sarasota and Charlotte: the parts are added.
Four questions of Longboat Key (2009, 2011, 2015) are left out because the page of Manatee County is missing. Votes that only a part of the county or city could
cast are left out: the hotel tax for the north of Walton County (2020), the two beach districts of Longboat Key (2020), and annexations, where the people on the
land vote and not those of the city.
"""
from __future__ import annotations

import csv
import gzip
import io
import re
import sys
import zipfile
from functools import lru_cache

import pandas as pd
from lxml import html

from ..geo import load_govs
from ..schema import computed_result
from . import web
from .common import save_extra

DIR = web.DIR / "fl_counties"
HERE = __file__.removesuffix(".py")
ENR = "https://enr.electionsfl.org/{}/{}/Summary/"
CLARITY = "https://results.enr.clarityelections.com/FL/Martin/{}"
NOT_A_CHOICE = re.compile(r"under ?votes?|over ?votes?|write-? ?in|blank|^\W*\(STATS\)$", re.I)
YES = re.compile(r"^\W*(yes|for|approve|si|sí|in favor)\b", re.I)
NO = re.compile(r"^\W*(no?|n0|against|reject)\b", re.I)
PARTY = re.compile(r" ?\((NON|NP|NPA|NOP|STATS)\)| ?\(Vote For \d\)", re.I)
# questions to the whole state, and judges who ask to be kept
JUDGE = re.compile(r"justice|su?preme|appeal|\bDCA|\bSCJ\b|\bretain\b|retention|circuit judge|(1st |fourth |fifth |5th )?dist(rict)?\.? c(our)?t|\bjudge\b", re.I)
STATEWIDE = re.compile(
    r"\bconst(\.|itutional|amen)? ?(amend|amdt|rev|\d)|constamen|state (const|amend|referendum)|florida const|statewide|water and land conserv|marijuana|prospective appoint|solar|first responder|homestead(?=.*(tax|exem|assess))|amend.*homestead|"
    r"limitations? on (the )?(property|assessment)|voter control of gambling|voting restoration|supermajority|crime victims|survivor benefits|offshore|vaping|state and local gov|property rights; removal|lobb(y)?ing and abuse|"
    r"dog racing|citizenship requirement|minimum wage|all voters vote|voter approval of const|surviving spouse|spouses of certain|critical public serv|(?<!non)partisan (sch|election of (members|sch))|right to (fish|hunt)|interference with abortion|"
    r"annual adjust|public campaign financ|tangible personal|health care services|revenue limitation|state courts|religious freedom|student body|funding of abortion|disabled veterans|personal property tax|property tax limit|"
    r"military benefits|increased tax exemption|limits? (on )?prop|limit assess|lim\. of assess|ad valorem tax$|tax exempt for public service", re.I)
NUMBERED = re.compile(r"^\W*((no|number|#)?\.? ?\d+ ?[-:.,]? ?)?(amend\w*|amdmt|amdt|amnd\w*|revision|const\w*)?\.? ?(no|number|#)?\.? ?\d*\W*$", re.I)
PLACE = re.compile(r"\b(town|city|village|county|charter|district|school|referendum|question)\b", re.I)
SUBJECTS = [
    ("other", "other", r"exempt(ion|ed)?s?\b.*\b(tax|business|economic)|economic development"),
    ("alcohol", "other", r"alcohol|liquor|\bbeer\b|sunday sale"),
    ("cannabis", "other", r"cannabis|dispensar"),
    ("governance", "general", r"charter|term[s ]|\bterms?\b|limit|elect|council|commission|mayor|manager|vacan|run-?off|recall|initiative|petition|candidat|qualif|salar|compens|attorney|clerk|ethic|inspector|nepotis|quorum|meeting|"
                              r"preamble|boundar|incorporat|municipalit|superintendent|appoint|forfeit|auditor?|ordinance(?! ?[\d-]| no\b)|investigative panel|bill of rights|remov|oath|budget report|purchas|contract|board"),
    ("land_use", "other", r"height|densit|zon(e|ing)|\bfar\b|floor area|land use|annex|building|develop|subdivision|stories|architect"),
    ("other", "parks_culture", r"\bparks?\b|beach|marina|waterfront|golf|histor|holocaust|librar|open space|trail"),
    ("other", "other", r"lease|sale of|sell|convey|slot|casino|gambl|hotel|airport|fluorid|pension|retire|plastic|parking|cruise|property|stadium|\bland\b"),
]
SHORT = {"MIABCH": "Miami Beach", "MIA BCH": "Miami Beach", "MIALAKES": "Miami Lakes", "MIAMILAKES": "Miami Lakes", "MIA GARDENS": "Miami Gardens", "MIAMISPRINGS": "Miami Springs", "KEYBISCAYNE": "Key Biscayne",
         "NBAYVILLAGE": "North Bay Village", "N BAY VILLAGE": "North Bay Village", "SMIAMI": "South Miami", "SOUTHMIA": "South Miami", "CGABLES": "Coral Gables", "PALMETTOBAY": "Palmetto Bay", "CUTLERBAY": "Cutler Bay",
         "BALHARBOUR": "Bal Harbour", "BAY HARBOR": "Bay Harbor Islands", "FMB": "Fort Myers Beach", "FT LAUDERDALE": "Fort Lauderdale", "LAUDERDALE BY THE SEA": "Lauderdale-By-The-Sea", "CNTYCHTRAMDT": "Miami-Dade County",
         "GOLDEN BCH": "Golden Beach", "KW": "Key West", "SURFSIDE": "Surfside", "ST AUGUSTINE": "St. Augustine", "ST AUGUSTINE BEACH": "St. Augustine Beach", "ST CLOUD": "St. Cloud", "ST PETE BEACH": "St. Pete Beach", "PT ST LUCIE": "Port St. Lucie"}


@lru_cache(maxsize=1)
def tables() -> tuple[pd.DataFrame, pd.DataFrame]:
    return tuple(pd.read_csv(f"{HERE}_{n}.csv", dtype=str, keep_default_na=False) for n in ("files", "votes"))


def path_of(page: str):
    code, number = page.split("_")
    return DIR / "clarity" / f"Martin_{number}.zip" if code == "MRT" else DIR / "enr" / f"{page}.html.gz"


def fetch() -> None:
    """Downloads the results pages that are missing."""
    for page in tables()[0]["page"]:
        code, number = page.split("_")
        out = path_of(page)
        if out.exists():
            continue
        try:
            if code == "MRT":
                version = web.get(CLARITY.format(f"{number}/current_ver.txt"), DIR / "clarity" / f"Martin_{number}_ver.txt").read_text().strip()
                web.get(CLARITY.format(f"{number}/{version}/reports/summary.zip"), out)
            else:
                plain = web.get(ENR.format(code, number), out.with_suffix(""))
                with gzip.open(out, "wb") as f:
                    f.write(plain.read_bytes())
                plain.unlink()
        except (web.Refused, ValueError) as e:
            print(page, e)


# ------------------------------------------------------------------ reading
def words(e) -> str:
    return " ".join(e.text_content().split())


def number(s: str) -> int | None:
    s = s.replace(",", "").strip()
    return int(s) if s.isdigit() else None


def read_enr(path) -> list[tuple[str, str, list[tuple[str, int | None]]]]:
    """Contests of a page: number, title, and the choices with their votes."""
    text = gzip.open(path, "rt", encoding="utf8", errors="replace").read()
    page = html.fromstring(re.sub(r"(?s)<(script|style|svg|title|legend)\b.*?</\1>|<img\b[^>]*>", " ", text))
    out = []
    for race in page.xpath("//div[contains(concat(' ',@class,' '),' Race ')]"):
        rows = race.xpath(".//div[contains(@class,'GraphicalResults')]//div[contains(@class,'ResultsRow')]")
        choices = [(words(r.xpath(".//*[contains(@class,'ChoiceColumn')]")[0]), number(words(r.xpath(".//*[contains(@class,'ResultsColumn')]")[-1]))) for r in rows]
        out.append((race.get("id"), words(race.xpath(".//*[contains(@class,'RaceName')]")[0]), choices))
    return out


def read_clarity(path) -> list[tuple[str, str, list[tuple[str, int | None]]]]:
    """The same from a CSV of totals. The number of a contest is that of its first line."""
    out: dict[str, tuple] = {}
    with zipfile.ZipFile(path) as z:
        for r in csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding="utf8", errors="replace")):
            out.setdefault(r["contest name"], (r["line number"], r["contest name"], []))[2].append((r["choice name"], number(r["total votes"])))
    return list(out.values())


def questions(page: str) -> pd.DataFrame:
    """Contests with one yes and one no."""
    rows = []
    for contest, title, choices in (read_clarity if page.startswith("MRT") else read_enr)(path_of(page)):
        real = [(c, n) for c, n in choices if not NOT_A_CHOICE.search(c)]
        yes, no = [n for c, n in real if YES.search(c)], [n for c, n in real if NO.search(c)]
        if len(real) == 2 and len(yes) == len(no) == 1:
            rows.append({"page": page, "contest": contest, "title": PARTY.sub("", title).strip(), "yes": yes[0], "no": no[0], "choices": " / ".join(PARTY.sub("", c) for c, _ in real)})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ sorting
def is_local(title: str) -> bool:
    if re.match(r"\W*(city|town|village) of ", title, re.I):
        return True
    if JUDGE.search(title) and not re.search(r"charter|school|referend|court ?house|bond|tax|millage|personnel", title, re.I):
        return False
    return not STATEWIDE.search(title) and not (NUMBERED.match(title) and not PLACE.search(title))


@lru_cache(maxsize=None)
def cities(county: str) -> dict[str, str]:
    """Names of the cities of a county, as they stand in a title in capitals."""
    g = load_govs()
    g = g[g["state"].eq("FL") & g["kind"].eq("municipality") & g["county"].str.upper().str.contains(county.upper().replace("DESOTO", "DE ?SOTO"))]
    names = {re.sub(r"^(CITY|TOWN|VILLAGE) OF ", "", n) for n in g["name"]}
    return {n.replace(".", "").replace("-", " "): n.title() for n in names}


def whose(title: str, county: str) -> tuple[str, str]:
    """(name, type) of the government that a title names, or two empty strings."""
    own = ("Jacksonville", "municipality") if county == "Duval" else (county, "county")      # one government since 1968
    t = " " + re.sub(r"[^A-Z0-9 ]+", " ", title.upper().replace(".", "")) + " "
    short = [SHORT[k] for k in sorted(SHORT, key=len, reverse=True) if f" {k} " in t or (len(k) > 6 and f" {k}" in t)]
    found = [cities(county)[k] for k in sorted(cities(county), key=len, reverse=True) if f" {k} " in t and not (k == county.upper() and "CITY" not in t)]
    if short or found:
        name = (short + found)[0]
        return own if name.endswith("County") else (name, "municipality")
    if re.search(r"school (board|district)", title, re.I):
        return f"{county} County School District", "school_district"
    return own if re.search(r"\bcounty(wide)?\b|\bCO\. QUESTION", title, re.I) else ("", "")


def subject(title: str, county: str) -> tuple[str, str]:
    """(mechanism, purpose) from the words of a title without the names of cities: "Miami Beach" is not about a beach."""
    names = sorted([*cities(county), *SHORT], key=len, reverse=True)
    t = re.sub(r"\b(" + "|".join(re.escape(n).replace(r"\ ", r"[ .-]+") for n in names) + r")(?=\b|[A-Z])", " ", title, flags=re.I)
    t = re.sub(r"\bboard of county commissioners", " ", t, flags=re.I)                  # who asks, not what is asked
    for mechanism, purpose, words_ in SUBJECTS:
        if re.search(words_, t, re.I):
            return mechanism, purpose
    return "", ""


def by_rule(q: pd.DataFrame) -> pd.DataFrame:
    """Labels for the questions that are not about taxes or debt."""
    place = [whose(t, c) for t, c in zip(q["title"], q["county"])]
    kind = [subject(t, c) for t, c in zip(q["title"], q["county"])]
    q = q.assign(gov_name=[p[0] for p in place], gov_type=[p[1] for p in place], district_kind="", mechanism=[k[0] for k in kind], purpose=[k[1] for k in kind],
                 new_or_renewal="unknown", amount="", amount_kind="", about="", leave_out="")
    firms = q["choices"].str.contains("authority to grant", case=False)        # the choices that Florida Statutes 196.1995 prescribes for this one question
    q.loc[firms, ["mechanism", "purpose", "about"]] = "other", "other", "power to exempt new businesses from the property tax"
    q.loc[q["mechanism"].eq(""), "leave_out"] = "the title does not say what the question is"
    q.loc[q["gov_name"].eq(""), "leave_out"] = "the title does not say whose vote it is"
    advice = q["title"].str.contains(r"straw|non-?binding|opinion|advisory", case=False)
    q.loc[advice, "leave_out"] = "not binding"
    q.loc[q["choices"].str.contains("for annexation", case=False), "leave_out"] = "annexation: the vote of the people on the land, not of the city"
    small = q["title"].str.contains(r"special (dependent )?(tax(ing)?)? ?district|dependent (tax|district)|recreation district|sec guard|lago vista|lake magdalene", case=False)
    q.loc[small, "leave_out"] = "a district of a few streets"
    return q


def add_parts(q: pd.DataFrame) -> pd.DataFrame:
    """A place in two counties: the same question on the same day, one part in each county."""
    g = load_govs().query("state == 'FL' and kind == 'county'")
    fips = {re.sub(r"\W", "", n.upper().replace("COUNTY OF ", "")): c for n, c in zip(g["name"], g["county_fips"])} | {"DUVAL": "12031"}
    q = q.assign(covers=[fips[re.sub(r"\W", "", c.upper())] for c in q["county"]])
    double = q["gov_name"].isin(["Longboat Key", "Englewood Area Fire Control District"]) & q["about"].ne("")
    side = q["about"].where(double, q["page"] + q["contest"])
    first = q.assign(side=side).groupby(["date", "gov_name", "side"], sort=False)
    return first.agg({**{c: "first" for c in q.columns if c not in ("yes", "no", "covers", "ref", "date", "gov_name")}, "yes": "sum", "no": "sum", "covers": "|".join, "ref": " + ".join}).reset_index()


def load() -> pd.DataFrame:
    files, votes = tables()
    use = files[files["leave_out"].eq("")]
    q = pd.concat([questions(p) for p in use["page"] if path_of(p).exists()], ignore_index=True).merge(files[["page", "county", "date", "called"]], on="page")
    known = q.merge(votes, on=["page", "contest"])
    rest = q.merge(votes[["page", "contest"]], how="left", indicator=True)
    rest = by_rule(rest[rest.pop("_merge").eq("left_only") & rest["title"].map(is_local)])
    q = pd.concat([known, rest], ignore_index=True)
    print("left out:", q["leave_out"].replace("", pd.NA).value_counts().to_dict())
    q = q[q["leave_out"].eq("") & (q["yes"].fillna(0) + q["no"].fillna(0) > 0)]
    q["ref"] = q["page"] + "_" + q["contest"] + q["called"].map(lambda c: " (page headed unofficial)" if c == "unofficial" else "")
    q["title"] = [f"{t} ({a})" if a else t for t, a in zip(q["title"], q["about"])]
    q = add_parts(q)
    yes, no = q["yes"].astype(int), q["no"].astype(int)
    return pd.DataFrame({
        "source": "fl_counties", "source_ref": q["ref"], "state": "FL", "date": q["date"], "gov_name": q["gov_name"], "gov_type": q["gov_type"], "district_kind": q["district_kind"].replace("", None),
        "county": q["county"], "title": q["title"], "mechanism": q["mechanism"], "purpose": q["purpose"], "new_or_renewal": q["new_or_renewal"], "amount": pd.to_numeric(q["amount"], errors="coerce"),
        "amount_kind": q["amount_kind"].replace("", "unknown"), "yes": yes, "no": no, "threshold": 50.0, "passed": computed_result(yes, no, 50.0), "passed_basis": "computed", "covers": q["covers"]})


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    else:
        save_extra("fl_counties", load(), public=True)
