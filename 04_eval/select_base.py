"""Phase 3: choose the base model and ranking on the development dates (changes M4, M6, M7).

Candidates: learners draft / small / small_pct / logreg (03_models/learners.py) x rankings eq1 /
per_line / cbs (baselines.py), on the six facts. Required references: every simple ranking.
Evaluation: rolling over each project's middle dates (trained on every earlier date: of the project, or of
all the projects of the run with --training all_projects), one tie rule.

Choice rule (the group writes the base into study_settings.py; the rule is not applied automatically):
  1. the candidate with the highest mean recall at 20% of lines over project-dates is "best";
  2. every candidate whose difference to best has a commit-level interval that includes 0 is "as good";
     among those, take the simplest (learner: logreg < small < small_pct < draft; ranking: per_line
     and eq1 < cbs; ties -> higher mean recall);
  3. the choice must beat EVERY simple ranking with the interval of the difference above 0. If it
     does not, the LLM arms keep the choice and add the best simple ranking as a row that the llm row
     must also beat (stated in the output).
Once study_settings.py names `base_learner` and `ranking` (or --learner/--ranking are given), that pair is the
choice used by every later phase; the rule's own pick is still written (`rule_choice`), and step 3 is
checked for the pair used. The group chose small/eq1 over the rule's logreg/per_line on 2026-12-19
(deviations_from_draft.md, V16).

Outputs (outputs/study/phase3/): per_date_<label>.csv, summary_<label>.csv (each method against the
draft model as it was run: draft/eq1), vs_choice_<label>.csv (the choice against every simple ranking),
choice_<label>.json.
Usage: .venv/Scripts/python.exe 04_eval/select_base.py [--pilot] [--label ...] [--projects ...] [--boot N]
       [--training per_project|all_projects] [--out DIR] [--learner L --ranking R]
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


def pick_used(rule_pick: str, learner, ranking, from_command_line: bool):
    """The pair later phases use: the group's (study_settings.py, or the command line) once both halves are set,
    else the rule's pick. Returns (pair, where it comes from)."""
    if not (learner or ranking):
        return rule_pick, "rule"
    if not (learner and ranking):
        raise SystemExit("Set both the learner and the ranking (study_settings.py base_learner and ranking, or "
                         "--learner and --ranking), or neither")
    pair = f"{learner}/{ranking}"
    if pair not in [m.name for m in candidates()]:
        raise SystemExit(f"{pair} is not a Phase-3 candidate: {', '.join(m.name for m in candidates())}")
    return pair, "command line" if from_command_line else "study_settings.py (group decision)"


def against_simple(metrics, found, fixes, pick, n_boot):
    """Step 4: the choice against every simple ranking. Returns (table, {simple ranking: beaten?})."""
    vs_pick = harness.summarize(metrics[metrics.method.isin([pick] + SIMPLE)],
                                {m: found[m] for m in [pick] + SIMPLE}, fixes, reference=pick, n_boot=n_boot)
    return vs_pick, {s: bool(-vs_pick.loc[s, "ci_high"] > 0) for s in SIMPLE}   # pick - s > 0 <=> s - pick < 0


def main():
    args = study.parser(__doc__).parse_args()
    cli = (args.learner, args.ranking)                    # before resolve() fills in defaults
    args = study.resolve(args)
    s = study.study_settings.settings()
    learner, ranking = cli[0] or study.given(s, "base_learner"), cli[1] or study.given(s, "ranking")
    out = study.out_dir("phase3")
    methods = candidates() + harness.simple_methods()
    frames = {p: study.load(p, args.label) for p in args.projects}
    train = study.training_rows(frames, args.training)
    print(f"Training: {args.training}" + (f" ({len(train['train_df']):,} dev rows of {len(frames)} projects)"
                                         if train else ""), flush=True)
    runs = []
    for p, df in frames.items():
        runs.append(harness.evaluate(df, methods, study.middle_dates(df), **train))
        print(f"{p}: {len(study.middle_dates(df))} middle dates, {int(df[df.group_name == 'middle'].label.sum())} "
              f"middle positives ({args.label})", flush=True)
    metrics, found, fixes = harness.merge_runs(runs)
    metrics.to_csv(out / f"per_date_{args.label}.csv", index=False)
    summ = harness.summarize(metrics, found, fixes, reference="draft/eq1", n_boot=args.boot)
    summ.to_csv(out / f"summary_{args.label}.csv")

    best, as_good, rule_pick = choose(metrics, found, fixes, summ, args.boot)
    pick, source = pick_used(rule_pick, learner, ranking, any(cli))
    vs_pick, beats = against_simple(metrics, found, fixes, pick, args.boot)
    vs_pick.to_csv(out / f"vs_choice_{args.label}.csv")
    best_simple = summ.loc[SIMPLE, "recall_20"].idxmax()
    choice = {"label": args.label, "projects": args.projects, "training": args.training,
              "best": best, "as_good_as_best": as_good, "rule_choice": rule_pick,
              "learner": pick.split("/")[0], "ranking": pick.split("/")[1], "choice": pick,
              "choice_from": source, "choice_is_as_good_as_best": pick in as_good,
              "beats_every_simple_ranking": all(beats.values()), "beats": beats,
              "best_simple_ranking": best_simple,
              "fallback": None if all(beats.values()) else
              f"LLM arms keep the choice; the llm row must also beat the best simple ranking: {best_simple}"}
    (out / f"choice_{args.label}.json").write_text(json.dumps(choice, indent=1, default=str))

    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    show = ["recall_20", "recall_10", "recall_30", "files_read", "clean_before_first", "popt", "found_files",
            "positives", "diff_vs_ref", "ci_low", "ci_high", "wilcoxon_p", "cliffs_delta"]
    print(f"\nMean over {summ.project_dates.max()} project-dates ({args.label}, training {args.training}); "
          f"differences against draft/eq1, "
          f"{harness.interval_kind(summ)} 95% interval:")
    print(summ[[c for c in show if c in summ]].sort_values("recall_20", ascending=False).round(3).to_string())
    print(f"\nBest: {best}. As good as best (interval of the difference includes 0): {', '.join(as_good)}")
    print(f"The rule's choice (simplest of those): {rule_pick}")
    if pick != rule_pick:
        print(f"Choice used, from {source}: {pick} (recall at 20% {summ.loc[pick, 'recall_20']:.3f}; "
              f"{'' if pick in as_good else 'NOT '}as good as best)")
    print(f"Choice used ({pick}) minus each simple ranking (recall at 20%):")
    for s in SIMPLE:
        r = vs_pick.loc[s]
        print(f"  {s:22s} {-r.diff_vs_ref:+.3f}  [{-r.ci_high:+.3f}, {-r.ci_low:+.3f}]  "
              f"{'beaten' if beats[s] else 'NOT beaten'}")
    if choice["fallback"]:
        print("\n" + choice["fallback"])
    print(f"\nWritten to {out}")


if __name__ == "__main__":
    main()
