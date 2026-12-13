"""Ranking and metrics for one prediction date (all inputs share one pandas index).

- size_percentile: share of files on the date with at most as many lines (ties share
  the highest rank), so values are in (0, 1].
- eq1: s / (1 + size percentile)  (paper, Eq. 1).
- reading_order: files sorted by a key; ties go to the smaller file, then the path
  (same rule as 01_data/eda/03_snapshot_eda.py).
- recall_at_budget: read from the top and stop BEFORE the first file that would take
  the lines read past 20% of the date's lines (later small files are not skipped to).
- average_precision: mean of precision@k over the positions of the positives, on the
  same reading order.
"""
import numpy as np
import pandas as pd

BUDGET = 0.2


def size_percentile(loc: pd.Series) -> pd.Series:
    return loc.rank(method="max", pct=True)


def eq1(score: pd.Series, loc: pd.Series) -> pd.Series:
    return score / (1 + size_percentile(loc))


def reading_order(key: pd.Series, loc: pd.Series, path: pd.Series, ascending=False) -> pd.Index:
    d = pd.DataFrame({"k": key, "loc": loc, "path": path})
    return d.sort_values(["k", "loc", "path"], ascending=[ascending, True, True]).index


def recall_at_budget(label: pd.Series, loc: pd.Series, order: pd.Index, budget=BUDGET):
    """Returns (recall, files read, lines read)."""
    y = label.loc[order].to_numpy()
    lines = loc.loc[order].to_numpy()
    over = np.flatnonzero(np.cumsum(lines) > budget * lines.sum())
    n = int(over[0]) if len(over) else len(lines)
    pos = y.sum()
    return (y[:n].sum() / pos if pos else np.nan), n, int(lines[:n].sum())


def average_precision(label: pd.Series, order: pd.Index) -> float:
    y = label.loc[order].to_numpy()
    if y.sum() == 0:
        return np.nan
    precision_at_k = np.cumsum(y) / np.arange(1, len(y) + 1)
    return float(precision_at_k[y == 1].mean())
