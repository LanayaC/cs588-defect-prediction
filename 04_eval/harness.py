"""Evaluation harness (change M3): every method on every evaluation date, one tie rule, one table.

A method is a learner + its input columns + a ranking (baselines.MODEL_RANKINGS), or a simple
ranking with no model (baselines.SIMPLE). For each evaluation date d of a project:
  rolling   the learner is trained on every date before d (dev dates only; every earlier date's
            6-month label window ends by d, so nothing from after d is used)
  fixed     trained on the oldest dates only (the draft's split; with the draft learner, eq1 and
            tie_rule="size" it reproduces the draft's evaluate_base.py, on branch old-method)
A (learner, columns) pair is fitted once per date and shared by its rankings. With train_df (one model for
all projects, study.training_rows), the same rules apply to the pooled rows of every project.

Outputs of evaluate():
  metrics   one row per (project, date, method): metrics.date_metrics
  found     {method: {(project, date): P(read within 20%) per positive file}}
  fixes     {(project, date): fix-commit lists of the positives, same order}
summarize() then gives the mean over project-dates per method and, against a reference method,
the commit-level bootstrap interval (stats.py), the Wilcoxon test and Cliff's delta.
"""
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "03_models"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import learners  # noqa: E402
import seeds  # noqa: E402
import stats  # noqa: E402
from baselines import MODEL_RANKINGS, SIMPLE, simple_rankings  # noqa: E402
from metrics import date_metrics  # noqa: E402

N_RANDOM = 20                       # random reading orders per date for the random baseline


@dataclass(frozen=True)
class Method:
    name: str
    learner: str | None = None       # learners.LEARNERS key; None for a simple ranking
    cols: tuple = field(default_factory=tuple)
    ranking: str = "per_line"        # MODEL_RANKINGS key, or the SIMPLE name for a simple ranking


def simple_methods(names=SIMPLE):
    return [Method(n, None, (), n) for n in names]


def _fix_lists(day):
    if "fix_commits" in day and day.fix_commits.notna().all():
        return [list(x) for x in day.loc[day.label == 1, "fix_commits"]]
    return [[] for _ in range(int(day.label.sum()))]


def evaluate(df: pd.DataFrame, methods, eval_dates, mode="rolling", tie_rule="random",
             seed=seeds.RANDOM_BASELINE, train_dates=None, keep_scores=False, train_df=None, fit_cache=None):
    """df: rows of ONE project (dev rows, plus the evaluation rows if they are separate), with label,
    loc, path, date, the method columns and optionally fix_commits.
    train_dates: in mode 'fixed', the dates to train on (default: group_name == 'oldest').
    train_df: rows to train on instead of df's own, e.g. the dev rows of all projects (one model for all
    projects); the same date rule applies (rolling: only dates before the evaluated date; fixed: train_dates).
    fit_cache: a dict shared between calls with the same train_df, so a model is fit once for all projects;
    keyed by (learner, columns, date) in rolling mode and (learner, columns, training dates) in fixed mode.
    Only with train_df: each project's own rows would give a different model under the same key."""
    if fit_cache is not None and train_df is None:
        raise ValueError("fit_cache needs train_df: per-project models must not be shared between projects")
    project = df.project.iloc[0]
    rng = np.random.default_rng(seed)
    rows, found, fixes, scores = [], {m.name: {} for m in methods}, {}, []
    for d in sorted(eval_dates):
        day = df[df.date == d].reset_index(drop=True)
        src = df if train_df is None else train_df
        if mode == "rolling":
            tr = src[src.date < d]
        else:
            tr = src[src.date.isin(train_dates)] if train_dates is not None else src[src.group_name == "oldest"]
        fixes[(project, d)] = _fix_lists(day)
        pos = day.label.to_numpy() == 1
        fitted = {}
        simple = simple_rankings(day, rng)
        for m in methods:
            if m.learner is None:
                if m.ranking == "random":
                    reps = [date_metrics(day, rng.random(len(day)), tie_rule=tie_rule, rng=rng) for _ in range(N_RANDOM)]
                    met = {k: float(np.nanmean([r[k] for r in reps])) for k in reps[0]}
                    found[m.name][(project, d)] = np.full(int(pos.sum()), met["recall_20"])
                    rows.append({"project": project, "date": d, "method": m.name, **met})
                    continue
                key = simple[m.ranking]
            else:
                fk = (m.learner, m.cols)
                if fk not in fitted:
                    ck = (m.learner, m.cols, d if mode == "rolling" else
                          ("fixed", tuple(sorted(train_dates)) if train_dates is not None else "oldest"))
                    if fit_cache is not None and ck in fit_cache:
                        model = fit_cache[ck]
                    else:
                        model = learners.make(m.learner).fit(tr, list(m.cols))
                        if fit_cache is not None:
                            fit_cache[ck] = model
                    fitted[fk] = model.predict(day)
                key = MODEL_RANKINGS[m.ranking](day, fitted[fk])
                if keep_scores:
                    scores.append(day[["project", "date", "path", "file_id", "loc", "label"]].assign(
                        method=m.name, score=fitted[fk], key=key))
            met = date_metrics(day, key, tie_rule=tie_rule, rng=rng)
            found[m.name][(project, d)] = stats.found_vector(day, key, tie_rule=tie_rule, rng=rng)[pos]
            rows.append({"project": project, "date": d, "method": m.name, **met})
    out = pd.DataFrame(rows)
    if keep_scores:
        return out, found, fixes, (pd.concat(scores, ignore_index=True) if scores else pd.DataFrame())
    return out, found, fixes


