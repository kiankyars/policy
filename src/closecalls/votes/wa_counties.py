"""Washington: local ballot measures that four counties publish and the Secretary of State's results site (wa_sos) lacks.

The state's site has next to nothing for King County before November 2016, Pierce County from February 2008 to November 2009,
Snohomish County from November 2007 to March 2009, and Kitsap County before August 2013 and in February 2026. The counties' own
certified results fill these gaps:
  King      precinct canvass of every election from May 2008 to August 2016, https://data.kingcounty.gov (dataset ids in KING_FILES),
            added up over precincts. The county's page on each measure since 2009 gives the ballot text and the share it needed:
            https://info.kingcounty.gov/kcelections/Vote/contests/ballotmeasures.aspx
  Pierce    results PDFs, https://www.piercecountywa.gov/337/Past-Elections, and the county's list of what each measure needed (wa_lists)
  Snohomish results PDFs, https://www.snohomishcountywa.gov/Archive.aspx?AMID=36
  Kitsap    official results of every election since September 1998 and sample ballots since 2003,
            https://www.kitsap.gov/auditor/Pages/ElectionArchives.aspx. The printed names are too short for rules, so the government
            and the kind of measure were read by hand from the page or the sample ballot and stand in wa_kitsap.csv, with the place each
            was read; the counts are read from the pages (three votes of 2001 are scans and were typed in).
A measure with the same counts as one of that county and day in the state's file is left out here. Kitsap's few votes on measures of
Mason County districts (North Mason schools, fire districts) are left out too, because Mason County's part is missing before 2007.

One measure in two counties: only Auburn schools (King and Pierce, 2009), recognised by district, day and proposition number.
The law, the rules that turn words into a share needed, the turnout condition and how renewals are told are those of wa_sos; see there.
Before 6 November 2007 every school levy needed 60%. King and Pierce state the share needed for most of their measures.
Kitsap prints PASSED or FAILED on some pages of 1999-2007, used as the official result; other results are computed, except those the state
school office lists. A bare "Proposition No. 1" whose kind no source tells keeps an empty threshold and is rejected.
"""
from __future__ import annotations

import html
import re
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from . import wa_lists, wa_sos
from .common import save
from .wa_sos import KING, _guide_for, _number, _sides, government, king_guide, school_codes, settle, split, text, turnout_ratio

PIERCE, SNOHOMISH, KITSAP = wa_lists.PIERCE, wa_lists.SNOHOMISH, KING.parent / "wa_kitsap"
TABLE = Path(__file__).with_name("wa_kitsap.csv")
KING_FILES = """20080520_8ih8-hp62 20080819_5jc7-9665 20081104_7x99-befe 20090203_pg4p-fsqw 20090310_pccn-qvps 20090818_v3s3-gxuf 20091103_c34s-iuef
20100209_d4y4-sjx2 20100427_78i8-98rd 20100817_4h7u-3cfs 20101102_jet5-cigp 20110208_ycry-3r2f 20110426_xhwu-st2x 20110816_2ncr-4kkv 20111108_hgu2-qaye
20120214_6vxy-geiz 20120417_kt8p-gznb 20120807_puqn-qiix 20121106_u6ig-5qm8 20130212_96im-qsys 20130423_xqt5-mdmf 20130625_nxbm-wwb2 20130806_e537-zsyr
20131105_vrn2-xcr7 20140211_5k8z-4j5e 20140422_q52v-pcg7 20140805_fps8-w6vc 20141104_44iw-f49v 20150210_vuav-jn4q 20150428_qg8b-ssmp 20150804_pyps-tcwb
20151103_kncv-f6kh 20160209_fku3-m3bn 20160426_h7ha-u4dg 20160802_d9qg-mtfe""".split()
PIERCE_RESULTS = {"20071106": "2007_1474", "20080219": "2008_1404", "20080311": "2008_1440", "20080422": "2008_1392", "20080520": "2008_1421", "20080819": "2008_1401",
                  "20081104": "2008_1422", "20090203": "2009_1206", "20090310": "2009_1222", "20090428": "2009_1193", "20090818": "2009_1874", "20091103": "2009_1223"}


