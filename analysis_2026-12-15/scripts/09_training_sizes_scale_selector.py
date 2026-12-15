"""Training set sizes, the scale gap between base score and re-score, selector input correlations and non-zero selector targets.
Run with the repository virtual environment: .venv/bin/python analysis_2026-12-15/scripts/09_training_sizes_scale_selector.py"""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]          # repository root
OUTC = ROOT / "analysis_2026-12-15" / "outcomes"
os.chdir(ROOT); sys.path[:0] = [str(ROOT / "04_eval"), str(ROOT / "03_models")]
import json
import numpy as np, pandas as pd
import final_test as ft, selector as sel
pd.set_option("display.width", 250)
print("== training sets for the final test (oldest + middle dates)")
for p in ft.PROJECTS:
    df = ft.load(p); tr = df[df.group_name != "newest"]
    print(f"{p}: base model: {len(tr)} files, {tr.label.sum()} positives ({tr.label.mean():.3f})")
    for k, nc in (("commit", "n_commit_items"), ("fix", "n_fix_items")):
        e = tr[tr[nc] > 0]
        print(f"   {k} re-scoring model and its control: {len(e)} files ({len(e)/len(tr):.0%}), {e.label.sum()} positives ({e.label.mean():.3f})")
print("\n== scale: base score vs raw re-score on the same files")
for p in ft.PROJECTS:
    df = ft.load(p); tr = df[df.group_name != "newest"]
    models = {(k, v): ft.train_rescore(tr, k, v) for k in ft.KINDS for v in ("p", "ctrl")}
    bm = ft.train_base(tr)
    te = df[df.group_name == "newest"].copy(); te["base"] = bm.predict_proba(te[ft.FACTS])[:, 1]
    te = ft.rescore(te.reset_index(drop=True), models)
    ro = pd.read_parquet(f"outputs/03_models/rolling_scores_{p}.parquet")
    for name, x in (("development dates (rolling)", ro), ("final test dates", te)):
        for k in ("commit", "fix"):
            e = x[x[f"rescore_{k}"].notna()]
            ratio = (e[f"rescore_{k}"] / e.base)
            print(f"{p:10s} {name:28s} {k:6s} files {len(e):5d} | mean base {e.base.mean():.3f} mean re-score {e[f'rescore_{k}'].mean():.3f} "
                  f"mean control {e[f'rescore_{k}_ctrl'].mean():.3f} | true positive rate {e.label.mean():.3f} | median re-score/base {ratio.median():.2f} | "
                  f"files whose re-score < base {np.mean(e[f'rescore_{k}'] < e.base):.0%}")
print("\n== selector inputs: correlations above 0.6 (development dates)")
for p in ft.PROJECTS:
    b = sel.build(p, "quantile")
    inputs = json.loads(open(f"saved_models/selector_quantile_commit_{p}.json").read())["inputs"]
    c = b[inputs].corr(method="spearman")
    pairs = [(a, bb, round(c.loc[a, bb], 2)) for i, a in enumerate(inputs) for bb in inputs[i + 1:] if abs(c.loc[a, bb]) > 0.6]
    print(p, "files", len(b), pairs)
    for t in [c for c in b.columns if c.startswith("target")]:
        v = b[t].dropna()          # files without that history have no target
        print(f"    {t}: files with that history {len(v)}, non-zero {int((v != 0).sum())} "
              f"(positive {int((v > 0).sum())}, negative {int((v < 0).sum())})")
