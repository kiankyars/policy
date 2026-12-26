"""New Hampshire towns and school districts that vote on every article by ballot ("SB2"): yes and no counts from their yearly reports.

Where the data come from
    The University of New Hampshire Library has put the yearly reports of the state's towns on archive.org. A report prints the result of the
    last town election, and mostly that of the school district too. The list of volumes comes from archive.org's search
    (https://archive.org/services/search/v1/scrape), the machine-read text from https://archive.org/download/<item>/<item>_djvu.txt and the page
    pictures from the PDF beside it. nh_sb2_places.csv names the 74 towns used, with their school district and the cooperative districts they
    belong to: the 73 towns that the state's revenue department counts as SB2 towns in 2025 (copy: https://www.nhmunicipal.org/sites/default/files/uploads/Website/municipal-data-2025.pdf), and Peterborough, which stands on the
    department's list of March 2009 (copy: http://www.cnht.org/pdf/SB2_Facts.pdf).

What a vote is
    Under RSA 40:13 a first session in winter discusses and changes the articles, and a month later the voters decide each of them in the voting
    booth. Such ballots began in March 1997. Only these counts are used. Counts at a meeting (show of cards, secret ballot of those present) are
    left out: they are the choice of a hundred people in a hall. Zoning changes are voted by ballot in every town (RSA 675:3).

The laws behind the thresholds (percent of yes and no votes)
    bonds and notes    RSA 33:8 (https://openjurist.org/state-code/nh/33/33:8): two thirds; since 17 August 1999 three fifths where every article is
                       voted by ballot (1999, chapter 134:1).
    everything else    a simple majority (RSA 40:13, https://openjurist.org/state-code/nh/40/40:13), except: adopting or leaving the ballot form,
                       three fifths (RSA 40:14); a tax cap, three fifths (RSA 32:5-b); changing the purpose of a reserve fund, two thirds (RSA 35:16).
    A requirement printed beside the result ("needs 2/3") comes before the general rule. A few articles that are no loans print one of their own
    (a zoning change against a protest, taking back an older permission to borrow). Where the printed outcome does not fit the counts and the
    threshold, the vote is left out unless the page picture showed what was misread.

Kinds of question
    bond            loans: bonds, long notes, and leases that need three fifths because the town cannot leave them; the amount is what is borrowed,
                    not the price of the whole project
    budget          the yearly operating budget (a no puts last year's budget with fixed changes in force, or calls one more meeting: RSA 40:13, X),
                    the yearly budgets of water and sewer departments, and money that the article says does not come from taxes (fund balance, fees, grants)
    property_tax    every other article that raises money: purchases, deposits into reserve funds, pay agreements, gifts to charities. The amount is
                    what the article raises once, in the next tax bill: the part from taxes where the article names it, else what is left after the
                    sums that it takes from reserves, grants, fees or gifts, and the first payment where something is paid over several years.
                    Half of these articles are for $20,000 or less.
    land_use        zoning and planning; governance: offices, charters, the ballot form; other: tax credits, land, resolutions, and money that is
                    raised only if another article wins or fails
    This is how votes/ma_local.py treats town questions in Massachusetts, except that there the budget is not on the ballot.
    The first session may change an article. What counts is the text that stood on the ballot: where the report prints it, the program takes it,
    and sums that were changed by a motion without printing the text again are set by hand (nh_sb2_fixes.csv).

New or not
    new_or_renewal is "new" for every loan, and for an article whose own words speak of something new, additional or increased (the effect on the
    tax rate does not count). All others are "unknown": a yearly deposit into a savings fund or a yearly gift to a charity is neither clearly new
    nor a renewal. The label comes from the article alone, never from the result.

How the counts are read
    nh_text.py finds the pairs of yes and no and the article each belongs to. Lists that give only article numbers get their wording from the
    warrant or the minutes with the same numbers, in the same volume or in that of the year before. A ballot is told from a meeting by its size:
    on one ballot the totals of all questions lie close together. A cooperative school district's vote is used only where the volume
    prints the count of all its towns. Lists that the machine garbles were typed from the page pictures (nh_sb2_pages.csv), and single misread
    counts are corrected in nh_sb2_fixes.csv, which also holds the words of a few articles that the program did not find. Where a report prints
    a recount, the recount is used.

Known limits
    The library has more volumes of these towns than were read (see docs/data/extra_nh_sb2.md). Most reports end about 2012. Towns that voted at
    meetings, about two thirds of the state in the nineties, are not here at all.
"""
from __future__ import annotations

import datetime
import re
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from rapidfuzz import fuzz

from ..purpose import lowers_tax, purpose_from_text
from ..schema import computed_result
from . import web
from .common import save_extra
from .nh_text import dates, fits, look_up, run_years, volume

SOURCE = "nh_sb2"
D = web.DIR / SOURCE
HERE = Path(__file__).parent
SITE = "https://archive.org"


# ------------------------------------------------------------------ the volumes
@lru_cache(maxsize=1)
def places() -> pd.DataFrame:
    return pd.read_csv(HERE / "nh_sb2_places.csv").fillna("").set_index("town")


@lru_cache(maxsize=1)
def items() -> dict[str, tuple[str, int]]:
    """The volumes read: item -> (town, year in the library's list)."""
    return {r.item: (r.town, int(r.listed)) for r in pd.read_csv(HERE / "nh_sb2_volumes.csv").itertuples()}


def fetch() -> None:
    for item in items():
        try:
            web.get(f"{SITE}/download/{item}/{item}_djvu.txt", D / "txt" / f"{item}.txt", least=200)
        except web.Refused as e:
            print("not obtained:", item, e)


SAME_YEAR = {"annualreportleen00leen", "annualreportnort00nor_23c", "annualreportnort00nor_g6v", "annualreportnort00nor_ggg", "annualreportnort00nor_jux", "annualreportnort00nor_jyg", "annualreportnort00nor_rc1",
             "annualreportnort00nor_xrh", "annualreportwinc00win_l92", "annualreportwinc00winc_59"}         # the library's year is the report's own year (mostly years that end in June)


def report_year(item: str) -> int:
    """The year a volume reports on, read from its name in the archive; without one it is the year before the library's. The election in it is that year's:
    the volume also prints next year's warrant, whose election day must not be taken for the day of the counts."""
    m = re.search(r"(19[89]\d|20[0-2]\d)[a-z]", item) or ("00" not in item and re.search(r"(?<!\d)(0\d|9\d)[a-z]{3,4}\d?$", item))
    if m:
        y = int(m[1])
        return y if y > 99 else y + (1900 if y > 50 else 2000)
    listed = items()[item][1]
    return listed if item in SAME_YEAR else listed - 1


# ------------------------------------------------------------------ day of the vote
def _polls(y: int) -> list[datetime.date]:
    """The second Tuesdays of March, April and May: the days on which towns and districts may elect (RSA 39:1-a, 40:13, 669:1)."""
    out = []
    for m in (3, 4, 5):
        first = datetime.date(y, m, 1)
        out.append(first + datetime.timedelta((1 - first.weekday()) % 7 + 7))
    return out


DAYS = {("annualreporttown2004hook", "town"): "2004-05-11", ("reportsofselectm06newm", "town"): "2006-05-09"}         # elections whose day is misread or not printed near the counts


def with_days(d: pd.DataFrame) -> pd.DataFrame:
    """Election day for the town and for the school district of each volume: the one printed closest to most of the counts. Where none is printed
    near them, the day of the other counts of the volume; without any, the second Tuesday of March of the report's year."""
    def most(s):
        c = Counter(s.dropna()).most_common(1)
        return c[0][0] if c else ""
    of_side, of_volume = d.groupby(["item", "side"])["poll"].agg(most).to_dict(), d.groupby("item")["poll"].agg(most).to_dict()
    day = {k: DAYS.get(k) or p or of_volume[k[0]] or _polls(report_year(k[0]))[0].isoformat() for k, p in of_side.items()}
    return d.assign(day=[datetime.date.fromisoformat(day[k]) for k in zip(d["item"], d["side"])])


# ------------------------------------------------------------------ kinds of question
_CUT = re.compile(r"\b(discussion\b|motions? (?:was |were )?(?:made|by)|motion:|second:|moved by|moved and seconded|it was moved|was moved|seconded|explanation:|rationale|(?:the )?moderator|notes?:|\(note|passed yes|"
                  r"selectm[ae]n \w+ (?:spoke|moved|explained|noted)|polls? (?:were )?open|a true copy|given under our hand|questions? (?:was|were) asked|no amendments|after discussion|results? of (?:the )?vot|"
                  r"(?:this )?article (?:was )?(?:passed|defeated|carried|failed)|voting results|article by petition)", re.I)
