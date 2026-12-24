"""BOUNDARY: which files should the LLM read? Those around the base model's 20% LOC cutoff (additional RQ3 strategy).

For each project and middle date (deviations_from_draft.md, V20): rank all production files by the base model's Equation 1 order, find the
cutoff (stop before the first file that takes the total above 20% of LOC), take floor(K/2) readable files from inside and the rest
from outside, nearest the cutoff first, filling a shortage from the other side. Labels, fix-commit lists and LLM answers never pick
files. K, the scores after picking and the evaluation are those of 04_eval/budget.py, which is imported unchanged; the random
streams are separate, so top and random do not change.

Equal scores: 20 seeded reading orders, each with its own selection; the metrics are averaged, never the ranks or selections.
Development (middle) dates only.

Usage: python release_2026-12-20/boundary/boundary.py [--label label_clean|label] [--data DIR] [--out DIR] (README.md)
Output, in <out>/budget_history/: boundary_pairs_<label>.csv, boundary_vs_base_<label>.csv, boundary_per_date_<label>.csv
"""
import sys
from pathlib import Path
from zlib import crc32

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
for _p in ("02_llm", "03_models", "04_eval"):
    sys.path.insert(0, str(REPO / _p))
import arm_controls  # noqa: E402
import budget  # noqa: E402
import dev_data  # noqa: E402
import harness  # noqa: E402
import learners  # noqa: E402
import stats  # noqa: E402
import study  # noqa: E402
from arm_controls import ARMS, attach  # noqa: E402
from baselines import MODEL_RANKINGS  # noqa: E402
from dev_data import FACTS  # noqa: E402
from metrics import BUDGET, date_metrics  # noqa: E402

RUNS, SEED = 20, 20261220
TIES, SCORING = 1, 2                    # separate streams; the team's streams (seeds.BUDGET = 42) are never touched


def stream(kind: int, project: str, date, run: int) -> np.random.Generator:
    day = int(pd.Timestamp(date).strftime("%Y%m%d"))
    return np.random.default_rng(np.random.SeedSequence([SEED, kind, crc32(project.encode()), day, run]))


def order_of(key, tie) -> np.ndarray:
    """Reading order: highest key first, equal keys by the random numbers `tie` (as metrics.date_metrics)."""
    return np.lexsort((tie, -np.asarray(key, float)))


def n_inside(order, lines) -> int:
    """Files read within 20% of the lines: stop before the first file that goes above it (metrics._one_order)."""
    lines = np.asarray(lines, float)
    over = np.flatnonzero(np.cumsum(lines[order]) > BUDGET * lines.sum())
    return int(over[0]) if len(over) else len(order)


