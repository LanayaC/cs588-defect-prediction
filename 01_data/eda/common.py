"""Shared helpers for the EDA (and later the pipeline).

- production_java(path): which files count as production Java (paper, Sec. 3.1)
- prediction_dates(first_commit, data_end): 1 Jan / 1 Jul dates and the
  oldest / middle / newest split (paper, Sec. 3.1, Table 2)
"""
import os
import re
from datetime import datetime
from pathlib import Path

import pandas as pd
from pymongo import MongoClient

DB_NAME = "smartshark_2_2"
# Chosen 2026-11-26 by the paper's rule (most validated bug fixes touching
# production Java); kylin skipped: only 4 usable dates, none for training.
PROJECTS = ["manifoldcf", "cayenne"]
BACKUP_PROJECTS = ["tika", "nutch"]
REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "outputs" / "eda"          # git-ignored
OUT.mkdir(parents=True, exist_ok=True)


MONGO_PORT = int(os.environ.get("SMARTSHARK_MONGO_PORT", "27017"))   # e.g. 27018 for the 4.4 restore


def db():
    return MongoClient(f"mongodb://127.0.0.1:{MONGO_PORT}")[DB_NAME]


# ---- production Java filter --------------------------------------------------
# Each rule has a name so step 3 can count what it removes.
EXCLUDE_RULES = {
    "test_dir": re.compile(r"(^|/)(src/)?(test|tests|testing|it|itests?|test-?suite|testcases?)(/|$)", re.I),
    "test_name": re.compile(r"(^|/)(Test[^/]*|[^/]*(Test|Tests|TestCase|IT))\.java$"),
    "example_dir": re.compile(r"(^|/)(examples?|samples?|demos?|tutorials?)(/|$)", re.I),
    "generated_dir": re.compile(r"(^|/)(generated|gen-src|target|build)(/|$)", re.I),
    # Cayenne cgen writes entity superclasses as _Name.java (checked by hand in step 3)
    "generated_name": re.compile(r"(^|/)_[A-Z]\w*\.java$"),
    "benchmark_dir": re.compile(r"(^|/)(benchmarks?|jmh|perf|[\w-]*profiler)(/|$)", re.I),
    "site_doc_dir": re.compile(r"(^|/)(site|xdocs|docs?)(/|$)", re.I),
}


def exclusion_reason(path: str):
    """Name of the first rule that excludes a .java path, or None if production."""
    for name, rx in EXCLUDE_RULES.items():
        if rx.search(path):
            return name
    return None


def production_java(path: str) -> bool:
    return path.endswith(".java") and exclusion_reason(path) is None


# Same filter as a MongoDB $regex, for pre-filtering inside aggregations
# (Python production_java() stays the source of truth).
JAVA_REGEX = r"\.java$"


# ---- prediction dates ------------------------------------------------------------
def _half_year_dates(start: datetime, end: datetime):
    y = start.year
    out = []
    while True:
        for m in (1, 7):
            d = datetime(y, m, 1)
            if d > end:
                return out
            if d >= start:
                out.append(d)
        y += 1


def _add_months(d: datetime, months: int) -> datetime:
    # pandas clamps the day (31 Mar - 1 month = 28/29 Feb)
    return (pd.Timestamp(d) + pd.DateOffset(months=months)).to_pydatetime()


def prediction_dates(first_commit: datetime, data_end: datetime):
    """Usable dates: >= first_commit + 2 years, and date + 6 months <= data_end."""
    start = _add_months(first_commit, 24)
    last_ok = _add_months(data_end, -6)
    return _half_year_dates(start, last_ok)


def split_dates(dates):
    """Newest 3 = final test; of the rest, earliest floor(60%) = oldest, rest = middle."""
    if len(dates) < 5:
        return {"oldest": [], "middle": [], "newest": dates[-3:]}
    test = dates[-3:]
    rest = dates[:-3]
    k = int(len(rest) * 0.6)
    return {"oldest": rest[:k], "middle": rest[k:], "newest": test}
