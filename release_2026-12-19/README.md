# Release 2026-12-19: base models and every result of the methodology-v2 runs

The base models of the 12 method projects and the result tables of every run on 2026-12-19, so the team can use
and check them without re-running anything. All runs use **development dates only** (oldest and middle). The
newest 3 dates of every project (the final test) were never read.

- **Code:** branch `methodology-v2`. The base models and the 12-project tables come from commit `65c7bb6`. The
  history-arm and pilot tables come from earlier states of the same branch (`4f7ecdc` to `65c7bb6`); the changes
  in between only add scripts and change printed text. A Phase 3 rerun after those changes gave identical tables.
  Section 5 and its folders come from the later commit that adds them (the training option, and Phase 3 recording
  the group's base model); their Phase 3 tables are identical to `base_models/results/` as well.
- **Snapshots:** the hand-labelled release of 2026-12-17 (`release_hand_labelled`, 21 projects; SHA-256 checked
  against its `SHA256SUMS.txt`) for the 12 method projects. The pilot (manifoldcf, cayenne) uses the pinned pilot
  snapshots in `data/processed/`, which differ from that release's pilot files.
- **Text for the LLM:** the export of 2026-12-19 (`export_12_method_projects_2026-12-19`) for the 12 method
  projects (section 3 used only commons-math and wss4j); the pilot export of 2026-12-18 for the pilot.
- **LLM:** hosted Qwen3.5-9B through OpenRouter (provider `primeintellect/bf16`, no seed), not the pinned
  Qwen3-8B-AWQ (`deviations_from_draft.md`, V15). The study's model is Qwen3-8B (group decision 2026-12-19), so
  **every LLM result here is provisional**, to be replaced by the Qwen3-8B run.
- **Base model:** small LightGBM + Equation 1, chosen by the group on 2026-12-19 instead of the Phase 3 rule's
  logistic regression + per line (`deviations_from_draft.md`, V16; section 1). Sections 3 and 4 were run before
  that, with the rule's pick.
- **Exception to the repo rule:** the repo keeps data and model files out of git (PLAN.md, rule 2). This folder
  is force-added past `.gitignore` on purpose, like `release_2026-12-15/`. Everything outside it follows the rule.

## What is here

| Folder | What it is | Made by |
|---|---|---|
| `base_models/models/<project>/` | For each of the 12 method projects: `draft.txt` (the report's LightGBM), `small.txt`, `small_pct.txt` (LightGBM text models), `logreg.json` (logistic regression), `manifest.json`. Each is trained once on all of the project's dev dates | `04_eval/base_models.py` |
| `base_models/README.md` | How to load the models and rank files with them, with and without the repository | same |
| `base_models/results/` | The four learners x three rankings and the seven simple rankings, rolling over each project's middle dates: `per_date.csv`, `by_project.csv`, pooled `pooled_method.csv` (against the report's setup), `pooled_method_vs_best.csv`, the Phase 3 rule's `choice_method.json` | same |
| `base_models/single_model/` | One model trained on all 12 projects against one model per project: `per_date.csv`, `by_project.csv`, `summary.csv` | `04_eval/pooled_training.py` |
| `history_arm/commons-math_wss4j/` | Phase 3, power, the history arm against its controls (Phase 5) and the budget curves (Phase 6) on commons-math and wss4j, `label_clean` | `select_base.py`, `power.py`, `arm_controls.py`, `budget.py` |
| `history_arm/12_projects/` | Phase 3 (both labels), power, the history arm against its controls (Phase 5, `label_clean` and `label`) and the budget curves (Phase 6) on all 12 method projects; each project's models trained on its own dates; base small LightGBM + Equation 1 | `select_base.py`, `power.py`, `arm_controls.py`, `budget.py` |
| `history_arm/12_projects_base_logreg_per_line/` | The same runs with the Phase 3 rule's pick, logistic regression + per line, as the base (run first) | same |
| `history_arm/12_projects_check_one_model_for_all/` | A check, not the study's setting: the same runs with one model trained on all 12 projects (`--training all_projects`) | same |
| `history_arm/pilot/` | The same on the pilot (manifoldcf, cayenne), old `label`; `checks/` holds the pilot's project checks | same, and `01_data/checks/project_checks.py` |
| `analysis/` | `winner_stability.py` and its output: how noisy the per-project winners are | this release |
| `llm_runs/` | The five OpenRouter run manifests: requests, failures, cost, seconds, settings (no key) | `02_llm/run_openrouter.py` |
| `SHA256SUMS` | SHA-256 of every file in this folder | |

**Not here:** the LLM inputs, answers and raw responses (they hold commit and issue text, including developer
e-mail addresses; see "Known problems"), and the snapshots (in the 2026-12-17 data release).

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
  V16; `base_learner: small`, `ranking: eq1` in PROTOCOL.md):
  - logistic regression + per line is "as good" only because its results vary more from date to date
    (logistic regression + Equation 1, at 0.236, is not);
  - small + Equation 1 reads about 19 files per date, not 126, and its average precision is 0.184, not 0.043;
  - it clearly beats random (+0.090), smallest first (+0.096) and largest first (+0.110), but not the change
    and past-fix rankings; past fixes is 0.025 ahead of it (−0.028 to +0.079), so the `llm` row must also beat
    past fixes (`history_arm/12_projects/phase3/`);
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

