"""What a measure is for, read from its own words. One rulebook for every state."""
from __future__ import annotations

import re

import pandas as pd

_RULES = {
    "public_safety": r"police|polic(e|ing)\b|fire ?(fight|truck|engine|station|dep|dist|prot|service|equip|apparatus|levy|house|"
                     r"rescue|hall|chief|pumper|tanker|alarm|code|bond|vehicle|personnel|and|&|/|,)|\bfire\b|ambulance|\bems\b|\bemt|"
                     r"emergency (medical|service|response|communication|dispatch|operations|vehicle)|paramedic|\bjail|"
                     r"detention|correction(s|al)|\b911\b|e-?911|sheriff|public safety|\brescue|law enforcement|crime|"
                     r"criminal justice|cruiser|dispatch|patrol|ladder truck|pumper|juvenile (court|justice)|courthouse|\bcourts?\b",
    "schools": r"school|\beduc|classroom|gymnas|\bstudent|\bteacher|vocational|kindergar|\bpre-?k\b|\bisd\b|\bcisd\b|"
               r"\bjr\.? high|high sch|\belem\b|elementary|\bcollege|university|technical high|\bsch\b",
    "water_sewer": r"\bwater|sewer|sewage|septic|drain(age|s)?\b|storm ?water|flood|levee|\bdams?\b|landfill|solid waste|"
                   r"\btrash|refuse|recycl|garbage|rubbish|transfer station|irrigation|hydrant|dredg|sanit(ary|ation)|"
                   r"waste (collection|disposal|removal|management|treatment)|hazardous waste",
    "roads": r"\broad|street|highway|bridge|sidewalk|\bpav(e|ing)|transport|transit\b|traffic|\bbus(es)?\b|\brail\b|"
             r"parking|pothole|culvert|\bsnow|\bplow|\bplough|boulevard|\blanes?\b|\bavenue|arterial|intersection|"
             r"dump truck|\bdpw\b|public works|sander\b|street ?light",
    "parks_culture": r"\bparks?\b(?!ing)|parkland|recreation|playground|\btrails?\b|open[- ]space|conservation|librar|"
                     r"museum|\barts?\b|cultur|swimming|\bpools?\b|ball ?field|athletic field|golf|\bzoo\b|histori|"
                     r"community cent(er|re)|farmland|agricultural (land|pres)|land bank|\bbeach|greenway|greenbelt|"
                     r"land (acqui|purchase|pres)|acqui\w+ (of )?land|habitat|skating|ice rink|stadium|natural areas",
    "health": r"hospital|\bhealth(?! insurance)|\bnursing|\bnurse|mental|\bsenior|\belder|council on aging|\bcoa\b|"
              r"\baging\b|\baged\b|veteran|human service|social service|disabilit|children.?s? services|addiction|"
              r"drug (abuse|treatment)|\bclinic\b|child(ren)? (and|&) family|medical (center|service|facilit)|public welfare",
    "general": r"general (operating|fund|government|purpose|expense|revenue|municipal|budget)|operating (budget|expens|cost|"
               r"levy|override|purpose)|current expense|(town|city|village|county|municipal) (hall|office|building|budget|"
               r"services|government|operations|departments?)|administration building|omnibus|\bpension|retirement|"
               r"employee benefit|(health|liability|unemployment) insurance|\bsalar|stabiliz|balance the budget|"
               r"municipal (budget|service|purpose)|town budget|essential services",
}
_COMPILED = {k: re.compile(v, re.I) for k, v in _RULES.items()}
_SCHOOL_STREET = re.compile(r"\b(school|college|university|church|library|park|bridge|water) ?(house)? (street|st|road|rd|avenue|ave|"
                            r"lane|ln|hill road)\b\.?", re.I)
_RENEW = re.compile(r"\brenew|\bcontinu(e|ing|ation|ed)\b(?! education)|\bextend|\bextension of (the |an? )?(tax|levy|existing)|"
                    r"\breauthori[sz]|\bre-?enact|\breplace(ment)? (levy|tax|of (the |an? )?(existing|expiring))|expiring", re.I)
_MORE = re.compile(r"\bincrease|\badditional|\bnew\b|\bimpose|\braise", re.I)


def purpose_from_text(text, default: str = "unknown") -> str:
    """The single best purpose, or `default` when the words do not say.

    A measure that lists three or more unrelated services is a general-budget measure. Otherwise schools win if
    mentioned at all ("parking lot at the high school"), and then the first service named. School Street is a street.
    """
    s = "" if text is None or text is pd.NA else str(text)
    s = _SCHOOL_STREET.sub(" street ", s)
    hits = {}
    for k, rx in _COMPILED.items():
        m = rx.search(s)
        if m:
            hits[k] = m.start()
    specific = {k: v for k, v in hits.items() if k != "general"}
    if len(specific) >= 3:
        return "general"
    if "general" in hits and "schools" not in hits and hits["general"] <= min(specific.values(), default=10**6):
        return "general"
    if "schools" in specific:
        return "schools"
    if specific:
        return min(specific, key=specific.get)
    return "general" if "general" in hits else default


def renewal_from_text(text, default: str = "unknown") -> str:
    s = "" if text is None or text is pd.NA else str(text)
    if _RENEW.search(s) and not re.search(r"renewable", s, re.I):
        return "renewal"
    return "new" if _MORE.search(s) else default
