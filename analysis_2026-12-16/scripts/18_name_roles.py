"""Design-pattern / role hints from class NAMES only (no code). Dev dates only.

Role of a file = the first rule below that matches its class name (the file name without .java):
GoF-style pattern names (Factory, Builder, Adapter, Proxy, Visitor, Listener/Observer, Strategy,
Decorator, Command, Handler, Wrapper, Delegate), plus common Java roles (Abstract*, *Impl, *Exception,
*Util(s)/*Helper, *Manager, *Service, *Connector, *Config*). Then:
  1. positive rate per role on the oldest dates and the middle dates (is any role consistently risky?);
  2. small regularised LightGBM: six facts vs six facts + role one-hot, AUC and recall at 20% of
     lines (score per line), train on the oldest dates, score the middle dates.
Usage: python analysis_2026-12-16/scripts/18_name_roles.py <path to release_2026-12-15>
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
ROLES = [  # (role, regex on the class name), first match wins
    ("factory", r"Factory"), ("builder", r"Builder"), ("adapter", r"Adapter"), ("proxy", r"Proxy"),
    ("visitor", r"Visitor"), ("listener_observer", r"(Listener|Observer)$"), ("strategy", r"Strategy"),
    ("decorator_wrapper", r"(Decorator|Wrapper)"), ("command_action", r"(Command|Action)$"),
    ("handler", r"Handler"), ("delegate", r"Delegate"), ("exception", r"(Exception|Error)$"),
    ("abstract", r"^Abstract"), ("impl", r"Impl$"), ("util_helper", r"(Utils?|Helper|Tools?)$"),
    ("manager", r"Manager$"), ("service", r"Service$"), ("connector", r"Connector$"),
    ("config", r"(Config|Configuration|Settings|Options)"),
]
P = dict(objective="binary", learning_rate=0.05, num_leaves=4, min_data_in_leaf=50, lambda_l2=10.0,
         seed=42, deterministic=True, force_row_wise=True, num_threads=1, verbose=-1)


def role(path):
    name = path.rsplit("/", 1)[-1].removesuffix(".java")
    return next((r for r, rx in ROLES if re.search(rx, name)), "other")


def auc(y, s):
    r = pd.Series(s).rank(method="average").to_numpy()
    y = np.asarray(y)
    n1, n0 = y.sum(), len(y) - y.sum()
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def recall20(d, key):
    o = d.assign(k=key).sort_values(["k", "loc", "path"], ascending=[False, True, True])
    n = np.searchsorted(np.cumsum(o["loc"].to_numpy()) > 0.2 * o["loc"].sum(), True)
    return o.label.to_numpy()[:n].sum() / d.label.sum()


for p in ["manifoldcf", "cayenne"]:
    s = pd.read_parquet(REL / f"snapshots_{p}.parquet")
    s = s[s.group_name.isin(["oldest", "middle"])].copy()
    s["label"] = s.label.astype(int)
    s["role"] = s.path.map(role)
    t = s.pivot_table(index="role", columns="group_name", values="label", aggfunc=["size", "mean"])
    t.columns = [f"{a}_{b}" for a, b in t.columns]
    t = t.rename(columns={"size_oldest": "rows_old", "size_middle": "rows_mid",
                          "mean_oldest": "rate_old", "mean_middle": "rate_mid"})
    print(f"\n=== {p}: base rate oldest {s[s.group_name == 'oldest'].label.mean():.3f}, "
          f"middle {s[s.group_name == 'middle'].label.mean():.3f}")
    print(t[["rows_old", "rate_old", "rows_mid", "rate_mid"]].sort_values("rows_old", ascending=False)
          .round(3).to_string())
    oh = pd.get_dummies(s.role, prefix="role").astype(float)
    s = pd.concat([s, oh], axis=1)
    tr, ev = s[s.group_name == "oldest"], s[s.group_name == "middle"]
    for name, cols in (("six facts", FACTS), ("+ name roles", FACTS + list(oh.columns))):
        m = lgb.train(P, lgb.Dataset(tr[cols].astype(float), tr.label.to_numpy()), 100)
        e = ev.assign(score=m.predict(ev[cols].astype(float)))
        e = e.assign(per_line=e.score / e["loc"].clip(lower=1))
        g = e.groupby("date")
        found = int(g.apply(lambda d: recall20(d, d.per_line) * d.label.sum()).sum())
        print(f"  {name:14s} AUC {auc(e.label, e.score):.3f}  recall@20% per line "
              f"{g.apply(lambda d: recall20(d, d.per_line)).mean():.3f}  found {found} of {int(ev.label.sum())}")