def merge_runs(runs):
    """Combine evaluate() results of several projects: (metrics, found, fixes)."""
    metrics = pd.concat([r[0] for r in runs], ignore_index=True)
    found, fixes = {}, {}
    for r in runs:
        for m, v in r[1].items():
            found.setdefault(m, {}).update(v)
        fixes.update(r[2])
    return metrics, found, fixes


def summarize(metrics: pd.DataFrame, found: dict, fixes: dict, reference: str | None = None,
              n_boot=stats.N_BOOT, metric_cols=("recall_10", "recall_20", "recall_30", "files_read",
                                                "clean_before_first", "popt", "commits_found", "ap")):
    """Mean over project-dates (dates with no positives are left out of recall means), and against
    `reference`: mean difference in recall at 20% with a commit-level interval, Wilcoxon, Cliff's delta."""
    cols = [c for c in metric_cols if c in metrics]
    summ = metrics.groupby("method", sort=False)[cols].mean()
    summ["project_dates"] = metrics.groupby("method", sort=False).recall_20.apply(lambda s: int(s.notna().sum()))
    summ["found_files"] = [float(sum(v.sum() for v in found[m].values())) for m in summ.index]
    summ["positives"] = [int(sum(len(v) for v in found[m].values())) for m in summ.index]
    if reference is None:
        return summ
    projects = metrics.groupby("project").date.apply(lambda s: sorted(set(s))).to_dict()
    ref = metrics[metrics.method == reference].set_index(["project", "date"]).recall_20
    extra = []
    for m in summ.index:
        cur = metrics[metrics.method == m].set_index(["project", "date"]).recall_20
        a, b = cur.align(ref, join="inner")
        if m == reference:
            extra.append({"diff_vs_ref": 0.0, "ci_low": np.nan, "ci_high": np.nan, "wilcoxon_p": np.nan,
                          "cliffs_delta": np.nan, "grouped_by_commits": np.nan})
            continue
        point, lo, hi, grouped = stats.commit_bootstrap_diff(found[m], found[reference], fixes, projects,
                                                             n_boot=n_boot)
        w = stats.wilcoxon(a.to_numpy(), b.to_numpy())
        extra.append({"diff_vs_ref": point, "ci_low": lo, "ci_high": hi, "wilcoxon_p": w["p"],
                      "cliffs_delta": stats.cliffs_delta(a.to_numpy(), b.to_numpy()), "grouped_by_commits": grouped})
    return summ.join(pd.DataFrame(extra, index=summ.index))


def interval_kind(summ: pd.DataFrame) -> str:
    """'commit-level' or 'file-level': what the intervals in a summarize() table were grouped by. Snapshots
    without the fix-commit columns fall back to file-level, and printed headers must say so."""
    g = summ["grouped_by_commits"].dropna() if "grouped_by_commits" in summ else pd.Series(dtype=object)
    return "commit-level" if len(g) and g.astype(bool).all() else "file-level"
