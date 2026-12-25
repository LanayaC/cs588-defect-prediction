"""Later-fixed files that the re-scoring model moves into (or out of) the 20% budget (dev dates, rolling).

Usage: .venv/Scripts/python.exe analysis_2026-12-23/movers.py [in|out]   (default: in)
"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "04_eval"), str(ROOT / "03_models"), str(ROOT / "02_llm"), str(ROOT)]
OUT = len(sys.argv) > 1 and sys.argv[1] == "out"
import pandas as pd
import evaluate_final as ef, harness, study
from arm_controls import methods
from dev_data import METHOD_PROJECTS
out = []
for p in METHOD_PROJECTS:
    df, trd, ted = ef.frame(p, "label_clean", ["history"])
    dev = df[df.date.isin(trd)].reset_index(drop=True)
    ms = [m for m in methods("history", "small", "eq1") if m.name in ("base", "llm")]
    met, found, fixes, sc = harness.evaluate(dev, ms, study.middle_dates(dev), keep_scores=True)
    rec = met.pivot_table(index="date", columns="method", values="recall_20")
    for d, g in sc.groupby("date"):
        r = {}
        for m in ("base", "llm"):
            x = g[g.method == m].sort_values("key", ascending=False, kind="mergesort").reset_index(drop=True)
            x["cum"] = x["loc"].cumsum() / x["loc"].sum()
            x["rank"] = x.index + 1
            r[m] = x.set_index("path")[["cum", "rank", "score", "key", "label"]]
        j = r["base"].add_suffix("_b").join(r["llm"].add_suffix("_l"))
        inside_b, inside_l = j.cum_b <= 0.2, j.cum_l <= 0.2
        mv = j[(j.label_b == 1) & (inside_b & ~inside_l if OUT else ~inside_b & inside_l)]
        for path, row in mv.iterrows():
            out.append(dict(project=p, date=str(d)[:10], path=path, rank_b=row.rank_b, rank_l=row.rank_l, cum_b=row.cum_b, cum_l=row.cum_l,
                            n_files=len(g) // 2, rec_b=rec.loc[d, "base"], rec_l=rec.loc[d, "llm"]))
o = pd.DataFrame(out)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 80)
print(len(o), "later-fixed files moved", "out of" if OUT else "into", "the 20% budget"); print(o.round(3).to_string(index=False))
