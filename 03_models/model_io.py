"""Save and load fitted base models (learners.py) in portable formats, to share them with teammates.

  draft, small, small_pct   LightGBM text model <learner>.txt: lightgbm.Booster(model_file=...) reads it in any
                            language binding. small_pct expects the six facts as percentiles within each date
                            (learners.within_date_percentiles); load() applies that for you.
  logreg                    JSON <learner>.json: the columns, the log1p + standardisation constants, the weights.

load(file) gives back a learner whose predict(df) returns the same scores as the fitted one (base_models.py checks
this after every save). df needs the model's columns (the six facts), and a `date` column for small_pct.
No pickle: pickles break across Python and library versions and can run code when loaded.
"""
import json
from pathlib import Path

import lightgbm as lgb
import numpy as np

import learners

LOGREG_FORMAT = "logreg-json-v1"


def save(model, folder: Path) -> dict:
    """Write a fitted learner to folder/<learner>.txt or .json; returns what the manifest records about it."""
    folder.mkdir(parents=True, exist_ok=True)
    if isinstance(model, learners.LogReg):
        f = folder / f"{model.name}.json"
        f.write_text(json.dumps({
            "learner": model.name, "format": LOGREG_FORMAT, "columns": model.cols,
            "score": "x = (log1p(max(value, 0)) - mean) / sd per column; score = 1 / (1 + exp(-(intercept + x . weights)))",
            "mean": model.mu.tolist(), "sd": model.sd.tolist(),
            "intercept": float(model.w[0]), "weights": model.w[1:].tolist(), "l2": model.l2}, indent=1))
        return {"file": f.name, "format": LOGREG_FORMAT}
    f = folder / f"{model.name}.txt"
    model.model.save_model(str(f))
    return {"file": f.name, "format": "lightgbm-text", "trees": int(model.rounds),
            "percentiles_within_date": bool(model.pct)}


def load(file):
    """A learner object with predict(df), rebuilt from a file written by save()."""
    file = Path(file)
    if file.suffix == ".json":
        d = json.loads(file.read_text())
        if d.get("format") != LOGREG_FORMAT:
            raise ValueError(f"{file.name}: unknown format {d.get('format')!r}")
        m = learners.LogReg(d["l2"])
        m.cols, m.mu, m.sd = list(d["columns"]), np.array(d["mean"]), np.array(d["sd"])
        m.w = np.array([d["intercept"], *d["weights"]])
        return m
    m = learners.make(file.stem)                       # draft, small or small_pct: same class, same transform
    m.model = lgb.Booster(model_file=str(file))
    m.cols, m.rounds = m.model.feature_name(), m.model.num_trees()
    return m