_LEAD = re.compile(r"^(?:passed|failed|defeated|carried)\.\W*|^(?:the )?(?:moderator|clerk|chair\w*)[^:.]{0,40}\bread[^:]{0,60}:|^the (?:town|school district|district) (?:did not vote|voted)[^:]{0,20}:|^as (?:follows|followed|amended|written)\W*:?", re.I)
_START = re.compile(r"(shall|to see if|to see|are you in favor|do you favor|do you approve|to raise|will the)\b", re.I)
_BOND = re.compile(r"(?:bonds?|bends?|bond\(s\))\W{0,3}(?:and|or|/|&)?\W{0,3}(?:and|or)?\W{0,3}notes?\b|municipal finance act|serial (?:bonds?|notes?)|issu\w+ (?:of )?(?:not more than )?[^.]{0,60}\bbonds?\b|\bbond (?:article|issue)\b|"
                   r"R\.?S\.?A\.?,? ?(?:chapter|ch\.?|c\.?)? ?33(?![\d:-])|R\.?S\.?A\.? ?33: ?[1-9]", re.I)
_NOT_BOND = re.compile(r"rescind|no bonds|unissued|retire|pay (?:off|down)|in lieu of (?:a )?bond|bond (?:payment|interest)|principal and interest|interest payment|first (?:year|interest)|debt service on", re.I)
_ONLY_NAMES_BOND = re.compile(r"35 ?: ?[1l] ?-? ?c\b|undesignated fund balance \(surplus\)|placing an article|\bbond article|bond issue voted", re.I)      # a bond is mentioned, but this article borrows nothing
_LENDS = re.compile(r"issu\w+[^.;]{0,150}\b(?:bonds?|bends?|notes?)\b|municipal finance act|borrow", re.I)
_BORROWS = [re.compile(x, re.I) for x in (                                        # the sum that is borrowed
    r"\$ ?(\d[\d,. ]{3,14}\d)(?:\)| \([^)$]{0,90}\))? of (?:such|said|this|the|which|that)\b[^$;]{0,40}\b(?:raised|come|be)\b[^$;]{0,25}\b(?:through|by|from) (?:the )?(?:issuance|issue|sale)",
    r"issu\w+[^$]{0,60}not (?:to exceed|more than|exceeding|in excess of)[^$\d;]{0,130}\$ ?(\d[\d,. ]{3,14}\d)",
    r"(?:issuance|issue)[^$]{0,90}\$ ?(\d[\d,. ]{3,14}\d)")]
_OPERATING = re.compile(r"(?:raise and appropriate|appropriate|sum of|adopt|approve)\W+(?:\w+\W+){0,8}?(?:as an |as the |the |an )(?:\w+ ){0,3}operating budget|operating budget,? \(?(?:not|exclusive|excluding|which does not)|(?:should|if) this article (?:be|is) defeated|"
                        r"for (?:the )?general municipal operations|for the support of (?:the )?schools|purposes? set forth therein|operat\w+ expenses o\w t?[hi]?[hle]e town|operating budget\W{1,4}[S$] ?\d|^operating budget:|represents the operating budget|to operate and maintain the (?:waste|water|sewer)", re.I)
_RAISE = re.compile(r"\b(raise|raising|appropriate|appropriating|expend|cost items?)\b", re.I)
_ZONE = re.compile(r"\bzon(?:e|es|ing)\b|planning board|building code|flood ?plain|subdivision|site plan|\boverlay|wetlands? (?:conserv|ordin)|growth (?:management|control)|impact fee|land use|historic district ordinance", re.I)
_SB2 = re.compile(r"40 ?: ?1 ?[34]\b|senate bill (?:2|two)\b|\bSB ?-?2\b|official ballot (?:referend|voting on all)|(?:official|secret) ballot (?:will|shall) no longer", re.I)
_NO_TAX = re.compile(r"from (?:the )?(?:water|sewer|electric)[^.;]{0,25}(?:fees|funds?|users?|rates|reserve)|no (?:new |additional |further |increase in (?:the )?)?(?:amount|funds?|money|monies|tax\w*|sum|property tax\w*|impact|general taxation|portion)[^.;]{0,50}(?:rais|tax)|not? (?:to )?be raised (?:by|from|through) (?:\w+ ){0,2}tax|"
                     r"(?:will|with|has|have|having) no (?:tax|effect|impact)|no (?:\d{4} |local )?(?:property )?tax (?:rate )?impact|funded (?:from|by|through) (?:the )?[^.;$]{0,40}(?:undesignated|unreserved|surplus)|sum (?:is )?to be taken from (?:the )?[^.;$]{0,40}account|(?:from|using|amount of) (?:the )?(?:[\w,$. '/-]{0,40}?)(?:f(?:und|iind|imd) balance|surplus)|to come from (?:the )?[^.]{0,60}(?:fund|reserve|grant|fees|revenue)|"
                     r"entirely offset|fully offset|\bwithdraw(?! and disburse)|from (?:the )?[^.]{0,50}(?:special revenue|revolving|trust) fund|zero tax|100% (?:reimburs|funded)|transfer any surplus|source of (?:this|the) (?:appropriation|revenue|money|fund\w*)[^.;]{0,30}(?:will|shall) be (?:the )?(?:fees|clients)|come out of trust funds|not come from the town general|"
                     r"funds will be reimbursed|transfer of (?:the )?[^.;$]{0,45}(?:fund balance|surplus)|authorize from the [^.;$]{0,30}\b(?:reserve|trust) fund|not (?:impact|affect|increase) the (?:[\w']+ ){0,3}tax rate", re.I)
_NONE = re.compile(r"\bno (?:amount|funds?|money|monies|portion|part|sum)[^.;]{0,50}(?:tax|to be raised)|\bnone of the funds|not? (?:to )?be raised (?:by|from|through) (?:\w+ ){0,2}tax|no increase in the amount to be raised (?:by|in) tax|no (?:\d{4} |local )?(?:property )?tax (?:rate )?impact|\(\$0\.00 impact on the tax rate|without taxation|no increase in (?:the )?(?:[\w']+ ){0,6}tax rate|no impact on the (?:[\w']+ ){0,4}tax rate|not (?:impact|affect|increase) the (?:[\w']+ ){0,3}tax rate", re.I)         # the article says so itself
_PART_TAX = re.compile(r"(?:balance|remain\w+|remainder|rest|portion|\$ ?[\d,. ]+)(?:(?!\bno\b)[^.]){0,60}(?:raised|to come|from)(?:(?!\bno\b)[^.]){0,30}(?<!change )tax", re.I)
_FIRST_PAYMENT = re.compile(r"(?:raise|appropriate)\b[^$]{0,120}\$ ?(\d[\d,. ]{1,12}\d)[^$;]{0,70}\b(?:first (?:year|annual|payment|installment|of (?:the )?\w+ (?:yearly |annual )?payments)|initial payment)", re.I)
_LEASED = re.compile(r"(?:lease|agreement)[^$]{0,120}\$ ?\d[\d,. ]{1,14}\d.*?\braise and appropriate\b[^$]{0,120}\$ ?(\d[\d,. ]{1,12}\d)", re.I | re.S)          # the sum of the agreement stands first, what is raised this year after it
_SUM = r"\$ ?(\d[\d,. ]{0,13}\d)"
_TAXES = r"(?<!change )(?<!current use )tax(?:es|ation|payers?|)\b(?! ?(?:funds?|rate|impact|increase|map|collector|year|deed|exempt|assess|base|lien|abate|bill))"
_OF_TAXES = [re.compile(x, re.I) for x in (                                       # the part of a sum that the article wants from taxes
    rf"(?<!per ){_SUM}(?:(?!\bbalance\b|\bremain|\bno\b|\band to raise\b)[^$.;]){{0,70}}\b(?:raised?|come|coming|funded|appropriated)\b(?:(?! and |\bno\b|\bnot\b)[^$.;]){{0,45}}{_TAXES}",          # "with $5,000 of it to be raised by taxation"
    rf"{_SUM}(?:\)| \([^)$]{{0,90}}\))? (?:from|by|through) (?:\w+ ){{0,3}}{_TAXES}",                                                                          # "the sum of $39,000 from general taxation"
    rf"\brais\w+ (?:by|from|through) (?:\w+ ){{0,3}}{_TAXES}[^$;]{{0,120}}{_SUM}",                                                                             # "to raise by general taxation $129,475"
    rf"\braised [^$.;]{{0,20}}by taxation will be {_SUM}",
    rf"\bfunded \d+ ?% \({_SUM}\) by (?:\w+ ){{0,3}}{_TAXES}",
    rf"(?:\bnet cost|cost to the taxpayers?)\b[^$.;]{{0,60}}{_SUM}",
    rf"\braise {_SUM} and appropriate (?:(?:a |the )?sum [^$.;]{{0,30}})?\$")]
