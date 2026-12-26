"""Places that chose a rule, part two: smoke-free bars, parking, room for more homes, and public internet networks.

    python -m closecalls.extra.rules_lists_b fetch    downloads, through web.get
    python -m closecalls.extra.rules_lists_b build    writes smoke_free, smoke_free_states, parking and zoning_reform to data/extra/rules/ and
                                                      public_broadband to data/interim/extra/rules/

These lists name places that did something. They do not name those that did not. A row with adopted = 0 is a place that is on the list for less, or for
something else. Written without sight of any outcome. docs/data/extra_rules_b.md says what was checked and what is missing.

smoke_free. The American Nonsmokers' Rights Foundation prints the local laws in force twice: by year with the day on which offices, restaurants and
  bars became smoke-free, and by state with a "Yes" for each. The second list says what is covered, the first when. adopted = 1 where restaurants
  and bars are smoke-free without exceptions, or restaurants where the law knows no bars. The date is the day on which both were covered. The states'
  own laws stand in the first list too. Laws that were repealed for good are not listed.
parking. The Parking Reform Network's file has one record per reform. Kept are the records on parking that builders must provide, removed (`reform` =
  removed) or cut (cut). `full` = 1 where no parking is required any more in the whole place and for all uses, by the record itself or by the mark
  that the network gives such places. Nine records in ten have no date. Places with only a ceiling on parking have adopted = 0.
zoning_reform. The Othering and Belonging Institute's tracker has one row per reform. adopted = 1 where a rule that allows more homes was approved.
  `answer` says why another one has not: a plan is not yet a rule, another reform is about parking alone or the form of buildings, and the rest were
  refused or not decided. Only the last two are a no.
public_broadband. The Institute for Local Self-Reliance's map names communities with a public network, not owners. A network of one place is taken
  to be its own if the map calls it municipal. Who owns a network that serves several places was settled one by one. The year is that in which the
  network connected its first resident. The institute's page of terms turned the program away and no license was seen, so the list stays private.
  The map leaves out networks that were sold. The places we know of are added with adopted = 0: they are no examples of a place without a network.
below_market_homes. The host of the Grounded Solutions Network's map answers "forbidden" when asked for its robots file, which web.get reads as a no.
  The list was not collected and there is no reader for it here.

Names are linked by the list's own word for the kind of place, its county, its point on the map and its residents, in this order. What stays unclear has
no gov_id, and `linked_by` says why. Five small files beside this module hold what was settled by hand, with the reason: _names, _parking, _zoning,
_networks and _sold.
"""
from __future__ import annotations

import csv
import io
import json
import re
import subprocess
import sys
import unicodedata
import zipfile
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from urllib.parse import urljoin

import numpy as np
import pandas as pd

from ..geo import RAW, ROOT, load_govs, place_keys
from ..outcomes.baseline import STATE_NAME
from . import web

D = web.DIR / "rules_b"
OUT = ROOT / "data" / "extra" / "rules"
PRIVATE = ROOT / "data" / "interim" / "extra" / "rules"
HERE = __file__.removesuffix(".py")
COLUMNS = ["rule", "state", "name", "kind", "gov_id", "adopted", "date", "date_kind", "ended", "detail", "source_ref", "linked_by"]
STATE = {name: short for short, name in STATE_NAME.items()}
TRACKER = "https://belonging.berkeley.edu/zoning-reform-tracker"
FILES = {
    "smoke_free/EffectivePopulationList.pdf": "https://no-smoke.org/wp-content/uploads/pdf/EffectivePopulationList.pdf",
    "smoke_free/100ordlisttabs.pdf": "https://no-smoke.org/wp-content/uploads/pdf/100ordlisttabs.pdf",
    "parking/mandates-map-data.zip": "https://parkingreform.org/mandates-map/data/mandates-map-data.zip",
    "zoning_reform/tracker_page.html": TRACKER,
    "public_broadband/getNetworks.json": "https://apps.communitynets.org/api/getNetworks",
    "below_market_homes/programs.json": "https://services7.arcgis.com/b0ChUcNctftqFc2H/arcgis/rest/services/IH_11172020v2/FeatureServer/0?f=json",
}


