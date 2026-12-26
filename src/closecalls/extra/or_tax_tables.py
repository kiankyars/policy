"""Did the tax come? Oregon's votes on bonds and local option levies beside the state's yearly tax tables.

Oregon's Department of Revenue prints every year what each district charged: the "Property Tax Statistics Supplement", 1997-98 to 2025-26,
https://www.oregon.gov/dor/gov-research/Pages/property_tax_statistics.aspx. A bond or levy that won shows up there as a new tax, one that lost does not.
The tables hold no votes. So a pair says who won, and nothing about the counts. The tables to 2003-04 are scans; a line whose parts do not add up
to its printed total gives no rate. The sums themselves stay in memory: they are results that the study follows. Files hold only "charged", "none", "x 1.6".

The rule was written down before any winner was put beside it. F is the tax year that starts on the first 1 July after the vote.
"Other votes" are all votes of the same district and kind in or_osba and in the new lists: their days, rates and lengths, never their winners.

Bond, the tax came:   B1 none the year before F, charged in F, no other vote with that first year. B2 none up to F, new in F+1, no other vote with either first
                      year. B3 an old bond is running and the rate grows to 1.3 times or more in F or F+1; the extra tax is 2.5% to 30% of the amount asked and
                      stays (1.2 times a year later); no other vote with that first year.
Bond, it did not:     B4 none in F and F+1 (one that begins in F+2 must have a vote of its own). B5 none in F, and the one new in F+1 has a later vote of its own.
                      B6 an old bond ran in F, but in one of the years F+1 to F+5 there is none at all. B7 all bonds of the district together cost less than 3% of
                      the amount asked, in F+1 and in F+2.
Levy, the tax came:   L1 and L2 as B1 and B2. L3 the rate becomes the rate asked in F or F+1, or grows by it, and no other vote of that first year may have asked the
                      same. L4 a levy is charged in a year of this vote that no other vote can cover, even with one year more than its length (from 2002-03 on).
Levy, it did not:     L5 none in F and F+1 (one-year levy: in F). L6 as B5. L7 an old levy ran in F but there is none in F+1 or F+2, though the length asked goes that far.
                      L8 the old rate runs on unchanged in F and F+1 though the rate asked was more than 10% higher (from 2007-08 on).
Not clear:            everything else, for example an old bond that hides the new one, two questions with one first year, a line that cannot be read, or two
                      rules that speak against each other.

Two things were mended for all votes after the comparison. L8 first spoke for any other rate, which was wrong where a district has two levies and renews one of
them. And a vote that a second list has a day later first counted as another vote.
What the rule cannot see: a won bond whose tax comes years late (Dundee 2012, Shoreline Sanitary 2008) or never, because other money pays for it.

    python -m closecalls.extra.or_tax_tables fetch | build | new <file for the pairs of the new lists>
"""
from __future__ import annotations

import re
import subprocess
import sys

import numpy as np
import pandas as pd
from rapidfuzz import fuzz, process

from ..panel import load_votes
from . import web
from .common import PRIVATE
from .fresh import load_extra

HOME, RAW, LAST = "https://www.oregon.gov/dor/programs/gov-research/Documents/", web.DIR / "or_tax_tables", 2025
label = lambda y: f"{y}-{(y + 1) % 100:02d}"
FILES = {**{y: f"Property%20Tax%20Statistics%20Supplement%20Report%20-%20FY{label(y)}.pdf" for y in range(1997, 2004)}, 2004: "303-448-05.pdf", 2005: "303-448-06.pdf", 2006: "PTD_stats%281%29.xls",
         **{y: f"PTD_Supp_{y - 1999:02d}.xls" for y in range(2007, 2011)}, **{y: f"ptd-sup_{label(y)}.xls" for y in (*range(2011, 2016), 2018, 2019)},
         2016: "2016-17%20%20Property%20Tax%20Statistics%20Supplement.xlsx", 2017: "2017-18%20Property%20Tax%20Statistics%20Supplement.xlsx", 2020: "2020-21-PTD-Supplement.xlsx",
         **{y: f"FY%20{label(y)}%20Property%20Tax%20Statistics%20Supplement.xlsx" for y in (2021, 2022, 2024, 2025)}, 2023: "FY%202023-24%20Property%20Tax%20Statistics%20Supplement-Revised.xlsx"}
COUNTIES = [c.replace("_", " ") for c in ("BAKER BENTON CLACKAMAS CLATSOP COLUMBIA COOS CROOK CURRY DESCHUTES DOUGLAS GILLIAM GRANT HARNEY HOOD_RIVER JACKSON JEFFERSON JOSEPHINE KLAMATH LAKE LANE LINCOLN LINN "
                                          "MALHEUR MARION MORROW MULTNOMAH POLK SHERMAN TILLAMOOK UMATILLA UNION WALLOWA WASCO WASHINGTON WHEELER YAMHILL").split()]
