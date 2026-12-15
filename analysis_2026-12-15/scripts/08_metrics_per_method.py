"""Precision, F1, effort curve score, clean files before the first buggy one, recall at k and average precision for every method.
Run with the repository virtual environment: .venv/bin/python analysis_2026-12-15/scripts/08_metrics_per_method.py"""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]          # repository root
OUTC = ROOT / "analysis_2026-12-15" / "outcomes"
os.chdir(ROOT); sys.path[:0] = [str(ROOT / "04_eval"), str(ROOT / "03_models")]
import numpy as np, pandas as pd
import final_test as ft, seeds
from selector import Day
pd.set_option("display.width", 250)
def area(o, y, loc):
    x = np.r_[0, np.cumsum(loc[o]) / loc.sum()]; f = np.r_[0, np.cumsum(y[o]) / y.sum()]
    return np.trapezoid(f, x)
def metrics(day, score):
    y, loc = day.y, day.loc; P = y.sum()
    o = day.order(score); n = np.searchsorted(np.cumsum(loc[o]) > day.limit, True)
    found = y[o[:n]].sum(); prec = found / n if n else 0; rec = found / P
    first = np.flatnonzero(y[o] == 1); ifa = first[0] if len(first) else len(y)
    best = np.lexsort((loc, -y)); worst = np.lexsort((-loc, y))
    popt = 1 - (area(best, y, loc) - area(o, y, loc)) / (area(best, y, loc) - area(worst, y, loc))
    so = np.lexsort((day.path_rank, -score))            # score order, size ignored
    k = int(P)
    rec_k_score = y[so[:k]].sum() / P; rec_k_read = y[o[:k]].sum() / P
    ap = np.mean((np.cumsum(y[so]) / np.arange(1, len(y) + 1))[y[so] == 1])
    return dict(found=found, positives=P, files_read=n, recall20=rec, precision20=prec, f1_20=2 * prec * rec / (prec + rec) if found else 0,
                first_false_alarms=ifa, popt=popt, recall_at_k_score_order=rec_k_score, recall_at_k_reading_order=rec_k_read, avg_precision=ap)
def mean_of(day, s):
    ss = s if isinstance(s, list) else [s]
    return {k: np.mean([metrics(day, v)[k] for v in ss]) for k in metrics(day, ss[0])}
rows = []
for p in ft.PROJECTS:
    df = ft.load(p)
    dev = pd.read_parquet(f"outputs/03_models/base_scores_{p}.parquet").rename(columns={"score": "base"})
    for d, g in dev.groupby("date"):
        g = g.reset_index(drop=True); rows.append(dict(project=p, dates="development", method="base model only", date=d, **metrics(Day(g), g.base.to_numpy())))
    tr = df[df.group_name != "newest"]
    models = {(k, v): ft.train_rescore(tr, k, v) for k in ft.KINDS for v in ("p", "ctrl")}
    bm = ft.train_base(tr); rng = np.random.default_rng(seeds.BOOTSTRAP)
    for d in sorted(df[df.group_name == "newest"].date.unique()):
        x = df[df.date == d].reset_index(drop=True); x["base"] = bm.predict_proba(x[ft.FACTS])[:, 1]
        x = ft.rescore(x, models); day = Day(x); x = ft.selector_inputs(x, day)
        sc = ft.method_scores(x, day, "quantile", p, models, rng)
        for m in ft.METHODS:
            rows.append(dict(project=p, dates="final test", method=m, date=d, **mean_of(day, sc[m])))
r = pd.DataFrame(rows)
r.to_csv(OUTC / "metrics_per_method_per_date.csv", index=False)
agg = r.groupby(["project", "dates", "method"], sort=False).agg(
    found=("found", "sum"), positives=("positives", "sum"), files_read=("files_read", "sum"),
    recall20_pooled=("recall20", lambda s: np.nan), precision20_mean=("precision20", "mean"), f1_20_mean=("f1_20", "mean"),
    first_false_alarms_mean=("first_false_alarms", "mean"), popt_mean=("popt", "mean"),
    recall_at_k_score_order_mean=("recall_at_k_score_order", "mean"), recall_at_k_reading_order_mean=("recall_at_k_reading_order", "mean"),
    avg_precision_mean=("avg_precision", "mean")).reset_index()
agg["recall20_pooled"] = agg.found / agg.positives
agg["precision20_pooled"] = agg.found / agg.files_read
print(agg.round(3).to_string(index=False))
print()
print(r[r.method.isin(["none", "base model only"])][["project", "dates", "date", "positives", "files_read", "found", "recall20", "precision20", "first_false_alarms", "recall_at_k_score_order", "recall_at_k_reading_order", "avg_precision"]].round(3).to_string(index=False))
