"""Per-file LLM facts: the item-level answers (answers.parquet) summed per (project, date, file).

Each file on each date has up to 5 past bug-fix items and up to 10 recent commit messages
(input_map.parquet). The facts are counts over those items, with one LLM version, one
soft version (sum of the answer probabilities) and one keyword version (keyword_facts.py):

  past bug-fix items (NaN when the file has none)
    llm_high_risk_n      fact 1  items answered high_risk_kind = yes
    llm_cause_unclear_n  fact 2  items answered cause_unclear = yes
    llm_partial_fix_n    fact 3  items answered partial_fix = yes
  recent commit messages (NaN when the file has none)
    llm_unlinked_fix_n   fact 4  commits typed "fix" that have no SmartSHARK issue link
    llm_workaround_n     fact 5  commits answered workaround = yes
    revert_n             fact 6  commits matching keyword_facts.REVERT (same in both versions)

  *_p    the same sums over the probabilities (type_p_fix, *_p_yes) instead of the answers
  kw_*   the keyword versions of facts 1-5
  n_fix_items, n_commit_items   how many items the file has

No label is read: every date is covered, as in inputs.parquet.
Output (git-ignored): data/llm/llm_facts.parquet
Usage: .venv/bin/python 02_llm/llm_facts.py
"""
import pandas as pd

import llm
from keyword_facts import keyword_facts

KEY = ["project", "date", "group_name", "path", "file_id"]
FIX_Q = ["high_risk_kind", "cause_unclear", "partial_fix"]


def item_table() -> pd.DataFrame:
    imap = pd.read_parquet(llm.LLM_DATA / "input_map.parquet")
    ans = pd.read_parquet(llm.LLM_DATA / "answers.parquet")
    inputs = pd.read_parquet(llm.LLM_DATA / "inputs.parquet")
    assert imap.duplicated(KEY + ["kind", "commit_id"]).sum() == 0, "an item is listed twice"
    assert set(imap.input_id) <= set(ans.input_id), "an input has no answer: run run_qwen.py"
    assert ans.json_ok.all() and (ans.finish_reason == "stop").all()

    kf = keyword_facts(inputs).drop(columns="kind")
    it = imap.merge(ans, on=["input_id", "kind"], how="left", validate="m:1")
    it = it.merge(kf, on="input_id", how="left", validate="m:1")

    fix, com = it.kind == "fix", it.kind == "commit"
    for q in FIX_Q:
        it[f"llm_{q}_n"] = (it[q] == "yes").where(fix)
        it[f"llm_{q}_p"] = it[f"{q}_p_yes"].where(fix)
        it[f"kw_{q}_n"] = it[f"kw_{q}"].astype(float).where(fix)
    unl = ~it.linked
    it["llm_unlinked_fix_n"] = ((it.type == "fix") & unl).where(com)
    it["llm_unlinked_fix_p"] = (it.type_p_fix * unl).where(com)
    it["kw_unlinked_fix_n"] = (it.kw_fixlike.astype(float) * unl).where(com)
    it["llm_workaround_n"] = (it.workaround == "yes").where(com)
    it["llm_workaround_p"] = it.workaround_p_yes.where(com)
    it["kw_workaround_n"] = it.kw_workaround.astype(float).where(com)
    it["revert_n"] = it.revert.astype(float).where(com)
    it["n_fix_items"] = fix.astype(int)
    it["n_commit_items"] = com.astype(int)
    return it


FIX_COLS = [f"{v}_{q}_{s}" for q in FIX_Q for v, s in (("llm", "n"), ("llm", "p"), ("kw", "n"))]
COMMIT_COLS = ["llm_unlinked_fix_n", "llm_unlinked_fix_p", "kw_unlinked_fix_n",
               "llm_workaround_n", "llm_workaround_p", "kw_workaround_n", "revert_n"]


def file_facts(it: pd.DataFrame) -> pd.DataFrame:
    for c in FIX_COLS + COMMIT_COLS:
        it[c] = it[c].astype(float)
    g = it.groupby(KEY, sort=True)
    out = g[["n_fix_items", "n_commit_items"]].sum()
    # min_count=1: a file with no item of that kind gets NaN, not 0
    out = out.join(g[FIX_COLS + COMMIT_COLS].sum(min_count=1))
    return out.reset_index()


def main():
    it = item_table()
    ff = file_facts(it)
    ff.to_parquet(llm.LLM_DATA / "llm_facts.parquet", index=False)

    print(f"{len(ff):,} file-dates with at least one item ({len(it):,} items)")
    for p, x in ff.groupby("project"):
        fx, cm = x[x.n_fix_items > 0], x[x.n_commit_items > 0]
        print(f"\n{p}: {len(fx):,} file-dates with fix items, {len(cm):,} with recent commits")
        for c in FIX_COLS:
            print(f"  {c:22s} mean {fx[c].mean():.3f}  share>0 {(fx[c] > 0).mean():.1%}")
        for c in COMMIT_COLS:
            print(f"  {c:22s} mean {cm[c].mean():.3f}  share>0 {(cm[c] > 0).mean():.1%}")


if __name__ == "__main__":
    main()