def pick_boundary(order, lines, readable, k: int) -> np.ndarray:
    """Mask of k readable files nearest the cutoff: floor(k/2) from inside, the rest from outside, shortages refilled."""
    readable = np.asarray(readable, bool)
    n = n_inside(order, lines)
    inside, outside = order[:n][::-1], order[n:]
    inside, outside = inside[readable[inside]], outside[readable[outside]]
    k = min(k, len(inside) + len(outside))
    a = min(k // 2, len(inside))
    b = min(k - a, len(outside))
    a = k - b                                      # what outside could not give comes from inside
    mask = np.zeros(len(order), bool)
    mask[inside[:a]] = True
    mask[outside[:b]] = True
    assert mask.sum() == k and not (mask & ~readable).any()
    return mask


def ties(project, date, n):
    """The 20 tie orders of a project-date (random numbers per file), shared by every method in the matched runs."""
    return [stream(TIES, project, date, j).random(n) for j in range(RUNS)]


def selections(day, base_key, readable, k, tie):
    lines = day["loc"].to_numpy()
    return [pick_boundary(order_of(base_key, t), lines, readable, k) for t in tie]


def score_runs(day, project, date, ranking, scores):
    """Metrics and found vector averaged over the runs, each scored as usual (date_metrics, 20 random tie-breaks).
    Both functions get the same stream, so they see the same tie-breaks."""
    pos = day.label.to_numpy() == 1
    mets, fs = [], []
    for j, s in enumerate(scores):
        key = MODEL_RANKINGS[ranking](day, s)
        mets.append(date_metrics(day, key, rng=stream(SCORING, project, date, j)))
        fs.append(stats.found_vector(day, key, rng=stream(SCORING, project, date, j))[pos])
    met = {m: (float(np.nanmean([x[m] for x in mets])) if not all(np.isnan(x[m]) for x in mets) else np.nan) for m in mets[0]}
    return met, np.mean(fs, axis=0), [x["recall_20"] for x in mets]


def evaluate_boundary(df, learner, ranking, dates, budgets):
    """Rows of ONE project with the history facts attached. The three models are those of budget.evaluate_budgets: same rows,
    columns and settings, trained on every earlier date. Returns (metrics, found, {}) in harness.evaluate's form."""
    a, project = ARMS["history"], df.project.iloc[0]
    cols = {"base": list(FACTS), "counts": list(FACTS) + a["counts"], "llm": list(FACTS) + a["counts"] + a["llm"]}
    rows, found = [], {}
    for d in sorted(dates):
        day = df[df.date == d].reset_index(drop=True)
        train = df[df.date < d]
        sc = {n: learners.make(learner).fit(train, c).predict(day) for n, c in cols.items()}
        items = day[a["counts"]].sum(axis=1).to_numpy()
        readable = items > 0
        base_key, tie = MODEL_RANKINGS[ranking](day, sc["base"]), ties(project, d, len(day))
        for b in budgets:
            k = budget.n_to_read(len(day), int(readable.sum()), b)
            picks = selections(day, base_key, readable, k, tie)
            met, f, _ = score_runs(day, project, d, ranking,
                                   [budget.mixed_score(sc["llm"], sc["counts"], readable, s) for s in picks])
            name = f"boundary_{budget.budget_tag(b)}"
            found.setdefault(name, {})[(project, d)] = f
            rows.append({"project": project, "date": d, "method": name, **met, "llm_files": k,
                         "llm_items": float(np.mean([items[s].sum() for s in picks]))})
    return pd.DataFrame(rows), found, {}


def main():
    ap = study.parser(__doc__)
    ap.add_argument("--data", type=Path, default=REPO / "data",
                    help="folder with processed/snapshots_<project>.parquet and llm/history_facts.parquet (default: data/)")
    args = study.resolve(ap.parse_args())
    dev_data.PROCESSED, arm_controls.LLM_DATA = args.data.resolve() / "processed", args.data.resolve() / "llm"
    if args.training != "per_project":
        raise SystemExit("boundary is defined for per-project training only")
    out = study.out_dir("budget_history")
    budgets = [b for b in budget.BUDGETS if b < 1]                 # 100% is the llm row
    runs = []
    for p in args.projects:
        df = attach(study.load(p, args.label), "history")
        dates = study.middle_dates(df)
        runs.append(budget.evaluate_budgets(df, "history", args.learner, args.ranking, dates)[:3])
        runs.append(evaluate_boundary(df, args.learner, args.ranking, dates, budgets))
        print(f"  {p}: done", flush=True)
    metrics, found, fixes = harness.merge_runs(runs)
    metrics[metrics.method.str.startswith("boundary")].dropna(axis=1, how="all").to_csv(out / f"boundary_per_date_{args.label}.csv", index=False)
    harness.summarize(metrics, found, fixes, reference="base", n_boot=args.boot).to_csv(out / f"boundary_vs_base_{args.label}.csv")
    rows = []
    for t in map(budget.budget_tag, budgets):
        for a, b in ((f"boundary_{t}", f"top_{t}"), (f"boundary_{t}", f"random_{t}")):
            s = harness.summarize(metrics[metrics.method.isin([a, b])], {m: found[m] for m in (a, b)}, fixes, reference=b,
                                  n_boot=args.boot)
            rows.append({"first": a, "second": b, "recall_first": s.loc[a, "recall_20"], "recall_second": s.loc[b, "recall_20"],
                         **s.loc[a, ["diff_vs_ref", "ci_low", "ci_high", "grouped_by_commits", "project_dates"]]})
    pairs = pd.DataFrame(rows)
    pairs.to_csv(out / f"boundary_pairs_{args.label}.csv", index=False)
    print(pairs.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
