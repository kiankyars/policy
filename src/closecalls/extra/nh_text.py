"""Reads the machine-read text of New Hampshire town reports: every printed yes and no count, with the article it belongs to.

The reports print results in many ways: "YES 484 NO 95", "137 YES 51 NO", "CARRIED 923-432", the two words on lines of their own, a copy
of the ballot with the counts written in, or one column of yes and one of no. pairs() finds the counts, heads() the article headings, and
volume() puts the two together. Where a list of results gives only article numbers, the wording comes from the warrant or the minutes printed
in the same volume that hold the same numbers. nh_sb2.py turns the result into votes.
"""
from __future__ import annotations

import datetime
import re
from bisect import bisect_left, bisect_right

from rapidfuzz import fuzz

D = r"[\dOolI|SB]"                                           # digits, and the letters that machines read in their place
NUM = rf"(?:\d{{1,2}} ?[,.] ?{D}{{3}}(?![\dA-Za-z])|{D}{{0,4}}\d{D}{{0,4}}(?![\dA-Za-z])|\d(?: \d){{1,3}}(?![\dA-Za-z]))"
YES = r"(?<![A-Za-z])(?:[YV][EeFfCcHhLlB][Ss5]|Y E S|Y ES|YE S|yes|ycs)(?![A-Za-z])"
NO = r"(?<![A-Za-z])(?:N[Oo0Q]|N O|no|n0)(?![A-Za-z])"
S1 = r"[^\w\n$]{0,9}(?:votes?|VOTES?)?[^\w\n$]{0,9}"         # between a word and its number on one line
SN = r"[^\w\n$]{0,9}(?:\n[^\w\n$]{0,9})?"                    # the same, the number may stand on the next line
OUT = r"(?:carried|passe[sd]|passes|adopted|approved|accepted|defeated|failed|fails|rejected|declined|foiled|lost)"
WON = re.compile(r"\b(carried|carries|passe[sd]|passes|adopted|approved|accepted|prevailed|in the affirmative)\b", re.I)
LOST = re.compile(r"\b(defeated|failed|fails|rejected|declined|foiled|lost|did not (?:pass|carry|receive|get)|in the negative|not (?:adopted|passed|approved)|does not pass)\b", re.I)


def flat(text: str) -> str:
    """Single spaces, no empty lines."""
    rows = (re.sub(r"^Ar-t[il1]c[l1]e\b", "Article", re.sub(r"\s+", " ", x).strip()) for x in text.split("\n"))
    return re.sub(r"^(\W*ARTICLE)\n(?=# ?\d)", r"\1 ", "\n".join(r for r in rows if r), flags=re.M)      # "ARTICLE" and "#10" on two lines


def number(s: str) -> int | None:
    s = re.sub(r"[\s,.]", "", s).translate(str.maketrans("OolI|SB", "0011158"))
    return int(s) if s.isdigit() else None


_AFTER_IT, _BEFORE_IT = re.compile(r"((?: \d{1,3}){1,3})(?![\d%]|[.,]\d)|\]"), re.compile(r"(?<![\d.,])(\d{1,2}) $")


def _uncut(t: str, a: int, b: int, before: bool) -> int | None:
    """The number at a:b with the digits standing beside it: "NO 1 137" is 1,137 and "8]" is 81. Which of the two readings is right is decided later, by the totals of the ballot."""
    m = _BEFORE_IT.search(t[max(0, a - 4):a]) if before else _AFTER_IT.match(t, b)
    return number(m[1] + t[a:b] if before else t[a:b] + (m[1] or "1")) if m else None


_BEFORE = [re.compile(rf"(?<![\d$.,/#-])({NUM}){S1}{YES}[^\w\n]{{0,12}}(?:and |votes?,? ?(?:and )?|to )?({NUM}){S1}{NO}(?!{S1}\d)"),
           re.compile(rf"(?<![\d$.,/#-])({NUM}){S1}{YES}[^\w\n]{{0,6}}\n[^\w\n]{{0,6}}({NUM}){S1}{NO}(?!{S1}\d)")]
