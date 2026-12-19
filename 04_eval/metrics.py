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

methodology-v2 (IMPLEMENTED_METHODOLOGY.md, change M3):
- date_metrics: every metric of one ranking on one date, under ONE tie rule for all rankings:
  files with equal keys are read in random order, and each metric is the mean over N_TIEBREAKS
  random tie-breaks (fixed seed). The draft rule (smaller file first) gave simple rankings a hidden
  file-size bonus (weak point C4). tie_rule="size" reproduces the draft rule.
- Metrics: recall at 10/20/30% of lines, files and lines read at 20%, clean files read before the
  first positive, Popt (effort-aware area, Mende & Koschke), average precision, and the share of
  the date's fix commits with at least one file read at 20% (needs fix_commits).
"""
import numpy as np
import pandas as pd

BUDGET = 0.2
BUDGETS = (0.1, 0.2, 0.3)
N_TIEBREAKS = 20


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


# ---------------------------------------------------------------- methodology-v2
def popt(label: np.ndarray, lines: np.ndarray) -> float:
    """Normalised Popt of a reading order (arrays already in that order): 1 - (optimal area - area) /
    (optimal area - worst area), areas under cumulative share of positives vs share of lines read.
    Optimal: positives first, smallest first; worst: negatives first, then positives largest first."""
    y = np.asarray(label, float)
    w = np.asarray(lines, float).clip(min=1)
    if y.sum() == 0:
        return np.nan

    def area(yy, ww):
        x = np.concatenate([[0], np.cumsum(ww) / ww.sum()])
        c = np.concatenate([[0], np.cumsum(yy) / yy.sum()])
        return float(np.sum((x[1:] - x[:-1]) * (c[1:] + c[:-1]) / 2))
    density = y / w
    opt = np.lexsort((w, -density))                 # highest density first
    worst = np.lexsort((-w, density))               # lowest density first, largest first
    a, a_opt, a_worst = area(y, w), area(y[opt], w[opt]), area(y[worst], w[worst])
    return 1.0 - (a_opt - a) / (a_opt - a_worst) if a_opt > a_worst else np.nan


def _one_order(y, lines, commits, budgets):
    out = {}
    total = lines.sum()
    cum = np.cumsum(lines)
    pos = y.sum()
    for b in budgets:
        over = np.flatnonzero(cum > b * total)
        n = int(over[0]) if len(over) else len(lines)
        tag = int(round(b * 100))
        out[f"recall_{tag}"] = y[:n].sum() / pos if pos else np.nan
        if b == BUDGET:
            out["files_read"] = n
            out["lines_read"] = int(lines[:n].sum())
            if commits is not None:
                all_c = set(c for x in commits for c in x)
                read_c = set(c for x in commits[:n] for c in x)
                out["commits_found"] = len(read_c) / len(all_c) if all_c else np.nan
    first = np.flatnonzero(y == 1)
    out["clean_before_first"] = int(first[0]) if len(first) else len(y)
    out["popt"] = popt(y, lines)
    out["ap"] = float((np.cumsum(y) / np.arange(1, len(y) + 1))[y == 1].mean()) if pos else np.nan
    return out


def date_metrics(day: pd.DataFrame, key, ascending: bool = False, tie_rule: str = "random",
                 rng: np.random.Generator | None = None, n_tiebreaks: int = N_TIEBREAKS,
                 budgets=BUDGETS) -> dict:
    """All metrics of reading `day` (columns label, loc, path; fix_commits optional) by `key`
    (higher first unless ascending). tie_rule "random": mean over n_tiebreaks random tie-breaks
    (only drawn when the key has ties); "size": the draft rule (smaller file, then path)."""
    key = pd.Series(np.asarray(key, float), index=day.index)
    k = -key.to_numpy() if not ascending else key.to_numpy()
    y = day.label.to_numpy().astype(int)
    lines = day["loc"].to_numpy().astype(float)
    commits = list(day.fix_commits) if "fix_commits" in day and day.fix_commits.notna().all() else None
    if tie_rule == "size":
        idx = np.lexsort((day.path.to_numpy(), lines, k))
        orders = [idx]
    elif len(np.unique(k)) == len(k):
        orders = [np.argsort(k, kind="stable")]
    else:
        rng = rng or np.random.default_rng(0)
        orders = [np.lexsort((rng.random(len(k)), k)) for _ in range(n_tiebreaks)]
    rows = [_one_order(y[o], lines[o], [commits[i] for i in o] if commits else None, budgets) for o in orders]
    out = {m: float(np.nanmean([r[m] for r in rows])) if not all(np.isnan(r[m]) for r in rows) else np.nan
           for m in rows[0]}
    out.update(files=len(day), positives=int(y.sum()))
    return out