## 2. One model for all 12 projects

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

## 3. History arm and budget curves on commons-math and wss4j

`label_clean`, 18 project-dates, file-level intervals. Learner: the Phase 3 choice on these two projects,
logistic regression + per line, one model per project.

**LLM run** (`llm_runs/openrouter-20261219T115634Z.json`, `…115649Z.json`): 4,851 inputs (4,335 commit messages,
516 past-fix items; 9 answers came from the cache), $0.23, 281 seconds, no failures. Every answer was valid JSON
with the evidence before the answer, none was cut off, and answer probabilities were found for every field.
Before the run, the misspelled issue key "WSS4J-126" was found and masked.

**Phase 3 on the two projects** (`history_arm/commons-math_wss4j/phase3/`): best pair draft + classify before sort
0.368; the report's setup 0.310; the choice logistic regression + per line 0.307 (309 files per date); best simple
ranking past fixes per line 0.301. The choice beats 2 of the 7 simple rankings.

**Power** (`…/power/power_label_clean.csv`): the smallest difference found with power 0.8 is 0.12 (about 1.7 files
per test date).

**History arm against its controls** (`…/phase5_history/`; difference = row minus `llm`):

| Row | Recall | Difference (95% interval) |
|---|---|---|
| `llm` (base + counts + LLM facts) | 0.373 | |
| `base` | 0.307 | −0.066 (−0.185, +0.034), Wilcoxon p 0.15 |
| `counts` | 0.296 | −0.077 (−0.186, +0.015) |
| `nonllm` (keyword version) | 0.320 | −0.053 (−0.146, +0.031) |
| `random3` | 0.258 | −0.116 (−0.231, −0.016) |
| `rounded` | 0.375 | +0.002 |
| past fixes per line | 0.301 | −0.072 (−0.174, +0.031) |
| 40 retrained shuffles | mean 0.297, max 0.359 | none reaches `llm` |

- **Verdict: FAIL** (`verdict_label_clean.json`): `llm` beats only `random3`. Reported as a negative result.
- No shuffle reaches `llm`, so the real answers do more than noise columns; the gain (+0.066) is below the
  smallest detectable difference (0.12).
- By project: commons-math 0.389 → 0.420, wss4j 0.226 → 0.327.
- Among files with the same number of items (`within_count_auc_label_clean.csv`, 0.5 = nothing beyond the count):
  "fix" share 0.55 (keyword 0.52), "cleanup" share 0.46, high-risk kind 0.53, partial fix 0.44, cause unclear
  0.51.

**Budget curves** (`…/budget_history/curve_label_clean.csv`; `counts` 0.296, `base` 0.307):

