"""Hand line-label coverage of validated fix commits, per project and year (weak point B6).

label_clean counts a fix only where a hand-labelled bug-fix line changed the file. Projects were kept
if at least 95% of their validated fixes have line labels OVERALL; if the newest years are less
covered, label_clean is too low exactly on the test dates. This check is at commit level only: it
counts fix commits and their production-Java file changes per calendar year, and never looks at which
files are labelled positive on any date, so it can be run before the test without opening it.

Per (project, year of the commit): fix commits, file changes of those commits in production Java,
share of those file changes with hand line labels (state bugfix or no_bugfix, not unlabelled), and
share of fix commits whose production-Java changes are all labelled.
Flag: a year whose labelled share is below 90% (the plan's threshold) is printed with "LOW".

Needs MongoDB with the SmartSHARK restore (same as build_snapshots.py).
Output: outputs/checks/line_label_coverage.csv
Usage: .venv/Scripts/python.exe 01_data/checks/line_label_coverage.py [project ...]
"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "eda"))
from build_snapshots import fix_line_labels, load  # noqa: E402
from common import METHOD_PROJECTS, REPO, production_java  # noqa: E402

LOW = 0.90


def coverage(project: str) -> pd.DataFrame:
    commits, fa, files, _ = load(project)
    fa = fa.merge(files, on="file_id", how="left")
    fa = fa[fa.path.map(lambda p: isinstance(p, str) and production_java(p))]
    fix = commits[commits.is_fix][["commit_id", "date"]]
    fa = fa.merge(fix, on="commit_id")
    states = fix_line_labels(fa, commits)
    fa["state"] = fa["_id"].map(states)
    fa["labelled"] = fa.state != "unlabelled"
    fa["year"] = pd.to_datetime(fa.date, utc=True).dt.year
    per_commit = fa.groupby(["year", "commit_id"]).labelled.all().reset_index()
    out = fa.groupby("year").agg(file_changes=("labelled", "size"), labelled_share=("labelled", "mean"))
    out = out.join(per_commit.groupby("year").agg(fix_commits=("labelled", "size"),
                                                  commits_fully_labelled=("labelled", "mean")))
    return out.reset_index().assign(project=project)


def main():
    names = sys.argv[1:] or METHOD_PROJECTS
    out = pd.concat([coverage(p) for p in names], ignore_index=True)
    dest = REPO / "outputs" / "checks"
    dest.mkdir(parents=True, exist_ok=True)
    out = out[["project", "year", "fix_commits", "file_changes", "labelled_share", "commits_fully_labelled"]]
    out.to_csv(dest / "line_label_coverage.csv", index=False)
    for p, x in out.groupby("project", sort=False):
        print(f"\n{p}")
        for r in x.itertuples(index=False):
            flag = "  LOW" if r.labelled_share < LOW else ""
            print(f"  {r.year}: {r.fix_commits:4d} fix commits, {r.file_changes:5d} file changes, "
                  f"labelled {r.labelled_share:.1%}, commits fully labelled {r.commits_fully_labelled:.1%}{flag}")


if __name__ == "__main__":
    main()
