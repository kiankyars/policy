"""Connecticut: local questions on November ballots, 2003 to 2025, and East Haddam's referendums on other days.

Sources
  2003 to 2015  the Secretary of the State's yearly "Questions on the ballot and returns" (PDF, one per November), listed at
                https://portal.ct.gov/sots/election-services/ballotquestions/ballot-question-archives. fetch() downloads them.
  2016 to 2025  the state's results site, https://electionhistory.ct.gov (also East Haddam's other votes from 2004 on). The site's
                robots.txt turns away AI training crawlers by name, so nothing here downloads from it: SITE_CSV below is the address of
                its own "download" button, to be opened by a person and saved as electionhistory_2025.csv.
  2025 wording  the site has none for 2025; typed into the label table from the towns' sample ballots, in ballot order
                (https://portal.ct.gov/sots/election-services/town-ballots/2025-general-election-sample-ballots). The order
                agrees with the results published by Cheshire, Fairfield, Southbury and Woodbury.
Town referendums held in spring (most budgets, many school bonds) are in no state list, apart from East Haddam's.

What the module's plain rule (a dollar amount or borrowing means a bond, everything else is governance) cannot settle is in
ct_local_labels.csv: questions left out and why, corrected counts and wording with their source, measures that several towns
voted on, and amounts where a question names more than one figure. "amount" is the borrowing the question authorizes; state
grants often repay part of it.

Threshold: more yes than no votes. Blank ballots do not count.
  any question, unless a law says otherwise: "a majority of all the votes so cast are in approval", C.G.S. 9-369
      https://www.cga.ct.gov/current/pub/chap_152.htm
  charters: C.G.S. 7-191(f), a majority at a regular election; at a special election the yes votes must also be 15% of the
      electors, but no charter vote here was held at one (a state or municipal election is a regular one, C.G.S. 9-1)
      https://www.cga.ct.gov/current/pub/chap_099.htm
  regional school bonds: C.G.S. 10-56, a majority "in the regional school district as a whole", so the towns are added up
  changes to a regional school plan: C.G.S. 10-47c, a majority in each town, so the row carries the town with the least support
      https://www.cga.ct.gov/current/pub/chap_164.htm
A town charter may ask for a minimum turnout at a referendum. That was not checked town by town; on a November ballot it
hardly ever matters. The sources give votes, not a verdict, so results are computed. A question decided by less than 0.5% is
recounted by law (C.G.S. 9-370a), and the counts here are the later ones where we could compare.
"""
from __future__ import annotations

import re
import subprocess
import time
import urllib.request
from pathlib import Path

import pandas as pd

from ..geo import RAW
from ..purpose import purpose_from_text
from ..schema import computed_result
from .common import save

DIR = RAW / "ct_local"
LABELS = Path(__file__).with_name("ct_local_labels.csv")
PDF = "https://portal.ct.gov/-/media/sots/electionservices/"
FILES = {2003: "electionresults/2003_nov_election/2003nov4ballotquestandreturnspdf.pdf",
         2004: "electionresults/2004_nov_election/2004ballotquestandreturnspdf.pdf",
         2006: "electionresults/2006_nov_election/2006ballotquestandreturnspdf.pdf",
         **{y: f"misc/{y}ballotquestandreturnspdf.pdf" for y in (2005, *range(2007, 2016))}}
DATES = {2003: "2003-11-04", 2004: "2004-11-02", 2005: "2005-11-08", 2006: "2006-11-07", 2007: "2007-11-06", 2008: "2008-11-04",
         2009: "2009-11-03", 2010: "2010-11-02", 2011: "2011-11-08", 2012: "2012-11-06", 2013: "2013-11-05", 2014: "2014-11-04",
         2015: "2015-11-03"}
SITE_CSV = ("https://ct.elstats.civera.com/api/download_search.csv?search=%7B%22global%22%3A%7B%22years%22%3A%7B%22from%22%3A1845"
            "%2C%22to%22%3A2026%7D%7D%2C%22ballotQuestions%22%3A%7B%22text%22%3A%22%22%2C%22types%22%3A%5B%5D%2C%22number%22%3A"
            "%22%22%2C%22divisions%22%3A%5B%5D%7D%2C%22voterStats%22%3Afalse%2C%22stages%22%3A%5B%5D%2C%22specialElectionsOnly"
            "%22%3Afalse%7D&division_type=grand_total")
SITE = "https://electionhistory.ct.gov/ballot_questions/view/"
NUM = r"\d[\d,.]*"
# A borough or city of the same name lies inside these towns, so the town is written out.
TOWN = {n: f"Town of {n}" for n in ("Groton", "Litchfield", "Newtown", "Stonington")}
TOWN |= {"Town Of Groton": "Town of Groton", "City Of Groton": "City of Groton", "Tolladn": "Tolland"}


