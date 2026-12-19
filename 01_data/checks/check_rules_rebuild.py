"""Two checks of the rebuild with rules 1-3 (data/processed):

1. Row for row against the test output: before the rules went into the code, a one-off test build ran
   the unchanged old build with the three rules patched in (not in git). Its output is kept locally in
   data/rules_test_output/all. Every row and every column must be equal.
2. Determinism: a second full rebuild with a different PYTHONHASHSEED (data/check_rules_run2).
   Every snapshot must be equal in every column; the build logs must be byte-identical.

Usage: python 01_data/checks/check_rules_rebuild.py
Output: 01_data/checks/output/check_rules_rebuild.txt. Read-only.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).parent / "output"
NEW = ROOT / "data" / "processed"
TEST = ROOT / "data" / "rules_test_output" / "all"
RUN2 = ROOT / "data" / "check_rules_run2"
PROJECTS21 = ["ant-ivy", "commons-math", "wss4j", "commons-vfs", "commons-configuration", "opennlp",
              "santuario-java", "commons-compress", "commons-net", "commons-jcs", "giraph", "parquet-mr",
              "commons-collections", "commons-bcel", "commons-io", "gora", "commons-scxml",
              "commons-validator", "commons-digester", "manifoldcf", "cayenne"]
LISTS = ("llm_fix_commits", "llm_recent_commits")


def frame_diff(a, b):
    """{column: rows that differ}; {'shape': ...} if the frames cannot be compared."""
    if a.shape != b.shape or list(a.columns) != list(b.columns):
        return {"shape/columns": f"{a.shape} {list(a.columns)} vs {b.shape} {list(b.columns)}"}
    out = {}
    for c in a.columns:
        if c in LISTS:
            d = a[c].apply(list) != b[c].apply(list)
        else:
            d = ~((a[c] == b[c]).fillna(False) | (a[c].isna() & b[c].isna()))
        if d.any():
            out[c] = int(d.sum())
    if not out and not (a.dtypes == b.dtypes).all():
        out["dtypes"] = str(a.dtypes[a.dtypes != b.dtypes].to_dict())
    return out


lines, ok_test, ok_run2 = [], True, True
lines.append(f"{'project':<22} {'rows':>7}  vs test output            vs second rebuild")
for p in PROJECTS21:
    new = pd.read_parquet(NEW / f"snapshots_{p}.parquet")
    t = frame_diff(new, pd.read_parquet(TEST / f"snapshots_{p}.parquet"))
    r = frame_diff(new, pd.read_parquet(RUN2 / f"snapshots_{p}.parquet"))
    for f in (f"build_log_{p}.json", f"build_log_{p}_dates.csv"):
        if (NEW / f).read_bytes() != (RUN2 / f).read_bytes():
            r[f] = "differs"
    ok_test &= not t
    ok_run2 &= not r
    lines.append(f"{p:<22} {len(new):>7}  {'identical' if not t else t!s:<25} {'identical' if not r else r!s}")
lines += ["", f"Row-for-row vs test output: {'ALL IDENTICAL' if ok_test else 'DIFFERENCES (see above)'}",
          f"Second rebuild (different PYTHONHASHSEED): {'ALL IDENTICAL' if ok_run2 else 'DIFFERENCES (see above)'}"]
text = "\n".join(lines)
print(text)
OUT.mkdir(exist_ok=True)
(OUT / "check_rules_rebuild.txt").write_text(text + "\n", encoding="utf-8")