_PURSE = r"(?:reserves?|fund(?!raiser|ing\b)s?|balance|surplus|accounts?|grants?|aid|state|federal|fema|donat\w+|gifts?|fees|revenues?|collections?|trade-?in|proceeds|insurance|savings|department of transportation|nhdot|precinct)\b"
_NOT_TAX = rf"(?![^$.;]{{0,45}}{_TAXES})(?! the (?:town|district)(?: and| with|[,.;)]))(?! the \d{{4}} general fund\b)(?! the \d{{4}} appropriation above)"
_ELSEWHERE = [re.compile(x, re.I) for x in (                                      # sums that come from other money
    rf"\b(?:withdraw\w*|remov\w+|transfer(?:ring|red|s)?|transfer/use|tak(?:e|ing|en)|use|using|utilize|accept\w*|expenditure|receiv\w+)\b(?:(?!\bagents?\b|\bexpend\b)[^$.;]){{0,80}}{_SUM}(?:(?!\bplaced\b|\badded\b)[^$.;]){{0,70}}\bfrom\b{_NOT_TAX}[^$;]{{0,90}}?\b{_PURSE}",
    rf"{_SUM}(?:\)? ?\(\d+ ?%\)|\))?(?:(?!\bsupporting\b|\bto support\b|\brepresents?\b|\bplaced\b|\bcurrently\b)[^$.;%]){{0,60}}\b(?:come|coming|comes|funded|paid|received?|withdrawn|taken|transferred|reimbursed?|provided|offset|raised|appropriated|contributed?|being)\b(?:(?!\bnot\b)[^$.;]){{0,40}}\b(?:from|out of|by|through|with|as an?)\b{_NOT_TAX}[^$.;]{{0,80}}?\b{_PURSE}",
    rf"(?<!granted ){_SUM}(?:\)| ?\([^)$]{{0,90}}\))?,? ?(?:by a transfer )?(?:from|out of)\b{_NOT_TAX}[^$.;]{{0,90}}?\b{_PURSE}",
    rf"{_SUM}(?:\)| ?\([^)$]{{0,90}}\))? in (?:\w+ ){{0,3}}(?:donations?|gifts?|grants?|fees)\b",
    rf"\b(?:use|transfer)\b[^$.;]{{0,40}}{_SUM} of the [^$.;]{{0,60}}(?:fund balance|surplus)",
    rf"\b(?:grants?|gifts?|donations?|fund\w* balance|block grant)\b[^$.;]{{0,40}}(?:estimated (?:to be|at)|in the amount of|of up to|of|totaling)\b[^$.;]{{0,100}}{_SUM}",
    rf"{_SUM}(?:\)| ?\([^)$]{{0,90}}\))?,? (?:to be )?(?:allowed on|from) the trade")]
_BESIDE = re.compile(r"\badditionally\b|\bfurther to appropriate\b", re.I)                                                               # a sum that comes on top, not a part of it
_REST_ELSEWHERE = re.compile(rf"\b(?:balance|remain\w+|rest)\b[^$.;]{{0,90}}\b(?:from|by|through)\b{_NOT_TAX}[^$.;]{{0,60}}\b{_PURSE}", re.I)
_REFUND = re.compile(r"(\d\d) ?%\)?[^$;%]{0,60}\b(?:reimburs\w+)|\breimburs\w+[^$.;%]{0,40}?(\d\d) ?%", re.I)          # "of which 50% will be reimbursed by the State"
_THAT_ARTICLE = r"(?:warrant )?(?:articles?|questions?|art\.?)\W{0,3}(?:no\.? ?|number ?)?(?:#? ?\d{1,2}[a-z]?|[IVX]{1,5}|above|below|two|three|four|five|six|seven|eight|nine|ten|\w+teen|twenty\W?\w*)\b"
_DEPENDS = re.compile(rf"\b(?:if|in the event|should|unless|only if|provided)\b[^.;]{{0,45}}{_THAT_ARTICLE}[^.;]{{0,60}}\b(?:fail\w*|defeat\w*|pass\w*|adopt\w*|approv\w*|reject\w*|voted)|"
                      r"null and void|\bcontingent (?:up)?on\b[^.;]{0,50}(?:passage|passing|approval|adoption|article|vote)", re.I)            # counts only if another article wins or fails
_NEW = re.compile(r"(?<!tax )(?<!rate )(?<!no )(?<!impact )\bincreas(?!\w*(?: in| of| to| on)? (?:the |your |our |local |estimated )*(?:[\w./]+ ){0,2}tax)|\badditional (?!tax)|"
                  r"\bnew\b(?! (?:hampshire|boston|ipswich|hampton|durham|london|england|castle|outlook|testament)\b)", re.I)      # what the article pays for, not its effect on the tax rate; and not "raise": every article says "raise and appropriate"
_AMOUNT = re.compile(r"(?:\$ ?(\d(?: ?\d){0,2}(?: ?[,.] ?\d ?\d ?\d)+|\d{2,9})|dollars \(((?!5[1-9])\d{1,3}(?:,\d{3})+))(?: ?[.,] ?\d\d(?!\d))?", re.I)      # also "$2 1 ,000" and "Ten Thousand Dollars (10,000)"
_TOKEN = re.compile(r"\$ ?(?:[0O]{1,2}|1)? ?(?:\. ?[0O]{0,2})?(?! ?(?:\d|[,.][\dO]|mil)|O)|(?:sum of|amount of|appropriate)\W{0,3}(?:zero|one (?:\(\$?1(?:\.00)?\) )?dollar)", re.I)      # one dollar, or none: the article only opens a fund, or asks a question
_OFFICE = re.compile(r"\b(?:elected|election of|number of (?:selectmen|members)|(?:three|five|seven|nine|3|5|7|9)[- ]member|members? (?:board|to)|terms? of office|(?:one|two|three|1|2|3)[- ]year terms?|town manager|charter|"
                     r"(?:establish|abolish|discontinu|creat|rescind)\w* (?:a |the )?(?:\w+ ){0,4}(?:budget committee|commission|office)|appointed (?:by|instead|rather)|police chief|town clerk|treasurer|(?:road|highway) agent|recall|"
                     r"form of government|moderator to appoint|conflict of interest)\b", re.I)


_ADVICE = re.compile(r"non-? ?binding|advisory (?:only|article|question|vote|purposes|warrant)|(?:vote will be|fund) advisory|send a resolution|\bresolution \(by petition|\bto decide resolution|town will urge|(?<!231:64 to )\binstruct (?:the|our) (?:selectm|board|town council)|\bresolved ?:|be it (?:further |therefore )?resolved|following resolution|\burg(?:e|es|ing) (?:that|the|our|congress)|go on record|state representatives|"
                     r"our (?:state )?senators?|constitutional amendment|amending (?:the |the first part of the )?constitution|of the constitution in order|support (?:the adoption of |the passage of )?(?:legislation|(?:house|senate) bill)|sense of the (?:town|meeting|people|voters)", re.I)


_ON_BALLOT = re.compile(r"(?:article as (?:it )?appear(?:s|ed) on (?:the )?ballot|amended article (?:would )?(?:now )?(?:reads?|is as follows|to read)|article,? as amended,? (?:would )?(?:now )?reads?(?: as follows)?|"
                        r"as amended is as follows|change to read)\W{0,4}(?=(?:to see|sha[il]l|to raise|are you)\b)", re.I)
_TO_READ = re.compile(r"\b(?:amend|change)[^:\"$“]{0,70}to (?:be )?read(?: as)?(?: follows)?\W{0,4}(?=(?:to see|sha[il]l|to raise|are you)\b)", re.I)
_VERDICT = re.compile(r"\b(?:amend\w*|motion|vote)\b[^.]{0,60}?\b(?:(passed|passes|carried|carries|accepted|approved|affirmative|unanimous\w*)|failed|fails|defeated|withdr\w+|did not|negative|no second|not pass\w*|declined|lost)\b", re.I)


def as_voted(words: str) -> str:
    """The first session may change an article. Where the minutes print it again as it went on the ballot, or with a change that was adopted, that text counts."""
    w = re.sub(r"\(\$ ?[\d,.]+\) ?\(Amended to ([^()]{0,80}\(\$ ?[\d,.]+\))\)", r"\1", re.sub(r"\s+", " ", words))
    first = set(re.findall(r"[a-z]{5,}", w[:600].lower()))
    for marks, sure in ((_ON_BALLOT, True), (_TO_READ, False)):
        for m in reversed(list(marks.finditer(w))):
            new = w[m.end():]
            said = _VERDICT.search(new, 60)
            again = set(re.findall(r"[a-z]{5,}", new[:500].lower()))
            if (sure or said and said[1]) and len(first & again) >= 0.4 * min(len(first), len(again)):          # the same article, not the next one
                return new
    return w


