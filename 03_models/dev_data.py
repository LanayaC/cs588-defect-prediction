"""The only door to snapshot rows for modelling and evaluation.

load_dev() reads data/processed/snapshots_<project>.parquet for the oldest and/or middle
dates. The newest 3 dates are the closed final test: asking for them raises an error, and
the pyarrow row filter means their rows are never read.

methodology-v2 (IMPLEMENTED_METHODOLOGY.md):
- `label=` chooses the outcome: "label" (draft, any change by a validated fix) or "label_clean"
  (change M2: a hand-labelled bug-fix line changed the file). The chosen column is returned as
  `label`, so downstream code is the same for both. The pilot projects have no hand labels, so
  label_clean is refused for them.
- `fix_commits`: the fix commits behind each positive (label_fix_commits or label_clean_fix_commits,
  written by build_snapshots.py since methodology-v2). Used for commit-level intervals (change M3).
  Older snapshot files do not have it; then `fix_commits` is None and the statistics fall back to
  treating each positive file as its own group (with a warning).
- load_newest_features(): the newest rows WITHOUT any label column (for scoring the test dates).
- load_test(): the test labels; refuses unless PROTOCOL.md is frozen (protocol.py).
"""
import sys
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "01_data" / "eda"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))     # repo root, for seeds.py, protocol.py
from common import METHOD_PROJECTS, PILOT_PROJECTS, PROJECTS, REPO, STUDY_PROJECTS  # noqa: E402,F401

FACTS = ["loc", "methods", "max_ccn", "changes_12m", "authors_12m", "past_fixes"]
DEV_GROUPS = ("oldest", "middle")
COLUMNS = ["project", "date", "group_name", "path", "file_id", *FACTS, "label"]
KEY = ["project", "date", "group_name", "path", "file_id"]
LABELS = ("label", "label_clean")
FIX_COMMITS = {"label": "label_fix_commits", "label_clean": "label_clean_fix_commits"}
PROCESSED = REPO / "data" / "processed"


def snapshot_file(project: str) -> Path:
    f = PROCESSED / f"snapshots_{project}.parquet"
    if not f.exists():
        raise FileNotFoundError(f"{f} missing: unzip the data release into data/processed/ (README.md)")
    return f


def _check_label(project: str, label: str) -> None:
    if label not in LABELS:
        raise ValueError(f"label must be one of {LABELS}")
    if label == "label_clean" and project in PILOT_PROJECTS:
        raise ValueError(f"{project} has no hand line labels (label_clean is always 0): use label='label'")


def load_dev(project: str, groups, extra_columns=(), label: str = "label") -> pd.DataFrame:
    """Rows of `project` for the given date groups (subset of oldest/middle), outcome as int column
    `label` (from the column named by `label=`), plus `fix_commits` when the file has it.
    `extra_columns`: more snapshot columns to read, e.g. the LLM item lists or `group`."""
    groups = [groups] if isinstance(groups, str) else list(groups)
    if not groups or not set(groups) <= set(DEV_GROUPS):
        raise ValueError(f"only {DEV_GROUPS} can be loaded; the newest dates are the closed final test")
    _check_label(project, label)
    f = snapshot_file(project)
    names = set(pq.read_schema(f).names)
    if label not in names:
        raise KeyError(f"{f.name} has no column {label!r}: rebuild with the hand-labelled build")
    base = [c for c in COLUMNS if c != "label"] + [label]
    fc = FIX_COMMITS[label] if FIX_COMMITS[label] in names else None
    columns = base + [c for c in extra_columns if c not in base] + ([fc] if fc else [])
    df = pd.read_parquet(f, columns=columns, filters=[("group_name", "in", groups)])
    assert set(df.group_name) == set(groups), f"missing groups in {f.name}"
    assert df[label].notna().all(), "empty label on a development date"
    if label != "label":
        df = df.drop(columns=[c for c in ("label",) if c in df.columns]).rename(columns={label: "label"})
    df["label"] = df.label.astype(int)
    df["fix_commits"] = df.pop(fc).map(lambda v: [str(x) for x in v] if v is not None else []) if fc else None
    df.attrs["label"] = label
    return df.sort_values(["date", "path"]).reset_index(drop=True)


def load_newest_features(project: str, extra_columns=()) -> pd.DataFrame:
    """The newest (test) dates' rows with facts only: no label column is read."""
    f = snapshot_file(project)
    cols = [c for c in COLUMNS if c != "label"] + [c for c in extra_columns if c not in COLUMNS]
    assert not any(c.startswith("label") for c in cols), "label columns may not be read here"
    df = pd.read_parquet(f, columns=cols, filters=[("group_name", "in", ["newest"])])
    return df.sort_values(["date", "path"]).reset_index(drop=True)


def load_test(project: str, label: str = "label_clean", extra_columns=()) -> pd.DataFrame:
    """Newest dates with their labels. Only after PROTOCOL.md is frozen (protocol.assert_frozen).
    Method projects: data/processed/test_labels_<project>.parquet from
    `build_snapshots.py --open-test`. Pilot projects: final_dates_test/labels (opened 2026-12-15;
    old label only)."""
    import protocol
    protocol.assert_frozen("reading test labels")
    _check_label(project, label)
    x = load_newest_features(project, extra_columns)
    if project in PILOT_PROJECTS:
        f = REPO / "final_dates_test" / "labels" / f"final_labels_{project}.parquet"
    else:
        f = PROCESSED / f"test_labels_{project}.parquet"
    if not f.exists():
        raise FileNotFoundError(f"{f} missing: build it with `01_data/build_snapshots.py --open-test {project}`")
    lab = pd.read_parquet(f)
    keep = ["date", "path", "file_id", label] + [c for c in (FIX_COMMITS[label],) if c in lab.columns]
    x = x.merge(lab[keep], on=["date", "path", "file_id"], how="left", validate="1:1")
    assert x[label].notna().all(), f"{f.name} does not cover every newest file"
    x = x.rename(columns={label: "label"})
    x["label"] = x.label.astype(int)
    fc = FIX_COMMITS[label]
    x["fix_commits"] = x.pop(fc).map(lambda v: [str(c) for c in v] if v is not None else []) if fc in x else None
    x.attrs["label"] = label
    return x
