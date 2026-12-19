"""Final test: how the same base-model scores do under different size handling (score alone, Equation 1,
score per line, perfect ranking), and the size of buggy against clean files.
Run with the repository virtual environment: .venv/bin/python analysis_2026-12-15/scripts/06_ordering_and_file_size.py"""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]          # repository root
os.chdir(ROOT); sys.path[:0] = [str(ROOT / "04_eval"), str(ROOT / "03_models")]
import numpy as np
import final_test as ft
from selector import Day


def found(g, key):
    o = np.argsort(-key, kind="stable"); loc = g["loc"].to_numpy()[o]
    n = np.searchsorted(np.cumsum(loc) > 0.2 * loc.sum(), True)
    return g.label.to_numpy()[o][:n].sum()


for p in ft.PROJECTS:
    df = ft.load(p); bm = ft.train_base(df[df.group_name != "newest"])
    te = df[df.group_name == "newest"].copy(); te["base"] = bm.predict_proba(te[ft.FACTS])[:, 1]
    pos, neg = te[te.label == 1]["loc"], te[te.label == 0]["loc"]
    print(f"{p}: median lines buggy {int(pos.median())}, clean {int(neg.median())}; "
          f"share of all lines in buggy files {100 * pos.sum() / te['loc'].sum():.1f}%")
    r = {"score alone": 0, "Equation 1 (team)": 0, "score per line": 0, "perfect ranking": 0}; P = 0
    for _, g in te.groupby("date"):
        g = g.reset_index(drop=True); d = Day(g); P += g.label.sum()
        r["score alone"] += found(g, g.base.to_numpy())
        r["Equation 1 (team)"] += d.recall(g.base.to_numpy()) * d.pos
        r["score per line"] += found(g, (g.base / g["loc"].clip(lower=1)).to_numpy())
        r["perfect ranking"] += found(g, g.label.to_numpy() - 1e-9 * g["loc"].to_numpy())
    print("   recall at 20% of lines, final test:", {k: round(v / P, 3) for k, v in r.items()})