_FAVOR = re.compile(rf"(?<![\d$.,/#-])({NUM}) (?:votes? )?(?:in favor|in the affirmative|for)\b[^\d\n]{{0,25}}\n?[^\d\n]{{0,25}}({NUM}) (?:votes? )?(?:opposed|against|in the negative|in opposition)", re.I)
_SCORE = re.compile(rf"\b{OUT}\b\W{{0,6}}(?:by (?:a )?(?:vote (?:of )?)?|vote:? ?)?({NUM}) ?(?:-|–|—|to|/) ?({NUM})(?![\d%-])", re.I)
_Y = re.compile(rf"{YES}{SN}({NUM})(?![%/]|[,.]\d)")
_N = re.compile(rf"{NO}{SN}({NUM})(?![%/]|[,.]\d)")
_N_LATE = re.compile(rf"[^\w\n]{{0,9}}{NO}[^\w\n]{{0,9}}\n(?:(?:[^\d\n]{{0,60}}|\W{{0,3}}(?i:article|question|amendment)[^\n]{{0,60}})\n){{0,2}}[^\w\n$]{{0,4}}({NUM})[^\w\n]{{0,4}}(?=\n)")     # "YES 369 NO", then another line, then 261
_NOT_NO = re.compile(r"(amendment|article|question|map|lot|route|chapter|account|form|tel|phone|section|rsa|page|item|unit|engine|warrant|district|ward|station|bill|case|plan|permit|check|resolution|"
                     r"ordinance|bond|policy|vol|contract|project|street|box|id|serial|model|parcel|precinct|table|schedule|note|federal|state|license)s?\.? ?$", re.I)


def pairs(t: str) -> list[dict]:
    """Every yes and no count in the text, with its place and the way it was printed."""
    out, used = [], []

    def free(a, b):
        return all(b <= x or a >= y for x, y in used)

    def add(a, b, y, n, form, end=None):
        yes, no = number(t[y[0]:y[1]]), number(t[n[0]:n[1]])
        if form == "score" and yes and 1990 < yes < 2031 and no is not None and (no < 100 or no == yes + 1):            # "2001-2002", "2003-26": years
            return
        if yes is not None and no is not None and free(a, b):
            used.append((a, b))
            out.append(dict(start=a, end=max(b, end or 0), yes=yes, no=no, form=form, uncut=tuple(_uncut(t, *x, form == "number first") for x in (y, n))))

    for rx, form in ((_BEFORE[0], "number first"), (_BEFORE[1], "number first"), (_SCORE, "score"), (_FAVOR, "in favor")):
        for m in rx.finditer(t):
            add(m.start(), m.end(), m.span(1), m.span(2), form)
    tok = [(m.start(), m.end(), "Y", m.span(1)) for m in _Y.finditer(t) if free(m.start(), m.end())]
    tok += [(m.start(), m.end(), "N", m.span(1)) for m in _N.finditer(t) if free(m.start(), m.end()) and not _NOT_NO.search(t[max(0, m.start() - 14):m.start()])]
    tok.sort()
    i = 0
    while i < len(tok):
        if tok[i][2] != "Y":
            i += 1
            continue
        j = i
        while j + 1 < len(tok) and tok[j + 1][2] == "Y" and tok[j + 1][0] - tok[j][1] < 400:
            j += 1
        k = j + 1
        while k < len(tok) and tok[k][2] == "N" and tok[k][0] - tok[k - 1][1] < 400:
            k += 1
        ys, ns = tok[i:j + 1], tok[j + 1:k]
        late = [(y, _N_LATE.match(t, y[1])) for y in ys]
        if ns and len(ys) == len(ns) and not any(m for _, m in late):
            form = "columns" if len(ys) > 1 else "ballot copy" if "\n" in t[ys[0][1]:ns[0][0]].strip() else "word first"
            for y, n in zip(ys, ns):
                add(y[0], y[1], y[3], n[3], form, n[1])
        else:
            for y, m in late:
                if m:
                    add(y[0], y[1], y[3], m.span(1), "number late", m.end())
            if ns and ns[0][0] - ys[-1][1] < 60:
                add(ys[-1][0], ys[-1][1], ys[-1][3], ns[0][3], "word first", ns[0][1])
        i = max(k, j + 1)
    return sorted(out, key=lambda d: d["start"])


