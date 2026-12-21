# PLAN: running the methodology-v2 study

This is the run book for the group and for the coding agents working for them. It says what to run, in which order, on which machine, what each step must show before the next one starts, what is compared, and what goes into the report.

- What changed and why: [IMPLEMENTED_METHODOLOGY.md](IMPLEMENTED_METHODOLOGY.md).
- Full reasoning and evidence: [analysis_2026-12-16/IMPLEMENTATION_PLAN.md](analysis_2026-12-16/IMPLEMENTATION_PLAN.md).
- Settings of the study and of the final test: [study_settings.py](study_settings.py). PROTOCOL.md and its freeze check were removed on 2026-12-21 (deviation V23); below, "write in PROTOCOL.md" now means `study_settings.py` for settings, and the report for results.

**This version (group decision, 2026-12-19):**
- **One LLM arm, the history arm** (M9–M11): the LLM reads each file's recent commits and past fixes once; the facts are the commit-type shares and the three fix-item answers as "any" and "share".
- **The open-report arm (M8) will not be run in this study** (Phase 4a), for time. Nobody needs to run it; its code stays in the repository for reference.
- **Budget curves replace the selector** (Phase 6, M14): the LLM's answers are used for 5, 10, 20, 50 and 100% of the files, picked by the base score or at random. Nothing learned picks the files.
- **Primary comparison:** `history:llm` (the 100% budget) against `base`, with the controls.

## Status on 2026-12-19, and what still needs to be done

**Done** (development dates only; every table is in [release_2026-12-19/](release_2026-12-19/README.md)):
- **Code** for this version: the history arm, its controls, the budget curves, the hosted LLM backend, base models
  saved per project, and one model for all projects as a check (branch `methodology-v2`).
- **Pilot** (manifoldcf, cayenne; old `label`): Phases 3, 2, 5 and 6, with hosted Qwen3.5-9B answers. History arm:
  FAIL (`llm` 0.394 against `base` 0.386).
- **commons-math and wss4j** (`label_clean`): Phases 3, 2, 4b (LLM run, without the hand check), 5 and 6. History
  arm: FAIL (`llm` 0.373 against `base` 0.307, interval −0.034 to +0.185; no shuffle reaches `llm`). Budget
  curves: top ahead of random at every budget, no interval above 0.
- **The 12 method projects:** the Phase 3 table per project and pooled; the four base models of every project,
  trained on its dev dates (`release_2026-12-19/base_models/`); one model for all 12 projects against one model
  per project. Nothing beats the report's setup clearly; past fixes (0.314) is ahead of every learned pair; with
  one model for all projects, logistic regression + per line gains +0.066 (+0.012 to +0.120).
- **Base model chosen (2026-12-19):** small LightGBM + Equation 1 (0.287), the best pair, instead of the Phase 3
  rule's logistic regression + per line (0.231); deviation V16, written into PROTOCOL.md. It clearly beats random,
  smallest first and largest first, but not past fixes (0.314), so the `llm` row must also beat past fixes.
- **LLM model decided (2026-12-19):** the study's answers come from **Qwen3-8B** (the pinned `Qwen/Qwen3-8B-AWQ`
  on vLLM). Every LLM result so far used the hosted Qwen3.5-9B and is **provisional**.
