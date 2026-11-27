"""Build one row per (project, prediction date, production Java file).

Columns: the six basic facts (paper Table 1), history counts, new-file flag,
Table 3 case, and the label. Labels are computed ONLY for oldest/middle dates;
for the newest 3 dates (final test) the label column stays empty (paper Sec. 3.5).

Decisions (see 01_data/eda/EDA_REPORT.md, decision log):
- History = commits reachable from the main branch (trunk/master). Off-main
  validated fixes are almost all backports of fixes also made on main.
- Merge commits are not counted as changes, authors or fixes.
- A rename (file_action mode R) links old and new path, time-aware: a file
  inherits only its own chain of earlier names (never a file still alive on
  the date) and follows its own renames inside the label window. A copy
  (mode C) starts a new file. A path deleted and re-added keeps its
  SmartSHARK file id, so it keeps its history.
- Authors = distinct SmartSHARK author_id (the small release has no
  people/identity collections, so identities cannot be merged further).
- Time = committer date. Windows are [d - 12 months, d) and [d, d + 6 months).
- Files on date d = production Java files in the tree of the last main-branch
  commit before d. Size and complexity come from lizard on that blob.

Usage: .venv/Scripts/python.exe 01_data/build_snapshots.py [project ...]
Output: data/processed/snapshots_<project>.parquet (git-ignored)
"""
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import lizard
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent / "eda"))
from common import PROJECTS, REPO, db, prediction_dates, production_java, split_dates  # noqa: E402

MAIN_BRANCH = {"manifoldcf": "trunk", "cayenne": "master",
               "tika": "master", "nutch": "master"}   # nutch not yet checked
PROCESSED = REPO / "data" / "processed"
PROCESSED.mkdir(parents=True, exist_ok=True)


def git(repo, *args, input_=None):
    return subprocess.run(["git", "-C", str(repo), "-c", "safe.directory=*", *args],
                          input=input_, capture_output=True, check=True).stdout


def repo_path(project):
    return REPO / "data" / "repos" / project / project


# ---- loading ---------------------------------------------------------------------
def load(project):
    D = db()
    pid = D.project.find_one({"name": project})["_id"]
    vcs = [v["_id"] for v in D.vcs_system.find({"project_id": pid})]
    main = set(git(repo_path(project), "rev-list", MAIN_BRANCH[project]).decode().split())

    commits = pd.DataFrame([{
        "commit_id": c["_id"], "hash": c["revision_hash"],
        "date": c["committer_date"], "author_id": c.get("author_id"),
        "is_merge": len(c.get("parents", [])) > 1,
        "is_fix": bool(c.get("labels", {}).get("validated_bugfix")),
    } for c in D.commit.find({"vcs_system_id": {"$in": vcs}},
                             {"revision_hash": 1, "committer_date": 1, "author_id": 1,
                              "parents": 1, "labels.validated_bugfix": 1})])
    commits["on_main"] = commits.hash.isin(main)
    commits = commits[commits.on_main & ~commits.is_merge]

    fa = pd.DataFrame(list(D.file_action.find(
        {"commit_id": {"$in": commits.commit_id.tolist()}},
        {"commit_id": 1, "file_id": 1, "old_file_id": 1, "mode": 1})))
    files = pd.DataFrame(list(D.file.find({"vcs_system_id": {"$in": vcs}}, {"path": 1})))
    files = files.rename(columns={"_id": "file_id"})
    return commits, fa, files


# ---- file identity across renames (time-aware) --------------------------------------
# A global union-find over all renames chains unrelated files together (SmartSHARK
# renames are similarity-based, so near-identical small files get linked), so a
# file on date d only inherits its OWN chain:
#   history: walk renames backwards (rename date < d), never into a file that is
#            itself present on d;
#   label:   walk renames forwards inside [d, d + 6 months).
def git_renames(project, commits, path_to_file):
    """Renames detected by git on the main branch, no rename limit. SmartSHARK
    records big module moves (e.g. cayenne-core -> cayenne-server, 2013) as
    add + delete, so git is the backup the paper describes."""
    out = git(repo_path(project), "-c", "diff.renameLimit=0", "log", MAIN_BRANCH[project],
              "--no-merges", "-M", "--name-status", "--diff-filter=R", "--format=@%H",
              "--", "*.java").decode(errors="replace").splitlines()
    by_hash = commits.set_index("hash")
    rows, h = [], None
    for ln in out:
        if ln.startswith("@"):
            h = ln[1:]
        elif ln.startswith("R") and h in by_hash.index:
            _, old, new = ln.split("\t")
            o, n = path_to_file.get(old), path_to_file.get(new)
            if o is not None and n is not None:
                rows.append((by_hash.at[h, "commit_id"], o, n))
    return pd.DataFrame(rows, columns=["commit_id", "old_file_id", "file_id"])


