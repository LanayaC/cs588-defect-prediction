# CS588 - Budget-Aware File-Level Defect Prediction

CS588 course project, Bilkent University (Fall 2026).

We predict which production Java files will receive a validated bug fix in the
next 6 months. A LightGBM model scores every file; then, under a fixed budget,
an LLM reads the history of only 10% of files and turns it into extra features.
We test whether this improves recall at 20% of lines of code.

## Status
- Data prepared and checked.
- Base model evaluated on the middle dates.
- LLM step prepared (fix_item prompt v2, commit_message v1; 4,341 inputs); Qwen not run yet.
- The newest 3 dates (final test) are still closed.

## Folders
| Folder | What it is for |
|---|---|
| `01_data/` | Export SmartSHARK data, build snapshots, labels and basic facts |
| `02_llm/` | Prompts and scripts for the LLM history features |
| `03_models/` | Base model, 2 selectors, 2 re-scoring models |
| `04_eval/` | Methods A/B/C, baselines, placebo, recall at 20% LOC |
| `hand_labels/` | The 20-file manual check of LLM answers |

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

`llm-run` exits with code 2 until every LLM response is saved.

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
| LightGBM | 42 | `03_models/base_model.py` |
| Random baseline | 42 | `04_eval/evaluate_base.py` (20 repeats) |
| Bootstrap | 42 | `04_eval` paired bootstrap (not written yet) |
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
