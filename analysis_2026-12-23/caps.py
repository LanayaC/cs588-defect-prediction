"""How often the item caps (10 recent commits, 5 past fixes) cut a file's history.

Usage: .venv/Scripts/python.exe analysis_2026-12-23/caps.py
"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "04_eval"), str(ROOT / "03_models"), str(ROOT / "02_llm"), str(ROOT)]
import pandas as pd
import evaluate_final as ef
from dev_data import METHOD_PROJECTS
fr = []
for p in METHOD_PROJECTS:
    df, trd, ted = ef.frame(p, "label_clean", ["history"])
    df["split"] = df.date.isin(ted).map({True: "test", False: "dev"})
    fr.append(df)
a = pd.concat(fr, ignore_index=True)
print("max items listed:", a.n_commit_items.max(), a.n_fix_items.max())
c = a.changes_12m > 10; f = a.past_fixes > 5
a["case"] = (c.astype(int) * 2 + f.astype(int)).map({0: "neither", 1: ">5 fixes only", 2: ">10 commits only", 3: "both"})
g = a.groupby("case").agg(file_dates=("label", "size"), files=("path", "nunique"), fixed_later=("label", "sum"), rate=("label", "mean"))
g["share"] = g.file_dates / len(a)
print(g.round(4).to_string()); print("total", len(a))
print(a[c].groupby("split").size(), a[f].groupby("split").size(), a[c & f].groupby("split").size())
print("\nby project (both caps cut):"); print(a[c & f].groupby("project").agg(file_dates=("label", "size"), files=("path", "nunique")).to_string())
# consistency: when changes_12m <= 10, does n_commit_items equal changes_12m? when past_fixes <= 5, n_fix_items == past_fixes?
print("\ncommit items == changes_12m when <= 10:", (a.loc[~c, "n_commit_items"] == a.loc[~c, "changes_12m"]).mean())
print("commit items == 10 when changes_12m > 10:", (a.loc[c, "n_commit_items"] == 10).mean())
print("fix items == past_fixes when <= 5:", (a.loc[~f, "n_fix_items"] == a.loc[~f, "past_fixes"]).mean())
print("fix items == 5 when past_fixes > 5:", (a.loc[f, "n_fix_items"] == 5).mean())
print("\nlargest:"); print(a[c & f].sort_values(["changes_12m", "past_fixes"], ascending=False)[["project", "date", "path", "changes_12m", "past_fixes", "n_commit_items", "n_fix_items", "label"]].head(8).to_string(index=False))
