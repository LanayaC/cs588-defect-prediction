# Release 2026-12-15: models, labelled data and results

The trained models, the labelled tables and the middle-date results of the run on 2026-12-15, so the
team can use them without re-running anything, and can check a re-run against them.

- **Code:** branch `selector-rank-target`. These files come from commit `5e6a0ad` plus the change
  that saves the selectors as JSON (same commit as this folder).
- **LLM run:** `20261215T105353Z`. Qwen3-8B-AWQ, settings in `02_llm/llm_config.json`, on an
  RTX 5070 Ti under WSL2 Ubuntu 24.04.
- **Dates:** only the oldest and middle dates were used. The newest 3 dates (the final test) were not read,
  and their `label` is empty in every table here.
- **Deviations:** every change from the Method v2 draft is listed in `deviations_from_draft.md` (repo root).
- **Exception to the repo rule:** the repo README says data and model files are not committed. This folder
  was added on purpose and is force-added past `.gitignore`. Everything outside this folder still follows
  the rule.

## What is here

| Folder | Files | What it is | Made by |
|---|---|---|---|
| `models/` | `base_<project>.txt` | Base LightGBM, 6 facts, trained on the oldest dates | `03_models/base_model.py` |
| `models/` | `rescore_<kind>_<project>.txt` | Re-scoring LightGBM, 6 facts + 3 LLM probability sums, one per project and kind of history (`fix` = past bug fixes, `commit` = recent commits), trained on the oldest dates on files with that history | `03_models/rescore_model.py` |
| `models/selectors/` | `selector_<rule>_<kind>_<project>.json` | Ridge selectors fit on all middle dates, one per swap rule (`raw`, `quantile`, `ratio`), kind and project. **Work in progress:** the target is too sparse (deviations O1, O2) | `03_models/selector.py` |
| `labelled_data/` | `snapshots_<project>.parquet` | One row per (date, production Java file): the 6 facts, the Table 3 case, the LLM item lists and the bug-fix `label` | team data zip (`01_data/build_snapshots.py`) |
| `labelled_data/llm/` | `inputs.parquet` | The 4,341 texts the LLM read (masked, capped at 6,000 tokens) | `reproduce.py --only llm-inputs` |
| `labelled_data/llm/` | `input_map.parquet` | Which file, date and commit each input belongs to | same |
| `labelled_data/llm/` | `answers.parquet` | The LLM's answers per input: type, yes/no facts, their probabilities, evidence quotes | `reproduce.py --only llm-run` |
| `labelled_data/llm/` | `llm_facts.parquet` | LLM facts per (project, date, file): yes-counts `*_n`, probability sums `*_p`, keyword versions `kw_*`, item counts | `02_llm/llm_facts.py` |
| `results/scores/` | `base_scores_<project>.parquet` | Base score of every middle-date file | `base_model.py` |
| `results/scores/` | `rescore_scores_<project>.parquet` | Fixed run: base, re-scores (`rescore_<kind>` = sums, `_n` = counts, `_ctrl` = no-LLM control) | `rescore_model.py` |
| `results/scores/` | `rolling_scores_<project>.parquet` | Same, but each middle date scored by models trained on all earlier dates (selector training data) | `rescore_model.py` |
| `results/scores/` | `selector_targets_<rule>_<project>.parquet` | Selector inputs, swapped scores `new_<kind>` and targets `target_<kind>` | `selector.py` |
| `results/eval/` | `base_middle_*.csv`, `selector_middle_*.csv` | Recall at 20% LOC and AP per middle date and averaged | `04_eval/evaluate_base.py`, `selector.py` |
| `.` | `SHA256SUMS` | SHA-256 of every file, under the path where a re-run writes it | |

The raw LLM responses (50 MB) are not here. They are on the team Drive in
`CS588/llm-responses-2026-12-15/` (9 zip parts and a README).

## How to use them

Join keys for every per-file table: `project, date, group_name, path, file_id`.

**Base model.** It scores any file from its 6 facts, in this order.
```python
import lightgbm as lgb, pandas as pd
FACTS = ["loc", "methods", "max_ccn", "changes_12m", "authors_12m", "past_fixes"]
snap = pd.read_parquet("release_2026-12-15/labelled_data/snapshots_cayenne.parquet")
mid = snap[snap.group_name == "middle"]
base = lgb.Booster(model_file="release_2026-12-15/models/base_cayenne.txt")
mid = mid.assign(base=base.predict(mid[FACTS]))      # probability of a bug fix in the next window
```

