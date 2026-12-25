# Running the study

This is the run book. It says what to run, in which order and on which machine, what each step writes, and what each output compares.

- What changed from the draft method, and why: [IMPLEMENTED_METHODOLOGY.md](IMPLEMENTED_METHODOLOGY.md).
- The study's settings: [study_settings.py](study_settings.py).
- Decisions made after a result was known: [deviations_from_draft.md](deviations_from_draft.md).

**The study in one paragraph:**
- **RQ1** compares the base model, small LightGBM + Equation 1, with 7 simple rankings (Phase 3).
- **RQ2** asks whether the facts Qwen3-8B reads from each file's history help that model, against a set of controls (Phases 4 and 5).
- **RQ3** asks which files Qwen should read when it may read only some of them (Phase 6).
- Everything is chosen on the development dates. Phase 7 then scores the newest 3 dates of the 12 projects once.

## Rules
1. **The test labels are for the final test only.**
   - Do not read labels of `group_name == "newest"` rows.
   - Run `build_snapshots.py --open-test` and `04_eval/evaluate_final.py` only when every setting is decided.
   - No code check enforces this (V23).
2. **Never commit data.** `data/` and `outputs/` are git-ignored. The dated release folders are the only exception: they are force-added on purpose, and each README says what it holds.
3. **A failed check is a result, not a bug.** Do not lower a threshold, change a prompt or swap a model to make a check pass. Any change after a result is known goes into `deviations_from_draft.md` with its date.
4. **Prompts are versioned.** An edited prompt is refused until it gets a new version in `02_llm/prompts/versions.json`. A new version means new LLM responses.
5. **Use the project interpreter,** from the repo root: `.venv/Scripts/python.exe` on Windows, `.venv/bin/python` elsewhere. Python 3.13.1 (`.python-version`); the `env` stage checks it. The commands below show the Windows path.
6. **Try every runner on the pilot first** (`--pilot`: manifoldcf and cayenne, `label`). It is fast and shows the code works before the long runs.

## 1. Machines and data

| Machine | Used for | Needs |
|---|---|---|
| **Mongo machine** | export tables, build snapshots, line-label coverage, and at Phase 7 the test labels | MongoDB 4.4 with the SmartSHARK 2.2 restore, the git repos (`01_data/extract_repos.py`) |
| **CPU machine** (any laptop) | all modelling, controls, checks | `data/processed/`, `data/export/`, `data/llm/` |
| **GPU machine** (Linux, NVIDIA, 16 GB) | the Qwen run (Phase 4) | `.venv-gpu` from `02_llm/requirements-gpu.txt`; `data/llm/inputs.parquet` |

| File (git-ignored) | Made by | Needed for |
|---|---|---|
| `data/processed/snapshots_<project>.parquet`, with `label_fix_commits` and `label_clean_fix_commits` | Phase 1 (Mongo) | everything; without the two columns, intervals fall back to one group per file (`grouped_by_commits = False`) |
| `data/export/issues, issue_events, comments, commits, file_actions, files .parquet` | Phase 1 (Mongo) | the LLM inputs (commit messages, bug reports, comments) |
| `data/tokenizer/` | `reproduce.py --only tokenizer` | `build_inputs.py`, `run_qwen.py` |
| `data/llm/inputs.parquet`, `input_map.parquet` → `answers.parquet` → `history_facts.parquet` | Phase 4 | Phases 5–7 |
| `data/llm/responses/`, `data/llm/runs/` | the Qwen run | the response cache: keep a copy |
| `data/processed/test_labels_<project>.parquet` | Phase 7 only (Mongo) | the test |

The 12 method projects, used in the commands below:
```
METHOD="ant-ivy commons-math wss4j commons-configuration commons-vfs opennlp commons-compress parquet-mr giraph commons-jcs commons-net santuario-java"
PILOT="manifoldcf cayenne"
```

## 2. Order of work

| Phase | What | Machine | Output |
|---|---|---|---|
| 0 | Set up | any | the `env` and `tests` stages pass |
| 1 | Data: export, build, checks | Mongo, then CPU | `data/`, `outputs/checks/` |
| 3 | Base model and ranking (RQ1) | CPU | `outputs/study/phase3/` |
| 2 | Power | CPU | `outputs/study/power/` |
| 4 | LLM arm: inputs, Qwen run, facts | CPU + GPU | `data/llm/history_facts.parquet` |
| 5 | The LLM arm against its controls (RQ2) | CPU | `outputs/study/phase5_history/` |
| 6 | Budget curves (RQ3) | CPU | `outputs/study/budget_history/` |
| 7 | Open the test once, evaluate | Mongo + CPU | `outputs/study/test/` |

