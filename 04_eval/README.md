# 04_eval - Evaluation
Will compare Methods A/B/C, the baselines and a placebo (all defined in
the paper) using recall at 20% of lines of code, with bootstrap
confidence intervals.

| File | What it does |
|---|---|
| `metrics.py` | Size percentile, Eq. 1 ranking, reading order (ties: smaller file, then path), recall at 20% of lines (stop before the first file that would go past the budget), average precision. |
| `evaluate_base.py` | Base model on the middle dates: Eq. 1, plain score, score / LOC, smallest-first, random (20 repeats). |
| `test_metrics.py` | Tests for the metrics and the closed final test. |

Run from the repo root, after `03_models/base_model.py`:
```
.venv/Scripts/python.exe 04_eval/evaluate_base.py
.venv/Scripts/python.exe -m pytest 04_eval/test_metrics.py -q
```
Outputs (git-ignored): `outputs/04_eval/base_middle_per_date.csv`,
`outputs/04_eval/base_middle_summary.csv`.

Status: base-model evaluation on middle dates done. The newest 3 dates
are still closed; no bootstrap intervals yet.