**Re-scoring model.** Use it only on files that have that kind of history (`n_fix_items > 0` or
`n_commit_items > 0`). Feature order:
- `fix`: the 6 facts + `llm_high_risk_kind_p`, `llm_cause_unclear_p`, `llm_partial_fix_p`
- `commit`: the 6 facts + `llm_unlinked_fix_p`, `llm_workaround_p`, `revert_n`
```python
facts = pd.read_parquet("release_2026-12-15/labelled_data/llm/llm_facts.parquet")
key = ["project", "date", "group_name", "path", "file_id"]
m = mid.merge(facts, on=key, how="left")
fix = m[m.n_fix_items > 0]
rescore = lgb.Booster(model_file="release_2026-12-15/models/rescore_fix_cayenne.txt")
cols = FACTS + ["llm_high_risk_kind_p", "llm_cause_unclear_p", "llm_partial_fix_p"]
fix = fix.assign(rescore_fix=rescore.predict(fix[cols]))
```

**Selector.** Plain JSON, no pickle. Build the inputs as in `03_models/selector.py`:
- `log_*` = `log1p` of the fact;
- `base` = the base score;
- `dist_line` = the share of the date's lines read before the file in the Eq. 1 base order, minus 0.20;
- `abs_dist_line` = its absolute value.

Then:
```python
import json, numpy as np
s = json.load(open("release_2026-12-15/models/selectors/selector_quantile_fix_cayenne.json"))
X = df[s["inputs"]].to_numpy()                       # df = rows of results/scores/selector_targets_quantile_cayenne.parquet
pred = s["intercept"] + ((X - np.array(s["mean"])) / np.array(s["scale"])) @ np.array(s["coef"])
```
`pred` is the predicted change in recall at 20% LOC if the file is re-scored. It matches the fitted
scikit-learn model to within 1e-11.

**Ranking and metric.** Eq. 1 is score / (1 + size percentile of LOC). Recall at 20% LOC reads that order
from the top and stops before the first file that would go past 20% of the date's lines. Both are in
`04_eval/metrics.py`.

## How to replicate

The run is deterministic: the whole chain was run twice on 2026-12-15 and all files were byte-identical.
On another OS or with other library versions the parquet bytes can differ while the numbers match
(`01_data/PROVENANCE.md`). If a checksum differs, compare the tables' contents.

1. **Code:** `git clone https://github.com/LanayaC/cs588-defect-prediction && git switch selector-rank-target`
2. **Environment:** Python 3.13.1 and `requirements.lock`, as in the root README, step 1. Examples below use
   `.venv/bin/python` (Linux); on Windows use `.venv/Scripts/python.exe`.
3. **Data:** unzip the team data zip from the Drive (`cs588-data.zip`) into `data/`, then check it:
   `.venv/bin/python reproduce.py --only data` (14 of 14 files must match).
4. **LLM answers, no GPU needed:**
   1. Unzip the 9 parts from Drive `CS588/llm-responses-2026-12-15/` into `data/llm/`, which gives
      `data/llm/responses/` and `data/llm/runs/`.
   2. Run:
      ```
      .venv/bin/python reproduce.py --only tokenizer
      .venv/bin/python reproduce.py --only llm-inputs
      .venv/bin/python reproduce.py --only llm-run     # every answer comes from the cache; exits 2 if any is missing
      ```
   To call the LLM again instead, follow `02_llm/LLM_RUN.md` (Linux, GPU, `.venv-gpu`).
5. **Models and results:**
   ```
   .venv/bin/python reproduce.py --from base-model --to eval-base
   .venv/bin/python 02_llm/llm_facts.py
   cd 03_models
   ../.venv/bin/python rescore_model.py
   ../.venv/bin/python selector.py
   cd ..
   ```
   This takes under a minute on a laptop CPU. The scripts print the tables reported in `deviations_from_draft.md`.
6. **Check:** from the repo root, `sha256sum -c release_2026-12-15/SHA256SUMS`. Every line should say `OK`.
   The release copies in this folder have the same hashes.

## Known limits

- The selectors are a first version. Their target is non-zero for only 3 to 24 files per project and kind,
  so they learn little; see `deviations_from_draft.md` (O1, O2) before using them.
- Every model is per project. Nothing is pooled across manifoldcf and cayenne.
- The hand check of the LLM answers (SQ2) has not been done yet.
