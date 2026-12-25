# CS588: Budget-aware file-level defect prediction with LLM-read history

CS588 course project, Bilkent University, Fall 2026.

We predict which production Java files of an Apache project will receive a validated bug fix in the next 6 months. The files are then ranked so that a reviewer who reads the first 20% of the lines of code finds as many of them as possible. The study asks three questions:

- **RQ1. Can LightGBM beat simple rules?** Does a small LightGBM model on six file facts rank better than simple rules such as "most past fixes first" or "smallest file first"?
- **RQ2. Does reading file history help?** Qwen3-8B reads each file's recent commit messages and past bug fixes (text only, no code). Do its answers, added to the model, find more bug-fix files than the model alone and than a set of controls?
- **RQ3. How many files should Qwen read?** If Qwen may read only 5–50% of the files, which files should it read, and how much of the full result is kept?

## Results at a glance

### Development dates

Rolling over the middle dates, 88 project-dates.

| RQ | Result |
|---|---|
| RQ1 | **Partly.** Small LightGBM + Equation 1 (recall 0.287) clearly beats random (0.197), smallest first (0.191) and largest first (0.177). It is not clearly different from the change and past-fix rankings, and past fixes is ahead (0.314, +0.025, −0.028 to +0.079). [release_2026-12-19](release_2026-12-19/README.md), section 2 |
| RQ2 | **No difference found (FAIL).** `llm` 0.285 against `base` 0.287: −0.002 (−0.039 to +0.036). 7.5% of the retrained shuffles reach `llm`; the rule needs fewer than 5%. [release_2026-12-20/development_results.md](release_2026-12-20/development_results.md) |
| RQ3 | **No strategy is clearly best.** Top-scored, random and boundary picking differ by at most 0.016 at any budget, and no interval excludes 0. Same file |

### Final test

The newest 3 dates of the 12 projects, opened once on 2026-12-22: 36 project-dates, 16,732 file-dates, 147 bug-fix files; 29 project-dates have at least one. The Qwen answers come from a local llama.cpp rerun of Qwen3-8B (deviation V26). Details: [release_2026-12-22/test_results.md](release_2026-12-22/test_results.md).

| RQ | Result |
|---|---|
| RQ1 | **Partly, as on development.** `base` 0.300 clearly beats random (0.193) and smallest first (0.173). Changes in the last 12 months (0.364) and past fixes (0.325) are ahead of it, without a clear interval. |
| RQ2 | **No win (inconclusive).** `llm` 0.394 against `base` 0.300: +0.094 (−0.001 to +0.191), so the interval just includes 0. 3% of the shuffles reach `llm`, and it beats `random3`, but not `counts`, `nonllm` or past fixes. The `rounded` control (the same facts to 2 decimals) scores higher, 0.463, so part of the gain is unstable. On `label`: +0.050 (−0.007 to +0.134). |
| RQ3 | **Top picking keeps the test's gain at 10% of files.** Top-scored picking reaches the full 0.394 at a 10% budget; random picking is at 0.310 there and 0.382 at 50%. Top − random is +0.084 (+0.016 to +0.151) at 10% and +0.059 (+0.018 to +0.102) at 20%. Because the RQ2 gain itself is not a win, this shows where the gain sits, not that reading helps. |

- Recall is the share of bug-fix files found in the first 20% of lines, averaged over project-dates.
- Intervals are 95% bootstrap intervals; the RQ1 development intervals are file-level, all others commit-level.
- RQ2's primary comparison wins only if the gain is at least 0.02 and its interval is above 0 (deviation V21).
- The Qwen answers were checked by two reviewers after the full run (V17, [hand_labels/](hand_labels/README.md)): commit type meets the kappa ≥ 0.6 rule; of the fix questions (20 items), `partial_fix` fails it.

## Method in brief
- **Data:** SmartSHARK 2.2. There are 12 Apache projects with hand-validated bug-fix lines: ant-ivy, commons-math, wss4j, commons-configuration, commons-vfs, opennlp, commons-compress, parquet-mr, giraph, commons-jcs, commons-net and santuario-java.
  - There is one snapshot of the production Java files every 1 January and 1 July.
  - Each project's dates are split into oldest, middle and newest. The newest 3 dates are the final test, opened once.
