# CS588 - Budget-Aware File-Level Defect Prediction

CS588 course project, Bilkent University (Fall 2026).

We predict which production Java files will receive a validated bug fix in the
next 6 months, and test whether facts that an LLM reads from project text (no code)
improve recall at 20% of lines of code.

**Methodology v2 (December 2026).** After the pilot (manifoldcf, cayenne), the method was revised:
- the test is now the 12 hand-labelled projects, on `label_clean`;
- the base model is smaller, with a score-per-line ranking;
- evaluation is rolling, with commit-level intervals and simple baselines;
- one model on all files replaces the swap rules;
- the LLM arm reads each file's history (recent commits and past fixes) once; what is taken from its answers
  changed (commit types; "any" and "share" instead of sums; evidence-first prompts);
- every LLM gain must beat a set of controls;
- budget curves replace the selector: the LLM's answers are used for 5, 10, 20, 50 or 100% of the files,
  picked by the base score or at random (nothing learned picks them);
- the open-report arm (M8) is written but will not be run in this study (2026-12-19).

The LLM step runs on a GPU with the pinned Qwen3-8B, or without one through a hosted backend
(`02_llm/run_openrouter.py`; another model, reported as a deviation).

| Read | For |
|---|---|
| [IMPLEMENTED_METHODOLOGY.md](IMPLEMENTED_METHODOLOGY.md) | what changed, why, and where in the code |
| [PLAN.md](PLAN.md) | how to run every phase, what is compared and what is reported |
| [PROTOCOL.md](PROTOCOL.md) | the decisions frozen before the test (the test code refuses to run until then) |
| [analysis_2026-12-16/IMPLEMENTATION_PLAN.md](analysis_2026-12-16/IMPLEMENTATION_PLAN.md) | the weak points and the evidence behind every change |

## Status
- Data: 21 projects built with hand-labelled bug-fix lines (`hand-labelled-data`); 12 are used for the method.
- Pilot (draft method): base model, LLM history facts, selectors and the pilot final test were run; the pilot
  test was opened on 2026-12-15 (`deviations_from_draft.md` D6).
- Methodology v2: code and tests done, checked end to end on the pilot. On 2026-12-19: the history arm on
  the pilot and on commons-math + wss4j (both FAIL), base models on the 12 projects, and, with hosted LLM
  answers, the history arm and budget curves on all 12 projects (FAIL: `llm` 0.289 against `base` 0.287, base
  small LightGBM + Equation 1). The group chose that base model (PROTOCOL.md; deviation V16) and Qwen3-8B as the
  study's LLM, so the hosted-answer results are provisional. Every table is in `release_2026-12-19/`; the hand-off
  for the LLM round is `base_models_per_project/`. What is left: PLAN.md, "Still to do". The newest 3 dates are
  still closed.

## Folders
| Folder | What it is for |
|---|---|
| `01_data/` | Export SmartSHARK data, build snapshots, labels and basic facts; `checks/` for the data checks |
| `02_llm/` | Prompts and scripts of the LLM arm (history text, M9) and of the open-report arm (M8, not run in this study) |
| `03_models/` | Data loading (`dev_data.py`), learners (`learners.py`); the draft's base, selector and re-scoring models |
| `04_eval/` | Metrics, rankings, harness, statistics, Phase 3/5/6/7 runners; the draft's evaluation scripts |
| `hand_labels/` | The manual checks of LLM answers |
| `release_2026-12-15/`, `release_2026-12-19/` | Dated releases of models and result tables, committed on purpose (each README explains) |
| `base_models_per_project/` | **Start here for the LLM round:** the base models trained on each of the 12 projects separately, their results without any LLM, and the steps to run the LLM round on top |
| `protocol.py`, `PROTOCOL.md` | The study protocol and the guard that keeps the test closed |

