"""Commit-type mix (script 16): LLM answer vs a keyword rule, AUC and recall at 20% of lines. Dev dates only.

Per file and date, counts over its recent commit items: fix / behavior_change / cleanup / unclear (LLM `type`)
or the same four from keyword rules on the masked commit message (KW below, first rule that matches wins,
in the order cleanup, fix, behavior_change; else unclear). Also "essential changes" = commits not typed
cleanup. Small regularised LightGBM on all files of the date (files with no recent commit get zeros),
train on the oldest dates, score the middle dates. Recall at 20% of lines: score per line and Eq. 1,
read until the next file would pass 20% of the date's lines; mean over middle dates.
Usage: python analysis_2026-12-16/scripts/17_commit_type_vs_keywords.py <path to release_2026-12-15>
"""
import re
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
KW = {
    "cleanup": r"\b(refactor\w*|clean\s?up|cleanup|renam\w*|reformat\w*|format\w*|javadoc\w*|comments?|"
               r"typo\w*|licen[cs]e\w*|headers?|unused|deprecat\w*|imports?|whitespace|checkstyle|"
               r"generics?|@author|tidy|cosmetic|moved?|moving)\b",
    "fix": r"\b(fix\w*|bug\w*|error\w*|crash\w*|npe|exception\w*|fail\w*|broken|wrong|incorrect|leak\w*|"
           r"problem\w*|issue)\b",
    "behavior_change": r"\b(add\w*|new|support\w*|implement\w*|feature\w*|allow\w*|enable\w*|introduc\w*|"
                       r"improv\w*|option\w*|enhance\w*)\b",
}
P = dict(objective="binary", learning_rate=0.05, num_leaves=4, min_data_in_leaf=50, lambda_l2=10.0,
         seed=42, deterministic=True, force_row_wise=True, num_threads=1, verbose=-1)


def kw_type(text):
    msg = text.split("\n", 1)[-1].lower()
    for t, rx in KW.items():
        if re.search(rx, msg):
            return t
    return "unclear"


def auc(y, s):
    r = pd.Series(s).rank(method="average").to_numpy()
    y = np.asarray(y)
    n1, n0 = y.sum(), len(y) - y.sum()
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def recall20(d, key):
    o = d.assign(k=key).sort_values(["k", "loc", "path"], ascending=[False, True, True])
    n = np.searchsorted(np.cumsum(o["loc"].to_numpy()) > 0.2 * o["loc"].sum(), True)
    return o.label.to_numpy()[:n].sum() / d.label.sum()


imap = pd.read_parquet(REL / "llm" / "input_map.parquet")
ans = pd.read_parquet(REL / "llm" / "answers.parquet")
inp = pd.read_parquet(REL / "llm" / "inputs.parquet")
it = imap[imap.kind == "commit"].merge(ans[["input_id", "type"]], on="input_id").merge(
    inp[["input_id", "text"]], on="input_id")
it["kw"] = it.text.map(kw_type)
print("agreement LLM type vs keyword type, per commit input:",
      f"{(it.drop_duplicates('input_id').pipe(lambda x: (x.type == x.kw).mean())):.0%}")
tabs = {}
for src in ("type", "kw"):
    c = pd.crosstab([it[k] for k in KEY], it[src]).reindex(columns=TYPES, fill_value=0)
    c.columns = [f"{src}_{t}" for t in TYPES]
    tabs[src] = c.reset_index()

for p in ["manifoldcf", "cayenne"]:
    s = pd.read_parquet(REL / f"snapshots_{p}.parquet")
    s = s[s.group_name.isin(["oldest", "middle"])].copy()
    s["label"] = s.label.astype(int)
    for src in ("type", "kw"):
        s = s.merge(tabs[src], on=KEY, how="left", validate="1:1")
        s[[f"{src}_{t}" for t in TYPES]] = s[[f"{src}_{t}" for t in TYPES]].fillna(0)
        s[f"{src}_essential"] = s[[f"{src}_{t}" for t in TYPES if t != "cleanup"]].sum(axis=1)
    tr, ev = s[s.group_name == "oldest"], s[s.group_name == "middle"]
    sets = {"six facts": FACTS,
            "+ LLM type counts": FACTS + [f"type_{t}" for t in TYPES],
            "+ keyword type counts": FACTS + [f"kw_{t}" for t in TYPES],
            "+ LLM essential changes": FACTS + ["type_essential"],
            "+ keyword essential changes": FACTS + ["kw_essential"]}
    rows = []
    for name, cols in sets.items():
        m = lgb.train(P, lgb.Dataset(tr[cols].astype(float), tr.label.to_numpy()), 100)
        e = ev.assign(score=m.predict(ev[cols].astype(float)))
        pct = e.groupby("date")["loc"].rank(method="max", pct=True)
        e = e.assign(eq1=e.score / (1 + pct), per_line=e.score / e["loc"].clip(lower=1))
        g = e.groupby("date")
        rows.append({"inputs": name, "AUC": auc(e.label, e.score),
                     "recall@20% per line": g.apply(lambda d: recall20(d, d.per_line)).mean(),
                     "recall@20% Eq.1": g.apply(lambda d: recall20(d, d.eq1)).mean(),
                     "found (per line)": int(g.apply(lambda d: recall20(d, d.per_line) * d.label.sum()).sum())})
    print(f"\n=== {p}: middle {len(ev):,} files, {ev.label.sum()} positives, {ev.date.nunique()} dates")
    print(pd.DataFrame(rows).round(3).to_string(index=False))
