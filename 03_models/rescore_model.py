"""Re-scoring models (model #2): LightGBM on the six facts plus 3 LLM facts, one model per
kind of history (past bug fixes, recent commits) and per project. Same settings as the base
model (base_model.PARAMS), so any change comes from the LLM facts.

A model for one kind is trained and used only on files that have that kind of history
(n_fix_items > 0 or n_commit_items > 0 in data/llm/llm_facts.parquet).

Control: rescore_<kind>_ctrl is the same model with no LLM facts (six facts, eligible files only).
The LLM effect is rescore vs ctrl, not rescore vs base: they also differ in the training files.

LLM facts. Main version = probability sums (column rescore_<kind>); the yes-counts are reported
alongside (rescore_<kind>_n). Chosen on the middle dates, before the freeze: the counts did not
beat the control, the sums did (see deviations_from_draft.md).
  fix      llm_high_risk_kind_p, llm_cause_unclear_p, llm_partial_fix_p    (_n: the yes-counts)
  commit   llm_unlinked_fix_p, llm_workaround_p, revert_n                  (_n: the yes-counts)
  (revert is a regex, so it is a count in both versions)

Two runs, both on oldest and middle dates only (dev_data.load_dev):
  fixed    train base + re-scoring models on the oldest dates, score the middle dates
  rolling  for each middle date d: train both on every date before d (oldest + earlier middle),
           score d. Gives the per-file improvement the selectors learn from:
           improve_<kind> = |base - label| - |rescore - label|  (> 0: the LLM facts helped)

Output (git-ignored):
  saved_models/rescore_<kind>_<project>.txt                 (fixed run, main version)
  outputs/03_models/rescore_scores_<project>.parquet        fixed run, one row per middle-date file
  outputs/03_models/rolling_scores_<project>.parquet        rolling run, one row per middle-date file
Usage: .venv/bin/python 03_models/rescore_model.py
"""
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import log_loss, roc_auc_score

from base_model import MODELS, OUT, PARAMS, train as train_base
from dev_data import FACTS, PROJECTS, REPO, load_dev

LLM_FACTS = REPO / "data" / "llm" / "llm_facts.parquet"
KEY = ["project", "date", "group_name", "path", "file_id"]
KINDS = {
    "fix": ("n_fix_items", {
        "n": ["llm_high_risk_kind_n", "llm_cause_unclear_n", "llm_partial_fix_n"],
        "p": ["llm_high_risk_kind_p", "llm_cause_unclear_p", "llm_partial_fix_p"],
        "ctrl": []}),
    "commit": ("n_commit_items", {
        "n": ["llm_unlinked_fix_n", "llm_workaround_n", "revert_n"],
        "p": ["llm_unlinked_fix_p", "llm_workaround_p", "revert_n"],
        "ctrl": []}),
}


def load(project: str) -> pd.DataFrame:
    df = load_dev(project, ["oldest", "middle"])
    df = df.merge(pd.read_parquet(LLM_FACTS), on=KEY, how="left", validate="1:1")
    for n_col, _ in KINDS.values():
        df[n_col] = df[n_col].fillna(0).astype(int)
    return df


MAIN = "p"
VARIANTS = ("p", "n", "ctrl")


def features(kind: str, variant: str) -> list[str]:
    return FACTS + KINDS[kind][1][variant]


def eligible(df: pd.DataFrame, kind: str) -> pd.DataFrame:
    return df[df[KINDS[kind][0]] > 0]


def train_rescore(train_df: pd.DataFrame, kind: str, variant: str = MAIN) -> lgb.LGBMClassifier:
    tr = eligible(train_df, kind)
    cols = features(kind, variant)
    return lgb.LGBMClassifier(**PARAMS).fit(tr[cols], tr.label)