def king_rows() -> list[tuple]:
    """Precinct canvasses from the county's open data site, added up over precincts by the server."""
    out = []
    for name in KING_FILES:
        r = pd.read_csv(KING / "canvass" / f"{name}.csv", dtype=str).fillna("")
        race, what = r.columns[:2]
        r["votes"] = pd.to_numeric(r["votes"], errors="coerce").fillna(0)
        if "countergroup" in r and r["countergroup"].str.strip().str.lower().eq("total").any():
            r = r[r["countergroup"].str.strip().str.lower().eq("total")]
        r = r[~r[what].str.contains(r"Registered|Times|Blank|Over|Under|Write", case=False)]
        for k, v in r.groupby([race, what])["votes"].sum().reset_index().groupby(race):
            s = _sides([(text(a), int(b)) for a, b in zip(v[what], v["votes"])])
            if s:
                out.append((name[:8], "King", text(k), *s, f"King County dataset {name[9:]}"))
    return out


def _pdf_rows(f) -> list[tuple]:
    """(name, options) of every two-answer race in a results PDF: a name line, then one line per answer with its votes."""
    lines = subprocess.run(["pdftotext", "-layout", str(f), "-"], capture_output=True, text=True, check=True).stdout.split("\n")
    lines = [re.sub(r"\s+", " ", x).strip() for x in lines if x.strip()]
    out, name, opts = [], [], []
    for x in lines + ["end"]:
        m = re.match(r"((?:LEVY |BONDS? |FOR |AGAINST )?(?:YES|NO|APPROVED?|REJECT(?:ED)?|FOR|AGAINST|YES/APPROVED|NO/REJECTED)\b[^\d]*?) ([\d,]+) [\d.]+ ?%$", x, re.I)
        if m:
            opts.append((m.group(1), int(m.group(2).replace(",", ""))))
            continue
        if len(opts) == 2:
            out.append((" ".join(name), opts))
        if opts:
            name, opts = [], []
        if re.search(r"\d ?%$|^(Over|Under) ?Votes|^Total|Vote Count|^Page|^\d+/\d+|Votes Percent", x, re.I):
            name = [] if re.search(r"Votes", x) and not re.search("Vote Count", x) else name
        else:
            name = [x]
    return out


def pdf_rows() -> list[tuple]:
    out = []
    for day, n in PIERCE_RESULTS.items():
        for race, opts in _pdf_rows(PIERCE / "docs" / f"{n}.pdf"):
            s = _sides(opts)
            if s:
                out.append((day, "Pierce", race, *s, f"Pierce County document {n[5:]}"))
    for f in sorted((SNOHOMISH / "results").glob("*.pdf")):
        for race, opts in _pdf_rows(f):
            s = _sides(opts)
            if s:
                out.append((f.stem[:8], "Snohomish", race, *s, f"Snohomish County document {f.stem[9:]}"))
    return out


_WORD = r"(?:(?:LEVY|BONDS?)[ ,.\-]*|FREEHOLDERS |(?:Enlargement of the )?Port of [\w ]+?,? )?"
_COUNT = r"[ .\n]+(?:0 )?([\d,]+)\b(?:\s+[\d.]+ ?%?(?! ?\d*,))?(?:\s+[\d,]+\s+[\d.]+ ?%)?"
KITSAP_RX = re.compile(rf"(?im)^({_WORD}(?:YES|APPROVED?|FOR)\b[^\n\d%]{{0,60}}?){_COUNT}\s+(?:(PASSED|FAILED)\s+)?({_WORD}(?:NO|REJECT(?:ED)?|AGAINST)\b[^\n\d%]{{0,60}}?){_COUNT}")
KITSAP_SKIP = re.compile(r"(?i)\d+/\d+|vote count|percent(age)?$|votes$|votes percent|\d+ of \d+|choice|party|completed prec|passed$|failed$|election day voting|total$|top$|registered voters$")


def kitsap_page(f) -> tuple[str, list[tuple]]:
    """(the page as lines of text, [(name printed above, yes, no, yes answer, PASSED or FAILED where the page says so)])."""
    if f.suffix == ".pdf":
        t = subprocess.run(["pdftotext", "-layout", str(f), "-"], capture_output=True, text=True, check=True).stdout
    else:
        t = re.sub(r"(?s)<(script|style).*?</\1>", "", f.read_text(encoding="utf-8", errors="replace"))
        t = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?i)</(tr|p|div|h\d|table)>|<br\s*/?>", "\n", t)))
    t = "\n".join(x for x in (re.sub(r"\s+", " ", x).strip() for x in t.split("\n")) if x)
    t = re.sub(r"(?m)^(NO|REJECTED)\n(PASSED|FAILED) (.*)$", r"\1 \3\n\2", t, flags=re.I)                 # 2006: the stamp pushed the numbers down
    out = []
    for m in KITSAP_RX.finditer(t):
        name = []
        for x in reversed(t[:m.start()].split("\n")):
            if not x or KITSAP_SKIP.match(x):
                continue
            if "%" in x or re.match(r"(?i)(total|over ?votes|under ?votes|write|cast votes)", x) or len(name) == 3:
                break
            name.insert(0, x)
        after = re.match(r"\s*(?:[\d,]+\s+)?(?:Total [^\n]*)?\s*(PASSED|FAILED)", t[m.end():], re.I)
        mark = m.group(3) or (after.group(1) if after else "")
        out.append((" / ".join(name), int(m.group(2).replace(",", "")), int(m.group(5).replace(",", "")), m.group(1).strip(), mark.upper()))
    return t, out


