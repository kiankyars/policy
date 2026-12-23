"""Readers for the result files of twelve Ohio county boards of elections (used by oh_counties.py).

Each reader returns one dict per yes/no question: title, ylab, yes, nlab, no and, where the report gives them, check
figures: tv (its printed total votes), pct (its printed yes percentage) and note (anything that did not add up).
"""
from __future__ import annotations

import collections
import csv
import html
import io
import itertools
import re
import subprocess
import zipfile

NUM = r"(\d{1,3}(?:,\d{3})+|\d+)"
YES = re.compile(r"^\W*(for\b|yes\b|approve)", re.I)
NO = re.compile(r"^\W*(against\b|no\b|reject|disapprove)", re.I)
TV = re.compile(r"^\W*total votes(?: cast)?\W*?" + NUM + r"\b", re.I)
VOTE_FOR = re.compile(r"\(?\s*(\(?vote for\b|\(?vote \d|\(?one to be|\(?no\. to vote).*$", re.I)
SKIP = re.compile(
    r"^\W*$|^\W*(total|totals)\b|number of (precincts|under|over)|precincts? (reporting|reported|counted)|precincts$|"
    r"times (counted|cast|over|under)|candidate\s+(party|total)|over ?votes|under ?votes|^\W*choice\b|vote ?%|"
    r"^\W*(election|absentee|early|provisional|mail|day|in-person|in person|regular|abs)\b[\w \-/%]*$|contest totals|"
    r"unresolved|write-?in|^\W*(\(?with )?\d+ of \d+|page[: ]|https?://|official results|unofficial|summary report|"
    r"results report|election summary|registered voters|ballots cast|^\W*run ?(date|time)|report.?el|^\W*np\W*$|"
    r"^\s*\d{1,2}/\d{1,2}/\d{2,4}|statistics|voter turnout|^\s*votes\s+percent|party\s+total|cast votes|group detail|"
    r"^\s*\d[\d, ]*$|board of elections|elector group|ballots -|blank ballots|results as of", re.I)
BOILERPLATE = re.compile(
    r"summary for jurisdiction|(official|final) (election )?results|gems election|election results\b|report generated|"
    r"electionware|copyright|(butler|stark|lake|clermont|franklin|lorain) county, ohio|"
    r"^\W*(butler|stark|lake|clermont|franklin) county\W*$|\d\d:\d\d|board certified|official canvass|jurisdiction wide|"
    r"(special|general|primary)( election)?$|^\W*(january|february|march|april|may|june|july|august|september|october|"
    r"november|december)\b.{0,12}\d{4}|voters cast|cards cast|all counters|statement of votes|"
    r"^\W*(nonpartisan|non-partisan|democratic|republican|issues?|recount)\W*$", re.I)
RESULT = re.compile(r"\d ?%|(\. ){3,}.*\d|\.{4,}.*\d|\s{3,}[\d,]+\s+\d+\.\d\d\b")
COLUMN = re.compile(r"number of precincts|precincts reporting|total votes|vote for|times counted|with \d+ of \d+", re.I)


def _side(label):
    """('y' or 'n', the wording family), so that YES is only ever paired with NO and FOR with AGAINST"""
    if SKIP.search(label) or re.search(r"valid|candidate|petition|candidacy|declar|filed", label, re.I):
        return None
    m = re.match(r"\W*(for|yes|approve|approval|against|agasint|no|reject|rejection|disapprove)\b", label, re.I)
    w = m[1].lower() if m else ""
    return dict(yes=("y", 0), no=("n", 0), approve=("y", 2), approval=("y", 2), reject=("n", 2), rejection=("n", 2), disapprove=("n", 2), against=("n", 1), agasint=("n", 1)).get(
        w, ("y", 1) if w == "for" else None)


def pdf_text(f, crop=None):
    box = ["-x", str(crop[0]), "-y", "0", "-W", str(crop[1]), "-H", "2000"] if crop else []
    return subprocess.run(["pdftotext", "-layout", *box, f, "-"], capture_output=True, text=True, errors="replace").stdout


