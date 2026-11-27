"""Step 1: rank the hand-checked SmartSHARK projects (paper Sec. 3.1).

For every project with manually verified issue types, report:
  verified bug issues, validated bug-fix commits, validated bug-fix commits
  that touch >=1 production Java file, production Java files ever seen,
  first/last commit, and the number of prediction dates in each group.
No labels per date are computed here, so the final test is not touched.
Usage: .venv/Scripts/python.exe 01_data/eda/01_project_ranking.py
"""
import pandas as pd

from common import OUT, db, prediction_dates, production_java, split_dates

D = db()


def main():
    rows = []
    for p in D.project.find():
        vcs = [v["_id"] for v in D.vcs_system.find({"project_id": p["_id"]})]
        its = [i["_id"] for i in D.issue_system.find({"project_id": p["_id"]})]
        n_verified = D.issue.count_documents(
            {"issue_system_id": {"$in": its}, "issue_type_verified": {"$exists": True}})
        if not vcs or n_verified == 0:
            continue
        n_bug = D.issue.count_documents(
            {"issue_system_id": {"$in": its}, "issue_type_verified": "bug"})

        # production Java files ever present in the repository
        prod_ids = {f["_id"] for f in D.file.find(
            {"vcs_system_id": {"$in": vcs}, "path": {"$regex": r"\.java$"}}, {"path": 1})
            if production_java(f["path"])}

        fix_ids = [c["_id"] for c in D.commit.find(
            {"vcs_system_id": {"$in": vcs}, "labels.validated_bugfix": True}, {"_id": 1})]
        fix_prod = set()
        for fa in D.file_action.find({"commit_id": {"$in": fix_ids}}, {"commit_id": 1, "file_id": 1}):
            if fa["file_id"] in prod_ids:
                fix_prod.add(fa["commit_id"])

        span = list(D.commit.aggregate([
            {"$match": {"vcs_system_id": {"$in": vcs}}},
            {"$group": {"_id": None, "first": {"$min": "$committer_date"},
                        "last": {"$max": "$committer_date"}}}]))[0]
        dates = prediction_dates(span["first"], span["last"])
        g = split_dates(dates)
        rows.append({
            "project": p["name"],
            "verified_issues": n_verified,
            "verified_bugs": n_bug,
            "validated_fix_commits": len(fix_ids),
            "fix_commits_touching_prod_java": len(fix_prod),
            "prod_java_files_ever": len(prod_ids),
            "first_commit": span["first"].date(),
            "last_commit": span["last"].date(),
            "n_dates": len(dates),
            "n_oldest": len(g["oldest"]),
            "n_middle": len(g["middle"]),
            "n_newest": len(g["newest"]),
        })
    df = pd.DataFrame(rows).sort_values("fix_commits_touching_prod_java", ascending=False)
    df.to_csv(OUT / "01_project_ranking.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 20, "display.max_rows", 100):
        print(df.to_string(index=False))


if __name__ == "__main__":
    main()
