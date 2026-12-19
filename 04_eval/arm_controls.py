"""Phase 5: does an LLM arm help, against controls that rule out every other explanation? (M9, M12, M13)

One model for all files (change M12): the Phase-3 learner and ranking, retrained with the columns of each
row. Every row except `base` contains the arm's item counts, so a gain is only what the LLM adds beyond
the count (weak point D2). Rolling evaluation over each project's middle dates (trained on every earlier
date: of the project, or of all the projects of the run with --training all_projects; every row, the shuffles
included, is trained the same way), one tie rule, commit-level intervals.

  base       the six facts                                         (the Phase-3 model)
  counts     + item counts (history: n_commit_items, n_fix_items; reports: n_reports)
  random3    + counts + 3 columns of random numbers                 (gain from extra columns alone, D5)
  nonllm     + counts + the non-LLM version of the facts             ("an LLM is not needed")
               history: keyword facts (kw_*); reports: nl_mentioned, nl_stack, nl_search_top3, nl_earlier_commit
  rounded    + counts + LLM facts rounded to 2 decimals              (near-zero digits, D4)
  llm        + counts + LLM facts
  shuffled   + counts + LLM facts shuffled, RETRAINED, --shuffles times (content of the answers, D6):
               history: within (date, item count); reports: among the candidates of the same report
  (reports only) llm_sum  + counts + report_p_sum                   (sensitivity: the sum)
  (if Phase 3 found no model better than every simple ranking) the best simple ranking

Done when (printed as PASS / FAIL), on mean recall at 20% of lines over project-dates with commit-level
95% intervals:
  - `llm` beats base, counts, random3, nonllm (and the best simple ranking, if listed): interval above 0;
  - `rounded` still beats `counts` (the gain does not live in near-zero digits);
  - fewer than 5% of the retrained shuffles reach `llm`.
`llm_sum` is a sensitivity row: reported, not required.
Extra analyses:
  history   AUC of each LLM / keyword fact within files of equal item count (is there signal beyond the count?)
  reports   recall at 20% counting only positives NOT fixed in the previous 12 months (where the LLM has to
            add something; Hesamolhokama et al. 2025), for base, counts, nonllm and llm

Outputs (outputs/study/phase5_<arm>/): per_date_<label>.csv, summary_<label>.csv, shuffles_<label>.csv,
verdict_<label>.json, and within_count_auc_<label>.csv (history) or new_positives_<label>.csv (reports).
Usage: .venv/Scripts/python.exe 04_eval/arm_controls.py --arm history|reports [--shuffles 40] [--pilot]
       [--label ...] [--projects ...] [--learner ...] [--ranking ...] [--boot N]
       [--training per_project|all_projects] [--out DIR]
"""
import json
import sys

import numpy as np
import pandas as pd

import harness
import seeds
import study
from dev_data import FACTS, REPO

LLM_DATA = REPO / "data" / "llm"
sys.path.insert(0, str(REPO / "02_llm"))
ARMS = {
    "history": dict(file="history_facts.parquet", counts=["n_commit_items", "n_fix_items"],
                    llm=["llm_type_share_fix", "llm_type_share_behavior_change", "llm_type_share_cleanup",
                         "llm_type_share_unclear", "llm_high_risk_kind_any", "llm_high_risk_kind_share",
                         "llm_cause_unclear_any", "llm_cause_unclear_share", "llm_partial_fix_any",
                         "llm_partial_fix_share"],
                    nonllm=["kw_type_share_fix", "kw_type_share_behavior_change", "kw_type_share_cleanup",
                            "kw_type_share_unclear", "kw_high_risk_kind_any", "kw_high_risk_kind_share",
                            "kw_cause_unclear_any", "kw_cause_unclear_share", "kw_partial_fix_any",
                            "kw_partial_fix_share"],
                    sensitivity=[]),
    "reports": dict(file="report_facts.parquet", counts=["n_reports"], llm=["report_p_max", "report_share"],
                    nonllm=["nl_mentioned", "nl_stack", "nl_search_top3", "nl_earlier_commit"],
                    sensitivity=["report_p_sum"]),
}
KEY = ["project", "date", "group_name", "path", "file_id"]
RANDOM = ["rand_1", "rand_2", "rand_3"]
SHUFFLE_GROUPS = {"llm_type_share": "n_commit_items", "llm_high_risk_kind": "n_fix_items",
                  "llm_cause_unclear": "n_fix_items", "llm_partial_fix": "n_fix_items"}


