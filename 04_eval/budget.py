"""Budget curves (methodology-v2, M14 as revised on 2026-12-19): when the LLM may read only part of the
files, does reading the files the base model scores highest beat reading random files?

Nothing learned does the picking (no selector, no ridge model). The LLM is run once, on every file that has
something to read (the 100% budget); a smaller budget is simulated by hiding the answers of the files that
were not picked and scoring again.

On each evaluation date, for a budget b:
  readable  files with at least one history item (n_commit_items + n_fix_items > 0; reports arm: n_reports > 0)
  K         max(1, floor(b x production files on the date)), capped at the number of readable files
  top       the K readable files with the highest BASE-model score (the raw score, not the size-adjusted
            ranking); ties: smaller file first, then path
  random    K readable files drawn at random; `draws` draws per date (seed seeds.BUDGET), averaged
Scores after picking (one learner, the same training rows and settings for all three models; with
--training all_projects the rows are the earlier dev dates of all the projects of the run):
  picked files, and files with nothing to read     the arm's `llm` model   (six facts + counts + LLM facts)
  readable files that were not picked              the arm's `counts` model (six facts + counts)
A file with nothing to read has LLM facts that are known to be 0 without any LLM call, so it is scored by the
`llm` model at every budget. Hence the 100% budget IS the `llm` row of Phase 5, and a budget changes only
whose LLM answers are used. Ranking and tie rule as everywhere else (harness.py).

Reported per budget (outputs/study/budget_<arm>/ on dev dates; outputs/study/test/ in the final test):
  recall at 20% of lines (and the other date metrics) of top and random, with base, counts and llm as references;
  top minus random with a commit-level 95% interval (file-level when the snapshots lack the fix-commit
  columns), Wilcoxon and Cliff's delta;
  the spread of random over its draws (2.5% and 97.5% quantiles of the mean over project-dates);
  files read by the LLM (mean K), the share of readable files read, and LLM items read (sum of item counts
  of the picked files: the calls a team would pay for, before deduplication).
These comparisons are secondary (study_settings.py): the primary comparison is the 100% budget (`llm`) against base.

Usage: .venv/Scripts/python.exe 04_eval/budget.py [--arm history] [--draws 20] [--budgets 0.05 0.1 0.2 0.5 1]
       [--pilot] [--label ...] [--projects ...] [--learner ...] [--ranking ...] [--boot N]
       [--training per_project|all_projects] [--out DIR]
"""
import math

import numpy as np
import pandas as pd

import harness
import learners
import seeds
import stats
import study
from arm_controls import ARMS, attach
from baselines import MODEL_RANKINGS
from dev_data import FACTS
from metrics import date_metrics

BUDGETS = (0.05, 0.10, 0.20, 0.50, 1.00)
N_DRAWS = 20


def budget_tag(b: float) -> str:
    return f"{int(round(b * 100)):03d}"


def n_to_read(n_files: int, n_readable: int, b: float) -> int:
    """K: b of the production files on the date (at least one), capped at the readable files."""
    if n_readable <= 0:
        return 0
    return min(n_readable, max(1, math.floor(b * n_files + 1e-9)))


def pick_top(day: pd.DataFrame, base_score, readable, k: int) -> np.ndarray:
    """Mask of the k readable files with the highest base score (ties: smaller file, then path)."""
    idx = np.flatnonzero(readable)
    order = np.lexsort((day.path.to_numpy()[idx], day["loc"].to_numpy()[idx], -np.asarray(base_score)[idx]))
    mask = np.zeros(len(day), bool)
    mask[idx[order[:k]]] = True
    return mask


def pick_random(readable, k: int, rng) -> np.ndarray:
    idx = np.flatnonzero(readable)
    mask = np.zeros(len(readable), bool)
    if k:
        mask[rng.choice(idx, size=k, replace=False)] = True
    return mask


def mixed_score(llm_score, counts_score, readable, picked) -> np.ndarray:
    """llm score for picked files and for files with nothing to read; counts score for the readable files
    whose answers are hidden."""
    s = np.asarray(llm_score, float).copy()
    hidden = np.asarray(readable) & ~np.asarray(picked)
    s[hidden] = np.asarray(counts_score, float)[hidden]
    return s