Phase 3 runs before Phase 2 because the power simulation starts from the chosen model's dev recall. Phase 6 needs the Phase 3 choice and the history facts.

`reproduce.py` runs the stages in this order (`reproduce.py --list`). The sections below give the commands one by one, with what to check.

## Phase 0. Set up

```
py -3.13 -m venv .venv                 # Linux: python3.13 -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.lock
.venv/Scripts/python.exe reproduce.py --only env
.venv/Scripts/python.exe reproduce.py --only tokenizer
.venv/Scripts/python.exe reproduce.py --only tests
```
- On Linux or macOS, leave `pywinpty` (Windows only) out of the lock file: `grep -v pywinpty requirements.lock > req.txt`.
- **Done when:** `env` and `tests` pass.
- **Decided on 2026-12-19:** file paths and stack traces pasted into bug reports count as text, not code. The LLM inputs keep them.

## Phase 1. Data

**On the Mongo machine:**
```
.venv/Scripts/python.exe 01_data/export_tables.py --csv $METHOD $PILOT
.venv/Scripts/python.exe 01_data/build_snapshots.py $METHOD $PILOT         # with the fix-commit columns
.venv/Scripts/python.exe 01_data/checks/check_rebuild_vs_existing.py <old_dir> <run1_dir> <run2_dir>
.venv/Scripts/python.exe 01_data/checks/line_label_coverage.py $METHOD
.venv/Scripts/python.exe 01_data/checksums.py --write
```
Check the output:
- **The rebuild:** only the two fix-commit columns may differ from the hand-labelled release. Any other difference: stop and report.
- **Line-label coverage:** `outputs/checks/line_label_coverage.csv`. Report every project-year marked `LOW` (below 90%). A project whose newest years are LOW is flagged, not silently dropped.

**On the CPU machine,** with `data/processed/` and `data/export/` copied in:
```
.venv/Scripts/python.exe reproduce.py --only data
.venv/Scripts/python.exe 01_data/checks/project_checks.py          # 12 projects, label_clean
.venv/Scripts/python.exe 01_data/checks/project_checks.py --label label
```
`outputs/checks/project_checks.csv` and `project_dates.csv` give:
- dates per group;
- files per date;
- positives on oldest and middle dates;
- buggy rows whose six facts equal a clean row (B4);
- dev dates where one fix commit makes more than half of the positives (A4).

## Phase 3. Base model and ranking (RQ1; M4, M6, M7)

```
.venv/Scripts/python.exe 04_eval/select_base.py --pilot --boot 100     # smoke test, ~20 s
.venv/Scripts/python.exe 04_eval/select_base.py                        # 12 projects, label_clean, 2000 replicates
.venv/Scripts/python.exe 04_eval/select_base.py --label label          # sensitivity
```
- **What runs:**
  - 4 learners (`draft`, `small`, `small_pct`, `logreg`) × 3 rankings (`eq1`, `per_line`, `cbs`), on the six facts;
  - the 7 simple rankings.

  It runs rolling over each project's middle dates: each date is scored by a model trained on all earlier dates of the same project.
- **What is compared:**
  - every pair against `draft/eq1`, the draft as it ran (`summary_<label>.csv`; differences are row minus draft);
  - the chosen pair against every simple ranking (`vs_choice_<label>.csv`; row minus choice). **This is RQ1.**
- **The choice rule,** printed and saved in `choice_<label>.json`:
  1. take the best pair;
  2. keep all pairs whose interval against it includes 0;
  3. take the simplest of those (logreg < small < small_pct < draft; per_line and eq1 < cbs);
  4. it must beat every simple ranking with the interval above 0.

  If it does not, the file says so, and Phase 5 adds the best simple ranking as a row that `llm` must also beat.
- **The study's pair:**
  - `study_settings.py` names `base_learner: small` and `ranking: eq1`, which is the best pair, instead of the rule's logistic regression + per line (V16).
  - `select_base.py` writes the rule's pick as `rule_choice` and the settings' pair as `choice`, and checks step 4 for the pair used.
  - Step 4 fails, because past fixes is not beaten, so Phase 5 keeps the past-fixes row.
- **Models to share:** `04_eval/base_models.py --snapshots data/<release>/parquet` runs the same table per project for the 12 method projects. It saves every learner fit on each project's dev dates (LightGBM text files, logistic regression as JSON), with a README, a manifest per project and a zip, in `outputs/base_models/`. It does not change `choice_<label>.json`. The committed copy is `release_2026-12-19/base_models/`.

## Phase 2. Power (M5)

