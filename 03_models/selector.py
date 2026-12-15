"""Selectors: two ridge regressions (one per kind of history) that predict, before the LLM is
called, how much re-scoring a file would improve the date's recall at 20% of lines.

Target (rank-based, replaces the draft's |base - y| - |rescore - y|; deviations_from_draft.md O1):
  target_<kind> of file i on date d = recall@20% LOC on d with ONLY file i's base score swapped
  for its new score (new_scores), minus recall@20% LOC with the base scores. Ranking: Eq. 1 (metrics.eq1).
  It is > 0 when the swap lifts a later-fixed file above the 20% line (or drops a file that
  was taking lines from one), < 0 in the opposite cases, 0 when nothing crosses the line.
  Scores come from the rolling run (rescore_model.py: models trained on earlier dates only).

Selector inputs (never the LLM's answers): the six facts (log1p), the base score, the number of
past-fix items and recent-commit items, and the distance from the 20% line in the base reading
order (signed and absolute; share of the date's lines read before the file, minus 0.20).
Ridge, alpha 1.0, standardized inputs, no tuning.

Dev check on the middle dates, leave-one-date-out (the selector for date d is trained on the
other middle dates). Budget per date: 10% of the date's files (capped at the eligible files).
  none       base scores only
  A_<kind>   the riskiest eligible files by base score are re-scored
  B_<kind>   the files with the highest predicted improvement are re-scored
  C          per file the kind with the higher predicted improvement, then the top files
  random     random eligible files, 20 repeats; oracle = true improvement (upper bound only)

Output (git-ignored):
  outputs/03_models/selector_targets_<rule>_<project>.parquet   per middle-date file
  outputs/04_eval/selector_middle_per_date.csv, selector_middle_summary.csv
  saved_models/selector_<rule>_<kind>_<project>.json             fit on all middle dates: inputs,
      scaler mean/scale, ridge coefficients and intercept (JSON, not pickle: safe to share);
      prediction = intercept + sum(coef * (x - mean) / scale), see to_json()
Re-scoring rules compared (draft Step 7: chosen on the middle dates, frozen before the test):
raw, quantile, ratio (see new_scores).
Usage: .venv/bin/python 03_models/selector.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "04_eval"))
from dev_data import FACTS, PROJECTS, REPO, load_dev  # noqa: E402
import seeds  # noqa: E402
from metrics import BUDGET, eq1, reading_order, recall_at_budget, size_percentile  # noqa: E402
from rescore_model import KEY, KINDS  # noqa: E402

SCORES = REPO / "outputs" / "03_models"
EVAL = REPO / "outputs" / "04_eval"
MODELS = REPO / "saved_models"
SHARE = 0.10
ALPHA = 1.0
N_RANDOM = 20
RULES = ("raw", "quantile", "ratio")   # how a re-score replaces the base score, see new_scores()
INPUTS = [f"log_{f}" for f in FACTS] + ["base", "log_n_fix_items", "log_n_commit_items",
                                        "dist_line", "abs_dist_line"]


class Day:
    """One date: fast Eq. 1 reading order and recall with some files' scores swapped."""

    def __init__(self, d: pd.DataFrame):
        self.d = d.reset_index(drop=True)
        self.loc = self.d["loc"].to_numpy(float)
        self.y = self.d.label.to_numpy()
        self.pct = size_percentile(self.d["loc"]).to_numpy()
        self.path_rank = self.d.path.rank(method="first").to_numpy()
        self.base = self.d.base.to_numpy()
        self.limit = BUDGET * self.loc.sum()
        self.pos = self.y.sum()
        self.base_recall = self.recall(self.base)

    def order(self, score):
        key = score / (1 + self.pct)                             # Eq. 1
        return np.lexsort((self.path_rank, self.loc, -key))      # ties: smaller file, then path

    def recall(self, score):
        o = self.order(score)
        n = np.searchsorted(np.cumsum(self.loc[o]) > self.limit, True)
        return self.y[o[:n]].sum() / self.pos if self.pos else np.nan

    def swapped(self, idx, new):
        s = self.base.copy()
        s[idx] = new[idx]
        return self.recall(s)

    def dist_line(self):
        o = self.order(self.base)
        before = np.empty_like(self.loc)
        before[o] = np.cumsum(self.loc[o]) - self.loc[o]
        return before / self.loc.sum() - BUDGET


def new_scores(x: pd.DataFrame, kind: str, rule: str) -> np.ndarray:
    """The score a file gets if it is re-scored (NaN if it has no history of that kind).
    raw       the re-score as is
    quantile  among the date's eligible files, the base score at the file's re-score rank
              (the LLM re-orders the eligible files; the base score scale is kept)
    ratio     base * rescore / control (only the LLM facts' relative effect moves the score)"""
    r = x[f"rescore_{kind}"].to_numpy()
    if rule == "raw":
        return r
    if rule == "ratio":
        return x.base.to_numpy() * r / x[f"rescore_{kind}_ctrl"].to_numpy()
    el = np.flatnonzero(~np.isnan(r))
    out = np.full(len(r), np.nan)
    ranks = pd.Series(r[el]).rank(method="first").to_numpy().astype(int) - 1
    out[el] = np.sort(x.base.to_numpy()[el])[ranks]
    return out


