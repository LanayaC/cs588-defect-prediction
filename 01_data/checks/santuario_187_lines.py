"""SANTUARIO-187 rename commit: every production file it changed, with all hand-labelled bug-fix lines.

For each file change of the validated bug-fix commit(s) linked to SANTUARIO-187, lists the
lines in hunk.lines_verified["bugfix"] and sorts each file into:
  ONLY PACKAGE/IMPORT  every bug-fix line is a `package` or `import` statement
  REAL CODE            at least one bug-fix line is something else (blank and comment lines are
                       shown separately, because rule 2 as proposed would count them too)
  NO BUG-FIX LINES     the change has no hand-labelled bug-fix line at all
Also shows the file's row on the prediction dates whose label window contains the commit, from
data/processed and, if present, from the rule-2-only test build (data/rules_test_output/r2, local only).

Usage: python 01_data/checks/santuario_187_lines.py      (SMARTSHARK_MONGO_PORT=27018)
Output: 01_data/checks/output/santuario_187_lines.md. Read-only.
"""
import re
from collections import Counter

import pandas as pd

from recount_labels import D, OUT, ROOT, is_production

P = "santuario-java"
ISSUE = "SANTUARIO-187"
R2 = ROOT / "data" / "rules_test_output" / "r2" / f"snapshots_{P}.parquet"   # optional, local only
PKG = re.compile(r"(package|import)\b")
COMMENT = re.compile(r"(//|/\*|\*|\*/)")


def kind(line):
    s = line[1:].strip() if line[:1] in "+- " else line.strip()
    if PKG.match(s):
        return "pkg/import"
    if not s:
        return "blank"
    if COMMENT.match(s):
        return "comment"
    return "code"


def numbered(h):
    """(marker+line-number, text) for every line of the hunk, in order."""
    o, n, out = h.get("old_start", 0), h.get("new_start", 0), []
    for t in h["content"].split("\n"):
        if t.startswith("-"):
            out.append((f"old {o}", t)); o += 1
        elif t.startswith("+"):
            out.append((f"new {n}", t)); n += 1
        else:
            out.append((f"{o}/{n}", t)); o += 1; n += 1
    return out


proj = D.project.find_one({"name": P})["_id"]
vcs = [v["_id"] for v in D.vcs_system.find({"project_id": proj})]
its = [i["_id"] for i in D.issue_system.find({"project_id": proj})]
issue = D.issue.find_one({"external_id": ISSUE, "issue_system_id": {"$in": its}})
commits = list(D.commit.find({"vcs_system_id": {"$in": vcs}, "fixed_issue_ids": issue["_id"]}).sort("committer_date"))

built = pd.read_parquet(ROOT / "data" / "processed" / f"snapshots_{P}.parquet",
                        columns=["date", "path", "file_id", "label", "label_clean", "label_clean_checked"])
built["date"] = pd.to_datetime(built["date"])
r2 = pd.read_parquet(R2, columns=["date", "file_id", "label_clean"]) if R2.exists() else None
if r2 is not None:
    r2["date"] = pd.to_datetime(r2["date"])

md = [f"# {ISSUE}: hand-labelled bug-fix lines per production file", "",
      f"Project `{P}`. Issue {ISSUE}: \"{issue.get('title')}\" (type `{issue.get('issue_type')}`, "
      f"verified type `{issue.get('issue_type_verified')}`).", "",
      "Bug-fix lines are exactly `hunk.lines_verified[\"bugfix\"]`. Line numbers: `old N` = line N "
      "of the file before the commit (removed line), `new N` = line N after it (added line). "
      "Line kinds: **pkg/import** = `package`/`import` statement; **code** = any other non-blank, "
      "non-comment line; **blank** and **comment** are shown separately.", ""]

