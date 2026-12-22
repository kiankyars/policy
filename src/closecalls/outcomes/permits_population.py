"""Housing permits and population by local government and year.

    python -m closecalls.outcomes.permits_population fetch|build|check
"""
from __future__ import annotations

import subprocess
import sys
import time

from closecalls.geo import RAW

BPS, POP = RAW / "bps", RAW / "popest"
FETCH = RAW.parents[1] / "src" / "closecalls" / "fetch.sh"
YEARS = range(1980, 2026)
REGIONS = {"ne": "Northeast", "mw": "Midwest", "so": "South", "we": "West"}
BPS_WEB = "https://www2.census.gov/econ/bps"
POP_WEB = "https://www2.census.gov/programs-surveys/popest"


def sources() -> list[tuple[str, object]]:
    """Every file the build and the checks read: (web address, where it goes)."""
    s = [(f"{BPS_WEB}/Place/{name}%20Region/{r}{y}a.txt", BPS / "place" / f"{r}{y}a.txt")
         for y in YEARS for r, name in REGIONS.items()]
    s += [(f"{BPS_WEB}/State/st{y}a.txt", BPS / "state" / f"st{y}a.txt") for y in YEARS]
    s += [(f"{BPS_WEB}/Documentation/placeasc.pdf", BPS / "placeasc.pdf")]
    s += [(f"{POP_WEB}/tables/1990-2000/cities/totals/su-99-10_us.zip", POP / "su-99-10_us.zip"),
          (f"{POP_WEB}/datasets/2000-2010/intercensal/cities/sub-est00int.csv", POP / "sub-est00int.csv"),
          (f"{POP_WEB}/datasets/2010-2020/intercensal/cities/sub-est2020int.csv", POP / "sub-est2020int.csv"),
          (f"{POP_WEB}/datasets/2020-2025/cities/totals/sub-est2025.csv", POP / "sub-est2025.csv"),
          (f"{POP_WEB}/tables/1990-2000/2000-subcounties-evaluation-estimates/sc2000f_us.txt", POP / "sc2000f_us.txt"),
          (f"{POP_WEB}/technical-documentation/file-layouts/1990-2000/stch-intercensal_layout.txt",
           POP / "stch-intercensal_layout.txt")]
    s += [(f"{POP_WEB}/tables/1990-2000/intercensal/st-co/stch-icen{y}.txt", POP / f"stch-icen{y}.txt")
          for y in range(1990, 2000)]
    return s


def fetch():
    failed = []
    for url, out in sources():
        if out.exists():
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        r = subprocess.run(["bash", str(FETCH), url, str(out)], capture_output=True, text=True)
        print(out.name, (r.stdout + r.stderr).strip(), flush=True)
        if r.returncode:
            failed.append(url)
        time.sleep(1.5)
    if failed:
        sys.exit("not downloaded:\n" + "\n".join(failed))


if __name__ == "__main__":
    {"fetch": fetch}[sys.argv[1]]()
