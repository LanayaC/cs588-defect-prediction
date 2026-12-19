"""Step 6 (text part): what the LLM would read, and what the offline run costs.

For every LLM-eligible file on every date (all groups: the text is from before
the date, and no labels are used), take the items the paper's Table 4 defines:
  - past bug fixes: up to 5 latest validated fix commits before the date, each
    as commit message + the bug report it fixed (title, description, comments),
    rebuilt as it was on that date;
  - recent commits: up to 10 latest commit messages in the 12 months before.
Reports item counts (as listed vs. unique inputs), token lengths with the
Qwen3 tokenizer, how much text the as-of-date rule drops, and leak markers.
Reads data/export + data/processed only (no MongoDB).
Usage: .venv/Scripts/python.exe 01_data/eda/05_text_eda.py
"""
import re

import numpy as np
import pandas as pd
from tokenizers import Tokenizer

from common import OUT, PROJECTS, REPO

EXPORT = REPO / "data" / "export"
TOK = Tokenizer.from_file(str(REPO / "data" / "tokenizer" / "tokenizer.json"))
SVN = re.compile(r"\n*git-svn-id:.*$", re.S)
ISSUE_KEY = re.compile(r"\b(?:CONNECTORS|CAY|LCF)-\d+\b")
FIXLIKE = re.compile(r"\b(?:fix(?:e[sd])?|bug|npe|nullpointer|exception|crash|broken|wrong|error)\b", re.I)
# prompts from paper Appendix A (instructions only), to count overhead per call
PROMPT_FIX = 230
PROMPT_COMMIT = 140


def ntok(s):
    return len(TOK.encode(s or "").ids)


def as_of(issue, d, events, comments):
    """Title/desc as on date d (undo later edits), comments before d."""
    out = {}
    for field in ("title", "desc"):
        ev = events[(events.issue_id == issue.issue_id) & (events.field == field) & (events.created_at >= d)]
        if len(ev):
            first = ev.sort_values("created_at").iloc[0]
            out[field], out[f"{field}_edited"] = first.old_value, True
            out[f"{field}_lost"] = first.old_value is None or pd.isna(first.old_value)
        else:
            out[field], out[f"{field}_edited"], out[f"{field}_lost"] = issue[field], False, False
    c = comments[comments.issue_id == issue.issue_id]
    out["comments_kept"] = c[c.created_at < d].comment.tolist()
    out["comments_dropped"] = int((c.created_at >= d).sum())
    return out