def rename_edges(fa, commits, files, extra):
    """SmartSHARK renames + git renames. Keep a rename only if unambiguous: the
    old file goes to exactly one new file, or old and new share the file name
    (junk similarity renames send one old file to hundreds of unrelated files)."""
    r = fa[(fa["mode"] == "R") & fa["old_file_id"].notna()][["commit_id", "old_file_id", "file_id"]]
    n_ss = len(r)
    r = pd.concat([r, extra]).drop_duplicates(["old_file_id", "file_id"])
    print(f"  renames: SmartSHARK {n_ss}, git {len(extra)}, union {len(r)}")
    r = r.merge(commits[["commit_id", "date"]], on="commit_id")
    r = r[r.old_file_id != r.file_id]
    name = files.set_index("file_id").path.str.rsplit("/", n=1).str[-1]
    outdeg = r.groupby("old_file_id").file_id.transform("nunique")
    same_name = r.old_file_id.map(name).to_numpy() == r.file_id.map(name).to_numpy()
    keep = (outdeg == 1) | same_name
    print(f"  renames: {len(r)} edges, kept {int(keep.sum())}, dropped as ambiguous {int((~keep).sum())}")
    r = r[keep]
    back, fwd = {}, {}
    for old, new, t in zip(r.old_file_id, r.file_id, r.date):
        if old != new:
            back.setdefault(new, []).append((old, t))
            fwd.setdefault(old, []).append((new, t))
    return back, fwd


def walk(start, edges, ok_time, present):
    seen, stack = {start}, [start]
    while stack:
        x = stack.pop()
        for y, t in edges.get(x, ()):
            if ok_time(t) and y not in seen and y not in present:
                seen.add(y)
                stack.append(y)
    return seen


# ---- lizard on blobs ----------------------------------------------------------------
def _lizard_one(args):
    path, code = args
    try:
        info = lizard.analyze_file.analyze_source_code(path, code)
        ccn = max((f.cyclomatic_complexity for f in info.function_list), default=0)
        return info.nloc, len(info.function_list), ccn, code.count("\n") + 1, False
    except Exception:
        return np.nan, np.nan, np.nan, code.count("\n") + 1, True


def blob_metrics(repo, blobs: dict, cache: dict):
    """blobs: {sha: path}. Returns cache updated with {sha: (nloc, methods, max_ccn, lines, failed)}."""
    todo = [s for s in blobs if s not in cache]
    if not todo:
        return cache
    out = git(repo, "cat-file", "--batch", input_=("\n".join(todo) + "\n").encode())
    items, pos = [], 0
    for sha in todo:
        header_end = out.index(b"\n", pos)
        size = int(out[pos:header_end].split()[2])
        body = out[header_end + 1: header_end + 1 + size]
        pos = header_end + 1 + size + 1
        items.append((blobs[sha], body.decode("utf-8", errors="replace")))
    with ProcessPoolExecutor() as ex:
        for sha, res in zip(todo, ex.map(_lizard_one, items, chunksize=64)):
            cache[sha] = res
    return cache


