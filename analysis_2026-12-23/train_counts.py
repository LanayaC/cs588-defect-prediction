"""Training rows of every distinct re-scoring model (history arm, llm row), label_clean.

Usage: .venv/Scripts/python.exe analysis_2026-12-23/train_counts.py
"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "04_eval"), str(ROOT / "03_models"), str(ROOT / "02_llm"), str(ROOT)]
import pandas as pd
import evaluate_final as ef
import study
from dev_data import METHOD_PROJECTS

rows, dev = [], []
for p in METHOD_PROJECTS:
    df, tr_dates, te_dates = ef.frame(p, "label_clean", ["history"])
    hist = (df.n_commit_items > 0) | (df.n_fix_items > 0)
    fix = df.n_fix_items > 0
    tr = df[df.date.isin(tr_dates)]
    h, f = hist[tr.index], fix[tr.index]
    te = df[df.date.isin(te_dates)]
    rows.append(dict(project=p, train_dates=len(tr_dates), first=str(min(tr_dates))[:10], last=str(max(tr_dates))[:10],
                     train_rows=len(tr), train_pos=int(tr.label.sum()), with_hist=int(h.sum()), with_fix=int(f.sum()),
                     es_rows=int((tr.date == max(tr_dates)).sum()), es_pos=int(tr[tr.date == max(tr_dates)].label.sum()),
                     test_dates=len(te_dates), test_rows=len(te), test_pos=int(te.label.sum()),
                     test_hist=int(hist[te.index].sum())))
    # development (rolling): one model per middle date, trained on all earlier dates
    devdf = df[df.date.isin(tr_dates)]
    for d in study.middle_dates(devdf):
        t = devdf[devdf.date < d]
        dev.append(dict(project=p, date=str(d)[:10], n_dates=t.date.nunique(), rows=len(t), pos=int(t.label.sum()),
                        with_hist=int(hist[t.index].sum()), eval_rows=int((devdf.date == d).sum()),
                        eval_pos=int(devdf[devdf.date == d].label.sum())))
t = pd.DataFrame(rows); d = pd.DataFrame(dev)
pd.set_option("display.width", 250)
print(t.to_string(index=False)); print(t[["train_rows", "train_pos", "with_hist", "with_fix", "test_rows", "test_pos", "test_hist"]].sum())
print(d.to_string(index=False))
print(d.groupby("project").agg(models=("date", "size"), rows_min=("rows", "min"), rows_max=("rows", "max"),
                               pos_min=("pos", "min"), pos_max=("pos", "max"), eval_with_pos=("eval_pos", lambda x: (x > 0).sum())))
print("dev models:", len(d), " with positives at eval date:", (d.eval_pos > 0).sum())
