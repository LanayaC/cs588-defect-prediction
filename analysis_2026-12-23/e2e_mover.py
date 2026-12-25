"""FTPClientConfig.java, commons-net, 2015-01-01: 18 inputs, items with answers, base vs llm.

Usage: .venv/Scripts/python.exe analysis_2026-12-23/e2e_mover.py
"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "04_eval"), str(ROOT / "03_models"), str(ROOT / "02_llm"), str(ROOT)]
import pandas as pd
import evaluate_final as ef, harness, llm
from arm_controls import methods
from history_facts import COUNTS, LLM_COLS
from dev_data import FACTS
P, D, F = "commons-net", pd.Timestamp("2015-01-01"), "src/main/java/org/apache/commons/net/ftp/FTPClientConfig.java"
df, trd, ted = ef.frame(P, "label_clean", ["history"])
dev = df[df.date.isin(trd)].reset_index(drop=True)
row = dev[(dev.date == D) & (dev.path == F)].iloc[0]
print({c: row[c] for c in FACTS + ["label"]})
for c in COUNTS + LLM_COLS:
    print(f"  {c:34s} {row[c]:.4f}")
ms = [m for m in methods("history", "small", "eq1") if m.name in ("base", "llm")]
met, found, fixes, sc = harness.evaluate(dev, ms, [D], keep_scores=True)
print(met[["method", "recall_20"]].to_string(index=False))
day = dev[dev.date == D]; print("files", len(day), "lines", int(day["loc"].sum()), "positives", int(day.label.sum()))
for m in ("base", "llm"):
    x = sc[sc.method == m].sort_values("key", ascending=False, kind="mergesort").reset_index(drop=True)
    x["cum"] = x["loc"].cumsum() / x["loc"].sum()
    i = x.index[x.path == F][0]; r = x.loc[i]
    inside = x[x.cum <= 0.2]
    print(f"{m}: score {r.score:.4f} key {r.key:.4f} rank {i + 1} ties {(x.key == r.key).sum()} cum {r.cum:.3f}; inside 20%: {len(inside)} files, {int(inside.label.sum())} positives")
imap = pd.read_parquet(llm.LLM_DATA / "input_map.parquet"); ans = pd.read_parquet(llm.LLM_DATA / "answers.parquet"); inp = pd.read_parquet(llm.LLM_DATA / "inputs.parquet")
it = imap[(imap.project == P) & (imap.date == D) & (imap.path == F)].merge(ans, on=["input_id", "kind"]).merge(inp[["input_id", "text", "n_tokens"]], on="input_id")
counts = imap.groupby("input_id").path.nunique()
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 200)
for _, r in it.iterrows():
    first = " | ".join(r.text.split("\n")[:3])[:220]
    if r.kind == "commit":
        print(f"\nCOMMIT {r.input_id} files {counts[r.input_id]}: {first}")
        print("   type", r.type, {t: round(r[f'type_p_{t}'], 4) for t in ['fix', 'behavior_change', 'cleanup', 'unclear']}, "quote", repr(r.type_evidence)[:120])
    else:
        print(f"\nFIX {r.input_id} tokens {r.n_tokens} files {counts[r.input_id]}: {first}")
        for q in ["high_risk_kind", "cause_unclear", "partial_fix"]:
            print(f"   {q:15s} {r[q]} P(yes)={r[q + '_p_yes']:.4g} quote={str(r[q + '_evidence'])[:140]!r}")