_ORD = "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()
_ORD = {w: n for n, w in enumerate(_ORD, 1)} | {f"{ten}{dash}{one}".strip(): t + n for t, ten in ((20, "twenty"), (30, "thirty"), (40, "forty")) for n, one in enumerate(["", *_ORD[:9]]) for dash in ("-", " ")}
_HEAD = re.compile(
    r"^(?P<lead>[\W_]{0,4}(?:(?i:amended|corrected|warrant|special|town|school|district|ballot|petitioned|zoning|money|revised|the|2nd|second|building)\s+){0,2})"
    r"(?:(?P<word>[Aa][a-zA-Z1!]{4,8}|[A-Z]{6,8}|(?i:question|amendment|proposition|proposal))\.?\s*(?:N[oO]\.?|(?i:number)|#|//|tt|ff)*\s*[:\"“]?\s*"
    r"(?P<num>\d \d(?!\d|,\d)|\d{1,2}(?: ?[-.]? ?[A-Za-z](?![A-Za-z]))?(?!\d|,\d)|[IVXl]{1,5}(?![A-Za-z])|(?i:" + "|".join(sorted(_ORD, key=len, reverse=True)) + r")(?![A-Za-z]))"
    r"|(?P<sign>[#H]?\s?(?P<num2>\d \d|\d{1,2})[A-Za-z]?\s*[.:;,)\-–—]*\s*[\"“'(]*(?=(?:By |On |In )?(?:Shall|SHALL|To see|TO SEE|To |Are you|ARE YOU|By petition|BY PETITION|Petition|PETITION|"
    r"On (?:a |the )?petition|Submitted by|We the|If the|Do you|Will the|Is the|\(By|\(Petition))))"
    r"(?P<rest>.*)$", re.M)
_IN_A_LIST = re.compile(r"^ ?(?:, ?\d|\) ?[?.,;])")                # "warrant articles 12, 16, 19", "(Article 17)?": mentions
_GOES_ON = re.compile(r"^ ?[,(]? ?(is|are|was|were|be|passes|pass|fails|and|or|of|if|shall|will|would|by|in|to|on|as|has|have|that|which|not|above|below|had|through|thru|with|from|requires?|appropriation|cost|only|for|at)\b"
                      r"(?! see| hear| choose| raise| elect| authorize| adopt| the Town| the School)")
_RUNS_ON = re.compile(r"\b(?:in|by|under|of|to|if|unless|with|and|or|per|see|for|as|the|that|than|from|warrant)[ ,]*$", re.I)       # the line before ends so: the heading is only a mention
_THE_BUDGET = re.compile(r"^\W{0,3}(?:,|\()\W{0,2}(?:the |an? )?(?:\w+ )?(?:operating )?(?:budget|bond)\b(?!\W{0,3}(?:shall|to see))", re.I)         # "Article 4, the operating budget"
_ONLY_RESULT = re.compile(rf"^[\W_]*(?:{OUT}|as amended|as written|amended|was|town|school|articles?|voted|votes?|results?|the|by|yes|no|petition|recommended|majority|[\d\W])*$", re.I)


