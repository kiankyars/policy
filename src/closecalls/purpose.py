"""What a measure is for, read from its own words. One rulebook for every state."""
from __future__ import annotations

import re

import pandas as pd

_RULES = {
    "public_safety": r"\bpolic(e|ing)\b|\bfirem[ae]n|fire ?(fight|truck|engine|station|dep|dist|prot|service|equip|apparatus|levy|house|"
                     r"rescue|hall|chief|pumper|tanker|alarm|code|bond|vehicle|personnel|and|&|/|,)|\bfire\b|ambulance|\bems\b|\bemt|"
                     r"emergency (medical|service|response|communication|dispatch|operations|vehicle|management|equipment)|paramedic|\bjail|"
                     r"detention|correction(s|al)|\b911\b|e-?911|sheriff|public safety|\brescue|law enforcement|crime|justice (center|facility)|"
                     r"criminal justice|cruiser|dispatch|patrol|ladder truck|pumper|juvenile (court|justice|detention)|courthouse|\bcourts?\b|"
                     r"district attorney|prosecut",
    "schools": r"school|classroom|gymnas|vocational|kindergar|\bpre-?k\b|\bisd\b|\bcisd\b|\bjr\.? high|\belem\b|elementary|technical high|\bsch\b",
    "schools_weak": r"\beduc|\bstudent|\bteacher|\bcollege|university",
    "water_sewer": r"\bwater\b|water(works|line|main|shed|front|way)|waste ?water|sewer|sewage|septic|drain(age|s)?\b|storm ?water|flood|levees?\b|"
                   r"\bdams?\b|landfill|solid waste|\btrash|refuse|recycl|garbage|rubbish|transfer station|irrigation|hydrant|dredg|"
                   r"sanit(ary|ation)|waste (collection|disposal|removal|management|treatment)|hazardous waste|(pump(ing)?|lift) station|"
                   r"treatment plant|\bwells?\b (and|or|house)",
    "roads": r"\broads?\b|roadway|roadwork|\bstreets?\b|street(light|scape)|highway|\bbridges?\b|sidewalk|\bpav(e|ing|ement)|"
             r"\btransport|transit\b|traffic|\bbus(es)?\b|\brail\b|\bparking|pothole|culvert|\bsnow|\bplow|\bplough|boulevard|\blanes?\b|"
             r"\bavenue|arterial|intersection|thoroughfare|dump truck|\bdpw\b|public works|sander\b|\bblack ?top|asphalt|curb",
    "parks_culture": r"\bparks?\b|parkland|recreation|playground|\btrails?\b|open[- ]space|conservation|librar|museum|\barts?\b|cultur|"
                     r"swimming|\bpools?\b|aquatic|ball ?field|athletic (field|facilit)|sports (complex|field|facilit|park)|turf|soccer|golf|\bzoo\b|"
                     r"histori|(community|civic|activity|youth|nature) cent(er|re)|amphitheat|theat(er|re)\b|\barena\b|boathouse|farmland|"
                     r"agricultural (land|pres)|land bank|\bbeach(es)?\b|greenway|greenbelt|land (acqui|purchase|pres)|acqui\w+ (of )?land|habitat|"
                     r"skating|ice rink|stadium|\bband\b|green ?space|community preservation|(environmentally|ecologically) (sensitive|endangered)|"
                     r"sensitive lands?|natural (areas?|lands?|resources?)|\beasements?\b|\bforest (preserve|land)|wildlife",
    "health": r"hospital|\bhealth(?! (insurance|benefit|care (cost|premium)))|\bnursing|\bnurse|\bmental|\bsenior|\belder|council on aging|\bcoa\b|"
              r"\baging\b|\baged\b|veteran|human service|social service|disabilit|children.?s? services|addiction|"
              r"drug (abuse|treatment)|\bclinic\b|child(ren)? (and|&) family|medical (center|service|facilit)|public welfare",
    "other": r"\bairport|aviation|economic (and industrial )?development|industrial (development|site)|affordable housing|\bhousing\b|cemeter|"
             r"animal (shelter|control|service)|dog (warden|pound)|broadband|fiber optic|tourism|convention cent|mosquito|weed control|"
             r"county fair|fairground|extension service|\bgas (system|line)|electric (system|utilit|plant)",
}
# Words that name no service: the common purse, money for running costs, and the government's own building.
_PURSE = r"(town|city|village|municipal|balance the) budget|omnibus|essential services|any (lawful|legal|public|municipal|corporate) purpose|general (fund|government(al)?|municipal|(city|town|county) (service|purpose|government)|purposes?|revenue|budget)\b(?! bond)|unrestricted"
_ACCOUNTING = (r"general (operating|expense)|operating (budget|expens|cost|levy|override|purpose)|current (operating )?expense|\bpension|retirement|employee benefit|(health|liability|unemployment) insurance|\bsalar|stabiliz|"
               r"municipal (service|purpose)|county budget|(town|city|village|county|municipal) (services|government|operations|departments?)")