def build(project: str, rule: str) -> pd.DataFrame:
    """Middle-date files with rolling scores, selector inputs and the rank-based targets."""
    r = pd.read_parquet(SCORES / f"rolling_scores_{project}.parquet")
    r = r.drop(columns=[c for c in r if c.startswith("improve_")])     # draft target, not used
    facts = load_dev(project, "middle")[KEY + FACTS]
    r = r.merge(facts.drop(columns="loc"), on=KEY, how="left", validate="1:1")
    parts = []
    for _, d in r.groupby("date", sort=True):
        day = Day(d)
        assert np.isclose(day.base_recall, recall_at_budget(
            d.label, d["loc"], reading_order(eq1(d.base, d["loc"]), d["loc"], d.path))[0],
            equal_nan=True), "fast recall differs from metrics.recall_at_budget"
        x = day.d
        x["dist_line"] = day.dist_line()
        x["abs_dist_line"] = x.dist_line.abs()
        for kind in KINDS:
            new = new_scores(x, kind, rule)
            x[f"new_{kind}"] = new
            x[f"target_{kind}"] = [day.swapped([i], new) - day.base_recall if not np.isnan(new[i])
                                   else np.nan for i in range(len(x))]
        parts.append(x)
    df = pd.concat(parts, ignore_index=True)
    for f in FACTS + ["n_fix_items", "n_commit_items"]:
        df[f"log_{f}"] = np.log1p(df[f])
    return df


def fit(train: pd.DataFrame, kind: str):
    t = train[train[f"target_{kind}"].notna()]
    return make_pipeline(StandardScaler(), Ridge(alpha=ALPHA)).fit(t[INPUTS], t[f"target_{kind}"])


def to_json(sel, rule: str, kind: str, project: str) -> str:
    scaler, ridge = sel[0], sel[-1]
    return json.dumps({
        "project": project, "kind": kind, "rule": rule, "alpha": ALPHA,
        "target": "change in recall@20% LOC (Eq. 1) when only this file is re-scored",
        "inputs": INPUTS,
        "mean": [round(float(v), 12) for v in scaler.mean_],
        "scale": [round(float(v), 12) for v in scaler.scale_],
        "coef": [round(float(v), 12) for v in ridge.coef_],
        "intercept": round(float(ridge.intercept_), 12),
    }, indent=1) + "\n"


def evaluate(df: pd.DataFrame, project: str, rule: str) -> list[dict]:
    rng = np.random.default_rng(seeds.LIGHTGBM)
    rows = []
    dates = sorted(df.date.unique())
    for d in dates:
        x = df[df.date == d].reset_index(drop=True)
        day = Day(x)
        budget = int(round(SHARE * len(x)))
        pred, row = {}, {"rule": rule, "project": project, "date": d, "files": len(x), "positives": int(day.pos),
                         "budget": budget, "none": day.base_recall}
        for kind in KINDS:
            el = np.flatnonzero(x[f"rescore_{kind}"].notna().to_numpy())
            b = min(budget, len(el))
            new = x[f"new_{kind}"].to_numpy()
            sel = fit(df[df.date != d], kind)
            pred[kind] = np.full(len(x), -np.inf)
            pred[kind][el] = sel.predict(x.loc[el, INPUTS])

            def top(v):
                return el[np.argsort(-v[el], kind="stable")[:b]]
            row[f"A_{kind}"] = day.swapped(top(x.base.to_numpy()), new)
            row[f"B_{kind}"] = day.swapped(top(pred[kind]), new)
            row[f"oracle_{kind}"] = day.swapped(top(x[f"target_{kind}"].fillna(-np.inf).to_numpy()), new)
            row[f"random_{kind}"] = np.mean([day.swapped(rng.choice(el, b, replace=False), new)
                                             for _ in range(N_RANDOM)])
        # C: best kind per file by predicted improvement, then the top files overall
        best = np.where(pred["fix"] >= pred["commit"], "fix", "commit")
        val = np.maximum(pred["fix"], pred["commit"])
        el = np.flatnonzero(np.isfinite(val))
        chosen = el[np.argsort(-val[el], kind="stable")[:min(budget, len(el))]]
        s = day.base.copy()
        for kind in KINDS:
            idx = chosen[best[chosen] == kind]
            s[idx] = x[f"new_{kind}"].to_numpy()[idx]
        row["C"] = day.recall(s)
        row["C_share_fix"] = float((best[chosen] == "fix").mean())
        rows.append(row)
    return rows


def main():
    EVAL.mkdir(parents=True, exist_ok=True)
    MODELS.mkdir(parents=True, exist_ok=True)
    rows = []
    for rule in RULES:
        for p in PROJECTS:
            df = build(p, rule)
            df.to_parquet(SCORES / f"selector_targets_{rule}_{p}.parquet", index=False)
            print(f"\n[{rule}] {p}: {df.date.nunique()} middle dates, {len(df):,} files")
            for kind in KINDS:
                t = df[f"target_{kind}"].dropna()
                print(f"  target_{kind}: {len(t):,} eligible files, non-zero {(t != 0).sum()} "
                      f"(+ {(t > 0).sum()}, - {(t < 0).sum()}), sum {t.sum():+.3f}")
                sel = fit(df, kind)
                (MODELS / f"selector_{rule}_{kind}_{p}.json").write_text(to_json(sel, rule, kind, p))
                coef = pd.Series(sel[-1].coef_, index=INPUTS).round(4)
                print(f"  selector_{kind} top coefficients (standardized):",
                      coef.reindex(coef.abs().sort_values(ascending=False).index).head(5).to_dict())
            rows += evaluate(df, p, rule)
    per_date = pd.DataFrame(rows)
    per_date.to_csv(EVAL / "selector_middle_per_date.csv", index=False)
    cols = ["none", "A_fix", "B_fix", "random_fix", "oracle_fix",
            "A_commit", "B_commit", "random_commit", "oracle_commit", "C", "C_share_fix"]
    summary = per_date.groupby(["project", "rule"])[cols].mean()
    summary.to_csv(EVAL / "selector_middle_summary.csv")
    print("\nMean recall@20% LOC (Eq. 1) over middle dates, selectors leave-one-date-out:")
    print(summary.round(3).T.to_string())


if __name__ == "__main__":
    main()
