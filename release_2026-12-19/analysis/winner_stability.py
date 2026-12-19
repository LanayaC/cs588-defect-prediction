"""How noisy are the per-project winners of the base-model table? (release_2026-12-19, section 1)

Input: a per_date.csv written by 04_eval/base_models.py (one row per project, middle date and method).
1. Positives per date, and the standard error of a project's mean recall at 20% of lines (binomial
   approximation per date, averaged over the project's dates), next to the gap between the best and the
   median learner/ranking pair of the project.
2. Split-half check: 200 random halves of each project's middle dates (projects with at least 4 dates). Is the
   best of the 12 pairs on one half also the best on the other? Its rank on the other half, and the rank
   correlation of the 12 pairs between halves. Chance of the same best: 1/12. For recall at 20% and for Popt.
3. How much recall moves when only the ranking changes, and when only the learner changes.
Usage: python -I winner_stability.py <per_date.csv>     (prints; the release keeps the output as .txt)
"""
import sys

import numpy as np
import pandas as pd

SIMPLE = ["random", "smallest_first", "largest_first", "changes_12m", "changes_12m_per_line", "past_fixes",
          "past_fixes_per_line"]


def main(path):
    m = pd.read_csv(path)
    mod = m[~m.method.isin(SIMPLE)].copy()
    mod[["learner", "ranking"]] = mod.method.str.split("/", expand=True)

    d = mod[mod.method == "draft/eq1"]
    pos = d.groupby("project").agg(dates=("date", "nunique"), pos_per_date=("positives", "mean"),
                                   files_per_date=("files", "mean"))
    r = d.recall_20.clip(0.05, 0.95)
    d = d.assign(var=r * (1 - r) / d.positives.clip(lower=1))
    pos["se_of_mean_recall"] = d.groupby("project")["var"].mean().pow(0.5) / np.sqrt(pos.dates)
    pos["best_minus_median_pair"] = mod.groupby(["project", "method"]).recall_20.mean() \
        .groupby("project").agg(lambda s: s.max() - s.median())
    print("1. Positives per date and noise of a project's mean recall at 20% (binomial approximation):")
    print(pos.round(3).sort_values("pos_per_date").to_string())

    rows, rng = [], np.random.default_rng(0)
    for p, g in mod.groupby("project"):
        dates = sorted(g.date.unique())
        if len(dates) < 4:
            continue
        for _ in range(200):
            perm = rng.permutation(dates)
            a, b = set(perm[:len(dates) // 2]), set(perm[len(dates) // 2:])
            for metric in ["recall_20", "popt"]:
                ma = g[g.date.isin(a)].groupby("method")[metric].mean()
                mb = g[g.date.isin(b)].groupby("method")[metric].mean()
                best = ma.idxmax()
                rows.append({"project": p, "metric": metric, "same_best": mb.idxmax() == best,
                             "rank_of_best_on_other_half": int(mb.rank(ascending=False)[best]),
                             "spearman": ma.corr(mb, method="spearman")})
    s = pd.DataFrame(rows)
    cols = ["same_best", "rank_of_best_on_other_half", "spearman"]
    print("\n2. Split-half check, 200 random halves (projects with >= 4 dates; 12 pairs; chance of the same best 0.08):")
    print(s.groupby(["metric", "project"])[cols].mean().round(2).unstack(0).to_string())
    print(s.groupby("metric")[cols].mean().round(2).to_string())

    pm = mod.groupby(["project", "learner", "ranking"]).recall_20.mean().reset_index()
    by_rank = pm.groupby(["project", "learner"]).recall_20.agg(lambda v: v.max() - v.min()).mean()
    by_learner = pm.groupby(["project", "ranking"]).recall_20.agg(lambda v: v.max() - v.min()).mean()
    print(f"\n3. Mean range of a project's recall when only the ranking changes: {by_rank:.3f}; "
          f"when only the learner changes: {by_learner:.3f}")


if __name__ == "__main__":
    main(sys.argv[1])