SHEETS = ["county", "city", "school", "education service", "community college", "cemetery", "fire", "health", "park", "port", "road", "sanitary", "water supply", "water control", "vector control", "service", "?", "other"]
KINDS = {**{k.upper(): k for k in SHEETS if k != "?"}, "ESD": "education service", "COLLEGE": "community college", "HOSPITAL": "health"}
LETTERS = str.maketrans({**dict.fromkeys("OoQD", "0"), **dict.fromkeys("Il|i!", "1"), **dict.fromkeys("S$", "5"), **dict.fromkeys("Zz", "2"), "B": "8", "G": "6", "T": "7"})


def fetch() -> None:
    for y, f in FILES.items():
        web.get(HOME + f, RAW / f"{label(y)}.{f.rsplit('.', 1)[1]}")


# ---------------------------------------------------------------- the tables to 2005-06: text of the pages
def number(t):
    if re.fullmatch(r"\W*N/?A\W*", t):
        return 0
    d = re.sub(r"\D", "", t.translate(LETTERS))
    return int(d) if d else None


def pages(year: int):
    """(kind of district, 2 = taxes or 4 = values, lines). The scans garble headings, so column heads and the line "BY ... DISTRICT" tell which table it is."""
    text = subprocess.run(["pdftotext", "-layout", str(RAW / f"{label(year)}.pdf"), "-"], capture_output=True, check=True).stdout.decode(errors="replace")
    L, at = text.replace("\f", "\n").split("\n"), []
    for i, l in enumerate(L):
        m = re.search(r"^\s*B[YV]\s+(.{3,28}?)\s+DISTR|^\s*(OTHER)\s+DISTRICT\s*:", l)
        if m:
            k, s, _ = process.extractOne((m[1] or m[2]).upper(), list(KINDS), scorer=fuzz.ratio)
            head = " ".join(L[i:i + 9])
            at.append((i, KINDS[k] if s >= 60 or (m[1] or "").startswith("CXL") else "", 2 if re.search(r"GAP\b|LESS OFF|\bOPTI", head) else 4 if re.search(r"HOUSI|WILDL", head) else 0))
        elif re.search(r"BLE\s+[12]\s*[.,·]", l) and not re.search(r"^\s*B[YV]\s+|OTHER\s+DISTR", "".join(L[i + 1:i + 2])):
            at.append((i, "", 0))
    for (a, k, s), (b, _, _) in zip(at, at[1:] + [(len(L), "", 0)]):
        if s and k:
            yield k, s, L[a:b]


def split(line: str, width: int):
    line = re.sub(r"(?<=\d) ?J ?(?=\d[\dB]{2}\b)", ",", line)                      # a comma that was read as the letter J
    t = re.split(r"\s{2,}", line.strip().lstrip("*•·'.~ ").strip())
    k = len(t)
    while k and re.fullmatch(r"[^A-Z]*\d[^A-Z]*|\W*N/?A\W*|[\W\dOoQDIlSBZGiT|$]{1,16}", t[k - 1]):
        k -= 1
    words, cells = t[:k], t[k:]
    if not words or len(cells) < width - 1 or re.search(r"TAXING DIST|AUTHORITY|^\s*NUMBER|^\W*TOTAL", line):
        return None
    if len(words) == 1:                                                             # name and county run together
        w = words[0].rsplit(" ", 2 if re.search(r" R[I1]V\S*$", words[0].upper()) else 1)
        words = [w[0], " ".join(w[1:])]
    v = [number(x) for x in cells[:width]]
    return (" ".join(words[:-1]), words[-1], *v, *[None] * (width - len(v))) if words[-1] else None


def by_alphabet(cells: list[str]) -> list[str]:
    """The lines run through the counties by the alphabet, so the garbled names of counties are read together."""
    like = np.array([[fuzz.ratio(re.sub(r"[^A-Z0-9 /\\]", "", c.upper()), k) for k in COUNTIES] for c in cells], float)
    best, back = like[0].copy(), []
    for row in like[1:]:
        top = np.maximum.accumulate(best)
        back.append(np.array([int(np.argmax(best[:j + 1])) for j in range(len(best))]))
        best = top + row
    out = [int(best.argmax())]
    for arg in reversed(back):
        out.append(int(arg[out[-1]]))
    return [COUNTIES[j] for j in out[::-1]]


