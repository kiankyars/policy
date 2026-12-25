"""Places that chose a rule, part one: cannabis shops, small casinos and the four-day school week.

    python -m closecalls.extra.rules_lists_a fetch    downloads, through web.get
    python -m closecalls.extra.rules_lists_a build    writes cannabis_shops, casino_refused and four_day_week to data/extra/rules/,
                                                      and Michigan's part of cannabis_shops, which is not shared, to data/interim/extra/rules/

One row per place of the state, yes and no. Written without sight of any outcome. docs/data/extra_rules_a.md says what was checked and what is
missing.

Cannabis shops, adopted = 1 where shops are allowed.
  New Jersey. The state's table of the places that let in any of six classes of cannabis business; class 5 is the shop. A town could refuse by
    ordinance until 21 August 2021. One that did nothing is open for five years, one that refused may open at any time (N.J.S.A. 24:6I-45,
    https://law.justia.com/codes/new-jersey/title-24/section-24-6i-45/). The table has no dates. A news site kept a copy of the state's first
    one, of 14 May 2024. A place that allows shops today but not in that copy changed later or was missed then, so its date is left empty. The
    state's list of licensed businesses has shops in some towns that do not allow them by the table. `adopted` follows the table, `detail` says so.
  New York. The state's list of places that opted out of shops, of on-site consumption or of both. Their local law had to pass by 31 December
    2021 and can only be taken back since (Cannabis Law 131, https://www.nysenate.gov/legislation/laws/CAN/131). `adopted` follows the edition of
    17 September 2026. Four places still refused shops in the edition of 18 August; they carry the date of the later one. The state says nothing
    on earlier changes. rules_lists_a_ny_changes.csv holds twelve that the press reports, with their day where it is known.
  Michigan. Shops are allowed unless the place opts out (MCL 333.27956, https://www.legislature.mi.gov/Laws/MCL?objectName=MCL-333-27956).
    Places may, but need not, tell the state. The state took its list off the web. A TV station (ClickOnDetroit) printed it on 12 December 2023,
    as a table that offers its data for download. The common date is 1 November 2019, when the state began to take applications.
Small casinos, adopted = 1 where the place refused one. Pennsylvania's Gaming Control Board lists the resolutions, with their day. They had to be
  there by 31 December 2017 and can be taken back once (4 Pa.C.S. 1305.1,
  https://law.justia.com/codes/pennsylvania/2022/title-4/chapter-13/section-1305-1/). The board also lists the five places that did so. Three of
  them had left the main list before its last edition, so the day of their refusal is unknown.
Four-day school week, adopted = 1 where a Missouri district reported one to the state in any year since 2010-11. A school board may choose it (RSMo
  171.029, in force since 2009, https://law.justia.com/codes/missouri/2013/title-xi/chapter-171/section-171.029). From 2026-27 on, districts in
  the largest counties and cities need the voters for it (RSMo 171.028). The state's own pages turn programs away. The Four-Day School Week
  Resource Center of Missouri State University publishes the state's record as a table. The date is 1 July before the first year reported.
  `ended` is the calendar year in which the last one ended. A gap between two years is only noted in `detail`.

Names are linked by county and by the list's own word for the kind of place, school districts by the state's code. Where a name fits two places of a
county, those with a row of their own are ruled out first. Michigan's list calls every township but one a township, so a name without a kind
is the city there if a city and a township share it. What is left stays without an id, and the places it may mean get no row of their own.
rules_lists_a_names.csv holds the names that were settled by hand.
"""
from __future__ import annotations

import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup

from ..geo import RAW, ROOT, load_govs, norm
from . import web

