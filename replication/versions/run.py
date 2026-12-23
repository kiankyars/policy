"""382 versions of the main comparison, on the real votes and on scrambled ones.

    python replication/versions/run.py [SCRAMBLES]        1,000 scrambles take about two minutes; writes data/results/replication/versions.csv

Written by the agent that tried to overturn the main result, after the results were visible. It needs data/interim/wide.parquet and
data/interim/govs.parquet from the rebuild. Nothing here imports the study's code. Estimates, errors and intervals are in percent.
null_sd, false_alarms and p_scramble come from the scrambles of each version.
"""
import sys, time
import numpy as np, pandas as pd
from scipy.stats import norm
from load import HERE, ROOT
from specs import prepare, versions, build
from fast import scrambled

R = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
t0 = time.time()
s, A = prepare()
rows = versions(s, A)
V = build(rows, A)
assert all(v.ok for v in V)
real = np.array([v.fit(A["yes"]) for v in V])
t = pd.DataFrame([{k: r[k] for k in r if k != "mask"} for r in rows])
t["covs"] = [("trend" if any("trend" in c for c in r["covs"]) else "none") + (" and neighbors" if "near_3" in r["covs"] else "") for r in rows]
t["est"], t["se"] = 100 * real[:, 0], 100 * real[:, 1]
t["lo"], t["hi"] = t["est"] - 1.96 * t["se"], t["est"] + 1.96 * t["se"]
t["p"] = 2 * norm.sf(np.abs(t["est"] / t["se"]))
n = np.array([v.sides(A["yes"][v.i]) for v in V])
t["n_no"], t["n_yes"] = n[:, 0], n[:, 1]
t["clusters"] = [v.g for v in V]
rng = np.random.default_rng(20261223)
E, S = np.empty((R, len(V))), np.empty((R, len(V)))
for r in range(R):
    yes = scrambled(A["yes"], A["day"], rng)
    for j, v in enumerate(V):
        E[r, j], S[r, j] = v.fit(yes)
    if r % 100 == 0:
        print(r, f"{time.time() - t0:.0f}s", flush=True)
E, S = 100 * E, 100 * S
np.savez_compressed(f"{HERE}/versions_scrambled.npz", E=E, S=S)

T0 = E / S
t["tstat"] = t["est"] / t["se"]
t["null_sd"] = np.nanstd(E, axis=0)
t["false_alarms"] = (np.abs(T0) > 1.96).mean(0)
t["p_scramble"] = ((np.abs(T0) >= np.abs(t["tstat"].to_numpy())).sum(0) + 1) / (len(T0) + 1)
out = np.abs(t["tstat"]) > 1.96
count = (np.abs(T0) > 1.96).sum(1)
print(f"versions {len(t)}, zero left out in {out.sum()}; on scrambled votes {count.mean():.1f} on average, {np.median(count):.0f} in the middle run, at least as many in {100 * (count >= out.sum()).mean():.0f}% of runs")
print(f"middle estimate {t['est'].median():+.2f}, from {t['est'].min():+.2f} to {t['est'].max():+.2f}")
print(t[out][["family", "name", "y", "h", "est", "lo", "hi", "p_scramble"]].round(3).to_string())
t.round(4).to_csv(f"{ROOT}/data/results/replication/versions.csv", index=False)