def main():
    commits = pd.read_parquet(EXPORT / "commits.parquet").set_index("commit_id")
    issues = pd.read_parquet(EXPORT / "issues.parquet").set_index("issue_id", drop=False)
    comments = pd.read_parquet(EXPORT / "comments.parquet")
    events = pd.read_parquet(EXPORT / "issue_events.parquet")
    snaps = pd.concat([pd.read_parquet(REPO / "data" / "processed" / f"snapshots_{p}.parquet")
                       for p in PROJECTS], ignore_index=True)
    snaps = snaps[snaps.case != "nothing"]

    # ---- recent-commit items -------------------------------------------------------
    rc = snaps[["project", "group_name", "date", "llm_recent_commits"]].explode("llm_recent_commits").dropna()
    uniq_c = rc.llm_recent_commits.unique()
    msg = commits.loc[uniq_c, "message"].fillna("")
    clean = msg.str.replace(SVN, "", regex=True).str.strip()
    c_tok = clean.map(ntok)
    words = clean.str.split().str.len()
    fixlike_unlinked = (clean.str.contains(FIXLIKE) &
                        commits.loc[uniq_c, "linked_issue_ids"].map(lambda v: len(v) == 0)).mean()

    print("== recent-commit items")
    print(f"items as listed (file x date x commit): {len(rc):,} | unique commit messages: {len(uniq_c):,}")
    print(f"tokens per message (svn trailer removed): median {c_tok.median():.0f}, p90 {c_tok.quantile(.9):.0f}, "
          f"p99 {c_tok.quantile(.99):.0f}, max {c_tok.max()}")
    print(f"<=3 words (likely 'unclear'): {(words <= 3).mean():.1%} | fix-like words but no issue link "
          f"(keyword proxy for Fact 1): {fixlike_unlinked:.1%}")
    print(f"messages with git-svn-id trailer (reveals the project): {msg.str.contains('git-svn-id').mean():.0%} "
          f"| mentioning an issue key like CAY-123: {clean.str.contains(ISSUE_KEY).mean():.0%}")

    # ---- past-fix items ----------------------------------------------------------------
    fx = snaps[["project", "group_name", "date", "llm_fix_commits"]].explode("llm_fix_commits").dropna()
    pairs = fx[["llm_fix_commits", "date"]].drop_duplicates()
    rows = []
    for cid, d in zip(pairs.llm_fix_commits, pairs.date):
        c = commits.loc[cid]
        text = SVN.sub("", c.message or "").strip()
        n_issues = edited = lost = dropped = kept = 0
        for iid in c.fixed_issue_ids:
            if iid not in issues.index:
                continue
            n_issues += 1
            a = as_of(issues.loc[iid], d, events, comments)
            s = lambda x: x if isinstance(x, str) else ""
            text += "\n" + s(a["title"]) + "\n" + s(a["desc"]) + "\n" + "\n".join(map(s, a["comments_kept"]))
            edited += a["desc_edited"] or a["title_edited"]
            lost += a["desc_lost"] or a["title_lost"]
            dropped += a["comments_dropped"]
            kept += len(a["comments_kept"])
        rows.append({"commit": cid, "date": d, "issues": n_issues, "tokens": ntok(text),
                     "edited_after": edited, "lost": lost, "comments_kept": kept, "comments_dropped": dropped})
    fi = pd.DataFrame(rows)
    print("\n== past-fix items")
    print(f"items as listed (file x date x fix): {len(fx):,} | unique (fix, date) inputs: {len(fi):,} "
          f"| unique fix commits: {fx.llm_fix_commits.nunique():,}")
    print(f"fix commits with no linked issue found: {(fi.issues == 0).mean():.1%}")
    print(f"tokens per item: median {fi.tokens.median():.0f}, p90 {fi.tokens.quantile(.9):.0f}, "
          f"p99 {fi.tokens.quantile(.99):.0f}, max {fi.tokens.max()} (Qwen3-8B context: 32k)")
    tot_c = fi.comments_kept.sum() + fi.comments_dropped.sum()
    print(f"comments posted after the date and dropped: {fi.comments_dropped.sum() / max(tot_c, 1):.1%} of comments "
          f"| items whose title/desc was edited after the date: {(fi.edited_after > 0).mean():.1%}, "
          f"of which earlier text not recoverable: {(fi.lost > 0).sum()}")

    # ---- cost of the offline run -------------------------------------------------------
    calls_listed = len(rc) + len(fx)
    calls_unique = len(uniq_c) + len(fi)
    tok_unique = int(c_tok.sum() + len(uniq_c) * PROMPT_COMMIT + fi.tokens.sum() + len(fi) * PROMPT_FIX)
    out_tok = calls_unique * 30
    print("\n== offline LLM run (both kinds of history, every eligible file, every date)")
    print(f"calls as listed: {calls_listed:,} | calls after de-duplicating identical inputs: {calls_unique:,}")
    print(f"input tokens (unique inputs, incl. prompt): {tok_unique / 1e6:.1f} M | output ~{out_tok / 1e6:.2f} M")
    for tps in (1000, 3000):
        print(f"  at an assumed {tps:,} input tokens/s (vLLM, batched, one consumer GPU): "
              f"~{tok_unique / tps / 3600:.1f} GPU-hours")
    fi.to_csv(OUT / "05_fix_items.csv", index=False)


if __name__ == "__main__":
    main()