D = web.DIR / "rules_a"
OUT = ROOT / "data" / "extra" / "rules"
PRIVATE = ROOT / "data" / "interim" / "extra" / "rules"
BY_HAND = Path(__file__).with_name("rules_lists_a_names.csv")
NY_CHANGES = Path(__file__).with_name("rules_lists_a_ny_changes.csv")
COLUMNS = ["rule", "state", "name", "kind", "gov_id", "adopted", "date", "date_kind", "ended", "detail", "source_ref"]
PGCB = "https://pgcb.beta.pa.gov/files/legislation"
SHEET = "https://docs.google.com/spreadsheets/d/1zfoLZhi2vQzgQzxpFho7NEdvOeiWbWtdrF1A0CjeWN4/gviz/tq?tqx=out:csv&gid=1635909390&headers=0&tq=select%20"
FILES = {
    "nj/government_relations.html": "https://www.nj.gov/cannabis/government-relations/",
    "nj/headynj_list.html": "https://headynj.com/politics/crc-releases-list-of-pro-cannabis-new-jersey-towns/",
    "nj/permitted.html": "https://www.nj.gov/cannabis/businesses/permitted/index.shtml",
    "ny/2026-local-opt-out-data.xlsx": "https://cannabis.ny.gov/2026-local-opt-out-data",
    "ny/ocm-local-opt-out-data.xlsx": "https://cannabis.ny.gov/ocm-local-opt-out-data",
    "mi/datawrapper_4gAw1_v1.csv": "https://datawrapper.dwcdn.net/4gAw1/1/dataset.csv",
    "pa/cat4_opt-out_municipality.pdf": f"{PGCB}/cat4_opt-out_municipality.pdf",
    "pa/CAT4_reverse_opt-out.pdf": f"{PGCB}/CAT4_reverse_opt-out.pdf",
    "mo/missouri-dese-district-history.csv": "https://fourdayweek.us/assets/missouri-dese-district-history.csv",
    "mo/msu_archive_start_years.csv": SHEET + "A,D,E,AJ,AK",                      # without the columns that name people
}
# Opening days: the board's Diversity Report 2024-25 and its release of 17 June 2026. That report puts the first casino in the City of Greensburg, but the
# casino's page in the board's annual reports says Hempfield Township. Greensburg is only the postal address.
CASINOS = [("Westmoreland", "Hempfield Township", "Live! Casino Pittsburgh opened here on 16 November 2020"),
           ("York", "Springettsbury Township", "Hollywood Casino York opened here on 12 August 2021"),
           ("Berks", "Caernarvon Township", "Hollywood Casino Morgantown opened here on 22 December 2021"),
           ("Cumberland", "Shippensburg Township", "Parx Casino Shippensburg opened here on 26 January 2023"),
           ("Centre", "College Township", "Happy Valley Casino opened here in April 2026")]


def fetch() -> None:
    for name, url in FILES.items():
        try:
            web.get(url, D / name)
        except (web.Refused, ValueError) as e:
            print("not downloaded:", name, e)


# --- names -> governments ---------------------------------------------------------------------------------------------------
def key(name) -> str:
    return norm(name).replace(" ", "")


def places(state: str) -> pd.DataFrame:
    """Every city, borough, town, township and village of the state. `own` is the name without the word for its kind."""
    g = load_govs()
    g = g[g["state"].eq(state) & g["kind"].isin(["municipality", "township"])]
    return g.assign(word=g["descriptor"].str.lower(), own=[n.removeprefix(f"{d} OF ") for n, d in zip(g["name"], g["descriptor"])])


def spellings(state: str) -> tuple[dict, dict]:
    """(county, spelling) -> ids of the places that can be written so: with the word for their kind, and by the name alone."""
    said, alone = defaultdict(set), defaultdict(set)
    for r in places(state).itertuples():
        alone[key(r.county), key(r.own)].add(r.gov_id)
        for word in ["township", "charter township"] if "township" in r.word else [r.word]:
            for s in (f"{r.own} {word}", f"{word} of {r.own}", f"{word} {r.own}", f"{r.own}, {word} of"):
                said[key(r.county), key(s)].add(r.gov_id)
    return said, alone