def scan(year: int, sub: int) -> pd.DataFrame:
    col = {4: ["all", "housing", "wildlife", "renewal", "av"], 2: ["p_full", "x1", "used", "option", "gap", "bond", "total", "x2"] if year == 1997 else ["p_full", "x1", "x2", "x3", "used", "option", "gap", "bond", "total"]}[sub]
    parts: dict[str, list] = {}
    for k, s, lines in pages(year):
        if s == sub:
            parts.setdefault(k, []).extend(r for r in (split(l, len(col)) for l in lines) if r)
    d = pd.concat([pd.DataFrame(r, columns=["name", "cell", *col]).assign(kind=k, county=lambda x: by_alphabet(list(x["cell"]))) for k, r in parts.items()], ignore_index=True)
    d[col] = d[col].apply(pd.to_numeric)
    near = lambda a, b, t: (a - b).abs() <= np.maximum(3, t * b.fillna(0))
    if sub == 2:
        d["sound"] = near(d[["used", "option", "gap", "bond"]].sum(axis=1, min_count=4), d["total"], .0005)
    else:
        d["sound"] = near(d["all"] + d["housing"] + d["wildlife"] - d["renewal"], d["av"], .001) | near(d["all"] - d["renewal"], d["av"], .001) | near(d["all"], d["av"], .001) & d["renewal"].eq(0)
    return d.assign(year=year)


# ---------------------------------------------------------------- the tables from 2006-07 on: sheets
def sheet(year: int) -> pd.DataFrame:
    x = pd.ExcelFile(next(RAW.glob(f"{label(year)}.xls*")))
    if year == 2006:
        out = []
        for s in x.sheet_names:
            if m := re.match(r"TABLE2\.2\.(\d+)", s.strip()):
                d = pd.read_excel(x, sheet_name=s, header=None).iloc[:, :11]
                d.columns = ["name", "county", "p_full", "x1", "x2", "x3", "used", "option", "gap", "bond", "total"]
                out.append(d[tidy(d["county"]).isin(COUNTIES)].assign(kind=SHEETS[int(m[1]) - 1]))
        d = pd.concat(out, ignore_index=True)
        col = ["p_full", "used", "option", "gap", "bond", "total"]
        d[col] = d[col].apply(pd.to_numeric, errors="coerce").fillna(0)
        return d.assign(year=year, sound=(d[["used", "option", "gap", "bond"]].sum(axis=1) - d["total"]).abs() <= np.maximum(3, .0005 * d["total"]))
    h = pd.read_excel(x, sheet_name=next(s for s in x.sheet_names if re.search("district level|prop tax supp", s, re.I)), header=None)
    words = lambda i: [re.sub(r"\s+", " ", str(v)).strip().lower() for v in h.iloc[i]]
    r = next(i for i in range(10) if "district name" in words(i))
    find = {"name": "district name", "county": "county", "kind": "district type", "perm": "permanent tax rate levied|tax rate levied permanent", "option_rate": "local option tax rate levied|tax rate levied local option",
            "bond_rate": "bond rate levied|tax rate levied bond", "av": "net assessed value|av net"}
    d = h.iloc[r + 1:, [next(i for i, v in enumerate(words(r)) if re.fullmatch(p, v)) for p in find.values()]].copy()          # the first: urban renewal columns repeat the words
    d.columns = list(find)
    d = d[d["name"].notna()].assign(year=year, sound=True, kind=lambda x: tidy(x["kind"]).str.lower())
    for c in ("perm", "option_rate", "bond_rate", "av"):
        d[c] = pd.to_numeric(d[c], errors="coerce").fillna(0) * (1000 if c.endswith("rate") else 1)
    return d.assign(option=d["option_rate"] * d["av"] / 1000, bond=d["bond_rate"] * d["av"] / 1000, av=d["av"] / 1000)


# ---------------------------------------------------------------- names of districts
tidy = lambda s: s.astype(str).str.replace(r"[*•\xa0]", " ", regex=True).str.replace(r"\s+", " ", regex=True).str.strip().str.upper()
_FILLER = re.compile(r"\b(SCHOOLS?|SCHL|SCH|SDS?|DISTRICT|DIST|COMMUNITY|COMM|COM|COLLEGEE?|COLL?|BONDS?|BND|LOT|AFTER|AFT|POCKET|LOCAL OPTION|ERROR|ADMINISTRATIVE|CITY OF)\b")
_PLAIN = re.compile(r"\b(BONDS?|BONO|BOOD|BND|LOT|AFT|AFTER|POCKET|ERROR|UR|EXCLUDED|PARTIAL|TEMP|LOCAL|OPTION|SCHOOLS?|SCH|SD|DISTRICT|DIST|CITY|RURAL|RATE|COUNTY|GRANT|WHEELER|CLACK|BI|20\d\d|20\d\d-\d\d|FY20\d\d-\d\d)\b")


def base(name) -> tuple[str, str]:
    """The words of a district's name without "school district", brackets and the like, and its number."""
    n = re.sub(r"[#*•.,'`]", " ", re.sub(r"\(.*?(\)|$)", " ", str(name).upper().replace("\xa0", " ").replace("&", " AND ")))
    n = re.sub(r"\bMOUNT\b", "MT", re.sub(r"\bST\b", "SAINT", n))
    num = re.search(r"\b(?:UH|R)?(\d+)\s*-?\s*[A-Z]{0,2}\b", n)
    n = re.sub(r"[-/]", " ", re.sub(r"\b(UH|R)?\d+\s*-?\s*[A-Z]{0,2}\b", " ", n))
    return " ".join(_FILLER.sub(" ", n).split()), num[1] if num else ""