def fetch() -> None:
    """Download the yearly PDFs. The site's table has to be saved by hand (see the docstring)."""
    DIR.mkdir(parents=True, exist_ok=True)
    for y, path in FILES.items():
        out = DIR / f"{y}.pdf"
        if not out.exists():
            req = urllib.request.Request(PDF + path, headers={"User-Agent": "natural-experiments-research/0.1"})
            out.write_bytes(urllib.request.urlopen(req, timeout=60).read())
            time.sleep(1)
    if not (DIR / "electionhistory_2025.csv").exists():
        print(f"open in a browser and save as {DIR / 'electionhistory_2025.csv'}:\n{SITE_CSV}")


def read_pdf(path) -> list[dict]:
    """Rows of one yearly returns file: town, question number, wording, yes, no. The files print a town's name once, sometimes
    on two lines ("EAST" above "HARTFORD"), and repeat it with CONT'D after a page break."""
    text = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, check=True).stdout
    rows, half = [], False
    for line in text.replace("\f", "\n").split("\n"):
        if not line.strip() or re.search(r"FROM THE OFFICE OF|30 Trinity Street|QUESTIONS ON THE BALLOT|^TOWN\s+Yes|Votes\s+Votes|"
                                         r"^\s*Page \d+\s*$|^TOWN\s*$", line):
            continue
        left = re.match(r"^(\.|[A-Za-z][A-Za-z.'’\- ]*?)(?=\s{2,}|\s+\d{1,2}\.|$)", line)
        name = left[1].strip(" .") if left and len(left[1]) <= 26 else ""
        body = line[len(left[1]):] if name or (left and left[1] == ".") else line
        name = re.sub(r"(?i)\s*\(?cont.?.?d\.?\)?$", "", name).strip()
        count = re.search(rf"\s({NUM})\s+({NUM})\s*$", body)
        new = re.match(r"^\s+(\d{1,2})\.{1,2}\s+(?:\d{1,2}\.\s+)?(.*)$", body)
        if new or (count and re.match(r'^\s+["“”]', body) and re.search(r"Shall", body)):      # two questions have no number
            town = name or (rows[-1]["town"] if rows else "")
            rows.append({"town": town, "n": int(new[1]) if new else (rows[-1]["n"] + 1 if rows and rows[-1]["town"] == town else 1),
                         "text": "", "yes": None, "no": None})
            body = new[2] if new else body
            count = re.search(rf"\s({NUM})\s+({NUM})\s*$", body)
            if count:
                rows[-1]["yes"], rows[-1]["no"] = (int(re.sub(r"[,.]", "", count[k])) for k in (1, 2))
                body = body[:count.start()]
            half = bool(name)
        elif name and half and name.isupper():                                                 # second line of the town's name
            rows[-1]["town"] += " " + name
            half = False
        elif rows and not name:
            half = False
        if rows:
            rows[-1]["text"] += " " + body.strip()
    return [{**r, "text": re.sub(r"\s+", " ", r["text"]).strip()} for r in rows]


def read_pdfs() -> pd.DataFrame:
    d = pd.concat([pd.DataFrame(read_pdf(DIR / f"{y}.pdf")).assign(date=DATES[y], ref=PDF + FILES[y]) for y in FILES], ignore_index=True)
    d["town"] = d.town.str.title()
    d = d[d.town != "Constitutional Amendment"]                                                # statewide
    d["key"] = d.date.str[:4] + " " + d.town + " Q" + d.n.astype(str)
    return d.assign(ref=d.ref + " " + d.town + " question " + d.n.astype(str))[["key", "ref", "date", "town", "text", "yes", "no"]]


def read_site() -> pd.DataFrame:
    s = pd.read_csv(DIR / "electionhistory_2025.csv", dtype=str)
    s = s[(s.question_type == "Local Question") & s.vote_channel.isna() & (s.election_date >= "2004")]
    v = s.assign(votes=pd.to_numeric(s.votes)).pivot_table(index="contest_id", columns="candidate_name", values="votes", aggfunc="first")
    d = s.drop_duplicates("contest_id").set_index("contest_id").join(v)
    # The site dates the municipal election of 7 November 2023 "26 December". Press reports of the same counts give the right day.
    date = d.election_date.str[:10].replace("2023-12-26", "2023-11-07")
    return pd.DataFrame({"key": d.index, "ref": SITE + d.index, "date": date, "town": d.district_name, "text": d.question_text.fillna(""),
                         "yes": d["Yes"], "no": d["No"]}).reset_index(drop=True)