def question(words: str) -> str:
    """The article's own words, without the minutes that follow them."""
    words = re.sub(r"(?<=[a-z])- (?=[a-z]{2})", "", as_voted(words))                                             # words divided at the end of a line
    words = re.sub(r"(?<![A-Za-z\d])S ?(?=\d{1,3}(?:[,.]\d{3})+(?!\d))", "$", words)
    w = re.sub(r"^[\W_]+", "", _LEAD.sub("", re.sub(r"^[\W_]+", "", words)))
    m = _START.search(w[:260])
    if m and m.start() > 0 and re.match(r"(?:\W|by petition|petition\w*|submitted|on petition|article|school|town|zoning|special|separate|\(.{0,150}\)|[\w ,.'/&-]{0,120})+$", w[:m.start()], re.I) and len(w[:m.start()]) < 160:
        lead, w = w[:m.start()].strip(" .:;,-"), w[m.start():]
    else:
        lead = ""
    cut = next((x.start() for x in _CUT.finditer(w) if x.start() > 60), None)
    w = (w[:cut] if cut else w)[:900].strip()
    return f"{lead}: {w}" if 3 < len(lead) < 90 and re.search(r"[a-z]{3}", lead, re.I) and not re.search(r"^(?:article|by petition|petition|on petition)\W*$|\b(?:motion|moved|seconded)\b", lead, re.I) else w


def dollars(s: str) -> list[float]:
    return [float(re.sub(r"\D", "", m[1] or m[2])) for m in _AMOUNT.finditer(s)]


def from_taxes(q: str, total: float) -> tuple[float, bool]:
    """The part of a sum that the next tax bill has to bring, and whether other money pays all of it. The article's own word for the part of the taxes comes
    first; without it, what is left after the sums that it takes from reserves, grants, fees or gifts. What an article "raises" without naming a source comes from taxes."""
    beside = _BESIDE.search(q)
    if beside and dollars(q[:beside.start()]):                              # a second sum that comes on top of this one
        q = q[:beside.start()]

    def found(rules):
        return {m.start(1): v for rx in rules for m in rx.finditer(q) for v in dollars("$" + m[1])[:1] if 100 <= v <= 1.005 * total}
    said = found(_OF_TAXES)
    if said and not _NONE.search(q):
        return said[min(said)], False
    other = found(_ELSEWHERE)
    if other:
        paid = sum(other.values())
        if not 0.995 * total <= paid <= 1.02 * total:                       # the same sum named twice counts once
            paid = sum(set(other.values()))
        if max(other.values()) >= 0.995 * total or 0.995 * total <= paid <= 1.02 * total or _NONE.search(q) or _REST_ELSEWHERE.search(q):
            return total, True
        return (total - paid, False) if paid < total else (total, True)
    refund = _REFUND.search(q)
    if refund and not _NONE.search(q):
        return total * (1 - float(refund[1] or refund[2]) / 100), False
    return total, bool(_NO_TAX.search(q) and not _PART_TAX.search(q))


def kind_of(q: str, all_words: str) -> tuple[str, float, str | None]:
    """(mechanism, amount, kind of amount) from the words of an article."""
    big = [v for v in dollars(q) if v >= 100]
    if re.search(r"authorize[^.]{0,80}special meeting|call one special meeting", q, re.I) and not _RAISE.search(q[:80]) or re.search(r"RSA 53-?F|\brescind (?:the )?(?:\w+ ){0,3}appropriation", q):         # 53-F: loans to owners for energy work
        return "other", np.nan, None
    running = _OPERATING.search(q)
    if not running and (re.search(r"sum of\W{0,3}(?:\$ ?0(?:\.00)?(?![\d,.])|zero)", q[:300], re.I) or not big and (dollars(q) or _TOKEN.search(q[:500]) or re.search(r"revolving fund|special revenue fund|95-?[ch]\b", q, re.I))):
        return "other", np.nan, None
    if _BOND.search(q) and _RAISE.search(q) and not _NOT_BOND.search(q[:300]) and not (_ONLY_NAMES_BOND.search(q) and not _LENDS.search(_ONLY_NAMES_BOND.sub("", q))):
        a = next((dollars("$" + m[1]) for rx in _BORROWS if (m := rx.search(q))), [])
        return "bond", (a or big or [np.nan])[0] if a else (max(big) if big else np.nan), "principal"
    if running and (max(big) >= 20_000 if big else "as an operating budget" in q):
        m = re.search(r"total\w*[^$]{0,60}\$ ?(\d[\d,. ]{4,14}\d)", q)
        a = dollars("$" + m[1]) if m else []
        return "budget", (a[0] if a else max(big, default=np.nan)), "unknown"
    if _SB2.search(q) and re.search(r"rescind|adopt|discontinue|provisions|allow", q, re.I):
        return "governance", np.nan, None
    if _ZONE.search(q) and not re.search(r"raise and app", q, re.I):
        return "land_use", np.nan, None
    if _RAISE.search(q) and big:
        m = re.search(r"(?:sum|sums|amount|appropriate|expend)\b[^$]{0,120}(\$ ?\d[\d,. ]{1,14}\d)", q)
        a = dollars(m[1]) if m else []
        amount = a[0] if a else big[0]
        listed = re.search(r"following (?:amounts|sums|funds|capital reserve)|to be added to the following", q, re.I)
        if listed and "apportioned" not in q and len(big) > 2 and not dollars(q[:listed.start()]):                      # a list of sums without their total before it
            total = max(big)
            amount = total if abs(total - (sum(big) - total)) < 0.02 * total else sum(big)
        leased = _LEASED.search(q)
        if leased and 100 <= (dollars("$" + leased[1]) or [0])[0] < amount:
            amount = dollars("$" + leased[1])[0]
        amount, free = from_taxes(q, amount)
        if not free and not re.search(r"\brais\w*|\bappropriat|cost items?", q, re.I):                    # opens a fund for fees, or changes what a fund is for: nothing is raised
            return "other", np.nan, None
        first = _FIRST_PAYMENT.search(q)
        if first and re.search(r"lease|payable over|agreement|financ|installment", q[:first.start()], re.I) and 100 <= dollars("$" + first[1])[0] < amount:          # a purchase over several years
            amount = dollars("$" + first[1])[0]
        return ("budget", amount, "unknown") if free else ("property_tax", amount, "annual_levy")
    if re.search(r"raise and appropriate", q, re.I):                       # the amount is unreadable
        return ("budget" if _NO_TAX.search(q) else "property_tax"), np.nan, None
    if _OFFICE.search(q):
        return "governance", np.nan, None
    return "other", np.nan, None


# ------------------------------------------------------------------ thresholds
def threshold(q: str, mechanism: str, day: pd.Timestamp) -> float:
    """Percent yes needed on the ballot; see the docstring for the laws."""
    if mechanism == "bond":
        return 60.0 if day >= pd.Timestamp("1999-08-17") else 66.6667
    if mechanism == "governance" and _SB2.search(q):
        return 60.0
    if re.search(r"32 ?: ?5-?[bc]|tax cap|spending cap|limit (?:the )?annual increases?", q, re.I) and re.search(r"adopt|rescind|override", q, re.I):
        return 60.0
    if re.search(r"(?:chang\w+|alter\w*|expand\w*) (?:the )?(?:name and (?:the )?)?(?:purposes?|intent)\b", q, re.I) and re.search(r"reserve|trust", q, re.I):
        return 66.6667
    return 50.0


# ------------------------------------------------------------------ whose question
DISTRICTS = {n: re.compile(rx, re.I) for n, rx in {
    "Contoocook Valley School District": r"contoocook valley|con-?val\b", "Exeter Region Cooperative School District": r"exeter (?:region|area|coop)\w*", "Fall Mountain Regional School District": r"fall mountain",
    "Governor Wentworth Regional School District": r"(?:governor|gov\.?) wentworth", "Hillsboro-Deering Cooperative School District": r"hillsboro(?:ugh)?-deering", "Jaffrey-Rindge Cooperative School District": r"jaffrey ?- ?rindge",
    "John Stark Regional School District": r"john stark", "Mascenic Regional School District": r"mascenic", "Mascoma Valley Regional School District": r"mascoma", "Monadnock Regional School District": r"monadnock regional",
    "Newfound Area School District": r"newfound (?:area|regional|school)", "Oyster River Cooperative School District": r"oyster river", "Pemi-Baker Regional School District": r"pemi-? ?baker", "Profile School District": r"profile (?:jr|junior|senior|school|high)",
    "Sanborn Regional School District": r"sanborn", "Shaker Regional School District": r"shaker reg", "Souhegan Cooperative School District": r"souhegan", "Timberlane Regional School District": r"timberlane",
    "White Mountains Regional School District": r"white mountains? reg", "Winnacunnet Cooperative School District": r"winnacunn?et", "Derry Cooperative School District": r"derry coop", "Hollis-Brookline Cooperative School District": r"hollis ?[-/] ?brookline",
    "Inter-Lakes Cooperative School District": r"inter-?lakes", "Winnisquam Regional School District": r"winnisquam", "Prospect Mountain School District": r"prospect mountain"}.items()}