def link(state: str, t: pd.DataFrame, alone_is_city: bool = False) -> pd.DataFrame:
    """Adds gov_id, why (it has none) and leaves_open (the places that an unclear name may mean). Stops at a name that fits nothing."""
    said, alone = spellings(state)
    city = set(places(state).query("word == 'city'")["gov_id"])
    hand = pd.read_csv(BY_HAND, dtype=str).fillna("").query("state == @state").set_index(["county", "name"])
    found, unknown = {}, []
    for clear in (True, False):                                                    # names that say the kind come first and rule out places for the others
        for i, county, name in zip(t.index, t["county"], t["name"]):
            if i in found:
                continue
            if (county, name) in hand.index:
                found[i] = tuple(hand.loc[(county, name), ["gov_id", "why", "leaves_open"]])
                continue
            where = [key(c) for c in re.split(r"[/&]", county)]
            k = key(name.replace("Villiage", "Village"))
            ids = {x for c in where for x in (said if clear else alone).get((c, k), ())}
            if clear and len(ids) != 1:
                continue
            fits = ids if clear else ids - {f[0] for f in found.values()}
            if alone_is_city and len(fits) > 1 and len(fits & city) == 1:
                fits &= city
            if len(fits) == 1:
                found[i] = (min(fits), "", "")
            elif ids:
                found[i] = ("", "could be " + " or ".join(sorted(places(state).set_index("gov_id").loc[sorted(fits), "name"].str.lower())) if fits
                            else "every place of this name has a row of its own", ";".join(sorted(fits)))
            else:
                unknown.append(f"{name} ({county})")
    if unknown:
        raise SystemExit(f"{state}: no place fits these names. Settle them in {BY_HAND.name}: " + "; ".join(unknown))
    t = t.assign(**{c: [found[i][j] for i in t.index] for j, c in enumerate(["gov_id", "why", "leaves_open"])})
    twice = t[t["gov_id"].ne("") & t["gov_id"].duplicated(keep=False)]
    if len(twice):
        raise SystemExit(f"{state}: two names for one place: {twice['name'].tolist()}")
    return t


def whole_state(rule: str, state: str, t: pd.DataFrame, notes: dict[str, str], **rest) -> pd.DataFrame:
    """The places that the list names, and with the answer `rest` every other place of the state. `notes` (by gov_id) are added to `detail`."""
    g = places(state).set_index("gov_id")
    printed = t["name"].str.lower().str.extract(r"\b(township|borough|village|city|town)\b")[0]
    t = t.assign(kind=t["gov_id"].map(g["word"]).fillna(printed))
    t["detail"] = t["detail"].where(t["why"].eq("") | t["gov_id"].ne(""), t["detail"] + "; not linked: " + t["why"] + " (" + t["county"] + " County)")
    open_ = {x for ids in t["leaves_open"] for x in ids.split(";") if x}
    others = g[~g.index.isin(set(t["gov_id"]) | open_)]
    others = pd.DataFrame(dict(name=others["name"], kind=others["word"], gov_id=others.index)).assign(**rest)
    out = pd.concat([t, others], ignore_index=True).assign(rule=rule, state=state)
    out["detail"] = [d + (f"; {notes[i]}" if i in notes else "") for d, i in zip(out["detail"], out["gov_id"])]
    print(f"{rule} {state}: {len(g)} places in the census list; {len(t)} names on the state's list, {t['gov_id'].ne('').sum()} linked; "
          "without a row of their own: " + ("; ".join(g.loc[sorted(open_), "name"]) or "none"))
    return out.reindex(columns=COLUMNS)


# --- cannabis shops ---------------------------------------------------------------------------------------------------------
def nj_table(file: str) -> pd.DataFrame:
    page = BeautifulSoup((D / file).read_text(encoding="utf8", errors="replace"), "lxml")
    rows = [[" ".join(c.get_text(" ").split()) for c in tr.find_all(["td", "th"])] for tr in page.find_all("tr")]
    t = pd.DataFrame([r for r in rows if len(r) == 8 and r[0] != "County"], columns=["county", "name", *"123456"])
    return link("NJ", t.assign(source_ref=[f"{Path(file).name}, row {i + 1}" for i in t.index]))


