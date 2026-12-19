"""Evaluate the base model on the middle dates (the newest 3 dates stay closed).

Rankings per date:
  eq1             s / (1 + size percentile)     (paper, Eq. 1)
  plain           s
  score_per_loc   s / LOC
  smallest_first  fewest lines first
  random          random order, 20 repeats (seed 42), averaged
Metrics per date: recall at 20% of lines (stop before the first file that would go past
the budget) and average precision, on the same reading order (see metrics.py).
Project results are means over its middle dates.

Input:  outputs/03_models/base_scores_<project>.parquet  (from 03_models/base_model.py)
Output: outputs/04_eval/base_middle_per_date.csv, outputs/04_eval/base_middle_summary.csv
Usage:  .venv/Scripts/python.exe 04_eval/evaluate_base.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "03_models"))
from dev_data import PROJECTS, REPO, load_dev  # noqa: E402
import seeds  # noqa: E402  (repo root, put on sys.path by dev_data)
from metrics import average_precision, eq1, reading_order, recall_at_budget  # noqa: E402

N_RANDOM = 20
SCORES = REPO / "outputs" / "03_models"
OUT = REPO / "outputs" / "04_eval"
RANKINGS = {   # name -> (key, ascending)
    "eq1": lambda d: (eq1(d.score, d["loc"]), False),
    "plain": lambda d: (d.score, False),
    "score_per_loc": lambda d: (d.score / d["loc"].clip(lower=1), False),
    "smallest_first": lambda d: (d["loc"], True),
}
ORDER = [*RANKINGS, "random"]


def evaluate_date(day: pd.DataFrame, rng: np.random.Generator) -> dict:
    r = {"files": len(day), "positives": int(day.label.sum())}
    for name, make in RANKINGS.items():
        key, asc = make(day)
        order = reading_order(key, day["loc"], day.path, asc)
        r[f"recall_{name}"], r[f"read_{name}"], _ = recall_at_budget(day.label, day["loc"], order)
        r[f"ap_{name}"] = average_precision(day.label, order)
    rec, ap, read = [], [], []
    for _ in range(N_RANDOM):
        order = reading_order(pd.Series(rng.random(len(day)), index=day.index), day["loc"], day.path)
        recall, n_read, _ = recall_at_budget(day.label, day["loc"], order)
        rec.append(recall)
        read.append(n_read)
        ap.append(average_precision(day.label, order))
    r["recall_random"], r["read_random"], r["ap_random"] = np.mean(rec), np.mean(read), np.mean(ap)
    return r


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for p in PROJECTS:
        sc = pd.read_parquet(SCORES / f"base_scores_{p}.parquet")
        mid = load_dev(p, "middle")
        # the score file must cover exactly the middle dates and files
        assert sorted(sc.date.unique()) == sorted(mid.date.unique()), "score file dates != middle dates"
        assert len(sc) == len(mid) and int(sc.label.sum()) == int(mid.label.sum())
        rng = np.random.default_rng(seeds.RANDOM_BASELINE)
        for d, day in sc.groupby("date", sort=True):
            rows.append({"project": p, "date": d.date(), **evaluate_date(day.reset_index(drop=True), rng)})
    per = pd.DataFrame(rows)
    per.to_csv(OUT / "base_middle_per_date.csv", index=False)

    summary = pd.DataFrame({
        (p, m): [per.loc[per.project == p, f"{m}_{name}"].mean() for name in ORDER]
        for p in PROJECTS for m in ("recall", "ap", "read")}, index=ORDER)
    summary.columns = pd.MultiIndex.from_tuples(summary.columns)
    summary.to_csv(OUT / "base_middle_summary.csv")

    pd.set_option("display.width", 220)
    pd.set_option("display.max_columns", 40)
    print("per middle date: recall@20% of lines (files read)")
    show = per[["project", "date", "files", "positives"]].copy()
    for name in ORDER:
        show[name] = [f"{a:.3f} ({b:.0f})" for a, b in zip(per[f"recall_{name}"], per[f"read_{name}"])]
    print(show.to_string(index=False))
    print("\nmean over middle dates (recall = recall@20% of lines, ap = average precision, "
          "read = files read within the budget):")
    print(summary.round(3).to_string())


if __name__ == "__main__":
    main()
