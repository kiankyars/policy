"""Arkansas votes on alcohol beside the state's lists of places in which alcohol may be sold.

    python -m closecalls.extra.ar_alcohol_status fetch     three lists and a map
    python -m closecalls.extra.ar_alcohol_status build     -> data/extra/alcohol_status/ar_sos.csv, one line for each vote

The lists. All four come from the state's Alcoholic Beverage Control Division (www.dfa.arkansas.gov) and were taken on 26 December 2026.
  counties   ABC_WetDryList.pdf, made on 18 November 2026: 46 wet and 29 dry counties
  map        gis.arkansas.gov, layer "Alcoholic Beverage Wet Dry Areas": 260 areas that together cover the state: counties, and inside them
             the townships, towns and wards that differ. It has no day of its own; the newest day on an area is 10 December 2024
  Sunday     ABC_SundaySalesList.pdf, "as of 11/17/2026": 26 cities in which alcohol to take away may be sold on Sundays
  drinks     ABC_LiquorByTheDrinkList.pdf, made on 18 November 2026: cities in which spirits may be served by the glass

What a vote changes (Arkansas Code, in the Secretary of State's "Election Laws of Arkansas", 2025 edition).
  wet or dry   After a majority for, sales are lawful in the voting area; after a majority against they are not, until another vote
               (3-8-208, 3-8-307). So the last vote sets the status, whatever it was before. Four years must pass between two such votes.
  Sunday       Sales to take away are forbidden on Sundays unless the voters of the city or county authorize them (3-3-210).
  drinks       Spirits by the glass need a vote (3-9-206) or an ordinance of the city or county.

The rule. It was written down, and all verdicts were made, before any winner was read.
 1. The ballot words say which kind of sale the vote was about. Where no list shows that kind, the vote cannot be judged.
 2. A vote on wet or dry is judged only if a list names the place itself. The type of the area on the map counts, as the division tells its
    readers; where the note on the county says otherwise, the vote cannot be judged. Votes of November 2026 cannot be judged on the map.
    One place was judged against the letter of this rule: Wheatley is "Dry" on the map, while the note on St.
    Francis County, a wet one, says "Exception City of Wheatley and City of Colt are Wet". This was taken for a slip of the pen, as an
    exception to wet cannot be wet. By the letter Wheatley could not be judged, and there would be one "no" less.
 3. A city that is not among those with Sunday sales, or with drinks, does not have them: the division says so on its page. Only for votes of
    3 November 2026 does a missing city prove nothing, since the list is two weeks younger and a result may not have reached it.
 4. If the study's list has a later vote on the same kind in the same place, the earlier one cannot be judged.
 5. fits is "yes" if the list says what the winner in the study's list would have brought about, else "no".

What was legal before comes from the law, from the division's maps of autumn 2010, September 2020 and October 2022, which the state
university's extension service printed in its fact sheets (www.uaex.uada.edu; typed from the pictures), and from the ballot words.

Known limits. Votes on other days than the statewide ones are in no list we have. A city can also get drinks by an ordinance without a vote.
The division learns of a result from the county clerk, the Secretary of State from the county's election board: two offices, one count.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys

import pandas as pd

from ..geo import ROOT
from . import web
from .tx_alcohol_status import COLUMNS, OUT

LISTS, VOTES = web.DIR / "alcohol_status", ROOT / "data" / "votes" / "ar_sos.csv.gz"
FILES = ("ABC_WetDryList.pdf", "ABC_SundaySalesList.pdf", "ABC_LiquorByTheDrinkList.pdf")
MAP = ("https://gis.arkansas.gov/arcgis/rest/services/FEATURESERVICES/Boundaries/FeatureServer/60/query?where=1%3D1&outFields=objectid,county,name,type,notes,updated,munidate"
       "&returnGeometry=false&orderByFields=objectid&resultOffset={}&resultRecordCount=200&f=json")
LAST_VOTE = "2026-11-03"
SALE = {"area": "the making and sale of all alcohol", "sunday": "alcohol to take away on Sundays", "drinks": "spirits by the glass, to drink there",
        "any": "alcohol (the ballot words do not say which kind)"}
OTHER_NAME = {"Cave": "Cave City"}                                   # the vote's name of a township: the map's
BEFORE = {**dict.fromkeys("Benton Madison Sharp Columbia Saline".split() + ["Little River", "Randolph"], "dry by the division's map of autumn 2010"),
          "Sevier": "dry by the division's map of September 2020", "Van Buren": "dry by the division's map of September 2020",
          "Hot Spring": "dry by the division's map of October 2022", "Pike": "dry by the division's map of October 2022", "Polk": "dry by the division's map of October 2022",
          "Fouke": "wet by the division's map of autumn 2010, which has no dry area in Miller County",
          "Precinct 24": "wet by the division's map of autumn 2010, which has no dry area in Marion County",
          "Gray": "dry: the ballot calls it a defunct township, and by law (3-8-601) that is one that had voted to be dry",
          "Cave": "dry in Cave City by the map's note on the county of 8 November 2012"}


def words(pdf: str) -> list[str]:
    return subprocess.run(["pdftotext", "-layout", str(LISTS / pdf), "-"], check=True, capture_output=True, text=True).stdout.splitlines()


def counties() -> dict:
    """{county: "Wet" or "Dry"} from the two columns of the county list."""
    out, lines = {}, words("ar_ABC_WetDryList.pdf")
    for line in lines[next(i for i, x in enumerate(lines) if x.startswith("WET COUNTIES")) + 1:]:
        for part, status in ((line[:40], "Wet"), (line[40:], "Dry")):
            name = re.sub(r"\(.*|\*", "", part).strip()
            if re.fullmatch(r"[A-Z. ]{3,14}", name):
                out[name.title()] = status
    return out


def areas() -> list[dict]:
    """The areas of the map, without the state parks: county, name, type, note."""
    rows = [f["attributes"] for n in (1, 2) for f in json.loads((LISTS / f"ar_layer_{n}.json").read_text())["features"]]
    short = lambda name: re.sub(r"\b(Historic|City Of|Township|Twp|County)\b", "", name).strip()
    return [dict(county=r["county"], name=short(r["name"]), whole=r["name"].endswith("County"), type=r["type"], note=r["notes"] or "", label=r["name"]) for r in rows if "Park" not in r["name"]]


SUNDAY = r"\s*(\w[\w. ]+?) \([\w. ]+\)\s*$"                                       # Altus (Franklin County)
DRINKS = r"(?:[\w. ]+?:|[\w. ]+? County)?\s{3,}(\w[\w. ]+?)\s*$"                  # Carroll County:    Berryville


def cities(pdf: str, line: str) -> set:
    """The names of the cities in the list of Sunday sales or in the list of drinks."""
    return {m[1] for text in words(pdf) if (m := re.match(line, text))}


def kind(title: str) -> str:
    """Which list speaks about the vote."""
    t = title.lower()
    if re.search(r"ordinance no \d|pine mountain", t):               # drinking districts of Eureka Springs; bars and clubs on Sundays in Green Forest
        return "none"
    if re.search(r"sunday|off-premise", t):                          # "the off-premises sale of alcoholic beverages on Sunday" is the wording of 3-3-210
        return "sunday"
    if re.search(r"on-premises|by single d|by the glass", t):        # on-premises sale on Sundays needs no vote since 2009, so this is 3-9-206
        return "drinks"
    return "any" if t.startswith("barling") else "area"


def votes() -> list[dict]:
    """The study's votes on alcohol without their counts and winners."""
    d = pd.read_csv(VOTES, usecols=["vote_id", "source_ref", "date", "gov_name", "gov_type", "county", "title", "mechanism"], dtype=str)
    d = d[d["mechanism"].eq("alcohol")].sort_values(["date", "county", "gov_name", "title"])
    return [dict(id=r.vote_id, date=r.date, name=re.sub(r" (County|Township)$", "", r.gov_name), full=r.gov_name, county=r.county, whole=r.gov_type == "county", title=r.title, kind=kind(r.title))
            for r in d.itertuples()]


