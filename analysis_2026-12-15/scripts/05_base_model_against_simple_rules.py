"""Base model against reading the smallest files first, development and final test dates.
Run with the repository virtual environment: .venv/bin/python analysis_2026-12-15/scripts/05_base_model_against_simple_rules.py"""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]          # repository root
OUTC = ROOT / "analysis_2026-12-15" / "outcomes"
os.chdir(ROOT); sys.path[:0] = [str(ROOT / "04_eval"), str(ROOT / "03_models")]
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
import final_test as ft
from selector import Day
def rec(x, score):
    d = Day(x.assign(base=score)); return d.y[d.order(score)[:np.searchsorted(np.cumsum(d.loc[d.order(score)]) > d.limit, True)]].sum()
for p in ft.PROJECTS:
    df = ft.load(p)
    dev = pd.read_parquet(f"outputs/03_models/base_scores_{p}.parquet")
    tr = df[df.group_name != "newest"]; bm = ft.train_base(tr)
    te = df[df.group_name == "newest"].copy(); te["base"] = bm.predict_proba(te[ft.FACTS])[:, 1]
    trn = df[df.group_name == "oldest"]
    print(p, "training dates: files", len(trn), "positives", trn.label.sum(), f"rate {trn.label.mean():.3f}")
    for name, x in (("development dates (trained on oldest)", dev), ("final test dates (trained on oldest+middle)", te)):
        col = "score" if "score" in x else "base"
        x = x.rename(columns={col: "base"})
        if "loc" not in x: x = x.merge(df[["date", "path", "loc"]], on=["date", "path"])
        f = b = s = pos = 0; aucs = []
        for _, g in x.groupby("date"):
            g = g.reset_index(drop=True); pos += g.label.sum()
            b += rec(g, g.base.to_numpy()); s += rec(g, 1.0 / (1 + g["loc"].to_numpy()))
            aucs.append(roc_auc_score(g.label, g.base))
        print(f"  {name}: dates {x.date.nunique()} files {len(x)} positives {pos} | base recall@20% lines {b/pos:.3f}  smallest-first {s/pos:.3f} | base ranking score (mean per date) {np.mean(aucs):.3f}")
