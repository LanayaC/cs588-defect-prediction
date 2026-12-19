"""Does the KIND of a file's recent commits (the LLM's `type` answer, unused so far) add to the six facts?
Dev dates only: train on the oldest dates, score the middle dates, files with recent commits.

Per file and date, over its recent commit items (input_map + answers):
  n_type_fix, n_type_behavior_change, n_type_cleanup, n_type_unclear   counts of the LLM's answer
  share_* = the same divided by the number of items (removes the count effect)
Compared with: the control (six facts), the control + shares, and a placebo that shuffles the shares
within (date, item count), retrained 30 times. Small regularised LightGBM (as in script 14).
Usage: python analysis_2026-12-16/scripts/16_commit_type_mix.py <path to release_2026-12-15>
"""
import sys
import warnings
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
REL = Path(sys.argv[1]) / "labelled_data"
FACTS = ["loc", "methods", "max_ccn", "changes_12m", "authors_12m", "past_fixes"]
KEY = ["project", "date", "group_name", "path", "file_id"]
TYPES = ["fix", "behavior_change", "cleanup", "unclear"]
SHARES = [f"share_{t}" for t in TYPES]
P = dict(objective="binary", learning_rate=0.05, num_leaves=4, min_data_in_leaf=50, lambda_l2=10.0,
         seed=42, deterministic=True, force_row_wise=True, num_threads=1, verbose=-1)
N = 30


def auc(y, s):
    r = pd.Series(s).rank(method="average").to_numpy()
    y = np.asarray(y)
    n1, n0 = y.sum(), len(y) - y.sum()
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def fit_auc(tr, ev, cols):
    m = lgb.train(P, lgb.Dataset(tr[cols].astype(float), tr.label.to_numpy()), 100)
    return auc(ev.label, m.predict(ev[cols].astype(float)))


imap = pd.read_parquet(REL / "llm" / "input_map.parquet")
ans = pd.read_parquet(REL / "llm" / "answers.parquet")
it = imap[imap.kind == "commit"].merge(ans[["input_id", "type"]], on="input_id", how="left")
counts = pd.crosstab([it[k] for k in KEY], it.type).reindex(columns=TYPES, fill_value=0)
counts.columns = [f"n_type_{t}" for t in TYPES]
counts = counts.reset_index()

for p in ["manifoldcf", "cayenne"]:
    s = pd.read_parquet(REL / f"snapshots_{p}.parquet")
    s = s[s.group_name.isin(["oldest", "middle"]) & (s.changes_12m > 0)].copy()
    s["label"] = s.label.astype(int)
    s = s.merge(counts, on=KEY, how="left", validate="1:1")
    n = s[[f"n_type_{t}" for t in TYPES]].sum(axis=1)
    s["n_items"] = n
    for t in TYPES:
        s[f"share_{t}"] = s[f"n_type_{t}"] / n
    tr, ev = s[s.group_name == "oldest"], s[s.group_name == "middle"]
    pos = ev[ev.label == 1]
    print(f"\n=== {p}: files with recent commits, middle {len(ev):,} ({len(pos)} positives)")
    print("  mean share of each type, positives vs all:",
          {t: f"{pos[f'share_{t}'].mean():.2f} vs {ev[f'share_{t}'].mean():.2f}" for t in TYPES})
    res = {"control": fit_auc(tr, ev, FACTS), "+ type shares": fit_auc(tr, ev, FACTS + SHARES),
           "+ type counts": fit_auc(tr, ev, FACTS + [f"n_type_{t}" for t in TYPES])}
    rng = np.random.default_rng(7)
    sh = []
    for _ in range(N):
        def shuffle(d):
            d = d.copy()
            for _, idx in d.groupby(["date", "n_items"]).groups.items():
                d.loc[idx, SHARES] = d.loc[idx, SHARES].to_numpy()[rng.permutation(len(idx))]
            return d
        sh.append(fit_auc(shuffle(tr), shuffle(ev), FACTS + SHARES))
    res["+ shares shuffled in date x count (mean)"] = np.mean(sh)
    res["share of shuffles >= real"] = np.mean(np.array(sh) >= res["+ type shares"])
    for k, v in res.items():
        print(f"  {k:42s} {v:.3f}")
    # within the same number of items: AUC of each share alone, averaged over item counts with both classes
    for t in TYPES:
        a = [auc(g.label, g[f"share_{t}"]) for _, g in ev.groupby("n_items") if 0 < g.label.sum() < len(g)]
        w = [g.label.sum() for _, g in ev.groupby("n_items") if 0 < g.label.sum() < len(g)]
        print(f"  share_{t:16s} AUC within equal item count (weighted by positives): {np.average(a, weights=w):.3f}")