## How to reproduce
All commands run from the repo root. Windows paths are shown; elsewhere use
`.venv/bin/python` instead of `.venv/Scripts/python.exe`.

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
py -3.13 -m venv .venv                     # Python 3.13.1; Linux: python3.13 -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.lock
```
On Linux or macOS, leave out `pywinpty` (Windows only):
`grep -v pywinpty requirements.lock > req.txt && .venv/bin/python -m pip install -r req.txt`.

### 2. Data
Unzip the dated data zip from the team Drive into `data/`, giving `data/export/` and
`data/processed/`. The `data` stage checks every file against its recorded SHA-256.

To rebuild from the SmartSHARK dump instead:
1. Put `smartshark_2_2_small.agz` in `data/raw/`.
2. Set up MongoDB 4.4 (`01_data/README.md`).
3. Add `--from-dump` to the command in step 3. Its MD5 is checked before the restore.

### 3. Run every stage
```
.venv/Scripts/python.exe reproduce.py --list    # the stages and what they do
.venv/Scripts/python.exe reproduce.py           # all stages in order; stops at the first failure
.venv/Scripts/python.exe reproduce.py --from base-model --to keyword-facts   # a range
```
| Stage | Runs | Output (git-ignored) |
|---|---|---|
| `dump`, `build-data` | only with `--from-dump`: MD5 check, `mongo.sh restore`, EDA 0-4, `extract_repos.py`, `build_snapshots.py`, `export_tables.py --csv` | `data/export/`, `data/processed/` |
| `env` | Python version and installed packages vs `requirements.lock` | |
| `data` | `01_data/checksums.py --check` | |
| `tokenizer` | download the pinned Qwen3 tokenizer and chat template, check their SHA-256 | `data/tokenizer/` |
| `tests` | all unit tests | |
| `eda` | `05_text_eda.py`, `06_manual_inputs.py` (the C2 sample must come out identical to `hand_labels/c2_sample_ids.csv`), `07_check_snapshots.py` | `outputs/eda/` |
| `base-model` | `03_models/base_model.py` | `saved_models/`, `outputs/03_models/` |
| `eval-base` | `04_eval/evaluate_base.py` (middle dates only) | `outputs/04_eval/` |
| `keyword-counts` | `02_llm/keyword_counts.py` (oldest + middle dates) | `outputs/02_llm/` |
| `llm-inputs` | `02_llm/build_inputs.py` | `data/llm/inputs.parquet`, `input_map.parquet` |
| `keyword-facts` | `02_llm/keyword_facts.py` | `data/llm/keyword_facts.parquet` |
| `llm-run` | `02_llm/run_qwen.py`: reads saved responses; generates only missing ones (GPU) | `data/llm/responses/`, `answers.parquet` |
| `project-checks` | `01_data/checks/project_checks.py` (Phase 1) | `outputs/checks/` |
| `select-base` | `04_eval/select_base.py` (Phase 3) | `outputs/study/phase3/` |
| `power` | `04_eval/power.py` (Phase 2) | `outputs/study/power/` |
| `history-facts` | `02_llm/history_facts.py` | `data/llm/history_facts.parquet` |
| `arm-history` | `04_eval/arm_controls.py --arm history` (Phase 5) | `outputs/study/phase5_history/` |
| `budget` | `04_eval/budget.py` (Phase 6: top-scored against random picking at 5-100% of files) | `outputs/study/budget_history/` |
| `final-test` | `04_eval/evaluate_final.py` (Phase 7; refuses unless PROTOCOL.md is frozen) | `outputs/study/test/` |
| `open-reports`, `report-coverage`, `report-inputs`, `report-run`, `arm-reports` | the open-report arm; only with `--with-reports` (not run in this study) | `data/llm/report_*.parquet`, `outputs/study/phase5_reports/` |

`llm-run` exits with code 2 until every LLM response is saved (without a GPU: `02_llm/run_openrouter.py`). The full order, with the
machines, inputs and go/no-go checks, is in [PLAN.md](PLAN.md).

### 4. LLM step (GPU machine, Linux)
```
python3.13 -m venv .venv-gpu && .venv-gpu/bin/pip install -r 02_llm/requirements-gpu.txt
.venv-gpu/bin/python reproduce.py --only tokenizer
# copy data/llm/inputs.parquet from the laptop
.venv-gpu/bin/python 02_llm/run_qwen.py --limit 20   # smoke test; checks in 02_llm/LLM_RUN.md
.venv-gpu/bin/python 02_llm/run_qwen.py
```
Then:
- Zip `data/llm/responses/` and `data/llm/runs/` with a date onto the team Drive.
- Unzip them on the laptop and run `reproduce.py --from llm-run`.

Responses are stored under the hash of their exact input, so any re-run reads them instead
of calling the model.

### Random seeds (`seeds.py`)
| Seed | Value | Used by |
|---|---|---|
| LightGBM | 42 | `03_models/base_model.py`, `03_models/learners.py` |
| Random baseline | 42 | `04_eval/evaluate_base.py` (20 repeats), `04_eval/harness.py` (random ranking and tie-breaks) |
| Bootstrap | 42 | `04_eval/stats.py` commit-level bootstrap |
| Power | 42 | `04_eval/power.py` simulations |
| Controls | 42 | `04_eval/arm_controls.py`, `evaluate_final.py`: random columns and shuffles |
| Budget | 42 | `04_eval/budget.py`: random picking of the files the LLM reads (20 draws) |
| C2 sample | 42 | `01_data/eda/06_manual_inputs.py` |
| EDA random / lineage sample | 42 / 7 | `01_data/eda/03_snapshot_eda.py`, `04_lineage_check.py` |
| Keyword examples | 42 | `02_llm/keyword_counts.py` |
| vLLM | 0 | `02_llm/run_qwen.py` (decoding is greedy) |

## Where things run
- **Data + models:** the lab's Linux server (CPU only)
- **LLM:** a separate machine with an NVIDIA GPU (not decided yet)
- **Teammates without server access:** code from GitHub, data CSVs from a
  dated zip on the team Google Drive

## Team rules
- Work on your own branch; merge into `main` when your part runs.
- Never commit data (CSVs, databases, model files, LLM outputs).
- The Data owner posts the CSV column names early, so others can start
  on a small fake table.
