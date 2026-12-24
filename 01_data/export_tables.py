"""Export the SmartSHARK tables the study needs, for the chosen projects, to
Parquet (and CSV copies for teammates). After this, nothing reads MongoDB.

Tables (one file per table, all projects stacked, column `project`):
  commits       main-branch flag, hash, dates, author, message, fix flags, issue links
  file_actions  commit_id, file_id, old_file_id, mode, lines added/deleted
  files         file_id, path
  issues        type (+ verified type), title, desc, dates, status, resolution
  comments      issue comments with timestamps
  issue_events  title/desc edits with old and new value (to rebuild text as of a date)

Usage: .venv/Scripts/python.exe 01_data/export_tables.py [--csv] [project ...]
       (default: every study project, common.STUDY_PROJECTS: the 12 method projects and the pilot)
Output: data/export/<table>.parquet (+ .csv), git-ignored.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent / "eda"))
from common import REPO, STUDY_PROJECTS, db  # noqa: E402
from build_snapshots import MAIN_BRANCH, git, repo_path  # noqa: E402

EXPORT = REPO / "data" / "export"
EXPORT.mkdir(parents=True, exist_ok=True)


def oid(x):
    if isinstance(x, list):
        return [str(i) for i in x]
    return None if x is None else str(x)


def export_project(p):
    D = db()
    pid = D.project.find_one({"name": p})["_id"]
    vcs = [v["_id"] for v in D.vcs_system.find({"project_id": pid})]
    its = [i["_id"] for i in D.issue_system.find({"project_id": pid})]
    main = set(git(repo_path(p), "rev-list", MAIN_BRANCH[p]).decode().split())

    commits = pd.DataFrame([{
        "project": p, "commit_id": str(c["_id"]), "hash": c["revision_hash"],
        "on_main": c["revision_hash"] in main, "is_merge": len(c.get("parents", [])) > 1,
        "author_id": oid(c.get("author_id")), "author_date": c.get("author_date"),
        "committer_date": c.get("committer_date"), "message": c.get("message", ""),
        "validated_bugfix": bool(c.get("labels", {}).get("validated_bugfix")),
        "fixed_issue_ids": oid(c.get("fixed_issue_ids", [])),
        "linked_issue_ids": oid(c.get("linked_issue_ids", [])),
    } for c in D.commit.find({"vcs_system_id": {"$in": vcs}})])

    ids = [c for c in D.commit.find({"vcs_system_id": {"$in": vcs}}, {"_id": 1})]
    file_actions = pd.DataFrame([{
        "project": p, "commit_id": str(a["commit_id"]), "file_id": str(a["file_id"]),
        "old_file_id": oid(a.get("old_file_id")), "mode": a.get("mode"),
        "lines_added": a.get("lines_added"), "lines_deleted": a.get("lines_deleted"),
    } for a in D.file_action.find({"commit_id": {"$in": [c["_id"] for c in ids]}})])

    files = pd.DataFrame([{"project": p, "file_id": str(f["_id"]), "path": f["path"]}
                          for f in D.file.find({"vcs_system_id": {"$in": vcs}})])

    issues = pd.DataFrame([{
        "project": p, "issue_id": str(i["_id"]), "external_id": i.get("external_id"),
        "issue_type": i.get("issue_type"), "issue_type_verified": i.get("issue_type_verified"),
        "title": i.get("title"), "desc": i.get("desc"), "created_at": i.get("created_at"),
        "updated_at": i.get("updated_at"), "status": i.get("status"),
        "resolution": i.get("resolution"), "priority": i.get("priority"),
    } for i in D.issue.find({"issue_system_id": {"$in": its}})])
    obj_ids = [i["_id"] for i in D.issue.find({"issue_system_id": {"$in": its}}, {"_id": 1})]

    comments = pd.DataFrame([{
        "project": p, "comment_id": str(c["_id"]), "issue_id": str(c["issue_id"]),
        "author_id": oid(c.get("author_id")), "created_at": c.get("created_at"),
        "comment": c.get("comment"),
    } for c in D.issue_comment.find({"issue_id": {"$in": obj_ids}})])

    events = pd.DataFrame([{
        "project": p, "issue_id": str(e["issue_id"]), "created_at": e.get("created_at"),
        "field": e.get("status"), "old_value": e.get("old_value"), "new_value": e.get("new_value"),
    } for e in D.event.find({"issue_id": {"$in": obj_ids}, "status": {"$in": ["desc", "title"]}})])
    return dict(commits=commits, file_actions=file_actions, files=files, issues=issues,
                comments=comments, issue_events=events)


def main():
    tables = {}
    names = [a for a in sys.argv[1:] if not a.startswith("--")]
    for p in names or STUDY_PROJECTS:
        for name, df in export_project(p).items():
            tables.setdefault(name, []).append(df)
    for name, parts in tables.items():
        df = pd.concat(parts, ignore_index=True)
        df.to_parquet(EXPORT / f"{name}.parquet", index=False)
        if "--csv" in sys.argv:
            df.to_csv(EXPORT / f"{name}.csv", index=False)
        print(f"{name:<13} {len(df):>8,} rows  columns: {', '.join(df.columns)}")


if __name__ == "__main__":
    main()
