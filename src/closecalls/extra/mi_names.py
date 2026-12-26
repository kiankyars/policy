"""Michigan: which government asked a question and what it asked, read from the label on the ballot and the ballot's own words.

Used by mi_counties.py. place() looks for a name that stands in the list of governments (geo.py) next to a word that says
what it is ("Township of Oxford", "Oxford Twp", "Oxford Community Schools"). It never guesses a spelling.

What counts as what
  special districts   district libraries, community colleges, intermediate (county-wide) school districts and authorities for fire, buses, parks,
                      the zoo and the art museum. A city, township or county that levies for a library is that city, township or county.
  bond                borrowing, whatever tax pays it back
  levy_limit_override a vote to lift the rate again that the Headlee amendment had pushed down (Mich. Const. art. IX, sec. 31), or to raise a
                      "limiting rate"
  property_tax        every other millage, sinking funds included. A special assessment is other_tax.
  renewal             a renewal or a replacement at any rate, also one that asks for a little more or restores the Headlee cut in the same question
  new                 "additional", "new", "increase", and a restoration of the Headlee cut that stands alone
"""
from __future__ import annotations

import re
from functools import lru_cache
from typing import NamedTuple

from ..geo import _index, load_govs, norm, school_key
from ..purpose import lowers_tax, purpose_from_text, renewal_from_text


class Place(NamedTuple):
    name: str
    gov_type: str
    kind: str = ""                        # for special districts
    county: str = ""                      # the home county, where the list of governments says so


_ = re.IGNORECASE
WORDS = {"ST": "SAINT", "MT": "MOUNT", "TWP": "TOWNSHIP", "TWSP": "TOWNSHIP", "TOWNHIP": "TOWNSHIP", "TOWNSIP": "TOWNSHIP", "CHTR": "CHARTER", "CTY": "COUNTY", "HTS": "HEIGHTS",
         "VLG": "VILLAGE", "SCH": "SCHOOL", "SCHS": "SCHOOLS", "DIST": "DISTRICT", "COMM": "COMMUNITY", "PUB": "PUBLIC", "CO": "COUNTY"}


def plain(text) -> str:
    s = str(text).upper().replace("&", " AND ")
    s = re.sub(r"['’`]", "", s)
    s = re.sub(r"[^A-Z0-9.]+", " ", s)
    s = re.sub(r"\.(?!\d)|(?<!\d)\.(?=\D)", " ", s)
    return " ".join(WORDS.get(w, w) for w in s.split())


@lru_cache(maxsize=1)
def towns() -> dict[tuple[str, str], set[str]]:
    """{(city, village or township, name): counties}"""
    g = load_govs()
    out: dict[tuple[str, str], set[str]] = {}
    for r in g[g["state"].eq("MI") & g["kind"].isin(["municipality", "township"])].itertuples():
        what = "township" if r.kind == "township" else r.descriptor.lower()
        name = re.sub(r"^(CHARTER TOWNSHIP|TOWNSHIP|CITY|VILLAGE) OF (THE )?(CITY OF THE )?(VILLAGE OF )?", "", norm(r.name))
        out.setdefault((what, name), set()).add(norm(r.county))
    return out


@lru_cache(maxsize=1)
def counties() -> set[str]:
    g = load_govs()
    return {re.sub(r"^COUNTY OF | COUNTY$", "", norm(n)) for n in g[g["state"].eq("MI") & g["kind"].eq("county")]["name"]}


NICK = {"ORCHARD LAKE": "ORCHARD LAKE VILLAGE", "VILLAGE OF CLARKSTON": "CLARKSTON", "SHELBY TOWNSHIP": "SHELBY", "GROSSE POINTE SHORES A MICHIGAN CITY": "GROSSE POINTE SHORES",
        "AUSABLE": "AU SABLE", "CASCADE CHARTER": "CASCADE", "PLAINFIELD CHARTER": "PLAINFIELD", "KALAMAZOO CHARTER": "KALAMAZOO", "OSHTEMO CHARTER": "OSHTEMO"}


