"""Text-only, file-level signals (no code): for each file and date, over its history items,
  mention = share of items whose text names the file's class (or, in manifoldcf, its connector folder)
  focus   = mean of 1 / (number of files on that date that share the item's commit)
AUC among files with the same number of items, and gain over a logistic control (six facts + item count)."""
from core import *
from sklearn.metrics import roc_auc_score
from sklearn.linear_model import LogisticRegression; from sklearn.preprocessing import StandardScaler; from sklearn.pipeline import make_pipeline
im=pd.read_parquet("data/llm/input_map.parquet"); txt=pd.read_parquet("data/llm/inputs.parquet").set_index("input_id").text.str.lower()
im["cls"]=im.path.str.split("/").str[-1].str.replace(".java","",regex=False).str.lower()
im["conn"]=np.where(im.path.str.startswith("connectors/"),im.path.str.split("/").str[1].str.lower(),"")
t=txt.reindex(im.input_id).to_numpy()
im["mention"]=[(c in s) or (k!="" and k in s) for c,k,s in zip(im.cls,im.conn,t)]
im["n_files"]=im.groupby(["project","date","kind","commit_id"]).group.transform("nunique")
im["focus"]=1/im.n_files
feat=im.groupby(["project","date","group_name","path","file_id","kind"]).agg(mention=("mention","mean"),focus=("focus","mean")).unstack("kind")
feat.columns=[f"{a}_{b}" for a,b in feat.columns]; feat=feat.reset_index()
def auc(y,s): return roc_auc_score(y,s) if 0<y.sum()<len(y) else np.nan
def strat(y,s,n):
    num=den=0
    for _,i in pd.Series(n).groupby(n).groups.items():
        yy=y[i]; p=yy.sum(); q=len(yy)-p
        if p and q: num+=auc(yy,s[i])*p*q; den+=p*q
    return num/den if den else np.nan
rows=[]; inc=[]
for p in ft.PROJECTS:
    df=ft.load(p).merge(feat,on=ft.KEY,how="left")
    for k,nc in (("fix","n_fix_items"),("commit","n_commit_items")):
        S=[f"mention_{k}",f"focus_{k}"]
        for g in ["oldest","middle","newest"]:
            e=df[(df.group_name==g)&(df[nc]>0)].reset_index(drop=True); y=e.label.to_numpy(); n=e[nc].to_numpy()
            r={"project":p,"kind":k,"dates":g,"files":len(e),"buggy":int(y.sum())}
            for s in S: r[f"{s.split('_')[0]}: files >0"]=round((e[s]>0).mean(),2); r[f"{s.split('_')[0]} AUC same count"]=strat(y,e[s].fillna(0).to_numpy(),n)
            rows.append(r)
        for name,tr,te in (("dev",df.group_name=="oldest",df.group_name=="middle"),("test",df.group_name!="newest",df.group_name=="newest")):
            T=df[tr&(df[nc]>0)].fillna({s:0 for s in S}); E=df[te&(df[nc]>0)].fillna({s:0 for s in S})
            X0=lambda d: np.c_[np.log1p(d[ft.FACTS]),np.log1p(d[nc])]; X1=lambda d: np.c_[X0(d),d[S]]
            a={}
            for lab,X in (("control",X0),("+text",X1)):
                a[lab]=auc(E.label.to_numpy(),make_pipeline(StandardScaler(),LogisticRegression(max_iter=2000)).fit(X(T),T.label).predict_proba(X(E))[:,1])
            rng=np.random.default_rng(0); pl=[]
            for _ in range(20):
                T2,E2=T.copy(),E.copy()
                for D in (T2,E2):
                    for _,idx in D.groupby("date").groups.items(): D.loc[idx,S]=D.loc[idx,S].to_numpy()[rng.permutation(len(idx))]
                pl.append(auc(E2.label.to_numpy(),make_pipeline(StandardScaler(),LogisticRegression(max_iter=2000)).fit(X1(T2),T2.label).predict_proba(X1(E2))[:,1]))
            inc.append({"project":p,"kind":k,"split":name,"buggy":int(E.label.sum()),"control":a["control"],"+text":a["+text"],"shuffled mean":np.mean(pl),"shuffled max":np.max(pl)})
pd.set_option("display.width",250)
print(pd.DataFrame(rows).round(3).to_string(index=False)); print(); print(pd.DataFrame(inc).round(3).to_string(index=False))
