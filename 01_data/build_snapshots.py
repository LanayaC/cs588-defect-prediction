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
- Files on date d = production Java files in the tree of the newest MAINLINE commit
  (first-parent history of the main branch) at or before d 00:00 UTC (RULE 1, see
  mainline()). Size and complexity come from lizard on that blob.
- Production Java = the path rules in eda/common.py EXCLUDE_RULES (RULE 3 added sandbox,
  experimental, proposal, user-guide, template, test-data, generated and vendor/stub folders)
  plus the generated-code signature check on the file content (RULE 3, is_generated_code).

- label_clean (added on branch hand-labelled-data; `label` is unchanged): same rule as
  `label`, but a fix only counts if the file's change in that fix commit has at least one
  hand-validated bug-fixing line (hunk.lines_verified["bugfix"], >= 3 of 4 raters agree)
  that is not a package or import statement (RULE 2, has_real_bugfix_line).
  label_clean_checked = False when label = 1, label_clean = 0 and at least one of those fixes
  has no hand-validated line labels for that file (so the 0 is unchecked); True otherwise.

- label_fix_commits / label_clean_fix_commits (methodology-v2, change M3): the fix commits behind
  each positive (empty lists for negatives and on the newest dates), for commit-level intervals.
- --open-test (methodology-v2, Phase 7 only; refused unless PROTOCOL.md is frozen): also labels the
  newest 3 dates and writes them to data/processed/test_labels_<project>.parquet. The snapshot
  file's newest labels stay empty either way.

Usage: .venv/Scripts/python.exe 01_data/build_snapshots.py [--open-test] [project ...]
       (set SMARTSHARK_MONGO_PORT=27018 to read the 4.4 restore; default 27017)
Output: data/processed/snapshots_<project>.parquet (git-ignored)
        data/processed/build_log_<project>.json and build_log_<project>_dates.csv: every count
        the build makes (commits/files/renames dropped, duplicate paths, shared ancestors, ...)