def pdf_lines(f):
    full = pdf_text(f).split("\f")
    two = [sum(len(COLUMN.findall(l)) > 1 for l in p.split("\n")) >= 2 for p in full]
    if not any(two):
        return [l for p in full for l in p.split("\n")]
    m = re.search(r"Page size:\s+([\d.]+) x", subprocess.run(["pdfinfo", f], capture_output=True, text=True).stdout)
    w = int(float(m[1])) if m else 612
    left, right, out = pdf_text(f, (0, w // 2)).split("\f"), pdf_text(f, (w // 2, w)).split("\f"), []
    for i, p in enumerate(full):   # two columns: a contest can run from the foot of one to the head of the next
        halves = two[i] and i < len(left) and i < len(right)
        out += left[i].split("\n") + right[i].split("\n") if halves else p.split("\n")
    return out


def _choice(l):
    """'For the Tax Levy . . . . 2,463   42.49' -> label, count, percent (no digits in the label; no fraction or %)"""
    d = re.search(r"\d", l)
    if not d or d.start() == 0 or l[d.start() - 1] not in " .":
        return None
    m, lab = re.match(NUM + r"(?![\d/.%])", l[d.start():]), re.sub(r"[ .]+$", "", l[:d.start()].strip())
    if not m or not lab[:1].isalpha():
        return None
    p = re.search(r"\b(\d{1,3}\.\d{1,2})\s?%?", l[d.start() + m.end():])
    return lab, int(m[1].replace(",", "")), float(p[1]) if p else None


def unwrap(lines):
    """a long label or heading runs over two lines: 'Against the Bond Issue and |   6,298   48.88% | Levy', '... Sales (Vote | for 1)'"""
    out = []
    for l in lines:
        last = out[-1].rstrip() if out else ""
        if re.match(r"\s*" + NUM + r"\s+\d+\.\d+ ?%", l) and re.match(r"\s*(for|against)\b[^\d%]*$", last, re.I) and not VOTE_FOR.search(last):
            out[-1] = last + "   " + l.strip()
        elif re.match(r"\s*(for )?\d+\)\s*$", l) and re.search(r"\(vote( for)?$", last, re.I):
            out[-1] = last + " " + l.strip()
        else:
            out.append(l)
    return out


def text(lines):
    """running reports of every vendor: a title, some counts, then the two choices in either order"""
    out, title, mid, pend, since, tv, after = [], [], [], None, 0, None, 0
    for l in unwrap(lines):
        l = re.sub(r"[\u00a0\t]", " ", l.replace("\xad", "-").replace("\u2010", "-")).rstrip()
        if not l.strip():
            continue
        m = TV.match(l)
        if m:
            n = int(m[1].replace(",", ""))
            if title and not re.search("cast", l, re.I):
                tv = n                                               # printed between the title and the choices
            else:
                if after > 0 and out and out[-1]["tv"] is None:
                    out[-1]["tv"] = n                                # printed after the choices
                after, title, tv = 0, [], None
            continue
        if re.search("contest totals", l, re.I):
            title = []
            continue
        after -= 1
        c = _choice(l)
        side = _side(c[0]) if c else None
        if side:
            if pend and pend["side"][0] != side[0] and pend["side"][1] == side[1]:
                a, b = (pend["v"], c) if side[0] == "n" else (c, pend["v"])
                out.append(dict(title=pend["t"] or " ".join(mid), ylab=a[0], yes=a[1], nlab=b[0], no=b[1], tv=tv, pct=a[2]))
                pend, title, mid, after, tv = None, [], [], 3 if tv is None else 0, None
            else:
                pend, since, mid = dict(side=side, t=" ".join(title).strip(), v=c), 0, []
            continue
        l = VOTE_FOR.sub("", l)
        drop = SKIP.search(l) or BOILERPLATE.search(l)
        if pend:
            since += 1
            if since > 3:
                pend, title, mid = None, [], []
            elif not drop:
                mid.append(re.sub(r"\s+", " ", l.strip()))
        if drop:
            continue
        if RESULT.search(l):                                         # a candidate's line closes the previous contest
            title, tv = [], None
            continue
        title = (title + [re.sub(r"\s+NP$", "", re.sub(r"\s+", " ", l.strip()))])[-6:]
    return out


def lorain(lines):
    """Lorain's reports for `text`: a few labels are misprinted; a title line that ends in 'General' or names write-in candidates would
    pass for a page heading, and an income tax rate ('ADD'L/.5%/5 YRS') for a candidate's share"""
    for a, b in ((r"(against the income) \S(?=\s{2})", r"\1 TAX"), (r"the 7 (?=district)", "the Seven "), (r"(/.*\bgeneral)\s*$", r"\1 /"),
                 (r"\bwrite-in\b", "Write in"), (r"\bagains the", "AGAINST THE"), (r"^\s*N0(?=\s)", "NO"), (r"^\s*\* (yes|no)\s*$", "")):
        lines = [re.sub(a, b, l, flags=re.I) for l in lines]
    return [l if re.search(r"\d\s+\d{1,3}\.\d+ ?%", l) else l.replace("%", " PERCENT") for l in lines]


def trumbull(f):
    """web pages printed to PDF: page marks are dropped, a rate's % sign must not make a title look like a result, and where a
    question is printed county by county ('Mahoning  Trumbull  Total') the total is kept and the question marked as whole"""
    out, columns = [], False
    for l in pdf_lines(f):
        if re.search(r"file:///|Election Results\s+Page \d+ of|ELECTION BALLOT\s*$|^\s*Precincts (Complete|Partially)|^\s*LEVY\s*$", l, re.I):
            continue
        if re.search(r"\w.*Trumbull\s+(Grand )?Total\s*$", l):
            columns = True
            continue
        columns = columns and not re.search("Number of Precincts", l)
        n = [int(x.replace(",", "")) for x in re.findall(r"(?<=\s)" + NUM + r"(?=\s|$)", l)]
        if columns and len(n) > 1:
            if re.match(r"\s*[\d,]+\s", l):                             # a long label stands on the line above its votes
                k = max(i for i, x in enumerate(out) if x.strip())
                l = out.pop(k).strip() + "   " + l.strip() if re.match(r"\s*(for|against)\b\D*$", out[k], re.I) else l
            if not re.match(r"\s*(for|against|yes|no)\b", l, re.I):
                continue
            assert n[-1] == sum(n[:-1]), l
            l = re.split(r"\s{2,}", l.strip())[0] + f" (all counties)   {n[-1]}"
        out.append(l.replace("%", " percent") if re.search("income tax", l, re.I) else l)
    return [{**q, "ylab": q["ylab"].replace(" (all counties)", ""), **({"scope": "whole"} if "all counties" in q["ylab"] else {})} for q in text(out)]


def mahoning(f):
    """summary reports; offices nobody filed for stand between the party ballots and the questions"""
    return text([l for l in pdf_lines(f) if not re.search(r"\*{5}|filed\b|precincts partially|^\s*(REP|DEM) For |^\s*(County Engineer|County Treasurer|Coroner|United States Senator)\s*$|\d{4} Special Election\s*$|County,? OH\s*$", l, re.I)])


def clarity(f):
    """summary.csv of the Clarity results site: one line per choice, in the order of the ballot"""
    with zipfile.ZipFile(f) as z:
        lines = csv.DictReader(io.StringIO(z.read("summary.csv").decode("utf-8-sig", "replace")))
        contests = [(k, list(g)) for k, g in itertools.groupby(lines, key=lambda x: x["contest name"])]
    out = []
    for name, rows in contests:
        side = {(_side(x["choice name"]) or "?")[0]: x for x in rows}
        if set(side) == {"y", "n"} and len(rows) == 2:
            y, n = side["y"], side["n"]
            out.append(dict(title=re.sub(r"\s+", " ", re.sub(r"\(Vote For.*", "", name)).strip(), ylab=y["choice name"].strip(), yes=int(y["total votes"]),
                            nlab=n["choice name"].strip(), no=int(n["total votes"]), tv=None, pct=float(y["percent of votes"])))
    return out


def live(f):
    """the vendor's results site that Butler County links to for 2017-2020: one table per contest, one row per choice"""
    out = []
    for b in open(f, encoding="utf-8", errors="replace").read().split('class="race-title">')[1:]:
        words, c = lambda x: _squash(html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r'(?s)<span[^>]*sr-only.*?</span>', "", x)))), []
        for r in b.split('class="content-row"')[1:]:
            w = [x for x in map(words, re.findall(r"(?s)<td[^>]*>(.*?)</td>", r)) if x]
            if len(w) >= 3 and re.fullmatch(NUM, w[1]):
                c.append((w[0], int(w[1].replace(",", "")), float(w[2].strip("%"))))
        s = [_side(x[0]) for x in c]
        if len(c) == 2 and all(s) and s[0][0] != s[1][0]:
            y, n = c if s[0][0] == "y" else c[::-1]
            out.append(dict(title=VOTE_FOR.sub("", words(b.split("</span>")[0])).strip(), ylab=y[0], yes=y[1], nlab=n[0], no=n[1], pct=y[2]))
    return out