```
.venv/Scripts/python.exe 04_eval/power.py --pilot --sims 20 --boot 100    # smoke test
.venv/Scripts/python.exe 04_eval/power.py                                 # 100 simulations, 200 replicates each
```
- It simulates 12 projects × 3 test dates from the middle dates, keeping how positives clump into fix commits. The simulated method gains and loses files around the chosen model's dev recall.
- **Output:** `outputs/study/power/power_label_clean.csv`, with the power per difference and the smallest difference with power ≥ 0.8, in recall and in files per test date.
- **The win rule is not taken from it:** `win_rule_recall` is 0.02 (V21). The power run shows what the test can detect. On 2026-12-21 the smallest detectable difference was 0.15, and the power for a true gain of 0.02 was 0.08.

## Phase 4. The LLM arm: commit type and fix-item facts (M9–M11)

**Step 1: inputs (CPU).**
```
.venv/Scripts/python.exe 02_llm/build_inputs.py                       # 12 projects; masks every issue key
.venv/Scripts/python.exe 02_llm/keyword_facts.py
.venv/Scripts/python.exe 02_llm/run_qwen.py --dry-run
```
Check that no issue key is left in the inputs. `02_llm/test_inputs.py` checks the pattern; also spot-check 20 inputs by hand.

**Step 2: hand check (M11; two people, before the full run).** Answering is manual; `hand_labels/agreement.py` computes the kappas.
- Draw a sample of 160 items from the 12 projects' **oldest** dates, with seed 42.
- Two people answer the prompt's questions without seeing the LLM answer.
- Compute kappa between the two people, and between each person and the LLM.
- **Rule:** kappa ≥ 0.6, and the prompt is frozen. Otherwise revise it at most twice, each time with a new version, and report both.

**Done on 2026-12-22, after the full run (V17)**, on the local Qwen3-8B answers (V26); see [hand_labels/README.md](hand_labels/README.md). Commit type: reviewers agree at kappa 0.61 (0.51 to 0.71) and Qwen agrees with each at 0.70 and 0.72. The three fix questions have only 20 items; `partial_fix` fails the rule (0.23). The prompts could not be revised, because the run and the test came first: reported as a limitation.

**Step 3: Qwen run (GPU machine).** Copy `data/llm/inputs.parquet` and `data/tokenizer/`, then:
```
.venv-gpu/bin/python 02_llm/run_qwen.py --limit 20     # smoke test; checks in 02_llm/LLM_RUN.md
.venv-gpu/bin/python 02_llm/run_qwen.py
```
- The prompt versions (`fix_item` v3, `commit_message` v2) define the request keys, so a run with other versions generates every answer again.
- Keep a copy of `data/llm/responses/` and `data/llm/runs/`: they are the study's record of the LLM step.
- **Without a GPU:** `02_llm/run_openrouter.py` sends the same inputs to a hosted Qwen3.5-9B to try the pipeline ([02_llm/LLM_RUN.md](02_llm/LLM_RUN.md)). It is another model, so its answers are not the study's. Do not mix answers from the two backends.

**Step 4: facts (CPU).**
```
.venv/Scripts/python.exe 02_llm/run_qwen.py                           # reads the cache, writes answers.parquet
.venv/Scripts/python.exe 02_llm/history_facts.py
```
The facts per file and date (`data/llm/history_facts.parquet`):
- `n_commit_items`, `n_fix_items` (counts, no LLM);
- `llm_type_share_<fix|behavior_change|cleanup|unclear>`;
- `llm_<high_risk_kind|cause_unclear|partial_fix>_<any|share>`;
- the same with `kw_` (keyword rule, no LLM).

## Phase 5. Does reading file history help? (RQ2; M12, M13)

```
.venv/Scripts/python.exe 04_eval/arm_controls.py --pilot --shuffles 2 --boot 50   # smoke test
.venv/Scripts/python.exe 04_eval/arm_controls.py                                 # 40 shuffles
.venv/Scripts/python.exe 04_eval/arm_controls.py --label label                   # sensitivity
```
- **The setup:**
  - One model for all files, with the Phase-3 learner and ranking from `study_settings.py`.
  - It runs rolling over the middle dates of the 12 projects.
- **The rows:** each row adds columns to the six facts.

  | Row | Adds |
  |---|---|
  | `base` | – |
  | `counts` | `n_commit_items`, `n_fix_items` |
  | `random3` | counts + `rand_1..3` |
  | `nonllm` | counts + `kw_*` |
  | `rounded` | counts + LLM facts rounded to 2 decimals |
  | `llm` | counts + `llm_*` |
  | best simple ranking | only if Phase 3 step 4 failed (past fixes) |
  | `shuffled` × 40 | `llm` with the facts shuffled within (date, `n_commit_items` or `n_fix_items`), retrained each time |