_SCHOOL = re.compile(r"\bschool district\b|\b(?:shall|if|to see|does|authorize) (?:the )?(?:\w+ ){0,2}district\b|\bthe district (?:vote|will|raise|school|author|approve|appropriate)|school board|teachers?'? ?(?:'s)? association|education association", re.I)
_TOWN = re.compile(r"\btown\b(?! (?:clerk|hall|office))|selectm[ae]n|\bselect ?board|town council", re.I)
_PRECINCT = re.compile(r"\b(?:shall|if|that) (?:the )?(?:\w+ ){0,4}(?:precinct|(?:village|water|sewer|fire|lighting) district)\b", re.I)
_MARK = re.compile(r"^(?=.{4,95}$).*(?:school district|school ballot|school warrant|school meeting|school district meeting|town (?:of|meeting|warrant|ballot|election|articles|report)|selectmen|zoning).*$", re.I | re.M)


def _whose(q: str) -> str:
    """'school', 'town', 'precinct' or nothing, from the words of the question."""
    if _PRECINCT.search(q[:200]):
        return "precinct"
    s, t = _SCHOOL.search(q[:500]), _TOWN.search(q[:500])
    if s and t:
        return "school" if s.start() < t.start() else "town"
    return "school" if s else "town" if t else ""


def _named(text: str) -> str:
    """The cooperative district named first in a text."""
    found = [(m.start(), n) for n, rx in DISTRICTS.items() if (m := rx.search(text))]
    return min(found)[1] if found else ""


def _district(lines: list[str], town: str) -> str:
    """The cooperative district whose list this is, or nothing for the town's own school district: the last heading that names only one of the two decides."""
    own = re.compile(rf"\b{re.escape(town)}\W+(?:\w+\W+)?school", re.I)
    for line in reversed(lines):
        coop = _named(line)
        if bool(coop) != bool(own.search(line)):
            return coop
    return ""


def _section(t: str, marks: list, at: int, town: str) -> tuple[str, str]:
    """(school or town, cooperative) from the last headings before a place in the text."""
    near = [t[a:b] for a, b in marks if at - 12_000 < a < at][-12:]
    for line in reversed(near):
        side = _whose(line) or ("town" if re.search(r"\btown officers", line, re.I) else "")
        if side:
            return side, _district(near[-6:], town) if side == "school" else ""
    return "", ""


_HEADING = re.compile(r"\n\W{0,4}(?:(?:warrant|school|town|ballot) )?(?:article|question|amendment|[#H]? ?\d{1,2}[.):])", re.I)


def _beside(t: str, r: dict, later: dict | None) -> str:
    """What is printed right after a count: the rest of its line and the next lines up to the next article."""
    x = t[r["end"]:min(r["end"] + 160, later["start"] if later else len(t))]
    m = _HEADING.search(x)
    return re.sub(r"\s+", " ", x[:m.start()] if m else x)


_POLLED = re.compile(r"session|election|ballot|results?\b|meeting|minutes|tuesday|polls|voted", re.I)          # words beside a date that make it the day of a vote


def _read(f: Path) -> dict:
    """One volume: its counts with place, wording and nearby dates, and its warrants."""
    R, t, runs = volume(f.read_text(encoding="utf8", errors="replace"))
    ds, year, town = dates(t), report_year(f.stem), items()[f.stem][0]
    polls = [(at, d.isoformat()) for at, d in ds if d in _polls(year) and _POLLED.search(t[max(0, at - 60):at + 50])]
    marks = [m.span() for m in _MARK.finditer(t)]
    for r, later in zip(R, [*R[1:], None]):
        r["beside"] = _beside(t, r, later)
        before = [p for at, p in polls if 0 <= r["start"] - at <= 60_000]
        after = [p for at, p in polls if 0 < at - r["start"] <= 4_000]
        r["year"], r["poll"] = year, before[-1] if before else after[0] if after else None
        r["section"], r["coop"] = _section(t, marks, r["start"], town)
        r["section"] = r["side"] or r["section"]                       # "School Article 5"
        r["around"] = re.sub(r"\s+", " ", t[max(0, r["start"] - 160):r["end"] + 100])
    look_up(t, R, runs, ds)
    W = []
    for run in runs:
        a = run[0]["at"]
        near = [str(d) for p, d in ds if a - 3_000 <= p <= a + 200]
        side, coop = _section(t, marks, a + 1, town)
        W.append(dict(at=a, dates=near, years=run_years(run, ds), section=side, coop=coop, articles={h["no"]: h["words"][:1500] for h in run}))
    return dict(item=f.stem, rows=R, warrants=W, chars=len(t),
                sb2=len(re.findall(r"40 ?: ?1 ?3", t)), sessions=len(re.findall(r"deliberative|first session|second session", t, re.I)), default=len(re.findall(r"default budget", t, re.I)))


# ------------------------------------------------------------------ from counts to votes
def table(volumes: list[dict]) -> pd.DataFrame:
    """Every count of at least 60 votes with place, day, wording and kind."""
    out = []
    for v in volumes:
        town, listed = items()[v["item"]]
        own, coops = places().loc[town, "school"], [c for c in places().loc[town, "cooperatives"].split("|") if c]
        for r in v["rows"]:
            total = r["yes"] + r["no"]
            if total < 60 or not max(r["yes"], r["no"]) < 20_000:
                continue
            q = question(r["words"]) if not r["bare"] or r["looked_up"] else ""
            kind, amount, amount_kind = kind_of(q, r["words"]) if q else ("?", np.nan, None)
            side = "town" if kind == "land_use" else _whose(q) or r["section"] or "town"             # only towns decide on zoning
            coop = ""
            if side == "school":
                coop = _named(q[:400]) or ("" if own and re.search(rf"\b{re.escape(town)} school district", q, re.I) else r["coop"])
                if not own and not coop and coops:
                    coop = coops[0]
            name = coop or (own if side == "school" else town if side == "town" else "")
            out.append(dict(item=v["item"], town=town, listed=listed, line=r["line"], start=r["start"], form=r["form"], art=r["art"], headed=r["kind"], side=side, coop=bool(coop), name=name, poll=r["poll"],
                            yes=r["yes"], no=r["no"], uncut=r["uncut"], total=total, outcome=r["outcome"], mechanism=kind, amount=amount, amount_kind=amount_kind, q=q, words=r["words"], own=r["own"], bare=r["bare"] and not r["looked_up"], looked_up=r["looked_up"], around=r["around"], beside=r["beside"],
                            people=places().loc[town, "people"], sb2=v["sb2"], sessions=v["sessions"], default=v["default"]))
    d = with_days(pd.DataFrame(out))
    d["share"] = 100 * d["yes"] / d["total"]
    return d


_ROMAN = {r: str(n) for n, r in enumerate("I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI XVII XVIII XIX XX".split(), 1)}


def _number(art: str) -> str:
    return _ROMAN.get(str(art)) or re.sub(r"\D", "", str(art)).lstrip("0")


def fill_from_other_volumes(d: pd.DataFrame, volumes: list[dict]) -> pd.DataFrame:
    """Lists that give only article numbers: the warrant for that election stands in the report of the year before."""
    runs = defaultdict(list)
    for v in volumes:
        for w in v["warrants"]:
            days = {datetime.date.fromisoformat(x) for x in w["dates"]}
            runs[items()[v["item"]][0]].append((days, w["years"], w))
    d = d.copy()
    for (item, side, name, day), g in d[d["bare"] & d["art"].ne("") & d["headed"].ne("amendment")].groupby(["item", "side", "name", "day"]):
        want = {_number(a): i for a, i in zip(g["art"], g.index) if _number(a)}
        best = None
        for days, years, w in runs[g["town"].iloc[0]]:
            have = {_number(a): x for a, x in w["articles"].items()}
            got = len(set(want) & set(have)) / max(1, len(want))
            if day not in days and not (not days and years == {day.year}) or got < 0.6 or len(have) < 3:
                continue
            words = " ".join(list(w["articles"].values())[:6])
            if (_whose(words) or w["section"] or "town") != side:
                continue
            score = (round(got, 1), day in days, len(have))
            if best is None or score > best[0]:
                best = (score, have)
        if best:
            for n, i in want.items():
                if n in best[1] and fits(d.at[i, "own"], best[1][n]):
                    d.at[i, "q"], d.at[i, "words"], d.at[i, "looked_up"], d.at[i, "bare"] = question(best[1][n]), best[1][n], True, False
                    d.at[i, "mechanism"], d.at[i, "amount"], d.at[i, "amount_kind"] = kind_of(d.at[i, "q"], best[1][n])
    return d