def sovc(f):
    """Stark County's precinct 'Statement of Votes Cast': the last Total row of a contest is the county total"""
    num, rows, labels = lambda x: 0 if x == "-" else int(x.replace(",", "")), collections.OrderedDict(), {}
    for p in pdf_text(f).split("\f"):
        L = [l for l in p.split("\n") if l.strip()]
        i = next((k for k, l in enumerate(L) if re.search(r"Reg\.( ?Voters|\s+Times)", l)), None)
        if i is None:
            continue
        s = next((k for k, l in enumerate(L) if re.search(r"^\s*(Official|Unofficial).*Results|^\s*Final", l)), i - 2)
        t = re.sub(r"\s+", " ", " ".join(L[s + 1:i])).strip()
        y, n = re.search(r"\b(FOR|YES|For|Yes)\b", L[i]), re.search(r"\b(AGAINST|NO|Against|No)\b", L[i])
        if not y or not n:
            continue
        for l in L[i:]:
            m = re.match(r"\s*Total\s+(.*)$", l)
            w = m[1].split() if m else []
            try:
                tv, a, b = (num(w[k]) for k in (2, 3, 5))
            except (ValueError, IndexError):
                continue
            rows.setdefault(t, []).append((tv, a, b) if y.start() < n.start() else (tv, b, a))
        p, q = y.start(), n.start() if y.start() < n.start() else 999
        labels[t] = _squash(L[i][p:q] + " " + (L[i + 1][p:q] if re.search("Voters|Counted", L[i + 1]) else ""))
    out = []
    for t, r in rows.items():
        same = [sum(x[k] for x in r[:-1]) for k in range(3)] == list(r[-1])
        out.append(dict(title=t, ylab=labels[t], yes=r[-1][1], no=r[-1][2], tv=r[-1][0], note="" if same else "precincts do not add up"))
    return out