def evaluate_budgets(df: pd.DataFrame, arm: str, learner: str, ranking: str, eval_dates, mode="rolling",
                     train_dates=None, budgets=BUDGETS, draws=N_DRAWS, tie_rule="random", seed=seeds.BUDGET,
                     train_df=None, fit_cache=None):
    """df: rows of ONE project with the arm's facts attached (arm_controls.attach).
    train_df, fit_cache: as in harness.evaluate (one model for all projects; study.training_rows).
    Returns (metrics, found, fixes, draw_rows) in harness.evaluate's form; methods are
    base, counts, llm, top_<b>, random_<b> for every budget below 100% (the 100% budget is `llm`)."""
    if fit_cache is not None and train_df is None:
        raise ValueError("fit_cache needs train_df: per-project models must not be shared between projects")
    a = ARMS[arm]
    cols = {"base": list(FACTS), "counts": list(FACTS) + a["counts"], "llm": list(FACTS) + a["counts"] + a["llm"]}
    project = df.project.iloc[0]
    rng = np.random.default_rng(seed)
    rows, found, fixes, draw_rows = [], {}, {}, []

    def record(name, d, day, score, extra=None, draws_scores=None):
        pos = day.label.to_numpy() == 1
        if draws_scores is None:
            key = MODEL_RANKINGS[ranking](day, score)
            met = date_metrics(day, key, tie_rule=tie_rule, rng=rng)
            f = stats.found_vector(day, key, tie_rule=tie_rule, rng=rng)[pos]
        else:                                          # random picking: average over the draws
            mets, fs = [], []
            for j, s in enumerate(draws_scores):
                key = MODEL_RANKINGS[ranking](day, s)
                mets.append(date_metrics(day, key, tie_rule=tie_rule, rng=rng))
                fs.append(stats.found_vector(day, key, tie_rule=tie_rule, rng=rng)[pos])
                draw_rows.append({"project": project, "date": d, "method": name, "draw": j,
                                  "recall_20": mets[-1]["recall_20"]})
            met = {k: float(np.nanmean([m[k] for m in mets])) for k in mets[0]}
            f = np.mean(fs, axis=0) if fs else np.zeros(int(pos.sum()))
        found.setdefault(name, {})[(project, d)] = f
        rows.append({"project": project, "date": d, "method": name, **met, **(extra or {})})

    src = df if train_df is None else train_df

    def model(c, d, tr):
        ck = ("budget", learner, tuple(c), d if mode == "rolling" else
              ("fixed", tuple(sorted(train_dates)) if train_dates is not None else "oldest"))
        if fit_cache is not None and ck in fit_cache:
            return fit_cache[ck]
        m = learners.make(learner).fit(tr, c)
        if fit_cache is not None:
            fit_cache[ck] = m
        return m

    for d in sorted(eval_dates):
        day = df[df.date == d].reset_index(drop=True)
        if mode == "rolling":
            tr = src[src.date < d]
        else:
            tr = src[src.date.isin(train_dates)] if train_dates is not None else src[src.group_name == "oldest"]
        fixes[(project, d)] = harness._fix_lists(day)
        sc = {n: model(c, d, tr).predict(day) for n, c in cols.items()}
        items = day[a["counts"]].sum(axis=1).to_numpy()
        readable = items > 0
        n_read = int(readable.sum())
        all_items = float(items.sum())
        for n in ("base", "counts", "llm"):
            ex = {"llm_files": n_read if n == "llm" else 0, "llm_items": all_items if n == "llm" else 0.0}
            record(n, d, day, sc[n], ex)
        for b in budgets:
            if b >= 1.0:
                continue                               # 100% = the llm row
            k = n_to_read(len(day), n_read, b)
            share = k / n_read if n_read else np.nan
            top = pick_top(day, sc["base"], readable, k)
            record(f"top_{budget_tag(b)}", d, day, mixed_score(sc["llm"], sc["counts"], readable, top),
                   {"llm_files": k, "share_readable_read": share, "llm_items": float(items[top].sum())})
            picks = [pick_random(readable, k, rng) for _ in range(draws)]
            record(f"random_{budget_tag(b)}", d, day, None,
                   {"llm_files": k, "share_readable_read": share,
                    "llm_items": float(np.mean([items[p].sum() for p in picks]))},
                   draws_scores=[mixed_score(sc["llm"], sc["counts"], readable, p) for p in picks])
    return pd.DataFrame(rows), found, fixes, pd.DataFrame(draw_rows)