- **Label:** `label_clean` = 1 if a validated bug-fix commit in the next 6 months changed a hand-labelled bug-fix line of the file. `label`, which counts any change by a fix commit, is the sensitivity check.
- **Base model:** a small LightGBM per project on six file facts: lines of code, methods, largest cyclomatic complexity, changes and authors in the last 12 months, and past fixes. Files are ranked by Equation 1 (score adjusted for size). It was chosen on the development dates among 4 learners × 3 rankings (deviation V16).
- **LLM arm:** Qwen3-8B-AWQ (pinned revision, vLLM, greedy decoding) reads each file's recent commit messages and past fixes with their bug reports.
  - The commit prompt asks for the commit's type (fix, behavior change, cleanup, unclear).
  - The fix-item prompt asks three questions: high-risk kind, cause unclear, partial fix.
  - Answer probabilities from the logprobs become per-file "share" and "any" facts that are added to the base model.
- **Controls:** the same model with item counts only, with random columns, with keyword versions of the facts, and with rounded facts. In addition, 40 (development) or 100 (test) retrained shuffles of the LLM facts.
- **Budget curves:** Qwen's answers are used only for the 5, 10, 20 or 50% of files with the highest base score, or for random files. The 100% budget is the full LLM row.
- **Evaluation:**
  - Development is rolling over the middle dates: each date is scored by a model trained on all earlier dates of its project.
  - The metric is recall at 20% of lines.
  - Intervals use a commit-level bootstrap, with Wilcoxon and Cliff's delta over project-dates.
  - The test trains on all development dates and scores the newest 3 dates once.

Details: [IMPLEMENTED_METHODOLOGY.md](IMPLEMENTED_METHODOLOGY.md) (every change from the draft method, and why), [RUNNING.md](RUNNING.md) (every phase, step by step), [study_settings.py](study_settings.py) (the settings), and [deviations_from_draft.md](deviations_from_draft.md) (every decision taken after a result was known).

## Repository layout

| Path | What it holds |
|---|---|
| [01_data/](01_data/README.md) | SmartSHARK export, snapshot build (labels and the six facts), the data rules, and checks |
| [02_llm/](02_llm/README.md) | LLM inputs, prompts, the Qwen runner and its response cache, the history facts |
| [03_models/](03_models/README.md) | Data loading (keeps the test labels closed), the learners, saving and loading models |
| [04_eval/](04_eval/README.md) | Metrics, rankings, the evaluation harness, statistics, and the runners of Phases 2–7 |
| [release_2026-12-19/](release_2026-12-19/README.md) | The base models of the 12 projects and the Phase 3 tables (RQ1; no LLM) |
| [release_2026-12-20/](release_2026-12-20/README.md) | The Qwen3-8B run record, the evidence audit, and the development results of RQ2 and RQ3 |
| [release_2026-12-22/](release_2026-12-22/README.md) | The final test: tables for RQ1–RQ3 and the development rerun with the local answers (V26) |
| [hand_labels/](hand_labels/README.md) | The two reviewers' answers for 160 items and the agreement (kappa) with Qwen |
| [analysis_2026-12-23/](analysis_2026-12-23/README.md) | Scripts behind the numbers in the presentation (training rows, item cases, caps, examples, every metric) |
| `reproduce.py` | Runs every stage in order |
| `study_settings.py`, `seeds.py` | The study's settings and every random seed |
| `.python-version`, `requirements.lock`, `requirements.txt` | Python 3.13.1, the full package lock, and the direct dependencies |
| `test_repro.py` | Checks of the seeds, pins and checksum lists |

## Reproducing
All commands run from the repo root with the project interpreter: `.venv/bin/python` on Linux and macOS, `.venv/Scripts/python.exe` on Windows.

**What is pinned and recorded:**

| What | Where |
|---|---|
| Python 3.13.1 | `.python-version` |
| Every package (full `pip freeze --all`) | `requirements.lock` |
| Every random seed | `seeds.py` |
| Data source (DOI, dump MD5) and data checksums | `01_data/PROVENANCE.md`, `01_data/data_checksums.sha256` |
| Qwen revision, vLLM version, all generation settings | `02_llm/llm_config.json`, `02_llm/requirements-gpu.txt` |
| Prompt versions and hashes | `02_llm/prompts/versions.json` |