def attach(df: pd.DataFrame, arm: str, facts: pd.DataFrame | None = None) -> pd.DataFrame:
    """Snapshot rows + the arm's facts (0 where a file has none) + random columns + rounded copies."""
    a = ARMS[arm]
    facts = pd.read_parquet(LLM_DATA / a["file"]) if facts is None else facts
    cols = [c for c in a["counts"] + a["llm"] + a["nonllm"] + a["sensitivity"] if c in facts]
    missing = [c for c in a["llm"] if c not in facts or facts[c].isna().all()]
    if missing:
        raise SystemExit(f"{a['file']} has no LLM values for {missing}: run the LLM step of this arm first")
    out = df.merge(facts[KEY + cols], on=KEY, how="left", validate="1:1")
    out[cols] = out[cols].astype(float).fillna(0.0)
    rng = np.random.default_rng(seeds.CONTROLS)
    for c in RANDOM:
        out[c] = rng.random(len(out))
    for c in a["llm"]:
        out[f"r2_{c}"] = out[c].round(2)
    return out


def methods(arm: str, learner: str, ranking: str, best_simple=None):
    a = ARMS[arm]
    base = tuple(FACTS)
    cnt = tuple(a["counts"])
    rows = {"base": base, "counts": base + cnt, "random3": base + cnt + tuple(RANDOM),
            "nonllm": base + cnt + tuple(a["nonllm"]), "rounded": base + cnt + tuple(f"r2_{c}" for c in a["llm"]),
            "llm": base + cnt + tuple(a["llm"])}
    if a["sensitivity"]:
        rows["llm_sum"] = base + cnt + tuple(a["sensitivity"])
    out = [harness.Method(n, learner, c, ranking) for n, c in rows.items()]
    if best_simple:
        out += harness.simple_methods([best_simple])
    return out


def shuffle_history(df: pd.DataFrame, rng) -> pd.DataFrame:
    df = df.copy()
    for prefix, count in SHUFFLE_GROUPS.items():
        cols = [c for c in ARMS["history"]["llm"] if c.startswith(prefix)]
        for _, idx in df.groupby(["date", count]).groups.items():
            if len(idx) > 1:
                df.loc[idx, cols] = df.loc[idx, cols].to_numpy()[rng.permutation(len(idx))]
    return df


def shuffle_reports(df: pd.DataFrame, pr: pd.DataFrame, rng) -> pd.DataFrame:
    import report_facts
    pr = pr.copy()
    pr["q_shuf"] = pr.q
    for _, idx in pr.groupby(["project", "date", "issue_id"]).groups.items():
        if len(idx) > 1:
            pr.loc[idx, "q_shuf"] = pr.loc[idx, "q"].to_numpy()[rng.permutation(len(idx))]
    agg = report_facts.aggregate(pr, "q_shuf")
    out = df.drop(columns=ARMS["reports"]["llm"]).merge(agg[KEY + ARMS["reports"]["llm"]], on=KEY, how="left")
    out[ARMS["reports"]["llm"]] = out[ARMS["reports"]["llm"]].fillna(0.0)
    return out


def within_count_auc(df: pd.DataFrame) -> pd.DataFrame:
    """History arm: AUC of each fact among files with the same item count (pairs only within a count)."""
    rows = []
    for c in ARMS["history"]["llm"] + ARMS["history"]["nonllm"]:
        count = "n_commit_items" if "type_share" in c else "n_fix_items"
        conc = pairs = 0.0
        for _, g in df[df[count] > 0].groupby(["project", "date", count]):
            y = g.label.to_numpy()
            n1, n0 = y.sum(), len(y) - y.sum()
            if n1 == 0 or n0 == 0:
                continue
            r = pd.Series(g[c].to_numpy()).rank().to_numpy()
            conc += r[y == 1].sum() - n1 * (n1 + 1) / 2
            pairs += n1 * n0
        rows.append({"fact": c, "count": count, "auc_within_count": conc / pairs if pairs else np.nan,
                     "pairs": pairs})
    return pd.DataFrame(rows)