def grid(f, sheet, maxcol=None):
    if f.lower().endswith(".xls"):
        import xlrd
        wb = xlrd.open_workbook(f, on_demand=True)
        s = wb.sheet_by_index(int(sheet)) if sheet.isdigit() else wb.sheet_by_name(sheet)
        return [[s.cell_value(i, j) for j in range(min(maxcol or s.ncols, s.ncols))] for i in range(s.nrows)]
    import openpyxl
    wb = openpyxl.load_workbook(f, read_only=True, data_only=True)
    s = wb.worksheets[int(sheet)] if sheet.isdigit() else wb[sheet]
    return [list(r) for r in s.iter_rows(max_col=maxcol, values_only=True)]


def _n(v):
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(",", "")
    return float(s) if re.fullmatch(r"\d+(\.\d+)?", s) else None


def _y(v):
    return isinstance(v, str) and "%" not in v and bool(
        re.match(r"\W*(for\s*$|for (the|bond|income|tax|levy|issue|adoption|approval)|yes\s*$|approve)", v, re.I))


def _x(v):
    return isinstance(v, str) and "%" not in v and bool(re.match(r"\W*(against\b|no\s*$|reject)", v, re.I))


def _squash(v):
    return re.sub(r"\s+", " ", str(v)).strip()


def summary(X):
    """one row per choice: the title in the first text cell of a contest, then the vote channels, then their total"""
    out, title, pend = [], "", None

    def total(r):
        v = []
        for c in r:
            k = _n(c)
            if (k is None and v) or (v and k is not None and 0 < k < 1):
                break
            if k is not None:
                v.append(k)
        for k in range(len(v) - 1, 0, -1):
            if v[k] == sum(v[:k]) and v[k] > 0:
                return int(v[k])
        return int(v[0]) if len(v) == 1 or (len(v) == 2 and v[1] in (0, 1)) else 0 if v and sum(v) == 0 else None

    for r in X:
        t = [(j, c.strip()) for j, c in enumerate(r) if isinstance(c, str) and c.strip() and _n(c) is None]
        k = next((j for j, c in t if _y(c) or _x(c)), None)
        if k is None:
            if len(t) > 1 and t[0][0] <= 1:
                title = ""
            continue
        lead = [c for j, c in t if j < k]
        if lead:
            title, pend = _squash(" ".join(lead)), None
        c, v = str(r[k]), total(r[k + 1:])
        if v is None:
            continue
        if pend and _x(c) != _x(pend[0]):
            a, b = (pend, (c, v)) if _x(c) else ((c, v), pend)
            out.append(dict(title=title, ylab=a[0].strip(), yes=a[1], nlab=b[0].strip(), no=b[1]))
            pend = None
        else:
            pend = (c, v)
    return out