### 1. Environment
```
python3.13 -m venv .venv                                   # Windows: py -3.13 -m venv .venv
grep -v pywinpty requirements.lock > req.txt               # pywinpty is Windows-only
.venv/bin/python -m pip install -r req.txt                 # Windows: .venv/Scripts/python.exe -m pip install -r requirements.lock
```
`requirements.txt` lists only the direct dependencies, pinned to the same versions, for a quick install. The `env` stage checks the full lock.

### 2. Data
The data is not in git, because of its size. `reproduce.py` expects `data/export/` and `data/processed/`. There are two ways to get them:
- **The built data** (a dated zip, shared within the team): unzip it into `data/`. The `data` stage checks every file against `01_data/data_checksums.sha256`.
- **Rebuild from the public dump:** put `smartshark_2_2_small.agz` ([DOI 10.25625/MLODEH](https://doi.org/10.25625/MLODEH)) in `data/raw/`, set up MongoDB 4.4 ([01_data/README.md](01_data/README.md)), and add `--from-dump` to the command below.
  - This takes hours and about 65 GB.
  - Its MD5 is checked before the restore.
  - Rebuilt parquet bytes can differ from the recorded checksums ([01_data/PROVENANCE.md](01_data/PROVENANCE.md)).

### 3. Run the stages
```
.venv/bin/python reproduce.py --list                          # the stages and what they do
.venv/bin/python reproduce.py                                 # all stages in order; stops at the first failure
.venv/bin/python reproduce.py --from llm-inputs --to keyword-facts   # a range
.venv/bin/python reproduce.py --only tests                    # one stage
```

| Stage | Runs | Output (git-ignored) |
|---|---|---|
| `dump`, `build-data` | only with `--from-dump`: MD5 check, `mongo.sh restore`, EDA 0–4, `extract_repos.py`, `build_snapshots.py` and `export_tables.py --csv` for the 12 projects and the pilot | `data/export/`, `data/processed/` |
| `env` | Python version and installed packages against `requirements.lock` | |
| `data` | `01_data/checksums.py --check` | |
| `tokenizer` | download the pinned Qwen3 tokenizer and chat template, and check their SHA-256 | `data/tokenizer/` |
| `tests` | all unit tests | |
| `eda` | `01_data/eda/05_text_eda.py`, `07_check_snapshots.py` (data checks on the pilot projects) | `outputs/eda/` |
| `project-checks` | `01_data/checks/project_checks.py` (Phase 1) | `outputs/checks/` |
| `select-base` | `04_eval/select_base.py` (Phase 3, RQ1) | `outputs/study/phase3/` |
| `power` | `04_eval/power.py` (Phase 2) | `outputs/study/power/` |
| `keyword-counts` | `02_llm/keyword_counts.py` (pilot projects, oldest + middle dates) | `outputs/02_llm/` |
| `llm-inputs` | `02_llm/build_inputs.py` | `data/llm/inputs.parquet`, `input_map.parquet` |
| `keyword-facts` | `02_llm/keyword_facts.py` | `data/llm/keyword_facts.parquet` |
| `llm-run` | `02_llm/run_qwen.py`: reads saved responses and generates only missing ones (GPU) | `data/llm/responses/`, `answers.parquet` |
| `history-facts` | `02_llm/history_facts.py` | `data/llm/history_facts.parquet` |
| `arm-history` | `04_eval/arm_controls.py` (Phase 5, RQ2) | `outputs/study/phase5_history/` |
| `budget` | `04_eval/budget.py` (Phase 6, RQ3) | `outputs/study/budget_history/` |
| `final-test` | `04_eval/evaluate_final.py` (Phase 7; needs the test labels from `build_snapshots.py --open-test`) | `outputs/study/test/` |

`llm-run` exits with code 2 until every LLM response is saved. The order of the phases, the machines and what each output compares are in [RUNNING.md](RUNNING.md).

### 4. The Qwen step (GPU machine, Linux)
```
python3.13 -m venv .venv-gpu && .venv-gpu/bin/pip install -r 02_llm/requirements-gpu.txt
.venv-gpu/bin/python reproduce.py --only tokenizer
# copy data/llm/inputs.parquet from the CPU machine
.venv-gpu/bin/python 02_llm/run_qwen.py --limit 20   # smoke test; checks in 02_llm/LLM_RUN.md
.venv-gpu/bin/python 02_llm/run_qwen.py
```
Then copy `data/llm/responses/` back and run `reproduce.py --from llm-run`.
- Responses are stored under the hash of their exact request, so any re-run reads them instead of calling the model.
- The study's responses (14,491 inputs, Qwen3-8B-AWQ, 2026-12-20) are kept in a private backup, because the inputs contain developer e-mail addresses from the bug trackers.
- Without a GPU, `02_llm/run_openrouter.py` can try the pipeline on a hosted Qwen3.5-9B. It is another model, so its answers are not the study's.

### Random seeds (`seeds.py`)

| Seed | Value | Used by |
|---|---|---|
| LightGBM | 42 | `03_models/learners.py` |
| Random baseline | 42 | `04_eval/harness.py`: the random ranking and random tie-breaks |
| Bootstrap | 42 | `04_eval/stats.py`: commit-level bootstrap |
| Power | 42 | `04_eval/power.py`: simulations |
| Controls | 42 | `04_eval/arm_controls.py`, `evaluate_final.py`: random columns and shuffles |
| Budget | 42 | `04_eval/budget.py`: random picking of the files Qwen reads (20 draws) |
| EDA random / lineage sample | 42 / 7 | `01_data/eda/03_snapshot_eda.py`, `04_lineage_check.py` |
| Keyword examples | 42 | `02_llm/keyword_counts.py` |
| vLLM | 0 | `02_llm/run_qwen.py` (decoding is greedy) |

## Committed results
`.gitignore` keeps data out of git (`data/`, `outputs/`, `*.csv`, `*.parquet`). The dated release folders are the exception: they are force-added on purpose. They hold models, aggregate tables and run records, but no LLM input text, no LLM answers and no per-file test labels.
- `release_2026-12-19/` lists a SHA-256 for every file in `SHA256SUMS`: `sha256sum -c SHA256SUMS` from inside the folder.
- `release_2026-12-20/` holds the development tables of RQ2 and RQ3 and the boundary strategy (deviation V20), with its own tests.
- `release_2026-12-22/` holds the final test's tables and run log, with a `SHA256SUMS`.

## Limitations
- **The hand check came after the full run (V17), and only partly passes.** Commit type: the reviewers agree at kappa 0.61 (0.51 to 0.71), and Qwen agrees with each at 0.70 and 0.72. The fix questions have only 20 items, so their kappas say little, and `partial_fix` fails the rule (0.23). The prompts could not be revised after it ([hand_labels/README.md](hand_labels/README.md)). An automatic audit found that 0.6–24.6% of the quotes, depending on the question, cannot be found in the input ([release_2026-12-20/README.md](release_2026-12-20/README.md)).
- **The test's answers come from a different engine (V26).** The machine that ran the test did not have the 20 December vLLM answers, so Qwen3-8B was rerun there through llama.cpp with a 4-bit GGUF: same inputs, prompts and greedy decoding, but the answers can differ. On the development dates the result is the same (`llm` 0.286 against 0.285 with the vLLM answers).
- **Requested compact JSON was not produced** in 14,478 of 14,487 responses. Every response parsed (V18).
- **Low power:** a project-date has 4 to 15 positives. On 36 test dates, the smallest gain the test detects with power 0.8 is about 0.15 recall (M5).
- **Not every identifier was masked:** git hashes, SVN revision numbers, URLs, `#` references and e-mail addresses reached the LLM in about 10% of the inputs checked (M11). Qwen3 may also have seen these public projects in training.
- **RQ1's development intervals are file-level,** because that snapshot release had no fix-commit columns (M3).
- **Decisions after results:**
  - The settings were not frozen in a committed file before the test (V23).
  - The research questions were restated after the test had been run (V24).
  - Every such decision is dated in [deviations_from_draft.md](deviations_from_draft.md).

## History
- The project first ran the draft method on two pilot projects (manifoldcf and cayenne). That method had re-scoring models, ridge selectors and swap rules, and its pilot test was opened early (deviation D6).
- Methodology v2 replaced it. The draft method's code, its releases, the pilot test labels and the analyses that led to methodology v2 are on the branch [`old-method`](https://github.com/LanayaC/cs588-defect-prediction/tree/old-method), which is kept for reference and not merged.