def on_the_map(v: dict, county_list: dict, map_: list[dict]) -> tuple[str, str, str]:
    """(allowed, not allowed or cannot tell; what the list says; reason) for a vote on wet or dry."""
    county = next(a for a in map_ if a["county"] == v["county"] and a["whole"])
    if v["whole"]:
        says = f"{v['county']}: {county_list[v['county']]} in the county list, {county['type']} on the map"
        return ("allowed" if county["type"] == "Wet" else "not allowed", says, "") if county["type"] == county_list[v["county"]] else ("cannot tell", says, "the county list and the map differ")
    name = OTHER_NAME.get(v["name"], v["name"])
    own = [a for a in map_ if a["county"] == v["county"] and a["name"] == name]
    note = f"{county['label']}: {county['type']}. {county['note']}".strip()
    if own:
        return "allowed" if own[0]["type"] == "Wet" else "not allowed", f"{own[0]['label']}: {own[0]['type']}. {own[0]['note']} ({note})".replace(". (", " ("), ""
    if name in county["note"]:
        return "cannot tell", note, "the map contradicts itself: the note on the county calls the place dry, but it has no area of its own and lies in the wet one"
    return "cannot tell", note, "no list names the place"


def judge(v: dict, all_votes: list[dict], lists: dict) -> dict:
    """What the lists say about one vote: "allowed" (as after a win of those for the sale), "not allowed" or "cannot tell"."""
    out = dict(vote_id=v["id"], kind=v["kind"], list_day="", source_ref_2="", list_says="", verdict="cannot tell", reason="")
    if v["kind"] == "none":
        return out | dict(reason="no list shows what the vote was about")
    if v["kind"] in ("sunday", "drinks"):
        file, day = (("ABC_SundaySalesList.pdf", "2026-11-17") if v["kind"] == "sunday" else ("ABC_LiquorByTheDrinkList.pdf", "2026-11-18"))
        there = v["name"] in lists[v["kind"]]
        out |= dict(list_day=day, source_ref_2=file, list_says=f"{v['name']} is {'' if there else 'not '}in the list", verdict="allowed" if there else "not allowed")
        if v["date"] == LAST_VOTE and not there:
            return out | dict(verdict="cannot tell", reason="the list is only two weeks younger than the vote")
    elif v["kind"] == "any":
        nowhere = v["name"] not in lists["sunday"] | lists["drinks"] and lists["counties"][v["county"]] == "Wet" and not [a for a in lists["map"] if a["name"] == v["name"]]
        out |= dict(list_day="2026-11-18", source_ref_2="ABC_WetDryList.pdf; ABC_LiquorByTheDrinkList.pdf; ABC_SundaySalesList.pdf",
                    list_says="Sebastian County is wet in the city of Fort Smith only; Barling has neither drinks nor Sunday sales", verdict="not allowed" if nowhere else "cannot tell")
    else:
        verdict, says, reason = on_the_map(v, lists["counties"], lists["map"])
        out |= dict(list_day="2026-11-18" if v["whole"] else "2024-12-10", source_ref_2="ABC_WetDryList.pdf; map" if v["whole"] else "map", list_says=says, verdict=verdict, reason=reason)
        if v["date"] == LAST_VOTE:
            return out | dict(verdict="cannot tell", reason="the map has no day of its own and may be older than the vote")
    later = [o for o in all_votes if o["full"] == v["full"] and o["county"] == v["county"] and o["kind"] == v["kind"] and o["date"] > v["date"]]
    return out | dict(verdict="cannot tell", reason=f"another vote on the same kind of sale: {later[0]['date']}") if later else out


