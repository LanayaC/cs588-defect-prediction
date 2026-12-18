from core import *
from sklearn.metrics import roc_auc_score
S=get(); al=pd.read_pickle(WORK/"all_test.pkl")
im=pd.read_parquet("data/llm/input_map.parquet"); inp=pd.read_parquet("data/llm/inputs.parquet").set_index("input_id"); ans=pd.read_parquet("data/llm/answers.parquet").set_index("input_id")
print("== claim '9 of 12': item count AUC vs each LLM fact")
F={"fix":["llm_high_risk_kind","llm_cause_unclear","llm_partial_fix"],"commit":["llm_unlinked_fix","llm_workaround"]}
w={"p":0,"n":0,"both":0}; tot=0
for p in S:
    df=S[p]["df"]
    for g in ["oldest","middle","newest"]:
        for k,nc in (("fix","n_fix_items"),("commit","n_commit_items")):
            e=df[(df.group_name==g)&(df[nc]>0)]; c=roc_auc_score(e.label,e[nc]); tot+=1
            a={f"{f}_{v}":roc_auc_score(e.label,e[f"{f}_{v}"]) for f in F[k] for v in "pn"}
            bp=max(v for q,v in a.items() if q.endswith("_p")); bn=max(v for q,v in a.items() if q.endswith("_n"))
            r=roc_auc_score(e.label,e.revert_n) if k=="commit" else np.nan
            w["p"]+=c>=bp; w["n"]+=c>=bn; w["both"]+=c>=max(bp,bn); print(p,g,k,"count",round(c,3),"best prob",round(bp,3),"best yes-count",round(bn,3),"revert",round(r,3))
print(w,"of",tot)
print("\n== effective rank of selector inputs (middle dates)")
from selector import INPUTS
for p in S:
    t=pd.read_parquet(f"outputs/03_models/selector_targets_quantile_{p}.parquet"); C=np.corrcoef(t[INPUTS].to_numpy(float).T); ev=np.linalg.eigvalsh(C)[::-1]; q=ev/ev.sum(); print(p,"entropy rank",round(np.exp(-(q*np.log(q)).sum()),2),"participation",round(1/(q**2).sum(),2),"n for 95%",int(np.searchsorted(np.cumsum(q),.95)+1))
    for k in ["fix","commit"]:
        x=t[t[f"target_{k}"].notna()]; nz=x[x[f"target_{k}"]!=0]; print("  ",k,"eligible",len(x),"nonzero",len(nz),"positive",(nz[f"target_{k}"]>0).sum())
        if p=="manifoldcf": print(nz.assign(f=nz.path.str.split("/").str[-1])[["date","f","loc","label","base",f"rescore_{k}",f"new_{k}",f"target_{k}"]].round(3).to_string(index=False))
print("\n== overfit example: tiny files"); 
df=S["manifoldcf"]["df"]; tr=df[df.group_name!="newest"]; b6=tr[(tr["loc"]<=8)&(tr.changes_12m==0)&(tr.past_fixes==0)]
print("train rows by loc (no history): "); print(b6.groupby("loc").label.agg(["size","sum"]).to_string()); print(b6[b6.label==1][["date","path","loc","methods"]].to_string())
te=al[(al.project=="manifoldcf")]; z=te[(te["loc"]<=8)&(te.changes_12m==0)&(te.past_fixes==0)]; print(z.groupby(["date","loc"]).agg(n=("base","size"),base=("base","mean"),read=("read_none","sum"),rank=("base_reading_rank","min"),pos=("label","sum")).round(4).to_string())
print("\n== changes_12m per dev date vs model"); 
for p in S:
    sc=pd.read_parquet(f"outputs/03_models/base_scores_{p}.parquet"); d0=S[p]["df"]; mid=d0[d0.group_name=="middle"].merge(sc[["date","path","score"]],on=["date","path"])
    for d,g in mid.groupby("date"):
        g=g.reset_index(drop=True); L=g["loc"].to_numpy(float); y=g.label.to_numpy(); lim=.2*L.sum(); pct=g["loc"].rank(method="max",pct=True)
        def f(k): o=np.argsort(-np.asarray(k,float),kind="stable"); return int(y[o[:np.searchsorted(np.cumsum(L[o])>lim,True)]].sum())
        print(p,d.date(),"pos",y.sum(),"model eq1",f(g.score/(1+pct)),"model/LOC",f(g.score/np.maximum(L,1)),"changes eq1 (ties large first)",f((g.changes_12m+1e-6*L)/(1+pct)),"changes (ties small first)",f(g.changes_12m-1e-6*L),"smallest",f(-L),"ceiling",f(y-1e-9*L))
print("\n== ModifiedHttpSolrClient 2018-07-01 history")
for nm,d in (("ModifiedHttpSolrClient.java","2018-07-01"),("Configuration.java","2017-07-01"),("ThrottledFetcher.java","2017-07-01")):
    g=im[(im.project=="manifoldcf")&(im.date==d)&im.path.str.endswith("/"+nm)]
    for pth,h in g.groupby("path"):
        print("--",nm,d,pth); 
        for _,r in h.iterrows():
            q=ans.loc[r.input_id]; t=inp.text[r.input_id].replace("\n"," | ")[:260]
            print("  ",r.kind,"linked",r.linked,"|",t,"|| ->",(q.type,q.workaround,round(q.type_p_fix,3)) if r.kind=="commit" else (q.high_risk_kind,q.cause_unclear,q.partial_fix))
x=S["manifoldcf"]["df"]; print(x[(x.date=="2018-07-01")&x.path.str.endswith("/ModifiedHttpSolrClient.java")].T.to_string())
