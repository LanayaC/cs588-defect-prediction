"""Bug reports that were open on each prediction date (change M8; weak point B9).

A report is open on date d when, as it stood on d:
  - it was created before d;
  - its status was not Resolved / Closed / Done, and its resolution was empty or "Unresolved";
  - its type was Bug.
Status, resolution and type on d are rebuilt from the issue's change events (export_tables.py exports
them since methodology-v2): the value set by the last change before d, or, if every change is later,
the value before the first change. An issue with no change event for a field kept its value all along,
so its final value is its value on d. The one case that cannot be decided: no status event, final status
resolved/closed. The report was resolved at some unknown time; it is counted as `status_unknown` and
left out (the coverage check prints how many).
The type is the reporter's type on d, NOT SmartSHARK's hand-validated type (issue_type_verified),
which was set years later and would leak the future.

Output (git-ignored): data/llm/open_reports.parquet: project, date, group_name, issue_id, external_id,
created_at, n_comments (before d)
Usage: .venv/Scripts/python.exe 02_llm/open_reports.py [--pilot] [project ...]   (default: 12 method projects)
"""
import bisect
import sys
from pathlib import Path

import pandas as pd

import llm

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "03_models"))
from dev_data import METHOD_PROJECTS, PILOT_PROJECTS, PROCESSED  # noqa: E402

EXPORT = llm.REPO / "data" / "export"
RESOLVED = {"resolved", "closed", "done"}
UNRESOLVED = {"", "unresolved", "none", "nan"}
FIELDS = {"status": ("status",), "resolution": ("resolution",), "issue_type": ("issue_type", "issuetype", "type")}


def _norm(v) -> str:
    return "" if v is None or (isinstance(v, float) and v != v) else str(v).strip().lower()


class IssueStates:
    """Status, resolution and type of every issue as of any date."""

    def __init__(self, issues: pd.DataFrame, events: pd.DataFrame):
        self.final = issues.set_index("issue_id")[["status", "resolution", "issue_type", "created_at",
                                                    "external_id", "project"]].to_dict("index")
        self.tl = {}
        ev = events[events.field.isin([f for fs in FIELDS.values() for f in fs])]
        ev = ev.sort_values("created_at", kind="stable")
        for (i, fld), g in ev.groupby(["issue_id", "field"], sort=False):
            name = next(k for k, fs in FIELDS.items() if fld in fs)
            t = self.tl.setdefault((i, name), ([], [], []))
            t[0].extend(g.created_at.tolist())
            t[1].extend(g.old_value.tolist())
            t[2].extend(g.new_value.tolist())
        for t in self.tl.values():                      # several aliases may be merged: re-sort by time
            order = sorted(range(len(t[0])), key=lambda j: t[0][j])
            for lst in t:
                lst[:] = [lst[j] for j in order]

    def value(self, issue_id, name, d):
        """(value on d, decided from events?)"""
        t = self.tl.get((issue_id, name))
        if not t:
            return self.final[issue_id][name], False
        j = bisect.bisect_left(t[0], d)                 # changes strictly before d: t[0][:j]
        return (t[2][j - 1] if j else t[1][0]), True

    def open_bug(self, issue_id, d) -> str:
        """'open', 'closed', 'not_bug', 'not_created' or 'status_unknown' on date d."""
        f = self.final[issue_id]
        if not (f["created_at"] < d):
            return "not_created"
        if _norm(self.value(issue_id, "issue_type", d)[0]) != "bug":
            return "not_bug"
        status, known = self.value(issue_id, "status", d)
        if _norm(status) in RESOLVED:
            return "closed" if known else "status_unknown"
        res, res_known = self.value(issue_id, "resolution", d)
        # a final resolution with no resolution event says nothing about d when the status events show
        # the report open on d; it is used only when neither field has events (today's state = d's state)
        if (res_known or not known) and _norm(res) not in UNRESOLVED:
            return "closed"
        return "open"


def load_states(projects) -> IssueStates:
    issues = pd.read_parquet(EXPORT / "issues.parquet")
    events = pd.read_parquet(EXPORT / "issue_events.parquet")
    issues = issues[issues.project.isin(projects)]
    return IssueStates(issues, events[events.issue_id.isin(set(issues.issue_id))])


def snapshot_dates(project: str) -> pd.DataFrame:
    """(date, group_name) of every date, newest included; no label column is read."""
    s = pd.read_parquet(PROCESSED / f"snapshots_{project}.parquet", columns=["date", "group_name"])
    return s.drop_duplicates().sort_values("date").reset_index(drop=True)


def open_reports(project: str, states: IssueStates, comments: pd.DataFrame | None = None):
    """(open reports per date, counts of every state per date)"""
    ids = [i for i, f in states.final.items() if f["project"] == project]
    times = {}
    if comments is not None:
        c = comments[comments.issue_id.isin(ids)].sort_values("created_at", kind="stable")
        times = {i: g.created_at.tolist() for i, g in c.groupby("issue_id")}
    rows, counts = [], []
    for d, grp in snapshot_dates(project).itertuples(index=False):
        st = {i: states.open_bug(i, d) for i in ids}
        c = pd.Series(st).value_counts().to_dict()
        counts.append({"project": project, "date": d, "group_name": grp, **c})
        for i, s in st.items():
            if s == "open":
                f = states.final[i]
                n = bisect.bisect_left(times.get(i, []), d) if comments is not None else None
                rows.append({"project": project, "date": d, "group_name": grp, "issue_id": i,
                             "external_id": f["external_id"], "created_at": f["created_at"], "n_comments": n})
    return pd.DataFrame(rows), pd.DataFrame(counts)


def main():
    names = [a for a in sys.argv[1:] if not a.startswith("--")]
    projects = names or (PILOT_PROJECTS if "--pilot" in sys.argv else METHOD_PROJECTS)
    states = load_states(projects)
    comments = pd.read_parquet(EXPORT / "comments.parquet", columns=["issue_id", "created_at"])
    parts, counts = [], []
    for p in projects:
        r, c = open_reports(p, states, comments)
        parts.append(r)
        counts.append(c)
        print(f"{p}: {c.date.nunique()} dates; open bug reports per date: median "
              f"{c.get('open', pd.Series([0])).median():.0f}; status unknown (left out) per date: median "
              f"{c.get('status_unknown', pd.Series([0])).fillna(0).median():.0f}", flush=True)
    out = pd.concat(parts, ignore_index=True)
    llm.LLM_DATA.mkdir(parents=True, exist_ok=True)
    out.to_parquet(llm.LLM_DATA / "open_reports.parquet", index=False)
    pd.concat(counts, ignore_index=True).fillna(0).to_csv(llm.LLM_DATA / "open_report_states.csv", index=False)
    print(f"open_reports.parquet: {len(out):,} (report, date) rows, {out.issue_id.nunique():,} reports")


if __name__ == "__main__":
    main()