def nj_shops() -> set[str]:
    """The towns that the state's list of licences gives as the place of a personal-use shop, if only one town has that name. For some it is only the
    postal town."""
    ids = defaultdict(set)
    for r in places("NJ").itertuples():
        ids[key(r.own)].add(r.gov_id), ids[key(f"{r.own} {r.word}")].add(r.gov_id)
    table = BeautifulSoup((D / "nj/permitted.html").read_text(encoding="utf8", errors="replace"), "lxml").find_all("table")[1]
    rows = [[c.get_text(" ") for c in tr.find_all("td")] for tr in table.find_all("tr")]
    found = [ids[key(town)] for r in rows if len(r) > 2 and "Retail" in r[1] for town in r[2].split(",")]
    return {i for f in found if len(f) == 1 for i in f}


def new_jersey() -> pd.DataFrame:
    t, first = nj_table("nj/government_relations.html"), nj_table("nj/headynj_list.html")
    shops = t["5"].eq("Yes")
    since_first = shops & ~t["gov_id"].isin(first.loc[first["5"].eq("Yes"), "gov_id"])
    classes = t[list("12346")].apply(lambda r: ", ".join(r.index[r.eq("Yes")]), axis=1)
    t["adopted"] = shops.astype(int)
    t["date"] = pd.Series("2021-08-21", t.index).mask(since_first, "")
    t["date_kind"] = pd.Series("common deadline", t.index).mask(since_first, "own date")
    t["detail"] = (shops.map({True: "shops (class 5) allowed", False: "shops (class 5) refused"})
                   + classes.map(lambda c: f"; other classes allowed: {c}" if c else "")
                   + since_first.map({True: "; not so in the state's first list of 14 May 2024 (changed since, or missed there), day unknown", False: ""}))
    notes = {i: "the state's list of licences has a shop with this town as its place" for i in nj_shops() - set(t.loc[shops, "gov_id"])}
    notes |= {i: "the state's first list of 14 May 2024 still had it as open to all classes" for i in set(first["gov_id"]) - set(t["gov_id"])}
    return whole_state("cannabis_shops", "NJ", t, notes,
                       adopted=0, date="2021-08-21", date_kind="common deadline", detail="not on the state's list: no cannabis business allowed",
                       source_ref="government_relations.html, not listed")


def ny_table(file: str) -> pd.DataFrame:
    t = pd.read_excel(D / file, dtype=str)
    t = t.set_axis(["county", "name", "refused", "type"], axis=1).assign(source_ref=[f"{Path(file).name}, row {i + 2}" for i in t.index])
    return t.dropna(subset=["name"]).apply(lambda c: c.str.strip())


def new_york() -> pd.DataFrame:
    old, new = ny_table("ny/ocm-local-opt-out-data.xlsx"), ny_table("ny/2026-local-opt-out-data.xlsx")
    t = new.merge(old, on=["county", "name"], how="outer", suffixes=("", "_before"), indicator="where").sort_values(["county", "name"], ignore_index=True)
    if t["where"].eq("left_only").any():
        raise SystemExit("New York: the later list has a place that the earlier one has not")
    was, now = (t[c].fillna("").str.contains("Retail Dispensary") for c in ("refused_before", "refused"))
    changed = was & ~now
    t["adopted"] = (~now).astype(int)
    t["date"] = changed.map({True: "2026-09-17", False: "2021-12-31"})
    t["date_kind"] = changed.map({True: "own date", False: "common deadline"})
    t["detail"] = now.map({True: "shops and on-site consumption refused", False: "shops allowed"}) + (
        (~now & t["refused"].notna()).map({True: ", on-site consumption refused", False: ""})
        + changed.map({True: "; had refused shops in the list of 18 August 2026, no longer in that of 17 September 2026", False: ""}))
    t["source_ref"] = t["source_ref"].fillna(t["source_ref_before"])
    t = whole_state("cannabis_shops", "NY", link("NY", t), {}, adopted=1, date="2021-12-31", date_kind="common deadline",
                    detail="not on the state's list: shops and on-site consumption allowed", source_ref="2026-local-opt-out-data.xlsx, not listed")
    later = pd.read_csv(NY_CHANGES, dtype=str).fillna("").set_index("gov_id")
    known = t["gov_id"].isin(later.index)
    if known.sum() != len(later) or t.loc[known, "adopted"].ne(1).any():
        raise SystemExit(f"New York: the state's list has a place of {NY_CHANGES.name} as closed to shops")
    ids = t.loc[known, "gov_id"]
    t.loc[known, "date"], t.loc[known, "date_kind"] = ids.map(later["date"]), "own date"
    t.loc[known, "detail"] += "; " + ids.map(later["what"])
    return t


