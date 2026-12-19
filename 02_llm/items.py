"""Items the LLM reads for a file on a date (paper Table 4), rebuilt as they were on the date.

  fix item     one per (validated fix commit, date): the commit message, plus for each issue
               the commit fixes: title and description as on the date (later edits undone
               with issue_events) and the comments written before the date
  commit item  one per commit: its message (same on every date)

Same rules and text layout as 01_data/eda/05_text_eda.py; the git-svn-id trailer is removed
from commit messages, and an issue created on or after the date is left out. The item lists
(last 5 fixes before the date, last 10 commits in the 12 months before it) come from the
snapshot:
  dev_item_lists   oldest and middle dates, read through 03_models/dev_data.py (analysis)
  all_item_lists   every date, newest included, for building the LLM inputs; it reads the
                   item-list columns only and never the label column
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


# snapshot columns that all_item_lists may read: ids and item lists, no outcome
ITEM_COLUMNS = ["project", "date", "group_name", "group", "path", "file_id",
                "llm_fix_commits", "llm_recent_commits"]


def all_item_lists(project: str) -> pd.DataFrame:
    """One row per listed item on every date (newest included):
    project, date, group_name, group, path, file_id, kind ('fix' | 'commit'), commit_id.
    Reads ITEM_COLUMNS only; the label column is never read."""
    assert "label" not in ITEM_COLUMNS
    f = REPO / "data" / "processed" / f"snapshots_{project}.parquet"
    s = pd.read_parquet(f, columns=ITEM_COLUMNS)
    assert "label" not in s.columns
    out = []
    for kind, col in (("fix", "llm_fix_commits"), ("commit", "llm_recent_commits")):
        x = s.drop(columns=[c for c in ("llm_fix_commits", "llm_recent_commits") if c != col])
        x = x.explode(col).dropna(subset=[col]).rename(columns={col: "commit_id"})
        out.append(x.assign(kind=kind))
    return pd.concat(out, ignore_index=True)


class Texts:
    """The export tables, indexed for as-of-date lookups."""

    def __init__(self):
        self.commits = pd.read_parquet(EXPORT / "commits.parquet").set_index("commit_id")
        issues = pd.read_parquet(EXPORT / "issues.parquet").set_index("issue_id")
        self.issues = issues[["title", "desc", "external_id", "created_at"]].to_dict("index")
        c = pd.read_parquet(EXPORT / "comments.parquet").sort_values("created_at", kind="stable")
        self.comments = {i: g for i, g in c.groupby("issue_id")}
        ev = pd.read_parquet(EXPORT / "issue_events.parquet").sort_values("created_at", kind="stable")
        self.events = {i: g for i, g in ev.groupby("issue_id")}

    def issue_as_of(self, issue_id: str, d: pd.Timestamp) -> dict:
        """Title and description as on date d, and the comments written before d
        (`comments`: texts; `comment_times`: their created_at)."""
        out = dict(self.issues[issue_id])
        ev = self.events.get(issue_id)
        if ev is not None:
            for field in ("title", "desc"):
                later = ev[(ev.field == field) & (ev.created_at >= d)]
                if len(later):                      # undo edits made on or after d
                    out[field] = later.iloc[0].old_value
        c = self.comments.get(issue_id)
        c = c[c.created_at < d] if c is not None else None
        out["comments"] = c.comment.tolist() if c is not None else []
        out["comment_times"] = c.created_at.tolist() if c is not None else []
        return out

    def fix_issues(self, commit_id: str, d: pd.Timestamp) -> list:
        """The issues a fix commit fixes, as on date d; issues created on or after d are left out."""
        return [self.issue_as_of(i, d) for i in self.commits.at[commit_id, "fixed_issue_ids"]
                if i in self.issues and self.issues[i]["created_at"] < d]

    def fix_item(self, commit_id: str, d: pd.Timestamp):
        """(commit message, issue text); message + issue text is the full item."""
        issue_text = ""
        for a in self.fix_issues(commit_id, d):
            issue_text += ("\n" + _s(a["title"]) + "\n" + _s(a["desc"]) + "\n"
                           + "\n".join(map(_s, a["comments"])))
        return clean_message(self.commits.at[commit_id, "message"]), issue_text

    def fix_parts(self, commit_id: str, d: pd.Timestamp) -> dict:
        """The fix item in parts, for the LLM input: message; reports [(key, title, desc)];
        comments [(key, text)] of all its issues together, oldest first."""
        issues = self.fix_issues(commit_id, d)
        comments = [(t, a["external_id"], _s(x)) for a in issues
                    for t, x in zip(a["comment_times"], a["comments"])]
        comments.sort(key=lambda c: c[0])           # stable: ties keep issue order
        return {"message": clean_message(self.commits.at[commit_id, "message"]),
                "reports": [(a["external_id"], _s(a["title"]), _s(a["desc"])) for a in issues],
                "comments": [(k, x) for _, k, x in comments]}

    def commit_item(self, commit_id: str):
        """(commit message, has a SmartSHARK issue link)."""
        c = self.commits.loc[commit_id]
        return clean_message(c.message), len(c.linked_issue_ids) > 0