def kitsap() -> pd.DataFrame:
    """Kitsap County's own results, September 1998 on, for the measures named in wa_kitsap.csv: the counts are read from the county's pages,
    the government and the kind of measure were read by hand from the page or, where the county keeps it, the sample ballot."""
    names = pd.read_csv(TABLE, dtype=str).fillna("")
    out = []
    for day, q in names.groupby("day"):
        f = next((KITSAP / "results").glob(f"{'20040213' if day == '20040203' else day}.*"))                  # the archive gives the day of the report
        _page, found = kitsap_page(f)
        for r in q.itertuples():
            if r.yes:
                y, n, answer, mark = int(r.yes), int(r.no), "Yes", r.official
            else:
                key, _s, nth = r.printed.partition("#")
                fit = [x for x in found if key.lower() in x[0].lower()] if key else [x for x in found if not x[0]]
                fit = [fit[int(nth) - 1]] if nth and len(fit) >= int(nth) else fit
                if len(fit) != 1:
                    raise ValueError(f"Kitsap {day}: {r.printed!r} fits {len(fit)} questions")
                _name, y, n, answer, mark = fit[0]
            out.append((day, "Kitsap", r.measure, y, n, answer, f"Kitsap County results {f.name}", mark, float(r.needed or "nan")))
    return pd.DataFrame(out, columns=["day", "county", "race", "yes", "no", "label", "ref", "mark", "known"])


def kitsap_turnout() -> dict:
    """The share of registered voters who voted, printed on each of the county's result pages (two scans typed in by hand)."""
    out = {("20010313", "kitsap"): 54.97, ("20010515", "kitsap"): 47.63}
    for f in sorted((KITSAP / "results").glob("*.*")):
        t = kitsap_page(f)[0]
        m = re.search(r"(?i)(?:ballots (?:cast|counted)[^\d]*(?:[\d,]+\s+)+|precinct turnout\s+[\d,]+\s+|turnout\s+|registered voters\s+\d+ of \d+ = )([\d.]+) ?%", t)
        if m:
            out[f.stem.replace("20040213", "20040203"), "kitsap"] = float(m.group(1))
    return out


NOT_LOCAL = re.compile(r"(?i)^(initiative|init\w* \d|inititative|referendum (measure|bill|\d)|engrossed|substitute|senate|house|s\.?j\.?r|h\.?j\.?r|e?shjr|state |sound transit|rtid|regional trans"
                       r"|i-\d|r-\d|precinct|president|advisory vote (no\. )?\d|amendment to the state|passed by the leg|prop\w* (by|to) (initiative|the)|ballot synopsis of recall)")
