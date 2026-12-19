"""LLM inputs of the report arm (change M8): one per open bug report and date, with its candidate files.

For every (project, date, open report) in open_reports.parquet:
  - the report as it stood on the date (items.Texts.issue_as_of: title and description with later edits
    undone, comments written before the date);
  - earlier commits (before the date, main branch, no merges) that link to the report or mention its key;
  - up to 20 candidate files (report_candidates.py), listed by path as F01, F02, ...
The text layout is Appendix A of IMPLEMENTATION_PLAN.md. Issue keys are masked (build_inputs.mask; the
report's own key becomes ISSUE-1); class names and paths stay. The report part (title, description,
comments oldest first) is cut at report_arm.report_text_cap_tokens; the commit and candidate lists are
never cut. Identical texts become one input (one LLM call), as in build_inputs.py.
Only text from before each date is used, and no label column is read.

Outputs (git-ignored), in data/llm/:
  report_inputs.parquet      one row per unique input: input_id, kind ("report"), text, n_candidates,
                             n_tokens, n_tokens_report_full, truncated
  report_map.parquet         one row per (project, date, report): group_name, issue_id, external_id, input_id
  report_candidates.parquet  one row per (project, date, report, candidate): slot, path, file_id, priority,
                             in_stack, stack_depth, earlier_commit, mentioned, bm25_score, bm25_rank
Usage: .venv/Scripts/python.exe 02_llm/report_inputs.py [--pilot] [project ...]   (needs open_reports.parquet)
"""
import re
import sys

import pandas as pd

import llm
import report_candidates as rc
from build_inputs import cut, mask
from items import Texts, _s, clean_message
from open_reports import EXPORT, PROCESSED
from dev_data import METHOD_PROJECTS, PILOT_PROJECTS  # noqa: E402  (on sys.path via items)


def report_text(external_id, issue, n_comments_total) -> str:
    created = pd.Timestamp(issue["created_at"]).date()
    out = [f"Bug report {external_id}, as of the prediction date. Reported {created}; "
           f"{n_comments_total} comments so far.", f"Title: {_s(issue['title'])}", "Description:",
           _s(issue["desc"]) or "(empty)"]
    if issue["comments"]:
        out += ["", "Comments, oldest first:"]
        for i, c in enumerate(issue["comments"], 1):
            out += [f"[Comment {i}]", _s(c)]
    return "\n".join(out)


def tail_text(commits, cands) -> str:
    slot = {c["file_id"]: f"F{c['slot']:02d}" for c in cands}
    out = []
    if commits:
        out += ["", f"Earlier commits that mention {commits[0]['key']}:"]
        for c in commits:
            changed = sorted({slot[f] for f in c["file_ids"] if f in slot})
            first = clean_message(c["message"]).split("\n", 1)[0][:160]
            out.append(f'- "{first}"' + (f" changed {', '.join(changed)}" if changed else ""))
    out += ["", "Candidate files:"] + [f"F{c['slot']:02d} {c['path']}" for c in cands]
    return "\n".join(out)


class Commits:
    """Main-branch, non-merge commits and the files they change, for finding earlier commits on a report."""

    def __init__(self, project):
        c = pd.read_parquet(EXPORT / "commits.parquet")
        c = c[(c.project == project) & c.on_main & ~c.is_merge]
        self.c = c.sort_values("committer_date", ascending=False)
        fa = pd.read_parquet(EXPORT / "file_actions.parquet", columns=["project", "commit_id", "file_id"])
        fa = fa[fa.project == project]
        self.files = fa.groupby("commit_id").file_id.apply(list).to_dict()
        self.links = {}
        for cid, a, b in zip(self.c.commit_id, self.c.linked_issue_ids, self.c.fixed_issue_ids):
            for i in set(list(a if a is not None else []) + list(b if b is not None else [])):
                self.links.setdefault(i, set()).add(cid)

    def earlier(self, issue_id, key, d, n):
        rx = re.compile(rf"\b{re.escape(key)}\b") if key else None
        before = self.c[self.c.committer_date < d]
        hit = before[before.commit_id.isin(self.links.get(issue_id, set()))
                     | (before.message.fillna("").str.contains(rx) if rx else False)]
        return [{"commit_id": r.commit_id, "message": r.message, "key": key,
                 "file_ids": self.files.get(r.commit_id, [])} for r in hit.head(n).itertuples(index=False)]


