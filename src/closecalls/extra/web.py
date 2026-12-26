"""One way to download: read the site's rules first, keep the pace it asks for, say who is asking, stop when refused.

    get(url, out)          a file, once; a file that is already there is not asked for again, and a site that has said no is left alone
    allowed(url)           what the rules and the terms say, without asking for the page
    terms(host)            what a site's terms say about programs, looked for once

Every request is written to data/raw/extra/requests.tsv. The rules are those of robots.txt (RFC 9309) for every program ("*")
and for Claude-User, the name under which Claude reads a page for a person. A site that turns away only the crawlers that
gather text for training models (ClaudeBot, GPTBot, CCBot ...) lets us in: nothing here trains a model.
"""
from __future__ import annotations

import fcntl
import html
import os
import re
import subprocess
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from ..geo import RAW

DIR = RAW / "extra"
AGENT = "natural-experiments-research/0.1"
NAMES = ("*", "claude-user")
# Sites whose terms keep programs out, though their robots files do not say so. We found this out by reading the terms.
TERMS = ("ecode360.com", "codepublishing.com", "municipal.codes", "scribd.com", "ballotready.org", "minnesota.publicradio.org", "patch.com", "yahoo.com", "deseret.com",
         "daytondailynews.com", "journal-news.com", "springfieldnewssun.com", "knoxpages.com", "richlandsource.com", "ashlandsource.com", "news5cleveland.com", "wcpo.com", "democratherald.com",
         "gazettetimes.com", "pressofatlanticcity.com", "wtol.com", "10tv.com", "wkyc.com", "littletonindependent.net", "coloradocommunitymedia.com", "theeveningleader.com", "westmilfordmessenger.com",
         "theintelligencer.net", "morningjournalnews.com", "heraldstaronline.com", "reviewonline.com", "salemnews.net", "sanduskyregister.com", "norwalkreflector.com", "advertiser-tribune.com",
         "weirtondailytimes.com", "mariettatimes.com", "newsandsentinel.com", "signalcleveland.org", "signalakron.org", "communityimpact.com", "abc6onyourside.com", "local12.com", "wtov9.com",
         "13abc.com", "cleveland19.com", "fox19.com", "wlwt.com", "lansingcitypulse.com", "nuggetnews.com", "iheart.com",
         "nbc4i.com", "fox8.com", "wdtn.com", "wtrf.com", "wktn.com", "wjer.com", "mankatofreepress.com", "ksl.com", "dayton247now.com", "boardbook.org",
         "midcountymemo.com", "starlocalmedia.com", "kxii.com", "vindy.com", "fox7austin.com",
         "michigan.gov", "brookings.edu", "libertycountyflsoe.gov", "votecalhounfl.gov",           # nbc4i.com to dayton247now.com refuse to show theirs
         "sos.mn.gov", "sos.state.mn.us", "mprnews.org",                                           # Minnesota's Secretary of State forbids scraping, on all its hosts
         "tea.texas.gov")                                                                          # Texas's education agency asks for written permission before any use
# Hosts of files that have no terms page of their own. For all others terms() looks for the terms first.
FILES = re.compile(r"(^|\.)(archive\.org|clarityelections\.com|commoncrawl\.org|wikipedia\.org|googleapis\.com|amazonaws\.com|windows\.net|quartexcollections\.com|finalsite\.net|cloudfront\.net|arcgis\.com|electionsfl\.org|cms\w*\.revize\.com)$")
PUBLIC = re.compile(r"\.(gov|edu|mil|us)(:443)?$")                                    # public bodies: their records are open by law, but the state of Michigan's terms still keep programs out
LINK = re.compile(r"terms.{0,3}(of|and|&|use|service|condition)|/terms|user.?agreement|visitor.?agreement|\btos\b|conditions of use|legal notice|disclaimer|/policies\b|\b(web ?site|site|web|internet|state) polic(y|ies)", re.I)
NO_LINK = re.compile(r"midterm|employ|advertis|/news/|/article|google\.com|column\.us|javascript:|mailto:|\b(x|twitter|facebook|instagram|youtube|linkedin|tiktok|pinterest)\.com|\.(pdf|docx?)$", re.I)
BAN = re.compile(r"""\b(software|any|use|using|or|other|by)\s+(web\s+|software\s+|automated\s+)?["\u201c\u2018']?(robots?|bots?|spiders?|scrapers?|crawlers?|rover)\b|automated\s+(means|device|process|system|script|agent|quer|access|tool|program|software|data|collection)
                     |automatic\s+(device|means|process|program)|(screen|data|database|web).?["\u201d]?\s?scrap(e|ing)|(may|will|shall|must)\s+not\s+(\w+\s+){0,4}scrape|\bscrap(es|ing),|caching,\s+scraping|spidering
                     |data\s+mining,\s+(data\s+gathering|robots|scraping|or\s+similar)|mining,\s+scraping|systematic(ally)?\s+(retriev|collect|download|copy)|(extract|scrape),\s+(scrape|harvest)""", re.I | re.X)