def _clean(text: str) -> str:
    """Undo letters garbled by the site, and drop the quotes and the file path the PDFs print around a question."""
    try:
        text = re.sub(r"[‚¬√][^\s\w]{0,2}[^\x00-\x7f]*", lambda m: m[0].encode("mac_roman").decode("utf8"), text)
    except (UnicodeEncodeError, UnicodeDecodeError):
        pass
    text = re.sub(r"\(g:\\.*$|\[see summary.*$", "", text)
    return re.sub(r"\s+", " ", text).strip().strip("“”\"'‘’ ")


def _mechanism(text: str) -> str:
    t = text.lower()
    if re.search(r"marijuana|cannabis", t):
        return "cannabis"
    if re.search(r"alcohol|liquor|beer permit", t):
        return "alcohol"
    if re.search(r"budget of \$", t):
        return "budget"
    if re.search(r"\$ ?\d|bonds? (issu\w+ )?authoriz", t) or ("bond" in t and "charter" not in t):
        return "bond"
    return "governance"


def _amount(text: str) -> float | None:
    """The dollar figure, if the question names exactly one and it is not the new total of an earlier authorization."""
    if re.search(r"(?i)increas\w* [^$]*\bto \$", text):
        return None
    found = set()
    for m in re.finditer(r"\$\s?(\d[\d,.']*)(\s*million)?", text, flags=re.I):
        n = m[1].replace("'", "").rstrip(".,")
        n = re.sub(r"\.\d\d$", "", n) if re.search(r",\d{3}\.\d\d$", n) else n
        found.add(float(n) * 1e6 if m[2] else float(re.sub(r"[.,](?=\d{3}(?:\D|$))", "", n).replace(",", "")))
    return found.pop() if len(found) == 1 else None


def load() -> pd.DataFrame:
    d = pd.concat([read_pdfs(), read_site()], ignore_index=True)
    lab = pd.read_csv(LABELS, dtype=str).set_index("key")
    extra = lab.index.difference(d.key)                                                        # one town's count typed in by hand
    assert list(extra) == ["Andover 2021"], list(extra)
    d = pd.concat([d, pd.DataFrame({"key": extra, "ref": lab.note[extra].str.extract(r"(https?://\S+)")[0].tolist(), "date": "2021-11-02",
                                    "town": "Andover", "text": ""})], ignore_index=True).set_index("key")
    assert d.index.is_unique
    d = d.join(lab.drop(columns=["yes", "no"])).fillna({"text": ""})
    for c in ("yes", "no"):
        d[c] = pd.to_numeric(lab[c]).reindex(d.index).combine_first(pd.to_numeric(d[c]))
    d = d[d.use != "no"].copy()

    d["title"] = d.question.fillna(d.text).map(_clean)
    d["mechanism"] = d.mechanism.fillna(d.title.map(_mechanism))
    default = d.mechanism.map({"budget": "general", "other": "other"}).fillna("unknown")
    d["purpose"] = d.purpose.fillna(pd.Series([purpose_from_text(t, x) if m in ("bond", "property_tax", "budget", "other") else "other"
                                               for t, m, x in zip(d.title, d.mechanism, default)], index=d.index))
    money = d.mechanism.isin(["bond", "property_tax", "budget"])
    d["amount"] = [None if not k else float(a) if pd.notna(a) else _amount(t) for a, t, k in zip(d.amount, d.title, money)]
    d["amount_kind"] = d.mechanism.map({"bond": "principal", "property_tax": "rate_mills"}).fillna("unknown").where(d.amount.notna())
    d["gov_name"] = d.gov_name.fillna(d.town.replace(TOWN))
    d["gov_type"] = d.gov_type.fillna("municipality")
    d["new_or_renewal"] = d.mechanism.isin(["bond", "property_tax"]).map({True: "new", False: "unknown"})

    # Measures that several towns voted on: add the towns up, or keep the town with the least support where each must agree.
    joint = d[d.joint.notna()]
    rows = [d[d.joint.isna()]]
    for tag, g in joint.groupby("joint"):
        one = g.loc[[(g.yes / (g.yes + g.no)).idxmin()]].copy()
        if tag.endswith(":sum"):
            one[["yes", "no"]] = g[["yes", "no"]].sum().to_numpy()
        one["ref"] = f"{tag}: " + ", ".join(f"{t} {y:.0f}-{n:.0f}" for t, y, n in zip(g.town, g.yes, g.no)) + f" | {g.ref.iloc[0]}"
        rows.append(one)
    d = pd.concat(rows)
    d["source"], d["source_ref"], d["state"], d["threshold"], d["passed_basis"] = "ct_local", d.ref, "CT", 50, "computed"
    d["passed"] = computed_result(d.yes, d.no, d.threshold)
    return d.reset_index(drop=True)


if __name__ == "__main__":
    save("ct_local", load(), public=True)
