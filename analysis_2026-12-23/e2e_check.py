"""Recompute the end-to-end slide: IMAPSClient.java, commons-net, 2015-07-01, base vs llm.

Usage: .venv/Scripts/python.exe analysis_2026-12-23/e2e_check.py
"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "04_eval"), str(ROOT / "03_models"), str(ROOT / "02_llm"), str(ROOT)]
import numpy as np, pandas as pd
import evaluate_final as ef, harness
from arm_controls import methods
P, D, F = "commons-net", pd.Timestamp("2015-07-01"), "src/main/java/org/apache/commons/net/imap/IMAPSClient.java"
df, trd, ted = ef.frame(P, "label_clean", ["history"])
dev = df[df.date.isin(trd)].reset_index(drop=True)
ms = [m for m in methods("history", "small", "eq1") if m.name in ("base", "llm")]
met, found, fixes, sc = harness.evaluate(dev, ms, [D], keep_scores=True)
print(met[["method", "recall_20"]].to_string(index=False))
day = dev[dev.date == D]
print("files", len(day), "lines", int(day["loc"].sum()), "positives", int(day.label.sum()))
for m in ("base", "llm"):
    x = sc[sc.method == m].sort_values("key", ascending=False, kind="mergesort").reset_index(drop=True)
    x["cum"] = x["loc"].cumsum() / x["loc"].sum()
    i = x.index[x.path == F][0]
    r = x.loc[i]
    ties = int((x.key == r.key).sum())
    before = x.loc[:i - 1, "loc"].sum() / x["loc"].sum() if i else 0
    print(f"{m}: score {r.score:.4f} key {r.key:.4f} rank {i + 1} (ties at key: {ties}) lines read before {before:.3f}, incl. {r.cum:.3f}")
    inside = x[x.cum <= 0.2]
    print(f"   files inside 20%: {len(inside)}, positives inside: {int(inside.label.sum())}")
