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

## Methodology v2
| File | What it does |
|---|---|
| `metrics.py` | Added `date_metrics` (recall at 10/20/30%, files and lines read, clean files before the first positive, Popt, AP, fix commits found; one tie rule: random, averaged over 20 tie-breaks) and `popt`. The old functions are unchanged. |
| `baselines.py` | Model rankings `eq1`, `per_line`, `cbs` (classify before sort), and the 7 simple rankings. |
| `stats.py` | Commit-level bootstrap of differences, exact Wilcoxon signed-rank, Cliff's delta. |
| `harness.py` | `evaluate()` in rolling mode (each date trained on all earlier dates) or fixed mode; `summarize()` against a reference. |
| `study.py` | Shared command-line options (`--pilot`, `--label`, `--projects`, `--boot`, `--learner`, `--ranking`, `--training per_project|all_projects`, `--out`). The study uses `per_project` (`PROTOCOL.md` `training`): each project's models are trained on its own earlier dates. `all_projects` (one model trained on the earlier dev dates of all the projects of the run, the controls and shuffles included) is only for a check. |
| `select_base.py` | Phase 3: 4 learners x 3 rankings + simple rankings on the dev dates; writes the choice. The rule's pick is `rule_choice`; once PROTOCOL.md names `base_learner` and `ranking` (small/eq1 since 2026-12-19, deviation V16), that pair is `choice`, and it is the one checked against the simple rankings. |
| `base_models.py` | The Phase 3 table per project for the 12 method projects of a snapshot release (`--snapshots`), and every learner fit on each project's dev dates, saved to share (`outputs/base_models/`, with a README and a zip). |
| `power.py` | Phase 2: power simulation; the smallest detectable difference sets the win rule. |
| `arm_controls.py` | Phase 5: each LLM arm against counts, random columns, non-LLM facts, rounded facts and retrained shuffles; PASS/FAIL. It refuses a Phase 3 choice file written for another base model (run `select_base.py` again). |
| `budget.py` | Phase 6: budget curves. At 5, 10, 20 and 50% of files, the LLM answers are used only for the files with the highest base score (`top`) or for random files (`random`, 20 draws); other readable files get the `counts` model's score. 100% is the `llm` row. Reports top - random with commit-level intervals and the LLM items read. |
| `evaluate_final.py` | Phase 7: the test, once; refuses unless `PROTOCOL.md` is frozen. Also writes the main arm's budget curve on the test dates. |
| `test_study.py` | Tests of the above on made-up data. |

Outputs (git-ignored) go to `outputs/study/<phase>/`. The commands and what each output compares are in
[../PLAN.md](../PLAN.md). `evaluate_base.py`, `final_labels.py` and `final_test.py` are the draft's pilot
scripts, kept unchanged.