SPELL = [(r"^FPD ?#? ?(\d+)", r"Fire Protection District No. \1"), (r"^SD 3 ", "Puyallup School District No. 3 "), (r"^SD 10 ", "Tacoma School District No. 10 "), (r"^SD 19 ", "Carbonado Historical School District No. 19 "), (r"^SD 408 ", "Auburn School District No. 408 "),
         (r"^STWD CAMANO", "Stanwood Camano"), (r"^ARL LIB CAP FACILITY", "Arlington Library Capital Facility Area"),
         (r"^NORTH CO REG FIRE AUTHORITY", "North County Regional Fire Authority"), (r"^(DuPont|Eatonville|Edgewood|Fircrest|Lakewood|Orting|Puyallup|South Prairie|Tacoma) - ", r"City of \1 - "),
         (r"^Peninsula Metro Parks", "Peninsula Metropolitan Park District"), (r" - (Failed.*|Passed)$", ""), (r"^PTBA ANNEXATION", "Community Transit - Annexation to the public transportation benefit area"),
         (r"^Stanwood Camano prop", "Stanwood Camano SD prop"), (r"^FINN HILL PARK DST", "Finn Hill Park and Recreation District"), (r"^FIRE DST", "Fire District"), (r"\bDSTRICT\b", "District"),
         (r"^(North Highline South|Proposed North Highline Area)", r"City of Burien - \1"), (r"^(Panther Lake Annex)", r"City of Kent - \1"), (r"^(Finn Hill Kingsgate)", r"City of Kirkland - \1"),
         (r"^(HONEY CREEK|SUNSET EAST|Proposed Fairwood Annex|Proposed West Hill)", r"City of Renton - \1"), (r"^Proposed Fairwood Incorp", "City of Fairwood - Proposed Incorp"),
         (r"^(Proposition No\. 1 Sales and Use Tax for Criminal Justice)", r"King County \1"),
         (r"^(Transportation Benefit District No\. 1 Prop)", r"Burien \1")]                         # the page says that Burien created it


def rows() -> pd.DataFrame:
    """Every local measure in the counties' own files that the state's file lacks, one row per county."""
    r = pd.DataFrame(king_rows() + pdf_rows(), columns=["day", "county", "race", "yes", "no", "label", "ref"])
    r = pd.concat([r[~r["race"].str.contains(NOT_LOCAL)], kitsap()], ignore_index=True).fillna({"mark": ""})
    for a, b in SPELL:
        r["race"] = r["race"].str.replace(a, b, regex=True, flags=0 if a.startswith("^(DuPont") else re.I)
    bond = r["day"].eq("20080520") & r["race"].eq("Franklin Pierce School District No. 402")   # on the county's list as "general obligation bonds for $78,554,879", under a misprinted number
    r.loc[bond, "race"] += " General Obligation Bonds $78,554,879"
    klahanie = r["race"].str.contains("Klahanie")                                       # voted in 2014 on joining Issaquah, in 2015 on joining Sammamish
    r.loc[klahanie, "race"] = "City of " + r["day"].str[:4].map({"2014": "Issaquah", "2015": "Sammamish"}).fillna("") + " - " + r["race"]
    charter = r["race"].str.contains(r"^(?:Proposed )?Charter Amendment", case=False)
    r.loc[charter, "race"] = r["county"] + " County " + r["race"]
    s = wa_sos.county_rows()
    have = set(zip(s["day"], s["county"], s["yes"], s["no"])) | {(x["day"], x["county"], x["yes"], x["no"]) for x in wa_sos.ADDED}
    new = [(d, c, int(y), int(n)) not in have for d, c, y, n in zip(r["day"], r["county"], r["yes"], r["no"])]
    print("county rows:", r.groupby("county").size().to_dict(), "; not in the state's file:", r[new].groupby("county").size().to_dict())
    return r[new].reset_index(drop=True)


def king_pages(r: pd.DataFrame, king: dict, codes: dict) -> list:
    """King County's page for each of its measures: by names where they agree, else by government and label (Charter Amendment 1 is
    not Proposition 1), or by government alone where it asked one thing that day."""
    label = lambda t: (_number(t), next((w for w in ("charter", "initiative", "referendum", "advisory") if re.search(rf"(?i){w}.{{0,20}}(amend|measure|no\b|prop|vote|\d)", t)), ""))
    by_day, by_gov = {}, {}
    for k, rec in king.items():
        by_day.setdefault((rec["day"], "King"), []).append((k, rec))
        g = government(rec["Jurisdiction"], rec["MeasureName"], "", "King", codes)
        by_gov.setdefault((rec["day"], g[0], g[2]), []).append((label(rec["MeasureName"]), k))
    asked = r.groupby(["day", "gov_type", "gov_name"]).size()
    out = []
    for q in r.itertuples():
        k = _guide_for(q.day, None, q.race, "King", king, by_day) if q.county == "King" else None
        if q.county == "King" and not k and q.gov_type:
            pages = by_gov.get((q.day, q.gov_type, q.gov_name), [])
            fit = [i for n, i in pages if n == label(q.race)]
            fit = fit if len(fit) == 1 else [i for _n, i in pages if len(pages) == 1 == asked.get((q.day, q.gov_type, q.gov_name), 0)]
            k = fit[0] if fit else None
        out.append(k)
    return out


