from core import *
from sklearn.metrics import roc_auc_score
import lightgbm as lgb
S=get(); al=pd.read_pickle(WORK/"all_test.pkl")
print("== who fills the budget (base order), top files by lines")
for (p,d),g in al.groupby(["project","date"]):
    r=g[g.read_none].sort_values("base_reading_rank"); B=.2*g["loc"].sum()
    top=r.sort_values("loc",ascending=False).head(5)
    print(p,d.date(),f"read {len(r)} files; median loc {r['loc'].median():.0f}; 5 largest take {top['loc'].sum()/B:.0%} of budget:", [(a.split('/')[-1],int(l),int(y)) for a,l,y in zip(top.path,top['loc'],top.label)])
    nx=g[g.base_reading_rank==len(r)+1].iloc[0]; print("    blocking file:",nx.path.split('/')[-1],nx["loc"],"label",nx.label)
print("\n== clean files read in all 3 manifoldcf dates"); m=al[(al.project=="manifoldcf")&al.read_none&(al.label==0)]
c=m.groupby("group").agg(n=("date","size"),path=("path","last"),loc=("loc","last"),base=("base","mean"),ch=("changes_12m","mean"),pf=("past_fixes","mean")).sort_values(["n","loc"],ascending=False); print(c[c.n==3].head(15).to_string())
print("\n== rank of Eq1 vs plain"); 
for (p,d),g in al.groupby(["project","date"]):
    e=g.base/(1+g["loc"].rank(method="max",pct=True)); print(p,d.date(),"spearman eq1 vs plain",round(e.corr(g.base,method="spearman"),4), "jaccard of files read: ", end="")
    L=g["loc"].to_numpy(); lim=.2*L.sum()
    def rs(k): o=np.argsort(-k.to_numpy(),kind="stable"); return set(o[:np.searchsorted(np.cumsum(L[o])>lim,True)])
    a,b=rs(e),rs(g.base); print(round(len(a&b)/len(a|b),2), "base score median",round(g.base.median(),4),"p99",round(g.base.quantile(.99),3))
print("\n== dev vs test AUC/recall for base-like models on both groups and both metrics, trained properly (dev: oldest; test: oldest+middle)")
from sklearn.linear_model import LogisticRegression; from sklearn.preprocessing import StandardScaler; from sklearn.pipeline import make_pipeline
from base_model import PARAMS
F=ft.FACTS; rows=[]
def ev(df,s):
    out=dict(auc=[],eq1=0,perloc=0,P=0)
    for _,g in df.assign(s=s).groupby("date"):
        g=g.reset_index(drop=True); L=g["loc"].to_numpy(float); lim=.2*L.sum(); y=g.label.to_numpy(); pct=g["loc"].rank(method="max",pct=True)
        out["auc"].append(roc_auc_score(y,g.s)); out["P"]+=y.sum()
        for k,key in (("eq1",g.s/(1+pct)),("perloc",g.s/np.maximum(L,1))):
            o=np.argsort(-key.to_numpy(),kind="stable"); out[k]+=y[o[:np.searchsorted(np.cumsum(L[o])>lim,True)]].sum()
    return dict(auc=round(np.mean(out["auc"]),3),eq1=int(out["eq1"]),perloc=int(out["perloc"]),P=int(out["P"]))
for p in S:
    df=S[p]["df"]
    for name,tr,te in (("dev",df.group_name=="oldest",df.group_name=="middle"),("test",df.group_name!="newest",df.group_name=="newest")):
        T,E=df[tr],df[te].reset_index(drop=True)
        mods={"team LightGBM":lgb.LGBMClassifier(**PARAMS).fit(T[F],T.label).predict_proba(E[F])[:,1],
              "tiny LightGBM":lgb.LGBMClassifier(**{**PARAMS,"num_leaves":4,"min_child_samples":100,"n_estimators":100}).fit(T[F],T.label).predict_proba(E[F])[:,1],
              "logistic":make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000)).fit(np.log1p(T[F]),T.label).predict_proba(np.log1p(E[F]))[:,1],
              "changes_12m":(E.changes_12m+1e-6*E["loc"]).to_numpy(),"past_fixes":(E.past_fixes+1e-6*E["loc"]).to_numpy()}
        for k,s in mods.items(): rows.append(dict(project=p,split=name,model=k,**ev(E,s)))
        tr_auc=roc_auc_score(T.label,lgb.LGBMClassifier(**PARAMS).fit(T[F],T.label).predict_proba(T[F])[:,1]); rows.append(dict(project=p,split=name+" TRAIN auc",model="team LightGBM",auc=round(tr_auc,3)))
print(pd.DataFrame(rows).to_string())