_TWO_THIRDS = r"(?:2 ?/ ?3(?:rd)?s?|two[- ]thirds?|66 ?[.\d]* ?%|\?/3|%/3)"
_THREE_FIFTHS = r"(?:3 ?/ ?[5S](?:th)?s?|three[- ]fifths?|60 ?%|(?:60|sixty) percent)"
_NEED = r"(?:vote|ballot|majorit|requir|need|approv|to pass|passage|in favor)"
_SAYS = re.compile(rf"(?P<a>{_TWO_THIRDS}|{_THREE_FIFTHS})\)?[^.;)$]{{0,45}}{_NEED}|{_NEED}[^.;)$]{{0,30}}(?P<b>{_TWO_THIRDS}|{_THREE_FIFTHS})", re.I)


def printed_need(text: str) -> float:
    """The supermajority a report prints beside an article ("Bond, needs 2/3"), or nothing."""
    m = _SAYS.search(text)
    if not m:
        return np.nan
    return 66.6667 if re.fullmatch(_TWO_THIRDS, m["a"] or m["b"], re.I) else 60.0


_AT_MEETING = re.compile(r"voice vote|(?:hand|standing|card) (?:count|vote)|show of (?:hands|cards|voting)|voting cards|(?:by|a|the) secret ballot|secret ballot (?:vote|was)|yes[/ ]no ballot|"
                         r"polls? [^.;]{0,40}open(?:ed)?[^.;]{0,40}(?:for )?(?:at least )?(?:one|1|an) hour|polls? opened at (?:[6-9]|1[01]):\d\d ?p|counted the ballot|votes? cast at the meeting|amendment (?:pass|fail|carr|is |was )", re.I)
MONEY = ["bond", "property_tax", "budget"]


def cut_numbers(d: pd.DataFrame) -> pd.DataFrame:
    """Numbers that the machine cut in two ("NO 1 137"): of the readings with and without the rest, the one whose total comes closest to the other questions of the ballot."""
    d = d.copy()
    for i in d.index[d["uncut"].map(any)]:
        r = d.loc[i]
        ways = [(y, n) for y in (r["yes"], r["uncut"][0]) for n in (r["no"], r["uncut"][1]) if y is not None and n is not None]
        off = [abs((y + n) / (r["centre"] if r["cluster"] > 1 else r["big"]) - 1) for y, n in ways]
        if off[0] > 0.03 and min(off) < 0.5 * off[0]:
            d.loc[i, ["yes", "no"]] = ways[off.index(min(off))]
            d.at[i, "total"] = d.at[i, "yes"] + d.at[i, "no"]
            if r["cluster"] == 1:
                d.at[i, "centre"] = d.at[i, "total"]
    return d


def ballots_only(d: pd.DataFrame) -> pd.DataFrame:
    """Marks the counts of a ballot. On one ballot the totals of all questions lie close together; at a meeting they wander and are far smaller.

    centre: the total most counts of that day lie near. big: the usual ballot of that government in all volumes."""
    def centred(d: pd.DataFrame) -> pd.DataFrame:
        out = []
        for _, g in d.groupby(["item", "name", "day"], dropna=False, sort=False):
            t = g["total"].to_numpy(float)
            near = np.abs(t[:, None] / t[None, :] - 1) <= 0.12
            best = near.sum(axis=0).argmax()
            out.append(g.assign(centre=np.median(t[near[:, best]]), cluster=int(near[:, best].sum()), questions=len(g)))
        return pd.concat(out).sort_index()

    d = centred(d)
    own = d[~d["coop"]]
    usual = own[own["cluster"].ge(3)].drop_duplicates(["item", "name", "day"]).groupby("town")["centre"].quantile(0.75)
    d = cut_numbers(d.assign(big=d["town"].map(usual)))
    own = d[~d["coop"]]
    known = d["big"] >= 0.10 * d["people"]                                                             # the usual ballot of the town is known, and it is a ballot
    large = ~d["coop"] & known & (d["total"] >= 0.4 * d["big"]) & (d["centre"] < 0.4 * d["big"])       # counts of the ballot printed under the day of the first session
    if large.any():
        d = pd.concat([d[~large], centred(d[large])]).sort_index()
    seen = d[d["coop"]].groupby(["name", "yes", "no"])["town"].nunique()
    elsewhere = pd.Series([seen.get(k, 0) for k in zip(d["name"], d["yes"], d["no"])], index=d.index)
    town_alone = d["item"].map(own[own["cluster"].ge(3)].groupby("item")["centre"].median()).fillna(1.2 * d["big"])
    whole = ~d["coop"] | (elsewhere > 1) | (d["total"] > 1.25 * town_alone)
    two_sessions = d["sessions"].gt(0) | d["default"].gt(0) | d["mechanism"].eq("land_use")             # zoning is always voted by ballot (RSA 675:3)
    alone = ~two_sessions & (d["cluster"].lt(4) | d["cluster"].lt(0.75 * d["questions"]))
    small = ~d["coop"] & (d["centre"] < d["cluster"].ge(8).map({True: 0.25, False: 0.4}) * d["big"])
    # SB2 ballots began in March 1997. A meeting draws a few people in a hundred, a ballot far more.
    tiny = ~d["coop"] & (d["centre"] < 0.10 * d["people"]) & d["cluster"].lt(6) & ~(known & (d["centre"] >= 0.4 * d["big"]))
    of_ballot = d["cluster"].ge(5) & d["total"].between(0.88 * d["centre"], 1.12 * d["centre"])             # the minutes above may tell of a show of hands, but as many voted as on the other questions
    said = d["around"].str[:200].str.contains(_AT_MEETING) & ~of_ballot | (d["mechanism"].isin(MONEY) & (pd.to_datetime(d["day"]).dt.year < 1997))
    fits = d["yes"].gt(0) & d["no"].gt(0) & d["total"].between(0.65 * d["centre"], 1.35 * d["centre"]) & (d["cluster"].ge(3) | d["total"].between(0.55 * d["big"], 1.8 * d["big"]) | d["big"].isna() | d["coop"])
    d["why_not"] = np.select([d["name"].eq(""), d["bare"], d["day"].isna(), small | tiny | said, alone, ~whole, ~fits],
                             ["whose question it was is not clear", "no wording in the volume", "day not known", "a count at the meeting, not the ballot", "not clear that it is a ballot",
                              "one town's share of a cooperative district's vote", "the total does not fit the other questions of the day"], "")
    return d


def add_result(d: pd.DataFrame) -> pd.DataFrame:
    """Threshold and result. What the report prints comes before the general rule: a requirement printed for one bond of an election holds for the
    others that name none. For other questions a supermajority counts if it is printed in the article itself or if only it fits the printed result."""
    d = d.assign(share=100 * d["yes"] / (d["yes"] + d["no"]))
    d["threshold"] = [threshold(q, m, pd.Timestamp(x)) for q, m, x in zip(d["q"], d["mechanism"], d["day"])]
    bond = d["mechanism"].eq("bond")
    said = d[bond & d["need_printed"].notna()].groupby(["name", "day"])["need_printed"].agg(lambda s: s.mode().iloc[0])
    d.loc[bond, "threshold"] = [n if n == n else said.get((a, b), t) for a, b, n, t in zip(d.loc[bond, "name"], d.loc[bond, "day"], d.loc[bond, "need_printed"], d.loc[bond, "threshold"])]
    printed = d["outcome"].map({"won": True, "lost": False})
    for i in d.index[bond & printed.notna()]:                         # a report that prints an old requirement and the outcome of the new one
        r = d.loc[i]
        law = threshold(r["q"], "bond", pd.Timestamp(r["day"]))
        if (r["share"] >= r["threshold"]) != printed[i] and (r["share"] >= law) == printed[i]:
            d.at[i, "threshold"] = law
    for i in d.index[~bond & d["mechanism"].ne("governance") & d["need_printed"].notna()]:
        r, out = d.loc[i], printed[i]
        simple, enough = r["share"] > 50, r["share"] >= r["need_printed"] - 0.005
        in_article = pd.notna(r["page"]) or printed_need(f"{r['q']} {r['beside']}") == r["need_printed"]          # and not only in the minutes around it
        if in_article and (pd.isna(out) or enough == out) or pd.notna(out) and simple != out and enough == out:
            d.at[i, "threshold"] = r["need_printed"]
    d["computed"] = computed_result(d["yes"], d["no"], d["threshold"])
    d["clash"] = printed.notna() & printed.ne(d["computed"])
    return d


