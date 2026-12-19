"""Phase 3: choose the base model and ranking on the development dates (changes M4, M6, M7).

Candidates: learners draft / small / small_pct / logreg (03_models/learners.py) x rankings eq1 /
per_line / cbs (baselines.py), on the six facts. Required references: every simple ranking.
Evaluation: rolling over each project's middle dates (trained on every earlier date), one tie rule.

Choice rule (written into PROTOCOL.md by the group, not applied automatically):
  1. the candidate with the highest mean recall at 20% of lines over project-dates is "best";
  2. every candidate whose difference to best has a commit-level interval that includes 0 is "as good";
     among those, take the simplest (learner: logreg < small < small_pct < draft; ranking: per_line
     and eq1 < cbs; ties -> higher mean recall);
  3. the choice must beat EVERY simple ranking with the interval of the difference above 0. If it
     does not, the LLM arms keep the choice and add the best simple ranking as a row that the llm row
     must also beat (stated in the output).

Outputs (outputs/study/phase3/): per_date_<label>.csv, summary_<label>.csv (each method against the
draft model as it was run: draft/eq1), vs_choice_<label>.csv (the choice against every simple ranking),
choice_<label>.json.
Usage: .venv/Scripts/python.exe 04_eval/select_base.py [--pilot] [--label ...] [--projects ...] [--boot N]
"""
import json

import numpy as np
import pandas as pd

import harness
import learners
import study
from baselines import MODEL_RANKINGS, SIMPLE
from dev_data import FACTS

RANK_SIMPLICITY = {"per_line": 1, "eq1": 1, "cbs": 2}


def candidates():
    return [harness.Method(f"{lr}/{rk}", lr, tuple(FACTS), rk) for lr in learners.LEARNERS for rk in MODEL_RANKINGS]


def choose(metrics, found, fixes, summ, n_boot):
    """Steps 1-3: the best learner/ranking pair, the pairs whose interval against it includes 0, and the
    simplest of those. Returns (best, as_good, pick)."""
    model = [m.name for m in candidates()]
    best = summ.loc[model, "recall_20"].idxmax()
    vs_best = harness.summarize(metrics[metrics.method.isin(model)], {m: found[m] for m in model}, fixes,
                                reference=best, n_boot=n_boot)
    as_good = [m for m in model if m == best or vs_best.loc[m, "ci_high"] >= 0]
    pick = sorted(as_good, key=lambda m: (learners.SIMPLICITY[m.split("/")[0]], RANK_SIMPLICITY[m.split("/")[1]],
                                          -summ.loc[m, "recall_20"]))[0]
    return best, as_good, pick


def against_simple(metrics, found, fixes, pick, n_boot):
    """Step 4: the choice against every simple ranking. Returns (table, {simple ranking: beaten?})."""
    vs_pick = harness.summarize(metrics[metrics.method.isin([pick] + SIMPLE)],
                                {m: found[m] for m in [pick] + SIMPLE}, fixes, reference=pick, n_boot=n_boot)
    return vs_pick, {s: bool(-vs_pick.loc[s, "ci_high"] > 0) for s in SIMPLE}   # pick - s > 0 <=> s - pick < 0


def main():
    args = study.resolve(study.parser(__doc__).parse_args())
    out = study.out_dir("phase3")
    methods = candidates() + harness.simple_methods()
    runs = []
    for p in args.projects:
        df = study.load(p, args.label)
        runs.append(harness.evaluate(df, methods, study.middle_dates(df)))
        print(f"{p}: {len(study.middle_dates(df))} middle dates, {int(df[df.group_name == 'middle'].label.sum())} "
              f"middle positives ({args.label})", flush=True)
    metrics, found, fixes = harness.merge_runs(runs)
    metrics.to_csv(out / f"per_date_{args.label}.csv", index=False)
    summ = harness.summarize(metrics, found, fixes, reference="draft/eq1", n_boot=args.boot)
    summ.to_csv(out / f"summary_{args.label}.csv")

    best, as_good, pick = choose(metrics, found, fixes, summ, args.boot)
    vs_pick, beats = against_simple(metrics, found, fixes, pick, args.boot)
    vs_pick.to_csv(out / f"vs_choice_{args.label}.csv")
    best_simple = summ.loc[SIMPLE, "recall_20"].idxmax()
    choice = {"label": args.label, "projects": args.projects, "best": best, "as_good_as_best": as_good,
              "learner": pick.split("/")[0], "ranking": pick.split("/")[1], "choice": pick,
              "beats_every_simple_ranking": all(beats.values()), "beats": beats,
              "best_simple_ranking": best_simple,
              "fallback": None if all(beats.values()) else
              f"LLM arms keep the choice; the llm row must also beat the best simple ranking: {best_simple}"}
    (out / f"choice_{args.label}.json").write_text(json.dumps(choice, indent=1, default=str))

    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    show = ["recall_20", "recall_10", "recall_30", "files_read", "clean_before_first", "popt", "found_files",
            "positives", "diff_vs_ref", "ci_low", "ci_high", "wilcoxon_p", "cliffs_delta"]
    print(f"\nMean over {summ.project_dates.max()} project-dates ({args.label}); differences against draft/eq1, "
          f"{harness.interval_kind(summ)} 95% interval:")
    print(summ[[c for c in show if c in summ]].sort_values("recall_20", ascending=False).round(3).to_string())
    print(f"\nBest: {best}. As good as best (interval of the difference includes 0): {', '.join(as_good)}")
    print(f"Choice (simplest of those): {pick}")
    print("Choice minus each simple ranking (recall at 20%):")
    for s in SIMPLE:
        r = vs_pick.loc[s]
        print(f"  {s:22s} {-r.diff_vs_ref:+.3f}  [{-r.ci_high:+.3f}, {-r.ci_low:+.3f}]  "
              f"{'beaten' if beats[s] else 'NOT beaten'}")
    if choice["fallback"]:
        print("\n" + choice["fallback"])
    print(f"\nWritten to {out}")


if __name__ == "__main__":
    main()