def _known(what: str, words: list[str], county: str, front: bool) -> tuple[str, str] | None:
    """The longest name of that kind at the front (or the end) of the words: first in this county, then anywhere in the state."""
    book = towns()
    for near in (True, False):
        for n in range(min(len(words), 4), 0, -1):
            name = " ".join(words[:n] if front else words[-n:])
            name = NICK.get(name, name)
            home = book.get((what, name))
            if home and (county in home if near else len(home) == 1 or not county):
                return name, county if county in home else sorted(home)[0]
    return None


def _town(s: str, county: str) -> tuple[int, str, str, str] | None:
    """(position, kind, name, county) of the first city, village or township named with its kind."""
    found = []
    for m in re.finditer(r"\b(?:CHARTER )?(TOWNSHIP|CITY|VILLAGE) (?:OF|OD) (?:THE )?(?:(?:CITY|VILLAGE) OF )?", s):
        k = _known(m[1].lower(), s[m.end():].split()[:5], county, True) or (m[1] == "VILLAGE" and _known("city", s[m.end():].split()[:5], county, True))
        if k:
            found.append((m.start(), "city" if m[1] == "VILLAGE" and ("village", k[0]) not in towns() else m[1].lower(), *k))
    for m in re.finditer(r"\b(?:CHARTER )?(TOWNSHIP|CITY|VILLAGE)\b(?! (?:OF|OD) )", s):
        for what, words in ((m[1].lower(), s[:m.start()].split()[-5:]), ("city", s[:m.end()].split()[-5:]), ("village", s[:m.end()].split()[-5:])):
            k = _known(what, words, county, False)
            if k:
                found.append((m.start(), what, *k))
                break
    return min(found) if found else None


GENERIC = {"HIGH", "ALL", "BUILDING AND SITE", "MIDDLE", "COMMUNITY", "AREA", "PUBLIC", "CONSOLIDATED", "CITY", "CENTRAL", "UNION", "LOCAL"}


def _school(s: str, county: str) -> tuple[int, str, str] | None:
    """(position, name as printed, county) of the first school district whose name is on the list."""
    book = _index("MI", "school_district")
    found = []
    for m in re.finditer(r"\b(?:SCHOOL DISTRICTS?|PUBLIC SCHOOLS) (?:OF|FOR) (?:THE )?(CITY|TOWNSHIP|VILLAGE) OF ((?:\w+ ?){1,4})", s):
        words = m[2].split()
        for n in range(len(words), 0, -1):
            name = " ".join(words[:n])
            if school_key(name + " CITY SCHOOLS")[0] in book:
                found.append((m.start(), f"SCHOOL DISTRICT OF THE CITY OF {name}", ""))
                break
    for m in re.finditer(r"\bSCHOOLS?(?: (?:DISTRICTS?|SYSTEM))*(?: (?:NO |NUMBER )?\d+)?\b|\bACADEMY SCHOOLS\b", s):
        words = s[:m.end()].split()
        tail = len(m[0].split())
        for n in range(min(len(words), tail + 7), tail, -1):
            name = " ".join(words[-n:])
            core = school_key(name)[0]
            here = [c for c in book.get(core, []) if county in c[3]]
            if len(core) > 2 and core not in GENERIC and (here or core in book and (n > tail + 1 or len(core) > 5)):
                found.append((m.start() - len(" ".join(words[-n:-tail])), re.sub(r"^(THE|OF|FOR|AND|IN|SHALL) ", "", name), county if here else ""))
                break
    return min(found) if found else None


