# Study protocol (methodology-v2)

Status: DRAFT

This file is the contract for the final test. It is filled in during Phases 1–5 (see [PLAN.md](PLAN.md)), signed off by the group, and then **frozen**: `Status: FROZEN`, committed, and tagged. Code that reads test labels (`03_models/dev_data.load_test`, `01_data/build_snapshots.py --open-test`, `04_eval/evaluate_final.py`) refuses to run until then (`protocol.py`).

Nothing below may change after the freeze. Anything decided later is reported as a deviation.

## Settings

The scripts read this block. Use one `key: value` per line; text after `#` is a comment. `TBD` means not decided yet, and `evaluate_final.py` refuses to run while any required key is `TBD`.

```text
label: label_clean            # primary label (M2)
secondary_label: label        # the looser draft label, reported as a sensitivity check (M2)
projects: method              # the 12 method projects in 01_data/eda/common.py METHOD_PROJECTS (M1)
base_learner: small           # Phase 3: small LightGBM, the best on the dev dates; chosen by the group 2026-12-19
ranking: eq1                  # Phase 3: Equation 1 (the rule picked logreg/per_line: deviations_from_draft.md V16)
training: per_project         # each project's models are trained on that project's own dev dates only (section 2)
main_arm: history             # history (M9); the open-report arm (M8) is not run in this study (2026-12-19)
win_rule_recall: TBD          # Phase 2 (04_eval/power.py): smallest difference with power >= 0.8
test_shuffles: 20             # retrained shuffles of the LLM facts per arm on the test dates
budgets: 5, 10, 20, 50, 100   # % of production files whose LLM answers are used (M14; secondary)
budget_draws: 20              # random picks per date and budget
```

## 1. Test set and label

- **Test dates:** the newest 3 dates (`group_name == "newest"`) of each of the 12 method projects: ant-ivy, commons-math, wss4j, commons-configuration, commons-vfs, opennlp, commons-compress, parquet-mr, giraph, commons-jcs, commons-net, santuario-java. That gives 36 project-dates. No one has read their labels.
- **Label:** `label_clean`. `label` is reported as well, as a sensitivity check.
- **Pilot:** manifoldcf and cayenne. Their test dates were opened on 2026-12-15, so they are reported separately, on `label` only, and decide nothing.

## 2. Training rows

For each project, every model is trained on **all development dates** (oldest + middle) of that project and scores its 3 test dates. Test labels are never used for training.

## 3. Primary comparison

- **Compared:** `<main_arm>:llm` (the base model retrained with the main arm's LLM facts) against `base` (the Phase-3 model and ranking).
- **Metric:** recall at 20% of lines of code, averaged over the 36 project-dates. Ties are broken at random, averaged over 20 tie-breaks.
- **Interval:** a 95% commit-level bootstrap interval of the difference (2,000 replicates, seed `seeds.BOOTSTRAP`). It resamples dates within each project, then fix commits within each date.
- **Win:** the difference is at least `win_rule_recall` **and** the lower end of the interval is above 0.
- **Claiming the gain comes from the LLM** also needs all of:
  - `<main_arm>:llm` beats `counts`, `random3` and `nonllm` (the interval of each difference is above 0);
  - fewer than 5% of the retrained shuffles reach the `llm` recall.

Everything else in the test output is secondary and descriptive: the budget curves, the other metrics, the breakdowns and the pilot.

### Secondary: budget curves (M14)

- **What is compared:** at each budget below 100% in `budgets`, reading the files with the highest **base-model score** (`top`) against reading **random** files (`random`, `budget_draws` draws per date, averaged). The same number of files is read in both: `budget` % of the production files on the date, at least 1, at most the files with something to read.
- **How a budget is simulated:** the LLM has read every file once. Picked files, and files with nothing to read, are scored by `<main_arm>:llm`; readable files that were not picked are scored by `<main_arm>:counts` (their answers are hidden). The 100% budget is therefore `<main_arm>:llm`, the primary row.
- **Reported:** recall at 20% of lines of `top` and `random` per budget, `top` minus `random` with a commit-level 95% interval, random's spread over its draws, and what the LLM read (files, share of readable files, history items).
- **No win rule:** these are descriptive. No learned model picks the files.

## 4. Same conditions for every model

Every model uses the same:
- learner and settings (the number of trees is chosen by the same early-stopping rule for each model);
- training dates and rows;
- ranking;
- tie rule.

The only difference between `base` and a retrained row is the added columns.

## 5. Sign-off checklist (fill in before freezing)

| Item | Result | Where it comes from |
|---|---|---|
| Decision 1: file paths and pasted stack traces count as "no code" | Yes: they are not code and stay in the LLM inputs (group decision 2026-12-19) | group |
| Phase 1: fix-commit columns built, rebuild matches the old labels | TBD | `01_data/checks/check_rebuild_vs_existing.py` |
| Phase 1: line-label coverage of the newest years (B6), projects flagged | TBD | `outputs/checks/line_label_coverage.csv` |
| Phase 1: per-project checks | TBD | `outputs/checks/project_checks.csv` |
| M8 (open-report arm) | Not run in this study (group decision 2026-12-19) | group |
| Phase 3: chosen learner and ranking; does it beat every simple ranking? | small LightGBM + Equation 1 (0.287), chosen by the group on 2026-12-19 instead of the rule's logistic regression + per line (0.231): deviations_from_draft.md V16. It does not beat past fixes (0.314), so the `llm` row must also beat past fixes | `outputs/study/phase3/choice_label_clean.json` |
| Phase 2: smallest detectable difference → `win_rule_recall` | TBD | `outputs/study/power/power_label_clean.csv` |
| M11 hand check of the prompts (kappa ≥ 0.6) | TBD | `hand_labels/` |
| Phase 5 verdict, history arm | TBD | `outputs/study/phase5_history/verdict_label_clean.json` |
| Phase 6 budget curves on the dev dates (descriptive) | TBD | `outputs/study/budget_history/curve_label_clean.csv` |
| LLM backend used | Qwen3-8B, the pinned model (`Qwen/Qwen3-8B-AWQ` on vLLM, `02_llm/llm_config.json`; group decision 2026-12-19). The hosted Qwen3.5-9B answers of 2026-12-19 are provisional and are not the study's results | `data/llm/runs/` |
| Data checksums recorded | TBD | `01_data/checksums.py` |
| Signed off by (names, date) | TBD | group |

## 6. How to freeze

1. Fill in every `TBD` above. In the Settings block, `base_learner`, `ranking` and `win_rule_recall` are required.
2. Change the status line to `Status: FROZEN`.
3. Commit this file alone, then tag the commit: `git tag protocol-frozen`.
4. Then open the test, once (PLAN.md, Phase 7).
