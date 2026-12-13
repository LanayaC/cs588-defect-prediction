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