def one_per_article(d: pd.DataFrame) -> pd.DataFrame:
    """Of several counts for one article the last one stays when they are a first count and a recount (nearly the same numbers). When a wording
    was looked up by number for two different counts, the numbers were misread: those rows go."""
    gone = set()
    for (_, _, _, no), g in d.groupby([d["name"], d["day"], d["side"], d["art"].map(_number)]):
        if not no or len(g) < 2:
            continue
        rows = list(g.sort_values(["looked_up", "start"], ascending=[False, True]).itertuples())
        for i, a in enumerate(rows):
            for b in rows[i + 1:]:
                if (a.yes, a.no) == (b.yes, b.no) or fuzz.ratio(a.q[:300], b.q[:300]) <= 85:
                    continue
                apart = max(abs(a.yes - b.yes) / b.yes, abs(a.no - b.no) / b.no)
                if a.looked_up and b.looked_up and apart > 0.01:
                    gone |= {a.Index, b.Index}
                elif a.looked_up or apart < 0.08:
                    gone.add(a.Index)
    return d.drop(index=list(gone))


def once(d: pd.DataFrame) -> pd.DataFrame:
    """One row per vote. The same two numbers for the same government within a year are the same vote printed twice."""
    d = d.assign(_words=d["q"].str.len().clip(upper=400) - 200 * d["looked_up"] - 300 * d["clash"] + 100 * d["outcome"].ne(""), _year=[x.year for x in d["day"]])
    d = d.sort_values(["name", "yes", "no", "_words"], ascending=[True, True, True, False])
    d["copies"] = d.groupby(["name", "yes", "no", "_year"])["item"].transform("size")
    d["volumes"] = d.groupby(["name", "yes", "no", "_year"])["item"].transform("nunique")
    return d.drop_duplicates(["name", "yes", "no", "_year"]).drop(columns=["_words", "_year"]).sort_index()


PAGES = HERE / "nh_sb2_pages.csv"          # lists that the machine garbles, typed from the page pictures; page is the page of the PDF
FIXES = HERE / "nh_sb2_fixes.csv"          # item, line, yes, no, field, value, why: read in the volume; field "drop" leaves the row out, line 0 the whole volume


def with_pages(d: pd.DataFrame) -> pd.DataFrame:
    """Adds the lists typed from the page pictures. They replace everything the machine read for the same government and day."""
    p = pd.read_csv(PAGES, dtype={"art": str, "words": str})
    p["day"] = [datetime.date.fromisoformat(x) for x in p["day"]]
    typed = set(zip(p["name"], p["day"]))
    p = p.assign(line=0, start=range(len(p)), side=np.where(p["name"].str.contains("School District"), "school", "town"), q=p["words"], outcome=p["printed"].fillna(""), looked_up=False, why_not="", around="", beside="",
                 amount_kind=p["mechanism"].map({"bond": "principal", "property_tax": "annual_levy", "budget": "unknown"}), need_printed=p["need"].where(p["need"] > 50), town=p["name"])
    return pd.concat([d[[k not in typed for k in zip(d["name"], d["day"])]], p.drop(columns=["need", "printed"])], ignore_index=True)


def with_fixes(d: pd.DataFrame) -> pd.DataFrame:
    d = d.copy()
    where = {k: i for i, k in zip(d.index, zip(d["item"], d["line"], d["yes"], d["no"]))}
    f = pd.read_csv(FIXES, dtype=str, keep_default_na=False)
    gone = list(d.index[d["item"].isin(f.loc[f["line"].eq("0"), "item"])])
    for r in f.itertuples():
        i = where.get((r.item, int(r.line), int(r.yes), int(r.no)))
        if i is None:
            continue
        if r.field == "drop":
            gone.append(i)
        elif r.field == "day":
            d.at[i, "day"] = datetime.date.fromisoformat(r.value)
        else:
            d.at[i, r.field] = float(r.value) if r.field in ("yes", "no", "amount", "need_printed") else r.value
    return d.drop(index=gone)


def volumes() -> list[dict]:
    return [_read(f) for f in sorted((D / "txt").glob("*.txt")) if f.stem in items()]


def counts(vs: list[dict]) -> pd.DataFrame:
    """Every count with its wording, kind and printed requirement; why_not says why a count is not used."""
    d = ballots_only(fill_from_other_volumes(table(vs), vs))
    d["need_printed"] = [printed_need(w[:2500] + " " + o + " " + b) for w, o, b in zip(d["words"], d["own"], d["beside"])]
    d.loc[d["why_not"].eq("") & (~d["mechanism"].isin(MONEY) & d["q"].str.contains(_ADVICE) | d["q"].str.contains(r"non-? ?binding|advisory (?:only|article|question|vote|warrant)", case=False)), "why_not"] = "advice to somebody, or a question of the state"
    to_zero = (d["words"] + " " + d["beside"]).str.contains(r"as amended (?:with|to) (?:a )?\$ ?0\b", case=False)
    d.loc[to_zero & d["mechanism"].isin(MONEY), ["mechanism", "amount"]] = ["other", np.nan]
    borrowed = d["need_printed"].notna() & d["mechanism"].isin(["property_tax", "budget"]) & (d["words"].str.contains(r"\bbonds?\b|\bnotes?\b|borrow", case=False) | d["q"].str.contains(r"\blease", case=False)) & ~d["q"].str.contains(_OPERATING)
    d.loc[borrowed, ["mechanism", "amount_kind"]] = ["bond", "principal"]
    return d


def with_words(d: pd.DataFrame) -> pd.DataFrame:
    """Counts whose article the reader did not find, although the volume prints it, get its words from nh_sb2_fixes.csv (field "words")."""
    f = pd.read_csv(FIXES, dtype=str, keep_default_na=False)
    words = {(r.item, int(r.line), int(r.yes), int(r.no)): r.value for r in f[f["field"].eq("words")].itertuples()}
    d = d.copy()
    for i, k in zip(d.index, zip(d["item"], d["line"], d["yes"], d["no"])):
        if k in words:
            d.at[i, "q"], d.at[i, "words"], d.at[i, "why_not"] = words[k], words[k], ""
            d.at[i, "mechanism"], d.at[i, "amount"], d.at[i, "amount_kind"] = kind_of(words[k], words[k])
    return d


def votes(d: pd.DataFrame) -> pd.DataFrame:
    """One row per vote, with threshold and result."""
    d = with_words(d)
    return once(one_per_article(add_result(with_fixes(with_pages(d[d["why_not"].eq("")])))))


_SPEAKER = re.compile(r"(?:\b(?:With no further action|AMENDMENTS?:|Amendments?:|Results?:|Notes?[:;]?) )?(?:[A-Z][\w.'/-]*,? ){1,5}(?:motioned|made (?:a|the) motion|asked|spoke|stood|explained|presented(?! by)|addressed|advised|"
                      r"stated(?! (?:amount|sum|purpose))|noted|introduced|recognized|MOTIONED|MOVED|moved(?=,|$| (?:to (?:place|open|amend|accept|put|restrict|move)|this|the (?:article|question)|that|for|and)))")


_MOTION = re.compile(r"(?:(?<=[).?]) [A-Z][a-z]+ [A-Z][a-z]+)? (?:A |The |As this )?[Mm]otion(?= (?:carried|to (?:accept|adopt|restrict|place)|and second|was)|$)| Moved(?:,| for)")


_PETITIONERS = re.compile(r"((?i:\b(?:(?:up)?on (?:the |a )?petition|by (?:the )?petition|as petitioned|citizens petition|agreeable (?:to|by) a petition(?: signed)?))|^.{0,20}On behalf(?=[^:]{5,80}voters:)) ?(?i:of|by) ?(?!the [Vv]oters)(?=(?:the )?[A-Z]|loseph)"
                          r"(?:(?!(?i:\bto see\b|\bshall\b))[^:]){3,170}?(?:(?=:)|(?<= others)(?=\.)|[,.;]? ?(?=(?i:\b(?:to (?:see|amend|designate|direct|raise|the town|the conway|chapter)|for the town|shall|request|described|completion|as follows))\b|[“\"])|$)")
_ET_AL = re.compile(r"(?i:\b(by petition)),? (?:(?:and|from) )?(?:[A-Z][\w.'’-]*,? ){2,4}et al\.?")


_BODY = r"(?:Town|Schools?|District|State|Department|Church|Club|Realty|Trust|Corp\w*|Inc|LLC|Company|Co|Packaging|Holding|Title|Investments|Falls|Springs|Citizens|Recreation|Conservation|Commission|Board|Planning|Library|Association|Society|Farms?|Fanns|Brothers?|Tavern|Services?|Regional|County|New|Old|North|South|East|West|Registered|Sand|Gravel|Water|Works|Airport)"
_PERSON = rf"(?:(?:Mr|Mrs|Ms)\. )?(?!{_BODY}\b)[A-Z][a-z]+(?: [A-Z]\.)? (?!{_BODY}\b)[A-Z][a-z]+\b(?:, [SJ]r\.)?"
# people who own, sell, buy or gave the land or the thing that the article is about
_OWNER = re.compile(rf"\b((?:owned|donated) by|(?:property|land|estate|Estate) of|[Ss]ell to|purchase from|conveyed to|undersigned(?= [A-Z][a-z]+ [A-Z]\. [A-Z][a-z]+, and at least)|reimburse Selectman|Trust,(?= [A-Z][a-z]+ [A-Z][a-z]+, Trustee))"
                    rf" (?:{_PERSON}(?:(?: and/or | and |, ){_PERSON})*(?! {_BODY}\b)|Mr\. [A-Z][a-z]+\b)")
