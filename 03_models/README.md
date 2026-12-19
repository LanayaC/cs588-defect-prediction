# 03_models - Models
Will hold the LightGBM base model, the 2 ridge selectors (one per history
type) and the 2 LightGBM re-scoring models.
Trained model files are not stored here.

| File | What it does |
|---|---|
| `dev_data.py` | The only way to load snapshot rows: oldest and middle dates only. Asking for the newest 3 dates (final test) raises an error. |
| `base_model.py` | Base model: LightGBM on the six facts, one model per project, trained on the oldest dates (200 trees, learning rate 0.05, 31 leaves, at least 20 files per leaf, seed 42, deterministic, no class weights). Scores the middle dates. |

Run from the repo root: `.venv/Scripts/python.exe 03_models/base_model.py`
Outputs (git-ignored): `saved_models/base_<project>.txt`,
`outputs/03_models/base_scores_<project>.parquet`.

Status: base model done; selectors and re-scoring models not started.

## Methodology v2
| File | What it does |
|---|---|
| `dev_data.py` | Now also: `load_dev(..., label="label" or "label_clean")` (label_clean refused for the pilot), a `fix_commits` column (the fix commits behind each positive), the project lists, and `load_test()`, which reads the test labels and refuses unless `PROTOCOL.md` is frozen. |
| `learners.py` | Base-model candidates (change M6): `draft` (the model above, unchanged), `small` (4 leaves, early stopping on the last training date), `small_pct` (`small` on within-date percentiles), `logreg` (numpy logistic regression on log(1 + x)). Each has `fit(train_df, columns)` and `predict(df)`. |
| `model_io.py` | Saves a fitted learner in a portable format (LightGBM text model; logistic regression as JSON) and loads it back with the same scores. No pickle. Used by `04_eval/base_models.py`. |

`base_model.py`, `rescore_model.py` and `selector.py` are the draft's models. They are kept unchanged to
reproduce the pilot results; methodology-v2 trains no selector or re-scoring model (changes M12, M14).