def heads(t: str) -> list[dict]:
    """Every article heading: its place, its number and where its own words begin."""
    out = []
    for m in _HEAD.finditer(t):
        w = (m["word"] or "").lower()
        if w:
            if w not in ("question", "amendment", "proposition", "proposal") and max(fuzz.ratio(w, "article"), fuzz.ratio(w, "articles")) < 71:
                continue
            if _IN_A_LIST.match(m["rest"]) or _GOES_ON.match(m["rest"]) or _THE_BUDGET.match(m["rest"]) or _RUNS_ON.search(t[max(0, m.start() - 40):m.start()].rstrip("\n")):
                continue
        n = m["num"] or m["num2"] or ""
        n = n if n.lower() in _ORD else n.replace(" ", "")
        n = str(_ORD[n.lower()]) if n.lower() in _ORD else n
        side = re.search(r"school|town", m["lead"] or "", re.I)
        out.append(dict(at=m.start(), no=n, body=m.end() - len(m["rest"]), kind="amendment" if w.startswith("amend") else "article", side=side[0].lower() if side else ""))
    # "Articles Passed" is "Article 8 Passed" with a misread number
    for m in re.finditer(rf"^[Aa]rticles\s+(?={OUT}\b)", t, re.M | re.I):
        out.append(dict(at=m.start(), no="?", body=m.end(), kind="article", side=""))
    out.sort(key=lambda h: h["at"])
    for a, h, b in zip([None, *out], out, [*out[1:], None]):
        if h["no"] == "?" and a and b and a["no"].isdigit() and b["no"].isdigit() and int(b["no"]) - int(a["no"]) == 2:
            h["no"] = str(int(a["no"]) + 1)
    return out


_MONTHS = "january february march april may june july august september october november december".split()
_DATE = re.compile(rf"\b({'|'.join(_MONTHS)})\.? ?(\d \d|\d{{1,2}})(?:st|nd|rd|th|\W{{0,3}})?,? {{0,2}}((?:1|I|l)9 ?9 ?\d|[2Z][0O][0O12] ?\d)\b", re.I)
_DATE_DAY = re.compile(rf"\b(\d \d|\d{{1,2}})(?:st|nd|rd|th|\W{{1,3}})? ?(?:day)? ?(?:of)? ?({'|'.join(_MONTHS)})\.?,? {{0,2}}((?:1|I|l)9 ?9 ?\d|[2Z][0O][0O12] ?\d)\b", re.I)
_DATE_NUM = re.compile(r"\b(\d{1,2})[/-](\d{1,2})[/-]((?:19|20)?\d\d)\b")


def dates(t: str) -> list[tuple[int, datetime.date]]:
    out = []

    def add(at, y, m, d):
        try:
            y = int(re.sub(r"\s", "", str(y)).translate(str.maketrans("IlZO", "1120")))
            out.append((at, datetime.date(y if y > 99 else y + (2000 if y < 50 else 1900), int(m), int(str(d).replace(" ", "")))))
        except ValueError:
            pass
    for m in _DATE.finditer(t):
        add(m.start(), m[3], _MONTHS.index(m[1].lower()) + 1, m[2])
    for m in _DATE_DAY.finditer(t):
        add(m.start(), m[3], _MONTHS.index(m[2].lower()) + 1, m[1])
    for m in _DATE_NUM.finditer(t):
        add(m.start(), m[3], m[1], m[2])
    return sorted(out)


_WORDS = re.compile(r"\b(shall|to see|raise|appropriat|are you|will vote|authorize)", re.I)


def _warrants(t: str, H: list[dict]) -> list[list[dict]]:
    """Runs of headings with words of their own and rising numbers: a warrant, or the minutes that go through it."""
    runs, last, at = [], 99, -10**9
    for k, h in enumerate(H):
        end = H[k + 1]["at"] if k + 1 < len(H) else len(t)
        words = t[h["body"]:end]
        n = int(re.sub(r"\D", "", h["no"]) or 0)
        if not n or len(words) < 50 or not _WORDS.search(words[:400]):
            continue
        if n < last or h["at"] - at > 25_000:
            runs.append([])
        runs[-1].append(dict(h, words=re.sub(r"\s+", " ", words[:2500]).strip()))
        last, at = n, h["at"]
    return runs


_IF = re.compile(r"\b(?:if|in the event|should|either of them)\b[^.;]{0,90}?\b(?:is|are|be|was|does|do)? ?(?:not )?(?:defeated|fails?|failed|pass(?:es|ed)?|approved|adopted)\b", re.I)      # "if Article 3 is defeated"
_NEXT = re.compile(r"^\W*(?:article|question|amendment)s?\W{0,3}(?:no\.?)?\W{0,3}(\d \d|\d{1,2})", re.I)