- **The comparisons:** `summary_<label>.csv`; differences are **row minus `llm`**, with commit-level 95% intervals.
- **PASS needs all of:**
  1. `llm` beats `base`, `counts`, `random3`, `nonllm`, and the best simple ranking if it is listed. That is, each row's interval (row minus llm) is entirely below 0.
  2. `rounded` still beats `counts` (interval above 0).
  3. Fewer than 5% of the shuffles reach `llm`'s recall.
- **Extra analysis:** `within_count_auc_<label>.csv`, the AUC of each fact among files with the same item count (0.5 = nothing beyond the count).
- **Output:** `outputs/study/phase5_history/verdict_<label>.json` (PASS or FAIL plus the reasons). A FAIL is reported as a negative result with this table. The arm still runs on the test in Phase 7.

## Phase 6. Budget curves: how many files should Qwen read? (RQ3; M14)

```
.venv/Scripts/python.exe 04_eval/budget.py --pilot --draws 3 --boot 50     # smoke test, ~20 s
.venv/Scripts/python.exe 04_eval/budget.py                                # 12 projects, label_clean, 20 draws
.venv/Scripts/python.exe 04_eval/budget.py --label label                  # sensitivity
```
- **No new LLM run.** Qwen has read every readable file once (Phase 4). A smaller budget hides the answers of the files that were not picked.
- **What runs,** on each middle date (rolling, like Phase 5), with the Phase-3 learner and ranking:

  | Budget | Files whose LLM answers are used (K) | top | random |
  |---|---|---|---|
  | 5, 10, 20, 50% | budget × the production files on the date, at least 1, at most the readable files | the K readable files with the highest **base-model score** (raw score; ties: smaller file, then path) | K readable files at random, 20 draws, averaged |
  | 100% | every readable file | = the `llm` row of Phase 5 | same |

  - **Readable:** the file has at least one recent commit or past fix (`n_commit_items` + `n_fix_items` > 0).
  - **Scores:** picked files, and files with nothing to read, get the `llm` model's score. Readable files that were not picked get the `counts` model's score: the same learner on the same rows, without the LLM facts.
- **Outputs** (`outputs/study/budget_history/`):
  - `curve_<label>.csv`: one row per budget, with these columns:
    - `top_recall_20`, `random_recall_20`, and random's 2.5–97.5% spread over its draws;
    - `top_minus_random` with `ci_low` and `ci_high` (commit-level), `wilcoxon_p` and `cliffs_delta`;
    - `llm_files` (K), `share_readable_read`, and `top_llm_items` / `random_llm_items` (the history items read: the calls a team would pay for).
  - `summary_<label>.csv`: every row (base, counts, llm, top_*, random_*) against base.
  - `per_date_<label>.csv` and `draws_<label>.csv`.
- **What it answers:** at the same number of files read, does sending Qwen to the riskiest files beat random files, and how much of the 100% result is kept? It is descriptive; there is no win rule.
- **Compare the costs too:** top-scored files have more history, so at the same K they cost more LLM calls. At 5%, on the 12 projects: 133 history items per date against 55.
- **A third strategy, development only (V20):** boundary picks the files nearest the base model's 20% cutoff. See [release_2026-12-20/boundary/README.md](release_2026-12-20/boundary/README.md).

## Phase 7. Test once

1. **Commit the code and `study_settings.py`,** so the test run can be traced to a commit.
2. **Test labels, on the Mongo machine,** at that commit:
   ```
   .venv/Scripts/python.exe 01_data/build_snapshots.py --open-test $METHOD
   ```
   This writes `data/processed/test_labels_<project>.parquet`. The snapshot files keep their newest labels empty. Copy the test-label files to the CPU machine.
3. **Evaluate, on the CPU machine,** once:
   ```
   .venv/Scripts/python.exe 04_eval/evaluate_final.py
   ```
   - Each project's models are trained on **all** its dev dates (oldest + middle) and score its 3 test dates.
   - The script runs the primary label, then the secondary label, on the 12 projects.
   - Every start is logged in `run_log.csv`, and a repeated run prints a warning.
4. **Do not re-run with changed settings.** If something has to change, it is a deviation, reported next to the first result.

**Done on 2026-12-22** ([release_2026-12-22/](release_2026-12-22/README.md)). The machine that ran the test did not have the 20 December vLLM answers. Qwen3-8B was therefore rerun on it through llama.cpp (deviation V26), and `history_facts.py` and Phase 5 were rerun before the test:
```
.venv/Scripts/python.exe 02_llm/run_openrouter.py --config 02_llm/llm_config_local.json   # needs llama-server on port 8080
.venv/Scripts/python.exe 02_llm/history_facts.py
```