| Budget | Top | Random | Top − random (95% interval) | Items read, top / random |
|---|---|---|---|---|
| 5% | 0.331 | 0.295 | +0.036 (−0.021, +0.105) | 274 / 106 |
| 10% | 0.315 | 0.294 | +0.021 (−0.033, +0.081) | 478 / 216 |
| 20% | 0.344 | 0.300 | +0.044 (−0.020, +0.115) | 772 / 437 |
| 50% | 0.357 | 0.334 | +0.023 (−0.031, +0.082) | 1,351 / 1,087 |
| 100% | 0.373 | = `llm` | | 1,841 |

Top picking is ahead at every budget, but no interval lies above 0. At the same number of files, the top files
hold about twice as many history items, so equal file budgets are not equal LLM costs.

## 4. Pilot: manifoldcf and cayenne

Old `label` (no hand labels), 10 project-dates, file-level intervals, the pinned pilot snapshots.

- **LLM run** (`llm_runs/openrouter-20261219T095316Z.json`, `…095339Z.json`): 4,341 inputs, $0.235, 232 seconds
  for the main run, no failures, valid JSON and evidence first 100%.
- **Phase 3** (`history_arm/pilot/phase3/`): the choice and best pair is logistic regression + per line, 0.386
  (595 files per date); the report's setup 0.261; best simple ranking changes in 12 months per line 0.369. The
  choice beats 2 of the 7 simple rankings.
- **Power:** smallest detectable difference 0.10 (about 1.5 files per test date).
- **History arm:** FAIL. `llm` 0.394 against `base` 0.386 (+0.008, −0.070 to +0.086); `counts` 0.383, keyword
  version 0.423, `random3` 0.388, `rounded` 0.394. 10% of the 40 shuffles reach `llm` (mean 0.363, max 0.407).
  Among files with the same number of items, only the "fix" share carries a signal (0.61; keyword 0.58); the
  fix-item facts are at chance (0.50–0.52).
- **Budget curves:** no budget shows a difference (top − random +0.010, −0.008, +0.008, +0.002 at 5, 10, 20,
  50%); top files hold 2.4 times the items of random files at 5%.

## 5. History arm and budget curves on all 12 projects

**Result: negative.** With small LightGBM + Equation 1 as the base, the LLM facts change almost nothing: `llm`
0.289 against `base` 0.287 (recall at 20% of lines), interval −0.040 to +0.042. Past fixes, a simple ranking
without any model, is at 0.313. The looser label gives the same verdict, and so did an earlier run with the
rule's pick as the base (end of this section).

**These LLM numbers are provisional:** they come from the hosted Qwen3.5-9B, and the study's model is Qwen3-8B.

**Setup:**
- **Data:** 12 method projects, 88 project-dates with a positive, `label_clean` (`label` as the sensitivity
  check). Development dates only.
- **Training:** each project's models are trained only on that project's earlier dates (`training: per_project`
  in PROTOCOL.md). Every row is trained this way: `base`, the controls, `llm` and each of the 40 shuffles.
- **Base model:** small LightGBM + Equation 1 for every row (`base_learner: small`, `ranking: eq1`; section 1,
  V16). It does not clearly beat past fixes (0.314), so the `llm` row must also beat past fixes.
- **LLM:** the hosted Qwen3.5-9B, not the study's model (V15). No hand check yet.
  - 14,491 answers: 12,465 commit messages and 2,026 past-fix items.
  - Run `openrouter-20261219T144828Z` sent the 9,627 new requests: $0.51, 429 s, 0 failures, JSON parsed 100%,
    evidence before the answer 100%.
  - The answers for commons-math and wss4j came from the cache of section 3.
- **Masking:** the same as in section 3 (see "Known problems").
- **Files:**
  - `history_arm/12_projects/`: `phase3/` (both labels), `power/`, `phase5_history/` (both labels) and
    `budget_history/`, with small LightGBM + Equation 1;
  - `history_arm/12_projects_base_logreg_per_line/`: the same runs with the rule's pick as the base;
  - `history_arm/12_projects_check_one_model_for_all/`: a check with one model for all projects. It is not the
    study's setting.

