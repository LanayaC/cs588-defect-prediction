"""One model for all 12 method projects against one model per project (dev dates only; a check, not a phase).

Both are evaluated the same way: rolling over each project's middle dates, recall at 20% of lines, the same
4 learners x 3 rankings, the same tie-breaks. Only the training rows differ:
  per project   the project's own dev rows dated before the evaluated date (as in select_base.py, base_models.py);
  single model  the dev rows of ALL 12 projects dated before the evaluated date (calendar time), so the model
                of a date is shared by every project evaluated on that date.
The newest 3 dates of every project (the closed test) are never read (dev_data.load_dev).
Label: label_clean. small_pct turns the facts into percentiles within each project and date.

Outputs (git-ignored), in outputs/base_models/<name>/single_model/:
  per_date.csv     one row per project, date and method ("per project" names as in select_base.py, the single
                   model's with the prefix "single:")
  by_project.csv   per project and pair: mean recall at 20% of lines and files read, both ways, and the difference
  summary.csv      pooled over the 12 projects: both ways, single minus per project, 95% interval, Wilcoxon
Usage: .venv/Scripts/python.exe 04_eval/pooled_training.py --snapshots data/<release>/parquet
"""
import argparse
from pathlib import Path

import harness
import study
import dev_data
import pandas as pd
import select_base
import stats
from dev_data import METHOD_PROJECTS, REPO

OUT = REPO / "outputs" / "base_models"
PREFIX = "single:"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--snapshots", required=True, help="folder with snapshots_<project>.parquet")
    ap.add_argument("--name", default=None, help="output folder name; default: the release folder's name")
    ap.add_argument("--boot", type=int, default=stats.N_BOOT)
    args = ap.parse_args()
    snap = Path(args.snapshots).resolve()
    dev_data.PROCESSED = snap                    # load_dev reads this folder instead of data/processed/
    name = args.name or (snap.parent.name if snap.name == "parquet" else snap.name)
    out = OUT / name / "single_model"
    out.mkdir(parents=True, exist_ok=True)

    frames = {p: dev_data.load_dev(p, ["oldest", "middle"], label="label_clean") for p in METHOD_PROJECTS}
    pool = pd.concat(frames.values(), ignore_index=True)
    print(f"Single model trains on up to {len(pool):,} rows, {int(pool.label.sum()):,} positives, 12 projects",
          flush=True)
    own = select_base.candidates()
    single = [harness.Method(PREFIX + m.name, m.learner, m.cols, m.ranking) for m in own]
    cache, runs = {}, []
    for p, df in frames.items():
        dates = study.middle_dates(df)
        a = harness.evaluate(df, own, dates)
        b = harness.evaluate(df, single, dates, train_df=pool, fit_cache=cache)   # same seed: same tie-breaks
        runs.append((pd.concat([a[0], b[0]], ignore_index=True), {**a[1], **b[1]}, a[2]))
        print(f"  {p}: {len(dates)} middle dates", flush=True)
    metrics, found, fixes = harness.merge_runs(runs)
    metrics.to_csv(out / "per_date.csv", index=False)

    rows = []
    for m in own:
        s = harness.summarize(metrics[metrics.method.isin([m.name, PREFIX + m.name])],
                              {k: found[k] for k in (m.name, PREFIX + m.name)}, fixes, reference=m.name,
                              n_boot=args.boot)
        r = s.loc[PREFIX + m.name]
        rows.append({"pair": m.name, "per_project": s.loc[m.name, "recall_20"], "single_model": r.recall_20,
                     "difference": r.diff_vs_ref, "ci_low": r.ci_low, "ci_high": r.ci_high,
                     "wilcoxon_p": r.wilcoxon_p, "files_per_project": s.loc[m.name, "files_read"],
                     "files_single": r.files_read, "project_dates": int(r.project_dates),
                     "intervals": harness.interval_kind(s)})
    summ = pd.DataFrame(rows).set_index("pair")
    summ.to_csv(out / "summary.csv")

    pm = metrics.groupby(["project", "method"]).agg(recall_20=("recall_20", "mean"),
                                                    files_read=("files_read", "mean")).reset_index()
    pm["way"] = pm.method.str.startswith(PREFIX).map({True: "single_model", False: "per_project"})
    pm["pair"] = pm.method.str.removeprefix(PREFIX)
    by = pm.pivot_table(index=["project", "pair"], columns="way", values=["recall_20", "files_read"])
    by.columns = [f"{v}_{w}" for v, w in by.columns]
    by["difference"] = by.recall_20_single_model - by.recall_20_per_project
    by.reset_index().to_csv(out / "by_project.csv", index=False)

    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    print(f"\nPooled over the 12 projects ({summ.project_dates.max()} project-dates), recall at 20% of lines; "
          f"difference = single model minus per project, {summ.intervals.iloc[0]} 95% interval:")
    print(summ.drop(columns=["intervals", "project_dates"]).round(3).to_string())
    d = by.difference.unstack("pair")[[m.name for m in own]]
    print("\nPer project, single model minus per project:")
    print(d.loc[METHOD_PROJECTS].round(3).to_string())
    print(f"\nSingle model better on {int((d > 0).sum().sum())} of {d.size} project x pair cells; "
          f"written to {out}")


if __name__ == "__main__":
    main()