def fetch() -> None:
    for name, url in FILES.items():
        try:
            web.get(url, D / name)
        except (web.Refused, ValueError) as e:
            print("not downloaded:", name, e)
    page = (D / "zoning_reform/tracker_page.html").read_text(encoding="utf8", errors="replace")
    web.get(urljoin(TRACKER, re.search(r'href="([^"]*tracker[^"]*\.csv)"', page)[1]), D / "zoning_reform/tracker.csv")


# --- names -> governments ---------------------------------------------------------------------------------------------------
KINDS = r"Charter Township|Township|Borough|Village|Town|City"
MARKED = "IL IN KS MI MN MO ND NE NJ OH PA SD WI".split()        # here the lists say "Township" or "Town of" when they mean one: a bare name is the city


@lru_cache(maxsize=1)
def governments() -> pd.DataFrame:
    """Every place and county, with its middle on the map and the radius (km) of a circle as large as its land."""
    g = load_govs()
    g = g[g["kind"].ne("school_district")].drop_duplicates("gov_id").set_index("gov_id")
    spots = []
    for part in ("place", "cousubs", "counties"):
        t = pd.read_csv(RAW / "gazetteer" / f"2026_Gaz_{part}_national.zip", sep="|", dtype=str)
        t.columns = t.columns.str.strip()
        t.index = "C" + t["GEOID"] if part == "counties" else "M" + t["GEOID"].str[:2] + t["GEOID"].str[-5:]
        spots.append(t[["INTPTLAT", "INTPTLONG", "ALAND_SQMI"]].astype(float).set_axis(["lat", "lon", "area"], axis=1))
    spots = pd.concat(spots)
    g = g[["state", "kind", "descriptor", "name", "county", "population"]].join(spots[~spots.index.duplicated()])
    return g.assign(radius=1.609 * np.sqrt(g["area"] / np.pi))


@lru_cache(maxsize=1)
def names() -> dict:
    """(state, is it a county?, spelling) -> [(rank of the spelling, gov_id)]"""
    out = defaultdict(list)
    for r in governments().itertuples():
        for rank, key in enumerate(place_keys(r.name)):
            out[r.state, r.kind == "county", key.replace(" ", "")].append((rank, r.Index))
    return out