**Phase 5, `label_clean`** (`phase5_history/summary_label_clean.csv`; `llm` minus each row, file-level 95%
interval):

| Row | Recall@20% | `llm` minus row |
|---|---|---|
| `base` (six facts) | 0.287 | +0.003 (−0.040, +0.042) |
| `counts` (+ item counts) | 0.287 | +0.003 (−0.040, +0.042) |
| `random3` (+ counts + 3 random columns) | 0.263 | +0.027 (−0.018, +0.071) |
| `nonllm` (+ counts + keyword facts) | 0.277 | +0.012 (−0.034, +0.056) |
| `rounded` (+ counts + LLM facts, 2 decimals) | 0.298 | |
| **`llm`** (+ counts + LLM facts) | **0.289** | |
| past fixes (best simple ranking) | 0.313 | −0.021 (−0.082, +0.038) |

- **Shuffles:** 40 retrained shuffles: mean 0.264, max 0.299; **5.0% reach `llm`** (the rule needs fewer than 5%).
- **Verdict:** FAIL. `llm` does not clearly beat any control or past fixes, and `rounded` does not clearly beat
  `counts`.
- **`counts` equals `base`:** the two item counts repeat two of the six facts (on commons-math, `n_commit_items`
  equals `changes_12m` in 97% of rows and `n_fix_items` equals `past_fixes` in 99%; rank correlation 1.0), and a
  tree model makes the same splits on them. With logistic regression they moved the scores a little.
- **Date by date:** `llm` is better than `base` on 25 dates, tied on 45 and worse on 18.
- **Other metrics (descriptive):**
  - recall at 10%: `llm` 0.126, `base` 0.175;
  - recall at 30%: `llm` 0.362, `base` 0.368;
  - Popt: `llm` 0.560, `base` 0.554;
  - average precision: `llm` 0.160, `base` 0.184.
- **Within files of the same item count** (AUC; 0.5 = nothing beyond the count; these do not depend on the base
  model):
  - "fix" share 0.540 (keyword 0.516);
  - "cleanup" share 0.456 (protective);
  - every past-fix fact 0.48–0.51.

**By project** (recall at 20%, mean over each project's dates with a positive;
`phase5_history/per_date_label_clean.csv`; `counts` equals `base` on every project):

| Project | Dates | `base` | `llm` | `llm` − `base` |
|---|---|---|---|---|
| ant-ivy | 6 | 0.239 | 0.248 | +0.009 |
| commons-compress | 9 | 0.289 | 0.251 | −0.039 |
| commons-configuration | 8 | 0.448 | 0.431 | −0.017 |
| commons-jcs | 9 | 0.366 | 0.327 | −0.039 |
| commons-math | 9 | 0.276 | 0.296 | +0.020 |
| commons-net | 9 | 0.319 | 0.273 | −0.046 |
| commons-vfs | 8 | 0.301 | 0.313 | +0.012 |
| giraph | 3 | 0.088 | 0.125 | +0.037 |
| opennlp | 5 | 0.259 | 0.213 | −0.046 |
| parquet-mr | 2 | 0.338 | 0.415 | +0.077 |
| santuario-java | 11 | 0.171 | 0.210 | +0.039 |
| wss4j | 9 | 0.271 | 0.348 | +0.077 |

- `llm` is ahead on 7 of the 12 projects, by at most 0.077 (parquet-mr, 2 dates; wss4j).
- The large gains of the earlier run (commons-jcs, commons-vfs) are gone: small + Equation 1 already ranks those
  projects well without the LLM.

**Sensitivity, `label`** (`phase5_history/summary_label.csv`):
- Phase 3 on `label`: small + Equation 1 is again the best pair (0.281); the rule again picks logistic regression
  + per line (0.237). Past fixes (0.313) is 0.030 ahead of small + Equation 1 (−0.022 to +0.086).
- `llm` 0.257 against `base` 0.281: −0.024 (−0.069, +0.018). 47.5% of the shuffles reach `llm`. Past fixes is
  clearly ahead of `llm` (+0.055, +0.005 to +0.109). FAIL.