def wide(X):
    """one column per choice and one row per precinct, with subtotals and a grand total. The grand total is the column's
    largest value; where every subtotal covers all precincts, the whole column adds to an exact multiple of it."""
    h = max(range(min(len(X), 14)), key=lambda i: sum(_y(c) or _x(c) for c in X[i]))
    label = [_squash(c) if isinstance(c, str) else "" for c in X[h]]
    for j, (a, b) in enumerate(zip(label, label[1:])):      # November 2012 prints "THE TAX LEVY | AGAINST THE TAX LEVY"
        if a and b.upper() == "AGAINST " + a.upper():
            X[h] = [*X[h][:j], "FOR " + a, *X[h][j + 1:]]
    cell = lambda i, j: X[i][j] if j < len(X[i]) else None
    W, title, cur, out = max(map(len, X)), [], "", []
    for j in range(W):                                     # a title sits above the first of its choices, over several rows
        t = " ".join(_squash(cell(i, j)) for i in range(max(0, h - 4), h) if isinstance(cell(i, j), str) and cell(i, j).strip())
        cur = t if t and _n(t) is None else cur
        title.append(cur)
    ch = [(j, cell(h, j)) for j in range(W) if _y(cell(h, j)) or _x(cell(h, j))]
    pairs = list(zip(ch[::2], ch[1::2]))
    strict = len(ch) % 2 == 0 and all(_x(a[1]) != _x(b[1]) and b[0] - a[0] <= 3 for a, b in pairs)
    if not strict:
        pairs = [(a, b) for a, b in zip(ch, ch[1:]) if title[a[0]] == title[b[0]] and _x(a[1]) != _x(b[1]) and b[0] - a[0] <= 3]
    for a, b in pairs:
        (j, y), (k, x) = (a, b) if _x(b[1]) else (b, a)
        C = [[_n(cell(q, c)) or 0 for q in range(h + 1, len(X))] for c in (j, k)]
        T = [max(c) for c in C]
        times = [sum(c) / t if t else 0 for c, t in zip(C, T)]
        whole = all(abs(m - round(m)) < 1e-9 and (m >= 2 or t == 0) for m, t in zip(times, T))
        out.append(dict(title=title[min(j, k)], ylab=y.strip(), yes=int(T[0]), nlab=x.strip(), no=int(T[1]),
                        note="" if whole else f"column is {times[0]:.3f} and {times[1]:.3f} times its largest value"))
    return out


def channels(X):
    """Franklin, May 2019: each choice has a column per vote channel and one headed TOTAL; the GRAND TOTAL row counts"""
    g = next(r for r in X if any("GRAND TOTAL" in str(c) for c in r[:10]))
    t, c, v = "", "", collections.OrderedDict()
    for j in range(len(X[0])):
        t, c = _squash(X[0][j]) if X[0][j] else t, str(X[1][j]).strip() if X[1][j] else c
        if (_y(c) or _x(c)) and "TOTAL" in str(X[2][j]).upper():
            v.setdefault(t, {})["no" if _x(c) else "yes"] = int(g[j])
    return [dict(title=t, **q) for t, q in v.items() if len(q) == 2]


