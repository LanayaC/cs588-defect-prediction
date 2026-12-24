# Release 2026-12-19: base models and the Phase 3 tables (no LLM)

The base models of the 12 method projects and the development-date results of every base model and simple
ranking, so they can be used and checked without re-running anything. Nothing here uses the LLM. All runs use
**development dates only** (oldest and middle); the newest 3 dates of every project (the final test) were never
read. The LLM results are in [`release_2026-12-20/`](../release_2026-12-20/README.md).

- **Code:** branch `methodology-v2`. The base models and `base_models/results/` come from commit `65c7bb6`;
  `base_models/phase3/` comes from commit `4d26308`, which adds the training option and records the group's base
  model. A Phase 3 rerun between the two gave identical tables.
- **Snapshots:** the hand-labelled release of 2026-12-17 (`release_hand_labelled`, 21 projects; SHA-256 checked
  against its `SHA256SUMS.txt`), the 12 method projects.
- **Base model:** small LightGBM + Equation 1, chosen by the group on 2026-12-19 instead of the Phase 3 rule's
  logistic regression + per line (`deviations_from_draft.md`, V16; section 1).
- **Committed on purpose:** the repository keeps data and model files out of git (`.gitignore`); this folder is
  force-added past it. It holds models and result tables only, no source text.

## What is here

| Folder | What it is | Made by |
|---|---|---|
| `base_models/models/<project>/` | For each of the 12 method projects: `draft.txt` (the report's LightGBM), `small.txt`, `small_pct.txt` (LightGBM text models), `logreg.json` (logistic regression), `manifest.json`. Each is trained once on all of the project's dev dates | `04_eval/base_models.py` |
| `base_models/README.md` | How to load the models and rank files with them, with and without the repository | same |
| `base_models/results/` | The four learners x three rankings and the seven simple rankings, rolling over each project's middle dates: `per_date.csv`, `by_project.csv`, pooled `pooled_method.csv` (against the report's setup), `pooled_method_vs_best.csv`, the Phase 3 rule's `choice_method.json` | same |
| `base_models/phase3/` | **Phase 3 on both labels (RQ1):** the same table written by `select_base.py`, with the chosen pair (`small/eq1`) against every simple ranking. See section 2 | `04_eval/select_base.py` |
| `base_models/single_model/` | One model trained on all 12 projects against one model per project: `per_date.csv`, `by_project.csv`, `summary.csv` | `04_eval/pooled_training.py` |
| `analysis/` | `winner_stability.py` and its output: how noisy the per-project winners are | this release |
| `SHA256SUMS` | SHA-256 of every file in this folder | |

## 1. Base models on the 12 method projects

Rolling over each project's middle dates: each date is scored by models trained on all earlier dates of the same
project. Recall at 20% of lines; 88 project-dates with a positive. Intervals are file-level (the 2026-12-17
release has no fix-commit columns).

**Training data per project** (all dev dates; what the shared models were trained on):

| Project | Dates | Rows | Positives | Middle dates evaluated |
|---|---|---|---|---|
| ant-ivy | 18 | 7,424 | 319 | 6 |
| commons-math | 22 | 11,223 | 270 | 9 |
| wss4j | 21 | 5,309 | 232 | 9 |
| commons-configuration | 22 | 3,081 | 125 | 8 |
| commons-vfs | 24 | 5,414 | 124 | 8 |
| opennlp | 11 | 6,122 | 123 | 5 |
| commons-compress | 22 | 1,906 | 113 | 9 |
| parquet-mr | 4 | 1,586 | 109 | 2 |
| giraph | 8 | 6,243 | 106 | 3 |
| commons-jcs | 25 | 6,677 | 101 | 9 |
| commons-net | 25 | 3,650 | 80 | 9 |
| santuario-java | 27 | 7,850 | 78 | 11 |

**Pooled over the 12 projects** (`base_models/results/pooled_method.csv`; files read per date in brackets):

| Learner | Equation 1 | Per line | Classify before sort |
|---|---|---|---|
| `draft`, the report's LightGBM | 0.255 (29), the report's setup | 0.281 (67) | 0.243 (59) |
| `small` LightGBM | **0.287** (19), best pair | 0.215 (170) | 0.214 (45) |
| `small_pct` LightGBM on percentiles | 0.245 (21) | 0.221 (172) | 0.203 (47) |
| `logreg` logistic regression | 0.236 (12) | 0.231 (126) | 0.211 (45) |

| Simple ranking | Recall | Files per date |
|---|---|---|
| past fixes | **0.314** | 23 |
| past fixes per line | 0.298 | 60 |
| changes in 12 months | 0.247 | 24 |
| changes in 12 months per line | 0.244 | 139 |
| random | 0.197 | 77 |
| smallest first | 0.191 | 253 |
| largest first | 0.177 | 9 |

