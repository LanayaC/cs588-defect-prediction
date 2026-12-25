"""Files of each item case at commons-net 2015-07-01 (dev): facts, base vs llm rank.

Usage: .venv/Scripts/python.exe analysis_2026-12-23/cases.py
"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "04_eval"), str(ROOT / "03_models"), str(ROOT / "02_llm"), str(ROOT)]
import numpy as np, pandas as pd
import evaluate_final as ef, harness
from arm_controls import methods, ARMS
from dev_data import METHOD_PROJECTS
P, D = "commons-net", pd.Timestamp("2015-07-01")
df, trd, ted = ef.frame(P, "label_clean", ["history"])
dev = df[df.date.isin(trd)].reset_index(drop=True)
ms = [m for m in methods("history", "small", "eq1") if m.name in ("base", "llm")]
met, found, fixes, sc = harness.evaluate(dev, ms, [D], keep_scores=True)
w = sc.pivot_table(index="path", columns="method", values=["score", "key"])
day = dev[dev.date == D].set_index("path")
for m in ("base", "llm"):
    day[f"rank_{m}"] = w[("key", m)].rank(ascending=False, method="first").astype(int)
    day[f"score_{m}"] = w[("score", m)]
day["case"] = np.select([(day.n_commit_items > 0) & (day.n_fix_items > 0), day.n_commit_items > 0, day.n_fix_items > 0],
                        ["both", "commits only", "fixes only"], "none")
print(day.case.value_counts())
cols = ["case", "loc", "methods", "max_ccn", "changes_12m", "authors_12m", "past_fixes", "n_commit_items", "n_fix_items",
        "llm_type_share_fix", "llm_type_share_cleanup", "llm_type_share_behavior_change", "llm_high_risk_kind_any",
        "llm_cause_unclear_any", "llm_partial_fix_any", "label", "rank_base", "rank_llm", "score_base", "score_llm"]
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 40); pd.set_option("display.max_colwidth", 70)
for c, g in day.groupby("case"):
    print("\n==", c); print(g.sort_values("rank_base")[cols].head(12).round(3).to_string())
# overall case shares across all project rows
allc = []
for p in METHOD_PROJECTS:
    f, _, _ = ef.frame(p, "label_clean", ["history"])
    allc.append(pd.DataFrame({"c": (f.n_commit_items > 0).astype(int) * 2 + (f.n_fix_items > 0).astype(int), "label": f.label}))
a = pd.concat(allc)
print(a.groupby("c").agg(n=("label", "size"), pos=("label", "sum"), rate=("label", "mean")), len(a))