def _starred(t: str, p: dict) -> str:
    """Some reports put a star on the side that won: "YES 735 NO 736*"."""
    x = t[max(0, p["start"] - 2):p["end"]] + re.sub(r"\*[A-Za-z].*", "", t[p["end"]:p["end"] + 3].split("\n")[0])[:2]          # not a line of stars, nor a footnote
    no = {"word first": re.search(NO, x), "number first": re.search(rf"{NUM}{S1}{NO}", x)}.get(p["form"])
    i = x.find("*")
    if not no or x.count("*") != 1 or x[max(0, i - 1):i + 2] == " * ":
        return ""
    return "won" if i < no.start() - 1 else "lost"


def _outcome(t: str, p: dict, h: dict | None, bare: bool) -> str:
    """won, lost or nothing: what the report prints next to the count."""
    a = t.rfind("\n", 0, p["start"]) + 1
    b = t.find("\n", p["end"])
    b = len(t) if b < 0 else b
    follow, mine = [], re.sub(r"\D", "", h["no"]) if h else ""
    for x in t[b + 1:b + 220].split("\n")[:2]:
        m = _NEXT.match(x)
        if m and m[1].replace(" ", "") != mine:                              # the next article begins
            break
        follow.append(x)
    says = follow and re.match(r"\W*(the |this |amended |school |town )?(article|motion|question|pass|carrie|fail|defeat|adopt|approv|moderator|amendment|declared|vote|result|zoning|warrant|art\b)", follow[0], re.I)
    before, after = t[max(h["at"], p["start"] - 250):p["start"]] if h and bare else t[a:p["start"]], [t[p["end"]:b], " ".join(follow) if says else ""]
    if p["form"] == "score":
        before = t[p["start"]:p["end"]]
    star = _starred(t, p)
    for s in ([*after, before] if bare else [before, *after]):
        s = _IF.sub("", re.sub(r"\s+", " ", s))
        w, l = WON.search(s), LOST.search(s)
        if l and (not w or l.start() <= w.start() or "not" in l[0].lower()):
            return "lost"
        if w:
            return "won"
    return star


_SAID = re.compile(rf"\W*(?:the moderator declared )?(?:warrant )?article\W{{0,3}}(?:no\.?|number)?\W{{0,2}}(\d\d?)\W{{0,3}}(?:was |has |is )?(?:{OUT}|did not pass|does not pass)\b", re.I)          # "ARTICLE 13 PASSED" right after a count


_BEGINS = re.compile(r"^[\W_]*(?:(?:article )?\w{1,2}\W{1,4})?(?:shall (?:the|we)|to see (?:if|what)|are you in favor|to raise and|do you (?:favor|approve)|on (?:a |the )?petition of)\b", re.I | re.M)
_OFFICERS = re.compile(r"vote for (?:not more than )?(?:any )?(?:one|two|three|[1-9])\b|term expir", re.I)
_ASKS = re.compile(r"\b(shall|to see|see if|are you|will vote|do you|to choose|to raise|to authorize|to hear|to adopt|to amend|to establish|on petition|by petition|petition of)\b|^\W*the (?:town|(?:school )?district) voted (?:not )?to\b", re.I)


def _own_question(t: str, H: list[dict], ks: range, k: int, last: int, p: dict) -> int | None:
    """Where the question of a count begins when the heading next above it asks nothing: a number in the margin that was read into the middle of
    the article, or "Article IV" in the text of a zoning change. None where that cannot be told."""
    begins = [last + m.start() + re.match(r"[\W_]*", m[0]).end() for m in _BEGINS.finditer(t[last:p["start"]])]
    line = t[H[k]["body"]:t.find("\n", H[k]["body"])]
    titled = H[k]["kind"] == "article" and H[k]["no"].isdigit() and re.search(r"[A-Za-z]{3,}\W+[A-Za-z]{2,}", line)
    if not begins or _OFFICERS.search(t[begins[-1]:p["start"]]) or titled and _BEGINS.match(t[p["end"]:p["end"] + 300]):          # the last: "Article 4 - Teachers' contract, yes 1527, no 697. Shall the ..."
        return None
    inside = [H[i] for i in ks if H[i]["at"] > begins[-1] and H[i]["kind"] == "article" and H[i]["no"].isdigit()]
    apart = any(re.search(r"[A-Za-z]{2}", t[a["body"]:b["at"]]) for a, b in zip(inside, inside[1:]))         # two articles in between: the count is not that question's
    return None if apart else begins[-1]


