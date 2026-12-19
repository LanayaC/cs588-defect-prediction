import sys, pickle, os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]   # repository root
WORK=ROOT/"outputs"/"analysis_2026-12-16"; WORK.mkdir(parents=True,exist_ok=True)
os.chdir(ROOT); sys.path[:0]=[str(ROOT/"04_eval"),str(ROOT/"03_models")]
import numpy as np, pandas as pd, final_test as ft, seeds
pd.set_option("display.width",230); pd.set_option("display.max_columns",60); pd.set_option("display.max_rows",500); pd.set_option("display.max_colwidth",70)
def read_set(day,o,frac=.2):
    n=np.searchsorted(np.cumsum(day.loc[o])>frac*day.loc.sum(),True); return o[:n]
def get():
    f=WORK/"state.pkl"
    if f.exists(): return pickle.load(open(f,"rb"))
    S={}
    for p in ft.PROJECTS:
        df=ft.load(p); tr=df[df.group_name!="newest"]
        models={(k,v):ft.train_rescore(tr,k,v) for k in ft.KINDS for v in("p","ctrl")}; bm=ft.train_base(tr)
        days=[]
        for d in sorted(df[df.group_name=="newest"].date.unique()):
            x=df[df.date==d].reset_index(drop=True); x["base"]=bm.predict_proba(x[ft.FACTS])[:,1]
            x=ft.rescore(x,models); day=ft.Day(x); x=ft.selector_inputs(x,day); days.append((d,x,day))
        S[p]={"df":df,"days":days,"sc":{}}
        for rule in ft.RULES:
            rng=np.random.default_rng(seeds.BOOTSTRAP)
            for d,x,day in days: S[p]["sc"][(rule,d)]=ft.method_scores(x,day,rule,p,models,rng)
    pickle.dump(S,open(f,"wb")); return S