SPECIAL = [("intermediate_school", r"INTERMEDIATE SCHOOLS?|\bISDS?\b|\bRE?ESA\b|\bRESD\b|\bESD\b|REGIONAL ED?UCATIONAL? SERVICES?|EDUCATION(AL)? SERVICES?\b( (AGENCY|DISTRICT))?|NORTHWEST EDUCATION|LEWIS CASS|HERITAGE SOUTHWEST"),
           ("community_college", r"\bCOLLEGE\b"),
           ("library", r"(DISTRICT|AREA|COMMUNITY|REGIONAL) LIBRARY|LIBRARY DISTRICT|LIBRARY AUTHORITY"),
           ("other", r"ART INSTITUTE|ZOOLOGICAL|HISTORICAL MUSEUM AUTHORITY"),
           ("transit", r"(TRANSIT|TRANSPORTATION|BUS|AIRPORT) AUTHORITY|HARBOR TRANSIT|INTERURBAN|TRANSIT PARTNERSHIP|MACATAWA AREA EXPRESS|REGIONAL TRANSIT|THE RAPID|\bSMART\b|\bNOTA\b"),
           ("ambulance", r"(AMBULANCE|EMS|EMERGENCY MEDICAL SERVICES?) (AUTHORITY|DISTRICT)"),
           ("fire", r"(FIRE|EMERGENCY SERVICES?|PUBLIC SAFETY|FIRE RESCUE|FIRE DEPARTMENT|FIRE AND RESCUE|REGIONAL SERVICES) (AUTHORITY|DISTRICT)|SMORSA|FIRE DEPT AUTHORITY"),
           ("park", r"(RECREATION|RECREATIONAL|PARKS?|CONSERVATION|AQUATIC CENTER|COMMUNITY CENTER) (AUTHORITY|DISTRICT)|METROPOLITAN DISTRICT"),
           ("hospital", r"HOSPITAL (AUTHORITY|DISTRICT)|HEALTH (AUTHORITY|DISTRICT)"),
           ("cemetery", r"CEMETERY (AUTHORITY|DISTRICT)")]


BEFORE = re.compile(r".*\b(PROPOSALS?|PROPOSITION|MILLAGES?|RENEWAL|REQUEST|BONDS?|TAX|LEVY|OPERATING|SUPPORT|SHALL|FUNDING|RESTORATION|REPLACEMENT|QUESTION|FOR|TO|BY|AS|MEMBER IN|[IVX]+|[A-Z]|\d+)\b( OF)?( THE)? ")


def _special_name(s: str, m: re.Match) -> str:
    """The district's name: the words before the match, back to the last word that belongs to the question, and "Authority" where it follows."""
    end = re.match(r"( EXPRESS)?( \w+)? (AUTHORITY|DISTRICT|AGENCY)\b", s[m.end():])
    front = s[: m.end() + (end.end() if end else 0)]
    name = BEFORE.sub("", front[: m.start()]) + front[m.start():]
    return neat(re.sub(r"^(OF|THE|AND|FOR|IN|A) ", "", name).strip())


MEMBER = re.compile(r"(PROPOSAL \w+ |MILLAGE )?((CHARTER )?(CITY|TOWNSHIP|VILLAGE) OF|(\w+ ){1,3}TOWNSHIP) ")


def place(text, county: str) -> Place | None:
    """The government named in the text. `county` is the county whose report it stands in."""
    s, here = plain(text), norm(county)
    town = _town(s, here)
    if not (town and MEMBER.match(s)):              # "Lincoln Township ... Airport Authority" asks the voters of the township
        for kind, rx in SPECIAL:
            m = re.search(rx, s)
            if m:
                return Place(_special_name(s, m), "special_district", kind, county)
    school = _school(s, here)
    if school and (not town or school[0] <= town[0] or re.match(r"SCHOOL", s[school[0]:])):
        return Place(neat(school[1]), "school_district", "", neat(school[2]))
    if town:
        return Place(neat(town[2]), "township" if town[1] == "township" else "municipality", "", neat(town[3]))
    m = re.search(r"\b(?:COUNTY OF (\w+(?: \w+)?)|(\w+ )?(\w+) COUNTY\b|COUNTY ?WIDE)", s)
    if m:
        for name in (m[1], (m[1] or "").split(" ")[0], (m[2] or "") + (m[3] or ""), m[3]):
            if name in counties():
                return Place(neat(name), "county", "", neat(name))
        return Place(county, "county", "", county)
    return None


