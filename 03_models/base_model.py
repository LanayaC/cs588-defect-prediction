"""Base model: LightGBM on the six facts, one model per project, trained on the oldest
dates. Scores the middle dates; the newest 3 dates stay closed (see dev_data.py).

Settings: 200 trees, learning rate 0.05, 31 leaves, at least 20 files per leaf, seed 42,
deterministic, no class weights. Raw facts are used: trees do not change with a log
transform. The model is trained twice and must give identical scores.

Output (git-ignored):
  saved_models/base_<project>.txt                  LightGBM model
  outputs/03_models/base_scores_<project>.parquet  one row per middle-date file, score s
Usage: .venv/Scripts/python.exe 03_models/base_model.py
"""
import lightgbm as lgb
import numpy as np
import pandas as pd

from dev_data import FACTS, PROJECTS, REPO, load_dev
import seeds  # noqa: E402  (repo root, put on sys.path by dev_data)

PARAMS = dict(
    objective="binary",
    n_estimators=200,
    learning_rate=0.05,
    num_leaves=31,
    min_child_samples=20,      # at least 20 files per leaf
    class_weight=None,         # no class weights
    random_state=seeds.LIGHTGBM,
    deterministic=True,
    force_row_wise=True,       # LightGBM asks for this together with deterministic=True
    n_jobs=1,
    verbose=-1,
)
OUT = REPO / "outputs" / "03_models"
MODELS = REPO / "saved_models"


def train(train_df: pd.DataFrame) -> lgb.LGBMClassifier:
    return lgb.LGBMClassifier(**PARAMS).fit(train_df[FACTS], train_df.label)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    MODELS.mkdir(parents=True, exist_ok=True)
    for p in PROJECTS:
        tr = load_dev(p, "oldest")
        ev = load_dev(p, "middle")
        m = train(tr)
        s = m.predict_proba(ev[FACTS])[:, 1]
        s2 = train(tr).predict_proba(ev[FACTS])[:, 1]
        assert np.array_equal(s, s2), "training is not deterministic"

        m.booster_.save_model(str(MODELS / f"base_{p}.txt"))
        out = ev[["project", "date", "path", "file_id", "loc", "label"]].assign(score=s)
        out.to_parquet(OUT / f"base_scores_{p}.parquet", index=False)

        gain = pd.Series(m.booster_.feature_importance("gain"), index=FACTS)
        print(f"\n{p}: trained on {tr.date.nunique()} oldest dates, {len(tr):,} file-dates, "
              f"{tr.label.sum()} positives ({tr.label.mean():.1%}); "
              f"scored {ev.date.nunique()} middle dates, {len(ev):,} file-dates; "
              f"identical on retrain: yes")
        print("  gain share:", (gain / gain.sum()).round(3).sort_values(ascending=False).to_dict())
        print(f"  score on middle dates: mean {s.mean():.4f}, distinct values {len(np.unique(s)):,}")


if __name__ == "__main__":
    main()