def same_name(state: str, county: bool, name: str) -> tuple[list[str], str]:
    """The governments of the state with this name, and the word for the kind of place if the list prints one: "Milford (Borough)", "Bath Township"."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    for n, key in enumerate(place_keys(plain)):
        hits = names().get((state, county, key.replace(" ", "")), [])
        if hits:
            word = re.search(rf"\(({KINDS})\)", name) or re.match(rf"({KINDS}) of ", name) or (n and re.search(rf" ({KINDS})$", name))
            return sorted({i for rank, i in hits if rank == min(hits)[0]}), word[1].upper() if word else ""
    return [], ""


def km(lat, lon, lat2, lon2):
    a, b, c, d = map(np.radians, (lat, lon, lat2, lon2))
    return 12742 * np.arcsin(np.sqrt(np.sin((c - a) / 2) ** 2 + np.cos(a) * np.cos(c) * np.sin((d - b) / 2) ** 2))


def choose(state: str, name: str, county: bool, people: float, lat: float, lon: float) -> tuple[str, str]:
    """The one government that is meant and how we know, or "" and why it stays open."""
    inside = re.search(r"\(([\w .]+) County\)$", name)                                          # "Franklin Township (Somerset County)"
    ids, word = same_name(state, county, name[:inside.start()].strip() if inside else name)
    c = governments().loc[ids]
    if inside:
        c = c[c["county"].eq(inside[1].upper())]
    if word:
        c = c[c["descriptor"].str.contains("TOWNSHIP" if "TOWNSHIP" in word else word)]
    if len(c) < 2:
        return (c.index[0], word.lower() or "only one of that name") if len(c) else ("", "no government of that name")
    off = np.log(c["population"].clip(lower=1) / people).abs().fillna(9)                        # 9: nothing to compare
    city = c["kind"].eq("municipality")
    if not word and state in MARKED and city.any():
        if off[city].min() > 0.5 and off.min() < 0.15:
            return "", "residents fit a township"
        c, off = c[city], off[city]
        if len(c) == 1:
            return c.index[0], "the city, not the township"
    if np.isfinite(lat):
        near = km(lat, lon, c["lat"], c["lon"]) <= 3 + 2 * c["radius"]
        if not near.any():
            return "", "none of that name near its point"
        off = off[near]
        if len(off) == 1 and (off.iloc[0] < 0.5 or np.isnan(people)):
            return off.index[0], "map"
    off = off.sort_values()
    if len(off) > 1 and off.iloc[0] < 0.5 and off.iloc[1] - off.iloc[0] > max(0.2, off.iloc[0]):
        return off.index[0], "residents"
    return "", f"{len(c)} of that name"


def link(rule: str, t: pd.DataFrame, county: pd.Series) -> pd.DataFrame:
    """Adds gov_id, linked_by and kind. `t` has state and name and may have people, lat and lon; `county` says whether the list means a county."""
    hand = pd.read_csv(HERE + "_names.csv", dtype=str).fillna("")
    hand = hand[hand["lists"].str.split("|").map(lambda lists: rule in lists)].set_index(["state", "name"])["gov_id"]
    gone = hand.index.difference(pd.MultiIndex.from_frame(t[["state", "name"]]))
    if len(gone):
        raise SystemExit(f"{rule}: settled by hand but no longer on the list: {list(gone)}")
    t = t.reindex(columns=[*t.columns, *(c for c in ("people", "lat", "lon") if c not in t)])
    found = {}
    for state, name, is_county, people, lat, lon in zip(t["state"], t["name"], county, t["people"], t["lat"], t["lon"]):
        if (state, name) in hand.index:
            found[state, name] = hand[state, name], "by hand" if hand[state, name] else "unclear which is meant"
        elif (state, name) not in found:
            found[state, name] = choose(state, name, is_county, people, lat, lon)
    ids, how = zip(*(found[k] for k in zip(t["state"], t["name"])))
    t = t.assign(gov_id=ids, linked_by=how)
    kind = t["gov_id"].map(governments()["descriptor"].str.lower())
    return t.assign(kind=kind.fillna(county.map({True: "county", False: "place"})))


# --- smoke-free laws --------------------------------------------------------------------------------------------------------
HEADING = r"Municipality|100%|Smokefree|Freestanding|Workplaces|^Bars$|^Page \d+ of|San Pablo Avenue|ANRF is a 501|^\d{4}:$"
BY_YEAR = dict(name=207, state=240, offices=350, restaurants=440, bars=535, people=620)          # where the columns end on the page, in points
BY_STATE = dict(name=279, state=305, offices=360, restaurants=445, bars=520)


def printed_lines(file: str) -> list[tuple[int, list[tuple[float, str]]]]:
    """The lines of a PDF: page, and the words from left to right with their right edge."""
    text = subprocess.run(["pdftotext", "-tsv", str(D / "smoke_free" / file), "-"], capture_output=True, text=True, check=True).stdout
    w = pd.read_csv(io.StringIO(text), sep="\t", quoting=csv.QUOTE_NONE, keep_default_na=False)
    w = w[w["level"].eq(5)].sort_values(["page_num", "top", "left"])
    line = (w["page_num"].diff().ne(0) | w["top"].diff().ge(3.5)).cumsum()
    w = w.assign(right=w["left"] + w["width"]).sort_values("left")
    return [(g["page_num"].iloc[0], list(zip(g["right"], g["text"].astype(str)))) for _, g in w.groupby(line)]


def laws(file: str, ends: dict[str, int], last: str) -> pd.DataFrame:
    """The rows of one of the two lists, up to the line that says `last`. A line without a state goes on with the name above."""
    rows: list[dict] = []
    for page, words in printed_lines(file):
        text = " ".join(w for _, w in words)
        if last in text:
            break
        if re.search(HEADING, text):
            continue
        row = {c: [] for c in ends}
        for right, w in words:
            row[next((c for c, end in ends.items() if right <= end), "name")].append(w)
        row = {c: " ".join(ws) for c, ws in row.items()}
        if row["state"] in STATE_NAME:
            rows.append({"page": page, **row})
        elif rows:
            rows[-1]["name"] += " " + row["name"]
    t = pd.DataFrame(rows)
    mark = {f"marked {m}": t["name"].str.contains(m, regex=False) for m in "+~"}
    return t.assign(name=t["name"].str.replace(r"[+~\s]+", " ", regex=True).str.strip(), **mark)


def iso(day: str) -> str:
    """"9/1/2005" as 2005-09-01. The list's N/A (no bars by law) and N/D (day not known) have none."""
    if day in ("", "N/A", "N/D"):
        return ""
    month, d, year = day.split("/")
    return pd.Timestamp(int(year), int(month), int(d)).strftime("%Y-%m-%d")


