"""Do the LLM facts carry signal beyond the number of history items? (a) AUC of each fact among files with the same item count;
(b) logistic regression with the six facts + item count, with and without the LLM facts, plus a shuffled-facts placebo;
(c) the team LightGBM settings with and without item count and LLM facts. Run after core.py is set up (see REPORT.md)."""
from core import *
from sklearn.metrics import roc_auc_score
from sklearn.linear_model import LogisticRegression; from sklearn.preprocessing import StandardScaler; from sklearn.pipeline import make_pipeline
F={"fix":("n_fix_items",["llm_high_risk_kind","llm_cause_unclear","llm_partial_fix"]),"commit":("n_commit_items",["llm_unlinked_fix","llm_workaround"])}
def auc(y,s): return roc_auc_score(y,s) if 0<y.sum()<len(y) else np.nan
def strat_auc(y,s,n):
    num=den=0
    for _,i in pd.Series(n).groupby(n).groups.items():
        yy=y[i]; p=yy.sum(); q=len(yy)-p
        if p and q: num+=auc(yy,s[i])*p*q; den+=p*q
    return num/den if den else np.nan
rows=[]; inc=[]
for p in ft.PROJECTS:
    df=ft.load(p)
    for k,(nc,facts) in F.items():
        for g in ["oldest","middle","newest"]:
            e=df[(df.group_name==g)&(df[nc]>0)].reset_index(drop=True); y=e.label.to_numpy(); n=e[nc].to_numpy()
            r={"project":p,"kind":k,"dates":g,"files":len(e),"buggy":int(y.sum()),"share_n1":round((n==1).mean(),2),"AUC count":auc(y,n)}
            for f in facts:
                s=e[f+"_p"].to_numpy(); r[f"{f[4:]} corr w/ count"]=round(pd.Series(s).corr(pd.Series(n),method="spearman"),2)
                r[f"{f[4:]} AUC"]=auc(y,s); r[f"{f[4:]} AUC same count"]=strat_auc(y,s,n)
            o=e[n==1]; r["n=1 files/buggy"]=f"{len(o)}/{int(o.label.sum())}"
            rows.append(r)
        # incremental value, logistic regression, files with that history
        for name,tr,te in (("dev: oldest->middle",df.group_name=="oldest",df.group_name=="middle"),("test: oldest+middle->newest",df.group_name!="newest",df.group_name=="newest")):
            T=df[tr&(df[nc]>0)]; E=df[te&(df[nc]>0)]
            X0=lambda d: np.c_[np.log1p(d[ft.FACTS]),np.log1p(d[nc])]; X1=lambda d: np.c_[X0(d),np.log1p(d[[f+"_p" for f in facts]])]
            a={}
            for lab,X in (("control",X0),("+LLM",X1)):
                m=make_pipeline(StandardScaler(),LogisticRegression(max_iter=2000)).fit(X(T),T.label); a[lab]=auc(E.label.to_numpy(),m.predict_proba(X(E))[:,1])
            # placebo: shuffle LLM facts within date, 20 times
            rng=np.random.default_rng(0); pl=[]
            for _ in range(20):
                E2=E.copy(); T2=T.copy()
                for D in (E2,T2):
                    for _,idx in D.groupby("date").groups.items(): D.loc[idx,[f+"_p" for f in facts]]=D.loc[idx,[f+"_p" for f in facts]].to_numpy()[rng.permutation(len(idx))]
                m=make_pipeline(StandardScaler(),LogisticRegression(max_iter=2000)).fit(X1(T2),T2.label); pl.append(auc(E2.label.to_numpy(),m.predict_proba(X1(E2))[:,1]))
            inc.append({"project":p,"kind":k,"split":name,"eval files":len(E),"buggy":int(E.label.sum()),"control AUC":a["control"],"+LLM AUC":a["+LLM"],"placebo mean":np.mean(pl),"placebo max":np.max(pl)})
pd.set_option("display.width",250)
R=pd.DataFrame(rows)
for k in F: print(R[R.kind==k].dropna(axis=1,how="all").round(3).to_string(index=False)); print()
print(pd.DataFrame(inc).round(3).to_string(index=False))

# ---- (c) LightGBM with the team settings
import lightgbm as lgb
from sklearn.metrics import roc_auc_score
from base_model import PARAMS
F2={"fix":("n_fix_items",["llm_high_risk_kind_p","llm_cause_unclear_p","llm_partial_fix_p"]),"commit":("n_commit_items",["llm_unlinked_fix_p","llm_workaround_p","revert_n"])}
rows2=[]
for p in ft.PROJECTS:
    df=ft.load(p)
    for k,(nc,L) in F2.items():
        for name,tr,te in (("dev: oldest->middle",df.group_name=="oldest",df.group_name=="middle"),("test: oldest+middle->newest",df.group_name!="newest",df.group_name=="newest")):
            T=df[tr&(df[nc]>0)]; E=df[te&(df[nc]>0)]; r={"project":p,"kind":k,"split":name,"buggy":int(E.label.sum())}
            for lab,cols in (("6 facts (team control)",ft.FACTS),("6 facts + item count",ft.FACTS+[nc]),("6 facts + LLM (team model)",ft.FACTS+L),("6 facts + count + LLM",ft.FACTS+[nc]+L)):
                m=lgb.LGBMClassifier(**PARAMS).fit(T[cols],T.label); r[lab]=roc_auc_score(E.label,m.predict_proba(E[cols])[:,1])
            rows2.append(r)
pd.set_option("display.width",250); print(pd.DataFrame(rows2).round(3).to_string(index=False))