**Budget curves** (`budget_history/curve_label_clean.csv`; `base` and `counts` 0.287):

| Budget | Top | Random | Top − random (95% interval) | Items read, top / random |
|---|---|---|---|---|
| 5% | 0.282 | 0.278 | +0.005 (−0.030, +0.040) | 133 / 55 |
| 10% | 0.292 | 0.272 | +0.020 (−0.012, +0.052), Wilcoxon p 0.006 | 227 / 113 |
| 20% | 0.291 | 0.269 | +0.022 (−0.008, +0.050) | 372 / 227 |
| 50% | 0.289 | 0.275 | +0.015 (−0.001, +0.031), Wilcoxon p 0.032 | 643 / 554 |
| 100% | 0.289 | = `llm` | | 818 |

- Top picking is ahead of random at every budget, but no interval lies above 0.
- Every point is within 0.02 of `base`: random picking is slightly below it, top picking level with it.

**Power** (`power/power_label_clean.csv`; reference recall 0.287):
- The simulation says 0.04 could be detected on the 36 test dates (power 0.97 at 0.04).
- **This overstates the power.** The simulated new method finds every positive that the reference finds, plus
  some more (one random draw per fix commit), so its difference can never be negative.
- Real rankings also lose files: `llm` is worse than `base` on 18 of 88 dates here. As a rough guide, the
  interval of `llm` − `base` above is about ±0.041 over 88 dates. Over 36 test dates that becomes about ±0.064,
  so a gain would have to be about 0.09 to be detected with 80% power.
- `power.py` needs fixing before `win_rule_recall` is set (PLAN.md).

**The earlier run with the rule's pick as the base** (`12_projects_base_logreg_per_line/`; the same answers,
controls and settings):