def smoke_free() -> tuple[pd.DataFrame, pd.DataFrame]:
    """The local laws, and the day on which each state's own law made restaurants and bars smoke-free."""
    when = laws("EffectivePopulationList.pdf", BY_YEAR, "Protected by:")
    says = laws("100ordlisttabs.pdf", BY_STATE, "Total:")
    says[["number", "name"]] = says["name"].str.extract(r"^(\d+)\. (.*)")
    for c in ("offices", "restaurants", "bars"):
        when[f"{c}_date"] = when[c].map(iso)
    is_state = when["name"].eq(when["state"].map(STATE_NAME))
    states = pd.DataFrame(dict(state=sorted(STATE_NAME))).merge(when[is_state | when["state"].eq("DC")], how="left").fillna("")
    t = says.merge(when[~is_state], on=["state", "name"], how="outer", suffixes=("", "_when"), indicator="where", validate="1:1")
    if t["where"].eq("right_only").any():
        raise SystemExit(f"smoke_free: laws with a day that the list by state does not have: {t.loc[t['where'].eq('right_only'), 'name'].tolist()}")
    t = t.sort_values("number", key=lambda n: n.astype(int), ignore_index=True)
    dates = t[["restaurants_date", "bars_date"]].fillna("")
    no_bars = t["bars"].str.startswith("N/A")
    adopted = t["restaurants"].eq("Yes") & (t["bars"].eq("Yes") | no_bars)
    known = dates["restaurants_date"].ne("") & (dates["bars_date"].ne("") | no_bars)
    t["adopted"] = adopted.astype(int)
    t["date"] = dates.max(axis=1).where(adopted & known, "")
    t["date_kind"] = t["date"].ne("").map({True: "own date", False: "none"})
    t["whole_county"], t["earlier_law"] = t["marked +"].astype(int), t["marked ~_when"].eq(True).astype(int)
    covered = t[["restaurants", "bars", "offices"]].eq("Yes").apply(lambda r: ", ".join(r.index[r]), axis=1)
    t["detail"] = (("smoke-free: " + covered).where(adopted, "smoke-free only: " + covered)
                   + no_bars.map({True: "; no bars allowed here", False: ""})
                   + (adopted & ~known).map({True: "; day not known", False: ""})
                   + t["whole_county"].map({1: "; covers the cities of the county too", 0: ""})
                   + t["earlier_law"].map({1: "; an earlier law was taken back, weakened or put off", 0: ""}))
    page = t["page_when"].map(lambda p: f"EffectivePopulationList p. {p:.0f}; ", na_action="ignore").fillna("")
    t["source_ref"] = page + "100ordlisttabs no. " + t["number"]
    printed, t["name"] = t["name"], t["name"].str.replace(r" \(.*", "", regex=True)              # "Tompkins County (unincorporated ...)"
    t["people"] = pd.to_numeric(t["people"].str.replace(",", ""))
    county = t["name"].str.contains(r" (?:County|Parish)$") & ~t["name"].str.contains("/")        # a "/" stands in names of merged cities and counties
    t = link("smoke_free", t, county).assign(name=printed).rename(columns={"offices_date": "workplaces_date"})
    return t, states[["state", "restaurants_date", "bars_date"]]