def fixed_before(df: pd.DataFrame) -> pd.Series:
    """True if the same file (column `group`) was positive on one of the two previous dates, i.e. fixed in
    the 12 months before the date. On a project's first two dates part of that history is unknown."""
    lab = df.groupby(["group", "date"]).label.max()
    dates = sorted(df.date.unique())
    prev = {d: dates[max(0, i - 2):i] for i, d in enumerate(dates)}
    keys = set(lab[lab == 1].index)
    return pd.Series([any((g, p) in keys for p in prev[d]) for g, d in zip(df.group, df.date)], index=df.index)


def new_positive_recall(runs_df: dict, found: dict, names) -> pd.DataFrame:
    rows = []
    for (p, d), mask in runs_df.items():
        if not mask.any():
            continue
        for m in names:
            f = found[m].get((p, d))
            if f is not None:
                rows.append({"project": p, "date": d, "method": m, "new_positives": int(mask.sum()),
                             "recall_20_new": float((f * mask).sum() / mask.sum())})
    return pd.DataFrame(rows)


def shuffled_recall(frames: dict, method, arm: str, training: str, rng, pr=None) -> float:
    """One retrained shuffle: shuffle every project's LLM facts, retrain `method` (on the shuffled pool of all
    projects with training all_projects, with a fresh model cache) and return mean recall at 20% over
    project-dates."""
    shuffled = {p: shuffle_history(df, rng) if arm == "history" else shuffle_reports(df, pr[pr.project == p], rng)
                for p, df in frames.items()}
    train = study.training_rows(shuffled, training)
    m = harness.Method("shuffled", method.learner, method.cols, method.ranking)
    rs = [harness.evaluate(sdf, [m], study.middle_dates(sdf), **train)[0] for sdf in shuffled.values()]
    return float(pd.concat(rs).recall_20.mean())


def fallback_row(choice_f, learner: str, ranking: str):
    """The best simple ranking when the base does not beat every simple ranking (Phase 3, step 3), else None.
    Refuses a Phase-3 file written for another base, whose step-3 check would not apply."""
    if not choice_f.exists():
        return None
    ch = json.loads(choice_f.read_text())
    if ch.get("choice") != f"{learner}/{ranking}":
        raise SystemExit(f"{choice_f} checked {ch.get('choice')} against the simple rankings, but this run uses "
                         f"{learner}/{ranking}: run select_base.py again with the same settings")
    return None if ch.get("beats_every_simple_ranking", True) else ch["best_simple_ranking"]