- **No learner and ranking is clearly better than the report's setup:** every interval against draft + Equation 1
  includes 0 (best pair small + Equation 1: +0.032, −0.027 to +0.090).
- **Past fixes is ahead of every learned pair** (+0.056 against the report's setup, −0.006 to +0.118, Wilcoxon
  p 0.02). It reads 23 files per date.
- **The Phase 3 rule picks logistic regression + per line** (`choice_method.json`): 10 of the 12 pairs are "as
  good as the best", so the simplicity order decides. That pair is 0.056 below the best (−0.126 to +0.014),
  reads 126 files per date, and beats none of the 7 simple rankings with an interval above 0, not even random.
- **The group chose the best pair, small LightGBM + Equation 1, instead** (2026-12-19; `deviations_from_draft.md`
  V16; `base_learner: small`, `ranking: eq1` in `study_settings.py`):
  - logistic regression + per line is "as good" only because its results vary more from date to date
    (logistic regression + Equation 1, at 0.236, is not);
  - small + Equation 1 reads about 19 files per date, not 126, and its average precision is 0.184, not 0.043;
  - it clearly beats random (+0.090), smallest first (+0.096) and largest first (+0.110), but not the change
    and past-fix rankings; past fixes is 0.025 ahead of it (−0.028 to +0.079), so the `llm` row must also beat
    past fixes (section 2);
  - its lead over the rule's pick is not clear, and it is behind it on ant-ivy, commons-math and commons-net.
- **LightGBM against logistic regression, same ranking:** the report's LightGBM is ahead with all three rankings,
  and with per line on 8 of the 12 projects. None of these differences is clear.
- **The weighting matters:** with every project weighted equally (instead of every project-date), the best learned
  pair is the report's LightGBM + per line (0.308); small + Equation 1 falls to 0.280; past fixes 0.321.

**Per project** (`base_models/results/by_project.csv`; bold = best learner in the row):

Equation 1:

| Project | `draft` | `small` | `small_pct` | `logreg` |
|---|---|---|---|---|
| ant-ivy | **0.240** | 0.239 | 0.167 | 0.191 |
| commons-math | **0.366** | 0.276 | 0.260 | 0.187 |
| wss4j | 0.254 | **0.271** | 0.178 | 0.224 |
| commons-configuration | 0.233 | **0.448** | 0.288 | 0.399 |
| commons-vfs | 0.111 | **0.301** | 0.235 | 0.175 |
| opennlp | **0.295** | 0.259 | 0.168 | 0.112 |
| commons-compress | 0.206 | 0.289 | **0.339** | 0.205 |
| parquet-mr | 0.376 | 0.338 | **0.509** | 0.265 |
| giraph | **0.521** | 0.088 | 0.063 | 0.100 |
| commons-jcs | 0.336 | 0.366 | 0.385 | **0.391** |
| commons-net | 0.300 | 0.319 | 0.220 | **0.331** |
| santuario-java | 0.120 | **0.171** | **0.171** | 0.148 |

Per line:

| Project | `draft` | `small` | `small_pct` | `logreg` |
|---|---|---|---|---|
| ant-ivy | **0.506** | 0.401 | 0.364 | 0.389 |
| commons-math | **0.414** | 0.409 | 0.360 | 0.389 |
| wss4j | 0.217 | **0.300** | 0.201 | 0.226 |
| commons-configuration | **0.326** | 0.149 | 0.260 | 0.323 |
| commons-vfs | 0.117 | 0.099 | **0.167** | 0.083 |
| opennlp | 0.333 | **0.399** | 0.288 | 0.131 |
| commons-compress | 0.197 | 0.148 | 0.232 | **0.291** |
| parquet-mr | **0.393** | 0.188 | 0.188 | 0.265 |
| giraph | **0.459** | 0.137 | 0.125 | 0.088 |
| commons-jcs | **0.317** | 0.122 | 0.224 | 0.064 |
| commons-net | 0.300 | 0.173 | 0.130 | **0.352** |
| santuario-java | 0.117 | **0.128** | 0.121 | 0.127 |

Classify before sort:

| Project | `draft` | `small` | `small_pct` | `logreg` |
|---|---|---|---|---|
| ant-ivy | 0.288 | **0.345** | 0.277 | 0.270 |
| commons-math | **0.491** | 0.389 | 0.381 | 0.378 |
| wss4j | **0.246** | 0.170 | 0.160 | 0.217 |
| commons-configuration | 0.135 | 0.163 | **0.240** | 0.163 |
| commons-vfs | 0.110 | 0.118 | **0.123** | 0.093 |
| opennlp | **0.245** | 0.230 | 0.199 | 0.226 |
| commons-compress | **0.229** | 0.206 | 0.205 | 0.225 |
| parquet-mr | **0.432** | 0.321 | 0.265 | 0.171 |
| giraph | **0.533** | 0.137 | 0.174 | 0.262 |
| commons-jcs | 0.107 | **0.145** | 0.084 | 0.111 |
| commons-net | 0.298 | **0.301** | 0.180 | 0.272 |
| santuario-java | 0.148 | 0.128 | **0.202** | 0.166 |

