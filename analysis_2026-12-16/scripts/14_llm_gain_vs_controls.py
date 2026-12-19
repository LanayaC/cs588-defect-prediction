"""Is the LLM facts' gain over the control real? Development dates only (train oldest, score middle).

Reads the released data (release_2026-12-15/labelled_data on the final_dates_test line of branches):
snapshots_<project>.parquet (oldest and middle rows only) and llm/llm_facts.parquet. No test label is read.

Checks, per project and kind of history, on files that have that history (as rescore_model.py):
 1. Item count vs the six facts: n_commit_items == min(changes_12m, 10), n_fix_items == min(past_fixes, 5).
 2. Impossible rows made by the team's placebo: after shuffling the probability sums within a date,
    the share of files whose sum is larger than their number of items.
 3. AUC of: control (six facts), real (six facts + LLM sums), control + 3 columns of random numbers,
    LLM sums shuffled within (date, item count) and retrained (30 times), real rounded to 3 and 2
    decimals, yes-counts. Once with the team's LightGBM settings, once with a small regularised one
    (4 leaves, at least 50 files per leaf, L2 10, 100 trees; one setting, not tuned).

LightGBM is used through lgb.train, so scikit-learn is not needed. Numbers can differ in the third
decimal from the team's runs if the LightGBM version differs from requirements.lock.
Usage: python analysis_2026-12-16/scripts/14_llm_gain_vs_controls.py <path to release_2026-12-15>
"""
import sys
import warnings
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
REL = Path(sys.argv[1])
FACTS = ["loc", "methods", "max_ccn", "changes_12m", "authors_12m", "past_fixes"]
KEY = ["project", "date", "group_name", "path", "file_id"]
KINDS = {"fix": ("n_fix_items", ["llm_high_risk_kind_p", "llm_cause_unclear_p", "llm_partial_fix_p"],
                 ["llm_high_risk_kind_n", "llm_cause_unclear_n", "llm_partial_fix_n"]),
         "commit": ("n_commit_items", ["llm_unlinked_fix_p", "llm_workaround_p", "revert_n"],
                    ["llm_unlinked_fix_n", "llm_workaround_n", "revert_n"])}
COMMON = dict(objective="binary", learning_rate=0.05, seed=42, deterministic=True, force_row_wise=True,
              num_threads=1, verbose=-1)
MODELS = {"team": (dict(COMMON, num_leaves=31, min_data_in_leaf=20), 200),          # base_model.PARAMS
          "small": (dict(COMMON, num_leaves=4, min_data_in_leaf=50, lambda_l2=10.0), 100)}
N = 30


def auc(y, s):
    r = pd.Series(s).rank(method="average").to_numpy()
    y = np.asarray(y)
    n1, n0 = y.sum(), len(y) - y.sum()
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def fit_auc(cfg, tr, ev, cols):
    params, rounds = cfg
    m = lgb.train(params, lgb.Dataset(tr[cols].astype(float), tr.label.to_numpy()), rounds)
    return auc(ev.label, m.predict(ev[cols].astype(float)))


def shuffle(d, cols, by, rng):
    d = d.copy()
    for _, idx in d.groupby(by).groups.items():
        d.loc[idx, cols] = d.loc[idx, cols].to_numpy()[rng.permutation(len(idx))]
    return d


def main():
    facts = pd.read_parquet(REL / "labelled_data" / "llm" / "llm_facts.parquet")
    for p in ["manifoldcf", "cayenne"]:
        s = pd.read_parquet(REL / "labelled_data" / f"snapshots_{p}.parquet")
        s = s[s.group_name.isin(["oldest", "middle"])].copy()
        s["label"] = s.label.astype(int)
        df = s.merge(facts, on=KEY, how="left", validate="1:1")
        for n_col, _, _ in KINDS.values():
            df[n_col] = df[n_col].fillna(0).astype(int)
        print(f"\n=== {p}")
        print(f"  n_commit_items == min(changes_12m, 10): {(df.n_commit_items == df.changes_12m.clip(upper=10)).mean():.2%}")
        print(f"  n_fix_items == min(past_fixes, 5):      {(df.n_fix_items == df.past_fixes.clip(upper=5)).mean():.2%}")
        for kind, (n_col, p_cols, n_cols) in KINDS.items():
            e = df[df[n_col] > 0]
            tr, ev = e[e.group_name == "oldest"], e[e.group_name == "middle"]
            sums = [c for c in p_cols if c.endswith("_p")]
            sh = shuffle(e, p_cols, ["date"], np.random.default_rng(0))
            bad = (sh[sums].max(axis=1) > sh[n_col] + 1e-9).mean()
            print(f"\n  {kind}: train {len(tr):,} files ({tr.label.sum()} positives), middle {len(ev):,} "
                  f"({ev.label.sum()} positives); impossible rows after a within-date shuffle: {bad:.1%}")
            rows = []
            for name, cfg in MODELS.items():
                rng = np.random.default_rng(7)
                r = {"model": name, "control": fit_auc(cfg, tr, ev, FACTS),
                     "real": fit_auc(cfg, tr, ev, FACTS + p_cols)}
                noise, strat = [], []
                for _ in range(N):
                    z = ["z1", "z2", "z3"]
                    noise.append(fit_auc(cfg, tr.assign(**{c: rng.random(len(tr)) for c in z}),
                                         ev.assign(**{c: rng.random(len(ev)) for c in z}), FACTS + z))
                    strat.append(fit_auc(cfg, shuffle(tr, p_cols, ["date", n_col], rng),
                                         shuffle(ev, p_cols, ["date", n_col], rng), FACTS + p_cols))
                r["control+3 random"] = np.mean(noise)
                r["shuffled (date x count)"] = np.mean(strat)
                r["share shuffled >= real"] = np.mean(np.array(strat) >= r["real"])
                for k in (3, 2):
                    rd = lambda d: d.assign(**{c: d[c].round(k) for c in sums})
                    r[f"real, {k} decimals"] = fit_auc(cfg, rd(tr), rd(ev), FACTS + p_cols)
                r["yes-counts"] = fit_auc(cfg, tr, ev, FACTS + n_cols)
                rows.append(r)
            print(pd.DataFrame(rows).set_index("model").round(3).to_string())


if __name__ == "__main__":
    main()