def bare(text, county: str, kinds: tuple[str, ...] = ("city", "village", "township")) -> Place | None:
    """A name that stands alone, as in "Charter Amendment - Novi": the first of these kinds that has it in this county."""
    s, here = plain(text), norm(county)
    s = NICK.get(s, s)
    for what in kinds:
        if here in towns().get((what, s), ()):
            return Place(neat(s), "township" if what == "township" else "municipality", "", county)
    return None


def at_the_edge(text, county: str) -> Place | None:
    """A name without its kind at the start or end of a label ("Warren Charter Amendment"), if only one government of the county has it."""
    words, here = plain(text).split(), norm(county)
    for n in range(min(4, len(words)), 0, -1):
        for name in (" ".join(words[:n]), " ".join(words[-n:])):
            kinds = [k for k in ("city", "village", "township") if here in towns().get((k, name), ())]
            if len(kinds) == 1:
                return bare(name, county, tuple(kinds))
    return None


def neat(name: str) -> str:
    s = re.sub(r"\bMc([a-z])", lambda m: "Mc" + m[1].upper(), name.title())
    for a, b in (("Lanse ", "L'Anse "), ("Lanse", "L'Anse"), ("Sainte ", "Ste. "), ("Saint ", "St. "), ("Ausable", "Au Sable"), (" Of ", " of "), (" The ", " the "), (" And ", " and ")):
        s = s.replace(a, b)
    return s


# ------------------------------------------------------------------ what was asked
MONEY = re.compile(r"\bmill(s|age|ages)?\b|\bmils\b|\bmilage\b|\blev(y|ied)\b|\btax(es|ation)?\b(?! (rate )?(collect|roll|bill|abate|increment|capture))|sinking fund|\d mill", _)
OVERRIDE = re.compile(r"headlee|override|limiting rate|restor\w* .{0,40}charter|charter .{0,40}restor", _)
RESTORED = re.compile(r"millage restoration|rest?oration of .{0,20}millage|restore (authorized )?operating millage", _)       # some of these renew the tax too; their words say so
RESTORES = re.compile(r"this millage is to restore millage lost", _)              # printed with a school's tax: only the part that the constitution's limit has cut off
KINDS = [("cannabis", r"mari[hj]uana|cannabis"), ("alcohol", r"liquor|alcohol|\bbeer\b|\bwine\b|spirits|intoxicat"),
         ("land_use", r"zoning|rezon|\bannex|land use|planned (unit )?development|wind (energy|turbine)|solar (energy|farm)|master plan|overlay district|condominium"),
         ("governance", r"charter|trustee|council|clerk|treasurer|mayor|manager|\bterms?\b|election|incorporat|\bwards?\b|appoint|residency|compensation|commission|withdraw|consolidat|\bmerg|dissol|"
                        r"\bboard\b|chapter|section|article|amend|officer|petition|referend|vacanc|name change|member")]
NAMES = re.compile(r"\bcharter (?=township|twp)|\bconsolidated (?=(community |area )?schools?)|\bvillage\b", _)       # words of the kinds above that belong to a name
ACT = re.compile(r"(michigan )?(regulation and )?taxation of mari[hj]uana act", _)
NOT_A_TAX = re.compile(r"\b(sale|sell|sold|vacat\w*|transfer|lease|ban|prohibit|establish\w*|ordinance|agreement|contract|merg\w*|names?|purchase|fluorid\w*|exchange|dispos\w*|easement|convey\w*|"
                       r"members?|board|close|closing|allow|permit|elected|abolish|snowmobiles?)\b", _)
