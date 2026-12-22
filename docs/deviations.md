# Deviations from the analysis plan

Anything done differently from [`analysis_plan.md`](analysis_plan.md), with the reason and whether it was
decided before or after the real results were visible.

| Date | Change | Reason | Before or after unblinding |
|---|---|---|---|
| 2026-12-22 | Added a fairness screen for every vote source (`src/closecalls/screen.py`): five-year blocks whose close votes do not split like a coin are dropped, and a source whose remaining votes still jump at the line is dropped whole. | Massachusetts did not record *failed* debt exclusions before about 2000: 97 to 100% of its close ones on file passed. The plan had a density check but not a rule for what to do. The screen uses vote counts only. | Before |