def michigan() -> pd.DataFrame:
    t = pd.read_csv(D / "mi/datawrapper_4gAw1_v1.csv", sep="\t", dtype=str, skip_blank_lines=False, names=["name", "county"], header=0)
    t = t.assign(source_ref=[f"datawrapper_4gAw1_v1.csv, line {i + 2}" for i in t.index]).dropna(subset=["name"]).apply(lambda c: c.str.strip())
    t["county"] = t["county"].str.replace(r"^Clinto\+.*", "Clinton", regex=True)                       # a spreadsheet slip in the first row
    t = link("MI", t, alone_is_city=True).assign(adopted=0, date="2019-11-01", date_kind="common deadline", detail="opted out: no cannabis business allowed")
    return whole_state("cannabis_shops", "MI", t, {}, adopted=1, date="2019-11-01", date_kind="common deadline",
                       detail="not on the list of places that opted out", source_ref="datawrapper_4gAw1_v1.csv, not listed")


# --- small casinos ----------------------------------------------------------------------------------------------------------
def pa_table(file: str) -> pd.DataFrame:
    text = subprocess.run(["pdftotext", "-layout", str(D / file), "-"], capture_output=True, text=True, check=True).stdout
    rows = [(*m.groups(), f"{Path(file).name}, page {p}") for p, page in enumerate(text.split("\f"), 1)
            for m in re.finditer(r"^ *(\S.*?) {2,}(\S.*?) {2,}(\d\d/\d\d/\d\d) *$", page, re.M)]
    t = pd.DataFrame(rows, columns=["name", "county", "date", "source_ref"])
    return link("PA", t.assign(date=pd.to_datetime(t["date"], format="%m/%d/%y")))


def pennsylvania() -> pd.DataFrame:
    t, back = pa_table("pa/cat4_opt-out_municipality.pdf"), pa_table("pa/CAT4_reverse_opt-out.pdf")
    t = t.assign(date=t["date"].dt.strftime("%Y-%m-%d"), date_kind="own date", detail="refused a small (category 4) casino")
    early = back[~back["gov_id"].isin(t["gov_id"])]
    early = early.assign(date="2017-12-31", date_kind="common deadline", detail="refused a small (category 4) casino, day not published")
    t = pd.concat([t, early], ignore_index=True)
    day = t["gov_id"].map(back.set_index("gov_id")["date"])
    t["ended"] = day.dt.year.astype("Int64")
    t["detail"] += day.dt.strftime("; taken back on %Y-%m-%d").fillna("")
    built = link("PA", pd.DataFrame(CASINOS, columns=["county", "name", "what"]))
    return whole_state("casino_refused", "PA", t.assign(adopted=1), dict(zip(built["gov_id"], built["what"])),
                       adopted=0, date="2017-12-31", date_kind="common deadline", detail="did not refuse",
                       source_ref="cat4_opt-out_municipality.pdf, not listed")


# --- four-day school week ---------------------------------------------------------------------------------------------------
def districts() -> pd.DataFrame:
    """Missouri's school districts of 2010-11 and later in the federal directory, which holds the state's codes: number of the county (1 to 115), number of the
    district. District numbers from 900 on are charter schools."""
    import duckdb
    d = duckdb.sql(f"""select 'S' || lpad(leaid, 7, '0') gov_id, right(state_leaid, 6) code, max_by(lea_name, year::int) name_fed, max(year::int) last_open
        from read_csv('{RAW / "edu/lea_directory.csv"}', all_varchar=true) where fips = '29' and agency_type = '1' and year::int >= 2010 group by 1, 2""").df()
    return d[(d["code"].str[:3].astype(int) <= 115) & (d["code"].str[3:].astype(int) < 900)]