# --- parking ----------------------------------------------------------------------------------------------------------------
WHERE = {"citywide": "the whole place", "city center / business district": "the center", "main street / special": "a main street or special area",
         "transit-oriented": "near public transport", "regional": "the region"}
USES = {"all uses": "all uses", "commercial": "shops and offices", "industrial": "industry", "medical": "medical", "other": "other uses",
        "residential, all uses": "all homes", "residential, low-density": "small houses", "residential, multi-family": "apartment houses"}


def printed_day(raw: str) -> tuple[str, str, str]:
    """date, date_kind and a remark for a date that may lack its day or month"""
    year, month, day = (raw.split("-") + ["", ""])[:3]
    if not month:
        return (f"{year}-07-01", "year only", "") if year else ("", "none", "")
    return f"{year}-{month}-{day or 15}", "own date", "" if day else "; only the month is known"


def reform(place: dict, kind: str, r: dict, flagged: bool) -> dict:
    """One record of a parking rule that was removed or cut."""
    raw = (r.get("date") or {}).get("raw") or ""
    date, date_kind, remark = printed_day(raw)
    everywhere = "citywide" in r["scope"] and "all uses" in r["land"]
    plain = r["scope"] == ["citywide"] and r["land"] == ["all uses"] and r["requirements"] == ["by right"]
    full = kind == "rm_min" and (plain or flagged and everywhere)
    what = "no parking required" if kind == "rm_min" else "less parking required"
    detail = f"{what}: {', '.join(WHERE[s] for s in r['scope'])}; {', '.join(USES[u] for u in r['land'])}"
    if r["requirements"] != ["by right"]:
        detail += "; on conditions"
    if full and not raw and not flagged:
        detail += "; the list does not say that it ever was"
    if re.search(r"^Parking requirements (may be|are) reduced through the provision of EV chargers\.", r["summary"]):
        detail += "; only for chargers of electric cars"
    return dict(place, list=kind, status=r["status"], printed=raw, adopted=1, date=date, date_kind=date_kind, ended="", detail=detail + remark,
                reform="removed" if kind == "rm_min" else "cut", full=int(full), publisher_full=int(flagged))


def parking() -> pd.DataFrame:
    with zipfile.ZipFile(D / "parking/mandates-map-data.zip") as z:
        data = json.loads(z.read("complete-data.json"))
        marks = pd.read_csv(z.open("overview_adopted.csv")).set_index("prn_url")["all_minimums_removed"]
    rows, left_out = [], defaultdict(int)
    for entry in data.values():
        p = entry["place"]
        if p["country"] != "United States":
            continue
        state = STATE.get(p["state"] or p["name"])
        if not state:
            left_out["records of territories"] += 1
            continue
        place = dict(state=state, name=p["name"], type=p["type"], people=p["pop"], lat=p["coord"][1], lon=p["coord"][0], source_ref=p["url"])
        records = [(kind, r) for kind in ("rm_min", "reduce_min") for r in entry.get(kind, [])]
        kept = [reform(place, kind, r, bool(marks.get(p["url"], False))) for kind, r in records if r["status"] != "proposed"]
        left_out["proposals"] += len(records) - len(kept)
        if not kept and any(r["status"] == "adopted" for r in entry.get("add_max", [])):
            kept = [dict(place, adopted=0, date="", date_kind="none", ended="", detail="only a ceiling on parking", reform="", full=0, publisher_full=0)]
        rows += kept
    print("parking, left out:", dict(left_out))
    t = corrected(pd.DataFrame(rows))
    state_law = t["type"].eq("state")
    t = link("parking", t, t["type"].eq("county") | t["name"].str.endswith(" County"))
    t.loc[state_law, ["gov_id", "kind", "linked_by"]] = "", "state", "a law of the state"
    return t