def stark(X):
    """Stark precinct workbook: 'contest, , choice' headers and a COUNTY TOTAL row"""
    T, body, out = X[-1], X[1:-1], []
    assert "COUNTY TOTAL" in str(T[0])
    c = [(j, [p.strip() for p in str(v).rsplit(",", 2)]) for j, v in enumerate(X[0]) if v is not None and str(v).count(",") >= 2]
    for (j, a), (k, b) in zip(c, c[1:]):
        if a[0] == b[0] and _y(a[2]) and _x(b[2]):
            s, t = [sum(int(_n(r[q]) or 0) for r in body) for q in (j, k)], [int(_n(T[q])) for q in (j, k)]
            out.append(dict(title=a[0], ylab=a[2], yes=t[0], nlab=b[2], no=t[1], note="" if s == t else "precincts do not add up"))
    return out


NEAR_STARK = ("Stark|Carroll|Columbiana|Mahoning|Portage|Summit|Wayne|Holmes|Tuscarawas|Medina|Ashland|Coshocton|Harrison|"
              "Jefferson|Trumbull|Richland|Knox|Huron|Lorain")


def overlap(lines):
    """whole-district totals: a title, a line of county names, then two rows whose last number is the sum of the others"""
    out, title, labs, rows, inside = [], [], [], [], False
    for l in lines:
        l = re.sub(r"[\u00a0\t]", " ", l).rstrip()
        if not l.strip():
            continue
        n = [int(x.replace(",", "")) for x in re.findall(r"(?<![\d.\-/])(\d{1,3}(?:,\d{3})+|\d+)(?![\d%/.\-])", re.sub(r"^\D*", " ", l))]
        lab = re.match(r"\s*((?:for|against)\b[A-Za-z .']*|yes\b|no\b)", l, re.I)
        head = re.search(rf"\b({NEAR_STARK})\w*\b.*\bTotal", l) or (
            re.search(rf"\b({NEAR_STARK})\b\s+({NEAR_STARK})", l) and not re.search("levy|district|school", l, re.I))
        if lab:
            labs.append(lab[1].strip())
        inside = inside or bool(head)
        if inside and (lab or labs) and len(n) >= 2 and sum(n[:-1]) == n[-1]:
            rows.append(n)
            if len(rows) == 2:
                a, b = rows[::-1] if len(labs) > 1 and NO.search(labs[0]) and YES.search(labs[1]) else rows
                out.append(dict(title=" ".join(title).strip(), yes=a[-1], no=b[-1], parts=f"{a[:-1]} {b[:-1]}"))
                title, labs, rows, inside = [], [], [], False
            continue
        if lab or head:
            continue
        if re.search(r"[\d,]+\s+[\d,]+\s+[\d,]+", l) or SKIP.search(l) or BOILERPLATE.search(l) or re.search(r"overlap report|official|candidates?$", l, re.I):
            if len(n) >= 3:
                title, labs, rows, inside = [], [], [], False
            continue
        if inside and not rows:
            title, labs, inside = [], [], False
        title = (title + [_squash(l)])[-3:]
    return out


def sheet_lines(f):
    if f.lower().endswith(".xls"):
        import xlrd
        rows = [[s.cell_value(i, j) for j in range(s.ncols)] for s in xlrd.open_workbook(f).sheets() for i in range(s.nrows)]
    else:
        import openpyxl
        rows = [r for s in openpyxl.load_workbook(f, read_only=True, data_only=True).worksheets for r in s.iter_rows(values_only=True)]
    show = lambda v: "" if v is None else str(int(v)) if isinstance(v, float) and v == int(v) else str(v).strip()
    return ["   ".join(x for x in map(show, r) if x) for r in rows]