def whole(name: str, words: str, num: str) -> bool:
    """False for a line about a bond of a former district or of one area."""
    inside = _PLAIN.sub(" ", " ".join(re.findall(r"\((.*?)(?:\)|$)", name)))
    for t in [*words.split(), num]:
        inside = re.sub(rf"\b{re.escape(t)}[A-Z]?\b", " ", inside) if t else inside
    return not re.search(r"[A-Z0-9]{2,}", inside)


def rows() -> pd.DataFrame:
    """Every line of every table. A name that the scan garbled takes the nearest name that the later tables print in the same county."""
    T, V = (pd.concat([scan(y, s) for y in range(1997, 2006)], ignore_index=True) for s in (2, 4))
    X = pd.concat([sheet(y) for y in range(2006, LAST + 1)], ignore_index=True)
    for d in (T, V, X):
        d["name"], d["county"] = tidy(d["name"]), tidy(d["county"])
    good = pd.concat([T[T["year"] >= 2004], X])[["kind", "county", "name"]].drop_duplicates().groupby(["kind", "county"])["name"].apply(list).to_dict()
    memo: dict = {}

    def nearest(kind, county, name):
        c = good.get((kind, county), [])
        if name in c or not c:
            return name
        p, num = re.sub(r"[^A-Z0-9 ]", "", name), re.findall(r"\d+", name)[:1]
        s, n = max((fuzz.ratio(p, re.sub(r"[^A-Z0-9 ]", "", n)) + (12 if num and num == re.findall(r"\d+", n)[:1] else 0) - (15 if ("(" in name) != ("(" in n) else 0), n) for n in c)
        return n if s >= 85 or (s >= 64 and "(" not in name) else name

    for d in (T, V, X):
        d["printed"] = d["name"]
        old = d["year"] < 2004
        for k in d.loc[old, ["kind", "county", "name"]].drop_duplicates().itertuples(index=False, name=None):
            memo.setdefault(k, nearest(*k))
        d.loc[old, "name"] = [memo[k] for k in d.loc[old, ["kind", "county", "name"]].itertuples(index=False, name=None)]
        b = {n: base(n) for n in d["name"].unique()}
        d["base"], d["whole"] = d["name"].map(lambda n: b[n][0]), d["name"].map(lambda n: whole(n, *b[n]))
    value = V[V["sound"] & V["whole"]].groupby(["year", "kind", "county", "base"])["av"].max()
    T = T.merge(value.rename("av").reset_index(), on=["year", "kind", "county", "base"], how="left")
    R = pd.concat([T, X], ignore_index=True)
    perm = X[X["perm"] > 0].groupby(["kind", "base"])["perm"].median()              # the permanent rate is fixed by law, so it gives the value where none can be read
    by_rate = R["p_full"] / pd.Series(pd.MultiIndex.from_frame(R[["kind", "base"]]).map(perm), index=R.index).astype(float) / 1000
    R["av"] = R["av"].where(R["av"].gt(0) | R["year"].ge(2007), by_rate)
    return R[R["whole"]]


def series(R: pd.DataFrame, kind: str, bases, counties=None) -> pd.DataFrame:
    """One district by year: is a levy or a bond charged (True, False, None = cannot be read), its rate per 1,000 and its sum."""
    g0 = R[R["kind"].eq(kind) & (R["base"].str.startswith(tuple(bases)) if kind == "county" else R["base"].isin(bases))]
    out = {}
    for y, g in (g0[g0["county"].isin(counties)] if counties else g0).groupby("year"):
        r, excel = {"names": " + ".join(sorted(set(g["name"])))}, y >= 2007
        ok = g if excel else g[~g["county"].isin(set(g.loc[~g["sound"], "county"]))]
        v = ok["av"].drop_duplicates() if kind == "county" else ok.groupby("base" if excel else ["county", "base"])["av"].max()
        av = v.sum() if len(v) and not v.isna().any() else np.nan
        for c in ("option", "bond"):
            t = g[f"{c}_rate"] if excel else g[c]
            on = r[f"{c}_on"] = True if (t > 0).any() else False if t.eq(0).any() else None
            r[f"{c}_sum"] = np.nan if len(ok) < len(g) or excel and (t.gt(0) & ~g[c].gt(0)).any() else ok[c].sum()
            if excel:                                                              # printed rates; a line for one part counts by its share of the value
                part = np.where(g["name"].str.contains("UR EXCL") | ~g["av"].gt(0), 1, g["av"] / av if av else 1)
                r[c] = float((t * part).sum())
            else:
                r[c] = 0.0 if on is False else ok[c].sum() / av if len(ok) and av > 0 else np.nan
        out[y] = r
    return pd.DataFrame(out).T