_SEAT = r"(town|city|village|county|municipal|parish|borough|township) (hall|offices?|buildings?)\b|administration building|government (center|building)"
_COMPILED = {k: re.compile(v, re.I) for k, v in _RULES.items()}
_PURSE, _ACCOUNTING, _SEAT = (re.compile(rx, re.I) for rx in (_PURSE, _ACCOUNTING, _SEAT))
# Phrases whose words mislead, and what they stand for.
_MEANS = [(re.compile(a, re.I), b) for a, b in [
    # an address: "123 Main Street", but not "$2,400,000 for the Road Program" or "2013 through 2017 road work"
    (r"(?<![\d,.$])\b\d{1,5}[a-z]?(-\d+)? ((?!(for|the|of|to|and|in|on|through|years?|mills?|miles?|new|town|county|city|local|public|state)\b)[a-z][\w.]* ){1,3}?"
     r"(street|st|road|rd|avenue|ave|lane|ln|drive|dr|highway|hwy|boulevard|blvd)\b\.?", " site "),
    (r"\b(school|college|university|church|library|park|bridge|water) ?(house)? (street|st|road|rd|avenue|ave|lane|ln|hill road)\b\.?", " street "),
    # a place name in front of a service: "Hargetts Cross Roads Fire District"
    (r"\b(cross ?roads?|road|street|avenue|bridge|park|creek|lake|water) (?=(rural |volunteer |county )?(fire|rescue|ambulance|library) (dep|dist|station|comp|prot))", " "),
    (r"\b(old|former) ([\w.']+ ){0,3}school ?(house|building|property|site|land)\b", " site "),
    (r"\bpolice jur(y|ies|ors?)\b|\bwaterproof(ing)?\b|\bparks? and wildlife\b", " "),
    (r"\b(tennis|basketball|pickle ?ball|volleyball|racquet\w*|handball|sports?) courts?\b|\b(water|splash|skate|dog) ?park\b", " recreation "),
    (r"\bpark (and|&|n) ride\b", " transit "),
    (r"\b(veterans?|veteran's|veterans'|memorial|senior|hospital|water\w*|railroad|bridge|street|school) (memorial )?park\b", " park "),
    (r"\b(industrial|business|commerce|office|research|technology|mobile home|trailer|rv) parks?\b", " industrial site "),
    (r"\b(city|town|village|borough|township) of ((?!for|to|the|and|shall|in|be)[\w.'-]+ )?[\w.'-]+ (park|bridge|beach|college|water)\b", " the town "),
]]
_LIST = re.compile(r"\b(including|include[sd]?|such as|consisting of|together with|along with|as well as|e\.g\.)\b", re.I)
_TAX = r"(tax(es)?|surtax|lev(y|ies)|millage|mills?|override|assessment|surcharge)"
_EXT = r"\bexten(d|ds|ding|sion of)\b"
_NOW = r"(existing|current(ly)?|already|previously|voter.approved)"
# "Extending streets" builds, "extending the tax" renews.
_RENEW = re.compile(
    r"\brenew(?!able)|\bcontinu(e|ing|ation|ed)\b(?! (education|providing))|\bre-?authori[sz](?!ed by (the )?voters)|\brededicat|"
    r"\bre-?(enact|impos|establish|new)(?!able)|\breplace(ment)?\)? (levy|tax|of (the |an? )?(existing|expiring))|expiring|"
    r"(scheduled|set|due|about) to (expire|end|sunset)|(expiration|termination) of (the |an? |its |such )?(existing|current|present)|"
    + _EXT + r" ([\w.%/$'’()-]+ ){0,10}(" + _TAX + r"|measure)\b|" + _EXT + r"[^.;?]{0,60}\b" + _NOW + r"\b[^;?]{0,90}\b(" + _TAX + r"|measure)\b|"
    + _EXT + r" (its |the )?voter.approved|" + _EXT + r",? (until|in perpetuity)|(extend\w*|eliminat\w+|remov\w+) the .?sunset|"
    + _TAX + r" extension|(tax|levy|millage|ordinance)\b[^;?]{0,80}(?<!to )(?<!unless )\bbe extended\b", re.I)
