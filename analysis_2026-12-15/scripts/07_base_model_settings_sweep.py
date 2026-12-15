"""Base model settings sweep on the development dates only (train on oldest, score middle).
Run with the repository virtual environment: .venv/bin/python analysis_2026-12-15/scripts/07_base_model_settings_sweep.py"""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]          # repository root
OUTC = ROOT / "analysis_2026-12-15" / "outcomes"
os.chdir(ROOT); sys.path[:0] = [str(ROOT / "04_eval"), str(ROOT / "03_models")]
import numpy as np, pandas as pd, lightgbm as lgb
from sklearn.metrics import roc_auc_score
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from base_model import PARAMS
from dev_data import FACTS, PROJECTS, load_dev
from selector import Day
pd.set_option("display.width", 250)
G = {"team settings (200 trees, 31 leaves, min 20 files/leaf, rate 0.05)": {}}
for k, v in [("num_leaves", 7), ("num_leaves", 15), ("num_leaves", 63), ("min_child_samples", 50), ("min_child_samples", 100),
             ("n_estimators", 50), ("n_estimators", 100), ("n_estimators", 500), ("learning_rate", 0.02), ("class_weight", "balanced")]:
    G[f"{k}={v}"] = {k: v}
G["small: 7 leaves, min 50, 100 trees"] = dict(num_leaves=7, min_child_samples=50, n_estimators=100)
G["very small: 4 leaves, min 100, 100 trees, rate 0.05"] = dict(num_leaves=4, min_child_samples=100, n_estimators=100)
G["small + subsampling 0.8 rows/cols"] = dict(num_leaves=7, min_child_samples=50, n_estimators=100, subsample=0.8, subsample_freq=1, colsample_bytree=0.8)
def evaluate(ev, s):
    ev = ev.assign(base=s); a, r1, r2, P = [], 0, 0, 0
    for _, g in ev.groupby("date"):
        g = g.reset_index(drop=True); d = Day(g); P += d.pos
        a.append(roc_auc_score(g.label, g.base)); r1 += d.recall(g.base.to_numpy()) * d.pos
        o = np.argsort(-(g.base / g["loc"].clip(lower=1)).to_numpy(), kind="stable")
        n = np.searchsorted(np.cumsum(d.loc[o]) > d.limit, True); r2 += d.y[o[:n]].sum()
    return np.mean(a), r1 / P, r2 / P
rows = []
for p in PROJECTS:
    df = load_dev(p, ["oldest", "middle"]); tr, ev = df[df.group_name == "oldest"], df[df.group_name == "middle"].reset_index(drop=True)
    for name, ch in G.items():
        m = lgb.LGBMClassifier(**{**PARAMS, **ch}).fit(tr[FACTS], tr.label)
        rows.append((p, name, *evaluate(ev, m.predict_proba(ev[FACTS])[:, 1])))
    lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(np.log1p(tr[FACTS]), tr.label)
    rows.append((p, "logistic regression on log of the 6 facts", *evaluate(ev, lr.predict_proba(np.log1p(ev[FACTS]))[:, 1])))
    for f in ["past_fixes", "changes_12m"]:
        rows.append((p, f"single fact: {f}", *evaluate(ev, ev[f].to_numpy() + 1e-6 * ev["loc"].to_numpy())))
r = pd.DataFrame(rows, columns=["project", "setting", "ranking quality (mean per date)", "recall@20% lines, Equation 1", "recall@20% lines, score per line"])
print(r.round(3).to_string(index=False))