def build(project, opened, T, tok, cfg):
    arm = cfg["report_arm"]
    snaps = pd.read_parquet(PROCESSED / f"snapshots_{project}.parquet",
                            columns=["date", "group_name", "path", "file_id"])
    cm = Commits(project)
    files = pd.read_parquet(EXPORT / "files.parquet", columns=["project", "file_id", "path"])
    path_of = files[files.project == project].set_index("file_id").path.to_dict()
    inputs, rows, cand_rows = {}, [], []
    for d, day in snaps.groupby("date", sort=True):
        idx = rc.DateIndex(day.path, day.file_id.astype(str))
        grp = day.group_name.iloc[0]
        for r in opened[(opened.project == project) & (opened.date == d)].itertuples(index=False):
            issue = T.issue_as_of(r.issue_id, d)
            commits = cm.earlier(r.issue_id, r.external_id, d, arm["earlier_commits_listed"])
            earlier = []
            for c in commits:
                for f in c["file_ids"]:
                    i = idx.by_id.get(str(f), idx.by_path.get(path_of.get(f)))
                    if i is not None and i not in earlier:
                        earlier.append(i)
                c["file_ids"] = [idx.file_ids[i] for i in (idx.by_id.get(str(f), idx.by_path.get(path_of.get(f)))
                                                           for f in c["file_ids"]) if i is not None]
            full = "\n".join([_s(issue["title"]), _s(issue["desc"])] + [_s(x) for x in issue["comments"]])
            cands = rc.candidates(full, earlier, idx, arm["max_candidates"])
            if not cands:
                continue
            head = report_text(r.external_id, issue, len(issue["comments"]))
            masked = mask(head + tail_text(commits, cands))          # own key appears first -> ISSUE-1
            # the tail starts at the LAST marker (a report could quote the same words)
            split = masked.rindex("\n\nEarlier commits that mention") if commits else masked.rindex("\n\nCandidate files:")
            short, n_full, was_cut = cut(masked[:split], tok, arm["report_text_cap_tokens"])
            text = short + masked[split:]
            iid = llm.sha256("report\n" + text)[:16]
            if iid not in inputs:
                inputs[iid] = dict(input_id=iid, kind="report", text=text, n_candidates=len(cands),
                                   n_tokens=len(tok.encode(text, add_special_tokens=False).ids),
                                   n_tokens_report_full=n_full, truncated=was_cut)
            rows.append({"project": project, "date": d, "group_name": grp, "issue_id": r.issue_id,
                         "external_id": r.external_id, "input_id": iid})
            cand_rows += [{"project": project, "date": d, "group_name": grp, "issue_id": r.issue_id, **c}
                          for c in cands]
    return inputs, rows, cand_rows


def main():
    names = [a for a in sys.argv[1:] if not a.startswith("--")]
    projects = names or (PILOT_PROJECTS if "--pilot" in sys.argv else METHOD_PROJECTS)
    cfg = llm.load_config()
    tok = llm.load_tokenizer(cfg)
    opened = pd.read_parquet(llm.LLM_DATA / "open_reports.parquet")
    T = Texts()
    inputs, rows, cands = {}, [], []
    for p in projects:
        i, r, c = build(p, opened, T, tok, cfg)
        inputs.update(i)
        rows += r
        cands += c
        print(f"{p}: {len(r):,} (report, date) rows, {len(i):,} unique inputs", flush=True)
    inp = pd.DataFrame(inputs.values()).sort_values("input_id").reset_index(drop=True)
    inp.to_parquet(llm.LLM_DATA / "report_inputs.parquet", index=False)
    pd.DataFrame(rows).to_parquet(llm.LLM_DATA / "report_map.parquet", index=False)
    pd.DataFrame(cands).to_parquet(llm.LLM_DATA / "report_candidates.parquet", index=False)
    print(f"\n{len(inp):,} unique report inputs; tokens median {inp.n_tokens.median():.0f}, max {inp.n_tokens.max():,}, "
          f"total {inp.n_tokens.sum():,}; report text cut in {int(inp.truncated.sum()):,}; "
          f"candidates per input median {inp.n_candidates.median():.0f}")
    left = pd.Series([m.group(1) for t in inp.text for m in re.finditer(r"\b([A-Z][A-Z0-9]+)-\d+\b", t)
                      if m.group(1) != "ISSUE"]).value_counts().head(15)
    print("Key-like tokens left after masking (prefix: count):", left.to_dict())


if __name__ == "__main__":
    main()
