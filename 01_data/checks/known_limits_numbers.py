"""Numbers for 01_data/KNOWN_LIMITS.md, from the final data (data/processed) and MongoDB.

1. Large fix commits: validated bug-fix commits (main branch, no merges) that change at least 20 production
   .java files with a real hand-labelled bug-fix line (rule 2), and how many clean-buggy rows they touch.
2. Code that no rule removes: rows and buggy rows per path area named in KNOWN_LIMITS.md.
3. santuario-java XMLDSigRI.java on 2011-07-01.
Usage: python 01_data/checks/known_limits_numbers.py   (SMARTSHARK_MONGO_PORT=27018)
Output: 01_data/checks/output/known_limits_numbers.txt. Read-only.
"""
from collections import Counter

import pandas as pd

from recount_labels import D, OUT, PKG_IMPORT, PROJECTS19, ROOT, is_production, run_git

lines = []


def say(s=""):
    print(s)
    lines.append(s)


say("1. Validated fix commits on the main branch with >= 20 production files that have a real bug-fix line")
say(f"{'project':<22} {'commit':<10} {'date':<10} {'issue':<16} {'files':>5} {'clean rows':>10}  message")
for p in PROJECTS19:
    data = pd.read_parquet(ROOT / "data" / "processed" / f"snapshots_{p}.parquet",
                           columns=["date", "group_name", "file_id", "label_clean", "llm_fix_commits"])
    repo = ROOT / "data" / "repos" / p / p
    branch = run_git(repo, "symbolic-ref", "--short", "refs/remotes/origin/HEAD").strip().split("/", 1)[1]
    on_main = set(run_git(repo, "rev-list", branch).split())
    vcs = [v["_id"] for v in D.vcs_system.find({"project_id": D.project.find_one({"name": p})["_id"]})]
    for c in D.commit.find({"vcs_system_id": {"$in": vcs}, "labels.validated_bugfix": True},
                           {"revision_hash": 1, "committer_date": 1, "message": 1, "parents": 1, "fixed_issue_ids": 1}):
        if c["revision_hash"] not in on_main or len(c.get("parents") or []) > 1:
            continue
        fas = list(D.file_action.find({"commit_id": c["_id"]}, {"file_id": 1}))
        if len(fas) < 20:
            continue
        path = {f["_id"]: f["path"] for f in D.file.find({"_id": {"$in": [a["file_id"] for a in fas]}}, {"path": 1})}
        real = set()
        for a in fas:
            if not is_production(path.get(a["file_id"], "")):
                continue
            for h in D.hunk.find({"file_action_id": a["_id"], "lines_verified.bugfix.0": {"$exists": True}},
                                 {"content": 1, "lines_verified.bugfix": 1}):
                t = h["content"].split("\n")
                if any(not PKG_IMPORT.match(t[k].lstrip("+- \t")) for k in h["lines_verified"]["bugfix"] if k < len(t)):
                    real.add(str(a["file_id"]))
        if len(real) < 20:
            continue
        d = c["committer_date"]
        win = data[(data.date <= d) & (data.date > d - pd.DateOffset(months=6)) & (data.group_name != "newest")]
        rows = int(((win.label_clean == 1) & win.file_id.isin(real)).sum())
        iss = ",".join(i["external_id"] for i in D.issue.find({"_id": {"$in": c.get("fixed_issue_ids") or []}},
                                                             {"external_id": 1}))
        say(f"{p:<22} {c['revision_hash'][:10]} {d:%Y-%m-%d} {iss[:16]:<16} {len(real):>5} {rows:>10}  "
            f"{c['message'].strip().splitlines()[0][:70]}")
say("   (clean rows = clean-buggy rows on the one labelled date whose window holds the commit, for files the commit "
    "changed under the same id; renamed files are not followed here)")

say("")
say("2. Non-product code that no general rule removes (final data)")
AREAS = [("commons-math", "src/mantissa/"), ("wss4j", "interop/"), ("commons-jcs", "auxiliary-builds/"),
         ("giraph", "FakeTime")]
for p, part in AREAS:
    x = pd.read_parquet(ROOT / "data" / "processed" / f"snapshots_{p}.parquet",
                        columns=["date", "group_name", "path", "label", "label_clean"])
    m = x[x.path.str.contains(part, regex=False)]
    lab = m[m.group_name != "newest"]
    say(f"{p:<14} {part:<18} rows {len(m):>5} on {m.date.nunique():>2} dates; buggy label {int(lab.label.sum())}, "
        f"label_clean {int(lab.label_clean.sum())}")

say("")
say("3. santuario-java XMLDSigRI.java on 2011-07-01")
x = pd.read_parquet(ROOT / "data" / "processed" / "snapshots_santuario-java.parquet",
                    columns=["date", "path", "label", "label_clean"])
r = x[(x.date == "2011-07-01") & x.path.str.endswith("/XMLDSigRI.java")]
say(r.to_string(index=False))
d = x[x.date == "2011-07-01"]
say(f"2011-07-01 totals: rows {len(d)}, label {int(d.label.sum())}, label_clean {int(d.label_clean.sum())}")
(OUT / "known_limits_numbers.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
