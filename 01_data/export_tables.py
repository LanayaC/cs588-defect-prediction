"""Export the SmartSHARK tables the study needs, for the chosen projects, to
Parquet (and CSV copies for teammates). After this, nothing reads MongoDB.

Tables (one file per table, all projects stacked, column `project`):
  commits       main-branch flag, hash, dates, author, message, fix flags, issue links
  file_actions  commit_id, file_id, old_file_id, mode, lines added/deleted
  files         file_id, path
  issues        type (+ verified type), title, desc, dates, status, resolution
  comments      issue comments with timestamps
  issue_events  title/desc edits with old and new value (to rebuild text as of a date), and
                (methodology-v2, change M8 / weak point B9) status, resolution and type changes, so
                02_llm/open_reports.py can tell which bug reports were open on a date. The final
                status in `issues` is today's, which would leak the future.

SmartSHARK keeps the changed field's name in event.status. The names exported are EVENT_FIELDS;
event_fields.csv lists every name found per project with its count, so a missing alias shows up.

Usage: .venv/Scripts/python.exe 01_data/export_tables.py [--csv] [project ...]
       (default: every study project, common.STUDY_PROJECTS: the 12 method projects and the pilot)
Output: data/export/<table>.parquet (+ .csv), data/export/event_fields.csv; git-ignored.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent / "eda"))
from common import REPO, STUDY_PROJECTS, db  # noqa: E402
from build_snapshots import MAIN_BRANCH, git, repo_path  # noqa: E402

EXPORT = REPO / "data" / "export"
EXPORT.mkdir(parents=True, exist_ok=True)
# text edits (as before) + state changes; Jira's own names are listed too in case SmartSHARK kept them
EVENT_FIELDS = ["desc", "title", "status", "resolution", "issue_type", "issuetype", "type", "priority"]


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
    } for e in D.event.find({"issue_id": {"$in": obj_ids}, "status": {"$in": EVENT_FIELDS}})])
    for c in ("old_value", "new_value"):            # status/type values may be ids or dicts: keep text
        events[c] = events[c].map(lambda v: v if v is None or isinstance(v, str) else str(v))
    found = pd.DataFrame([{"project": p, "field": r["_id"], "events": r["n"]} for r in D.event.aggregate([
        {"$match": {"issue_id": {"$in": obj_ids}}}, {"$group": {"_id": "$status", "n": {"$sum": 1}}}])])
    return dict(commits=commits, file_actions=file_actions, files=files, issues=issues,
                comments=comments, issue_events=events, event_fields=found)


def main():
    tables = {}
    names = [a for a in sys.argv[1:] if not a.startswith("--")]
    for p in names or STUDY_PROJECTS:
        for name, df in export_project(p).items():
            tables.setdefault(name, []).append(df)
    found = pd.concat(tables.pop("event_fields"), ignore_index=True)
    found.sort_values(["project", "events"], ascending=[True, False]).to_csv(EXPORT / "event_fields.csv", index=False)
    for f in ("status", "resolution"):
        if f not in set(found.field):
            print(f"WARNING: no '{f}' events found: check event_fields.csv and EVENT_FIELDS")
    for name, parts in tables.items():
        df = pd.concat(parts, ignore_index=True)
        df.to_parquet(EXPORT / f"{name}.parquet", index=False)
        if "--csv" in sys.argv:
            df.to_csv(EXPORT / f"{name}.csv", index=False)
        print(f"{name:<13} {len(df):>8,} rows  columns: {', '.join(df.columns)}")


if __name__ == "__main__":
    main()