def before(v: dict) -> str:
    """What was legal before the vote, and how we know."""
    known = {"sunday": "not allowed: the law forbids it unless the voters authorize it, and this is what they were asked", "drinks": "not allowed as far as known: the law asks for a vote or an ordinance first",
             "none": "not looked for", "any": "not known"}
    return known.get(v["kind"]) or BEFORE.get(v["name"], "not known; the vote sets the status either way")


def sale(v: dict) -> str:
    """What the vote would have changed, and where."""
    place = v["full"] if v["whole"] else f"{v['full']} ({v['county']} County)"
    return f"something that no list shows, in {place}: {v['title']}" if v["kind"] == "none" else f"would allow {SALE[v['kind']]} in {place}"


def verdicts() -> tuple[list[dict], pd.DataFrame]:
    ours = votes()
    lists = dict(counties=counties(), map=areas(), sunday=cities("ar_ABC_SundaySalesList.pdf", SUNDAY), drinks=cities("ar_ABC_LiquorByTheDrinkList.pdf", DRINKS))
    assert len(lists["counties"]) == 75 and len(lists["sunday"]) == 26, (len(lists["counties"]), len(lists["sunday"]))
    return ours, pd.DataFrame([judge(v, ours, lists) for v in ours])


def why(j, allows_won: bool) -> str:
    if j.verdict == "cannot tell":
        return j.reason
    return f"{'allowed' if j.verdict == 'allowed' else 'not allowed'} by the list, and the study's winner is the side {'for' if allows_won else 'against'} the sale"


