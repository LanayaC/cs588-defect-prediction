"""Checks for the metrics and the closed final test.
Usage: .venv/Scripts/python.exe -m pytest 04_eval/test_metrics.py -q
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from metrics import average_precision, eq1, reading_order, recall_at_budget, size_percentile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "03_models"))
from dev_data import PROJECTS, REPO, load_dev  # noqa: E402


def test_size_percentile_ties_share_highest_rank():
    assert size_percentile(pd.Series([10, 10, 20, 30])).tolist() == [0.5, 0.5, 0.75, 1.0]


def test_eq1():
    out = eq1(pd.Series([0.4, 0.4]), pd.Series([10, 30]))
    assert np.allclose(out, [0.4 / 1.5, 0.4 / 2.0])


def test_recall_stops_before_first_overflow():
    # 125 lines, budget 25: read 10 + 10 = 20; the 100-line file would pass 25, so stop
    # there, even though the last 5-line file would still fit.
    loc = pd.Series([10, 10, 100, 5])
    label = pd.Series([0, 1, 0, 1])
    rec, n_read, lines = recall_at_budget(label, loc, pd.Index([0, 1, 2, 3]))
    assert (rec, n_read, lines) == (0.5, 2, 20)


def test_recall_exact_budget_is_read():
    loc = pd.Series([20, 80])
    rec, n_read, _ = recall_at_budget(pd.Series([1, 0]), loc, pd.Index([0, 1]))
    assert (rec, n_read) == (1.0, 1)


def test_ties_go_to_smaller_file_then_path():
    key = pd.Series([1.0, 1.0, 1.0, 2.0])
    loc = pd.Series([50, 10, 10, 99])
    path = pd.Series(["c", "b", "a", "z"])
    assert reading_order(key, loc, path).tolist() == [3, 2, 1, 0]


def test_average_precision():
    # positives at ranks 1 and 3: (1/1 + 2/3) / 2
    assert average_precision(pd.Series([1, 0, 1]), pd.Index([0, 1, 2])) == pytest.approx(5 / 6)


def test_newest_dates_cannot_be_loaded():
    for groups in (["newest"], ["middle", "newest"], []):
        with pytest.raises(ValueError):
            load_dev(PROJECTS[0], groups)


@pytest.mark.parametrize("project", PROJECTS)
def test_load_dev_returns_only_development_dates(project):
    if not (REPO / "data" / "processed" / f"snapshots_{project}.parquet").exists():
        pytest.skip("snapshots not built")
    df = load_dev(project, ["oldest", "middle"])
    assert set(df.group_name) == {"oldest", "middle"}
    assert df.label.isin([0, 1]).all()
