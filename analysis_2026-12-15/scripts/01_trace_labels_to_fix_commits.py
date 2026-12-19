"""Trace every buggy file of manifoldcf 2017-07-01 (final test) back to the validated fix commit that labelled it.
Run with the repository virtual environment: .venv/bin/python analysis_2026-12-15/scripts/01_trace_labels_to_fix_commits.py"""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]          # repository root
OUTC = ROOT / "analysis_2026-12-15" / "outcomes"
os.chdir(ROOT); sys.path[:0] = [str(ROOT / "04_eval"), str(ROOT / "03_models")]
import pandas as pd
c = pd.read_parquet("data/export/commits.parquet"); fa = pd.read_parquet("data/export/file_actions.parquet")
iss = pd.read_parquet("data/export/issues.parquet")
print(list(iss.columns)[:8])
lab = pd.read_parquet("data/processed/final_labels_manifoldcf.parquet")
d = pd.Timestamp("2017-07-01"); end = d + pd.DateOffset(months=6)
fx = c[(c.project == "manifoldcf") & c.on_main & ~c.is_merge & c.validated_bugfix.fillna(False).astype(bool)
       & (c.committer_date >= d) & (c.committer_date < end)]
pos = lab[(lab.date == d) & (lab.label == 1)]
j = fa.merge(fx, on=["project", "commit_id"]).merge(pos[["file_id", "path"]], on="file_id")
key = iss.set_index("issue_id").external_id if "issue_id" in iss and "external_id" in iss else None
for _, r in j.drop_duplicates("file_id").head(6).iterrows():
    ids = list(r.fixed_issue_ids) if r.fixed_issue_ids is not None else []
    keys = [key.get(i, i) for i in ids] if key is not None else ids
    print(f"- {r.path.split('/')[-1]}  <- {r.hash[:10]} {r.committer_date.date()} '{r.message.splitlines()[0][:60]}' issues {keys}")
print("positives with a matching fix commit (no rename needed):", j.file_id.nunique(), "of", len(pos))