NOT_US = re.compile(r"password|votes?/ratings|digital engines|machine-readable instructions|add friends|vot(e|ing) by|systems? of records|telephone dialing|collection policy|automated tools in a manner that unreasonably", re.I)      # sentences on something else
SHUT = "*" * 1000                                 # "do not give this to an AI" (Content-Signal: ai-input=no) outweighs any "Allow: /" beside it
PAUSE = 2.0                                       # seconds between two requests to one host, unless its rules ask for more
REST = 60.0                                       # and after "too many requests" or "busy"


CHECK = re.compile(r"cf-challenge|Just a moment\.\.\.|awsWafCookie|_Incapsula_Resource|Radware Bot Manager|request is being verified|Enable JavaScript and cookies to continue|Pardon Our Interruption|altcha|Validating your request", re.I)

NO_PAGE = re.compile(r"\bblocked\b|request (was )?rejected|access (is )?denied|\bforbidden\b", re.I)      # a refusal that calls itself "200, all is well"


class Refused(Exception):
    """The site, or its rules, say no. Do not try another way in."""


def _site(url: str) -> str:
    """One name for a site, with or without "www."."""
    return urlsplit(url).netloc.lower().removeprefix("www.")


def _curl(url: str, out: Path, *args: str, seconds: int = 90) -> tuple[int, str]:
    """(answer, kind of file). Where the answer is that the page has moved: (answer, the new address)."""
    r = subprocess.run(["curl", "-sS", "--compressed", "--max-time", str(seconds), "-A", AGENT, "-o", str(out), "-w", "%{http_code}\t%{content_type}\t%{redirect_url}", *args, url],
                       capture_output=True, text=True)
    code, kind, moved = (r.stdout.split("\t") + ["", ""])[:3]
    return (int(code) if code.isdigit() else 0), (moved or kind) if r.returncode == 0 else r.stderr.strip()[:200]


def _parse(text: str) -> list[tuple[set[str], list[tuple[bool, str]], float]]:
    """Groups of a robots file: the names they speak to, their rules (allow?, path) and the pause they ask for."""
    groups, names, rules, pause, open_, shut = [], set(), [], 0.0, False, False
    for line in text.splitlines():
        key, _, value = line.split("#")[0].partition(":")
        key, value = key.strip().lstrip("\ufeff").lower(), value.strip()
        if key == "user-agent":
            if not open_ and names:
                groups.append((names, rules, pause))
                names, rules, pause = set(), [], 0.0
            names, open_ = names | {value.lower()}, True
        elif key in ("allow", "disallow"):
            open_ = False
            if value:
                rules.append((key == "allow", value))
        elif key == "crawl-delay":
            open_ = False
            pause = max(pause, float(re.sub(r"[^\d.]", "", value) or 0))
        elif key == "content-signal" and re.search(r"ai-input\s*=\s*no", value, re.I):
            shut = True                                                           # for all, wherever it stands: a college wrote it below the group of another crawler
    return groups + ([(names, rules, pause)] if names else []) + ([({"*"}, [(False, SHUT)], 0.0)] if shut else [])


def _fits(rule: str, path: str) -> bool:
    return re.match(re.escape(rule).replace(r"\*", ".*").replace(r"\$", "$"), path) is not None


