"""Items the LLM reads for a file on a date (paper Table 4), rebuilt as they were on the date.

  fix item     one per (validated fix commit, date): the commit message, plus for each issue
               the commit fixes: title and description as on the date (later edits undone
               with issue_events) and the comments written before the date
  commit item  one per commit: its message (same on every date)

Same rules and text layout as 01_data/eda/05_text_eda.py; the git-svn-id trailer is removed
from commit messages. The item lists (last 5 fixes before the date, last 10 commits in the 12
months before it) come from the snapshot, read through 03_models/dev_data.py: oldest and
middle dates only, so the newest 3 dates are never used.
"""
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "03_models"))
from dev_data import REPO, load_dev  # noqa: E402

EXPORT = REPO / "data" / "export"
SVN = re.compile(r"\n*git-svn-id:.*$", re.S)


def clean_message(msg) -> str:
    return SVN.sub("", msg if isinstance(msg, str) else "").strip()


def _s(x) -> str:
    return x if isinstance(x, str) else ""


def dev_item_lists(project: str):
    """(fix items, commit items) as listed for oldest/middle file-dates: columns date, commit_id."""
    s = load_dev(project, ["oldest", "middle"], extra_columns=["llm_fix_commits", "llm_recent_commits"])
    out = []
    for col in ("llm_fix_commits", "llm_recent_commits"):
        x = s[["date", col]].explode(col).dropna().rename(columns={col: "commit_id"})
        out.append(x.reset_index(drop=True))
    return tuple(out)


class Texts:
    """The export tables, indexed for as-of-date lookups."""

    def __init__(self):
        self.commits = pd.read_parquet(EXPORT / "commits.parquet").set_index("commit_id")
        issues = pd.read_parquet(EXPORT / "issues.parquet").set_index("issue_id")
        self.issues = issues[["title", "desc"]].to_dict("index")
        c = pd.read_parquet(EXPORT / "comments.parquet").sort_values("created_at", kind="stable")
        self.comments = {i: g for i, g in c.groupby("issue_id")}
        ev = pd.read_parquet(EXPORT / "issue_events.parquet").sort_values("created_at", kind="stable")
        self.events = {i: g for i, g in ev.groupby("issue_id")}

    def issue_as_of(self, issue_id: str, d: pd.Timestamp) -> dict:
        """Title and description as on date d, and the comments written before d."""
        out = dict(self.issues[issue_id])
        ev = self.events.get(issue_id)
        if ev is not None:
            for field in ("title", "desc"):
                later = ev[(ev.field == field) & (ev.created_at >= d)]
                if len(later):                      # undo edits made on or after d
                    out[field] = later.iloc[0].old_value
        c = self.comments.get(issue_id)
        out["comments"] = c[c.created_at < d].comment.tolist() if c is not None else []
        return out

    def fix_item(self, commit_id: str, d: pd.Timestamp):
        """(commit message, issue text); message + issue text is the full item."""
        c = self.commits.loc[commit_id]
        issue_text = ""
        for iid in c.fixed_issue_ids:
            if iid in self.issues:
                a = self.issue_as_of(iid, d)
                issue_text += ("\n" + _s(a["title"]) + "\n" + _s(a["desc"]) + "\n"
                               + "\n".join(map(_s, a["comments"])))
        return clean_message(c.message), issue_text

    def commit_item(self, commit_id: str):
        """(commit message, has a SmartSHARK issue link)."""
        c = self.commits.loc[commit_id]
        return clean_message(c.message), len(c.linked_issue_ids) > 0
