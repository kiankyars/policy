# Independent recalculations

## The numbers, rebuilt

Five scripts, each written by a reviewer (an AI agent) who had the written rules in [`docs/deviations.md`](../docs/deviations.md) and the
data. The reviewers could read the study's code, but the scripts import nothing from it: each rebuilds its part from the panels in
`data/interim/outcomes` and estimates it with its own code. All were written and tested on scrambled votes, before any real result was
visible. Afterwards only file paths, spelling and one list of traits were changed, and `checks_and_dollars.py` prints one more line for each
group of bonds (the money before it is scaled to the price index).

| Script | Rebuilds | Time |
|---|---|---|
| `home_values.py` | every home-value outcome, the primary estimate, its checks and the event study | 1 minute |
| `budgets.py` | taxes, spending, building, borrowing and debt; also with milder trimming of extremes | 2 minutes |
| `people_and_permits.py` | population, permits and the secondary family with its wording | 1 minute |
| `look_alikes.py` | question 5: could look-alike towns replace close votes? | 3 minutes |
| `checks_and_dollars.py` | the checks behind "credible or not", second tries, dollars per dollar; `--study FOLDER` prints the study's numbers beside its own | 1 minute |

**Result.** On the real votes 409 of 410 numbers agree with the study's to within a twentieth of their error bar. The last one is off by a
little more than that (0.01 percentage points). The scripts' tables are in [`data/results/replication/`](../data/results/replication/), and
`compare.py` sets them beside the study's.

**What this does not check.** The scripts start from our linked votes and our yearly panels. A mistake in the vote lists, in the links between votes and
places or in the panels would pass unseen.

First run the five steps under "Rebuild it" in the [main README](../README.md), and then `python -m closecalls.analysis` once, without options. That writes
`data/interim/wide_scrambled.parquet`, which `checks_and_dollars.py` needs: it takes the outcomes from there, since outcomes do not depend on
who won. Then:

```bash
mkdir -p out
python replication/home_values.py --wide data/interim/wide.parquet --out out/home_values.csv --keep out/homes.parquet
python replication/budgets.py --wide data/interim/wide.parquet --out out/budgets.csv
python replication/people_and_permits.py --wide data/interim/wide.parquet --out out/people_and_permits.csv --home-values out/homes.parquet
python replication/look_alikes.py --wide data/interim/wide.parquet --out out/look_alikes.csv
python replication/checks_and_dollars.py --wide data/interim/wide.parquet --out out/checks_and_dollars.csv --study data/results/real
python replication/compare.py --ours out
```

`data/interim/wide.parquet` has one row per vote. The scripts read only what is known on election day from it: the date, the place, the
kind of question and the margin.

## The votes found later

`python replication/later_votes.py` computes the main number for the votes that were collected after the study was finished ([`docs/extra_sources.md`](../docs/extra_sources.md)),
and its gap to the study's own number, a second time. It takes a minute and gives the same numbers as our code. It starts from the linked votes in `data/interim`, which
`python -m closecalls.extra.fresh --unblind` and `python -m closecalls.extra.last --unblind` write.

## An attempt to overturn the main result

[`versions/`](versions/) holds the work of another agent, written after the results were visible. It estimates the main comparison in 382
versions: other windows, curves, weights, years, price indexes and parts of the votes. The list was written down before any of them was run on the
real votes. The middle version says +0.3%, the extremes are -2.0% and +2.2%, and in four the interval leaves out zero. On scrambled votes 20 do on
average, and 6 in the middle run. `python replication/versions/run.py` makes the table
[`versions.csv`](../data/results/replication/versions.csv) in about two minutes, after the rebuild above. Its code shares nothing with ours.