def _page_turns(t: str, above: dict, h: dict) -> bool:
    """Whether a heading in the margin of a new page was read before the end of the article that began on the page before."""
    a, b = number(above["no"]), number(h["no"])
    return bool(a and b and b == a + 1 and re.search(r"\n\W{0,4}\d{1,3}\W{0,4}\n$", t[max(0, h["at"] - 12):h["at"]]))


def volume(text: str) -> tuple[list[dict], str, list[list[dict]]]:
    """All counts of a volume with article number, wording, printed outcome and place; the text; the warrants and minutes in it."""
    t = flat(text)
    P, H = pairs(t), heads(t)
    at = [h["at"] for h in H]
    runs = _warrants(t, H)

    def own(k, end):
        return t[H[k]["body"]:min(end, at[k + 1] if k + 1 < len(H) else len(t))]

    rows, last, asked, small = [], 0, None, []
    for p in P:
        ks = range(bisect_left(at, last), bisect_right(at, p["start"]))
        said = [k for k in ks if not _ONLY_RESULT.match(own(k, p["start"]))]
        k = said[-1] if said else ks[-1] if len(ks) else None
        if said and H[ks[-1]]["no"] != H[k]["no"] and p["start"] - at[ks[-1]] < 60 and not _page_turns(t, H[k], H[ks[-1]]):        # a list of results begins: "Amendment 1, yes 918"
            k = ks[-1]
        if k is not None and not _ASKS.search(own(k, p["start"])[:300]):      # "motion to restrict reconsideration of Article 9": its heading stands further up
            same = [q for q in ks if H[q]["no"] == H[k]["no"] and _ASKS.search(own(q, p["start"])[:300])]
            k = same[-1] if same else k
        after = _SAID.match(t, p["end"])
        named = [q for q in ks if after and H[q]["no"] == after[1] and _ASKS.search(own(q, p["start"])[:300])]
        k = named[-1] if named else k
        total = p["yes"] + p["no"]
        if k is None and asked is not None and max(small, default=total) < 0.5 * total:            # the counts since the heading were taken at the meeting that put the article on the ballot
            k = asked
        asked, small = (k, small + [total]) if k == asked else (k, [total])
        h = H[k] if k is not None else None
        begins = [last + m.start() for m in _BEGINS.finditer(t[last:p["start"]])] if h is None else []
        words = t[h["body"]:p["start"]] if h else t[begins[-1] if begins else max(last, p["start"] - 900):p["start"]]
        bare = h is None and not begins or bool(_ONLY_RESULT.match(words)) or not _ASKS.search(words[:400])
        in_margin = h is not None and k and at[k - 1] >= last and not re.search(r"[A-Za-z]{2}", t[H[k - 1]["body"]:h["at"]])         # "Article 19, Article 20, Article 21" without a word between them
        if bare and h and (in_margin or len(words) > 40):
            q = _own_question(t, H, ks, k, last, p)
            if q is not None:
                near = [H[i] for i in ks if H[i]["at"] <= q and not re.search(r"[A-Za-z]{2}", t[H[i]["body"]:q])]
                h, bare = near[0] if len(near) == 1 else None, False
                words = t[max(q, h["body"]) if h else q:p["start"]]
            elif in_margin:
                h, words = None, ""
        elected = [m.end() for m in _OFFICERS.finditer(words)] if h else []
        if elected and not any(p["start"] - len(words) + elected[-1] < H[i]["at"] for i in ks):          # the list of results begins with the officers: the article above them is from the minutes
            begins = [m.start() for m in _BEGINS.finditer(words) if m.start() >= elected[-1]]
            h, bare, words = None, not begins, words[begins[-1]:] if begins else ""
        rows.append(dict(p, line=t.count("\n", 0, p["start"]) + 1, art=h["no"] if h else after[1] if after else "", kind=h["kind"] if h else "", side=h["side"] if h else "", bare=bare, at=h["at"] if h else p["start"],
                         words=re.sub(r"\s+", " ", words).strip(), outcome=_outcome(t, p, h, bare), looked_up=False))
        last = p["end"]
    _columns(t, rows, H)
    _blocks(t, rows)
    _side_by_side(t, rows)
    for r in rows:
        r["own"] = r["words"]
    return rows, t, runs


