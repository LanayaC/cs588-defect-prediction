"""Token sizes of the LLM items, per item and per file-date, and what the 10 / 5 caps cost.

Usage: .venv/Scripts/python.exe analysis_2026-12-23/tokens.py
"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "04_eval"), str(ROOT / "03_models"), str(ROOT / "02_llm"), str(ROOT)]
import pandas as pd
import llm
inp = pd.read_parquet(llm.LLM_DATA / "inputs.parquet")
imap = pd.read_parquet(llm.LLM_DATA / "input_map.parquet")
print(inp.columns.tolist()); print(imap.columns.tolist())
q = lambda x: pd.Series({"n": len(x), "mean": x.mean(), "median": x.median(), "p90": x.quantile(.9), "p99": x.quantile(.99), "max": x.max(), "sum": x.sum()})
print("\nper unique item (tokens after the 6,000 cap):")
print(inp.groupby("kind").n_tokens.apply(q).unstack().round(0).to_string())
print("\nper unique item, before the cap:"); print(inp.groupby("kind").n_tokens_full.apply(q).unstack().round(0).to_string())
print("\ncut at 6,000:", inp.groupby("kind").truncated.agg(["sum", "mean"]).to_string())
m = imap.merge(inp[["input_id", "kind", "n_tokens"]], on=["input_id", "kind"])
KEY = ["project", "date", "path"]
fd = m.pivot_table(index=KEY, columns="kind", values="n_tokens", aggfunc=["sum", "count"]).fillna(0)
fd.columns = [f"{a}_{b}" for a, b in fd.columns]
fd["total"] = fd.sum_commit + fd.sum_fix
print("\nper file-date with at least one item (tokens summed over its items, all items listed):")
for c in ["sum_commit", "sum_fix", "total"]:
    print(c, q(fd[c]).round(0).to_dict())
for k, cap in [("commit", 10), ("fix", 5)]:
    x = fd[fd[f"count_{k}"] == cap][f"sum_{k}"]
    print(f"file-dates at the {k} cap ({cap} items): n={len(x)}, mean {x.mean():.0f}, median {x.median():.0f}, max {x.max():.0f} tokens")
both = fd[(fd.count_commit == 10) & (fd.count_fix == 5)].total
print(f"both caps: n={len(both)}, mean {both.mean():.0f}, median {both.median():.0f}, p90 {both.quantile(.9):.0f}, max {both.max():.0f}")
print("\nlisted item slots:", len(m), " unique inputs:", m.input_id.nunique(), " unique tokens:", int(inp.n_tokens.sum()))