# First names, to find people whom no other word gives away: an owner, a buyer, a speaker, a candidate.
_FIRST = "|".join("""Aaron Adam Al Alan Albert Alexander Alfred Alice Allan Allen Amanda Andrea Andrew Angela Ann Anne Annie Anthony Arnold Arthur Barbara Barry
    Ben Benjamin Bernard Bette Betty Beverly Bill Bob Bonnie Brad Bradley Brenda Brett Brian Bruce Bryan Calvin Carl Carol Carolyn Catherine
    Cathy Charles Cheryl Chris Christina Christine Christopher Clarence Clifford Clyde Connie Craig Crystal Curtis Cynthia Dan Daniel Dave
    David Dawn Dean Deborah Debra Denise Dennis Diana Diane Don Donald Donna Doris Dorothy Douglas Duane Earl Ed Edmond Edna Edward Eileen
    Elizabeth Ellen Elmer Emily Eric Ernest Eugene Evelyn Everett Florence Frances Francis Frank Franklin Fred Frederick Gail Gary Gene
    Geoffrey George Gerald Gilbert Gina Gladys Glenn Gloria Gordon Greg Gregory Guy Harold Harry Harvey Heather Helen Henry Herbert Herman
    Howard Hugh Irene Irving Jack Jackie Jacob James Jane Janet Janice Jason Jay Jean Jeff Jeffrey Jennifer Jeremy Jerry Jesse Jessica Jill Jim
    Joan Joann Joanne Joe John Jon Jonathan Joseph Joshua Joyce Judith Judy Julia Julie June Justin Karen Karl Katherine Kathleen Kathryn Kathy
    Keith Kelly Ken Kenneth Kerrie Kevin Kimberly Kristen Kristin Kurt Kyle Larry Laura Lawrence Lee Leo Leon Leonard Leslie Lester Lillian
    Linda Lisa Lloyd Lori Louis Louise Lynn Marcia Margaret Maria Marie Marilyn Marion Marjorie Mark Martha Martin Mary Matthew Maureen Maurice
    Melissa Melvin Michael Michele Michelle Mike Mildred Nancy Nathan Neil Nicholas Nicole Norma Norman Pamela Patricia Patrick Paul Paula
    Peggy Peter Philip Phillip Phyllis Priscilla Rachel Ralph Randall Randy Rebecca Rene Richard Rita Robert Roberta Robin Rodney Roger Roland
    Ron Ronald Rose Roy Russell Ruth Sally Samuel Sandra Sara Sarah Scott Sean Sharon Sheila Shirley Stanley Stephanie Stephen Steve Steven
    Stuart Sue Susan Suzanne Sylvia Tammy Ted Teresa Terry Theodore Thomas Tim Timothy Tina Todd Tom Tracy Tyler Valerie Victor Victoria
    Vincent Virginia Walter Wanda Warren Wayne Wendy William""".split())
# What follows the name of a street, a building, a fund or a firm. Those names stay.
_THING = (r"(?:Streets?|St|Roads?|Rd|Drive|Dr|Lane|Avenue|Ave|Highway|Hwy|Way|Hill|Parks?|Parkway|Fields?|Playground|Pond|Brook|Bridge|River|Cent(?:er|re)|House|Building|Homestead|Circle|Court|"
          r"Beach|Island|Hall|Point|Lake|Village|Station|Estates|Place|Memorial|Scholarship|Fund|Mill|Zoning|Educational|Education|Elementary|Middle|High|Academy|Post|Athletic|Complex|Subdivision|Development|"
          r"Forest|Woods|Meadows?|Cemetery|Deere|Webster|Ineson|Hopkins|Motel|Auditorium|Room|Wing|Clinic|Hospital|Foundation|Fire|Police|Ambulance|Personnel|Local|Bank|Insurance|Property|Turnpike|Open|Food|Air|Web|Well|Stark|Greenleaf|La|barns?|building)")
_NAMED = re.compile(rf"(?<!St\. )(?<!Saint )\b(?:(?:Raymond )?(?!{_BODY}\b|{_THING}\b|The\b|And\b|Between\b|Council\b)[A-Z][a-z]+(?: [A-Z]\.?)? (?:and|&) )?(?:{_FIRST})(?: [A-Z]\.?)?(?:,? (?:and|&) (?!{_BODY}\b|{_THING}\b)[A-Z][a-z]+(?: [A-Z]\.?)?)?"
                    rf" (?!{_BODY}\b|{_THING}\b|(?:{_FIRST}) [A-Z][a-z])[A-Z][A-Za-z]*[a-z]\b(?:,? [SJ]r\b\.?)?(?!(?:'s|’s)?(?: [A-Z][a-z]+)? (?:{_BODY}|{_THING})\b)")


def title(q: str) -> str:
    """The article's own words, without the people who sign a petition, who own the land in question or who speak before or after the article in the minutes."""
    q = re.sub(r",? as proposed by (?:Mr|Mrs|Ms)\.? [A-Z]\w+ [A-Z]\w+|(?<= remove Selectman) [A-Z]\w+ [A-Z]\w+(?= as a member)", "", q)
    q = _PETITIONERS.sub(lambda m: re.sub(r"\W*On behalf$", "", m[1]) + ("" if m.string[m.end():m.end() + 1] in ("", ":", ".") else " "), q.replace("Mar: shall", "Marshall"))
    q = _ET_AL.sub(r"\1", q)
    q = _OWNER.sub(r"\1 a private person", q)
    q = re.sub(r"\bMr\. [A-Z][a-z]+['’](?=s? property)", "a private person's", q).replace("person'ss", "person's")
    q = re.sub(r"^.{0,90}?\bmade the motion (to|that)\b", lambda m: "To" if m[1] == "to" else "", q)
    q = re.sub(r"^.{0,80}?The Moderator (?:presented|read) .{0,160}?as follows: ", "", q)
    for later in (_SPEAKER, _MOTION):
        m = later.search(q, 40)
        q = q[:m.start()] if m else q
    q = re.sub(r"a private person(?:,? (?:and |& )?a private person)+", "private people", _NAMED.sub("a private person", q))
    q = re.sub(r"\b[Tt]he a private person(?= prope)", "a private person's", q)
    q = re.sub(r"(?<=.{40}) a private person (?:motioned|moved|seconded|made a motion)\b.*$", "", q)          # the minutes after the article
    return q[:400].strip()


def frame(k: pd.DataFrame) -> pd.DataFrame:
    """The columns of the study's lists."""
    words = k["q"].str.replace(r"\s+", " ", regex=True)
    not_money = pd.Series([lowers_tax(q) or bool(_DEPENDS.search(q)) and not _OPERATING.search(q) for q in words], index=k.index)
    token = k["amount"].le(1)                                              # one dollar, or none: the article only opens a fund
    mech = k["mechanism"].mask((not_money | token) & k["mechanism"].isin(MONEY), "other")
    k = k.assign(amount=k["amount"].mask(token))
    school = k["side"].eq("school")
    purpose = [("schools" if s else purpose_from_text(q)) for s, q in zip(school, words)]
    where = np.where(k["page"].notna(), " page " + k["page"].fillna(0).astype(int).astype(str), " line " + k["line"].astype(str))
    ref = k["item"] + where + " " + k["yes"].astype(int).astype(str) + "-" + k["no"].astype(int).astype(str)
    return pd.DataFrame(dict(
        source=SOURCE, source_ref=ref, state="NH", date=pd.to_datetime(k["day"]).dt.strftime("%Y-%m-%d"), gov_name=k["name"], gov_type=np.where(school, "school_district", "municipality"),
        district_kind=None, county=None, title=words.map(title), mechanism=mech, purpose=purpose, new_or_renewal=np.where(mech.eq("bond") | words.str.contains(_NEW), "new", "unknown"), amount=k["amount"],
        amount_kind=mech.map({"bond": "principal", "property_tax": "annual_levy", "budget": "unknown"}).where(k["amount"].notna()),
        yes=k["yes"].astype(float), no=k["no"].astype(float), threshold=k["threshold"], passed=k["computed"], passed_basis=np.where(k["outcome"].ne("") & ~k["clash"], "official", "computed"), covers="all")).reset_index(drop=True)


def load() -> pd.DataFrame:
    k = votes(counts(volumes()))
    return frame(k[~k["clash"]])


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch()
    else:
        save_extra(SOURCE, load(), public=True)
