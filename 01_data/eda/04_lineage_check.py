"""Check file identity: compare each sampled file's first-commit date (our
rename lineage) with `git log --follow` on the main branch.

git --follow is itself a heuristic, so disagreements are printed for reading,
not treated as ground truth.
Usage: .venv/Scripts/python.exe 01_data/eda/04_lineage_check.py [n_per_project]
"""
import subprocess
import sys
from pathlib import Path

import pandas as pd

from common import OUT, PROJECTS, REPO

sys.path.insert(0, str(Path(__file__).parents[1]))
from build_snapshots import repo_path  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 60


def main():
    rows = []
    for p in PROJECTS:
        s = pd.read_parquet(REPO / "data" / "processed" / f"snapshots_{p}.parquet")
        day = s[s.date == s.date.max()].sample(N, random_state=7)
        for path, sc, first in zip(day.path, day.snapshot_commit, day.first_commit):
            out = subprocess.run(
                ["git", "-C", str(repo_path(p)), "-c", "safe.directory=*", "log", "--follow",
                 "--no-merges", "--format=%cI", sc, "--", path],
                capture_output=True, text=True).stdout.split()
            g = pd.Timestamp(out[-1]).tz_convert(None) if out else pd.NaT
            gap = (first - g).days if pd.notna(first) and pd.notna(g) else None
            rows.append({"project": p, "path": path, "ours": first, "git_follow": g, "gap_days": gap})
    r = pd.DataFrame(rows)
    r["agree"] = r.gap_days.abs() <= 1
    r["ours_later"] = r.gap_days > 1
    r.to_csv(OUT / "04_lineage_check.csv", index=False)
    print(r.groupby("project")[["agree", "ours_later"]].agg(["sum", "size"]).to_string())
    for p in PROJECTS:
        bad = r[(r.project == p) & ~r.agree].head(5)
        for _, x in bad.iterrows():
            print(f"  {p}: ours {x.ours.date()} vs git {x.git_follow.date()}  ...{x.path[-60:]}")


if __name__ == "__main__":
    main()
