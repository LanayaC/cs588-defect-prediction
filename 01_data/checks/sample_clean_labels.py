"""Eye check: 3 random clean-buggy files per project (label_clean = 1), with the fix commit, the bug ID
and the hand-validated bug-fixing lines (hunk.lines_verified["bugfix"]) that make the label.

Uses the check code in recount_labels.py (not the build code). Random seed 588, so it can be rerun.
Usage: python 01_data/checks/sample_clean_labels.py [project ...]   (SMARTSHARK_MONGO_PORT=27018)
Output: 01_data/checks/output/clean_label_samples.md. Read-only.
"""
import random
import sys

import pandas as pd

from recount_labels import D, OUT, PROJECTS19, ROOT, chain, project_data

MAX_LINES = 12
md = ["# Clean-label samples (3 random clean-buggy files per project, seed 588)", "",
      "Each sample: the file on a prediction date, then every validated fix commit inside the 6-month "
      "label window that changed it (or a file it was renamed into) with at least one hand-validated "
      "bug-fixing line. Lines shown are exactly the lines listed in `hunk.lines_verified[\"bugfix\"]` "
      f"(at most {MAX_LINES} per sample).", ""]
for p in sys.argv[1:] or PROJECTS19:
    built = pd.read_parquet(ROOT / "data" / "processed" / f"snapshots_{p}.parquet",
                            columns=["date", "group_name", "path", "file_id", "label", "label_clean"])
    X = project_data(p)
    fixes = X["fixes"].assign(fid=lambda f: f.file_id.astype(str))
    fwd_s = {str(k): [(str(n), t) for n, t in v] for k, v in X["fwd"].items()}
    pos = built[built.label_clean == 1]
    rnd = random.Random(588)
    picks = rnd.sample(sorted(pos.file_id.unique()), min(3, pos.file_id.nunique()))
    md += [f"## {p}", "", f"{len(pos)} clean-buggy file-dates over {pos.file_id.nunique()} files; "
           f"main branch `{X['branch']}`.", ""]
    for k, fid in enumerate(picks, 1):
        rows = pos[pos.file_id == fid]
        row = rows.iloc[rnd.randrange(len(rows))]
        d = pd.Timestamp(row.date)
        end = d + pd.DateOffset(months=6)
        present = set(built.loc[built.date == row.date, "file_id"])
        c = chain(fid, fwd_s, d, end, present - {fid})
        w = fixes[(fixes.date >= d) & (fixes.date < end) & (fixes.state == "bugfix") & fixes.fid.isin(c)]
        md += [f"### {p} #{k}: `{row.path}`", "",
               f"Prediction date {d.date()} ({row.group_name}); label window {d.date()} to {end.date()}; "
               f"label = {int(row.label)}, label_clean = {int(row.label_clean)}.", ""]
        shown = 0
        for _, fx in w.sort_values("date").iterrows():
            cm = D.commit.find_one({"_id": fx.commit_id}, {"revision_hash": 1, "message": 1,
                                                           "fixed_issue_ids": 1, "linked_issue_ids": 1})
            iss = [D.issue.find_one({"_id": i}, {"external_id": 1, "title": 1})
                   for i in (cm.get("fixed_issue_ids") or cm.get("linked_issue_ids") or [])]
            bugs = "; ".join(f"{i['external_id']} ({i.get('title', '')[:90]})" for i in iss if i) or "(none linked)"
            msg = (cm.get("message") or "").strip().splitlines()[0][:110] if cm.get("message") else ""
            changed = X["path_of"].get(fx.file_id, "?")
            md += [f"- **Fix commit** `{cm['revision_hash'][:12]}` on {fx.date:%Y-%m-%d}: {msg}",
                   f"- **Bug ID**: {bugs}"]
            if str(fx.file_id) != fid:
                md.append(f"- (changed under its later name `{changed}`)")
            lines = []
            for h in D.hunk.find({"file_action_id": fx.fa_id, "lines_verified.bugfix.0": {"$exists": True}},
                                 {"content": 1, "lines_verified.bugfix": 1, "new_start": 1, "old_start": 1}):
                body = h["content"].split("\n")
                lines += [body[i] for i in h["lines_verified"]["bugfix"] if i < len(body)]
            md += [f"- **Hand-labelled bug-fix lines** ({len(lines)}):", "", "```diff"]
            md += [ln.rstrip()[:140] for ln in lines[:MAX_LINES - shown]]
            if len(lines) > MAX_LINES - shown:
                md.append(f"... {len(lines) - (MAX_LINES - shown)} more")
            md += ["```", ""]
            shown = min(MAX_LINES, shown + len(lines))
            if shown >= MAX_LINES:
                rest = len(w) - (list(w.sort_values("date").index).index(_) + 1)
                if rest:
                    md += [f"({rest} more fix commit(s) with bug-fix lines in this window, not shown)", ""]
                break
    print(p, "done", flush=True)
(OUT / "clean_label_samples.md").write_text("\n".join(md), encoding="utf-8")
print("written", OUT / "clean_label_samples.md")
