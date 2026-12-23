"""Sets the numbers of the five scripts beside the study's own tables and counts how many agree.

    python replication/compare.py [--ours data/results/replication] [--study data/results/real]

Two numbers agree when they differ by less than a twentieth of the study's error bar. Lines that only one side has are counted too.
Writes compare.csv beside the scripts' tables.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

LOOK = {"naive: yes against no": "naive: yes against no", "close votes, all with an outcome": "close votes (the benchmark)"}
for k in ("basic", "rich"):
    LOOK |= {f"close votes, those that {k} matching can use": f"close votes, on the votes that {k} matching can use",
             f"twins that said no, {k}": f"twins who voted no, {k} matching", f"twins that said no, {k}, close votes only": f"twins who voted no, {k} matching, close votes only"}
    LOOK |= {f"twins with no question on new money, {k}: {g}": f"twins who had not asked, {k} matching: {g}" for g in ("yes-towns", "narrow yes-towns", "narrow no-towns", "all no-towns")}
FIELDS = ["what", "est", "se"]


def table(d, what, scale=1.0):
    d = d.dropna(subset=["est", "se"])
    return pd.DataFrame({"what": what(d), "est": d.est * scale, "se": d.se * scale}).drop_duplicates("what")


def pairs(ours: Path, study: Path):
    """(name, our lines, the study's lines), with the same words in `what`."""
    o, s = lambda f: pd.read_csv(ours / f"{f}.csv"), lambda f: pd.read_csv(study / f"{f}.csv")
    h, p, b, m = o("home_values"), o("people_and_permits"), o("budgets"), o("look_alikes")
    first = lambda d: d[~d.y.eq("hv_3") | d.spec.isin(["adjusted for prior trend", "unadjusted"])]
    yield "home values: main estimate and years before", table(h[h.table == "primary"].assign(k=lambda d: np.where(d.what.str.contains("unadj"), "u", "")), lambda d: d.y + d.k), \
        table(first(s("primary")).assign(k=lambda d: np.where(d.y.eq("hv_3") & d.spec.eq("unadjusted"), "u", "")), lambda d: d.y + d.k)
    yield "home values: year by year, four price series", table(h[h.table == "event study"], lambda d: d.y), table(s("event_study").query("series != 'Population'"), lambda d: d.y)
    c = s("checks"); c = c[c.headline == "Home values, 3 years"]
    leave = lambda x: x.str.replace("one state alone: ", "").str.replace("leave out ", "")
    yield "home values: checks, states and periods", table(h[(h.table == "check") & h.what.str.startswith(("one state alone", "period"))], lambda d: d.what.str.split(": ").str[1]), \
        table(c[c.check.isin(["one state alone", "period"])], lambda d: leave(d.detail))
    yield "population, year by year", table(p[p.set == "event_study"], lambda d: d.y), table(s("event_study").query("series == 'Population'"), lambda d: d.y)
    a = s("atlas"); plain = p[(p.set == "atlas") & p.outcome.notna()]
    yield "14 comparisons by purpose", table(plain, lambda d: d.purpose + " " + d.y), table(a[a.role == "effect"], lambda d: d.purpose + " " + d.y)
    b = b[b.variant == "as defined"]; key = lambda d: d.who + "|" + d.measure + "|" + d.outcome
    yield "budgets, after the vote", table(b[b["at"] == "after"], key), table(s("first_stage"), lambda d: d.who + "|" + d.measure + "|" + d.outcome)
    by = s("first_stage_by_year"); num = lambda d: key(d) + "|" + pd.to_numeric(d["at"], errors="coerce").astype("Int64").astype(str)
    yield "budgets, year by year", table(b[pd.to_numeric(b["at"], errors="coerce").notna()], num), table(by, num)
    t = s("method_test"); short = lambda d: d.outcome.str.lower() + "|" + d.towns.str.startswith("every").map({True: "every place", False: "complete lists"}) + "|" + d.what.str.replace(r" \(right answer.*\)$", "", regex=True)
    yield "look-alike towns", table(m[m.comparison.isin(LOOK)], lambda d: d.outcome.str.lower() + "|" + d.places + "|" + d.comparison.map(LOOK), 0.01), table(t, short)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ours", type=Path, default=Path("data/results/replication")); ap.add_argument("--study", type=Path, default=Path("data/results/real"))
    a = ap.parse_args(); rows = []
    for name, x, y in pairs(a.ours, a.study):
        j = x.merge(y, on="what", how="outer", suffixes=("", "_study"), indicator=True); both = j[j["_merge"] == "both"]
        gap = (both.est - both.est_study).abs() / both.se_study
        rows.append({"table": name, "compared": len(both), "agree": int((gap < 0.05).sum()), "largest gap, in error bars": round(gap.max(), 4), "only in the script": int((j["_merge"] == "left_only").sum()), "only in the study": int((j["_merge"] == "right_only").sum())})
        for r, g in zip(both[gap >= 0.05].itertuples(), gap[gap >= 0.05]): print(f"  {name}: {r.what}: script {r.est:.5g}, study {r.est_study:.5g} ({g:.2f} error bars)")
    k = pd.read_csv(a.ours / "checks_and_dollars.csv"); k = k[k.agrees.notna()]
    rows.append({"table": "checks, second tries, dollars per dollar", "compared": len(k), "agree": int(k.agrees.eq("yes").sum())})
    out = pd.DataFrame(rows).astype({c: "Int64" for c in ("compared", "agree", "only in the script", "only in the study")}); out.to_csv(a.ours / "compare.csv", index=False)
    print(out.to_string(index=False)); print(f"\n{out.agree.sum()} of {out.compared.sum()} agree")


if __name__ == "__main__":
    main()