Simple rankings:

| Project | Past fixes | Past fixes / line | Changes | Changes / line | Random | Smallest first | Largest first |
|---|---|---|---|---|---|---|---|
| ant-ivy | 0.324 | **0.582** | 0.177 | 0.089 | 0.201 | 0.161 | 0.167 |
| commons-math | 0.338 | **0.424** | 0.254 | 0.296 | 0.198 | 0.214 | 0.009 |
| wss4j | 0.195 | 0.178 | 0.247 | 0.242 | 0.186 | **0.257** | 0.125 |
| commons-configuration | **0.515** | 0.503 | 0.172 | 0.028 | 0.211 | 0.198 | 0.323 |
| commons-vfs | **0.306** | 0.176 | 0.198 | 0.265 | 0.200 | 0.141 | 0.176 |
| opennlp | 0.155 | 0.247 | 0.306 | **0.403** | 0.180 | 0.290 | 0.085 |
| commons-compress | 0.282 | 0.329 | 0.217 | **0.336** | 0.201 | 0.300 | 0.066 |
| parquet-mr | 0.309 | 0.226 | **0.413** | 0.303 | 0.194 | 0.132 | 0.226 |
| giraph | 0.495 | **0.544** | 0.114 | 0.236 | 0.221 | 0.228 | 0.100 |
| commons-jcs | 0.283 | 0.045 | 0.344 | 0.251 | 0.193 | 0.066 | **0.431** |
| commons-net | **0.435** | 0.396 | 0.389 | 0.276 | 0.182 | 0.028 | 0.286 |
| santuario-java | 0.219 | 0.149 | 0.174 | 0.243 | 0.202 | **0.266** | 0.108 |

On 8 of the 12 projects the best simple ranking beats the best learned pair. Picking the best of 7 after the fact
flatters the simple rankings; the fair comparison is one ranking for all projects (past fixes, above).

**Why the best model changes from project to project** (`analysis/winner_stability.txt`): mostly noise.
- A project-date has only 4 to 15 positives (commons-configuration 3.9, commons-net 4.3, commons-vfs 4.6 …
  wss4j 13.1, commons-math 14.8). With 4 positives, recall on a date can only be 0, 25, 50, 75 or 100%. The mean
  over a project's dates still has a standard error of about 0.05 to 0.10, the size of most gaps between models.
- Split-half check, 200 random halves of each project's dates: the best of the 12 pairs on one half is also the
  best on the other half only 17% of the time (chance: 8%). On average it ranks 5th of 12 on the other half; the
  rank correlation between halves is 0.13. Popt, which uses the whole ranking, is no more stable (16%). The
  exception is commons-math, the project with the most positives (54%).
- Real differences exist too: the small LightGBM fails on giraph (8 training dates), and in some projects bugs
  sit in large files (largest first wins on commons-jcs), in others in small ones (smallest first wins on wss4j
  and santuario-java). Changing only the ranking moves recall by 0.13 on average, about as much as changing only
  the learner (0.15).
- The small LightGBM could not use early stopping when the last training date had no positive in either part;
  it then uses its fixed 100 trees (`trees` in each manifest).

## 2. RQ1: can LightGBM beat simple rules?

`base_models/phase3/vs_choice_<label>.csv`: the chosen pair, small LightGBM + Equation 1, against each simple
ranking. Rolling over the middle dates, 88 project-dates; differences are row minus the model, file-level 95%
intervals (`grouped_by_commits` False).

| Simple ranking | `label_clean` | Minus the model (95% interval) | `label` | Minus the model (95% interval) |
|---|---:|---|---:|---|
| **small LightGBM + Equation 1** | **0.287** | | **0.281** | |
| random | 0.197 | −0.090 (−0.153, −0.030) | 0.196 | −0.085 (−0.144, −0.027) |
| smallest first | 0.191 | −0.096 (−0.182, −0.006) | 0.193 | −0.088 (−0.170, −0.007) |
| largest first | 0.177 | −0.110 (−0.161, −0.064) | 0.178 | −0.103 (−0.157, −0.052) |
| changes in 12 months | 0.247 | −0.038 (−0.098, +0.023) | 0.250 | −0.029 (−0.095, +0.032) |
| changes in 12 months per line | 0.244 | −0.043 (−0.126, +0.047) | 0.245 | −0.037 (−0.119, +0.046) |
| past fixes | 0.314 | +0.025 (−0.028, +0.079) | 0.313 | +0.030 (−0.022, +0.086) |
| past fixes per line | 0.298 | +0.011 (−0.064, +0.082) | 0.300 | +0.018 (−0.049, +0.088) |