_NAMED = re.compile(r"article\W{0,3}(?:no\.?)?\W{0,3}(\d ?\d?)[A-Za-z]?\W*$", re.I)
_LISTED = re.compile(rf"(?:^\W*article\W{{0,3}}\d ?\d?\W*{OUT}\W*\n){{3,}}", re.I | re.M)


def _columns(t: str, rows: list[dict], H: list[dict]) -> None:
    """Counts printed as one column of yes and one of no: the article numbers are a column of their own before them."""
    i = 0
    while i < len(rows):
        j = i
        while j + 1 < len(rows) and rows[j + 1]["form"] == "columns" and rows[i]["form"] == "columns" and rows[j + 1]["start"] - rows[j]["start"] < 400:
            j += 1
        if rows[i]["form"] == "columns" and j > i:
            before = t[max(0, rows[i]["start"] - 2500):rows[i]["start"]]
            nums = [(m[2].replace(" ", ""), "amendment" if m[1] else "article") for m in re.finditer(r"^\W*(?:article|question|(amendment)|art\.?)?s?\s*(?:no\.?)?\s*[#]?\s*(\d \d|\d{1,2})\W*$", before, re.M | re.I)]
            res = [("lost" if LOST.search(x) else "won") for x in before.split("\n") if re.fullmatch(rf"\W*{OUT}\W*", x, re.I)]
            n, by_order = j - i + 1, []
            for q, r in enumerate(rows[i:j + 1]):
                named = _NAMED.search(t[max(0, r["start"] - 30):r["start"]])
                if named:                                     # "ARTICLE #4" stands right before its yes
                    r["art"], r["kind"], r["bare"], r["words"], r["outcome"] = named[1].replace(" ", ""), "article", True, "", ""
                    continue
                q -= n                                        # counted from the end: the first rows may be zoning questions without a number
                (r["art"], r["kind"]), r["bare"], r["words"] = nums[q] if len(nums) >= -q else ("", ""), True, ""
                r["outcome"] = res[q] if len(res) >= -q else ""
                by_order.append(r)
            got = [(r["kind"] != "amendment", int(r["art"])) for r in by_order if r["art"]]
            if any(b <= a for a, b in zip(got, got[1:])) or len(got) < len(by_order) - 3:            # the numbers are out of order: the machine has mixed the columns
                for r in by_order:
                    r["art"], r["outcome"] = "", ""
        i = j + 1


def _blocks(t: str, rows: list[dict]) -> None:
    """A list "Article 2 Passed, Article 3 Defeated, ..." followed by as many counts, in the same order."""
    for m in _LISTED.finditer(t):
        names = re.findall(rf"(\d ?\d?)\W*({OUT})", m[0], re.I)
        mine = [r for r in rows if m.end() <= r["start"] < m.end() + 60 * len(names)]
        if len(mine) >= len(names) and mine[0]["start"] - m.end() < 80 and all(b["start"] - a["end"] < 40 for a, b in zip(mine[:len(names)], mine[1:len(names)])):
            for (no, said), r in zip(names, mine):
                r["art"], r["kind"], r["bare"], r["words"], r["outcome"] = no.replace(" ", ""), "article", True, "", "lost" if LOST.search(said) else "won"