def measures() -> pd.DataFrame:
    """One row per measure: the counties' parts added up, King County's page and the lists of Pierce and Snohomish attached."""
    r = rows()
    o = wa_sos.ospi()
    codes = school_codes(o)
    parts = [(*x.split(" - ", 1), "") if c == "Kitsap" else split(x, "", c, {}) for x, c in zip(r["race"], r["county"])]
    r["name"], r["short"], r["cat"] = zip(*parts)
    r["gov_type"], r["district_kind"], r["gov_name"], r["school"], r["home"] = zip(*[government(n, t, "", c, codes) for n, t, c in zip(r["name"], r["short"], r["county"])])
    king = king_guide()
    page = [king.get(k) for k in king_pages(r, king, codes)]
    r["body"] = [p["BallotTitle"] if p else "" for p in page]
    r["short"] = [" ".join(dict.fromkeys([s, p["MeasureName"]])).strip() if p else s for s, p in zip(r["short"], page)]
    r["need"] = [p["need"] if p else np.nan for p in page]
    r["least_votes"], r["least_yes"] = zip(*[p["least"] if p else (np.nan, np.nan) for p in page])
    r["need_from"] = np.where(r["need"].notna(), "King County's own statement", np.where(r["known"].notna(), "how Kitsap County printed it", ""))
    r["need"] = r["need"].fillna(r["known"])
    r["prop"] = [_number(x) or "" for x in r["race"]]
    out = []
    for (day, _t, gov, _s, _p), x in r.groupby(["day", r["gov_type"].fillna(""), "gov_name", r["school"].fillna(""), "prop"], sort=False):
        same = x["county"].nunique() == len(x) > 1                                     # one part in each of two or three counties
        for y in [x] if same else [x.loc[[i]] for i in x.index]:
            y = y.sort_values(["need", "yes"], ascending=False, na_position="last")
            lead = y.iloc[0].to_dict()
            lead.update(yes=int(y["yes"].sum()), no=int(y["no"].sum()), counties=" / ".join(y["county"]), n=len(y), ref="; ".join(y["ref"]))
            if len(y) > 1:
                print("added up:", day, gov, list(zip(y["county"], y["race"].str[:40], y["yes"], y["no"])))
            out.append(lead)
    m = pd.DataFrame(out).sort_values(["day", "county", "race"], kind="stable").reset_index(drop=True)
    m["county"] = [f"{wa_sos.COUNTIES[int(s[:2]) - 1]}" if isinstance(s, str) else h for s, h in zip(m["school"], m["home"])]
    m["votes"], m["share"], m["said"], m["num"] = m["yes"] + m["no"], 100 * m["yes"] / (m["yes"] + m["no"]), "", None
    _ids, turnout = wa_sos.page_facts()
    m["turnout"] = turnout_ratio(m["day"], m["county"], turnout | kitsap_turnout())
    m = wa_sos.school_record(wa_sos.from_lists(m, codes), o)
    stamped = m["mark"].isin(["PASSED", "FAILED"])                                       # Kitsap printed the outcome on some of its pages
    m.loc[stamped, "o_won"] = m.loc[stamped, "mark"].eq("PASSED")
    return m


def together(source: str, state: pd.DataFrame | None = None) -> pd.DataFrame:
    """The settled measures of one of the two Washington tables. Both are settled in one go, because a government's earlier votes, which
    decide whether a levy is a renewal, may stand in the other table: King County's from 2008 to 2016 are here, its later ones there."""
    state = wa_sos.measures() if state is None else state
    m = pd.concat([state.assign(table="wa_sos"), measures().assign(table="wa_counties")], ignore_index=True)
    m = wa_sos.turnout_test(settle(m))
    m["again"] = wa_sos.repeated(m)
    return m[m["table"].eq(source)].reset_index(drop=True)


PART_ONLY = [("20080219", "Valley Regional Fire Authority"), ("20080219", "Stanwood-Camano School District"), ("20080311", "Auburn School District")]


def load() -> pd.DataFrame:
    """Three votes are left out because half or more of the voters live in a county (King, Island) whose results of that day are not to be had."""
    m = together("wa_counties")
    part = pd.Series(list(zip(m["day"], m["gov_name"]))).isin(PART_ONLY)
    print("left out because a county's votes are missing:", int(part.sum()))
    return wa_sos.output(m[~part].reset_index(drop=True), "wa_counties")


def fetch() -> None:
    from . import wa_fetch
    wa_fetch.counties()


if __name__ == "__main__":
    save("wa_counties", load(), public=True)