# ---------------------------------------------------------------- votes and their districts
ALIAS = {"S4102490": {"BURNS"}, "S4106740": {"MADRAS"}, "S4107020": {"KLAMATH COUNTY", "KLAMATH COUNTY ELEMENTARY"}, "S4107080": {"KLAMATH FALLS", "KLAMATH FALLS CITY", "KLAMATH CITY HIGH"}, "S4107500": {"LINCOLN CU"},
         "S4110710": {"ROSEBURG"}, "S4112240": {"TIGARD", "TIGARD TUALATIN"}, "S4111450": {"SILVER FALLS", "SILVER FALLS BI"}, "S4108310": {"MOLALLA RIVER", "MOLALLA"}, "S4100048": {"NORTH WASCO", "CHENOWITH", "THE DALLES"},
         "S4110040": {"PORTLAND", "PORTLAND PUBLIC"}, "S4106000": {"GRESHAM BARLOW", "GRESHAM"}, "S4101980": {"BEND"}, "S4113170": {"WEST LINN"}, "S4110820": {"SALEM"}, "S4106930": {"JUNCTION"}, "S4106510": {"HOOD RIVER"},
         "S4108100": {"SANTIAM CANYON", "SANTIAM CANYON J"}, "S4111400": {"NORTH LAKE"}, "S4103720": {"CROOK COUNTY"}, "S4106900": {"THREE RIVERS"}, "S4111250": {"SHERMAN"}, "S4109630": {"PHOENIX TALENT", "PHOENIX"},
         "S4111760": {"SAINT PAUL"}, "S4111720": {"SAINT HELENS"}}
HAND = {"Alsea Human Services Service District": ("service", "ALSEA HUMAN SERVICES COUNTY SERVICE"), "Asbahr-Pilkington Special Road District": ("road", "ASBARH PILKINGTON ROAD DISTRICT"),
        "Belle Mer Sigl Special Road District": ("road", "BELLE MER SIGL TRACT ROAD"), "Benton County Emergency Communication Services District": ("service", "BENTON COUNTY 911 EMERGENCY SERVICE"),
        "Benton County Extension and 4-H Service District": ("service", "BENTON COUNTY AGRICULTURE EXTENSION SERVICE"), "Blue Heron Recreation District": ("park", "REC BLUE HERON"), "Brownly-Marshall Road District": ("road", "BROWNLEY MARSHAL ROAD"),
        "California Street Road District": ("road", "CALIFORNIA ST. RD DIST"), "Canby Area Parks and Recreation District": ("park", "REC CANBY AREA PARKS"), "Chehalem Park and Recreation District": ("park", "CHEHALEM PARK & REC"),
        "Clackamas County Vector Control District": ("vector control", "CLACKAMAS VECTOR CONTROL"), "Clatsop Care Center Health District": ("health", "CLATSOP CARE & REHAB CENTER"), "Devils Lake Water Improvement District": ("water control", "DEVILS LAKE WID"),
        "Enhanced Sheriff's Patrol District": ("other", "ENHANCED SHERIFF PATROL", "ENHANCED SHERIF PATROL"), "Kernville-Gleneden Beach-Lincoln Beach Water District": ("water supply", "KERNVL-GNDL BCH-LNCLN WATER"),
        "Lincoln County Animal Services District": ("service", "LINCOLN COUNTY ANIMAL SERVICE"), "Marion County Fire District 1": ("fire", "MARION 1 RFPD"), "Marion Soil and Water Conservation District": ("water control", "MARION SOIL & WTR"),
        "McDonald Forest Estates Road District": ("road", "MCDONALD FOREST ROAD"), "North Bethany County Service District for Roads": ("service", "NORTH BETHANY SERVICE DISTRICT"), "North Clackamas Parks and Recreation District": ("park", "N CLACKAMAS REGIONAL PARK"),
        "North County Recreation District": ("park", "NORTH COUNTY REC"), "North Lincoln Fire and Rescue": ("fire", "NORTH LINCOLN JT FIRE & RESCUE"), "Oak Lodge Fire District 51": ("fire", "OAK LODGE 51 RFPD"),
        "Siletz Area Enhanced Law Enforcement Service District": ("other", "SILETZ AREA ENHANCED LAW ENFORCEMENT"), "Sunset Empire Park and Recreation District": ("park", "SUNSET EMPIRE PARK & REC"),
        "Tualatin Hills Park & Recreation District": ("park", "TUALATIN HILLS PARK & REC"), "Vineyard Mountain Park and Recreation District": ("park", "VINEYARD MOUNTAIN PARK & REC")}