| | small + Equation 1 (the study) | logistic regression + per line (rule's pick) |
|---|---|---|
| `base`, `label_clean` | 0.287 | 0.231 |
| `llm`, `label_clean` | 0.289 | 0.260 |
| `llm` − `base` (95% interval) | +0.003 (−0.040, +0.042) | +0.029 (−0.029, +0.086) |
| `llm` − past fixes | −0.021 (−0.082, +0.038) | −0.050 (−0.125, +0.023) |
| Shuffles reaching `llm` | 5.0% | 2.5% |
| `llm` − `base`, `label` | −0.024 (−0.069, +0.018) | +0.004 (−0.041, +0.046) |
| Budget curves | top ahead of random, no interval above 0 | the same (20%: +0.036, −0.004 to +0.077) |
| Verdict | FAIL | FAIL |

- With logistic regression + per line, `llm` gained most where that base was very weak (commons-jcs 0.064 →
  0.215, commons-vfs 0.083 → 0.233, giraph 0.088 → 0.199), and commons-net lost most (0.352 → 0.207).
- That run's `llm` (0.260) stays below small + Equation 1 without any LLM (0.287).

**Check, not used in the study: one model for all 12 projects** (`12_projects_check_one_model_for_all/`). The
same runs, but every model of a date is trained on the earlier dev dates of all 12 projects
(`--training all_projects`). With one model, logistic regression + per line is the best pair (0.297; small +
Equation 1 0.270), so it is compared with the per-project run of the same pair:

| | One model per project, logistic regression + per line | One model for all projects (check) |
|---|---|---|
| `base`, `label_clean` | 0.231 | 0.297 |
| `llm`, `label_clean` | 0.260 | 0.283 |
| `llm` − `base` (95% interval) | +0.029 (−0.029, +0.086) | −0.014 (−0.059, +0.029) |
| Shuffles reaching `llm` | 2.5% | 32.5% |
| `llm` − `base`, `label` | +0.004 (−0.041, +0.046) | +0.003 (−0.028, +0.036) |
| Budget curves | top ahead of random, no interval above 0 | top and random level, all below `base` |
| Verdict | FAIL | FAIL |

**What the three runs show together:** the LLM facts mostly make up for a weak base model. A stronger base
without any LLM, small + Equation 1 per project (0.287) or logistic regression trained on all projects (0.297),
is level with or above every row that has the LLM facts.

## 6. Known problems

- **Identifiers reached the LLM unmasked.** Masking removes `git-svn-id` lines and replaces issue keys, but not
  git commit hashes, SVN revision numbers (`r1353140`), URLs, `#` references or e-mail addresses. They are in
  462 of 4,851 inputs for commons-math and wss4j (9.5%; 396 of 516 past-fix inputs, 66 of 4,335 commit messages)
  and in 581 of 4,341 pilot inputs (13.4%; 545 of 798 past-fix inputs), mostly in issue comments ("fixed in
  r…"). The group decided not to re-run (2026-12-19): it is reported as a threat to validity, and the remaining
  projects use the same masking so every project is treated alike. The e-mail addresses come from public Apache
  commit and issue text, and they were sent to the hosted API.
- **Hosted model:** Qwen3.5-9B in bf16 instead of the pinned Qwen3-8B-AWQ, no seed (the provider refuses one).
  The study's model is Qwen3-8B (group decision 2026-12-19): every LLM result here must be run again with it.
- **File-level intervals:** the 2026-12-17 release has no fix-commit columns, so intervals treat files as
  independent. PLAN.md requires commit-level intervals before the test.
- **No hand check yet** of the new prompts' answers (kappa ≥ 0.6, two people; M11).
- **The export has no status events,** so the open-report arm could not be built; it is not run in this study
  (M8, group decision of 2026-12-19).
- **The masking gap applies to all 12 projects.** Their 14,491 inputs use the same masking; the identifiers left
  in them were not counted.
- **PROTOCOL.md is not frozen.** `training: per_project`, `base_learner: small` and `ranking: eq1` are set
  (the base model is a deviation from the Phase 3 rule, V16). `win_rule_recall` is TBD until `power.py` is fixed
  (section 5).

## How to reproduce

From the repository root, with the 2026-12-17 release unpacked under `data/release_hand_labelled_2026-12-17/`:
```
.venv/Scripts/python.exe 04_eval/base_models.py --snapshots data/release_hand_labelled_2026-12-17/parquet
.venv/Scripts/python.exe 04_eval/pooled_training.py --snapshots data/release_hand_labelled_2026-12-17/parquet
.venv/Scripts/python.exe -I release_2026-12-19/analysis/winner_stability.py outputs/base_models/release_hand_labelled_2026-12-17/results/per_date.csv
```
The history-arm runs follow PLAN.md (Phases 3 to 6) with `--projects commons-math wss4j` and the hosted backend
(`02_llm/run_openrouter.py`); the pilot runs use `--pilot`.

Section 5, after `build_inputs.py`, `run_openrouter.py` and `history_facts.py` on the 12 projects (each project
trained on its own dates; the base pair is read from PROTOCOL.md, `base_learner: small`, `ranking: eq1`):
```
.venv/Scripts/python.exe 04_eval/select_base.py --training per_project --out outputs/study_12_small_eq1
.venv/Scripts/python.exe 04_eval/select_base.py --label label --training per_project --out outputs/study_12_small_eq1
.venv/Scripts/python.exe 04_eval/power.py --training per_project --out outputs/study_12_small_eq1
.venv/Scripts/python.exe 04_eval/arm_controls.py --arm history --training per_project --out outputs/study_12_small_eq1
.venv/Scripts/python.exe 04_eval/arm_controls.py --arm history --label label --training per_project --out outputs/study_12_small_eq1
.venv/Scripts/python.exe 04_eval/budget.py --arm history --training per_project --out outputs/study_12_small_eq1
```
The run with the rule's pick (`12_projects_base_logreg_per_line/`): the same commands with `--learner logreg
--ranking per_line` on every line and another `--out` folder. The check with one model for all projects: the
same commands with `--training all_projects`, `--learner logreg --ranking per_line` and another `--out` folder.
Both were run before `select_base.py` recorded the group's choice; it now writes the rule's pick as
`rule_choice`.