**What `evaluate_final.py` reports** (`outputs/study/test/`):

| Row | What it is | Why it is reported |
|---|---|---|
| `draft` | team LightGBM + Equation 1 | the draft as proposed; shows what M6 + M7 alone changed |
| `base` | Phase-3 learner + ranking | the reference |
| 7 simple rankings | random, smallest first, largest first, changes_12m (per line), past_fixes (per line) | RQ1: whether the model beats simple rules |
| `history:llm` | base retrained with the LLM facts (the 100% budget) | RQ2 |
| `history:counts`, `:random3`, `:nonllm`, `:rounded` | base retrained with each control | RQ2: whether a gain is the LLM's |
| `history:shuffled` | `test_shuffles` (100) retrained shuffles; the share ≥ `llm` is reported | RQ2: whether the answers' content matters |
| budget rows: `top_005` … `top_050`, `random_005` … `random_050` (separate files) | the LLM answers used only for the picked files, as in Phase 6, trained on all dev dates | RQ3 |

**What is compared:**

| Comparison | File | Role |
|---|---|---|
| Every simple ranking − `base` | `summary_label_clean.csv` | **RQ1** |
| `history:llm` − `base`: mean recall@20% over the 36 project-dates, commit-level 95% interval | `primary_label_clean.json` (`primary.wins`) | **RQ2, primary.** Wins if the difference ≥ `win_rule_recall` (0.02) and `ci_low` > 0 |
| `history:llm` against `counts`, `random3`, `nonllm` (and `rounded`), past fixes, and the shuffle share | `attribution_label_clean_history.csv`, `primary_*.json` (`beats_controls`, `share_of_shuffles_at_least_llm`) | RQ2: needed to say the gain is the **LLM's**, and that it helps in practice (V22) |
| Budget curve: `top` − `random` at 5, 10, 20 and 50%, commit-level 95% interval; the 100% point is `history:llm` | `budget_curve_label_clean_history.csv`, `budget_summary_label_clean_history.csv`; also in `primary_*.json` under `budgets` | **RQ3**, descriptive |
| `draft` − `base` | `summary_label_clean.csv` | what the new base model changed |
| Per project | `per_project_label_clean.csv` | secondary |
| Pooled recall (all positives together) | `summary_*.csv`, column `pooled_recall_20` | secondary |
| Without dates where one fix commit makes > 50% of positives | `summary_label_clean_no_dominant.csv` | robustness |
| Everything on `label` | `*_label.*` | sensitivity (M2) |

**Columns in every summary:**
- `recall_20`: the mean over project-dates; dates with no positive are left out.
- `recall_10`, `recall_30`; `pooled_recall_20` (the test summary only: bug-fix files found over all dates ÷ all bug-fix files).
- `files_read` and `clean_before_first` (the cost side of a ranking).
- `popt`.
- `ap`: average precision over the whole reading order (counts files read, not lines).
- `commits_found`: the share of fix commits with at least one file read (only when the fix-commit columns exist).
- `found_files` and `positives`.
- `diff_vs_ref`, `ci_low`, `ci_high`: the commit-level bootstrap, 2,000 replicates.
- `wilcoxon_p`, `cliffs_delta`: over the paired project-date values.
- `grouped_by_commits`: False means the fix-commit columns were missing and the interval treats files as independent. Rebuild the snapshots (Phase 1).

## Troubleshooting

| Message | Meaning, what to do |
|---|---|
| `study_settings.py settings not filled in: [...]` | a setting is `TBD`; fill it in |
| `manifoldcf has no hand line labels (label_clean is always 0)` | the pilot has no hand labels; use `--pilot` (it switches to `label`) |
| `... has no LLM values for [...]: run the LLM step of this arm first` | the facts were built without answers; run the Qwen step and `history_facts.py` |
| `an input has no answer: run run_qwen.py` | the Qwen run is incomplete, or the response cache was not copied in |
| `run_qwen.py` exits with code 2 | responses are missing and there is no vLLM here; run it on the GPU machine |
| `run_openrouter.py` exits with code 2 | some API calls failed (printed); rerun it, and only the missing ones are sent again |
| `OPENROUTER_API_KEY is not set` | the hosted backend needs it in the shell for this run; never write it into a file |
| `grouped_by_commits` False | snapshots built without the fix-commit columns; rebuild them (Phase 1) |
| `env` stage fails on the Python version | use Python 3.13.1 (`.python-version`) |
