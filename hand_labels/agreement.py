"""Hand check (Phase 4b step 2, M11): agreement between the two reviewers and between each reviewer and Qwen.

Inputs:
  hand_labels/reviewer_A.csv, reviewer_B.csv   one row per item: input_id, kind (commit or fix), and the answers
                                               (type for commits; high_risk_kind, cause_unclear, partial_fix for
                                               fixes), extracted from the reviewers' spreadsheets
  data/llm/answers.parquet                     Qwen's answers (the value it wrote, greedy decoding)
  data/llm/input_map.parquet                   where each input comes from (project, date group)

For each question: Cohen's kappa with a 95% bootstrap interval (2,000 resamples of items, seed 42), the share of
items with the same answer, and the answer counts. Rule (RUNNING.md Phase 4b step 2): kappa >= 0.6.
Kappa is undefined (shown empty) when both raters give one answer only, and unstable when one answer is rare:
with 20 fix items, read the fix questions with the counts and the raw agreement.

Usage: .venv/Scripts/python.exe hand_labels/agreement.py
Output: hand_labels/agreement.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO))
import seeds  # noqa: E402

QUESTIONS = {"commit": ["type"], "fix": ["high_risk_kind", "cause_unclear", "partial_fix"]}
N_BOOT = 2000
RULE = 0.6


def kappa(a, b) -> float:
    a, b = np.asarray(a, dtype=object), np.asarray(b, dtype=object)
    cats = sorted(set(a) | set(b))
    po = float(np.mean(a == b))
    pe = sum(float(np.mean(a == c)) * float(np.mean(b == c)) for c in cats)
    return np.nan if pe == 1 else (po - pe) / (1 - pe)


def boot_interval(a, b, rng):
    a, b, n = np.asarray(a, dtype=object), np.asarray(b, dtype=object), len(a)
    vals = [kappa(a[i], b[i]) for i in (rng.integers(0, n, n) for _ in range(N_BOOT))]
    vals = np.array([v for v in vals if not np.isnan(v)])
    return (np.nan, np.nan) if len(vals) < N_BOOT / 2 else tuple(np.quantile(vals, [0.025, 0.975]))


def main():
    read = lambda f: pd.read_csv(HERE / f, dtype={"input_id": str}).assign(  # noqa: E731
        input_id=lambda d: d.input_id.str.strip()).set_index("input_id")      # one id in B had a trailing space
    a, b = read("reviewer_A.csv"), read("reviewer_B.csv")
    if set(a.index) != set(b.index):
        raise SystemExit("the two reviewers did not label the same items")
    llm = pd.read_parquet(REPO / "data" / "llm" / "answers.parquet").set_index("input_id")
    imap = pd.read_parquet(REPO / "data" / "llm" / "input_map.parquet")
    missing = sorted(set(a.index) - set(llm.index))
    if missing:
        raise SystemExit(f"{len(missing)} items are not in the LLM inputs, e.g. {missing[:3]}")
    src = imap[imap.input_id.isin(a.index)].drop_duplicates("input_id")
    print(f"{len(a)} items ({a.kind.value_counts().to_dict()}), from {src.project.nunique()} projects; "
          f"date groups {src.group_name.value_counts().to_dict()}; LLM run {sorted(llm.loc[a.index, 'run_id'].unique())}")

    rng = np.random.default_rng(seeds.RANDOM_BASELINE)
    rows = []
    for kind, qs in QUESTIONS.items():
        ids = a.index[a.kind == kind]
        for q in qs:
            raters = {"A": a.loc[ids, q].astype(str), "B": b.loc[ids, q].astype(str),
                      "Qwen": llm.loc[ids, q].astype(str)}
            for x, y in (("A", "B"), ("A", "Qwen"), ("B", "Qwen")):
                k = kappa(raters[x], raters[y])
                lo, hi = boot_interval(raters[x], raters[y], rng)
                rows.append({"question": q, "items": len(ids), "pair": f"{x}-{y}", "kappa": k, "ci_low": lo,
                             "ci_high": hi, "agreement": float((raters[x].to_numpy() == raters[y].to_numpy()).mean()),
                             "meets_rule": bool(k >= RULE) if not np.isnan(k) else None,
                             f"{x}_counts": raters[x].value_counts().to_dict(),
                             f"{y}_counts": raters[y].value_counts().to_dict()})
    out = pd.DataFrame(rows)
    cols = ["question", "items", "pair", "kappa", "ci_low", "ci_high", "agreement", "meets_rule"]
    out[cols].to_csv(HERE / "agreement.csv", index=False)
    pd.set_option("display.width", 200)
    print(out[cols].round(3).to_string(index=False))
    print("\nAnswer counts per rater:")
    for kind, qs in QUESTIONS.items():
        ids = a.index[a.kind == kind]
        for q in qs:
            print(f"  {q:15s} A {a.loc[ids, q].value_counts().to_dict()}  B {b.loc[ids, q].value_counts().to_dict()}  "
                  f"Qwen {llm.loc[ids, q].astype(str).value_counts().to_dict()}")


if __name__ == "__main__":
    main()
