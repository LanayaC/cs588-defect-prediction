"""Does fix recency (the "cache" idea of Kim et al., ICSE 2007) add to the six facts? Dev dates only.

New inputs for file f on date d, from the labels of the two previous dates, which are known on d
(their 6-month windows end on or before d):
  fixed_last_6m   label of f's lineage (`group`) on the previous date  = a validated fix in [d - 6m, d)
  fixes_last_12m  sum of its labels on the two previous dates           = half-years with a fix in [d - 12m, d)
Train on the oldest dates (except the first, which has no previous date), score the middle dates.
Report AUC and recall at 20% of lines (Eq. 1 and score per line; read until the next file would pass
20% of the date's lines, ties to the smaller file), mean over middle dates.
Usage: python analysis_2026-12-16/scripts/15_fix_recency_signal.py <path to release_2026-12-15>
"""
import sys
import warnings
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
REL = Path(sys.argv[1])
FACTS = ["loc", "methods", "max_ccn", "changes_12m", "authors_12m", "past_fixes"]
NEW = ["fixed_last_6m", "fixes_last_12m"]
COMMON = dict(objective="binary", learning_rate=0.05, seed=42, deterministic=True, force_row_wise=True,
              num_threads=1, verbose=-1)
MODELS = {"team": (dict(COMMON, num_leaves=31, min_data_in_leaf=20), 200),
          "small": (dict(COMMON, num_leaves=4, min_data_in_leaf=50, lambda_l2=10.0), 100)}


def auc(y, s):
    r = pd.Series(s).rank(method="average").to_numpy()
    y = np.asarray(y)
    n1, n0 = y.sum(), len(y) - y.sum()
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0) if n1 and n0 else np.nan


def recall20(day, key):
    o = day.assign(k=key).sort_values(["k", "loc", "path"], ascending=[False, True, True])
    n = np.searchsorted(np.cumsum(o["loc"].to_numpy()) > 0.2 * o["loc"].sum(), True)
    return o.label.to_numpy()[:n].sum() / day.label.sum() if day.label.sum() else np.nan


def add_recency(s):
    dates = sorted(s.date.unique())
    prev = dict(zip(dates[1:], dates[:-1]))
    lab = s.groupby(["date", "group"]).label.max()
    def at(d, g):
        return lab.get((d, g), 0) if d is not None else 0
    p1 = [prev.get(d) for d in s.date]
    p2 = [prev.get(x) if x is not None else None for x in p1]
    s["fixed_last_6m"] = [at(d, g) for d, g in zip(p1, s.group)]
    s["fixes_last_12m"] = s.fixed_last_6m + np.array([at(d, g) for d, g in zip(p2, s.group)])
    return s[s.date != dates[0]]


for p in ["manifoldcf", "cayenne"]:
    s = pd.read_parquet(REL / "labelled_data" / f"snapshots_{p}.parquet")
    s = s[s.group_name.isin(["oldest", "middle"])].copy()
    s["label"] = s.label.astype(int)
    s = add_recency(s)
    tr, ev = s[s.group_name == "oldest"], s[s.group_name == "middle"]
    pos = ev[ev.label == 1]
    print(f"\n=== {p}: middle {len(ev):,} file-dates, {len(pos)} positives; "
          f"positives fixed in the previous 6 months {pos.fixed_last_6m.mean():.0%} "
          f"(all files {ev.fixed_last_6m.mean():.1%}); positives with past_fixes > 0 {(pos.past_fixes > 0).mean():.0%}")
    rows = []
    for name, (params, rounds) in MODELS.items():
        for feats, label in ((FACTS, "six facts"), (FACTS + NEW, "six facts + recency")):
            m = lgb.train(params, lgb.Dataset(tr[feats].astype(float), tr.label.to_numpy()), rounds)
            e = ev.assign(score=m.predict(ev[feats].astype(float)))
            pct = e.groupby("date")["loc"].rank(method="max", pct=True)
            e = e.assign(eq1=e.score / (1 + pct), per_line=e.score / e["loc"].clip(lower=1))
            per = e.groupby("date").apply(lambda d: pd.Series({
                "auc": auc(d.label, d.score), "recall_eq1": recall20(d, d.eq1), "recall_per_line": recall20(d, d.per_line)}))
            rows.append({"model": name, "inputs": label, "AUC (pooled)": auc(e.label, e.score),
                         "recall@20% Eq.1": per.recall_eq1.mean(), "recall@20% per line": per.recall_per_line.mean()})
    # the recency rule alone, no model: fixes_last_12m, then past_fixes, per line
    key = ev.fixes_last_12m * 1000 + ev.past_fixes
    per = ev.assign(k=key / ev["loc"].clip(lower=1)).groupby("date").apply(lambda d: recall20(d, d.k))
    rows.append({"model": "rule", "inputs": "fixes_last_12m, then past_fixes, per line",
                 "AUC (pooled)": auc(ev.label, key), "recall@20% Eq.1": np.nan, "recall@20% per line": per.mean()})
    print(pd.DataFrame(rows).round(3).to_string(index=False))