summary, sections = [], []
for c in commits:
    head = c["message"].strip().splitlines()[0]
    when = c["committer_date"]
    dates = sorted(d for d in built.date.unique() if d <= when < d + pd.DateOffset(months=6))
    md += [f"## Commit `{c['revision_hash']}`", "",
           f"- Date: {when} (UTC); parents: {len(c.get('parents') or [])}; "
           f"validated_bugfix: {(c.get('labels') or {}).get('validated_bugfix')}",
           f"- Message: {head}",
           f"- Prediction dates whose 6-month label window contains it: "
           f"{', '.join(str(d.date()) for d in dates) or 'none'}", ""]
    acts = list(D.file_action.find({"commit_id": c["_id"]}))
    path_of = {f["_id"]: f["path"] for f in D.file.find(
        {"_id": {"$in": [a["file_id"] for a in acts] + [a.get("old_file_id") for a in acts if a.get("old_file_id")]}},
        {"path": 1})}
    nonprod = Counter()
    rows = []
    for a in acts:
        new = path_of.get(a["file_id"], "?")
        old = path_of.get(a.get("old_file_id"), None)
        if not is_production(new):
            nonprod["non-.java" if not new.endswith(".java") else "excluded .java (test/example/...)"] += 1
            continue
        hunks = list(D.hunk.find({"file_action_id": a["_id"]}).sort("new_start"))
        lines = []          # (hunk no, line no, text, kind)
        for k, h in enumerate(hunks, 1):
            body = numbered(h)
            for i in (h.get("lines_verified") or {}).get("bugfix", []):
                if i < len(body):
                    lines.append((k, body[i][0], body[i][1], kind(body[i][1])))
        kinds = Counter(x[3] for x in lines)
        if not lines:
            cat = "NO BUG-FIX LINES"
        elif set(kinds) == {"pkg/import"}:
            cat = "ONLY PACKAGE/IMPORT"
        elif kinds["code"]:
            cat = "REAL CODE"
        else:
            cat = "PACKAGE/IMPORT + BLANK/COMMENT ONLY"
        labelled = sum(1 for h in hunks if h.get("lines_verified"))
        rows.append(dict(mode=a.get("mode"), old=old, new=new, fid=a["file_id"], ofid=a.get("old_file_id"),
                         hunks=len(hunks), labelled=labelled, lines=lines, kinds=kinds, cat=cat))
    rows.sort(key=lambda r: (["REAL CODE", "PACKAGE/IMPORT + BLANK/COMMENT ONLY", "ONLY PACKAGE/IMPORT",
                              "NO BUG-FIX LINES"].index(r["cat"]), r["new"]))

    md += [f"{len(acts)} file changes in total: {len(rows)} production .java files; not production: "
           + (", ".join(f"{v} {k}" for k, v in nonprod.items()) or "none") + ".", ""]
    cats = Counter(r["cat"] for r in rows)
    md += ["| Category | Production files |", "|---|---|"] + \
          [f"| {k} | {cats[k]} |" for k in ["REAL CODE", "PACKAGE/IMPORT + BLANK/COMMENT ONLY",
                                            "ONLY PACKAGE/IMPORT", "NO BUG-FIX LINES"]] + \
          [f"| **Total** | **{len(rows)}** |", ""]

    # overview table
    md += ["### Overview", "",
           "Built rows: the file's row on each date above in `data/processed` (by the file id it had "
           "then, matched by its path before the commit), as label / label_clean"
           + (" → label_clean in the rule-2 test build" if r2 is not None else "") + ".", "",
           "| # | Category | File (after the commit) | Mode | Bug-fix lines: pkg/import · code · blank · comment | Built rows |",
           "|---|---|---|---|---|---|"]
    for n, r in enumerate(rows, 1):
        cell = []
        for d in dates:
            b = built[(built.date == d) & built.path.isin([p for p in (r["old"], r["new"]) if p])]
            for _, x in b.iterrows():
                s = f"{d.date()}: {int(x.label)}/{int(x.label_clean)}"
                if r2 is not None:
                    y = r2[(r2.date == d) & (r2.file_id == x.file_id)]
                    s += f" → {int(y.label_clean.iloc[0])}" if len(y) else " → (no row)"
                cell.append(s)
        k = r["kinds"]
        short = r["new"].split("/src/", 1)[-1] if "/src/" in r["new"] else r["new"]
        md.append(f"| {n} | {r['cat']} | `{short}` | {r['mode']} | "
                  f"{k['pkg/import']} · {k['code']} · {k['blank']} · {k['comment']} | "
                  f"{'; '.join(cell) or 'not in snapshot'} |")
        summary.append((r["cat"], r["new"]))
    md.append("")

    # per-file detail
    md += ["### Per file: every hand-labelled bug-fix line", ""]
    for n, r in enumerate(rows, 1):
        md += [f"#### {n}. {r['cat']}: `{r['new']}`", "",
               f"- Mode `{r['mode']}`" + (f", renamed from `{r['old']}`" if r["old"] and r["old"] != r["new"] else ""),
               f"- Hunks: {r['hunks']} ({r['labelled']} with hand-validated labels); bug-fix lines: {len(r['lines'])}", ""]
        if r["lines"]:
            md += ["```text"] + [f"[{x[3]:<10}] hunk {x[0]:>2}  {x[1]:<9} {x[2]}" for x in r["lines"]] + ["```", ""]
        else:
            md += ["(no hand-labelled bug-fix lines in this file change)", ""]

OUT.mkdir(exist_ok=True)
(OUT / "santuario_187_lines.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print(f"wrote {OUT / 'santuario_187_lines.md'}")
print(Counter(c for c, _ in summary))