def rules(host: str) -> tuple[list, str]:
    """The site's robots file, read once a day."""
    f = DIR / "_robots" / f"{host}.txt"
    f.parent.mkdir(parents=True, exist_ok=True)
    state = f.with_suffix(".state")
    if not state.exists() or time.time() - state.stat().st_mtime > 86400:
        code, kind = _curl(f"https://{host}/robots.txt", f, "-L", seconds=25)
        _log(host, f"https://{host}/robots.txt", code)
        state.write_text(f"{code}\t{kind}")
        time.sleep(1)
    code, _, kind = state.read_text().partition("\t")
    text = f.read_text(encoding="utf8", errors="replace") if f.exists() else ""
    if code == "200" and not re.search(r"<html|<!doctype", text[:2000], re.I):
        return _parse(text), "read"
    if code == "200" and (_is_check(text) or len(words := _words(text)) < 3000 and NO_PAGE.search(words)):
        return [], "no answer (a page that turns us away)"
    # 200 with a web page, or "bad request" from a file store: the site has no such file. RFC 9309 (2.3.1.3) reads every answer from 400 to 499
    # that way. We are stricter: 401, 403 and 429 count as a no.
    if code in ("400", "404", "410") or code == "200":
        return [], "none"
    return [], f"no answer ({code} {kind})"


def _by_rules(url: str) -> tuple[bool, float, str]:
    """(may we?, seconds between requests, why) by the list above and by the robots file, before anybody has looked for terms."""
    u = urlsplit(url)
    if any(f".{u.hostname}".endswith(f".{name}") for name in TERMS):
        return False, PAUSE, f"the terms of {u.netloc} keep programs out"
    groups, state = rules(u.netloc)
    if state.startswith("no answer"):
        return False, PAUSE, f"the rules of {u.netloc} could not be read: {state}"
    path, pause = (u.path or "/") + (f"?{u.query}" if u.query else ""), PAUSE
    for name in NAMES:
        found = [(len(p), ok) for names, rs, wait in groups if name in names for ok, p in rs if _fits(p, path)]
        pause = max([pause, *(wait for names, _, wait in groups if name in names)])
        if found and not max(found)[1]:
            return False, pause, f"the rules of {u.netloc} close {path[:80]} to {name}"
    return True, pause, state


def allowed(url: str) -> tuple[bool, float, str]:
    """(may we?, seconds between requests, why)"""
    ok, pause, why = _by_rules(url)
    if not ok:
        return False, pause, why
    host = urlsplit(url).netloc
    verdict, reason = terms(host, pause)
    return verdict == "open", pause, why if verdict == "open" else f"the terms of {host} keep programs out: {reason}"


def _noes(url: str) -> list[Path]:
    """Where a no of the site is written down. A file host may refuse one file and serve the next, any other site is left alone at the first no."""
    return [] if FILES.search(urlsplit(url).netloc) else [DIR / "_robots" / f"{n}.no" for n in (_site(url), f"www.{_site(url)}")]


def _open(url: str) -> tuple[bool, float, str]:
    """The same as allowed(), and a no for a site that has said no before."""
    for no in _noes(url):
        if no.exists():
            return False, PAUSE, f"the site has said no before, so it is left alone: {no.read_text()}"
    return allowed(url)


def _words(page: str) -> str:
    page = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", page)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", page)))


def _is_check(page: str) -> bool:
    """Did a check for browsers come in place of the page? One guard (Incapsula) also ends every complete page with its script, so there the words decide."""
    marks, words = {m.group().lower() for m in CHECK.finditer(page[:60_000])}, len(_words(page))
    few_links = len(re.findall(r"(?i)<a\b[^>]*\bhref", page)) < 10                              # a short page with a menu is a page, even if its contact form is guarded
    return bool(marks - {"_incapsula_resource"}) or bool(marks) and words < 1000 or "captcha" in page[:60_000].lower() and words < 1500 and few_links


def ban(words: str) -> str:
    """The first sentence of a site's terms that keeps programs out, or nothing."""
    for m in BAN.finditer(words):
        around = words[max(0, m.start() - 120): m.end() + 120]
        if not NOT_US.search(around):
            return around.strip()
    return ""


