# Independent recalculations

Five scripts, each written by a reviewer (an AI agent) who had the written rules in [`docs/deviations.md`](../docs/deviations.md) and the
data, and who did not use the study's code. They import nothing from `src/`. Each rebuilds its part from the panels in
`data/interim/outcomes` and estimates it with its own code. All were written and tested on scrambled votes, before any real result was
visible. Afterwards only file paths, spelling and one list of traits were changed.

| Script | Rebuilds | Time |
|---|---|---|
| `home_values.py` | every home-value outcome, the primary estimate, its checks and the event study | 1 minute |
| `budgets.py` | taxes, spending, building, borrowing and debt; also with milder trimming of extremes | 2 minutes |
| `people_and_permits.py` | population, permits and the secondary family with its wording | 1 minute |
| `look_alikes.py` | question 5: could look-alike towns replace close votes? | 3 minutes |
| `checks_and_dollars.py` | the checks behind "credible or not", second tries, dollars per dollar; `--study FOLDER` prints the study's numbers beside its own | 1 minute |

Run `python -m closecalls.rebuild` first. Then, for example:

```bash
python replication/home_values.py --wide data/interim/wide.parquet --out home_values.csv
```

`data/interim/wide.parquet` has one row per vote. The scripts read only what is known on election day from it: the date, the place, the
kind of question and the margin. `checks_and_dollars.py` also takes the outcomes from the scrambled file, `wide_scrambled.parquet`, since
outcomes do not depend on who won.
