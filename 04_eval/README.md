# 04_eval: evaluation

Every runner reads the settings in [../study_settings.py](../study_settings.py) and writes to `outputs/study/<phase>/` (git-ignored). The commands, and what each output compares, are in [../RUNNING.md](../RUNNING.md).

| File | What it does |
|---|---|
| `metrics.py` | Size percentile, Equation 1, recall at a share of lines, average precision; `date_metrics` (recall at 10/20/30%, files and lines read, clean files before the first positive, Popt, AP, fix commits found; ties broken at random, averaged over 20 tie-breaks) and `popt`. |
| `baselines.py` | The model rankings `eq1`, `per_line` and `cbs` (classify before sort), and the 7 simple rankings. |
| `stats.py` | Commit-level bootstrap of differences, exact Wilcoxon signed-rank test, Cliff's delta. |
| `harness.py` | `evaluate()` in rolling mode (each date trained on all earlier dates) or fixed mode; `summarize()` against a reference row. |
| `study.py` | Shared command-line options: `--pilot`, `--label`, `--projects`, `--boot`, `--learner`, `--ranking`, `--training per_project|all_projects`, `--out`. The study uses `per_project`; `all_projects` (one model trained on the earlier dev dates of every project) is only a check. |
| `select_base.py` | Phase 3 (RQ1): 4 learners × 3 rankings and the 7 simple rankings on the dev dates. It writes the rule's pick (`rule_choice`) and the pair named in `study_settings.py` (`choice`), and checks that pair against every simple ranking. |
| `base_models.py` | The Phase 3 table per project for a snapshot release (`--snapshots`), and every learner fit on each project's dev dates, saved to share (`outputs/base_models/`). |
| `pooled_training.py` | A check: one model for all 12 projects against one model per project. |
| `power.py` | Phase 2: power simulation of the 36 test dates; the smallest difference the test can detect. |
| `arm_controls.py` | Phase 5 (RQ2): the LLM facts against counts, random columns, keyword facts, rounded facts, past fixes and retrained shuffles; PASS or FAIL. It refuses a Phase 3 choice file written for another base model. |
| `budget.py` | Phase 6 (RQ3): budget curves. At 5, 10, 20 and 50% of files, the LLM answers are used only for the files with the highest base score (`top`) or for random files (`random`, 20 draws); other readable files get the `counts` model's score. 100% is the `llm` row. |
| `evaluate_final.py` | Phase 7: the test, once, on both labels, with the controls and the budget curves. Every start is logged. |
| `test_metrics.py` | Tests of the metrics and of the closed test dates (some need the data files). |
| `test_study.py` | Tests of all of the above on made-up data. |

The draft method's evaluation scripts (`evaluate_base.py`, `final_test.py`, `final_labels.py`) are on the branch `old-method`.
