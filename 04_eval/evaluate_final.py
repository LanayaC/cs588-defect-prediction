"""Phase 7: the test, run once (IMPLEMENTATION_PLAN.md Phase 7; changes M1, M3, M5).

Refuses to run unless PROTOCOL.md is frozen and committed (protocol.py); every choice comes from its
Settings block (label, learner, ranking, main arm, win rule). Each test date (the newest 3 dates of each of
the 12 method projects) is scored by models trained on ALL development dates of its project (oldest +
middle); the test labels are read only here (dev_data.load_test).

Models reported (all with the same learner settings, training rows, ranking and tie rule; the retrained
models differ from the base model only in the added columns):
  draft                 the draft model as proposed: team LightGBM, Equation 1
  base                  the Phase-3 model and ranking (the reference)
  <arm>:llm             base retrained with the arm's LLM facts, for each arm whose facts exist
  <arm>:counts / random3 / nonllm / rounded (/ llm_sum)   base retrained with the Phase-5 control inputs
  <arm>:shuffled        mean over `test_shuffles` retrained shuffles (share of shuffles >= llm is reported)
  every simple ranking  (04_eval/baselines.py)
Every arm with facts is reported, even one that failed Phase 5: a negative result on untouched dates is stronger.
Budget curves (secondary; 04_eval/budget.py): for the main arm, at each budget in PROTOCOL.md `budgets`, the
LLM's answers are used only for the files picked by the base score (top) or at random (`budget_draws` draws);
the 100% budget is <main_arm>:llm.

Primary comparison (PROTOCOL.md): <main_arm>:llm against base, mean recall at 20% of lines over
project-dates, commit-level 95% interval; it WINS if the difference is at least win_rule_recall and the
interval is above 0. To say the gain comes from the LLM, <main_arm>:llm must also beat its control rows.
Breakdowns: per date, per project, pooled (all positives together), with and without dates where one fix
commit makes more than half of the positives, and for the primary and the secondary label.
The pilot (manifoldcf, cayenne; test opened 2026-12-15) is reported separately on the old label.

Outputs (outputs/study/test/): per_date_<label>.csv, summary_<label>.csv, per_project_<label>.csv,
summary_<label>_no_dominant.csv, primary_<label>.json, attribution_<label>_<arm>.csv,
budget_curve_<label>_<arm>.csv and budget_summary_<label>_<arm>.csv, pilot_* files.
Usage: .venv/Scripts/python.exe 04_eval/evaluate_final.py [--boot N]
"""
import json
import sys
from collections import Counter

import numpy as np
import pandas as pd

import budget
import harness
import protocol
import seeds
import study
from arm_controls import ARMS, attach, methods as arm_methods, shuffle_history, shuffle_reports
from baselines import SIMPLE
from dev_data import FACTS, METHOD_PROJECTS, PILOT_PROJECTS, REPO, load_dev, load_test

LLM_DATA = REPO / "data" / "llm"


def settings():
    s = protocol.settings()
    need = ["label", "base_learner", "ranking", "main_arm", "win_rule_recall"]
    bad = [k for k in need if s.get(k) in (None, "", "TBD")]
    if bad:
        raise SystemExit(f"PROTOCOL.md settings not filled in: {bad}")
    s["projects"] = METHOD_PROJECTS if s.get("projects", "method") == "method" else \
        [p.strip() for p in s["projects"].split(",")]
    s["win_rule_recall"] = float(s["win_rule_recall"])
    s["test_shuffles"] = int(s.get("test_shuffles", 20))
    s["budgets"] = [float(x) / 100 for x in str(s.get("budgets", "5, 10, 20, 50, 100")).split(",") if x.strip()]
    s["budget_draws"] = int(s.get("budget_draws", budget.N_DRAWS))
    return s


def arms_available():
    return [a for a, spec in ARMS.items() if (LLM_DATA / spec["file"]).exists()]


def frame(project, label, arms):
    dev = load_dev(project, ["oldest", "middle"], extra_columns=["group"], label=label)
    test = load_test(project, label, extra_columns=["group"])
    df = pd.concat([dev, test], ignore_index=True).sort_values(["date", "path"]).reset_index(drop=True)
    for a in arms:
        df = attach(df, a)
    return df, sorted(dev.date.unique()), sorted(test.date.unique())