SERVICES = ("public_safety", "parks_culture", "roads", "health", "water_sewer")
FUNDS = re.compile(r"\boperating\b|\bfunding\b|\bmsu exten|\bolder (persons|citizens?)\b|historical society|\bveterans|medical care facility", _)
NEW = re.compile(r"\b(additional|add'l|new(?! (baltimore|buffalo|era|haven|lothrop)\b)|increase[ds]?(?! (of )?(the )?(tax )?limit)|increasing)\b", _)
OLD = re.compile(r"\bre-?new(al|als|ed|ing)?\b|\brenwal\b|\breplace(ment|d)?\b|\bcontinu(e|ed|ation|ing)\b|\bre-?authori[sz]\w*|\bextension|\bextend|\breset\b|\bexpir(ed|ing)|\bexisting\b(?! infrastructure)", _)
THINGS = re.compile(r"\b(dam|repair|equipment) (and )?replacement\b|\breplacement fire \w+ tanker\b", _)       # a new dam or a new fire truck, not a new tax in place of an old one
MSU = re.compile(r"\b(msu|michigan state( university)?|cooperative) exten[st]ion", _)       # the county office for farms and 4-H clubs, not a longer tax
OLD_IN_WORDS = re.compile(r"\brenew(al|ed|ing)?\b(?! (energy|resource))|\breplac(e|ed|ement|ing)\b.{0,80}(mill|tax|lev|expir|author)|\bre-?authori[sz]|previous(ly)?[ -](voted|approved|authorized)|"
                          r"\bcontinu(e|ed|ation|ing) (to (levy|be levied)|levying|of (the )?[\w. ]{0,30}(mill|levy|tax)|the (levy|mill))|\bexpir(es|ed)\b|\bexpiring\b(?! (in |december )?\d{4})", _)
# "Shall the limitation be increased by 1 mill" is the legal phrase for every millage, an old one too, and says nothing.
NEW_IN_WORDS = re.compile(r"\bnew,? ([\w.-]+ ){0,5}(mill|millage|tax|taxes|levy|authorization)\b|\badditional,? ([\w.-]+ ){0,5}(mills?|millage|tax|taxes|levy)\b|\b(millage|levy|tax|mills)\b[^.;?]{0,60}\bis (a |an )?(new|additional)\b|"
                          r"\bincrease in (the )?(millage|tax rate)|\b(millage|tax rate) increase", _)


def parted(label: str, words: str) -> tuple[str, str]:
    """Words that are too short for a question are a longer label."""
    return (f"{label} {words}", "") if words and len(words) < 160 else (label, words)


def mechanism(label: str, words: str = "", who: Place | None = None) -> str:
    """The kind of question. The label decides where it says enough; else the ballot's words. The name of a town says nothing ("Oak Park")."""
    label, words = parted(label, words)
    label, words = (NAMES.sub("", ACT.sub("marihuana act", s)) for s in (label, words))
    if re.search(r"\bbond(s|ing|ed)?\b", label, _):
        return "bond"
    if re.search(r"income tax", label, _):
        return "income_tax"
    if re.search(r"special assessment|\bassessment\b|surcharge|utility (users )?tax", label, _) and not re.search(r"\bmill(s|age)\b", label, _):
        return "other_tax"
    if (OVERRIDE.search(label) or RESTORES.search(words) or (RESTORED.search(label) and not OLD_IN_WORDS.search(words))) and not OLD.search(label):
        return "levy_limit_override"
    if MONEY.search(label):
        return "property_tax"
    if re.search(r"\bborrow\b.{0,200}bonds?\b|issue .{0,80}bonds?\b|bonds? (be issued|in (the|an) (principal |aggregate )?(sum|amount))", words, _):
        return "bond"
    if re.search(r"income tax", words[:300], _):
        return "income_tax"
    if re.search(r"surcharge|special assessment", words[:300], _):
        return "other_tax"
    if re.search(r"\d ?mills?\b|\bmillage\b|(levy|impose)\w* (of )?(a |an )?([\w-]+ )?tax|tax (rate )?limitation|ad valorem tax", words, _) and not re.search(r"cannabis|mari[hj]uana", label + words[:200], _):
        return "levy_limit_override" if re.search(r"headlee.{0,30}overrid|overrid.{0,30}headlee|limiting rate", words, _) else "property_tax"
    for s in (label, words):
        for kind, rx in KINDS[:3] if s is label else KINDS:
            if re.search(rx, s, _):
                return kind
    if not words and re.search(r"\brenewal\b", label, _) and not re.search(r"franchise|lease|contract|agreement|licen[sc]e|ordinance", label, _):
        return "property_tax"
    town = re.escape(who.name) if who and who.gov_type != "special_district" else "$"
    if not words and (purpose_from_text(re.sub(town, " ", label, flags=_)) in SERVICES or FUNDS.search(label)) and not NOT_A_TAX.search(label) and not re.search(KINDS[3][1], label, _):
        return "property_tax"                       # "10-02 Police Protection - Addison Township", "Keeler Township Operating Proposal"
    return "governance" if re.search(KINDS[3][1], label, _) else "other"