SAME = [(r"\(.*?\)", " "), (r"\bSAINT\b", "ST"), (r"\bMOUNT\b", "MT"), (r"&", " AND "), (r"[.'`]", ""), (r"[-/,#*•$]", " "),
        (r"\bRURAL FIRE (PROTECTION )?(DISTRICT|DIST)\b|\bRFPD\b|\bR ?F ?D\b|\bFIRE (PROTECTION )?(DISTRICT|DIST)( NO)?\b|\bFIRE AND RESCUE( DISTRICT)?\b|\bFIRE\b", " FIRE "), (r"\bPARKS? (AND REC(REATION)?|DISTRICT|DIST)( DISTRICT)?\b", " PARK "),
        (r"\b(SPECIAL |SPEC )?(ROAD|RD) ?(DISTRICT|DIST)?\b", " ROAD "), (r"\bSOIL( AND)? WATER( CONSERVATION| CONS)?( DISTRICT)?\b|\bSWCD\b", " SWCD "), (r"\bCEMETERY( MAINTENANCE)?( DISTRICT)?\b", " CEMETERY "),
        (r"\bLIBRARY( SERVICE)?( DISTRICT)?\b", " LIBRARY "), (r"\bWATER( SUPPLY)?( DISTRICT)?\b", " WATER "), (r"\bSANITARY( SEWER)?( DISTRICT)?\b", " SANITARY "), (r"\bPORT OF (\w+( BAY)?)", r"\1 PORT"), (r"\bCO\b", "COUNTY"),
        (r"\b(DISTRICT|DIST|J|JT|NO|OF|THE)\b", " "), (r"\b0*(\d+)[A-Z]{0,2}\b", r"\1")]
COUNT = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
_LONG = re.compile(r"build|equip|capital|construct|repair|apparatus|engine|vehicle", re.I)
_NEW = r"permanent|tax base|annex|formation|forming|creat|dissol|merger|tax rate limit|new district|establish|district with a tax"


def words(name: str) -> list[str]:
    s = str(name).upper()
    for a, b in SAME:
        s = re.sub(a, b, s)
    return sorted(set(s.split()))


def unit(v, special: pd.DataFrame) -> tuple:
    """(kind, base names, counties) of a vote's government in the tables; ("", ...) where no name fits."""
    name = v.gov_name.replace(" (proposed)", "")
    if str(v.gov_id).startswith("S") or v.gov_type == "school_district":
        return "school", frozenset(ALIAS.get(v.gov_id, {base(name)[0]})), None
    if "Community College" in name:
        b = base(name)[0]
        return "community college", frozenset({b, "CGCC"} if b == "COLUMBIA GORGE" else {b}), None
    if v.gov_type == "municipality":
        return "city", frozenset({base(name)[0], base(name)[0] + " CITY"}), None
    if v.gov_type == "county":
        return "county", frozenset({name.upper()}), None
    if name in HAND:
        return HAND[name][0], frozenset(base(n)[0] for n in HAND[name][1:]), None
    here = {x.strip().upper() for x in re.split(r",| and ", str(v.county))}
    d, w = special[[bool(here & c) for c in special["counties"]]], words(name)
    bare = lambda t: [x for x in t if not x.isdigit() and x not in ("RESCUE", "AND")]
    hit = d[[t == w for t in d["words"]]]
    hit = hit if len(hit) else d[[bare(t) == bare(w) for t in d["words"]]]
    return (hit["kind"].iloc[0], frozenset(hit["base"]), frozenset(here.union(*hit["counties"]))) if hit["kind"].nunique() == 1 else ("", frozenset(), None)


def votes(R: pd.DataFrame) -> pd.DataFrame:
    a, b = load_votes(["or_osba"]), load_extra()
    v = pd.concat([a, b[b["source"].isin(["or_counties", "or_cities", "or_more_counties"])]], ignore_index=True)
    v["date"], v["kind"] = pd.to_datetime(v["date"]), v["mechanism"].map({"bond": "bond", "property_tax": "option"}).fillna("")
    v = v[v["kind"].ne("")].reset_index(drop=True)
    s = R[~R["kind"].isin(["school", "city", "county", "community college", "education service"])].groupby(["kind", "name", "base"])["county"].agg(set).rename("counties").reset_index()
    s["words"] = s["name"].map(words)
    v["unit"] = [unit(r, s) for r in v.itertuples()]
    v["F"] = np.where(v["date"].dt.month <= 6, v["date"].dt.year, v["date"].dt.year + 1)
    title = v["title"].astype(str)
    n = title.str.replace("|".join(COUNT), lambda m: str(COUNT.index(m[0].lower()) + 1), regex=True, flags=re.I).str.extract(r"(?i)(\d+)\)?\s*-?\s*(?:yr|year)")[0].astype(float)
    v["years"] = n.where(n <= 30)
    rate = title.str.extract(r"(?i)\$ ?(\d*\.\d+)\s*(?:/|per)\s*(?:\$ ?1,?000|thousand)")[0].fillna(title.str.extract(r"\$?(\d*\.\d+)\s*/\s*\$?1,000")[0]).astype(float)
    v["asked"] = np.where(v["kind"].eq("bond"), v["amount"].where(v["amount"] > 20000), v["amount"].where(v["amount"].between(0, 20, inclusive="neither")).fillna(rate))
    v["skip"] = np.where(v["kind"].eq("option") & v["source"].ne("or_osba") & title.str.contains(_NEW, case=False), "a permanent rate or a new district", np.where(v["kind"].eq("bond") & title.str.contains("revenue bond", case=False), "a revenue bond", ""))
    return v


