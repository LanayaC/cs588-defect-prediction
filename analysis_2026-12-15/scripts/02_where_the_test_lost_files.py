"""Final test: which buggy files methods A and C gained or lost against no re-scoring, and ranking quality of base, re-score and control per date.
Run with the repository virtual environment: .venv/bin/python analysis_2026-12-15/scripts/02_where_the_test_lost_files.py"""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]          # repository root
OUTC = ROOT / "analysis_2026-12-15" / "outcomes"
os.chdir(ROOT); sys.path[:0] = [str(ROOT / "04_eval"), str(ROOT / "03_models")]
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
import final_test as ft
import seeds
pd.set_option("display.width", 220)
def auc(y, s):
    m = ~np.isnan(s); return roc_auc_score(y[m], s[m]) if 0 < y[m].sum() < m.sum() else np.nan
rows, moves = [], []
for p in ft.PROJECTS:
    df = ft.load(p); tr = df[df.group_name != "newest"]
    models = {(k, v): ft.train_rescore(tr, k, v) for k in ft.KINDS for v in ("p", "ctrl")}
    bm = ft.train_base(tr)
    for d in sorted(df[df.group_name == "newest"].date.unique()):
        x = df[df.date == d].reset_index(drop=True)
        x["base"] = bm.predict_proba(x[ft.FACTS])[:, 1]
        x = ft.rescore(x, models); day = ft.Day(x); x = ft.selector_inputs(x, day)
        y, loc = day.y, day.loc
        o = day.order(x.base.to_numpy()); n_read = np.searchsorted(np.cumsum(loc[o]) > day.limit, True)
        r = {"project": p, "date": d.date(), "files": len(x), "pos": int(y.sum()), "files_read": int(n_read),
             "pos_found_none": int(y[o[:n_read]].sum())}
        for k in ft.KINDS:
            el = x[f"rescore_{k}"].notna().to_numpy()
            r[f"{k}_eligible"] = int(el.sum()); r[f"pos_{k}_eligible"] = int(y[el].sum())
            for nm, s in (("base", x.base), ("llm", x[f"rescore_{k}"]), ("ctrl", x[f"rescore_{k}_ctrl"])):
                r[f"auc_{k}_{nm}"] = auc(y[el], s.to_numpy()[el])
        rows.append(r)
        sc = ft.method_scores(x, day, "quantile", p, models, np.random.default_rng(seeds.BOOTSTRAP))
        read = {}
        for m in ("none", "A", "C"):
            oo = day.order(sc[m]); nn = np.searchsorted(np.cumsum(loc[oo]) > day.limit, True); read[m] = set(oo[:nn])
        base = x.base.to_numpy()
        for m in ("A", "C"):
            for i in np.flatnonzero(y == 1):
                a, b = i in read["none"], i in read[m]
                if a != b:
                    moves.append({"project": p, "date": d.date(), "method": m, "file": x.path[i].split("/")[-1],
                                  "loc": int(loc[i]), "change": "lost" if a else "gained",
                                  "own_score": f"{base[i]:.3f}->{sc[m][i]:.3f}" if sc[m][i] != base[i] else "not swapped"})
            r[f"{m}_files_read"] = len(read[m]); r[f"{m}_neg_in"] = int(sum(y[j] == 0 for j in read[m] - read["none"]))
            r[f"{m}_loc_read_new"] = int(loc[list(read[m] - read["none"])].sum())
r = pd.DataFrame(rows)
print(r[["project","date","files","pos","files_read","pos_found_none","commit_eligible","pos_commit_eligible","fix_eligible","pos_fix_eligible","A_files_read","C_files_read"]].to_string(index=False))
print(r[["project","date"]+[c for c in r if c.startswith("auc")]].round(3).to_string(index=False))
print(pd.DataFrame(moves).to_string(index=False))
