# Base models: one per project and learner

Built on 2026-12-19 from the snapshot release `release_hand_labelled_2026-12-17` by `04_eval/base_models.py`
(branch `methodology-v2`, commit `65c7bb6`).

Projects (12): ant-ivy, commons-math, wss4j, commons-configuration, commons-vfs, opennlp, commons-compress, parquet-mr, giraph, commons-jcs, commons-net, santuario-java.

## What is here
- `models/<project>/`: four fitted models and a `manifest.json`.
  - `draft.txt`: the report's LightGBM (200 trees, 31 leaves, at least 20 files per leaf, learning rate 0.05).
  - `small.txt`: a smaller LightGBM (4 leaves, at least 50 files per leaf, L2 penalty 10; the number of trees is
    chosen by early stopping on the last training date).
  - `small_pct.txt`: `small` trained on the six facts as percentiles within each date.
  - `logreg.json`: logistic regression on log(1 + fact), standardised, L2 penalty 1.
  - `manifest.json`: the label, the training dates, rows and positives, the snapshot file's SHA-256, library
    versions, the git commit, and how each model ranked the project's middle dates.
- `results/`: how the models ranked files on each project's development dates (see "Results").

## How they were trained
- One model per project and learner, on all of that project's development dates (`oldest` and `middle`).
  The 3 newest dates are the closed final test: their labels were never read.
- Inputs: the six facts `loc`, `methods`, `max_ccn`, `changes_12m`, `authors_12m`, `past_fixes`.
- Label: `label_clean`: the file was changed in a hand-labelled bug-fix line by a validated bug-fix commit in
  the next 6 months.
- The score is the model's chance that the file gets a bug fix in the next 6 months. Scores of different
  projects are not on the same scale: rank files within one project and one date.
- Check `trained_on.positives` in the manifest: a model trained on few positives is weak.

## How to use them
With the repository (branch `methodology-v2`), from the repository root:
```python
import sys; sys.path[:0] = ["03_models", "04_eval"]
import model_io
from baselines import MODEL_RANKINGS
m = model_io.load("<this folder>/models/commons-math/logreg.json")   # or draft.txt, small.txt, small_pct.txt
score = m.predict(day)          # day: one date's files with the six facts (and `date` for small_pct)
key = MODEL_RANKINGS["per_line"](day, score)     # or "eq1", "cbs"; read files from the highest key down
```
Without the repository:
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

The three rankings turn scores into a reading order; files are read until 20% of all lines are used:
- `per_line`: score / lines of code. Favours small files, so it reads many files.
- `eq1`: score / (1 + size percentile), the report's Equation 1. Close to the plain score order.
- `cbs` (classify before sort): the top 20% of files by score are read smallest first, then the rest by score.

## Results (development dates)
- `results/by_project.csv`: per project and method, recall at 20% of lines and files read, as the mean over the
  project's middle dates. Each middle date is scored by models trained on all earlier dates of the same project.
- `results/pooled_method.csv`: pooled over the projects, with 95% intervals against the report's setup
  (draft + Equation 1).
  `results/pooled_method_vs_best.csv` compares every pair with the best one. The intervals are file-level (this release has no fix-commit columns).
- `results/choice_method.json`: what the Phase 3 rule picks (the simplest pair as good as the best), and
  whether it beats every simple ranking.
- These are development results only. The study uses small LightGBM + Equation 1 (`study_settings.py`; chosen on
  2026-12-19, after these files were built; `deviations_from_draft.md`, V16).