def others(r, pool) -> list[tuple]:
    """(first year, asked, years) of the other votes of this district and kind. The same vote in a second list or a second county is not another vote, also when
    the second list has it a few days off (the school boards' list is often one day late)."""
    same, out = lambda a, b: a != a or b != b or abs(a / b - 1) < .02, []
    mine = {o.date for o in pool if o.source == r.source}
    for o in pool:
        if o.vote_id == r.vote_id or o.kind != r.kind or o.skip or o.date == r.date and (o.source != r.source or str(o.county) != str(r.county) and same(o.asked, r.asked) or o.title == r.title):
            continue
        if o.source != r.source and any(abs((o.date - d).days) <= 5 for d in mine):
            continue
        out.append((o.F, o.asked, int(o.years) if o.years == o.years else 10 if _LONG.search(str(o.title)) else 5))
    return out


# ---------------------------------------------------------------- the rule
def judge(kind: str, F: int, asked: float, years: float, s: pd.DataFrame, others: list[tuple]) -> tuple[str, str, str]:
    """("came", "did not come" or "", which rule, words)"""
    if s.empty:
        return "", "", "district not in the tables"
    on, rate, money = (s[c].dropna().to_dict() for c in (f"{kind}_on", kind, f"{kind}_sum"))
    yes, no = (lambda t: on.get(t) is True), (lambda t: on.get(t) is False)
    first, came, gone, what = {o[0] for o in others}, [], [], "bond" if kind == "bond" else "local option levy"
    A, B, one = ("B1", "B2", False) if kind == "bond" else ("L1", "L2", years == 1)
    if no(F - 1) and yes(F) and F not in first:
        came.append((A, f"new in {label(F)}"))
    if no(F - 1) and no(F) and yes(F + 1) and not {F, F + 1} & first:
        came.append((B, f"new in {label(F + 1)}"))
    if no(F) and yes(F + 1) and F + 1 in first:
        gone.append(("B5" if kind == "bond" else "L6", f"none in {label(F)}, the one new in {label(F + 1)} belongs to a later vote"))
    if kind == "bond":
        for t in (F, F + 1):
            if not {F, t} & first and asked > 0 and rate.get(t - 1, 0) > 0 and rate.get(t, 0) > 0:
                extra = (1 - rate[t - 1] / rate[t]) * money.get(t, np.nan) / asked
                if rate[t] >= 1.3 * rate[t - 1] and .025 <= extra <= .30 and (t + 1 > LAST or rate.get(t + 1, 0) >= 1.2 * rate[t - 1]):
                    came.append(("B3", f"rate x {rate[t] / rate[t - 1]:.1f} in {label(t)}"))
                    break
        if no(F) and no(F + 1) and (F + 2 > LAST or no(F + 2) or {F + 1, F + 2} & first):
            gone.append(("B4", f"none in {label(F)} and {label(F + 1)}"))
        end = next((t for t in range(F + 1, F + 6) if no(t)), None)
        if yes(F - 1) and yes(F) and end:
            gone.append(("B6", f"an old one ended, none in {label(end)}"))
        if asked > 0 and all(money.get(t, np.inf) < .03 * asked for t in (F + 1, F + 2)):
            gone.append(("B7", f"all bonds together far too small for this one in {label(F + 1)} and {label(F + 2)}"))
    else:
        near = lambda a, b: abs(a / b - 1) <= .03
        for t in (F, F + 1):
            if asked > 0 and t in rate and t - 1 in rate and not near(rate[t - 1], asked) and (near(rate[t], asked) or near(rate[t] - rate[t - 1], asked)) and not any(o[0] in (F, t) and (not o[1] > 0 or near(o[1], asked)) for o in others):
                came.append(("L3", f"the rate asked from {label(t)} on"))
                break
        long = int(years) if years == years else 1
        t = next((t for t in range(max(F, 2002), F + long) if yes(t) and not any(o[0] <= t <= o[0] + o[2] for o in others)), None)
        if t:
            came.append(("L4", f"charged in {label(t)}, no other vote covers that year"))
        if no(F) and (one or no(F + 1)):
            gone.append(("L5", f"none in {label(F)}" + ("" if one else f" and {label(F + 1)}")))
        end = next((t for t in (F + 1, F + 2) if no(t) and (t < F + long or years != years and t == F + 1)), None)
        if yes(F - 1) and yes(F) and end:
            gone.append(("L7", f"an old one ended, none in {label(end)}"))
        if asked > 0 and F >= 2008 and rate.get(F - 1, 0) > 0 and all(abs(rate.get(t, 0) / rate[F - 1] - 1) <= .01 for t in (F, F + 1)) and asked > 1.1 * rate[F - 1]:
            gone.append(("L8", f"the old rate runs on unchanged in {label(F)} and {label(F + 1)}"))
    if came and gone:
        return "", "+".join(x[0] for x in came + gone), "two rules speak against each other"
    if came or gone:
        return "came" if came else "did not come", (came or gone)[0][0], f"{what}: {(came or gone)[0][1]}"
    why = [(F > LAST, "first year after the last table"), (F < 1997, "before the tables begin"), (any(on.get(t) is None for t in (F - 1, F, F + 1) if 1997 <= t <= LAST), "a line cannot be read"),
           (F in first, "two questions with one first year"), (F == LAST, "last year of the tables too near"), (yes(F - 1), "an old tax of this kind hides it"), (True, "other")]
    return "", "", next(w for c, w in why if c)