def score_all(tr: pd.DataFrame, ev: pd.DataFrame, check: bool = False) -> tuple[pd.DataFrame, dict]:
    """Train base + every re-scoring model on tr, score ev. Re-scores are NaN on ineligible files."""
    out = ev[KEY + ["loc", "label", "n_fix_items", "n_commit_items"]].copy()
    base = train_base(tr)
    out["base"] = base.predict_proba(ev[FACTS])[:, 1]
    models = {"base": base}
    for kind in KINDS:
        el = eligible(ev, kind).index
        for v in VARIANTS:
            m = train_rescore(tr, kind, v)
            col = f"rescore_{kind}" + ("" if v == MAIN else f"_{v}")
            out[col] = np.nan
            out.loc[el, col] = m.predict_proba(ev.loc[el, features(kind, v)])[:, 1]
            if check:
                s2 = train_rescore(tr, kind, v).predict_proba(ev.loc[el, features(kind, v)])[:, 1]
                assert np.array_equal(out.loc[el, col].to_numpy(), s2), "training is not deterministic"
            models[col] = m
        out[f"improve_{kind}"] = (out.base - out.label).abs() - (out[f"rescore_{kind}"] - out.label).abs()
    return out, models


def placebo_logloss(tr, ev, kind, seed=42) -> float:
    """Log loss of the main re-scoring model when the LLM facts are shuffled between eligible
    files within each date (train and score), as a quick check that the content matters."""
    rng = np.random.default_rng(seed)
    cols = KINDS[kind][1][MAIN]

    def shuffle(d):
        d = eligible(d, kind).copy()
        for _, idx in d.groupby("date").groups.items():
            d.loc[idx, cols] = d.loc[idx, cols].to_numpy()[rng.permutation(len(idx))]
        return d

    trs, evs = shuffle(tr), shuffle(ev)
    m = lgb.LGBMClassifier(**PARAMS).fit(trs[features(kind, MAIN)], trs.label)
    return log_loss(evs.label, m.predict_proba(evs[features(kind, MAIN)])[:, 1], labels=[0, 1])


def report(project: str, s: pd.DataFrame, title: str):
    print(f"\n{project} - {title}: {s.date.nunique()} middle dates, {len(s):,} file-dates, "
          f"{s.label.sum()} positives")
    for kind in KINDS:
        e = s[s[f"rescore_{kind}"].notna()]
        y = e.label
        line = (f"  {kind:6s} eligible {len(e):5,} ({len(e) / len(s):.0%}), positives {y.sum():3d} "
                f"(rate {y.mean():.3f}) | mean score base {e.base.mean():.3f} "
                f"ctrl {e[f'rescore_{kind}_ctrl'].mean():.3f} "
                f"counts {e[f'rescore_{kind}_n'].mean():.3f} sums (main) {e[f'rescore_{kind}'].mean():.3f}")
        print(line)
        if y.nunique() == 2:
            ll = {c: log_loss(y, e[c], labels=[0, 1])
                  for c in ["base", f"rescore_{kind}_ctrl", f"rescore_{kind}_n", f"rescore_{kind}"]}
            auc = {c: roc_auc_score(y, e[c]) for c in ll}
            print("         log loss " + "  ".join(f"{k} {v:.4f}" for k, v in ll.items()))
            print("         AUC      " + "  ".join(f"{k} {v:.3f}" for k, v in auc.items()))
            imp = e[f"improve_{kind}"]
            print(f"         per-file improvement: mean {imp.mean():+.4f}, share > 0 {(imp > 0).mean():.1%}")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    MODELS.mkdir(parents=True, exist_ok=True)
    for p in PROJECTS:
        df = load(p)
        old, mid = df[df.group_name == "oldest"], df[df.group_name == "middle"]

        fixed, models = score_all(old, mid, check=True)
        fixed.to_parquet(OUT / f"rescore_scores_{p}.parquet", index=False)
        for kind in KINDS:
            models[f"rescore_{kind}"].booster_.save_model(str(MODELS / f"rescore_{kind}_{p}.txt"))
        report(p, fixed, "fixed (trained on oldest dates)")
        for kind in KINDS:
            m = models[f"rescore_{kind}"]
            gain = pd.Series(m.booster_.feature_importance("gain"), index=features(kind, MAIN))
            print(f"  {kind} gain share:", (gain / gain.sum()).round(3).sort_values(ascending=False).to_dict())
            print(f"  {kind} placebo log loss (LLM facts shuffled within date): "
                  f"{placebo_logloss(old, mid, kind):.4f}")

        parts = []
        for d in sorted(mid.date.unique()):
            s, _ = score_all(df[df.date < d], df[df.date == d])
            parts.append(s)
        rolling = pd.concat(parts, ignore_index=True)
        rolling.to_parquet(OUT / f"rolling_scores_{p}.parquet", index=False)
        report(p, rolling, "rolling (trained on every earlier date)")


if __name__ == "__main__":
    main()
