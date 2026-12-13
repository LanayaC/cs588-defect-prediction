"""The only door to snapshot rows for modelling and evaluation.

load_dev() reads data/processed/snapshots_<project>.parquet for the oldest and/or middle
dates. The newest 3 dates are the closed final test: asking for them raises an error, and
the pyarrow row filter means their rows are never read.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "01_data" / "eda"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))     # repo root, for seeds.py
from common import PROJECTS, REPO  # noqa: E402,F401  (PROJECTS re-exported)

FACTS = ["loc", "methods", "max_ccn", "changes_12m", "authors_12m", "past_fixes"]
DEV_GROUPS = ("oldest", "middle")
COLUMNS = ["project", "date", "group_name", "path", "file_id", *FACTS, "label"]


def load_dev(project: str, groups, extra_columns=()) -> pd.DataFrame:
    """Rows of `project` for the given date groups (subset of oldest/middle), label as int.
    `extra_columns`: more snapshot columns to read, e.g. the LLM item lists."""
    groups = [groups] if isinstance(groups, str) else list(groups)
    if not groups or not set(groups) <= set(DEV_GROUPS):
        raise ValueError(f"only {DEV_GROUPS} can be loaded; the newest dates are the closed final test")
    f = REPO / "data" / "processed" / f"snapshots_{project}.parquet"
    columns = COLUMNS + [c for c in extra_columns if c not in COLUMNS]
    df = pd.read_parquet(f, columns=columns, filters=[("group_name", "in", groups)])
    assert set(df.group_name) == set(groups), f"missing groups in {f.name}"
    assert df.label.notna().all(), "empty label on a development date"
    df["label"] = df.label.astype(int)
    return df.sort_values(["date", "path"]).reset_index(drop=True)