def curve(metrics: pd.DataFrame, found: dict, fixes: dict, draw_rows: pd.DataFrame, budgets=BUDGETS,
          n_boot=stats.N_BOOT) -> pd.DataFrame:
    """One row per budget: recall of top and random, random's spread over draws, top - random with a
    commit-level interval, Wilcoxon and Cliff's delta, and what the LLM read."""
    mean = metrics.groupby("method").mean(numeric_only=True)
    out = []
    for b in budgets:
        t = budget_tag(b)
        if b >= 1.0:
            out.append({"budget": b, "top_recall_20": mean.loc["llm", "recall_20"],
                        "random_recall_20": mean.loc["llm", "recall_20"], "top_minus_random": 0.0,
                        "llm_files": mean.loc["llm", "llm_files"], "share_readable_read": 1.0,
                        "top_llm_items": mean.loc["llm", "llm_items"], "random_llm_items": mean.loc["llm", "llm_items"]})
            continue
        top, ran = f"top_{t}", f"random_{t}"
        s = harness.summarize(metrics[metrics.method.isin([top, ran])], {top: found[top], ran: found[ran]},
                              fixes, reference=ran, n_boot=n_boot)
        per_draw = (draw_rows[draw_rows.method == ran].groupby("draw").recall_20.mean()
                    if len(draw_rows) else pd.Series(dtype=float))
        out.append({"budget": b, "top_recall_20": mean.loc[top, "recall_20"],
                    "random_recall_20": mean.loc[ran, "recall_20"],
                    "random_draws_q025": per_draw.quantile(0.025) if len(per_draw) else np.nan,
                    "random_draws_q975": per_draw.quantile(0.975) if len(per_draw) else np.nan,
                    "top_minus_random": s.loc[top, "diff_vs_ref"], "ci_low": s.loc[top, "ci_low"],
                    "ci_high": s.loc[top, "ci_high"], "wilcoxon_p": s.loc[top, "wilcoxon_p"],
                    "cliffs_delta": s.loc[top, "cliffs_delta"], "grouped_by_commits": s.loc[top, "grouped_by_commits"],
                    "llm_files": mean.loc[top, "llm_files"], "share_readable_read": mean.loc[top, "share_readable_read"],
                    "top_llm_items": mean.loc[top, "llm_items"], "random_llm_items": mean.loc[ran, "llm_items"]})
    c = pd.DataFrame(out)
    c.insert(1, "base_recall_20", mean.loc["base", "recall_20"])
    c.insert(2, "counts_recall_20", mean.loc["counts", "recall_20"])
    return c


def main():
    ap = study.parser(__doc__)
    ap.add_argument("--arm", default="history", choices=list(ARMS))
    ap.add_argument("--draws", type=int, default=N_DRAWS)
    ap.add_argument("--budgets", type=float, nargs="+", default=list(BUDGETS))
    args = study.resolve(ap.parse_args())
    out = study.out_dir(f"budget_{args.arm}")
    print(f"Budgets {args.budgets} on arm {args.arm}; learner {args.learner}, ranking {args.ranking}; "
          f"training {args.training}; label {args.label}; projects {', '.join(args.projects)}; "
          f"random picking {args.draws} draws per date", flush=True)
    frames = {p: attach(study.load(p, args.label), args.arm) for p in args.projects}
    train = study.training_rows(frames, args.training)
    runs, draws = [], []
    for p, df in frames.items():
        m, f, x, dr = evaluate_budgets(df, args.arm, args.learner, args.ranking, study.middle_dates(df),
                                       budgets=args.budgets, draws=args.draws, **train)
        runs.append((m, f, x))
        draws.append(dr)
        print(f"  {p}: done", flush=True)
    metrics, found, fixes = harness.merge_runs(runs)
    draw_rows = pd.concat(draws, ignore_index=True)
    metrics.to_csv(out / f"per_date_{args.label}.csv", index=False)
    draw_rows.to_csv(out / f"draws_{args.label}.csv", index=False)
    summ = harness.summarize(metrics, found, fixes, reference="base", n_boot=args.boot)
    summ.to_csv(out / f"summary_{args.label}.csv")
    c = curve(metrics, found, fixes, draw_rows, args.budgets, n_boot=args.boot)
    c.to_csv(out / f"curve_{args.label}.csv", index=False)

    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    print(f"\nEvery row against base (dev middle dates, {args.label}); {harness.interval_kind(summ)} 95% interval:")
    show = ["recall_20", "recall_10", "recall_30", "files_read", "popt", "found_files", "positives",
            "diff_vs_ref", "ci_low", "ci_high"]
    print(summ[[x for x in show if x in summ]].round(3).to_string())
    print("\nBudget curve: top-scored against random picking (100% = the llm row):")
    print(c.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