def _side_by_side(t: str, rows: list[dict]) -> None:
    """Two or three articles on one line and their counts on the next, in the same order."""
    for m in re.finditer(r"^(?:[^\w\n]*(?:warrant )?article\W{0,3}\d ?\d?\b[^\w\n]*){2,4}\n([^\n]*)", t, re.I | re.M):
        names = re.findall(r"article\W{0,3}(\d ?\d?)", m[0][:m.start(1) - m.start()], re.I)
        mine = [r for r in rows if m.start(1) <= r["start"] < m.end()]
        if len(mine) == len(names):
            for no, r in zip(names, mine):
                r["art"], r["kind"], r["bare"], r["words"], r["outcome"] = no.replace(" ", ""), "article", True, "", ""


_PLAIN = re.compile(rf"\b(?:{OUT}|article|articles|question|yes|no|votes?|vote|total|results?|recommended|not|by|the|majority|required|needed|ballot|warrant|town|school|district|blanks?|recount|was|is|and|of|to|in|for|a|this|that|appropriat\w*|addition|operating|budget|selectm[ae]n|committee|board|sum|dollars|hundred|thousand|fiscal|year|said|special|separate|deliberative|session|finance|raised?)\b|[\W\d_]+", re.I)


def _telling(s: str) -> list[str]:
    """The words of a text that tell one article from another."""
    return [w.lower() for w in _PLAIN.sub(" ", s).split() if len(w) > 3]


def fits(own: str, words: str) -> bool:
    """Whether the few words printed beside a count agree with the article found elsewhere under the same number."""
    short = _telling(own)[-12:]
    text = words.lower()
    return len(short) < 2 or sum(w[:6] in text for w in short) >= 0.34 * len(short)


def run_years(run: list[dict], ds: list[tuple[int, datetime.date]]) -> set[int]:
    """The years named in the spring dates at the beginning and the end of a warrant or of minutes."""
    a, z = run[0]["at"], run[-1]["at"]
    return {d.year for p, d in ds if (a - 3_000 <= p <= a + 1_500 or z <= p <= z + 3_000) and d.month <= 5}


def look_up(t: str, rows: list[dict], runs: list[list[dict]], ds: list[tuple[int, datetime.date]]) -> None:
    """Wording for lists that give only numbers: the warrant or minutes of the same year and the same government in the same volume that hold
    most of the list's numbers, the nearest one before. A volume often holds next year's warrant too: a run whose dates name only another year
    is not used, and one without dates only if it stands shortly before the list. "Amendment 4" is a change of an ordinance, not article 4."""
    same = ("side", "section", "year", "kind")

    def no(r) -> str:
        return re.sub(r"\D", "", r["art"])

    i = 0
    while i < len(rows):
        a = rows[i]
        if not a["bare"] or not a["art"] or a["kind"] == "amendment":
            i += 1
            continue
        j = i
        while j + 1 < len(rows) and rows[j + 1]["bare"] and all(rows[j + 1][k] == a[k] for k in same) and rows[j + 1]["start"] - rows[j]["start"] < 3000 and int(no(rows[j + 1]) or 0) >= int(no(rows[j]) or 0):
            j += 1
        block = rows[i:j + 1]
        want = {no(r) for r in block} - {""}
        best = None
        for run in runs:
            have = {re.sub(r"\D", "", h["no"]): h for h in run}
            got = len(want & set(have)) / max(1, len(want))
            is_school = sum(bool(re.search(r"school district", h["words"][:300], re.I)) for h in run) > len(run) / 3
            years, gap = run_years(run, ds), a["start"] - run[-1]["at"]
            other = bool(a["section"]) and is_school != (a["section"] == "school")
            if got < 0.5 or years and a["year"] not in years or not years and not 0 < gap < 40_000:
                continue
            if other and (a["side"] or a["coop"] or len(want) < 10 or got < 0.8):            # the side was read from the last heading, which is sometimes a page of the other
                continue
            score = (round(got, 1) - 0.3 * other, bool(years), gap > 0, -abs(gap))
            if best is None or score > best[0]:
                best = (score, have)
        if best:
            for r in block:
                h = best[1].get(no(r))
                if h and fits(r["own"], h["words"]):
                    r["words"], r["looked_up"] = h["words"], True
        i = j + 1