"""
import json
import re
import subprocess
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import lizard
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent / "eda"))
from common import (EXCLUDE_RULES, PROJECTS, REPO, db, exclusion_reason,  # noqa: E402
                    is_generated_code, prediction_dates, production_java, split_dates)

MAIN_BRANCH = {"manifoldcf": "trunk", "cayenne": "master",
               "tika": "master", "nutch": "master"}   # nutch not yet checked
# 19 projects with hand-validated line labels (hand-labelled-data branch): the branch the
# repo's origin/HEAD points to (checked 2026-12-17). Where a repo also has the other name
# (commons-vfs, -configuration, -net, -bcel, -digester, -jcs, -validator) the two differ only
# in their last 0-43 commits (2018-2019, after every label window).
MAIN_BRANCH.update({p: "master" for p in [
    "ant-ivy", "commons-math", "commons-vfs", "commons-configuration", "opennlp",
    "commons-compress", "commons-net", "commons-jcs", "parquet-mr", "commons-collections",
    "commons-bcel", "commons-io", "gora", "commons-scxml", "commons-validator", "commons-digester"]})
MAIN_BRANCH.update({p: "trunk" for p in ["wss4j", "santuario-java", "giraph"]})
PROCESSED = REPO / "data" / "processed"
PROCESSED.mkdir(parents=True, exist_ok=True)


def git(repo, *args, input_=None):
    return subprocess.run(["git", "-C", str(repo), "-c", "safe.directory=*", *args],
                          input=input_, capture_output=True, check=True).stdout


def repo_path(project):
    return REPO / "data" / "repos" / project / project


def read_blobs(repo, shas):
    """{sha: text} for git blobs, read in one `git cat-file --batch` call."""
    if not shas:
        return {}
    out = git(repo, "cat-file", "--batch", input_=("\n".join(shas) + "\n").encode())
    texts, pos = {}, 0
    for sha in shas:
        header_end = out.index(b"\n", pos)
        size = int(out[pos:header_end].split()[2])
        texts[sha] = out[header_end + 1: header_end + 1 + size].decode("utf-8", errors="replace")
        pos = header_end + 1 + size + 1
    return texts


# ---- RULE 1: the snapshot on each date comes from the mainline ---------------------------
# What: the files on date d are the production .java files of the newest MAINLINE commit with
#   committer date <= d 00:00 UTC. The mainline is the first-parent history of the main branch.
# Why: `git rev-list -1 --before=d <branch>` (the old rule) searches every commit reachable from
#   the branch, including side-branch commits merged later, so a date could show a side branch.
#   e.g. cayenne 2015-01-01 came from a dbimport feature branch not yet merged (37 files not on
#   master, 16 of them labelled buggy); commons-net 2007-2010 came from the 2.x branch instead of
#   the 1.x trunk. The cut-off is midnight UTC, the same clock as the label window (the old
#   `--before=2009-07-01T00:00:00` meant midnight in the build machine's time zone).
# Fallback (general, used once in 21 projects): at a merge whose first parent has no production
#   .java file and whose second parent has some, follow the second parent, because the code came
#   in through that merge. e.g. santuario-java f3195771 "Adding java trunk" (Dec 2010) merges the
#   old svn trunk into a new, empty skeleton; without it the 14 dates before 2011 have no files.
def count_production_java(repo, sha, cache):
    if sha not in cache:
        names = git(repo, "ls-tree", "-r", "--name-only", sha).decode(errors="replace").splitlines()
        cache[sha] = sum(1 for p in names if production_java(p))
    return cache[sha]


def mainline(project):
    """Mainline commits, newest first, as [(sha, committer unix time)], and the merges where the
    fallback followed the second parent."""
    repo, branch = repo_path(project), MAIN_BRANCH[project]
    info = {}
    for line in git(repo, "log", "--format=%H %ct %P", branch).decode().splitlines():
        sha, ct, *parents = line.split()
        info[sha] = (int(ct), parents)
    sha = git(repo, "rev-parse", branch).decode().strip()
    chain, fallbacks, n_prod = [], [], {}
    while sha:
        ct, parents = info[sha]
        chain.append((sha, ct))
        if not parents:
            break
        nxt = parents[0]
        if (len(parents) > 1 and count_production_java(repo, parents[0], n_prod) == 0
                and count_production_java(repo, parents[1], n_prod) > 0):
            nxt = parents[1]
            fallbacks.append(sha)
        sha = nxt
    return chain, fallbacks


def mainline_commit(chain, d):
    """Newest mainline commit with committer date <= d 00:00:00 UTC."""
    cutoff = datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp()
    sha = next((s for s, ct in chain if ct <= cutoff), None)
    if sha is None:
        raise ValueError(f"no mainline commit before {d:%Y-%m-%d}")
    return sha


# ---- RULE 2: package and import lines are not bug-fix lines -----------------------------
# What: a hunk counts for label_clean only if at least one of its hand-labelled bug-fix lines
#   (lines_verified["bugfix"]) is not a `package` or `import` statement.
# Why: when a fix commit also moves or renames a package, the raters marked the changed package
#   and import lines as bug-fixing, so every moved file looked fixed. e.g. santuario-java
#   1a1ff9e0 "[SANTUARIO-187] - Rename org.jcp package" (linked to an unrelated issue): in 44 of
#   its 45 production files the only bug-fix lines are `package org.jcp...` -> `package
#   org.apache.jcp...`; 42 of the 50 clean-buggy files on 2011-07-01 had no other fix.
#   The file change still counts as hand-checked (label_clean_checked is not affected).
PACKAGE_OR_IMPORT = re.compile(r"(package|import)\b")


def is_package_or_import(diff_line):
    """True for a diff line (with its leading '+', '-' or ' ') that is a package/import statement."""
    code = diff_line[1:].strip() if diff_line[:1] in "+- " else diff_line.strip()
    return bool(PACKAGE_OR_IMPORT.match(code))


def has_real_bugfix_line(hunk):
    """True if a hand-labelled bug-fix line of the hunk is not a package/import statement."""
    lines = (hunk.get("content") or "").split("\n")
    marked = [lines[i] for i in hunk["lines_verified"]["bugfix"] if i < len(lines)]
    return any(not is_package_or_import(x) for x in marked)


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
    stats = {"commits_total": len(commits),
             "commits_dropped_off_main": int((~commits.on_main).sum()),
             "commits_dropped_merge_on_main": int((commits.on_main & commits.is_merge).sum()),
             "fix_commits_total": int(commits.is_fix.sum()),
             "fix_commits_dropped_off_main": int((commits.is_fix & ~commits.on_main).sum())}
    commits = commits[commits.on_main & ~commits.is_merge]
    stats.update(commits_kept=len(commits), fix_commits_kept=int(commits.is_fix.sum()))

    fa = pd.DataFrame(list(D.file_action.find(
        {"commit_id": {"$in": commits.commit_id.tolist()}},
        {"commit_id": 1, "file_id": 1, "old_file_id": 1, "mode": 1})))
    files = pd.DataFrame(list(D.file.find({"vcs_system_id": {"$in": vcs}}, {"path": 1})))
    files = files.rename(columns={"_id": "file_id"})
    stats.update(file_actions=len(fa), file_rows=len(files))
    return commits, fa, files, stats


# ---- hand-validated line labels (clean label) ------------------------------------------
def fix_line_labels(fa, commits):
    """State of every file_action of a validated fix commit, from hunk.lines_verified
    (consensus of >= 3 of 4 raters, Herbold et al. 2022):
      'bugfix'     - at least one hunk has a hand-validated bug-fixing line that is not a
                     package/import statement (RULE 2)
      'unlabelled' - otherwise, if the file_action has no hunks or a hunk without line labels
      'no_bugfix'  - otherwise (all hunks labelled, none with a real bug-fixing line)"""
    fix_fa = fa.loc[fa.commit_id.isin(commits.loc[commits.is_fix, "commit_id"]), "_id"].tolist()
    D, seen, n_only_pkg = db(), {}, 0
    for i in range(0, len(fix_fa), 20000):
        for h in D.hunk.find({"file_action_id": {"$in": fix_fa[i:i + 20000]}},
                             {"file_action_id": 1, "lines_verified": 1, "content": 1}):
            lv = h.get("lines_verified") or {}
            s = seen.setdefault(h["file_action_id"], set())
            if lv.get("bugfix") and has_real_bugfix_line(h):
                s.add("bugfix")
            elif lv.get("bugfix"):              # labelled, but only package/import lines
                s.add("no_bugfix")
                n_only_pkg += 1
            elif any(v for v in lv.values()):
                s.add("no_bugfix")
            else:
                s.add("unlabelled")

    def state(i):
        s = seen.get(i, {"unlabelled"})
        return "bugfix" if "bugfix" in s else ("unlabelled" if "unlabelled" in s else "no_bugfix")
    out = pd.Series({i: state(i) for i in fix_fa}, dtype=object)
    out.attrs["hunks_bugfix_lines_only_package_import"] = n_only_pkg
    return out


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
    n_r, n_not_kept, n_unmapped = 0, 0, 0
    for ln in out:
        if ln.startswith("@"):
            h = ln[1:]
        elif ln.startswith("R"):
            n_r += 1
            if h not in by_hash.index:
                n_not_kept += 1
                continue
            _, old, new = ln.split("\t")
            o, n = path_to_file.get(old), path_to_file.get(new)
            if o is not None and n is not None:
                rows.append((by_hash.at[h, "commit_id"], o, n))
            else:
                n_unmapped += 1
    df = pd.DataFrame(rows, columns=["commit_id", "old_file_id", "file_id"])
    df.attrs["stats"] = {"git_renames_found": n_r, "git_renames_dropped_commit_not_kept": n_not_kept,
                         "git_renames_dropped_path_unmapped": n_unmapped, "git_renames_used": len(df)}
    return df


def rename_edges(fa, commits, files, extra):
    """SmartSHARK renames + git renames. Keep a rename only if unambiguous: the
    old file goes to exactly one new file, or old and new share the file name
    (junk similarity renames send one old file to hundreds of unrelated files)."""
    r = fa[(fa["mode"] == "R") & fa["old_file_id"].notna()][["commit_id", "old_file_id", "file_id"]]
    n_ss = len(r)
    r = pd.concat([r, extra]).drop_duplicates(["old_file_id", "file_id"])
    n_union = len(r)
    print(f"  renames: SmartSHARK {n_ss}, git {len(extra)}, union {len(r)}")
    r = r.merge(commits[["commit_id", "date"]], on="commit_id")
    r = r[r.old_file_id != r.file_id]
    name = files.set_index("file_id").path.str.rsplit("/", n=1).str[-1]
    outdeg = r.groupby("old_file_id").file_id.transform("nunique")
    same_name = r.old_file_id.map(name).to_numpy() == r.file_id.map(name).to_numpy()
    keep = (outdeg == 1) | same_name
    print(f"  renames: {len(r)} edges, kept {int(keep.sum())}, dropped as ambiguous {int((~keep).sum())}")
    stats = {"renames_smartshark": n_ss, "renames_git": len(extra), "renames_union": n_union,
             "rename_edges": len(keep), "rename_edges_kept": int(keep.sum()),
             "rename_edges_dropped_ambiguous": int((~keep).sum())}
    r = r[keep]
    back, fwd = {}, {}
    for old, new, t in zip(r.old_file_id, r.file_id, r.date):
        if old != new:
            back.setdefault(new, []).append((old, t))
            fwd.setdefault(old, []).append((new, t))
    return (back, fwd), stats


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
def snapshot(project, d, fa_join, path_to_file, edges, cache, generated, chain, with_label):
    """generated: {blob sha: is generated code} cache (RULE 3, content part);
    chain: the project's mainline (RULE 1)."""
    repo = repo_path(project)
    head = mainline_commit(chain, d)                                         # RULE 1
    tree = git(repo, "ls-tree", "-r", head).decode().splitlines()
    rows = []
    n_java, excluded = 0, Counter()
    for line in tree:
        meta, path = line.split("\t", 1)
        _, kind, sha = meta.split()
        if kind == "blob" and path.endswith(".java"):
            n_java += 1
            reason = exclusion_reason(path)
            if reason:
                excluded[reason] += 1
        if kind == "blob" and production_java(path):
            rows.append((path, sha))
    # RULE 3, content part: drop files that carry a code-generator signature
    todo = sorted({sha for _, sha in rows} - set(generated))
    generated.update({sha: is_generated_code(text) for sha, text in read_blobs(repo, todo).items()})
    n_generated = sum(1 for _, sha in rows if generated[sha])
    rows = [(path, sha) for path, sha in rows if not generated[sha]]
    snap = pd.DataFrame(rows, columns=["path", "blob"])
    snap["file_id"] = snap.path.map(path_to_file)
    snap["unmapped"] = snap.file_id.isna()
    stats = {"java_files_in_tree": n_java,
             **{f"dropped_filter_{k}": excluded.get(k, 0) for k in EXCLUDE_RULES},
             "dropped_filter_generated_code_marker": n_generated,
             "production_java_files": len(snap), "dropped_unmapped_path": int(snap.unmapped.sum())}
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
    stats.update(shared_ancestor_names_dropped=int(hist[shared].file_id.nunique()),
                 files_losing_a_shared_ancestor=int(hist[shared].owner.nunique()))
    hist = hist[~shared]
    snap["n_ids"] = snap.file_id.map(hist.groupby("owner").size())
    # lineage: a stable id across dates (the oldest ancestor) for persistence checks
    first_seen = fa_join.groupby("file_id").date.min()
    hist["first"] = hist.file_id.map(first_seen)
    # ties on the first date (two ancestors created in the same commit) -> smallest file id, so the
    # result no longer depends on set/sort order (hand-labelled-data branch; was sort_values("first"))
    snap["group"] = snap.file_id.map(hist.assign(_fid=hist.file_id.astype(str))
                                     .sort_values(["first", "_fid"], kind="stable")
                                     .groupby("owner").file_id.first()).astype(str)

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
    # on an empty frame (no fix / no commit before d yet) groupby.apply returns an empty DataFrame,
    # which .map() below cannot use; treat it as "nothing" (hand-labelled-data branch, crash fix only)
    if not isinstance(llm_fixes, pd.Series):
        llm_fixes = pd.Series(dtype=object)
    if not isinstance(llm_commits, pd.Series):
        llm_commits = pd.Series(dtype=object)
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
        clean_ids = set(win.loc[win.line_label == "bugfix", "file_id"])
        unlabelled_ids = set(win.loc[win.line_label == "unlabelled", "file_id"])
        chains = [walk(f, fwd, lambda t: d <= t < end, present - {f}) for f in snap.file_id]
        lab = [bool(c & fixed_ids) for c in chains]
        cln = [bool(c & clean_ids) for c in chains]
        # False = buggy under the current rule, not clean-buggy, and at least one of the fixes
        # that made it buggy has no hand-validated line labels (so label_clean = 0 is unchecked)
        chk = [not (lb and not cl and bool(c & unlabelled_ids)) for c, lb, cl in zip(chains, lab, cln)]
        assert not any(cl and not lb for lb, cl in zip(lab, cln)), "clean label must imply label"
        snap["label"] = pd.array([int(x) for x in lab], dtype="Int8")
        snap["label_clean"] = pd.array([int(x) for x in cln], dtype="Int8")
        snap["label_clean_checked"] = pd.array(chk, dtype="boolean")
        # methodology-v2 (change M3): the fix commits behind each positive, so intervals can resample
        # fix commits instead of files (one commit that fixes 13 files is one piece of evidence)
        by_file = {f: set(map(str, g)) for f, g in win.groupby("file_id").commit_id}
        by_file_clean = {f: set(map(str, g)) for f, g in win[win.line_label == "bugfix"].groupby("file_id").commit_id}
        snap["label_fix_commits"] = [sorted(set().union(*(by_file.get(i, set()) for i in c))) for c in chains]
        snap["label_clean_fix_commits"] = [sorted(set().union(*(by_file_clean.get(i, set()) for i in c)))
                                           for c in chains]
        stats.update(label_positives=sum(lab), label_clean_positives=sum(cln),
                     label_clean_unchecked=sum(not x for x in chk))
    else:
        snap["label"] = pd.array([pd.NA] * len(snap), dtype="Int8")   # final test: closed
        snap["label_clean"] = pd.array([pd.NA] * len(snap), dtype="Int8")
        snap["label_clean_checked"] = pd.array([pd.NA] * len(snap), dtype="boolean")
        snap["label_fix_commits"] = [[] for _ in range(len(snap))]
        snap["label_clean_fix_commits"] = [[] for _ in range(len(snap))]
    snap["snapshot_commit"] = head
    stats.update(files_kept=len(snap), lizard_failed=int(snap.lizard_failed.sum()), snapshot_commit=head)
    snap.attrs["stats"] = stats
    return snap