_REFUND = re.compile(r"\brefund(ing)? (bonds?|of |the |its |outstanding|existing|prior)|\brefinanc", re.I)
_BUILD = re.compile(r"\b(construct|build|acqui|improv|renovat|equip|purchas|repair)", re.I)
_MORE = re.compile(r"\bincrease|\badditional|\bnew\b|\bimpose|\braise", re.I)


def _hits(s: str) -> tuple[dict[str, int], bool]:
    """Where each service is first named, and whether schools are meant beyond doubt."""
    found = {k: m.start() for k, rx in _COMPILED.items() if (m := rx.search(s))}
    weak = found.pop("schools_weak", None)
    if "schools" in found or weak is None:
        return found, "schools" in found
    if found and re.search("librar", s, re.I):               # "student programs at the library" is about the library
        return found, False
    sure = not found or weak < min(found.values())
    return {**found, "schools": weak}, sure


def purpose_from_text(text, default: str = "unknown") -> str:
    """The single best purpose, or `default` when the words do not say.

    A measure that lists three or more unrelated services is a general-budget measure, unless the list only spells out one
    service named before it ("a park, including roads and drains"). Otherwise schools win if mentioned at all ("parking lot at
    the high school"), and then the first service named. "Operating levy for fire protection" is about fire protection.
    """
    s = "" if text is None or text is pd.NA else str(text)
    for rx, to in _MEANS:
        s = rx.sub(to, s)
    hits, sure = _hits(s)
    purse = _PURSE.search(s)
    if purse and purse.start() < min(hits.values(), default=10**6):
        return "general"                    # a tax for the general fund, whatever examples follow
    # A school project may mention its parking lot, playing fields and drains. Police or health beside schools is a whole budget.
    if "schools" in hits and sure and (len(hits) < 3 or not {"public_safety", "health"} & set(hits)):
        return "schools"
    head = _LIST.split(s, maxsplit=1)[0]
    if len(hits) >= 3:
        first, _ = _hits(head)
        return next(iter(first)) if len(first) == 1 and len(head) < len(s) else "general"
    seat, money = _SEAT.search(s), _ACCOUNTING.search(s) or purse
    if hits:
        first = min(hits, key=hits.get)
        if seat and seat.start() < hits[first]:
            return "general"
        if money and money.start() < hits[first] and len(hits) > 1:
            return "general"
        return first
    return "general" if seat or money else default


def renewal_from_text(text, default: str = "unknown") -> str:
    s = "" if text is None or text is pd.NA else str(text)
    if _RENEW.search(s) or (_REFUND.search(s) and not _BUILD.search(s)):      # refinancing old debt raises no new money
        return "renewal"
    return "new" if _MORE.search(s) else default


_CUT = [re.compile(rx, re.I) for rx in (
    r"\[yes ?= ?(lower|end|repeal|cut|reduc)",
    r"^[\w\s,.#&'()/-]{0,60}\b(reduction|decrease|repeal) (of|in) (the )?([\w.%'-]+ ){0,3}(tax|levy|millage)",
    r"\bbeing a (reduction|decrease) of\b",
    r"\bshall (the )?(proposed )?(ordinance|initiative|measure|resolution)?[\w\s,.#'()&-]{0,60}?\b(to repeal|repealing|rescinding|to rescind|abolishing|to abolish|eliminating|to eliminate|eliminate) "
    r"(the |a |an |its |all )?([\w.%'-]+ ){0,8}(tax(es)?|levy|assessment)\b(?! credit)",
    r"\bproposing the repeal of\b|\brepealing ordinance [\w-]+ (establishing|levying|imposing)|\beliminate taxes\b",
    r"\b(tax|levy|rate|millage)\b[\w\s,.'()%-]{0,90}\bbe (reduced|lowered|decreased|repealed|eliminated|abolished|rescinded)\b(?! (each|by any|as|if|when|so))",
)]
# "Repealing the old tax and replacing it" is a swap, "until repealed by the voters" is a standard clause.
_SWAP = re.compile(r"replac|in its place|\badd(ing|s)? (a |an )?(new|\d)|\band (to )?(impos|lev|rais)|\bincreas|\braise|exclusion|exemption|\bextend|\badditional|\bnew tax|(until|unless|or) (\w+ ){0,5}repeal|"
                   r"(existing|current) [\w\s,.()%-]{0,60} (would|will|shall) be (repealed|reduced|eliminated)", re.I)


def lowers_tax(text) -> bool:
    """True where a yes lowers or ends a tax, so that the vote must not be counted with new money."""
    s = "" if text is None or text is pd.NA else str(text)
    if _CUT[0].search(s) or _CUT[2].search(s):
        return True
    return any(rx.search(s) for rx in _CUT) and not _SWAP.search(s)