def verdicts() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    R = rows()
    v = votes(R)
    S = {u: series(R, *u) for u in dict.fromkeys(v["unit"]) if u[0]}
    pools = {k: list(g.itertuples()) for k, g in v.assign(key=[u[:2] for u in v["unit"]]).groupby("key")}
    got = [("", "", r.skip or "district not in the tables") if r.skip or not r.unit[0] else judge(r.kind, r.F, r.asked, r.years, S[r.unit], others(r, pools[r.unit[:2]])) for r in v.itertuples()]
    v["verdict"], v["rule"], v["title_2"] = zip(*got)
    return v, R, S


# ---------------------------------------------------------------- what is written
def charged(v: pd.DataFrame, S: dict) -> pd.DataFrame:
    """The tables in one file, without sums: per district, tax and year "charged" or "none", and the rate beside the year before."""
    ids = {u: "|".join(sorted(set(g["gov_id"].dropna().astype(str)))) for u, g in v.groupby("unit") if u[0]}
    out = []
    for u, s in S.items():
        for c in ("option", "bond"):
            for y in s.index:
                a, b, ra, rb = s[f"{c}_on"].get(y - 1), s.at[y, f"{c}_on"], s[c].get(y - 1, np.nan), s.at[y, c]
                q = "new" if a is False and b else "gone" if a and b is False else "none" if b is False else "" if not (ra or 0) > 0 or not rb > 0 else "about the same" if .9 <= rb / ra <= 1.1 else f"x {rb / ra:.1f}"
                out.append((ids.get(u, ""), u[0], s.at[y, "names"], "local option levy" if c == "option" else "bond", label(y), {True: "charged", False: "none", None: "not known"}[b], q))
    return pd.DataFrame(out, columns=["gov_id", "kind", "names_in_the_table", "tax", "tax_year", "charged", "beside_the_year_before"])


def pairs(v: pd.DataFrame, S: dict) -> pd.DataFrame:
    m = v[v["verdict"].ne("")].copy()
    m["passed_2"] = m["verdict"].eq("came")
    seen = [[y for y in range(r.F - 1, r.F + 3) if y in S[r.unit].index] for r in m.itertuples()]
    m["source_ref_2"] = [f"Property Tax Statistics Supplement {label(y[0])} to {label(y[-1])}, {r.unit[0]}: {S[r.unit].at[y[min(1, len(y) - 1)], 'names'][:80]} (rule {r.rule})" for r, y in zip(m.itertuples(), seen)]
    m["how"] = "tax in the year after the vote"
    m["same_winner"] = m["passed_2"].eq(m["passed"].astype(bool)).where(m["passed"].notna(), "")
    col = ["gov_id", "date", "source_ref", "title", "yes", "no", "yes_share", "passed", "amount", "vote_id", "source", "gov_name", "threshold", "margin", "source_ref_2", "title_2", "passed_2", "how", "same_winner"]
    return m.assign(date=m["date"].dt.strftime("%Y-%m-%d"), title=m["title"].str[:150])[col].sort_values(["date", "gov_name", "vote_id"])


def build(new: str = "") -> None:
    v, _, S = verdicts()
    charged(v, S).to_csv(RAW / "charged.csv.gz", index=False)
    mine = v["source"].eq("or_osba")
    d = v[~mine] if new else v[mine]
    p = pairs(d, S)
    p.to_csv(new or PRIVATE / "second_source" / "or_osba_vs_or_tax_tables.csv", index=False)
    print(f"{len(d)} votes on bonds and levies, {len(p)} clear in the tables, {int(p['same_winner'].eq(True).sum())} with the same winner, {int(p['same_winner'].eq(False).sum())} with another")
    print(d.assign(clear=d["verdict"].ne("")).groupby(["source", "kind", "passed"], dropna=False)["clear"].agg(["size", "sum"]).to_string())


if __name__ == "__main__":
    if sys.argv[1:2] == ["fetch"]:
        fetch()
    elif sys.argv[1:2] == ["build"]:
        build()
    elif sys.argv[1:2] == ["new"] and len(sys.argv) == 3:
        build(sys.argv[2])
    else:
        sys.exit("usage: python -m closecalls.extra.or_tax_tables fetch | build | new <file for the pairs of the new lists>")
