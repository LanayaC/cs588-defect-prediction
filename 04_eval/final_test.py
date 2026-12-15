"""Final test on the newest 3 dates. OPENED EARLY on 2026-12-15 at the user's request, before
the method was frozen (see deviations_from_draft.md, D6). Treat these numbers as a look at the
test set, not as the study's pre-registered result.

Models (nothing is tuned on the test dates):
  base       LightGBM on the six facts, trained on all oldest + middle dates
  re-score   LightGBM on six facts + 3 LLM probability sums, per kind of history, same training
             dates, files with that history only (rescore_model.py); the no-LLM control too
  selectors  the ridge selectors fit on the middle dates (saved_models/selector_<rule>_*.json)
Labels: data/processed/final_labels_<project>.parquet (04_eval/final_labels.py).

Methods per test date (draft Sec. 2 and Step 8). Budget = 10% of the date's files, capped at
the files with recent commits; every method makes that many LLM calls:
  none        base scores only
  random      random files with recent commits, recent-commit history (20 repeats, averaged)
  A           the riskiest files (base score), recent-commit history       (usual approach)
  near_line   the files closest to the 20% line, recent-commit history
  B           the selector's top files, recent-commit history
  C           the selector's top files, history kind chosen per file       (ours)
  placebo     C, with the LLM facts shuffled between files within the date (20 shuffles, averaged)
  all_commit  every file with recent commits re-scored (reference only, larger budget)
A re-scored file's new score follows the swap rule (selector.new_scores); all three rules are
run, `quantile` is the one proposed in deviations O2.

Metric: recall at 20% LOC (Eq. 1 order, stop before the first file past 20% of lines), per date
and pooled over the 3 dates (found / positives). AP per date. 95% paired bootstrap intervals for
pooled differences: files resampled within each date, 1,000 repeats (seed seeds.BOOTSTRAP).
Draft win rule: C beats A and the placebo by >= 2 points, interval above 0.

Output (git-ignored): outputs/04_eval/final_test_per_date.csv, final_test_pooled.csv,
                      final_test_differences.csv
Usage: .venv/bin/python 04_eval/final_test.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "03_models"))
sys.path.insert(0, str(ROOT / "04_eval"))
from base_model import train as train_base  # noqa: E402
from dev_data import FACTS, PROJECTS  # noqa: E402  (puts the repo root on sys.path)
import seeds  # noqa: E402
from metrics import BUDGET, size_percentile  # noqa: E402
from rescore_model import KEY, KINDS, LLM_FACTS, MAIN, eligible, features, train_rescore  # noqa: E402
from selector import RULES, Day, new_scores  # noqa: E402

SHARE, N_RANDOM, N_PLACEBO, N_BOOT = 0.10, 20, 20, 1000
OUT = ROOT / "outputs" / "04_eval"
MODELS = ROOT / "saved_models"
METHODS = ["none", "random", "A", "near_line", "B", "C", "placebo", "all_commit"]
DIFFS = [("C", "A"), ("C", "placebo"), ("B", "A"), ("C", "B"), ("C", "none"), ("A", "none")]


def load(project: str) -> pd.DataFrame:
    snap = pd.read_parquet(ROOT / "data" / "processed" / f"snapshots_{project}.parquet",
                           columns=["project", "date", "group_name", "path", "file_id", *FACTS, "label"])
    lab = pd.read_parquet(ROOT / "data" / "processed" / f"final_labels_{project}.parquet")
    new = snap.group_name == "newest"
    snap.loc[new, "label"] = snap[new].merge(lab, on=["project", "date", "path", "file_id"],
                                             how="left", validate="1:1").label_y.to_numpy()
    assert snap.label.notna().all()
    snap["label"] = snap.label.astype(int)
    df = snap.merge(pd.read_parquet(LLM_FACTS), on=KEY, how="left", validate="1:1")
    for n_col, _ in KINDS.values():
        df[n_col] = df[n_col].fillna(0).astype(int)
    return df.sort_values(["date", "path"]).reset_index(drop=True)


def selector_inputs(x: pd.DataFrame, day: Day) -> pd.DataFrame:
    x["dist_line"] = day.dist_line()
    x["abs_dist_line"] = x.dist_line.abs()
    for f in FACTS + ["n_fix_items", "n_commit_items"]:
        x[f"log_{f}"] = np.log1p(x[f])
    return x


def predict_selector(x: pd.DataFrame, rule: str, kind: str, project: str) -> np.ndarray:
    s = json.loads((MODELS / f"selector_{rule}_{kind}_{project}.json").read_text())
    X = x[s["inputs"]].to_numpy(float)
    p = s["intercept"] + ((X - np.array(s["mean"])) / np.array(s["scale"])) @ np.array(s["coef"])
    return np.where(x[f"rescore_{kind}"].notna(), p, -np.inf)


def rescore(x: pd.DataFrame, models: dict) -> pd.DataFrame:
    for kind in KINDS:
        el = eligible(x, kind).index
        for v, col in (("p", f"rescore_{kind}"), ("ctrl", f"rescore_{kind}_ctrl")):
            x[col] = np.nan
            if len(el):
                x.loc[el, col] = models[(kind, v)].predict_proba(x.loc[el, features(kind, v)])[:, 1]
    return x


def shuffled(x: pd.DataFrame, rng) -> pd.DataFrame:
    y = x.copy()
    for kind in KINDS:
        el = eligible(y, kind).index
        cols = KINDS[kind][1][MAIN]
        y.loc[el, cols] = y.loc[el, cols].to_numpy()[rng.permutation(len(el))]
    return y


def method_scores(x: pd.DataFrame, day: Day, rule: str, project: str, models: dict, rng) -> dict:
    """Final score vector per method (lists for the averaged ones)."""
    base = x.base.to_numpy()
    new = {k: new_scores(x, k, rule) for k in KINDS}
    el_c = np.flatnonzero(~np.isnan(new["commit"]))
    b = min(int(round(SHARE * len(x))), len(el_c))

    def swap(idx, kind_of):
        s = base.copy()
        for k in KINDS:
            i = np.asarray([j for j in idx if kind_of(j) == k], dtype=int)
            s[i] = new[k][i]
        return s

    def top(v, pool, n):
        return pool[np.argsort(-v[pool], kind="stable")[:n]]

    commit = lambda j: "commit"
    pred = {k: predict_selector(x, rule, k, project) for k in KINDS}
    best = np.where(pred["fix"] >= pred["commit"], "fix", "commit")
    val = np.maximum(pred["fix"], pred["commit"])
    pool_c = np.flatnonzero(np.isfinite(val))
    chosen_c = top(val, pool_c, b)
    kind_c = lambda j: best[j]

    out = {
        "none": base,
        "random": [swap(rng.choice(el_c, b, replace=False), commit) for _ in range(N_RANDOM)],
        "A": swap(top(base, el_c, b), commit),
        "near_line": swap(top(-x.abs_dist_line.to_numpy(), el_c, b), commit),
        "B": swap(top(pred["commit"], el_c, b), commit),
        "C": swap(chosen_c, kind_c),
        "all_commit": swap(el_c, commit),
    }
    plac = []
    for _ in range(N_PLACEBO):
        y = rescore(shuffled(x, rng), models)
        new_p = {k: new_scores(y, k, rule) for k in KINDS}
        s = base.copy()
        for k in KINDS:
            i = chosen_c[best[chosen_c] == k]
            s[i] = new_p[k][i]
        plac.append(s)
    out["placebo"] = plac
    out["_budget"], out["_share_fix"] = b, float((best[chosen_c] == "fix").mean()) if b else np.nan
    return out


def positions(day: Day, score) -> np.ndarray:
    pos = np.empty(len(score), int)
    pos[day.order(score)] = np.arange(len(score))
    return pos


def found_at(y, loc, pos, idx):
    """Positives found within 20% of lines on the rows idx, read in the order given by pos."""
    o = idx[np.argsort(pos[idx], kind="stable")]
    n = np.searchsorted(np.cumsum(loc[o]) > BUDGET * loc[o].sum(), True)
    return y[o[:n]].sum()


def ap(y, pos):
    o = np.argsort(pos)
    yy = y[o]
    return float((np.cumsum(yy) / np.arange(1, len(yy) + 1))[yy == 1].mean()) if yy.sum() else np.nan


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    per_date, pooled, diffs = [], [], []
    for p in PROJECTS:
        df = load(p)
        tr = df[df.group_name != "newest"]
        models = {(k, v): train_rescore(tr, k, v) for k in KINDS for v in ("p", "ctrl")}
        base_m = train_base(tr)
        test_dates = sorted(df[df.group_name == "newest"].date.unique())
        days = []
        for d in test_dates:
            x = df[df.date == d].reset_index(drop=True)
            x["base"] = base_m.predict_proba(x[FACTS])[:, 1]
            x = rescore(x, models)
            day = Day(x)
            days.append((d, selector_inputs(x, day), day))
        for rule in RULES:
            rng = np.random.default_rng(seeds.BOOTSTRAP)
            per_rule = []
            for d, x, day in days:
                sc = method_scores(x, day, rule, p, models, rng)
                y, loc = day.y, day.loc
                pos = {m: [positions(day, s) for s in (sc[m] if isinstance(sc[m], list) else [sc[m]])]
                       for m in METHODS}
                every = np.arange(len(x))
                row = {"project": p, "rule": rule, "date": d.date(), "files": len(x),
                       "positives": int(y.sum()), "budget": sc["_budget"], "C_share_fix": sc["_share_fix"]}
                for m in METHODS:
                    row[f"{m}_found"] = float(np.mean([found_at(y, loc, q, every) for q in pos[m]]))
                    row[f"{m}_recall"] = row[f"{m}_found"] / y.sum() if y.sum() else np.nan
                    row[f"{m}_ap"] = float(np.nanmean([ap(y, q) for q in pos[m]]))
                per_date.append(row)
                per_rule.append((y, loc, pos))
            # pooled recall + paired bootstrap over files within each date
            pr = {"project": p, "rule": rule, "positives": int(sum(y.sum() for y, _, _ in per_rule))}
            for m in METHODS:
                pr[m] = sum(r[f"{m}_found"] for r in per_date[-len(per_rule):]) / pr["positives"]
            pooled.append(pr)
            brng = np.random.default_rng(seeds.BOOTSTRAP)
            boot = {m: np.zeros(N_BOOT) for m in METHODS}
            tot = np.zeros(N_BOOT)
            for y, loc, pos in per_rule:
                for r in range(N_BOOT):
                    idx = brng.integers(0, len(y), len(y))
                    tot[r] += y[idx].sum()
                    for m in METHODS:
                        boot[m][r] += np.mean([found_at(y, loc, q, idx) for q in pos[m]])
            for a, b in DIFFS:
                dlt = (boot[a] - boot[b]) / tot
                diffs.append({"project": p, "rule": rule, "comparison": f"{a} - {b}",
                              "pooled_diff": pr[a] - pr[b], "ci_low": np.percentile(dlt, 2.5),
                              "ci_high": np.percentile(dlt, 97.5)})
            print(f"done {p} {rule}", flush=True)
    per_date = pd.DataFrame(per_date)
    pooled = pd.DataFrame(pooled)
    diffs = pd.DataFrame(diffs)
    per_date.to_csv(OUT / "final_test_per_date.csv", index=False)
    pooled.to_csv(OUT / "final_test_pooled.csv", index=False)
    diffs.to_csv(OUT / "final_test_differences.csv", index=False)
    pd.set_option("display.width", 200)
    print("\nPer date, recall at 20% LOC:")
    print(per_date[["project", "rule", "date", "files", "positives", "budget"] +
                   [f"{m}_recall" for m in METHODS]].round(3).to_string(index=False))
    print("\nPooled over the 3 test dates, recall at 20% LOC:")
    print(pooled.round(3).to_string(index=False))
    print("\nPooled differences with 95% paired bootstrap intervals:")
    print(diffs.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
