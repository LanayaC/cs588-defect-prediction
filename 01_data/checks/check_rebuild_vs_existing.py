"""Check: does the hand-labelled-data build reproduce the existing manifoldcf / cayenne data?

Compares every column of the existing snapshots (main project folder, built on İlayda's
data-analysis branch) with this branch's rebuild. The only expected differences:
  - two new columns, label_clean and label_clean_checked
  - `group` where two earlier names were first seen on the same date (old code picked one at random)
Also compares two rebuilds made with different PYTHONHASHSEED (must be fully identical).

Usage: python 01_data/checks/check_rebuild_vs_existing.py <old_dir> <run1_dir> <run2_dir>
Read-only.
"""
import sys
from pathlib import Path

import pandas as pd

ADDED = ["label_clean", "label_clean_checked", "label_fix_commits", "label_clean_fix_commits"]  # last two: methodology-v2
LISTS = ("llm_fix_commits", "llm_recent_commits")


def col_diff(a, b, c):
    if c in LISTS:
        return ~(a.apply(list) == b.apply(list))
    return ~((a == b) | (a.isna() & b.isna()))


def compare(x, y, name_x, name_y, project):
    print(f"\n[{project}] {name_x} {x.shape} vs {name_y} {y.shape}")
    cols_x = [c for c in x.columns if c not in ADDED]
    cols_y = [c for c in y.columns if c not in ADDED]
    print("  extra columns:", [c for c in y.columns if c not in x.columns],
          "| missing:", [c for c in x.columns if c not in y.columns],
          "| same order (ignoring added):", cols_x == cols_y)
    if len(x) != len(y) or cols_x != cols_y:
        print("  RESULT: MISMATCH (shape/columns)")
        return {"all": False}
    res = {}
    for c in [c for c in x.columns if c in y.columns]:
        d = col_diff(x[c], y[c], c)
        res[c] = int(d.sum())
        if d.any():
            print(f"  DIFF {c}: {int(d.sum())} rows")
            show = pd.DataFrame({"date": x.loc[d, "date"].dt.date, "path": x.loc[d, "path"].str[-70:],
                                 name_x: x.loc[d, c].astype(str), name_y: y.loc[d, c].astype(str)})
            print(show.to_string(index=False))
    bad = {c: n for c, n in res.items() if n}
    print("  columns that differ:", bad or "none")
    return bad


old_dir, r1, r2 = map(Path, sys.argv[1:4])
summary = {}
for p in ["manifoldcf", "cayenne"]:
    old = pd.read_parquet(old_dir / f"snapshots_{p}.parquet")
    a = pd.read_parquet(r1 / f"snapshots_{p}.parquet")
    b = pd.read_parquet(r2 / f"snapshots_{p}.parquet")
    d_runs = compare(a, b, "run1", "run2", p)
    d_old = compare(old, a, "existing", "run1", p)
    print(f"  label positives: existing {int(old.label.sum())}, rebuild {int(a.label.sum())}; "
          f"label_clean {int(a.label_clean.sum())}; label_clean_checked False {int((a.label_clean_checked == False).sum())}")  # noqa: E712
    summary[p] = (d_runs, d_old)

print("\nSUMMARY")
for p, (d_runs, d_old) in summary.items():
    print(f"  {p}: run1 vs run2 differ in {d_runs or 'nothing'} | existing vs rebuild differ in {d_old or 'nothing'}")
