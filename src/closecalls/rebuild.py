"""Rebuild the study from the original sources.

    python -m closecalls.rebuild fetch       download everything that a script may download (about 11 GB on disk)
    python -m closecalls.rebuild govs        the list of governments and their ids
    python -m closecalls.rebuild votes       every vote file, into data/votes and data/interim/votes
    python -m closecalls.rebuild outcomes    home values, permits, population, budgets, traits, road deaths
    python -m closecalls.rebuild results     every table in data/results/real, docs/results.md and the data of the web page
    python -m closecalls.rebuild extra       the extra sources: their files, vote lists and tables, then every check in data/results/extra/real, docs/extra_sources.md and the data of the web page

Downloads are skipped where the file is already there; a few lists first ask the site which files it has. A source that fails does not
stop the others; failures are listed at the end, and the exit code is then 1.
"""
from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path

from .geo import RAW, SOURCES

HERE = Path(__file__).parent
VOTES = sorted(f.stem for f in (HERE / "votes").glob("*.py") if 'if __name__ == "__main__":' in f.read_text() and "save(\"" in f.read_text())
OUTCOMES = ["home_values", "permits_population", "schools", "ma_finance", "local_finance", "local_finance_ca", "local_finance_ny",
            "local_finance_pa", "baseline", "crashes"]        # the later ones read what the earlier ones wrote

EXTRA = sorted(f.stem for f in (HERE / "extra").glob("*.py") if 'if __name__ == "__main__":' in f.read_text() and "save_extra(" in f.read_text())
EXTRA_TABLES = ["test_scores", "police", "zip_outcomes", "tx_crashes", "rules_lists_a", "rules_lists_b", "west_records", "oh_income_taxes", "or_tax_tables", "mo_auditor_bonds", "tx_alcohol_status", "ar_alcohol_status"]

REAL = "--unblind"
RESULTS = [("analysis", REAL), ("method_test", REAL), ("explore", REAL), ("after_a_loss", REAL), ("look_alike_schools", REAL), ("added", REAL),
           ("school_tests", REAL), ("published_recipe",), ("report",), ("site_data",)]                                   # `added` reads what `analysis` wrote; the last two read all
CHECKS = [("extra.second_records", "--pairs"), ("extra.fresh", REAL), ("extra.why", "homes", "scores"), ("extra.around",), ("extra.closer", REAL), ("extra.settle",), ("extra.last", REAL), ("extra.later", REAL), ("extra.crimes",), ("extra.side", REAL), ("extra.rules", REAL), ("extra.second_records", REAL), ("extra.report",), ("extra.all_sources",), ("site_data",)]


def run(*args: str) -> bool:
    print("==", " ".join(args), flush=True)
    return subprocess.run([sys.executable, "-m", *args], check=False).returncode == 0


def fetch() -> list[str]:
    failed = [] if run("closecalls.geo", "fetch") else ["geo"]
    for name in [f"votes.{n}" for n in VOTES] + [f"outcomes.{n}" for n in OUTCOMES]:
        get = getattr(importlib.import_module(f"closecalls.{name}"), "fetch", None)
        try:
            print("==", name, flush=True)
            get() if get else print("   no download step")
        except (Exception, SystemExit) as e:                               # one closed site should not stop the rest
            print("   failed:", e)
            failed.append(name)
    return failed


def main(step: str) -> list[str]:
    if step == "fetch":
        return fetch()
    if step == "govs":
        missing = [n for n in SOURCES if not (RAW / n).exists()]
        if missing:
            print("These files are not in data/raw yet. Run `python -m closecalls.geo fetch` first (three files, 260 MB).")
        return missing or ([] if run("closecalls.geo", "build") else ["geo"])
    if step == "votes":
        return [n for n in VOTES if not run(f"closecalls.votes.{n}")]
    if step == "outcomes":
        return [n for n in OUTCOMES if not run(f"closecalls.outcomes.{n}", "build")]
    if step in ("results", "extra"):
        if step == "extra":
            bad = [f"{n} {what}" for n in EXTRA + EXTRA_TABLES for what in ("fetch", "build") if not run(f"closecalls.extra.{n}", what)]
        else:
            bad = []
        return bad + [n for n, *flags in (RESULTS if step == "results" else CHECKS) if not run(f"closecalls.{n}", *flags)]
    raise SystemExit(__doc__)


if __name__ == "__main__":
    bad = main(sys.argv[1] if len(sys.argv) > 1 else "")
    print("failed: " + ", ".join(bad) if bad else "done")
    sys.exit(bool(bad))