def compare(ours: list[dict], judged: pd.DataFrame) -> pd.DataFrame:
    """Sets the study's winners beside what the lists say. Only here are counts and winners read. In all judged votes yes is for the sale."""
    d = pd.read_csv(VOTES, usecols=["vote_id", "passed", "margin", "passed_basis"]).set_index("vote_id")
    rows = []
    for v, j in zip(ours, judged.itertuples()):
        won = bool(d.at[v["id"], "passed"])
        fits = "cannot tell" if j.verdict == "cannot tell" else "yes" if (j.verdict == "allowed") == won else "no"
        rows.append(dict(vote_id=v["id"], source_ref_2=j.source_ref_2, sale=sale(v), before=before(v),
                         list_day=j.list_day, list_says=j.list_says, fits=fits, why=why(j, won), date=v["date"], kind=v["kind"], margin=d.at[v["id"], "margin"], won=won, verdict=j.verdict, basis=d.at[v["id"], "passed_basis"]))
    return pd.DataFrame(rows)


def counts(d: pd.DataFrame) -> dict:
    """Judged, fitting and not; what a coin would make fit; and what the same winners would, dealt out at random among the same votes."""
    d = d[d["fits"].ne("cannot tell")]
    p, q = d["verdict"].eq("allowed").mean(), d["won"].mean()
    return dict(judged=len(d), fits=int(d["fits"].eq("yes").sum()), no=int(d["fits"].eq("no").sum()), coin=len(d) / 2, dealt=round(float(len(d) * (p * q + (1 - p) * (1 - q))), 1))


def fetch() -> None:
    for f in FILES:
        web.get(f"https://www.dfa.arkansas.gov/wp-content/uploads/{f}", LISTS / f"ar_{f}", least=10_000)
    for n in (1, 2):
        web.get(MAP.format(200 * (n - 1)), LISTS / f"ar_layer_{n}.json", least=5_000)


def build() -> dict:
    d = compare(*verdicts())
    OUT.mkdir(parents=True, exist_ok=True)
    d[COLUMNS].to_csv(OUT / "ar_sos.csv", index=False)
    out = {name: dict(votes=len(x), **counts(x)) for name, x in {"all": d, "within five points": d[d["margin"].abs() < 5]}.items()}
    for name, x in out.items():
        print(name, x)
    print(d.loc[d["fits"].eq("cannot tell"), "why"].str.replace(r":.*", "", regex=True).value_counts().to_string())
    return out


if __name__ == "__main__":
    fetch() if sys.argv[1] == "fetch" else build()