def method_list(s, arms):
    ms = [harness.Method("draft", "draft", tuple(FACTS), "eq1"),
          harness.Method("base", s["base_learner"], tuple(FACTS), s["ranking"])]
    for a in arms:
        for m in arm_methods(a, s["base_learner"], s["ranking"]):
            if m.name != "base":
                ms.append(harness.Method(f"{a}:{m.name}", m.learner, m.cols, m.ranking))
    return ms + harness.simple_methods(SIMPLE)


def dominant_dates(fixes):
    out = set()
    for k, lists in fixes.items():
        lists = [x for x in lists if len(x)]
        if lists:
            top = Counter(c for x in lists for c in set(x)).most_common(1)[0][0]
            if sum(top in x for x in lists) / len(lists) > 0.5:
                out.add(k)
    return out


def subset(metrics, found, fixes, keep):
    m = metrics[[(p, d) in keep for p, d in zip(metrics.project, metrics.date)]]
    f = {k: {kk: v for kk, v in d.items() if kk in keep} for k, d in found.items()}
    return m, f, {k: v for k, v in fixes.items() if k in keep}


def run(s, label, projects, arms, boot, tag):
    out = study.out_dir("test")
    ms = method_list(s, arms)
    runs, frames, train_dates = [], {}, {}
    for p in projects:
        df, dev_dates, test_dates = frame(p, label, arms)
        frames[p], train_dates[p] = df, dev_dates
        runs.append(harness.evaluate(df, ms, test_dates, mode="fixed", train_dates=dev_dates))
        print(f"  {p}: {len(test_dates)} test dates, {int(df[df.date.isin(test_dates)].label.sum())} positives", flush=True)
    metrics, found, fixes = harness.merge_runs(runs)
    rng = np.random.default_rng(seeds.CONTROLS)
    pr = None
    if "reports" in arms:
        import report_facts
        pr = report_facts.pairs()
    shuf_rows = []
    for a in arms:
        llm_m = next(m for m in ms if m.name == f"{a}:llm")
        for r in range(s["test_shuffles"]):
            rs = []
            for p, df in frames.items():
                sdf = shuffle_history(df, rng) if a == "history" else shuffle_reports(df, pr[pr.project == p], rng)
                rs.append(harness.evaluate(sdf, [harness.Method(f"{a}:shuffled", llm_m.learner, llm_m.cols,
                                                                llm_m.ranking)],
                                           sorted(set(df.date) - set(train_dates[p])), mode="fixed",
                                           train_dates=train_dates[p]))
            shuf_rows.append({"arm": a, "shuffle": r, "recall_20": pd.concat([x[0] for x in rs]).recall_20.mean()})
    shuf = pd.DataFrame(shuf_rows)

    metrics.to_csv(out / f"per_date_{tag}.csv", index=False)
    summ = harness.summarize(metrics, found, fixes, reference="base", n_boot=boot)
    summ["pooled_recall_20"] = summ.found_files / summ.positives
    summ.to_csv(out / f"summary_{tag}.csv")
    metrics.groupby(["project", "method"]).recall_20.mean().unstack().to_csv(out / f"per_project_{tag}.csv")
    dom = dominant_dates(fixes)
    keep = set(fixes) - dom
    if dom and keep:
        harness.summarize(*subset(metrics, found, fixes, keep), reference="base", n_boot=boot).to_csv(
            out / f"summary_{tag}_no_dominant.csv")
    if len(shuf):
        shuf.to_csv(out / f"shuffles_{tag}.csv", index=False)

    result = {"label": label, "projects": projects, "dominant_dates_left_out_in_breakdown": len(dom)}
    for a in arms:
        att = harness.summarize(metrics[metrics.method.str.startswith(f"{a}:")],
                                {k: v for k, v in found.items() if k.startswith(f"{a}:")}, fixes,
                                reference=f"{a}:llm", n_boot=boot)
        att.to_csv(out / f"attribution_{tag}_{a}.csv")
        sh = shuf[shuf.arm == a].recall_20 if len(shuf) else pd.Series(dtype=float)
        result[a] = {"llm_minus_base": summ.loc[f"{a}:llm", "diff_vs_ref"],
                     "ci": [summ.loc[f"{a}:llm", "ci_low"], summ.loc[f"{a}:llm", "ci_high"]],
                     "beats_controls": {m.split(":")[1]: bool(att.loc[m, "ci_high"] < 0) for m in att.index
                                        if m.split(":")[1] in ("counts", "random3", "nonllm")},
                     "share_of_shuffles_at_least_llm": float((sh >= summ.loc[f"{a}:llm", "recall_20"]).mean())
                     if len(sh) else None}
    main = s["main_arm"]
    if main in arms:
        d, lo = summ.loc[f"{main}:llm", "diff_vs_ref"], summ.loc[f"{main}:llm", "ci_low"]
        result["primary"] = {"comparison": f"{main}:llm vs base", "difference": d, "ci_low": lo,
                             "ci_high": summ.loc[f"{main}:llm", "ci_high"], "win_rule_recall": s["win_rule_recall"],
                             "wins": bool(d >= s["win_rule_recall"] and lo > 0)}
    if main in arms:
        result["budgets"] = run_budgets(s, main, frames, train_dates, boot, tag, out)
    (out / f"primary_{tag}.json").write_text(json.dumps(result, indent=1, default=str))

    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    show = ["recall_20", "pooled_recall_20", "recall_10", "recall_30", "files_read", "clean_before_first", "popt",
            "commits_found", "found_files", "positives", "diff_vs_ref", "ci_low", "ci_high", "wilcoxon_p", "cliffs_delta"]
    print(f"\nTest ({tag}): mean over {summ.project_dates.max()} project-dates; differences against base:")
    print(summ[[c for c in show if c in summ]].round(3).to_string())
    print(json.dumps(result, indent=1, default=str))
    return result