def corrected(t: pd.DataFrame) -> pd.DataFrame:
    """Records that say something else in their text than in their fields, read by hand. Every record of a rule given up must be among them."""
    hand = pd.read_csv(HERE + "_parking.csv", dtype=str).fillna("")
    for h in hand.itertuples():
        hit = t["state"].eq(h.state) & t["name"].eq(h.name) & t["list"].eq(h.list) & t["status"].eq(h.status) & t["printed"].eq(h.printed)
        if hit.sum() != 1:
            raise SystemExit(f"parking: {hit.sum()} records fit the correction for {h.name}, {h.state}")
        t.loc[hit, ["adopted", "date", "date_kind", "full", "ended"]] = int(h.adopted), h.date, h.date_kind, int(h.full), h.ended
        t.loc[hit, "detail"] += f"; {h.why}" if h.why else ""
        t.loc[hit, "status"] = "read"
    if t["status"].eq("repealed").any():
        raise SystemExit(f"parking: given up, but not read by hand: {t.loc[t['status'].eq('repealed'), 'name'].tolist()}")
    return t


# --- room for more homes ----------------------------------------------------------------------------------------------------
TYPES = {"ADU Reform": "a second, smaller home on a lot", "Plex Reform": "several homes where only single houses were allowed",
         "TOD Reform": "more homes near public transport"}


def zoning_reform() -> pd.DataFrame:
    t = pd.read_csv(D / "zoning_reform/tracker.csv", dtype=str, encoding="utf-8-sig").fillna("").reset_index(names="row")
    t["row"] = (t["row"] + 2).astype(str)                                                         # as a spreadsheet counts them
    hand = pd.read_csv(HERE + "_zoning.csv", dtype=str).fillna("").set_index("row")
    t["state"], t["name"], t["reform_type"] = t["State Short"], t["Municipality Name"], t["Reform Type"]
    t["printed_date"] = t["Time Status"].str.extract(r"(\d+/\d+/\d{4})$")[0].map(iso)
    done, plan, denied = t["Reform Phase"].eq("Approved"), t["Reform Mechanism"].eq("General Plan Update"), t["Reform Phase"].str.startswith("Denied")
    t["plan_only"] = (done & plan).astype(int)
    t["adopted"] = (done & ~plan).astype(int)
    t["date"] = t["printed_date"].where(t["adopted"].eq(1), "")
    t["effective"] = t["ended"] = ""
    t["detail"] = [", ".join(TYPES[x] for x in types.split(", ") if x in TYPES) for types in t["reform_type"]]
    unread = t["detail"].eq("") & t["adopted"].eq(1) & ~t["row"].isin(hand.index)
    if unread.any():
        raise SystemExit(f"zoning_reform: the tracker gives no kind of homes, read them by hand: {t.loc[unread, 'row'].tolist()}")
    t.loc[done & plan, "detail"] += "; a plan, not yet a rule"
    t.loc[denied, "detail"] += "; refused on " + t["printed_date"]
    t.loc[~done & ~denied, "detail"] += "; not decided by " + t["printed_date"]
    names_read = t.set_index("row")["name"].reindex(hand.index)
    if not names_read.eq(hand["name"]).all():
        raise SystemExit(f"zoning_reform: the rows have moved, read them again: {hand.index[names_read.ne(hand['name'])].tolist()}")
    for c in ("adopted", "date", "effective", "ended"):
        t[c] = t["row"].map(hand[c]).fillna(t[c].astype(str))
    t["adopted"] = t["adopted"].astype(int)
    t["answer"] = np.select([t["adopted"].eq(1), done & plan, done, denied], ["yes", "a plan", "another reform", "refused"], "not decided")
    note = t["row"].map(hand["detail"]).fillna("")
    t["detail"] = [(d + "; " + n).strip("; ") for d, n in zip(t["detail"], note)]
    t["date_kind"] = t["date"].ne("").map({True: "own date", False: "none"})
    t["source_ref"] = "zoning reform tracker, line " + t["row"]
    return link("zoning_reform", t, t["name"].str.endswith(" County"))