The model clearly beats the three rankings that ignore history (random, smallest first, largest first). It is not
clearly different from the four history rankings, and past fixes is ahead of it on both labels.
`choice_<label>.json` records this as `beats_every_simple_ranking: false`, with `past_fixes` as the best simple
ranking, so the LLM row must also beat past fixes (RQ2). (`choice_from` in that file names PROTOCOL.md, where the
settings were kept until 2026-12-21; they are now in `study_settings.py`, V23.)

## 3. One model for all 12 projects

The same learners and rankings, the same dates and tie-breaks; only the training rows differ. The single model of
date d is trained on the dev rows of all 12 projects dated before d (up to 66,485 rows and 1,780 positives).
`base_models/single_model/summary.csv`; difference = single model minus one model per project.

| Pair | Per project | Single model | Difference (95% interval) |
|---|---|---|---|
| draft / Equation 1 (the report's setup) | 0.255 | 0.252 | −0.004 (−0.069, +0.062) |
| draft / per line | 0.281 | 0.276 | −0.005 (−0.072, +0.061) |
| draft / classify before sort | 0.243 | 0.223 | −0.020 (−0.070, +0.027) |
| small / Equation 1 | 0.287 | 0.270 | −0.017 (−0.070, +0.037) |
| small / per line | 0.215 | 0.250 | +0.035 (−0.027, +0.097) |
| small / classify before sort | 0.214 | 0.214 | 0.000 (−0.041, +0.041) |
| small_pct / Equation 1 | 0.245 | 0.246 | +0.001 (−0.062, +0.062) |
| small_pct / per line | 0.221 | 0.253 | +0.032 (−0.024, +0.092) |
| small_pct / classify before sort | 0.203 | 0.222 | +0.019 (−0.020, +0.061) |
| logreg / Equation 1 | 0.236 | 0.238 | +0.001 (−0.034, +0.037) |
| **logreg / per line** | 0.231 | **0.297** | **+0.066 (+0.012, +0.120)**, Wilcoxon p 0.007 |
| logreg / classify before sort | 0.211 | 0.244 | +0.033 (−0.007, +0.075) |

- **LightGBM does not change.** Every interval includes 0.
- **Logistic regression + per line gains clearly:** better on 10 of the 12 projects, equal on commons-compress,
  0.006 lower on commons-math. With one model for all projects it is the best learned pair (0.297), close to past
  fixes (0.314). This is 1 of 12 comparisons, so one interval above 0 could be chance; the 10 of 12 projects
  make it more convincing.
- **A project unlike the others can lose:** giraph (about 990 files per date, the largest) falls from 0.521 to 0.125
  with the report's setup.
- Over all 144 project x pair cells, the single model is better in 85 (59%).

| Project | logreg / per line, per project | Single model |
|---|---|---|
| ant-ivy | 0.389 | 0.474 |
| commons-math | 0.389 | 0.383 |
| wss4j | 0.226 | 0.294 |
| commons-configuration | 0.323 | 0.476 |
| commons-vfs | 0.083 | 0.204 |
| opennlp | 0.131 | 0.261 |
| commons-compress | 0.291 | 0.291 |
| parquet-mr | 0.265 | 0.359 |
| giraph | 0.088 | 0.248 |
| commons-jcs | 0.064 | 0.119 |
| commons-net | 0.352 | 0.409 |
| santuario-java | 0.127 | 0.146 |

## 4. Known problems

- **File-level intervals:** the 2026-12-17 release has no fix-commit columns, so every interval here treats files
  as independent. The snapshots were rebuilt with those columns afterwards; the development results of
  `release_2026-12-20/` use commit-level intervals and reproduce these recalls.

## How to reproduce

From the repository root, with the 2026-12-17 release unpacked under `data/release_hand_labelled_2026-12-17/`:
```
.venv/Scripts/python.exe 04_eval/base_models.py --snapshots data/release_hand_labelled_2026-12-17/parquet
.venv/Scripts/python.exe 04_eval/pooled_training.py --snapshots data/release_hand_labelled_2026-12-17/parquet
.venv/Scripts/python.exe -I release_2026-12-19/analysis/winner_stability.py outputs/base_models/release_hand_labelled_2026-12-17/results/per_date.csv
```
`base_models/phase3/`, with the snapshots in `data/processed/`:
```
.venv/Scripts/python.exe 04_eval/select_base.py --training per_project
.venv/Scripts/python.exe 04_eval/select_base.py --label label --training per_project
```
