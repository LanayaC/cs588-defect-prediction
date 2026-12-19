# Base models per project, without the LLM (12 method projects)

This folder is the starting point for the LLM round. It holds two things:
- **Models:** for each of the 12 method projects, four base models trained only on that project's own development
  dates.
- **Results:** how those models, and seven simple rankings, rank files on the development dates.

No LLM was used for anything in this folder. The LLM round adds the LLM's answers as extra columns to the chosen
base model, **small LightGBM + Equation 1** (`small/eq1`), and compares the result with the tables here (see "How
to run the LLM round on top").

- **Date:** 2026-12-19, branch `methodology-v2`.
- **Data:** the snapshot release `release_hand_labelled_2026-12-17`.
- **Test dates:** the newest 3 dates of every project (the final test) were never read.

## Contents

| Path | What it is |
|---|---|
| `models/<project>/draft.txt` | The report's LightGBM (200 trees, 31 leaves, at least 20 files per leaf, learning rate 0.05), LightGBM text format |
| `models/<project>/small.txt` | A smaller LightGBM: 4 leaves, at least 50 files per leaf, L2 penalty 10, number of trees chosen by early stopping on the last training date |
| `models/<project>/small_pct.txt` | `small`, trained on the six facts turned into percentiles within each date |
| `models/<project>/logreg.json` | Logistic regression on log(1 + fact), standardised, L2 penalty 1 (plain JSON: columns, mean, sd, intercept, weights) |
| `models/<project>/manifest.json` | Label, training dates, rows and positives, the snapshot file's SHA-256, library versions, the git commit, and the model's own dev results |
| `results/summary_<label>.csv` | Every model-ranking pair and every simple ranking, averaged over the 88 project-dates, with the difference to the report's setup (`draft/eq1`) and its 95% interval |
| `results/vs_choice_<label>.csv` | The chosen pair (`small/eq1`) against each simple ranking, with 95% intervals |
| `results/choice_<label>.json` | The rule's pick (`rule_choice`), the pair the group chose (`choice`, from `PROTOCOL.md`), whether it beats every simple ranking, and the best simple ranking |
| `results/by_project_<label>.csv` | The same, averaged per project |
| `results/per_date_<label>.csv` | One row per project, date and method: recall at 10/20/30% of lines, files and lines read, Popt, average precision, files and bug-fix files on the date |
| `SHA256SUMS`, `.gitattributes` | Checksums of every file; files are stored byte-exact |

`<label>` is `label_clean` (the main label) or `label` (the looser one, a sensitivity check).

## The setup

- **Projects (12):** ant-ivy, commons-math, wss4j, commons-configuration, commons-vfs, opennlp,
  commons-compress, parquet-mr, giraph, commons-jcs, commons-net, santuario-java.
- **Dates:** one snapshot of each project every 1 January and 1 July. Each project's dates are split into
  `oldest`, `middle` and `newest`.
  - The `newest` 3 are the closed final test; the release leaves their labels empty.
  - Everything here uses `oldest` and `middle` only.
- **One row = one production file on one date.** The six inputs (facts) are `loc`, `methods`, `max_ccn`,
  `changes_12m`, `authors_12m` and `past_fixes`.
- **Label:**
  - `label_clean` = 1 if a hand-labelled bug-fix line of the file is changed by a validated bug-fix commit in the
    6 months after the date.
  - `label` = 1 if the file is changed by a bug-fix commit in that window (looser, more positives, more errors).
- **Rankings.** A model gives each file a score; a ranking turns scores into a reading order:
  - `per_line`: score / lines of code. It favours small files, so it reads many files.
  - `eq1`: score / (1 + size percentile), the report's Equation 1. Close to the plain score order.
  - `cbs` (classify before sort): the top 20% of files by score are read smallest first, then the rest by score.
- **Simple rankings** (no model; the baselines every model must beat):
  - `random`, `smallest_first`, `largest_first`;
  - `changes_12m` (most changes in the last 12 months first) and `changes_12m_per_line`;
  - `past_fixes` (most past bug fixes first) and `past_fixes_per_line`.
- **Evaluation (rolling):** each `middle` date is scored by models trained on all earlier dates of the same
  project. The saved models in `models/` are different: each is trained once on all of the project's
  development dates.
- **Metric:** recall at 20% of lines. Files are read in ranked order until 20% of the project's lines of code
  have been read; recall is the share of that date's bug-fix files found.
  - The tables give the mean over the 88 project-dates that have at least one bug-fix file (754 bug-fix files
    under `label_clean`).
  - Ties are broken at random, averaged over 20 draws.
- **Intervals:** 95% bootstrap intervals of the difference between two methods. They resample dates within
  each project, then bug-fix files. The release has no fix-commit columns, so files of one commit count as
  independent; the intervals are probably a bit too narrow.
- **Selection rule (Phase 3):**
  1. the pair with the highest mean recall is "best";
  2. every pair whose interval against the best includes 0 is "as good";
  3. among those, take the simplest (learner: logreg < small < small_pct < draft; ranking: per_line and
     eq1 < cbs);
  4. the choice should beat every simple ranking. If it does not, it is kept, and the LLM model must also beat
     the best simple ranking.

  On these 12 projects the group did not follow step 3 (2026-12-19, `deviations_from_draft.md` V16): see "The base
  model" below. `PROTOCOL.md` now says `base_learner: small` and `ranking: eq1`, and every script reads it from there.

## Results (`label_clean`)

**Model-ranking pairs:** recall at 20% of lines (files read per date):

| Learner | `eq1` | `per_line` | `cbs` |
|---|---|---|---|
| `draft` (report's LightGBM) | 0.255 (29), the report's setup | 0.281 (67) | 0.243 (59) |
| `small` (LightGBM) | **0.287** (19), best and **the choice** | 0.215 (170) | 0.214 (45) |
| `small_pct` | 0.245 (21) | 0.221 (172) | 0.203 (47) |
| `logreg` (logistic regression) | 0.236 (12) | 0.231 (126), the rule's pick | 0.211 (45) |

**Simple rankings:**

| Ranking | Recall@20% | Files read | `small/eq1` minus this ranking (95% interval) |
|---|---|---|---|
| `past_fixes` | **0.314** | 23 | −0.025 (−0.079, +0.028) |
| `past_fixes_per_line` | 0.298 | 60 | −0.011 (−0.082, +0.064) |
| `changes_12m` | 0.247 | 24 | +0.038 (−0.023, +0.098) |
| `changes_12m_per_line` | 0.244 | 139 | +0.043 (−0.047, +0.126) |
| `random` | 0.197 | 77 | **+0.090 (+0.030, +0.153)** |
| `smallest_first` | 0.191 | 253 | **+0.096 (+0.006, +0.182)** |
| `largest_first` | 0.177 | 9 | **+0.110 (+0.064, +0.161)** |

**The base model: `small/eq1`** (`results/choice_label_clean.json`):
- **The rule's pick** is `logreg/per_line` (0.231): 10 of the 12 pairs are "as good" as the best, so the
  simplicity order decides.
- **The group chose the best pair instead,** `small/eq1` (0.287), on 2026-12-19:
  - `logreg/per_line` counts as "as good" only because its results vary more from date to date: `logreg/eq1`
    (0.236, higher) is not in the set;
  - `small/eq1` reads about 19 files per date at 20% of lines, against about 126;
  - its average precision is 0.184, against 0.043;
  - it clearly beats random, smallest first and largest first; `logreg/per_line` clearly beats no simple ranking.
- **Its lead over `logreg/per_line` is not clear:** +0.056 (−0.014 to +0.126, Wilcoxon p 0.10). It comes mostly from
  commons-jcs and commons-vfs, and `small/eq1` is behind on ant-ivy, commons-math and commons-net.
- **It does not beat past fixes** (0.314, 0.025 ahead; not clear either way). So in the LLM round, `base` is
  `small/eq1`, and the LLM model must also beat **`past_fixes`**.
- No pair is clearly better or worse than the report's setup (`draft/eq1`): every interval against it includes
  0.

**Per project** (mean over each project's middle dates with a bug-fix file; `results/by_project_label_clean.csv`):

| Project | Dates | Bug-fix files | `small/eq1` (choice) | `logreg/per_line` (rule's pick) | `draft/eq1` (report) | `past_fixes` | Best pair | Best simple ranking |
|---|---|---|---|---|---|---|---|---|
| ant-ivy | 6 | 52 | 0.239 | 0.389 | 0.240 | 0.324 | `draft/per_line` 0.506 | `past_fixes_per_line` 0.582 |
| commons-math | 9 | 133 | 0.276 | 0.389 | 0.366 | 0.338 | `draft/cbs` 0.491 | `past_fixes_per_line` 0.424 |
| wss4j | 9 | 118 | 0.271 | 0.226 | 0.254 | 0.195 | `small/per_line` 0.300 | `smallest_first` 0.257 |
| commons-configuration | 8 | 35 | 0.448 | 0.323 | 0.233 | 0.515 | `small/eq1` 0.448 | `past_fixes` 0.515 |
| commons-vfs | 8 | 46 | 0.301 | 0.083 | 0.111 | 0.306 | `small/eq1` 0.301 | `past_fixes` 0.306 |
| opennlp | 5 | 71 | 0.259 | 0.131 | 0.295 | 0.155 | `small/per_line` 0.399 | `changes_12m_per_line` 0.403 |
| commons-compress | 9 | 81 | 0.289 | 0.291 | 0.206 | 0.282 | `small_pct/eq1` 0.339 | `changes_12m_per_line` 0.336 |
| parquet-mr | 2 | 22 | 0.338 | 0.265 | 0.376 | 0.309 | `small_pct/eq1` 0.509 | `changes_12m` 0.413 |
| giraph | 3 | 23 | 0.088 | 0.088 | 0.521 | 0.495 | `draft/cbs` 0.533 | `past_fixes_per_line` 0.544 |
| commons-jcs | 9 | 67 | 0.366 | 0.064 | 0.336 | 0.283 | `logreg/eq1` 0.391 | `largest_first` 0.431 |
| commons-net | 9 | 43 | 0.319 | 0.352 | 0.300 | 0.435 | `logreg/per_line` 0.352 | `past_fixes` 0.435 |
| santuario-java | 11 | 63 | 0.171 | 0.127 | 0.120 | 0.219 | `small_pct/cbs` 0.202 | `smallest_first` 0.266 |

**Read these numbers with care:**
- **Few bug-fix files per date:** a median of 6, and 48% of the dates have 5 or fewer. One file more or less
  moves a date's recall by 0.15–0.20.
- **The best pair changes from project to project mostly by chance:** the best pair on one half of a project's
  dates is the best on the other half only 17% of the time (chance: 8%;
  `release_2026-12-19/analysis/winner_stability.txt`).
- **Some projects have very few dates:** parquet-mr 2, giraph 3. Their per-project numbers say little.

**The looser `label`** (`results/*_label.*`; 826 bug-fix files):
- The best pair is again `small/eq1` (0.281), the choice; the rule again picks `logreg/per_line` (0.237).
- Past fixes (0.313) is ahead of `small/eq1` by 0.030 (−0.022 to +0.086), not clearly. `small/eq1` again clearly
  beats random, smallest first and largest first.

## The models

Each model is trained on **all** development dates of its own project. That is what the final test would use
with per-project training. The dev results above come from retraining at each date (rolling), not from these
files. The LLM round also retrains at each date by itself, so you do not need to load these files to run it.
Use them to look at a project's model, to score new snapshots, or to check your own training. The manifest's
`dev_evaluation` gives each model's numbers on its project, the same as `results/by_project_label_clean.csv`.

**With the repository** (branch `methodology-v2`, from the repository root):
```python
import sys; sys.path[:0] = ["03_models", "04_eval"]
import model_io
from baselines import MODEL_RANKINGS
m = model_io.load("base_models_per_project/models/commons-math/logreg.json")   # or draft.txt, small.txt, small_pct.txt
score = m.predict(day)          # day: one date's files with the six facts (and `date` for small_pct)
key = MODEL_RANKINGS["per_line"](day, score)     # or "eq1", "cbs"; read files from the highest key down
```

**Without the repository:**
```python
import json, numpy as np, lightgbm as lgb
b = lgb.Booster(model_file="models/commons-math/draft.txt")                    # draft.txt or small.txt
score = b.predict(day[b.feature_name()].astype(float))
d = json.load(open("models/commons-math/logreg.json"))
x = (np.log1p(day[d["columns"]].to_numpy(float).clip(0)) - d["mean"]) / d["sd"]
score = 1 / (1 + np.exp(-(d["intercept"] + x @ np.array(d["weights"]))))
```
For `small_pct.txt`, first turn the six facts into percentiles within the date:
`day[cols].rank(method="average", pct=True)`.

Scores of different projects are not on the same scale: rank files within one project and one date. Check
`trained_on.positives` in the manifest: some projects have few positives (parquet-mr, giraph), so their models
are weak.

## How to run the LLM round on top

**What the LLM round asks:** does `small/eq1` rank files better when the LLM's reading of each file's history is
added as extra columns? Every model in the round is the same learner and ranking (small LightGBM, Equation 1),
retrained at each date on the project's earlier dates. The models differ only in
their input columns:

| Row | Inputs |
|---|---|
| `base` | the six facts. It equals `small/eq1` here (0.287 on `label_clean`) |
| `counts` | + `n_commit_items`, `n_fix_items` (how much history text the file has; no LLM) |
| `random3` | + counts + 3 columns of random numbers |
| `nonllm` | + counts + keyword versions of the LLM facts (no LLM) |
| `rounded` | + counts + the LLM facts rounded to 2 decimals |
| **`llm`** | + counts + the 10 LLM facts (commit-type shares, and high-risk kind, cause unclear and partial fix of past fixes) |
| `past_fixes` | the best simple ranking (0.314), added because `small/eq1` does not beat it |
| shuffles | `llm` retrained 40 times with the LLM facts shuffled among files of the same date and item count |

**Pass rule** (decided before any result; `04_eval/arm_controls.py`):
- `llm` beats `base`, `counts`, `random3`, `nonllm` and `past_fixes`, each with the 95% interval of the
  difference above 0;
- `rounded` still beats `counts`;
- fewer than 5% of the shuffles reach `llm`.

**Steps** (Windows paths; on Linux use `.venv/bin/python`):

0. **Environment:** Python 3.13 and `requirements.lock`, as in the repository README.
1. **Data (not in git):**
   - Copy `parquet/snapshots_<project>.parquet` of the 12 projects from `release_hand_labelled_2026-12-17` into
     `data/processed/`. Their SHA-256 must match `snapshots.sha256` in each manifest.
   - Copy the parquet files of the text export `export_12_method_projects_2026-12-19` (commits, issues,
     comments, issue events, files, file actions) into `data/export/`.
2. **Check your setup reproduces this folder** (CPU, a few minutes):
   ```
   .venv/Scripts/python.exe 04_eval/select_base.py --training per_project --out outputs/llm_round
   ```
   The `per_date`, `summary`, `vs_choice` and `choice` files in `outputs/llm_round/phase3/` should give the same
   numbers as the `*_label_clean` files here. Line endings can differ between Windows and Linux. This step also
   writes the choice file that the next scripts read (the base pair from `PROTOCOL.md` and `past_fixes`). The
   history arm refuses to run if that file was written for another base pair.
3. **LLM inputs** (masked, capped history texts of every file and date):
   ```
   .venv/Scripts/python.exe 02_llm/build_inputs.py
   .venv/Scripts/python.exe 02_llm/keyword_facts.py
   ```
4. **Hand check before the full run** (two people; kappa ≥ 0.6): PLAN.md, Phase 4b step 2. Record it in
   PROTOCOL.md.
5. **LLM answers: Qwen3-8B, the pinned model** (`Qwen/Qwen3-8B-AWQ` on vLLM, GPU, Linux; group decision
   2026-12-19). About 14,500 requests. See `02_llm/LLM_RUN.md` for the GPU setup:
   ```
   python 02_llm/run_qwen.py --dry-run
   python 02_llm/run_qwen.py
   ```
   The hosted backend (`02_llm/run_openrouter.py`, Qwen3.5-9B) is only for trying the pipeline on a machine
   without a GPU. Its answers are not the study's.
6. **Facts per file and date:**
   ```
   .venv/Scripts/python.exe 02_llm/history_facts.py
   ```
7. **The LLM round** (CPU; with small LightGBM, Phase 3 on both labels, power, the history arm on both labels and
   the budget curves took about 20 minutes together on a laptop):
   ```
   .venv/Scripts/python.exe 04_eval/arm_controls.py --arm history --training per_project --out outputs/llm_round
   .venv/Scripts/python.exe 04_eval/budget.py --arm history --training per_project --out outputs/llm_round
   ```
   Sensitivity check on the looser label:
   ```
   .venv/Scripts/python.exe 04_eval/select_base.py --label label --training per_project --out outputs/llm_round
   .venv/Scripts/python.exe 04_eval/arm_controls.py --arm history --label label --training per_project --out outputs/llm_round
   ```
   - `phase5_history/` gets the table above, the shuffles, `verdict_<label>.json` (PASS or FAIL) and
     `within_count_auc_<label>.csv`. That file tells whether an LLM fact separates bug-fix files from the others
     among files with the same amount of history.
   - `budget_history/curve_<label>.csv` compares two ways of spending a smaller LLM budget (5, 10, 20 and 50% of
     the files): read the files the base model scores highest, or random files.

**`--training per_project`** is the study's setting (`training: per_project` in `PROTOCOL.md`) and the default.
The other value, `all_projects` (one model trained on all 12 projects), was used only for a check. The base pair
is not written out: every script reads `base_learner: small` and `ranking: eq1` from `PROTOCOL.md`. Do not change
those without the group.

## Rules

- **The test stays closed:**
  - do not read labels of `group_name == "newest"` rows;
  - do not run `01_data/build_snapshots.py --open-test` or `04_eval/evaluate_final.py`;
  - do not bypass `protocol.assert_frozen`.
- **Do not commit LLM inputs, answers or raw responses** (`data/llm/`). They contain commit and issue text,
  including developer e-mail addresses. `data/` and `outputs/` are git-ignored on purpose.
- **Masking gap:** some identifiers (commit hashes, SVN revisions, URLs, e-mail addresses) are not masked in
  the LLM inputs. The group decided to keep this masking and report it as a threat to validity.

## For reference

- **A provisional LLM round already exists for exactly this setup,** with hosted Qwen3.5-9B answers (not the
  study's model) and no hand check: `release_2026-12-19/history_arm/12_projects/`, written up in section 5 of
  `release_2026-12-19/README.md`.
  - `llm` 0.289 against `base` 0.287: +0.003 (−0.040, +0.042). 5.0% of the shuffles reach `llm`.
  - FAIL: it does not clearly beat any control or past fixes (0.313).
  - On `label`: `llm` 0.257 against `base` 0.281.
  - The Qwen3-8B run should be compared with these.
  - With the rule's pick as the base (`12_projects_base_logreg_per_line/`): `llm` 0.260 against `base` 0.231,
    also FAIL.
  - `release_2026-12-19/history_arm/12_projects_check_one_model_for_all/` is a check with one model for all 12
    projects. It is not the study's setting.
- **Where the files come from:**
  - The models were built by `04_eval/base_models.py` (commit `65c7bb6`) and are byte-identical to
    `release_2026-12-19/base_models/models/`.
  - The results were built by `04_eval/select_base.py --training per_project` (`--label label` for the `label`
    files). On `label_clean` they match `release_2026-12-19/base_models/results/per_date.csv` exactly.
  - `choice_<label>.json` and `vs_choice_<label>.csv` were written again on 2026-12-19 with `small/eq1` in
    `PROTOCOL.md`; the other result files did not change.
  - `by_project_<label>.csv` is the mean of `per_date_<label>.csv` per project and method.
- **More background:** `IMPLEMENTED_METHODOLOGY.md` (M6 base model, M9 history arm, M13 controls, M14 budget
  curves) and `PLAN.md`.