def main():
    ap = study.parser(__doc__)
    ap.add_argument("--arm", required=True, choices=list(ARMS))
    ap.add_argument("--shuffles", type=int, default=40)
    args = study.resolve(ap.parse_args())
    out = study.out_dir(f"phase5_{args.arm}")
    best_simple = fallback_row(study.OUT / "phase3" / f"choice_{args.label}.json", args.learner, args.ranking)
    ms = methods(args.arm, args.learner, args.ranking, best_simple)
    print(f"Arm {args.arm}; learner {args.learner}, ranking {args.ranking}; training {args.training}; "
          f"label {args.label}; projects {', '.join(args.projects)}", flush=True)

    pr = None
    if args.arm == "reports":
        import report_facts
        pr = report_facts.pairs()
    frames = {p: attach(study.load(p, args.label, extra_columns=["group"]), args.arm) for p in args.projects}
    train = study.training_rows(frames, args.training)
    runs, new_masks = [], {}
    for p, df in frames.items():
        runs.append(harness.evaluate(df, ms, study.middle_dates(df), **train))
        if args.arm == "reports":
            fb = fixed_before(df)
            for d in study.middle_dates(df):
                day = df[df.date == d].reset_index(drop=True)
                new_masks[(p, d)] = ~fb[df.date == d].to_numpy()[day.label.to_numpy() == 1]
        print(f"  {p}: done", flush=True)
    metrics, found, fixes = harness.merge_runs(runs)
    metrics.to_csv(out / f"per_date_{args.label}.csv", index=False)
    summ = harness.summarize(metrics, found, fixes, reference="llm", n_boot=args.boot)
    summ.to_csv(out / f"summary_{args.label}.csv")

    # shuffled LLM facts, retrained each time
    rng = np.random.default_rng(seeds.CONTROLS)
    llm_method = next(m for m in ms if m.name == "llm")
    shuf = []
    for r in range(args.shuffles):
        rec = shuffled_recall(frames, llm_method, args.arm, args.training, rng, pr)
        shuf.append({"shuffle": r, "recall_20": rec})
        print(f"  shuffle {r + 1}/{args.shuffles}: recall@20 {rec:.3f}", flush=True)
    shuf = pd.DataFrame(shuf)
    shuf.to_csv(out / f"shuffles_{args.label}.csv", index=False)

    llm_mean = summ.loc["llm", "recall_20"]
    share_ge = float((shuf.recall_20 >= llm_mean).mean()) if len(shuf) else np.nan
    # rows llm must beat; `rounded` is a robustness row (it must keep the gain over `counts`), llm_sum is
    # a sensitivity row (reported, not required)
    must = [m for m in summ.index if m not in ("llm", "rounded", "llm_sum")]
    beats = {m: bool(summ.loc[m, "ci_high"] < 0) for m in must}            # (m - llm) interval below 0
    vs_counts = harness.summarize(metrics[metrics.method.isin(["counts", "rounded"])],
                                  {m: found[m] for m in ("counts", "rounded")}, fixes, reference="counts",
                                  n_boot=args.boot)
    rounded_keeps = bool(vs_counts.loc["rounded", "ci_low"] > 0)
    passed = all(beats.values()) and rounded_keeps and (share_ge < 0.05 if len(shuf) else False)
    verdict = {"arm": args.arm, "label": args.label, "learner": args.learner, "ranking": args.ranking,
               "training": args.training, "projects": args.projects, "llm_recall_20": llm_mean, "beats": beats,
               "rounded_still_beats_counts": rounded_keeps,
               "share_of_shuffles_at_least_llm": share_ge, "shuffles": args.shuffles, "pass": passed}

    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    show = ["recall_20", "recall_10", "recall_30", "files_read", "popt", "found_files", "positives",
            "diff_vs_ref", "ci_low", "ci_high", "wilcoxon_p", "cliffs_delta"]
    print(f"\nPhase 5, arm {args.arm} ({args.label}, training {args.training}); differences are row minus llm, "
          f"{harness.interval_kind(summ)} 95% interval:")
    print(summ[[c for c in show if c in summ]].round(3).to_string())
    if len(shuf):
        print(f"\nShuffled LLM facts (retrained, {len(shuf)} times): mean recall@20 {shuf.recall_20.mean():.3f}, "
              f"max {shuf.recall_20.max():.3f}; share >= llm ({llm_mean:.3f}): {share_ge:.1%}")

    if args.arm == "history":
        auc = within_count_auc(pd.concat(frames.values(), ignore_index=True))
        auc.to_csv(out / f"within_count_auc_{args.label}.csv", index=False)
        print("\nAUC within files of equal item count (0.5 = no signal beyond the count; below 0.5 = protective):")
        print(auc.round(3).to_string(index=False))
    else:
        npr = new_positive_recall(new_masks, found, ["base", "counts", "nonllm", "llm"])
        npr.to_csv(out / f"new_positives_{args.label}.csv", index=False)
        if len(npr):
            print("\nRecall at 20% counting only positives NOT fixed in the previous 12 months (mean over project-dates):")
            print(npr.groupby("method").recall_20_new.mean().round(3).to_string())
            verdict["recall_20_new_positives"] = npr.groupby("method").recall_20_new.mean().to_dict()

    (out / f"verdict_{args.label}.json").write_text(json.dumps(verdict, indent=1, default=str))
    print(f"\n{'PASS' if passed else 'FAIL'}: llm beats " + ", ".join(f"{m} {'yes' if b else 'no'}" for m, b in beats.items())
          + f"; rounded still beats counts: {'yes' if rounded_keeps else 'no'}; shuffles reaching it {share_ge:.1%}")
    if not passed:
        print("Report this arm as a negative result with this table (Phase 5).")


if __name__ == "__main__":
    main()
