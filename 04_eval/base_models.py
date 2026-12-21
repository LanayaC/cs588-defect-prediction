"""Train the base models on the 12 method projects of a snapshot release, report them per project, and save each
project's fitted models to share with teammates (methodology-v2, M6 and M7).

Dev dates only (oldest + middle). The newest 3 dates are the closed final test: dev_data.load_dev never reads them.
Label: label_clean. (With --projects, the pilot projects manifoldcf and cayenne would use label: no hand labels.)

1. Evaluation, as in select_base.py (Phase 3): rolling over each project's middle dates (each date is scored by
   models trained on all earlier dates of the same project): 4 learners x 3 rankings, and the 7 simple rankings.
   Pooled over the projects, with intervals against the report's setup (draft/eq1) and against the best pair, and
   the Phase 3 choice rule (select_base.choose).
2. Shared models: each learner fit once on ALL dev dates of the project (what the final test would use), saved
   with model_io (LightGBM text files, logistic regression as JSON), reloaded and checked to give the same scores.

Outputs (git-ignored), in outputs/base_models/<name>/ (name: the release folder's name):
  README.md                         for teammates: what the models are and how to load and rank with them
  models/<project>/draft.txt, small.txt, small_pct.txt, logreg.json, manifest.json
  results/per_date.csv              one row per project, middle date and method
  results/by_project.csv            per project and method: mean recall at 20% of lines and files read
  results/pooled_<group>.csv        pooled over a group (method: the 12 method projects), each method against draft/eq1
  results/pooled_<group>_vs_best.csv, results/choice_<group>.json
and outputs/base_models/base_models_<name>.zip with all of it, to share.
It does not touch outputs/study/ (select_base.py's choice file stays as it is).

Usage: .venv/Scripts/python.exe 04_eval/base_models.py --snapshots data/<release>/parquet [--projects ...]
       (default projects: the 12 method projects, common.METHOD_PROJECTS)
"""
import argparse
import hashlib
import json
import platform
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import harness
import study
import dev_data
import learners
import lightgbm as lgb
import model_io
import numpy as np
import pandas as pd
import select_base
import stats
from baselines import SIMPLE
from dev_data import FACTS, METHOD_PROJECTS, PILOT_PROJECTS, REPO

OUT = REPO / "outputs" / "base_models"
MODEL_METHODS = [m.name for m in select_base.candidates()]
SHOW = ["draft/eq1", "draft/cbs", "draft/per_line", "small/per_line", "logreg/per_line", "logreg/cbs"]
GROUPS = ("method", "data_only", "pilot")


def label_for(project: str) -> str:
    return "label" if project in PILOT_PROJECTS else "label_clean"


def group_of(project: str) -> str:
    return "method" if project in METHOD_PROJECTS else "pilot" if project in PILOT_PROJECTS else "data_only"


def sha256(f: Path) -> str:
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_info() -> dict:
    def run(*a):
        return subprocess.run(["git", *a], cwd=REPO, capture_output=True, text=True).stdout.strip()
    return {"commit": run("rev-parse", "HEAD"), "branch": run("rev-parse", "--abbrev-ref", "HEAD"),
            "uncommitted_changes": bool(run("status", "--porcelain", "--untracked-files=no"))}


def _num(v, digits):
    """A JSON-safe number: None when there is no value (a project with no positive on its middle dates)."""
    return None if pd.isna(v) else round(float(v), digits)


def dev_means(metrics: pd.DataFrame) -> pd.DataFrame:
    """Mean over a project's middle dates (dates with no positive are left out of recall, as everywhere)."""
    return metrics.groupby(["project", "method"], sort=False).agg(
        recall_20=("recall_20", "mean"), files_read=("files_read", "mean"),
        dates=("recall_20", lambda s: int(s.notna().sum()))).reset_index()


def save_models(project: str, label: str, df: pd.DataFrame, snap: Path, folder: Path, dev: pd.DataFrame,
                meta: dict) -> dict:
    folder = folder / project
    models = {}
    for name in learners.LEARNERS:
        m = learners.make(name).fit(df, FACTS)
        info = model_io.save(m, folder)
        diff = float(np.abs(model_io.load(folder / info["file"]).predict(df) - m.predict(df)).max())
        if diff > 1e-9:
            raise SystemExit(f"{project}/{info['file']}: reloaded model differs from the fitted one by {diff}")
        models[name] = {**info, "max_abs_diff_after_reload": diff}
    f = snap / f"snapshots_{project}.parquet"
    manifest = {
        "project": project, "group": group_of(project), "label": label,
        "trained_on": {"groups": ["oldest", "middle"],
                       "dates": [str(pd.Timestamp(d).date()) for d in sorted(df.date.unique())],
                       "rows": int(len(df)), "positives": int(df.label.sum())},
        "features": FACTS, "snapshots": {"file": f.name, "sha256": sha256(f)}, "models": models,
        "dev_evaluation": {
            "how": "rolling over the middle dates: each date scored by models trained on all earlier dates of this "
                   "project; recall at 20% of lines, mean over the middle dates with a positive",
            "middle_dates_with_a_positive": int(dev.dates.max()),
            "rows": {r.method: {"recall_20": _num(r.recall_20, 4), "files_read": _num(r.files_read, 1)}
                     for r in dev.itertuples()}},
        **meta}
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=1))
    return manifest