# --- public networks --------------------------------------------------------------------------------------------------------
CANADA = ("Alberta", "British Columbia", "Nova Scotia", "Ontario")
OTHER_KINDS = {"Public Utility District": "a public utility district", "Communications Union District": "a union of towns", "Non-Profit": "a non-profit",
               "Broadband Cooperative": "a cooperative"}


def owner(network: str, kind: str, place: str, hand: pd.DataFrame) -> tuple[str, str]:
    """Whose network is it, seen from this place: own, shared, joined later or other. And the words for it."""
    if kind != "Municipal":
        return "other", f"network of {OTHER_KINDS[kind]}"
    if network not in hand.index:
        return "own", "network of the place itself"
    for h in hand.loc[[network]].itertuples():
        if place in h.owners:
            what = {"own": "network of the place itself", "shared": "network that several places set up together",
                    "joined later": "joined a network of other places later"}
            return h.kind, f"{what[h.kind]} ({h.why})"
    first = hand.loc[[network]].iloc[0]
    if first["kind"] == "other":
        return "other", f"network of another body ({first['why']})"
    return "other", "served by the network of " + ("others" if first["kind"] == "shared" else first["owners"][0])


def public_broadband() -> pd.DataFrame:
    sheets = {s["sheetId"]: pd.DataFrame(s["rows"][1:]) for s in json.loads((D / "public_broadband/getNetworks.json").read_text())}
    t = sheets[0].rename(columns={"Location and State": "place", "Network Name": "network", "Network Type": "network_kind", "Business Model": "business_model",
                                  "Latitude": "lat", "Longitude": "lon", "Population": "people", "First Resident Connected Year": "first_year"})
    t["source_ref"] = [f"getNetworks.json, sheet 0, row {n + 2}" for n in t.index]                # as a spreadsheet counts them
    t = t[~t["place"].str.endswith(CANADA)]
    hand = pd.read_csv(HERE + "_networks.csv", dtype=str).fillna("").set_index("network")
    hand["owners"] = hand["owners"].str.split("|")
    of_towns = t[t["network_kind"].eq("Municipal")].groupby("network")["place"].size()
    unread, gone = of_towns.index[of_towns.gt(1)].difference(hand.index), hand.index.difference(of_towns.index)
    if len(unread) or len(gone):
        raise SystemExit(f"public_broadband: whose networks are these? {list(unread)}; settled by hand but no longer on the map: {list(gone)}")
    unnamed = [(n, p) for n, ps in hand["owners"].items() for p in ps if p and p not in set(t["place"])]
    t = pd.concat([t, *(t[t["network"].eq(n)].head(1).assign(place=p, people="", lat="", lon="", Citywide="") for n, p in unnamed)], ignore_index=True)
    t["owner"], t["detail"] = zip(*(owner(*r, hand) for r in zip(t["network"], t["network_kind"], t["place"])))
    t.loc[t.index[-len(unnamed):], "detail"] += "; the map names only the places it serves"
    t[["name", "state"]] = t["place"].str.extract(r"^(.*), (.*?)$")
    t["state"] = t["state"].map(STATE)
    t["adopted"] = t["owner"].ne("other").astype(int)
    year = t["first_year"].str.extract(r"(\d{4})$")[0]
    t["date"] = (year + "-07-01").where(t["adopted"].eq(1) & t["owner"].ne("joined later"), "").fillna("")
    t["date_kind"] = t["date"].ne("").map({True: "year only", False: "none"})
    t["whole_place"] = t["Citywide"].eq("yes").astype(int)
    t["serves_homes"] = t["business_model"].str.contains("Retail - Residential").astype(int)
    for c in ("people", "lat", "lon"):
        t[c] = pd.to_numeric(t[c].str.replace(",", ""))
    t = pd.concat([t, sold()], ignore_index=True)
    t = link("public_broadband", t, t["name"].str.contains(r"^(?!Port of ).* (?:County|Parish)$"))
    return pd.concat([t, tribes(sheets)], ignore_index=True)