def delaware(f):
    """a page per government: election (blank: same as the row above), issue, status, 'For: 246 | Against: 232'"""
    from bs4 import BeautifulSoup
    page, out, when = BeautifulSoup(open(f, "rb").read(), "lxml"), [], ""
    name = page.find("h1").get_text(" ", strip=True)
    for tr in page.find_all("tr"):
        c = [_squash(x.get_text(" ", strip=True)) for x in tr.find_all(["td", "th"])]
        if len(c) < 4 or (re.search("election", c[0], re.I) and re.search("issue", c[1], re.I)):
            continue
        when = c[0] or when
        m = re.search(r"(?:for|yes)\s*:?\s*([\d,]+).*?(?:against|no)\s*:?\s*([\d,]+)", c[-1], re.I)
        icon = " ".join(str(i.get("data-src") or i.get("src")) for i in tr.find_all("img")).lower()     # the status column is a picture
        out.append(dict(place=name, when=when, title=c[1], yes=int(m[1].replace(",", "")) if m else None,
                        no=int(m[2].replace(",", "")) if m else None,
                        result="Passed" if "thumb-pass" in icon else "Failed" if "thumb-fail" in icon else ""))
    return out


def book(f, n):
    """Franklin's canvass books of 2003 and 2004: the questions are the last n pairs of the 'Grand Total' lines"""
    v = [[int(x.replace(",", "")) for x in re.findall(NUM, l.split(":", 1)[1])] for l in pdf_text(f).split("\n") if "Grand Total" in l]
    flat, k = [], len(v)
    while len(flat) < 2 * n:
        k -= 1
        flat = v[k] + flat
    assert len(flat) == 2 * n, "the book's pages do not line up with the sheet"
    return list(zip(flat[::2], flat[1::2]))


def issue_list(f):
    """Franklin's certified issue lists: '#5 | subdivision and kind of levy | purpose | rate', wrapped over several lines.
    Returns {issue number: [subdivision, purpose, rate]}; issues listed for another county have no number and are left out."""
    out, key, start, lines = {}, None, [], pdf_text(f).replace("\f", "\n").split("\n")
    mark = r"\s*#\s?(\d+)\s?([A-Za-z]?)\b" if any(re.match(r"\s*#\s?\d", l) for l in lines) else r"\s{0,12}(\d{1,2})([A-Za-z]?)\s+(?=[A-Z])"
    for l in lines:
        if not l.strip() or re.search(r"^\s*#\s+Subdivision|certified|revised|^\s*page|^\s*\d+ of \d+", l, re.I):
            continue
        m = re.match(mark, l)
        if m:
            key, start = m[1] + m[2].lower(), []
            out[key] = ["", "", ""]
            l = " " * m.end() + l[m.end():]
        elif re.match(r"\s*overlap", l, re.I):
            key = None
        elif key and re.match(r"^\s{0,14}\S", l) and start and abs(len(l) - len(l.lstrip()) - start[0]) > 4 and not out[key][1]:
            key = None
        if not key:
            continue
        for p in re.finditer(r"\S+(?: \S+)*", l):
            if m and len(start) < 3 and (not start or p.start() > start[-1] + 8):
                start.append(p.start())
            c = max([i for i, s in enumerate(start) if p.start() >= s - 4] or [0])
            out[key][c] = (out[key][c] + " " + p[0]).strip()
    return out


def issue_table(f):
    """Lorain's issue lists of 2008-2018: ruled tables of number, subdivision, issue and purpose, followed by a copy in Spanish"""
    import pdfplumber
    out = {}
    with pdfplumber.open(f) as pdf:
        for p in pdf.pages[:6]:
            rows = [[_squash(c) for c in r if c is not None] for t in p.extract_tables() for r in t]      # None: a cell merged with its neighbour
            if any("COMPARTIMENTADO" in c for r in rows for c in r):
                break
            out.update({r[0].lower(): r[1:4] for r in rows if 3 <= len(r) <= 5 and re.fullmatch(r"\d{1,3}[A-D]?", r[0])})
    return out


def contents(f):
    """the contents page of Franklin's November 2007 workbook: 'Issue 03 Clinton', heading, purpose, rate"""
    out = {}
    for r in grid(f, "TOC"):
        m = re.match(r"Issue 0*(\d+)([A-D]?)\b", _squash(r[0]))
        if m:
            out[m[1] + m[2].lower()] = [_squash(c) for c in r[1:4] if c]
    return out
