"""One way to download: read the site's rules first, keep the pace it asks for, say who is asking, stop when refused.

    get(url, out)          a file, once; a file that is already there is not asked for again
    allowed(url)           what the rules say, without asking for the page

Every request is written to data/raw/extra/requests.tsv. The rules are those of robots.txt (RFC 9309) for every program ("*")
and for Claude-User, the name under which Claude reads a page for a person. A site that turns away only the crawlers that
gather text for training models (ClaudeBot, GPTBot, CCBot ...) lets us in: nothing here trains a model.
"""
from __future__ import annotations

import fcntl
import re
import subprocess
import time
from pathlib import Path
from urllib.parse import urlsplit

from ..geo import RAW

DIR = RAW / "extra"
AGENT = "natural-experiments-research/0.1"
NAMES = ("*", "claude-user")
# Sites whose terms keep programs out, though their robots files do not say so. We found this out by reading the terms.
TERMS = ("ecode360.com", "codepublishing.com", "municipal.codes", "scribd.com", "ballotready.org", "minnesota.publicradio.org", "patch.com", "news.yahoo.com")
SHUT = "*" * 1000                                 # "do not give this to an AI" (Content-Signal: ai-input=no) outweighs any "Allow: /" beside it
PAUSE = 2.0                                       # seconds between two requests to one host, unless its rules ask for more


class Refused(Exception):
    """The site, or its rules, say no. Do not try another way in."""


def _curl(url: str, out: Path, *args: str, seconds: int = 90) -> tuple[int, str]:
    r = subprocess.run(["curl", "-sSL", "--compressed", "--max-time", str(seconds), "-A", AGENT, "-o", str(out), "-w", "%{http_code}\t%{content_type}", *args, url],
                       capture_output=True, text=True)
    code, _, kind = r.stdout.partition("\t")
    return (int(code) if code.isdigit() else 0), kind if r.returncode == 0 else r.stderr.strip()[:200]


def _parse(text: str) -> list[tuple[set[str], list[tuple[bool, str]], float]]:
    """Groups of a robots file: the names they speak to, their rules (allow?, path) and the pause they ask for."""
    groups, names, rules, pause, open_ = [], set(), [], 0.0, False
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
            rules.append((False, SHUT))
    return groups + ([(names, rules, pause)] if names else [])


def _fits(rule: str, path: str) -> bool:
    return re.match(re.escape(rule).replace(r"\*", ".*").replace(r"\$", "$"), path) is not None


def rules(host: str) -> tuple[list, str]:
    """The site's robots file, read once a day."""
    f = DIR / "_robots" / f"{host}.txt"
    f.parent.mkdir(parents=True, exist_ok=True)
    state = f.with_suffix(".state")
    if not state.exists() or time.time() - state.stat().st_mtime > 86400:
        code, kind = _curl(f"https://{host}/robots.txt", f, seconds=25)
        _log(host, f"https://{host}/robots.txt", code)
        state.write_text(f"{code}\t{kind}")
        time.sleep(1)
    code, _, kind = state.read_text().partition("\t")
    text = f.read_text(encoding="utf8", errors="replace") if f.exists() else ""
    if code == "200" and not re.search(r"<html|<!doctype", text[:2000], re.I):
        return _parse(text), "read"
    # 200 with a web page, or "bad request" from a file store: the site has no such file. RFC 9309 (2.3.1.3) reads every answer from 400 to 499
    # that way. We are stricter: 401, 403 and 429 count as a no.
    if code in ("400", "404", "410") or code == "200":
        return [], "none"
    return [], f"no answer ({code} {kind})"


def allowed(url: str) -> tuple[bool, float, str]:
    """(may we?, seconds between requests, why)"""
    u = urlsplit(url)
    if any(f".{u.netloc}".endswith(f".{name}") for name in TERMS):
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


def _log(host: str, url: str, code: int) -> None:
    DIR.mkdir(parents=True, exist_ok=True)
    with open(DIR / "requests.tsv", "a") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())}\t{host}\t{code}\t{url}\n")


def get(url: str, out: Path, *args: str, pause: float | None = None, seconds: int = 90, least: int = 1, again: bool = False) -> Path:
    """Download `url` to `out`. Raises Refused where the rules or the site say no, and ValueError for a missing or short file."""
    out = Path(out)
    if out.exists() and not again:
        return out
    ok, wait, why = allowed(url)
    if not ok:
        raise Refused(why)
    host = urlsplit(url).netloc
    out.parent.mkdir(parents=True, exist_ok=True)
    lock = DIR / "_robots" / f"{host}.lock"
    with open(lock, "a+") as f:                                       # one request at a time per host, also across programs
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        last = float(f.read() or 0)
        time.sleep(max(0.0, last + max(wait, pause or 0) - time.time()))
        part = out.with_name(out.name + ".part")
        code, kind = _curl(url, part, *args, seconds=seconds)
        f.seek(0), f.truncate(), f.write(str(time.time())), f.flush()
        _log(host, url, code)
    size = part.stat().st_size if part.exists() else 0
    if code in (401, 402, 403, 407, 429, 503) or (code == 202 and size == 0):
        part.unlink(missing_ok=True)
        raise Refused(f"{code} from {url}")
    if code != 200 or size < least:
        part.unlink(missing_ok=True)
        raise ValueError(f"{code}, {size} bytes from {url} {kind[:120]}")
    if size < 400_000 and re.search(rb"(captcha|cf-challenge|Just a moment\.\.\.|awsWafCookie|_Incapsula_Resource|Radware Bot Manager|request is being verified)", part.read_bytes()[:60_000], re.I):
        part.unlink()
        raise Refused(f"a check for browsers at {url}")
    part.rename(out)
    return out
