# 03_models: data loading and learners

| File | What it does |
|---|---|
| `dev_data.py` | The only way to load snapshot rows for modelling. `load_dev(project, groups, label=...)` reads the oldest and middle dates only; asking for the newest 3 dates (the final test) raises an error, and the parquet row filter never reads them. `label` is `label_clean` (the study's label) or `label` (the sensitivity check); `label_clean` is refused for the pilot, which has no hand labels. It also returns `fix_commits` (the fix commits behind each positive, for commit-level intervals), holds the project lists, and gives `load_newest_features` (the test rows without any label) and `load_test` (the test labels, read only by `04_eval/evaluate_final.py`). |
| `learners.py` | The base-model candidates (M6): `draft` (the draft's LightGBM, 200 trees, 31 leaves), `small` (LightGBM with 4 leaves, at least 50 files per leaf, early stopping on the last training date; the study's model), `small_pct` (`small` on within-date percentiles), `logreg` (numpy logistic regression on log(1 + x)). Each has `fit(train_df, columns)` and `predict(df)`; all are deterministic (`seeds.LIGHTGBM`). |
| `model_io.py` | Saves a fitted learner in a portable format (LightGBM text model; logistic regression as JSON) and loads it back with the same scores. No pickle. Used by `04_eval/base_models.py`. |

There is no training script here: the runners in `04_eval/` fit the learners on each date's training rows. The base models fit on each project's development dates are committed in [../release_2026-12-19/base_models/](../release_2026-12-19/base_models/README.md).

The draft method's base, re-scoring and selector models are on the branch `old-method`.