# ---- per-date snapshot --------------------------------------------------------------
def snapshot(project, d, fa_join, path_to_file, edges, cache, with_label):
    repo = repo_path(project)
    head = git(repo, "rev-list", "-1", f"--before={d.isoformat()}", MAIN_BRANCH[project]).decode().strip()
    tree = git(repo, "ls-tree", "-r", head).decode().splitlines()
    rows = []
    for line in tree:
        meta, path = line.split("\t", 1)
        _, kind, sha = meta.split()
        if kind == "blob" and production_java(path):
            rows.append((path, sha))
    snap = pd.DataFrame(rows, columns=["path", "blob"])
    snap["file_id"] = snap.path.map(path_to_file)
    snap["unmapped"] = snap.file_id.isna()
    snap = snap[~snap.unmapped].reset_index(drop=True)

    blob_metrics(repo, dict(zip(snap.blob, snap.path)), cache)
    m = pd.DataFrame([cache[s] for s in snap.blob],
                     columns=["loc", "methods", "max_ccn", "physical_lines", "lizard_failed"])
    snap = pd.concat([snap, m], axis=1)

    d = pd.Timestamp(d)
    end = d + pd.DateOffset(months=6)
    back, fwd = edges
    present = set(snap.file_id)
    hist = [(f, a) for f in snap.file_id
            for a in walk(f, back, lambda t: t < d, present - {f})]
    hist = pd.DataFrame(hist, columns=["owner", "file_id"])
    # an ancestor claimed by more than one live file is given to none of them
    claims = hist[hist.owner != hist.file_id].groupby("file_id").owner.transform("size")
    shared = claims.reindex(hist.index).fillna(1) > 1
    snap.attrs["shared_ancestors"] = int(hist[shared].file_id.nunique())
    hist = hist[~shared]
    snap["n_ids"] = snap.file_id.map(hist.groupby("owner").size())
    # lineage: a stable id across dates (the oldest ancestor) for persistence checks
    first_seen = fa_join.groupby("file_id").date.min()
    hist["first"] = hist.file_id.map(first_seen)
    snap["group"] = snap.file_id.map(hist.sort_values("first").groupby("owner").file_id.first()).astype(str)

    before = fa_join[fa_join.date < d].merge(hist[["owner", "file_id"]], on="file_id")
    recent = before[before.date >= d - pd.DateOffset(months=12)]
    g_first = before.groupby("owner").date.min()
    g_changes = recent.groupby("owner").commit_id.nunique()
    g_authors = recent.groupby("owner").author_id.nunique()
    g_fixes = before[before.is_fix].groupby("owner").commit_id.nunique()

    # what the LLM would read (paper Table 4): last 5 fixes, last 10 commits in 12 months
    last = lambda x, n: [str(c) for c in x.sort_values("date").drop_duplicates("commit_id").commit_id.tail(n)]
    llm_fixes = before[before.is_fix].groupby("owner")[["date", "commit_id"]].apply(last, n=5)
    llm_commits = recent.groupby("owner")[["date", "commit_id"]].apply(last, n=10)
    snap["llm_fix_commits"] = snap.file_id.map(llm_fixes).apply(lambda v: v if isinstance(v, list) else [])
    snap["llm_recent_commits"] = snap.file_id.map(llm_commits).apply(lambda v: v if isinstance(v, list) else [])

    snap["changes_12m"] = snap.file_id.map(g_changes).fillna(0).astype(int)
    snap["authors_12m"] = snap.file_id.map(g_authors).fillna(0).astype(int)
    snap["past_fixes"] = snap.file_id.map(g_fixes).fillna(0).astype(int)
    snap["first_commit"] = snap.file_id.map(g_first)
    snap["is_new"] = snap.first_commit >= d - pd.DateOffset(months=12)
    has_fix, has_recent = snap.past_fixes > 0, snap.changes_12m > 0
    snap["case"] = np.select([has_fix & has_recent, ~has_fix & has_recent, has_fix & ~has_recent],
                             ["both", "commits_only", "fixes_only"], "nothing")
    if with_label:
        win = fa_join[(fa_join.date >= d) & (fa_join.date < end) & fa_join.is_fix]
        fixed_ids = set(win.file_id)
        snap["label"] = pd.array(
            [int(bool(walk(f, fwd, lambda t: d <= t < end, present - {f}) & fixed_ids))
             for f in snap.file_id], dtype="Int8")
    else:
        snap["label"] = pd.array([pd.NA] * len(snap), dtype="Int8")   # final test: closed
    snap["snapshot_commit"] = head
    return snap


def build(project):
    commits, fa, files = load(project)
    dup_paths = files.path.duplicated().sum()
    path_to_file = files.drop_duplicates("path", keep="last").set_index("path").file_id
    edges = rename_edges(fa, commits, files, git_renames(project, commits, path_to_file))
    fa_join = fa.merge(commits[["commit_id", "date", "author_id", "is_fix"]], on="commit_id")

    # dates come from ALL commits (as in Table 2), not only main-branch ones
    D = db()
    pid = D.project.find_one({"name": project})["_id"]
    vcs = [v["_id"] for v in D.vcs_system.find({"project_id": pid})]
    span = list(D.commit.aggregate([{"$match": {"vcs_system_id": {"$in": vcs}}},
                                    {"$group": {"_id": None, "a": {"$min": "$committer_date"},
                                                "b": {"$max": "$committer_date"}}}]))[0]
    groups = split_dates(prediction_dates(span["a"], span["b"]))

    cache, parts = {}, []
    for grp in ("oldest", "middle", "newest"):
        for d in groups[grp]:
            s = snapshot(project, d, fa_join, path_to_file, edges, cache,
                         with_label=(grp != "newest"))
            s.insert(0, "group_name", grp)
            s.insert(0, "date", pd.Timestamp(d))
            s.insert(0, "project", project)
            parts.append(s)
            lab = "closed" if grp == "newest" else f"{int(s.label.sum())} positives"
            print(f"  {project} {d.date()} [{grp}] files={len(s)} "
                  f"shared ancestors dropped={s.attrs['shared_ancestors']} {lab}")
    out = pd.concat(parts, ignore_index=True)
    out["file_id"] = out.file_id.astype(str)
    out["group"] = out.group.astype(str)
    out.to_parquet(PROCESSED / f"snapshots_{project}.parquet", index=False)
    print(f"{project}: {len(out)} rows, duplicate paths in file collection: {dup_paths}")


if __name__ == "__main__":
    for p in sys.argv[1:] or PROJECTS:
        build(p)
