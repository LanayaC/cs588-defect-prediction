"""The 5 fix items of one file-date: per-item answers and the file's facts.

Usage: .venv/Scripts/python.exe analysis_2026-12-23/five_fixes.py
"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "04_eval"), str(ROOT / "03_models"), str(ROOT / "02_llm"), str(ROOT)]
import pandas as pd
import llm
imap = pd.read_parquet(llm.LLM_DATA / "input_map.parquet")
ans = pd.read_parquet(llm.LLM_DATA / "answers.parquet")
inp = pd.read_parquet(llm.LLM_DATA / "inputs.parquet")
hf = pd.read_parquet(llm.LLM_DATA / "history_facts.parquet")
P, D, F = "commons-net", pd.Timestamp("2015-07-01"), "src/main/java/org/apache/commons/net/ftp/FTPClient.java"
x = imap[(imap.project == P) & (imap.date == D) & (imap.path == F) & (imap.kind == "fix")]
x = x.merge(ans, on=["input_id", "kind"]).merge(inp[["input_id", "text", "n_tokens"]], on="input_id")
Q = ["high_risk_kind", "cause_unclear", "partial_fix"]
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 120)
for _, r in x.iterrows():
    first = r.text.split("\n")[0:3]
    print("\n==", r.input_id, r.commit_id[:10], r.n_tokens, "tokens")
    print(" ", " | ".join(first)[:300])
    for q in Q:
        print(f"   {q:15s} {r[q]!s:4s} P(yes)={r[q + '_p_yes']:.4g}  quote={str(r.get(q + '_quote'))[:110]!r}")
print("\nfacts:", hf[(hf.project == P) & (hf.date == D) & (hf.path == F)][[f"llm_{q}_{a}" for q in Q for a in ("any", "share")] + ["n_fix_items"]].round(3).to_dict("records"))
print([c for c in ans.columns][:30])