def pooled(group: str, projects, runs, res: Path, n_boot: int):
    metrics, found, fixes = harness.merge_runs([runs[p] for p in projects])
    summ = harness.summarize(metrics, found, fixes, reference="draft/eq1", n_boot=n_boot)
    summ.to_csv(res / f"pooled_{group}.csv")
    best, as_good, pick = select_base.choose(metrics, found, fixes, summ, n_boot)
    vs_best = harness.summarize(metrics[metrics.method.isin(MODEL_METHODS)], {m: found[m] for m in MODEL_METHODS},
                                fixes, reference=best, n_boot=n_boot)
    vs_best.to_csv(res / f"pooled_{group}_vs_best.csv")
    _, beats = select_base.against_simple(metrics, found, fixes, pick, n_boot)
    choice = {"group": group, "projects": list(projects), "project_dates": int(summ.project_dates.max()),
              "intervals": harness.interval_kind(summ), "best": best, "as_good_as_best": as_good, "choice": pick,
              "beats_every_simple_ranking": all(beats.values()), "beats": beats,
              "best_simple_ranking": summ.loc[SIMPLE, "recall_20"].idxmax()}
    (res / f"choice_{group}.json").write_text(json.dumps(choice, indent=1))
    return summ, vs_best, choice


README = """# Base models: one per project and learner

Built on {created} from the snapshot release `{name}` by `04_eval/base_models.py`
(branch `{branch}`, commit `{commit}`{dirty}).

Projects ({n}): {project_list}.

## What is here
- `models/<project>/`: four fitted models and a `manifest.json`.
  - `draft.txt`: the report's LightGBM (200 trees, 31 leaves, at least 20 files per leaf, learning rate 0.05).
  - `small.txt`: a smaller LightGBM (4 leaves, at least 50 files per leaf, L2 penalty 10; the number of trees is
    chosen by early stopping on the last training date).
  - `small_pct.txt`: `small` trained on the six facts as percentiles within each date.
  - `logreg.json`: logistic regression on log(1 + fact), standardised, L2 penalty 1.
  - `manifest.json`: the label, the training dates, rows and positives, the snapshot file's SHA-256, library
    versions, the git commit, and how each model ranked the project's middle dates.
- `results/`: how the models ranked files on each project's development dates (see "Results").

## How they were trained
- One model per project and learner, on all of that project's development dates (`oldest` and `middle`).
  The 3 newest dates are the closed final test: their labels were never read.
- Inputs: the six facts `loc`, `methods`, `max_ccn`, `changes_12m`, `authors_12m`, `past_fixes`.
- Label: `label_clean`: the file was changed in a hand-labelled bug-fix line by a validated bug-fix commit in
  the next 6 months.
- The score is the model's chance that the file gets a bug fix in the next 6 months. Scores of different
  projects are not on the same scale: rank files within one project and one date.
- Check `trained_on.positives` in the manifest: a model trained on few positives is weak.

## How to use them
With the repository (branch `methodology-v2`), from the repository root:
```python
import sys; sys.path[:0] = ["03_models", "04_eval"]
import model_io
from baselines import MODEL_RANKINGS
m = model_io.load("<this folder>/models/commons-math/logreg.json")   # or draft.txt, small.txt, small_pct.txt
score = m.predict(day)          # day: one date's files with the six facts (and `date` for small_pct)
key = MODEL_RANKINGS["per_line"](day, score)     # or "eq1", "cbs"; read files from the highest key down
```
Without the repository:
```python
import json, numpy as np, lightgbm as lgb
b = lgb.Booster(model_file="models/commons-math/draft.txt")                    # draft.txt or small.txt
score = b.predict(day[b.feature_name()].astype(float))
d = json.load(open("models/commons-math/logreg.json"))
x = (np.log1p(day[d["columns"]].to_numpy(float).clip(0)) - d["mean"]) / d["sd"]
score = 1 / (1 + np.exp(-(d["intercept"] + x @ np.array(d["weights"]))))
```
For `small_pct.txt`, first turn the six facts into percentiles within the date:
`day[cols].rank(method="average", pct=True)`.

The three rankings turn scores into a reading order; files are read until 20% of all lines are used:
- `per_line`: score / lines of code. Favours small files, so it reads many files.
- `eq1`: score / (1 + size percentile), the report's Equation 1. Close to the plain score order.
- `cbs` (classify before sort): the top 20% of files by score are read smallest first, then the rest by score.

## Results (development dates)
- `results/by_project.csv`: per project and method, recall at 20% of lines and files read, as the mean over the
  project's middle dates. Each middle date is scored by models trained on all earlier dates of the same project.
- `results/pooled_method.csv`: pooled over the projects, with 95% intervals against the report's setup
  (draft + Equation 1).
  `results/pooled_method_vs_best.csv` compares every pair with the best one. The intervals are {intervals}.
- `results/choice_method.json`: what the Phase 3 rule picks (the simplest pair as good as the best), and
  whether it beats every simple ranking.
- These are development results only. Which learner the study uses is decided in study_settings.py (still open when
  these files were built).
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--snapshots", required=True, help="folder with snapshots_<project>.parquet")
    ap.add_argument("--projects", nargs="+", default=METHOD_PROJECTS, help="default: the 12 method projects")
    ap.add_argument("--name", default=None, help="output folder name; default: the release folder's name")
    ap.add_argument("--boot", type=int, default=stats.N_BOOT)
    args = ap.parse_args()
    snap = Path(args.snapshots).resolve()
    dev_data.PROCESSED = snap                    # load_dev reads this folder instead of data/processed/
    projects = list(args.projects)
    missing = [p for p in projects if not (snap / f"snapshots_{p}.parquet").exists()]
    if missing:
        raise SystemExit(f"no snapshot file in {snap} for: {', '.join(missing)}")
    name = args.name or (snap.parent.name if snap.name == "parquet" else snap.name)
    out = OUT / name
    res, mod = out / "results", out / "models"
    res.mkdir(parents=True, exist_ok=True)
    git = git_info()
    meta = {"versions": {"python": platform.python_version(), "lightgbm": lgb.__version__, "numpy": np.__version__,
                         "pandas": pd.__version__},
            "code": git, "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}

    methods = select_base.candidates() + harness.simple_methods()
    runs, per_date = {}, []
    for p in projects:
        label = label_for(p)
        df = dev_data.load_dev(p, ["oldest", "middle"], label=label)
        runs[p] = harness.evaluate(df, methods, study.middle_dates(df))
        per_date.append(runs[p][0].assign(group=group_of(p), label=label))
        dev = dev_means(runs[p][0])
        man = save_models(p, label, df, snap, mod, dev[dev.method.isin(MODEL_METHODS)], meta)
        print(f"{p:22s} {group_of(p):9s} {label:11s} trained on {len(man['trained_on']['dates'])} dates, "
              f"{man['trained_on']['rows']:,} rows, {man['trained_on']['positives']:,} positives; "
              f"{int(dev.dates.max())} middle dates evaluated", flush=True)

    metrics = pd.concat(per_date, ignore_index=True)
    metrics.to_csv(res / "per_date.csv", index=False)
    by = dev_means(metrics).merge(metrics[["project", "group", "label"]].drop_duplicates(), on="project")
    by.to_csv(res / "by_project.csv", index=False)

    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    simple_best = by[by.method.isin(SIMPLE)].sort_values("recall_20").groupby("project").tail(1).set_index("project")
    model_best = by[by.method.isin(MODEL_METHODS)].sort_values("recall_20").groupby("project").tail(1) \
        .set_index("project")
    wide = by.pivot(index="project", columns="method", values="recall_20")[SHOW]
    wide["best_model_pair"] = model_best.method
    wide["best_simple"] = simple_best.method + " " + simple_best.recall_20.round(3).astype(str)
    wide.insert(0, "group", by.groupby("project").group.first())
    print("\nRecall at 20% of lines, mean over each project's middle dates (rolling; dev dates only):")
    print(wide.sort_values(["group", "project"]).round(3).to_string())

    show = ["recall_20", "files_read", "project_dates", "diff_vs_ref", "ci_low", "ci_high", "wilcoxon_p"]
    kinds = set()
    for g in GROUPS:
        ps = [p for p in projects if group_of(p) == g]
        if not ps:
            continue
        summ, vs_best, ch = pooled(g, ps, runs, res, args.boot)
        kinds.add(ch["intervals"])
        print(f"\nPooled, {g} ({len(ps)} projects, {ch['project_dates']} project-dates); against draft/eq1, "
              f"{ch['intervals']} 95% interval:")
        print(summ[[c for c in show if c in summ]].sort_values("recall_20", ascending=False).round(3).to_string())
        print(f"Best pair: {ch['best']}. As good as best: {', '.join(ch['as_good_as_best'])}. "
              f"Phase 3 rule picks: {ch['choice']} (beats every simple ranking: {ch['beats_every_simple_ranking']}; "
              f"best simple ranking {ch['best_simple_ranking']}).")
        r = vs_best.loc["logreg/per_line"] if ch["best"] != "logreg/per_line" else None
        if r is not None:
            print(f"logreg/per_line minus {ch['best']}: {r.diff_vs_ref:+.3f} [{r.ci_low:+.3f}, {r.ci_high:+.3f}]")

    (out / "README.md").write_text(README.format(
        created=meta["created_utc"][:10], name=name, n=len(projects), project_list=", ".join(projects), branch=git["branch"], commit=git["commit"][:7],
        dirty=", with uncommitted changes" if git["uncommitted_changes"] else "",
        intervals=" and ".join(sorted(kinds)) + (" (this release has no fix-commit columns)"
                                                 if kinds == {"file-level"} else "")))
    z = shutil.make_archive(str(OUT / f"base_models_{name}"), "zip", root_dir=out)
    print(f"\nModels, results and README in {out}\nZip to share: {z}")


if __name__ == "__main__":
    main()