def terms(host: str, pause: float = PAUSE) -> tuple[str, str]:
    """("open" or "closed", why): what a site's terms say about programs. They are looked for once, behind the links of its home page, before anything else is taken.
    A site that does not let us read its home page or its terms counts as closed; one that links to no terms, as open. A public body's bare file server may have no home page to show."""
    f = DIR / "_terms" / f"{host.removeprefix('www.')}.txt"
    if FILES.search(host):
        return "open", "a host of files"
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        verdict, page = ("open", "no link to terms found"), f.with_suffix(f".{os.getpid()}.html")

        def look(u: str) -> tuple[int, str, str]:
            """(answer, page, why not). A page that the robots file of its own site closes is not opened, also not a page of terms."""
            ok, wait, why = _by_rules(u)
            if not ok:
                return 403, "", why
            try:
                code, _, _ = _ask(u, page, pause=max(pause, wait), seconds=40)
            except Refused as e:
                return 403, "", str(e)
            return code, page.read_text(encoding="utf-8", errors="replace") if page.exists() else "", f"{u} is refused ({code})"

        code, home, _ = look(f"https://{host}/")
        if code in (401, 403, 429) and not PUBLIC.search(host) or CHECK.search(home[:60_000]) and len(_words(home)) < 1000:
            verdict = "closed", f"the home page is refused ({code})"
        links = [urljoin(f"https://{host}/", html.unescape(a)).split("#")[0] for a, b in re.findall(r"""(?is)<a\b[^>]*href=["']([^"']+)["'][^>]*>(.*?)</a>""", home)
                 if LINK.search(a + " " + b) and not NO_LINK.search(a)]
        links.sort(key=lambda u: "terms" not in u.lower())                                      # "terms" before "disclaimer" and "policies"
        for u in list(dict.fromkeys(links))[:3]:
            code, text, why = look(u)
            words = _words(text)
            if code in (401, 403, 429):
                if "says nothing" not in verdict[1] or urlsplit(u).netloc == host:              # its own terms were read; a page of somebody else behind a check does not undo that
                    verdict = "closed", why
            elif ban(words):
                verdict = "closed", f"{u}: ... {ban(words)} ..."
                break
            elif verdict[0] == "open" and code == 200:
                verdict = "open", f"{u} says nothing against programs"
        page.unlink(missing_ok=True)
        f.write_text("\t".join(verdict))
    verdict, _, why = f.read_text().partition("\t")
    return verdict, why


def _log(host: str, url: str, code: int) -> None:
    DIR.mkdir(parents=True, exist_ok=True)
    with open(DIR / "requests.tsv", "a") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())}\t{host}\t{code}\t{url}\n")


def _ask(url: str, out: Path, *args: str, pause: float, seconds: int, may=_by_rules) -> tuple[int, str, str]:
    """(answer, kind, last address). One request at a time to one site, from all programs together. Where a page leads to another site, may() is asked about that one first."""
    (DIR / "_robots").mkdir(parents=True, exist_ok=True)
    for _ in range(8):
        with open(DIR / "_robots" / f"{_site(url)}.lock", "a+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.seek(0)
            last = float(f.read() or 0)
            time.sleep(max(0.0, last + pause - time.time()))
            Path(out).unlink(missing_ok=True)                                                   # an empty answer must not leave the page before it
            code, kind = _curl(url, out, *args, seconds=seconds)
            f.seek(0), f.truncate(), f.write(str(time.time() + (REST if code in (429, 503) else 0))), f.flush()
            _log(urlsplit(url).netloc, url, code)
        if code not in (301, 302, 303, 307, 308) or not kind.startswith("http"):
            break
        if _site(kind) != _site(url):
            ok, pause, why = may(kind)
            if not ok:
                raise Refused(f"{url} leads to {kind}: {why}")
            args = ()                                                                           # what was meant for the first site is not told to the second
        url = kind
    return code, kind, url


def get(url: str, out: Path, *args: str, pause: float | None = None, seconds: int = 90, least: int = 1, again: bool = False) -> Path:
    """Download `url` to `out`. Raises Refused where the rules or the site say no, and ValueError for a missing or short file."""
    out = Path(out)
    if out.exists() and not again:
        return out
    ok, wait, why = _open(url)
    if not ok:
        raise Refused(why)
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_name(out.name + ".part")
    try:
        code, kind, end = _ask(url, part, *args, pause=max(wait, pause or 0), seconds=seconds, may=_open)
    except Refused:
        part.unlink(missing_ok=True)
        raise
    no = DIR / "_robots" / f"{_site(end)}.no"
    size = part.stat().st_size if part.exists() else 0
    if code in (401, 402, 403, 407, 429, 503) or (code == 202 and size == 0):
        part.unlink(missing_ok=True)
        if code in (401, 403, 407):
            no.write_text(f"{code} from {url}")
        raise Refused(f"{code} from {url}")
    if code != 200 or size < least:
        part.unlink(missing_ok=True)
        raise ValueError(f"{code}, {size} bytes from {url} {kind[:120]}")
    if size < 400_000 and _is_check(part.read_text(encoding="utf-8", errors="replace")):
        part.unlink()
        no.write_text(f"a check for browsers at {url}")
        raise Refused(f"a check for browsers at {url}")
    part.rename(out)
    return out