TEST_LABEL_COLUMNS = ["project", "date", "path", "file_id", "label", "label_clean", "label_clean_checked",
                      "label_fix_commits", "label_clean_fix_commits"]


def build(project, open_test=False):
    """open_test (methodology-v2, Phase 7 only): also compute the labels of the newest 3 dates and
    write them to data/processed/test_labels_<project>.parquet. The snapshot file keeps them empty.
    Refused unless PROTOCOL.md is frozen."""
    if open_test:
        sys.path.insert(0, str(REPO))
        import protocol
        protocol.assert_frozen("build_snapshots.py --open-test")
    commits, fa, files, log = load(project)
    dup_paths = files.path.duplicated().sum()
    log.update(duplicate_paths=int(dup_paths),
               paths_with_more_than_one_file_id=int(files[files.path.duplicated(keep=False)].path.nunique()))
    path_to_file = files.drop_duplicates("path", keep="last").set_index("path").file_id
    extra = git_renames(project, commits, path_to_file)
    log.update(extra.attrs.get("stats", {}))
    edges, rstats = rename_edges(fa, commits, files, extra)
    log.update(rstats)
    line_labels = fix_line_labels(fa, commits)
    fa["line_label"] = fa["_id"].map(line_labels)
    log.update({f"fix_file_actions_{k}": int(v) for k, v in fa.line_label.value_counts().items()})
    log.update(line_labels.attrs)                                            # RULE 2 count
    chain, fallbacks = mainline(project)                                     # RULE 1
    log.update(mainline_commits=len(chain), mainline_second_parent_fallbacks=fallbacks)
    fa_join = fa.merge(commits[["commit_id", "date", "author_id", "is_fix"]], on="commit_id")

    # dates come from ALL commits (as in Table 2), not only main-branch ones
    D = db()
    pid = D.project.find_one({"name": project})["_id"]
    vcs = [v["_id"] for v in D.vcs_system.find({"project_id": pid})]
    span = list(D.commit.aggregate([{"$match": {"vcs_system_id": {"$in": vcs}}},
                                    {"$group": {"_id": None, "a": {"$min": "$committer_date"},
                                                "b": {"$max": "$committer_date"}}}]))[0]
    groups = split_dates(prediction_dates(span["a"], span["b"]))

    cache, generated, parts, per_date, test_parts = {}, {}, [], [], []
    for grp in ("oldest", "middle", "newest"):
        for d in groups[grp]:
            s = snapshot(project, d, fa_join, path_to_file, edges, cache, generated, chain,
                         with_label=(grp != "newest") or open_test)
            if grp == "newest" and open_test:
                # keep the test labels apart, and the snapshot's newest labels empty as before
                t = s.assign(project=project, date=pd.Timestamp(d))
                test_parts.append(t[TEST_LABEL_COLUMNS].copy())
                for c in ("label", "label_clean"):
                    s[c] = pd.array([pd.NA] * len(s), dtype="Int8")
                s["label_clean_checked"] = pd.array([pd.NA] * len(s), dtype="boolean")
                s["label_fix_commits"] = [[] for _ in range(len(s))]
                s["label_clean_fix_commits"] = [[] for _ in range(len(s))]
                for k in ("label_positives", "label_clean_positives", "label_clean_unchecked"):
                    s.attrs["stats"].pop(k, None)
            per_date.append({"date": str(pd.Timestamp(d).date()), "group_name": grp, **s.attrs["stats"]})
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
    if open_test:
        t = pd.concat(test_parts, ignore_index=True)
        t["file_id"] = t.file_id.astype(str)
        t.to_parquet(PROCESSED / f"test_labels_{project}.parquet", index=False)
        print(f"{project}: test labels written for {t.date.nunique()} newest dates "
              f"(label {int(t.label.sum())}, label_clean {int(t.label_clean.sum())} positives)")
    out.to_parquet(PROCESSED / f"snapshots_{project}.parquet", index=False)
    print(f"{project}: {len(out)} rows, duplicate paths in file collection: {dup_paths}")

    # every count the build makes, also the ones it only printed or dropped silently
    pd.DataFrame(per_date).to_csv(PROCESSED / f"build_log_{project}_dates.csv", index=False)
    log.update(project=project, main_branch=MAIN_BRANCH[project], rows=len(out),
               dates={g: [str(pd.Timestamp(x).date()) for x in groups[g]] for g in groups},
               totals={k: int(sum(r.get(k, 0) for r in per_date)) for k in per_date[0]
                       if k not in ("date", "group_name", "snapshot_commit")} if per_date else {},
               label_clean_positives_total=int(out.label_clean.sum()),
               label_clean_unchecked_total=int((out.label_clean_checked == False).sum()))  # noqa: E712
    (PROCESSED / f"build_log_{project}.json").write_text(json.dumps(log, indent=1, default=str))


if __name__ == "__main__":
    # usage: build_snapshots.py [--open-test] [project ...]   (--open-test: Phase 7 only, PROTOCOL.md frozen)
    names = [a for a in sys.argv[1:] if not a.startswith("--")]
    for p in names or PROJECTS:
        build(p, open_test="--open-test" in sys.argv)