def missouri() -> pd.DataFrame:
    t = pd.read_csv(D / "mo/missouri-dese-district-history.csv", dtype=str)
    years = [int(c[:4]) for c in t.columns[2:]]
    on = [[y for y, v in zip(years, row) if v == "Yes"] for row in t.iloc[:, 2:].to_numpy()]
    t = pd.DataFrame(dict(code=t["District code"].str.replace("-", ""), name=t["District name"].str.strip(), on=on))
    d = districts().merge(t, on="code", how="outer", indicator="where")
    if d["where"].eq("right_only").any():
        raise SystemExit(f"Missouri: codes without a district: {d.loc[d['where'].eq('right_only'), 'code'].tolist()}")
    own = pd.read_csv(D / "mo/msu_archive_start_years.csv", dtype=str, header=None).set_index(1)[2].str.extract(r"^(\d{4})")[0].dropna()
    own.index = own.index.str.strip().str.replace("-", "")
    rows = pd.DataFrame([school_row(r, years, own.get(r.code)) for r in d.itertuples()])
    return rows.assign(rule="four_day_week", state="MO", kind="school district").reindex(columns=COLUMNS)


def school_year(y: int) -> str:
    return f"{y}-{(y + 1) % 100:02d}"


def school_row(r, years: list[int], university: str | None) -> dict:
    ref = f"missouri-dese-district-history.csv, code {r.code[:3]}-{r.code[3:]}"
    closed = f"; in the federal directory up to {school_year(r.last_open)}" if r.last_open < 2024 else ""
    if not isinstance(r.on, list):
        return dict(name=r.name_fed, gov_id=r.gov_id, adopted=0, date="", date_kind="school year", ended=None,
                    detail="no four-day week reported" + closed, source_ref=ref + ", not listed")
    first, last = r.on[0], r.on[-1]
    gap = [school_year(y) for y in range(first, last) if y not in r.on]
    detail = f"four days a week, first reported for {school_year(first)}" + (f", last for {school_year(last)}" if last < years[-1] else "")
    detail += (f"; not reported for {', '.join(gap)}" if gap else "") + closed
    if university and int(university) != first:
        detail += f"; Missouri State University has {school_year(int(university))} as its first year"
    return dict(name=r.name, gov_id=r.gov_id, adopted=1, date=f"{first}-07-01", date_kind="school year", ended=last + 1 if last < years[-1] else None,
                detail=detail, source_ref=ref)


def build() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    PRIVATE.mkdir(parents=True, exist_ok=True)
    lists = {"cannabis_shops": [new_jersey(), new_york(), michigan()], "casino_refused": [pennsylvania()], "four_day_week": [missouri()]}
    for rule, parts in lists.items():
        t = pd.concat([p.astype(object) for p in parts], ignore_index=True)
        t["ended"] = t["ended"].astype("Int64")
        ours = t["rule"].eq("cannabis_shops") & t["state"].eq("MI")          # a TV station's table: its terms could not be read
        t[~ours].to_csv(OUT / f"{rule}.csv.gz", index=False)
        if ours.any():
            t[ours].to_csv(PRIVATE / f"{rule}.csv.gz", index=False)
        for state, s in t.groupby("state", sort=False):
            yes = s["adopted"].eq(1)
            print(f"{rule} {state}: {len(s)} rows, {yes.sum()} yes, {(~yes).sum()} no, {s['gov_id'].fillna('').ne('').mean():.1%} linked, "
                  f"{(yes & s['date'].fillna('').eq('')).sum()} yes without a date, {s['ended'].notna().sum()} given up")


if __name__ == "__main__":
    {"fetch": fetch, "build": build}[sys.argv[1]]()
