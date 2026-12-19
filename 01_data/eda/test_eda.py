"""Checks for the date logic and the closed final test.
Usage: .venv/Scripts/python.exe -m pytest 01_data/eda/test_eda.py -q
"""
from datetime import datetime

import pandas as pd
import pytest

from common import PROJECTS, REPO, prediction_dates, production_java, split_dates


def test_dates_and_split():
    d = prediction_dates(datetime(2010, 1, 11), datetime(2019, 1, 8))
    assert d[0] == datetime(2012, 7, 1) and d[-1] == datetime(2018, 7, 1)
    g = split_dates(d)
    assert [len(g[k]) for k in ("oldest", "middle", "newest")] == [6, 4, 3]
    assert max(g["oldest"]) < min(g["middle"]) < min(g["newest"])


def test_month_end_dates():
    # 31st of a month minus 6 months must not crash
    assert prediction_dates(datetime(2010, 1, 31), datetime(2018, 10, 31))


@pytest.mark.parametrize("path,keep", [
    ("framework/core/src/main/java/org/x/Foo.java", True),
    ("framework/core/src/test/java/org/x/FooTest.java", False),
    ("itests/cayenne-api/src/main/java/org/x/Bar.java", False),
    ("modeler/src/main/java/org/x/pref/_ComponentGeometry.java", False),
    ("build-tools/cayenne-regression-profiler/src/main/java/X.java", False),
    ("docs/README.md", False),
])
def test_production_filter(path, keep):
    assert production_java(path) is keep


@pytest.mark.parametrize("project", PROJECTS)
def test_final_test_is_closed(project):
    f = REPO / "data" / "processed" / f"snapshots_{project}.parquet"
    if not f.exists():
        pytest.skip("snapshots not built")
    s = pd.read_parquet(f, columns=["group_name", "label"])
    assert s[s.group_name == "newest"].label.isna().all()
    assert s[s.group_name != "newest"].label.notna().all()