def renewal(label: str, words: str, kind: str) -> str:
    """New money or a tax that people already pay."""
    label, words = (MSU.sub(" ", s) for s in parted(label, words))
    label = THINGS.sub(" ", label)
    if kind == "bond":
        return renewal_from_text(label, "new") if re.search(r"refund|refinanc", label, _) else "new"
    if OLD.search(label):
        return "renewal"
    if NEW.search(label) or kind == "levy_limit_override":
        return "new"
    if OLD_IN_WORDS.search(words):
        return "renewal"
    return "new" if NEW_IN_WORDS.search(words) or re.search(r"\brestor", label, _) else "unknown"


def purpose(label: str, words: str, who: Place, kind: str) -> str:
    if who.gov_type == "school_district" or who.kind in ("intermediate_school", "community_college"):
        return "parks_culture" if re.search(r"recreation|playgrounds|\blibrary\b|swimming", label, _) else "schools"
    fixed = {"library": "parks_culture", "fire": "public_safety", "ambulance": "public_safety", "transit": "roads", "park": "parks_culture", "hospital": "health"}.get(who.kind)
    if fixed:
        return fixed
    name = re.escape(who.name)
    skip = rf"\b((charter )?township|city|village|county) of (the )?(city of |village of )?{name}\b|\b{name}( (charter )?(township|twp\.?|village|city|county))?\b|public (acts?|hearings?)\b[^.;]{{0,40}}|state of michigan|county of \w+"
    for s in (label, words):
        s = MSU.sub(" ", re.sub(skip, " ", s, flags=_))
        if re.search(r"\broad patrol|\bals\b|advanced life support", s, _):
            return "public_safety"
        if re.search(r"\bbike|bicycle|\bpath(way)?s?\b|non-?motorized|\bdust\b|\bbrine\b", s, _):        # brine is sprayed on gravel roads against dust
            return "roads"
        got = purpose_from_text(s)
        if got != "unknown":
            return got
        if re.search(r"\boperat(ing|ion|ions)\b|\ballocated\b", s, _) and kind in ("property_tax", "levy_limit_override"):
            return "general"
    return "unknown"


def amount(label: str, words: str, kind: str) -> tuple[float | None, str | None]:
    """The rate in mills or the sum to borrow, where the ballot names just one."""
    text = f"{label} . {words}"
    if kind == "bond":
        m = re.search(r"\$ ?(\d[\d,]*(?:\.\d+)?)( million)?", text, _)
        value = float(m[1].replace(",", "")) * (1e6 if m[2] else 1) if m else 0
        return (value, "principal") if value >= 10_000 else (None, None)
    if kind in ("property_tax", "levy_limit_override"):
        rates = {float(x) for x in re.findall(r"(?<![\d.,])(\d{0,2}\.?\d+) ?(?:additional |new )?mills?\b", text, _) if 0 < float(x) <= 30}
        if len(rates) == 1:
            return rates.pop(), "rate_mills"
    return None, None


def asks_less(label: str, words: str) -> bool:
    return lowers_tax(label) or lowers_tax(words)
