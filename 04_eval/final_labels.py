"""Labels for the newest 3 dates (final test), opened early on 2026-12-15 at the user's request.

Same rule as 01_data/build_snapshots.py: label = 1 if the file, or a file it is renamed into
inside [d, d + 6 months), gets a validated bug-fix commit (main branch, no merges) in that window.

Difference: build_snapshots.py also uses renames detected by git (`git log -M`); the git repos
are not on this machine, so only SmartSHARK's rename records (file_actions mode R) are used here.
The same code is run on the oldest and middle dates and compared with the stored labels, to
measure what that difference costs.

Output (git-ignored): data/processed/final_labels_<project>.parquet
Usage: .venv/bin/python 04_eval/final_labels.py
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "01_data" / "eda"))
from common import PROJECTS  # noqa: E402

EXPORT = ROOT / "data" / "export"
PROCESSED = ROOT / "data" / "processed"


def walk(start, edges, ok_time, present):          # as build_snapshots.walk
    seen, stack = {start}, [start]
    while stack:
        x = stack.pop()
        for y, t in edges.get(x, ()):
            if ok_time(t) and y not in seen and y not in present:
                seen.add(y)
                stack.append(y)
    return seen


def inputs(project):
    c = pd.read_parquet(EXPORT / "commits.parquet")
    c = c[(c.project == project) & c.on_main & ~c.is_merge]
    commits = c.rename(columns={"committer_date": "date", "validated_bugfix": "is_fix"})[
        ["commit_id", "date", "is_fix"]]
    commits["is_fix"] = commits.is_fix.fillna(False).astype(bool)
    fa = pd.read_parquet(EXPORT / "file_actions.parquet")
    fa = fa[fa.project == project]
    files = pd.read_parquet(EXPORT / "files.parquet")
    files = files[files.project == project]
    return commits, fa, files


def forward_edges(fa, commits, files):              # as build_snapshots.rename_edges, SmartSHARK only
    r = fa[(fa["mode"] == "R") & fa["old_file_id"].notna()][["commit_id", "old_file_id", "file_id"]]
    r = r.drop_duplicates(["old_file_id", "file_id"]).merge(commits[["commit_id", "date"]], on="commit_id")
    r = r[r.old_file_id != r.file_id]
    name = files.set_index("file_id").path.str.rsplit("/", n=1).str[-1]
    outdeg = r.groupby("old_file_id").file_id.transform("nunique")
    same_name = r.old_file_id.map(name).to_numpy() == r.file_id.map(name).to_numpy()
    r = r[(outdeg == 1) | same_name]
    fwd = {}
    for old, new, t in zip(r.old_file_id, r.file_id, r.date):
        fwd.setdefault(old, []).append((new, t))
    return fwd


def labels(project) -> pd.DataFrame:
    commits, fa, files = inputs(project)
    fwd = forward_edges(fa, commits, files)
    fa_join = fa.merge(commits, on="commit_id")
    snap = pd.read_parquet(PROCESSED / f"snapshots_{project}.parquet",
                           columns=["project", "date", "group_name", "path", "file_id", "label"])
    out = []
    for d, s in snap.groupby("date", sort=True):
        end = d + pd.DateOffset(months=6)
        win = fa_join[(fa_join.date >= d) & (fa_join.date < end) & fa_join.is_fix]
        fixed = set(win.file_id)
        present = set(s.file_id)
        lab = [int(bool(walk(f, fwd, lambda t: d <= t < end, present - {f}) & fixed)) for f in s.file_id]
        out.append(s.assign(label_rebuilt=lab))
    return pd.concat(out, ignore_index=True)


def main():
    for p in PROJECTS:
        df = labels(p)
        dev = df[df.group_name != "newest"]
        agree = (dev.label.astype(int) == dev.label_rebuilt).mean()
        tp = int(((dev.label == 1) & (dev.label_rebuilt == 1)).sum())
        print(f"{p}: dev dates {dev.date.nunique()}, rows {len(dev):,}; stored positives {int(dev.label.sum())}, "
              f"rebuilt {int(dev.label_rebuilt.sum())}, both {tp}; row agreement {agree:.4%}")
        by = dev.groupby("date").agg(stored=("label", "sum"), rebuilt=("label_rebuilt", "sum"))
        bad = by[by.stored != by.rebuilt]
        if len(bad):
            print("  dates that differ:\n" + bad.to_string())
        new = df[df.group_name == "newest"][["project", "date", "path", "file_id", "label_rebuilt"]]
        new = new.rename(columns={"label_rebuilt": "label"})
        new.to_parquet(PROCESSED / f"final_labels_{p}.parquet", index=False)
        print("  newest dates:", new.groupby("date").label.agg(["size", "sum"]).rename(
            columns={"size": "files", "sum": "positives"}).to_dict("index"))


if __name__ == "__main__":
    main()