def run_budgets(s, arm, frames, train_dates, boot, tag, out):
    """Budget curves of `arm` on the test dates (secondary): top-scored against random picking."""
    runs, draws = [], []
    for p, df in frames.items():
        test_dates = sorted(set(df.date) - set(train_dates[p]))
        m, f, x, dr = budget.evaluate_budgets(df, arm, s["base_learner"], s["ranking"], test_dates, mode="fixed",
                                              train_dates=train_dates[p], budgets=s["budgets"],
                                              draws=s["budget_draws"])
        runs.append((m, f, x))
        draws.append(dr)
    metrics, found, fixes = harness.merge_runs(runs)
    draw_rows = pd.concat(draws, ignore_index=True)
    harness.summarize(metrics, found, fixes, reference="base", n_boot=boot).to_csv(
        out / f"budget_summary_{tag}_{arm}.csv")
    c = budget.curve(metrics, found, fixes, draw_rows, s["budgets"], n_boot=boot)
    c.to_csv(out / f"budget_curve_{tag}_{arm}.csv", index=False)
    print(f"\nBudget curve ({tag}, arm {arm}): top-scored against random picking (100% = {arm}:llm):")
    print(c.round(3).to_string(index=False))
    return c.to_dict("records")


def main():
    protocol.assert_frozen("the final test (04_eval/evaluate_final.py)")
    s = settings()
    boot = int(sys.argv[sys.argv.index("--boot") + 1]) if "--boot" in sys.argv else 2000
    arms = arms_available()
    print(f"Arms with facts: {arms or 'none'}; learner {s['base_learner']}, ranking {s['ranking']}; "
          f"main arm {s['main_arm']}; win rule {s['win_rule_recall']}")
    labels = [s["label"]] + [x for x in [s.get("secondary_label", "label")] if x and x != s["label"]]
    for label in labels:
        run(s, label, s["projects"], arms, boot, label)
    print("\nPilot (test opened 2026-12-15; old label only):")
    run(s, "label", PILOT_PROJECTS, [a for a in arms if pilot_has(a)], boot, "pilot_label")


def pilot_has(arm):
    f = pd.read_parquet(LLM_DATA / ARMS[arm]["file"], columns=["project"])
    return set(PILOT_PROJECTS) <= set(f.project)


if __name__ == "__main__":
    main()
