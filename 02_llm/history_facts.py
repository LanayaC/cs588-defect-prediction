"""History-text facts per file and date (the second LLM arm, changes M9 and M10).

From the item-level answers (answers.parquet, prompts commit_message v2 and fix_item v3) and the
item lists (input_map.parquet). Every date is covered; no label is read.

  item counts (no LLM; also in the control rows)
    n_commit_items       recent commits listed for the file (at most 10, 12 months)
    n_fix_items          past bug-fix items listed (at most 5)
  LLM facts
    llm_type_share_<t>   mean over the recent commits of P(type = t), t in fix / behavior_change /
                         cleanup / unclear. Commit type is the one history answer with a signal among
                         files with the same number of commits (IMPLEMENTATION_PLAN.md section 2.3,
                         branch old-method).
    llm_<q>_any          largest P(yes) over the past bug-fix items, q in high_risk_kind / cause_unclear /
                         partial_fix
    llm_<q>_share        mean P(yes) over those items
  keyword versions (no LLM, change M13): kw_type_share_<t>, kw_<q>_any, kw_<q>_share, from the same
  text (keyword_facts.py; the commit type rule is the frozen rule of analysis script 17)

Why "share" and "any" instead of the draft's sums: sums grow with the number of items (weak point D3),
and their advantage came from near-zero probabilities and an overfit control (D4, D5). Probabilities
below FLOOR are set to 0 (D4: trees split on values like 1e-16). Files with no item get 0 everywhere
(change M12: one model on all files).
Dropped from the draft: workaround, revert and unlinked fix (almost always 0, weak point D7).

Output (git-ignored): data/llm/history_facts.parquet
Usage: .venv/Scripts/python.exe 02_llm/history_facts.py
"""
import pandas as pd

import llm
from keyword_facts import TYPES, keyword_facts

KEY = ["project", "date", "group_name", "path", "file_id"]
FIX_Q = ["high_risk_kind", "cause_unclear", "partial_fix"]
FLOOR = 1e-3
COUNTS = ["n_commit_items", "n_fix_items"]
LLM_COLS = [f"llm_type_share_{t}" for t in TYPES] + [f"llm_{q}_{a}" for q in FIX_Q for a in ("any", "share")]
KW_COLS = [f"kw_type_share_{t}" for t in TYPES] + [f"kw_{q}_{a}" for q in FIX_Q for a in ("any", "share")]


def floor(x: pd.Series) -> pd.Series:
    x = x.astype(float)
    return x.where(x >= FLOOR, 0.0)


def item_table() -> pd.DataFrame:
    imap = pd.read_parquet(llm.LLM_DATA / "input_map.parquet")
    ans = pd.read_parquet(llm.LLM_DATA / "answers.parquet")
    inputs = pd.read_parquet(llm.LLM_DATA / "inputs.parquet")
    assert imap.duplicated(KEY + ["kind", "commit_id"]).sum() == 0, "an item is listed twice"
    assert set(imap.input_id) <= set(ans.input_id), "an input has no answer: run run_qwen.py"
    kf = keyword_facts(inputs).drop(columns="kind")
    it = imap.merge(ans, on=["input_id", "kind"], how="left", validate="m:1")
    it = it.merge(kf, on="input_id", how="left", validate="m:1")
    com, fix = it.kind == "commit", it.kind == "fix"
    for t in TYPES:
        it[f"llm_type_share_{t}"] = floor(it[f"type_p_{t}"]).where(com)
        it[f"kw_type_share_{t}"] = (it.kw_type == t).astype(float).where(com)
    for q in FIX_Q:
        p = floor(it[f"{q}_p_yes"]).where(fix)
        k = it[f"kw_{q}"].astype(float).where(fix)
        for a in ("any", "share"):
            it[f"llm_{q}_{a}"], it[f"kw_{q}_{a}"] = p, k
    it["n_commit_items"], it["n_fix_items"] = com.astype(int), fix.astype(int)
    return it


def file_facts(it: pd.DataFrame) -> pd.DataFrame:
    g = it.groupby(KEY, sort=True)
    out = g[COUNTS].sum()
    mean_cols = [c for c in LLM_COLS + KW_COLS if not c.endswith("_any")]
    max_cols = [c for c in LLM_COLS + KW_COLS if c.endswith("_any")]
    out = out.join(g[mean_cols].mean()).join(g[max_cols].max())
    return out.fillna(0.0).reset_index()


def main():
    ff = file_facts(item_table())
    ff.to_parquet(llm.LLM_DATA / "history_facts.parquet", index=False)
    print(f"{len(ff):,} file-dates with at least one item")
    for p, x in ff.groupby("project"):
        cm, fx = x[x.n_commit_items > 0], x[x.n_fix_items > 0]
        print(f"\n{p}: {len(cm):,} file-dates with recent commits, {len(fx):,} with past fixes")
        for c in LLM_COLS + KW_COLS:
            y = cm if "type" in c else fx
            print(f"  {c:32s} mean {y[c].mean():.3f}  share > 0 {(y[c] > 0).mean():.1%}")


if __name__ == "__main__":
    main()