- **History arm on all 12 projects, provisional** (`label_clean`, each project's own models, hosted Qwen3.5-9B
  answers without the hand check, run `openrouter-20261219T144828Z`, $0.51):
  - with small + Equation 1: **FAIL, `llm` 0.289 against `base` 0.287** (+0.003, −0.040 to +0.042); 5.0% of the
    shuffles reach `llm`; `llm` clearly beats no control and stays below past fixes (0.313). On `label`: −0.024.
    Budget curves: every point within 0.02 of `base`, no interval above 0;
  - with the rule's pick, logistic regression + per line, run first: FAIL, `llm` 0.260 against `base` 0.231;
  - a check with one model for all projects (`--training all_projects`, not the study's setting): FAIL.
  - Together: the LLM facts mostly make up for a weak base model. Details: section 5 of the release README.
- **Hand-off folder for the LLM round:** `base_models_per_project/`: the per-project base models, their results
  without any LLM (with small + Equation 1 as the chosen pair), and the steps to run the LLM round on top.

**Still to do, in this order:**

| # | What | Who, where | Notes |
|---|---|---|---|
| 1 | Decision 1: stack traces in the fix items | group | **Decided 2026-12-19:** file paths and pasted stack traces are not code. `build_inputs.py` keeps them, so the LLM inputs and answers of 2026-12-19 stand. |
| 2 | Rebuild the snapshots with the fix-commit columns | Mongo machine, Phase 1 | The 2026-12-17 release has no `label_fix_commits` / `label_clean_fix_commits`, so every interval so far is file-level (`grouped_by_commits` False). The rule below needs commit-level intervals before the test. If the rebuild cannot be done in time, keep file-level intervals and report it as a threat. |
| 3 | Write the base model into PROTOCOL.md | group | **Done 2026-12-19:** `base_learner: small`, `ranking: eq1` (deviation V16). Each project keeps its own models (`training: per_project`). Past fixes is not beaten, so the `llm` row must also beat it. |
| 4 | Fix `power.py`, then power on the 12 projects | CPU, Phase 2 | Run on 2026-12-19 with small + Equation 1 (reference 0.287): 0.04, but the simulation overstates power. The simulated new method finds every positive the reference finds (the same random draw per commit), so it never loses a file. Simulate methods that also lose files (for example from the dev per-date differences of `llm` and `base`). As a rough guide, the dev interval of `llm` − `base` (±0.041 over 88 dates) gives about 0.09 for 36 test dates. Then write `win_rule_recall` into PROTOCOL.md. **2026-12-21:** `power.py` corrected; `win_rule_recall` set to 0.02 instead of the simulated value (V21). Corrected run on the 12 projects: smallest detectable difference 0.15; power 0.08 for a true gain of 0.02. |
| 5 | Hand check of the new prompts' answers | two people, Phase 4b step 2 | Not done; kappa ≥ 0.6, on **Qwen3-8B** answers: run `run_qwen.py --limit` on a small sample first, check it, then run the rest (#6). Record it in PROTOCOL.md (M11 row). |
| 6 | LLM run on the 12 projects with **Qwen3-8B** | GPU machine, Phase 4b step 3 | **Needed:** the study's model is Qwen3-8B (`run_qwen.py`, `02_llm/LLM_RUN.md`; about 14,500 requests). The inputs in `data/llm/` are built and can be reused; keep today's masking (group decision, 2026-12-19). The hosted run of 2026-12-19 (14,491 answers, $0.51) is provisional only. Zip `data/llm/responses/` to the Drive. |
| 7 | History arm and budget curves on the 12 projects | CPU, Phases 5 and 6 | Provisional run on 2026-12-19 with the hosted answers: FAIL (see above). **Rerun after #6** (and #2 if done): `history_facts.py`, then the commands in section 5 of the release README; about 20 minutes. |
| 7b | Should the test also require beating past fixes? | group, before #8 | The Phase 3 rule says the `llm` row must also beat the best simple ranking (past fixes) when the base does not. Phase 5 does this on the dev dates, but PROTOCOL.md section 3 and `evaluate_final.py` require only `counts`, `random3`, `nonllm` and the shuffles. **Decided 2026-12-21:** yes, for the claim that the LLM helps in practice; added to section 3 and to `evaluate_final.py` (V22). |
| 8 | Run the test | Mongo machine + CPU, Phase 7 | Needs the Qwen3-8B `data/llm/history_facts.parquet`. No freeze step (V23). |
| 9 | Write-up | everyone, Phase 8 | Including the items added on 2026-12-19 (base-model variability, the base-model deviation V16 and both history-arm runs, one model for all projects, unmasked identifiers). |
| 10 | Push `methodology-v2` and merge the pull request into `main` | | |

**Handing the repository to someone new:**
- **First, from whoever hands it over:**
  - commit and push everything to `methodology-v2` (a clone only has what is pushed);
  - share on the Drive what git does not hold: the snapshot release `release_hand_labelled_2026-12-17` (into
    `data/processed/`), the text export `export_12_method_projects_2026-12-19` (into `data/export/`), and, if you
    want to save the rebuild, `data/llm/` (privately: it holds developer e-mail addresses);
  - no API key is needed: the study's LLM runs locally on a GPU.
- **Then the newcomer:**
  1. sets up Python 3.13 from `requirements.lock`, copies the data in, and runs the tests (`pytest -q`). The test
     `test_checksum_file_lists_every_data_file` fails while `data/processed/` or `data/export/` holds files that
     are not in `01_data/data_checksums.sha256`, such as the 2026-12-17 release snapshots; record them with
     `01_data/checksums.py` (PROTOCOL.md, "Data checksums recorded");
  2. reruns Phase 3 and checks it matches `base_models_per_project/` (its README, step 2);
  3. reads the rules below and `base_models_per_project/README.md`;
  4. takes the next open row of the table above.

## 0. Rules for every person and agent

1. **The test labels are for the final test only.** No code check enforces this since 2026-12-21 (V23).
   - Do not read labels of `group_name == "newest"` rows.
   - Run `build_snapshots.py --open-test` and `04_eval/evaluate_final.py` only when every setting is decided.
   - If a step seems to need test labels, stop and ask the group.
2. **Never commit data.** `data/` and `outputs/` are git-ignored; share them as dated zips on the team Drive. Commit code and documents only. The only exceptions are the dated release folders `release_2026-12-15/` and `release_2026-12-19/`, and `base_models_per_project/` (models and result tables, no LLM text), force-added on purpose; each README says so.
3. **A failed go/no-go is a result, not a bug.** Do not lower a threshold, change a prompt or swap a model to make a check pass. Report the numbers to the group. Any change after a result is known goes into `deviations_from_draft.md` with its date.
4. **Prompts are versioned.** An edited prompt is refused until it gets a new version in `02_llm/prompts/versions.json`. A new version means new LLM responses.
5. **Use the project interpreter:** `.venv/Scripts/python.exe` on Windows, `.venv/bin/python` elsewhere. Python 3.13.1 (`.python-version`); the `env` stage checks it.
6. **Run from the repo root.** Every number written into the report or into PROTOCOL.md must name the output file it came from.
7. **Try every runner on the pilot first** (`--pilot`: manifoldcf and cayenne, old `label`). It is fast and shows the code works before the long runs.

## 1. Machines and data

| Machine | Used for | Needs |
|---|---|---|
| **Mongo machine** (lab server) | re-export tables, rebuild snapshots, line-label coverage, and at Phase 7 the test labels | MongoDB 4.4 with the SmartSHARK 2.2 restore, the git repos (`01_data/extract_repos.py`) |
| **CPU machine** (any laptop) | all modelling, controls, checks | `data/processed/`, `data/export/`, `data/llm/` from the Drive zips |
| **GPU machine** (Linux, NVIDIA, 16 GB) | the LLM run of the history arm | `.venv-gpu` from `02_llm/requirements-gpu.txt`; `data/llm/inputs.parquet` |
| **No GPU: hosted backend** (any machine with internet) | only for trying the pipeline (`02_llm/run_openrouter.py`) | `OPENROUTER_API_KEY` in the environment. **Another model** (Qwen3.5-9B). **Not for the study's answers:** the study uses Qwen3-8B (group decision 2026-12-19) |

| File (git-ignored) | Made by | Needed for |
|---|---|---|
| `data/processed/snapshots_<project>.parquet`, with `label_fix_commits` and `label_clean_fix_commits` | Phase 1 rebuild (Mongo) | everything; without the two columns, intervals fall back to one group per file (`grouped_by_commits = False`) |
| `data/export/issues, issue_events, comments, commits, file_actions, files .parquet`; `event_fields.csv` | Phase 1 re-export (Mongo) | the history arm (commit messages, bug reports, comments); the status events only for the skipped report arm |
| `data/tokenizer/` | `reproduce.py --only tokenizer` | `build_inputs.py`, `report_inputs.py`, `run_qwen.py` |
| `data/llm/inputs.parquet`, `input_map.parquet` → `answers.parquet` | Phase 4b | history arm |
| `data/llm/open_reports.parquet`, `report_inputs.parquet`, `report_map.parquet`, `report_candidates.parquet` → `report_answers.parquet` | Phase 4a | report arm (not run) |
| `data/llm/responses/`, `data/llm/runs/` | the LLM run (GPU or hosted) | the cache; zip and share |
| `data/processed/test_labels_<project>.parquet` | Phase 7 only (Mongo, after the freeze) | the test |

The 12 method projects, used in the commands below:
```
METHOD="ant-ivy commons-math wss4j commons-configuration commons-vfs opennlp commons-compress parquet-mr giraph commons-jcs commons-net santuario-java"
PILOT="manifoldcf cayenne"
```

## 2. Order of work

| Phase | What | Machine | Done when | Writes to PROTOCOL.md |
|---|---|---|---|---|
| 0 | Set up, decision 1 | any | the env stage passes; the group answers decision 1 | decision 1 |
| 1 | Data: re-export, rebuild, checks | Mongo, then CPU | the rebuild matches the old labels; coverage and project tables exist | Phase 1 rows |
| 3 | Base model and ranking | CPU | the choice file exists | `base_learner`, `ranking` |
| 2 | Power, win rule | CPU | the smallest detectable difference is known | `win_rule_recall` |
| 4a | Report arm | – | **not run in this study** (M8) | – |
| 4b | History arm: inputs, hand check, LLM run, facts | CPU + GPU (or hosted) | facts exist; hand-check kappa recorded | M11 row, LLM backend row |
| 5 | The history arm against its controls | CPU | verdict file exists (PASS or FAIL) | Phase 5 row |
| 6 | Budget curves: top-scored against random picking | CPU | curve file exists | Phase 6 row |
| 7 | Open the test once, evaluate | Mongo + CPU | `outputs/study/test/` exists | – |
| 8 | Write-up | – | – | – |

Phase 3 runs before Phase 2 because the power simulation starts from the chosen model's dev recall. Phase 6 needs the Phase 3 choice and the history facts.

## Phase 0. Set up

```
git checkout methodology-v2            # or main, after this branch is merged
py -3.13 -m venv .venv                 # Linux: python3.13 -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.lock
.venv/Scripts/python.exe reproduce.py --only env
.venv/Scripts/python.exe reproduce.py --only tokenizer
.venv/Scripts/python.exe reproduce.py --only tests
```
- **Done when:** `env` passes and `tests` passes.
- **Decision 1 (group):** do file paths and stack traces pasted into bug reports count as "no code"? In this version it concerns the history arm's fix items, which hold the text of the bug report each past fix closed. If no, stack-trace lines must be removed from the fix items before the LLM run. That is not implemented: it needs a change in `02_llm/build_inputs.py` and a new input version. **Answered on 2026-12-19: they are not code; the inputs keep them as they are.**

## Phase 1. Data

**On the Mongo machine:**
```
.venv/Scripts/python.exe 01_data/export_tables.py --csv $METHOD $PILOT     # adds status/resolution/type events
.venv/Scripts/python.exe 01_data/build_snapshots.py $METHOD $PILOT         # adds the fix-commit columns
.venv/Scripts/python.exe 01_data/checks/check_rebuild_vs_existing.py <old_dir> <run1_dir> <run2_dir>
.venv/Scripts/python.exe 01_data/checks/line_label_coverage.py $METHOD
.venv/Scripts/python.exe 01_data/checksums.py --write
```
Check the output:
- **`data/export/event_fields.csv`** lists the event fields per project. `status` and `resolution` must appear; the script warns if they don't. If the type field has another name, add it to `FIELDS` in `02_llm/open_reports.py`.
- **The rebuild:** only the two new columns may differ from the hand-labelled release. Any other difference: stop and report.
- **Line-label coverage:** `outputs/checks/line_label_coverage.csv`. List every project-year marked `LOW` (below 90%) in PROTOCOL.md. A project whose newest years are LOW is flagged, not silently dropped.

Zip `data/processed/` and `data/export/` with the date and put them on the Drive.

**On the CPU machine,** after unzipping:
```
.venv/Scripts/python.exe reproduce.py --only data
.venv/Scripts/python.exe 01_data/checks/project_checks.py          # 12 projects, label_clean
.venv/Scripts/python.exe 01_data/checks/project_checks.py --label label
```
**Report** from `outputs/checks/project_checks.csv` and `project_dates.csv`:
- dates per group;
- files per date;
- positives on oldest and middle dates;
- buggy rows whose six facts equal a clean row (B4);
- dev dates where one fix commit makes more than half of the positives (A4).

## Phase 3. Base model and ranking (M4, M6, M7)

```
.venv/Scripts/python.exe 04_eval/select_base.py --pilot --boot 100     # smoke test, ~20 s
.venv/Scripts/python.exe 04_eval/select_base.py                        # 12 projects, label_clean, 2000 replicates
.venv/Scripts/python.exe 04_eval/select_base.py --label label          # sensitivity
```
- **What runs:**
  - 4 learners (`draft`, `small`, `small_pct`, `logreg`) × 3 rankings (`eq1`, `per_line`, `cbs`), on the six facts;
  - the 7 simple rankings.

  Rolling over each project's middle dates: each date is scored by a model trained on all earlier dates.
- **What is compared:**
  - every pair against `draft/eq1`, the draft as it ran (`summary_<label>.csv`; differences are row minus draft);
  - the choice against every simple ranking (`vs_choice_<label>.csv`; row minus choice).
- **Choice rule** (printed and saved in `choice_<label>.json`):
  1. take the best pair;
  2. keep all pairs whose interval against it includes 0;
  3. take the simplest of those (logreg < small < small_pct < draft; per_line and eq1 < cbs);
  4. it must beat every simple ranking with the interval above 0.

  If it does not, the file says so, and the LLM arms are also compared against the best simple ranking (Phase 5 adds that row).
- **Write in PROTOCOL.md:** `base_learner`, `ranking`, and whether step 4 passed.
- **Done on 2026-12-19:** the group wrote `base_learner: small`, `ranking: eq1` (the best pair) instead of the rule's logistic regression + per line (deviation V16). From then on `select_base.py` writes the rule's pick as `rule_choice` and the PROTOCOL.md pair as `choice`, and checks step 4 for the pair used. Step 4 fails (past fixes is not beaten), so Phase 5 keeps the past-fixes row.
- **Models to share:** `04_eval/base_models.py --snapshots data/<release>/parquet` runs the same table per project for the 12 method projects and saves every learner fit on each project's dev dates (LightGBM text files, logistic regression as JSON), with a README, a manifest per project and a zip, in `outputs/base_models/`. It does not change `choice_<label>.json`.

## Phase 2. Power and the win rule (M5)

```
.venv/Scripts/python.exe 04_eval/power.py --pilot --sims 20 --boot 100    # smoke test
.venv/Scripts/python.exe 04_eval/power.py                                 # 100 simulations, 200 replicates each
```
- Simulates 12 projects × 3 test dates from the middle dates, keeping how positives clump into fix commits. The method under test finds each commit's positives with probability p0 + delta; p0 is the chosen model's dev recall.
- **Output:** `outputs/study/power/power_label_clean.csv`. It gives the power per delta and the smallest delta with power ≥ 0.8, in recall and in files per test date.
- **Write in PROTOCOL.md:** `win_rule_recall` = that delta, or larger. Never smaller. (Not followed: the value was set to 0.02 on 2026-12-21, deviation V21.)

## Phase 4a. Report arm (M8): bug reports open on the date → file paths

**Not run in this study (group decision, 2026-12-19).** Skip this phase. The steps below only document the design; nobody should run them for this study.

**Step 1: open reports and the go/no-go (CPU).**
```
.venv/Scripts/python.exe 02_llm/open_reports.py                       # 12 projects
.venv/Scripts/python.exe 02_llm/checks/open_report_coverage.py --coverage
```
- `data/llm/open_report_states.csv` counts, per project, the reports that were `open`, `closed`, `not_bug`, `not_created` or `status_unknown`. `status_unknown` reports are left out; report how many there are.
- **GO / NO-GO:** `outputs/study/report_checks/coverage_label_clean.csv` gives the share of dev positives fixed for a report already open on the date.
  - **≥ 25%: go.**
  - Below 25%: drop the arm, set `main_arm: history`, and report the number.

**Step 2: candidates and inputs (CPU).**
```
.venv/Scripts/python.exe 02_llm/report_inputs.py
.venv/Scripts/python.exe 02_llm/report_facts.py                       # non-LLM facts only (no answers yet)
.venv/Scripts/python.exe 02_llm/checks/open_report_coverage.py --candidates
.venv/Scripts/python.exe 02_llm/run_qwen.py --arm reports --dry-run   # calls and tokens before the GPU run
```
- **Candidate recall:** `candidates_label_clean.csv` gives the share of a fix's true files that are among the report's candidates.
  - If it is below 60%, improve the candidate search (`02_llm/report_candidates.py`) **on dev dates** before the GPU run.
  - Record the before and after numbers.
- **Cost:** report the dry-run's number of calls and tokens to the group before the run.

**Step 3: GPU run.** Copy `data/llm/report_inputs.parquet` and `data/tokenizer/` to the GPU machine, then:
```
.venv-gpu/bin/python 02_llm/run_qwen.py --arm reports --limit 20      # smoke test; read 5 answers by hand
.venv-gpu/bin/python 02_llm/run_qwen.py --arm reports
```
Zip `data/llm/responses/` and `data/llm/runs/` with the date onto the Drive.

**Step 4: facts and quality (CPU),** after unzipping the responses:
```
.venv/Scripts/python.exe 02_llm/run_qwen.py --arm reports             # reads the cache, writes report_answers.parquet
.venv/Scripts/python.exe 02_llm/report_facts.py                       # now with the LLM facts
.venv/Scripts/python.exe 02_llm/checks/open_report_coverage.py --quality
```
- **Quality:** `quality_label_clean.csv` gives hit@1 and hit@3 (is a true file the top candidate, or in the top 3?) for the LLM's P(F = yes) against the search order. The LLM should beat search. If it doesn't, report it; Phase 5 still runs.
- **What the LLM answers per report:** `clues` (quoted words), `code_bug` (yes/no), and `F01`…`Fn` (yes/no per candidate). The probabilities come from the logprobs (`llm.value_probs`).
- **The facts per file and date** (`data/llm/report_facts.parquet`):
  - `n_reports`;
  - `report_p_max` and `report_share` (LLM; each pair weighted by P(code_bug), below 0.001 set to 0);
  - `report_p_sum` (sensitivity check);
  - `nl_mentioned`, `nl_stack`, `nl_search_top3`, `nl_earlier_commit` (non-LLM).

## Phase 4b. History-text arm (M9): commit type and fix-item facts

**Step 1: inputs (CPU).**
```
.venv/Scripts/python.exe 02_llm/build_inputs.py                       # 12 projects; masks every issue key
.venv/Scripts/python.exe 02_llm/keyword_facts.py
.venv/Scripts/python.exe 02_llm/run_qwen.py --dry-run
```
Check: no issue key is left in the inputs. `02_llm/test_inputs.py` checks the pattern; also spot-check 20 inputs by hand.

**Step 2: hand check (M11; two people, before the full run).** This step is manual and has no script yet.
- Draw a new sample of 160 items from the 12 projects' **oldest** dates, with seed 42.
- Two people answer the prompt's questions without seeing the LLM answer.
- Run the GPU smoke test on the sample, then compute kappa between the two people, and between each person and the LLM.
- **Rule:** kappa ≥ 0.6 → the prompt is frozen. Otherwise revise it at most twice, each time with a new version, and report both.

Store the sample ids and answers in `hand_labels/`.

**Step 3: LLM run.** On the GPU machine (the pinned model), copy `data/llm/inputs.parquet` and `data/tokenizer/`, then:
```
.venv-gpu/bin/python 02_llm/run_qwen.py --limit 20
.venv-gpu/bin/python 02_llm/run_qwen.py
```
Without a GPU, the hosted backend sends the same inputs and prompts to OpenRouter (`02_llm/llm_config_openrouter.json`). It costs about $0.25 per 4,000 inputs:
```
.venv/Scripts/python.exe 02_llm/run_openrouter.py --dry-run     # requests, saved, missing, token estimate
.venv/Scripts/python.exe 02_llm/run_openrouter.py --limit 20    # smoke test; read 5 answers by hand
.venv/Scripts/python.exe 02_llm/run_openrouter.py               # the rest; reruns retry only the missing ones
```
It needs `OPENROUTER_API_KEY` set in the shell (never in a file). It uses another model (Qwen3.5-9B), so write "hosted backend" in the PROTOCOL.md LLM backend row and add a dated entry to `deviations_from_draft.md`. Use one backend for the whole run; do not mix answers from the two.
The new prompt versions (`fix_item` v3, `commit_message` v2) change every request key, so every history input is generated again. Zip `data/llm/responses/` and `data/llm/runs/` onto the Drive.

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

## Phase 5. Does each arm help? (M12, M13)

```
.venv/Scripts/python.exe 04_eval/arm_controls.py --arm history --pilot --shuffles 2 --boot 50   # smoke test
.venv/Scripts/python.exe 04_eval/arm_controls.py --arm history                                 # 40 shuffles
.venv/Scripts/python.exe 04_eval/arm_controls.py --arm history --label label                   # sensitivity
```
(The report-arm column below is kept for reference; that arm is not run in this study.)
- **The setup:** one model for all files, with the Phase-3 learner and ranking (read from PROTOCOL.md, or from the Phase-3 choice file while PROTOCOL.md says `TBD`). It runs rolling over the middle dates of the 12 projects.
- **The rows:** each row adds columns to the six facts.

  | Row | History arm adds | Report arm adds |
  |---|---|---|
  | `base` | – | – |
  | `counts` | `n_commit_items`, `n_fix_items` | `n_reports` |
  | `random3` | counts + `rand_1..3` | counts + `rand_1..3` |
  | `nonllm` | counts + `kw_*` | counts + `nl_*` |
  | `rounded` | counts + LLM facts rounded to 2 decimals | same |
  | `llm` | counts + `llm_*` | counts + `report_p_max`, `report_share` |
  | `llm_sum` | – | counts + `report_p_sum` (sensitivity) |
  | best simple ranking | only if Phase 3 step 4 failed | same |
  | `shuffled` × 40 | `llm` with facts shuffled within (date, `n_commit_items` or `n_fix_items`), retrained each time | `llm` with q shuffled among the same report's candidates, re-aggregated and retrained |

- **The comparisons:** `summary_<label>.csv`; differences are **row minus `llm`**, with commit-level 95% intervals.
- **PASS needs all of:**
  1. `llm` beats `base`, `counts`, `random3`, `nonllm`, and the best simple ranking if it is listed. That is, each row's interval (row minus llm) is entirely below 0.
  2. `rounded` still beats `counts` (interval above 0).
  3. Fewer than 5% of the shuffles reach `llm`'s recall.
- **Extra analyses:**
  - history: `within_count_auc_<label>.csv`, the AUC of each fact among files with the same item count (0.5 = nothing beyond the count);
  - reports: `new_positives_<label>.csv`, recall counting only positives **not** fixed in the previous 12 months.
- **Output:** `outputs/study/phase5_<arm>/verdict_<label>.json` (PASS/FAIL plus the reasons). A FAIL is reported as a negative result with this table. The arm is still run on the test in Phase 7.
- **Write in PROTOCOL.md:** the history-arm verdict.

## Phase 6. Budget curves (M14): which files should the LLM read?

```
.venv/Scripts/python.exe 04_eval/budget.py --pilot --draws 3 --boot 50     # smoke test, ~20 s
.venv/Scripts/python.exe 04_eval/budget.py                                # 12 projects, label_clean, 20 draws
.venv/Scripts/python.exe 04_eval/budget.py --label label                  # sensitivity
```
- **No new LLM run.** The LLM has read every readable file once (Phase 4b). A smaller budget hides the answers of the files that were not picked.
- **What runs,** on each middle date (rolling, like Phase 5), with the Phase-3 learner and ranking:

  | Budget | Files whose LLM answers are used (K) | top | random |
  |---|---|---|---|
  | 5, 10, 20, 50% | budget × the production files on the date, at least 1, at most the readable files | the K readable files with the highest **base-model score** (raw score; ties: smaller file, then path) | K readable files at random, 20 draws, averaged |
  | 100% | every readable file | = the `llm` row of Phase 5 | same |

  - **Readable:** the file has at least one recent commit or past fix (`n_commit_items` + `n_fix_items` > 0).
  - **Scores:** picked files, and files with nothing to read, get the `llm` model's score. Readable files that were not picked get the `counts` model's score: the same learner on the same rows, without the LLM facts.
- **Outputs** (`outputs/study/budget_history/`):
  - `curve_<label>.csv`: one row per budget, with `top_recall_20`, `random_recall_20` and random's 2.5–97.5% spread over its draws; `top_minus_random` with `ci_low` and `ci_high` (commit-level), `wilcoxon_p` and `cliffs_delta`; `llm_files` (K), `share_readable_read`, and `top_llm_items` / `random_llm_items` (history items read: the calls a team would pay for);
  - `summary_<label>.csv`: every row (base, counts, llm, top_*, random_*) against base;
  - `per_date_<label>.csv` and `draws_<label>.csv`.
- **What it answers (RQ2):** at the same number of files read, does sending the LLM to the riskiest files beat random files, and how much of the 100% result is kept? It is descriptive; there is no win rule.
- **Compare the costs too:** top-scored files have more history, so at the same K they cost more LLM calls. On the pilot, at 5%: 485 items against 202.
- **Write in PROTOCOL.md:** the Phase 6 row (the file name and the curve in one line).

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
   Each project's models are trained on **all** its dev dates (oldest + middle) and score its 3 test dates. The script runs:
   - the primary label, then the secondary label, on the 12 projects;
   - then the pilot, on `label`, for each arm whose facts cover the pilot.
4. **Do not re-run with changed settings.** If something has to change, it is a deviation, reported next to the first result.

**What `evaluate_final.py` reports** (`outputs/study/test/`):

| Row | What it is | Why it is reported |
|---|---|---|
| `draft` | team LightGBM + Equation 1 | the draft as proposed; shows what M6 + M7 alone changed |
| `base` | Phase-3 learner + ranking | the reference |
| `history:llm` | base retrained with the history arm's LLM facts (the 100% budget) | the study's question (RQ1) |
| `<arm>:counts`, `:random3`, `:nonllm`, `:rounded` (`:llm_sum`) | base retrained with each control | whether a gain is the LLM's |
| `<arm>:shuffled` | `test_shuffles` retrained shuffles; the share ≥ llm is reported | whether the answers' content matters |
| 7 simple rankings | random, smallest first, largest first, changes_12m (per line), past_fixes (per line) | whether any model is needed |
| budget rows: `top_005` … `top_050`, `random_005` … `random_050` (separate files) | the LLM answers used only for the picked files, as in Phase 6, trained on all dev dates | RQ2 |

**What is compared:**

| Comparison | File | Role |
|---|---|---|
| `<main_arm>:llm` − `base`: mean recall@20% over the 36 project-dates, commit-level 95% interval | `primary_label_clean.json` (`primary.wins`) | **Primary.** Wins if the difference ≥ `win_rule_recall` and `ci_low` > 0 |
| `<main_arm>:llm` against its `counts`, `random3`, `nonllm` (and `rounded`), and the shuffle share | `attribution_label_clean_<arm>.csv`, `primary_*.json` (`beats_controls`, `share_of_shuffles_at_least_llm`) | Needed to say the gain is the **LLM's** |
| Every row − `base` | `summary_label_clean.csv` | secondary: draft, simple rankings |
| Budget curve: `top` − `random` at 5, 10, 20 and 50%, commit-level 95% interval; the 100% point is `history:llm` | `budget_curve_label_clean_history.csv`, `budget_summary_label_clean_history.csv`; also in `primary_*.json` under `budgets` | secondary, descriptive (RQ2) |
| Per project | `per_project_label_clean.csv` | secondary |
| Pooled recall (all positives together) | `summary_*.csv`, column `pooled_recall_20` | secondary |
| Without dates where one fix commit makes > 50% of positives | `summary_label_clean_no_dominant.csv` | robustness |
| Everything on `label` | `*_label.*` | sensitivity (M2) |
| Pilot (manifoldcf, cayenne), `label` | `*_pilot_label.*` | reported separately: its test was opened early |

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
- `grouped_by_commits`: False means the fix-commit columns were missing and the interval treats files as independent. Fix it with the rebuild (Still to do, #2); if that cannot be done in time, report it as a threat.

## Phase 8. Write-up: what goes into the report

1. **Data:** the 12 projects and the pilot; the Phase 1 tables (dates, files, positives, clumps, identical rows, line-label coverage).
2. **Base model (dev):** the Phase-3 table: 4 learners × 3 rankings + 7 simple rankings, recall@20% with files read, the rule's pick, the group's choice with its reasons (V16), and the step 4 check. This is the M6 + M7 effect: draft/eq1 against the choice. Also: the per-project tables and why the best model changes from project to project (4–15 positives per date; the split-half check), and one model for all 12 projects against one per project (`release_2026-12-19/README.md`, sections 1 and 2).
3. **Power:** the power curve and the win rule.
4. **History arm:** the hand-check kappa, the LLM backend used, the Phase 5 table, the within-count AUC, and the verdict. If it fails, it is reported as a negative result with the reason (files of one commit share their text, D1).
5. **Budget curves (dev):** the Phase 6 curve (top and random against the budget, with `base`, `counts` and `llm` as horizontal references), top − random with intervals, and the LLM items read at each budget.
6. **Test:**
   - the primary comparison, with its interval and the win rule;
   - the attribution rows;
   - the budget curve on the test dates;
   - every row of the test summary;
   - per project, pooled, and without dominant dates;
   - `label`;
   - the pilot, kept separate.
7. **Threats to validity:**
   - the label means "fixed soon" (B3);
   - Qwen3 may have seen these public projects;
   - the input cap (6,000 tokens per history input);
   - if the hosted backend was used: another model than the pinned one, served without a seed;
   - the open-report arm (M8) was designed but not run, for time: say so, and name it as future work;
   - identifiers that were not masked: git commit hashes, SVN revision numbers, URLs, `#` references and e-mail addresses reached the LLM in 9.5% of the commons-math and wss4j inputs and 13.4% of the pilot inputs (mostly in bug-report comments); the e-mail addresses (public Apache text) went to the hosted API;
   - few positives per project-date (4–15): per-project results are noisy, and only pooled results are claimed;
   - file-level intervals, if the snapshots were not rebuilt with the fix-commit columns;
   - drift;
   - SmartSHARK link errors;
   - the pilot test was opened early.
8. **Deviations:** every entry in `deviations_from_draft.md` from 2026-12-18 on.

## Troubleshooting

| Message | Meaning, what to do |
|---|---|
| `study_settings.py settings not filled in: [...]` | fill those keys (Phases 2 and 3) |
| `manifoldcf has no hand line labels (label_clean is always 0)` | the pilot has no hand labels; use `--pilot` (it switches to `label`) |
| `... has no LLM values for [...]: run the LLM step of this arm first` | that arm's facts were built without answers; run its GPU step and its facts script |
| `an input has no answer: run run_qwen.py` | the GPU run is incomplete, or the cache zip was not unpacked |
| `run_qwen.py` exits with code 2 | responses are missing and there is no vLLM here; run it on the GPU machine, or use `run_openrouter.py` |
| `run_openrouter.py` exits with code 2 | some API calls failed (printed); rerun it, and only the missing ones are sent again |
| `OPENROUTER_API_KEY is not set` | set it in the shell for this run; never write it into a file |
| `grouped_by_commits` False | snapshots built before methodology-v2; rebuild them (Phase 1) |
| `WARNING: no 'status' events found` | check `data/export/event_fields.csv` for the field names; adjust `EVENT_FIELDS` / `FIELDS` |
| `env` stage fails on the Python version | use Python 3.13.1 (`.python-version`) |
