"""Statistics of the language-model answers: runs, per item, and per file by date group, with each fact's ranking quality.
Run with the repository virtual environment: .venv/bin/python analysis_2026-12-15/scripts/03_language_model_answer_statistics.py"""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]          # repository root
OUTC = ROOT / "analysis_2026-12-15" / "outcomes"
os.chdir(ROOT); sys.path[:0] = [str(ROOT / "04_eval"), str(ROOT / "03_models")]
import json, glob
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
import final_test as ft
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 50)
a = pd.read_parquet("data/llm/answers.parquet"); inp = pd.read_parquet("data/llm/inputs.parquet")
m = pd.read_parquet("data/llm/input_map.parquet")
print("== runs")
for f in sorted(glob.glob("data/llm/runs/*.json")):
    j = json.load(open(f)); print(j["run_id"], "generated", j["generated"], "answers kept from it:", int((a.run_id == j["run_id"]).sum()))
print("finish_reason", a.finish_reason.value_counts().to_dict(), "json_ok", a.json_ok.mean())
a = a.merge(inp[["input_id", "n_tokens", "n_tokens_full", "truncated", "n_comments"]], on="input_id")
lk = m.groupby("input_id").linked.max()
a["linked"] = a.input_id.map(lk)
ip = m[["input_id", "project"]].drop_duplicates()
x = ip.merge(a, on="input_id")
print("\n== items (one LLM call each), per project and history type")
QS = {"fix": ["high_risk_kind", "cause_unclear", "partial_fix"], "commit": ["workaround"]}
rows = []
for (p, k), g in x.groupby(["project", "kind"]):
    r = {"project": p, "kind": k, "items": len(g), "files_mapped": int(m[(m.project == p) & (m.kind == k)].file_id.nunique()),
         "median_tokens": int(g.n_tokens.median()), "truncated_%": 100 * g.truncated.mean()}
    if k == "fix": r["median_comments"] = g.n_comments.median()
    for q in QS[k]:
        pp = g[f"{q}_p_yes"]
        r[f"{q}: yes%"] = 100 * (g[q] == "yes").mean(); r[f"{q}: mean p"] = pp.mean()
        r[f"{q}: unsure% (0.2-0.8)"] = 100 * pp.between(0.2, 0.8).mean()
        r[f"{q}: evidence found in text%"] = 100 * g.loc[g[q] == "yes", f"{q}_evidence_in_text"].mean()
    if k == "commit":
        for t in ["fix", "behavior_change", "cleanup", "unclear"]:
            r[f"type={t}%"] = 100 * (g.type == t).mean()
        u = g[~g.linked.astype(bool)]
        r["unlinked commits"] = len(u); r["unlinked: type=fix%"] = 100 * (u.type == "fix").mean()
        r["unlinked: mean p_fix"] = u.type_p_fix.mean()
        r["type evidence found in text%"] = 100 * g.type_evidence_in_text.mean()
    rows.append(r)
print(pd.DataFrame(rows).round(2).T.to_string())
print("\n== files (LLM facts summed per file), per project and date group; AUC = that fact alone vs label, on files with that history")
F = {"fix": ["llm_high_risk_kind", "llm_cause_unclear", "llm_partial_fix"], "commit": ["llm_unlinked_fix", "llm_workaround"]}
rows = []
for p in ft.PROJECTS:
    df = ft.load(p)
    for gname in ["oldest", "middle", "newest"]:
        d = df[df.group_name == gname]
        for k, nc in (("fix", "n_fix_items"), ("commit", "n_commit_items")):
            e = d[d[nc] > 0]
            r = {"project": p, "group": gname, "kind": k, "dates": d.date.nunique(), "files": len(d),
                 "files_with_history_%": 100 * len(e) / len(d), "items_per_file (median)": e[nc].median(),
                 "pos_rate_all": d.label.mean(), "pos_rate_with_history": e.label.mean(), "positives_with_history": int(e.label.sum())}
            ok = 0 < e.label.sum() < len(e)
            r["AUC items count"] = roc_auc_score(e.label, e[nc]) if ok else np.nan
            for f in F[k]:
                r[f"{f}_p: mean"] = e[f"{f}_p"].mean(); r[f"{f}_n: share files >0 %"] = 100 * (e[f"{f}_n"] > 0).mean()
                r[f"{f}_p: AUC"] = roc_auc_score(e.label, e[f"{f}_p"]) if ok else np.nan
                r[f"{f}_n: AUC"] = roc_auc_score(e.label, e[f"{f}_n"]) if ok else np.nan
            rows.append(r)
out = pd.DataFrame(rows)
for k in ("fix", "commit"):
    print(f"\n-- {k} history"); t = out[out.kind == k].dropna(axis=1, how="all").drop(columns="kind")
    print(t.round(3).T.to_string())
out.to_csv(OUTC / "language_model_facts_per_file_group.csv", index=False)
