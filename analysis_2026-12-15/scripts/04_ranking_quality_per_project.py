"""Ranking quality (area under the curve) of base, re-score and control per project, development and final test dates, with paired bootstrap intervals.
Run with the repository virtual environment: .venv/bin/python analysis_2026-12-15/scripts/04_ranking_quality_per_project.py"""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]          # repository root
OUTC = ROOT / "analysis_2026-12-15" / "outcomes"
os.chdir(ROOT); sys.path[:0] = [str(ROOT / "04_eval"), str(ROOT / "03_models")]
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
import final_test as ft, seeds
pd.set_option("display.width", 250)
def auc(y, s): return roc_auc_score(y, s) if 0 < y.sum() < len(y) else np.nan
def frames():
    for p in ft.PROJECTS:
        df = ft.load(p); tr = df[df.group_name != "newest"]
        models = {(k, v): ft.train_rescore(tr, k, v) for k in ft.KINDS for v in ("p", "ctrl")}
        bm = ft.train_base(tr); parts = []
        for d in sorted(df[df.group_name == "newest"].date.unique()):
            x = df[df.date == d].reset_index(drop=True); x["base"] = bm.predict_proba(x[ft.FACTS])[:, 1]
            parts.append(ft.rescore(x, models))
        yield p, "test (newest 3 dates)", pd.concat(parts)
        yield p, "dev (middle dates, rolling)", pd.read_parquet(f"outputs/03_models/rolling_scores_{p}.parquet")
rows = []
rng = np.random.default_rng(seeds.BOOTSTRAP)
for p, split, x in frames():
    for k, nc in (("commit", "n_commit_items"), ("fix", "n_fix_items")):
        e = x[x[nc] > 0]
        cols = {"base": "base", "LLM": f"rescore_{k}", "control": f"rescore_{k}_ctrl"}
        days = [(g.label.to_numpy(), {c: g[v].to_numpy() for c, v in cols.items()}) for _, g in e.groupby("date")]
        est = {c: np.nanmean([auc(y, s[c]) for y, s in days]) for c in cols}
        boot = {c: [] for c in cols}
        for _ in range(1000):
            res = {c: [] for c in cols}
            for y, s in days:
                i = rng.integers(0, len(y), len(y))
                for c in cols: res[c].append(auc(y[i], s[c][i]))
            for c in cols: boot[c].append(np.nanmean(res[c]))
        b = {c: np.array(v) for c, v in boot.items()}
        ci = lambda a, c: f"{est[a]-est[c]:+.3f} [{np.percentile(b[a]-b[c],2.5):+.3f}, {np.percentile(b[a]-b[c],97.5):+.3f}]"
        rows.append({"project": p, "dates": split, "history": k, "files": len(e), "positives": int(e.label.sum()),
                     "base": round(est["base"], 3), "LLM": round(est["LLM"], 3), "control": round(est["control"], 3),
                     "LLM - base": ci("LLM", "base"), "LLM - control": ci("LLM", "control")})
print(pd.DataFrame(rows).to_string(index=False))