def sold() -> pd.DataFrame:
    """Places that had a network of their own and are not on the map, most because they sold it."""
    t = pd.read_csv(HERE + "_sold.csv", dtype=str)
    t[["name", "state"]] = t["place"].str.extract(r"^(.*), (.*?)$")
    return t.assign(state=t["state"].map(STATE), adopted=0, date="", date_kind="none", detail="had a public network that is not on the map: " + t["why"],
                    network="", network_kind="", business_model="", first_year="", owner="other", whole_place=0, serves_homes=0, source_ref=t["source"])


def tribes(sheets: dict) -> pd.DataFrame:
    """Networks of tribes, only to show that they were seen. The list gives no state for them."""
    t = sheets[531088224].rename(columns={"Network Name": "name", "Business Model": "business_model", "Year Established": "first_year"})
    return t.assign(state="", kind="tribe", gov_id="", linked_by="a tribe", adopted=0, date="", date_kind="none", detail="network of a tribe",
                    network=t["name"], network_kind="Tribal", owner="other", whole_place=0, serves_homes=0,
                    source_ref=[f"getNetworks.json, sheet 531088224, row {n + 2}" for n in t.index])


# --- the lists --------------------------------------------------------------------------------------------------------------
def write(rule: str, t: pd.DataFrame, extra: list[str], folder: Path = OUT) -> None:
    t = t.assign(rule=rule, ended=pd.to_numeric(t["ended"]).astype("Int64") if "ended" in t else pd.NA)[COLUMNS + extra]
    dated, yes = t["date"].ne(""), t["adopted"].eq(1)
    if (dated & ~yes).any() or (dated == t["date_kind"].eq("none")).any() or not t.loc[dated, "date"].str.fullmatch(r"(19|20)\d\d-\d\d-\d\d").all():
        raise SystemExit(f"{rule}: a date where there should be none, or none where there should be one")
    folder.mkdir(parents=True, exist_ok=True)
    t.to_csv(folder / f"{rule}.csv.gz", index=False)
    linked = t["gov_id"].ne("")
    print(f"{rule}: {len(t)} rows, {yes.sum()} adopted, {(yes & dated).sum()} of them with a date, {(yes & dated & linked).sum()} with a date and linked; "
          f"{linked.sum()} rows linked to {t.loc[linked, 'gov_id'].nunique()} governments")
    print("  by year:", (t.loc[dated, "date"].str[:4].astype(int) // 5 * 5).value_counts().sort_index().to_dict())
    print("  links:", t["linked_by"].value_counts().to_dict())


def build() -> None:
    local, states = smoke_free()
    write("smoke_free", local, ["workplaces_date", "restaurants_date", "bars_date", "whole_county", "earlier_law"])
    states.to_csv(OUT / "smoke_free_states.csv", index=False)
    write("parking", parking(), ["reform", "full", "publisher_full"])
    write("zoning_reform", zoning_reform(), ["answer", "effective", "reform_type", "plan_only", "printed_date"])
    write("public_broadband", public_broadband(), ["owner", "network", "network_kind", "business_model", "first_year", "serves_homes", "whole_place"],
          PRIVATE)


if __name__ == "__main__":
    {"fetch": fetch, "build": build}[sys.argv[1]]()
