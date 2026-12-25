"""All metrics, `llm` minus `base`, on the development dates and on the test.

Reads only committed tables: release_2026-12-22/results/{dev,test}/per_date_label_clean.csv.
Project-dates with at least one positive; 95% bootstrap over project-dates (5,000 draws, seed 0) and the
Wilcoxon signed-rank p-value. These intervals resample project-dates, not fix commits, so they differ from the
official commit-level interval of recall at 20% (04_eval/stats.py). Not corrected for testing 7 metrics.

Usage: .venv/Scripts/python.exe analysis_2026-12-23/all_metrics.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "release_2026-12-22" / "results"
METRICS = ["recall_10", "recall_20", "recall_30", "popt", "ap", "clean_before_first", "commits_found"]
DRAWS, SEED = 5000, 0


def compare(path: Path, llm: str, base: str) -> pd.DataFrame:
    d = pd.read_csv(path)
    d = d[d.positives > 0]
    w = d.pivot_table(index=["project", "date"], columns="method", values=METRICS)
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, len(w), size=(DRAWS, len(w)))
    rows = []
    for m in METRICS:
        diff = (w[(m, llm)] - w[(m, base)]).to_numpy()
        boots = diff[idx].mean(axis=1)
        nz = diff[diff != 0]
        rows.append(dict(metric=m, project_dates=len(diff), llm=w[(m, llm)].mean(), base=w[(m, base)].mean(),
                         diff=diff.mean(), ci_low=np.quantile(boots, 0.025), ci_high=np.quantile(boots, 0.975),
                         better=int((diff > 0).sum()), worse=int((diff < 0).sum()),
                         wilcoxon_p=wilcoxon(nz).pvalue if len(nz) else np.nan))
    return pd.DataFrame(rows)


def methods(path: Path) -> list:
    return sorted(pd.read_csv(path).method.unique())


if __name__ == "__main__":
    pd.set_option("display.width", 160)
    for split in ("dev", "test"):
        path = RES / split / "per_date_label_clean.csv"
        ms = methods(path)
        llm = "llm" if "llm" in ms else "history:llm"
        print(f"\n== {split}: {llm} minus base ({path.relative_to(ROOT)})")
        print(compare(path, llm, "base").round(4).to_string(index=False))
