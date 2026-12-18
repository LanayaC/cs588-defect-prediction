from core import *
S=get(); al=pd.read_pickle(WORK/"all_test.pkl")
print("== ModifiedHttpSolrClient all scores"); x=al[(al.project=="manifoldcf")&al.path.str.endswith("/ModifiedHttpSolrClient.java")]; print(x[["date","label","base","rescore_fix","rescore_fix_ctrl","rescore_commit","rescore_commit_ctrl","A_score","C_score","base_reading_rank"]].round(3).to_string())
print("\n== random reading distribution vs none"); rng=np.random.default_rng(1)
for p in S:
    T=np.zeros(3000); obs=0
    for d,x,day in S[p]["days"]:
        y=day.y; obs+=y[read_set(day,day.order(day.base))].sum()
        for r in range(3000): T[r]+=y[read_set(day,rng.permutation(len(y)))].sum()
    print(p,"none",obs,"random mean",T.mean().round(1),"95%",np.percentile(T,[2.5,97.5]),"share of random >= none",(T>=obs).mean().round(3))
print("\n== lines needed for a given recall (pooled per date mean, share of LOC)")
rows=[]
for p in S:
    for d,x,day in S[p]["days"]:
        r=dict(project=p,date=d.date())
        for m in ["none","A","C"]:
            o=day.order(S[p]["sc"][("quantile",d)][m]); cum=np.cumsum(day.loc[o])/day.loc.sum(); yy=day.y[o]; c=np.cumsum(yy)/yy.sum()
            for q in (.5,.8,1.0): r[f"{m}@{q:.0%}"]=round(cum[np.searchsorted(c,q-1e-9)],2)
        rows.append(r)
print(pd.DataFrame(rows).to_string())
print("\n== recall at other budgets, pooled"); 
for p in S:
    for m in ["none","A","B","C"]:
        print(p,m,{f:round(sum(day.y[read_set(day,day.order(S[p]['sc'][('quantile',d)][m]),f)].sum() for d,x,day in S[p]["days"])/sum(day.y.sum() for _,_,day in S[p]["days"]),3) for f in (.05,.1,.2,.3,.5)})
print("\n== single-swap effect on the test dates (quantile), by kind: files whose swap alone helps / hurts")
for p in S:
    for d,x,day in S[p]["days"]:
        r=[]
        for k in ft.KINDS:
            new=ft.new_scores(x,k,"quantile"); el=np.flatnonzero(~np.isnan(new)); t=np.array([day.swapped([i],new) for i in el])-day.base_recall
            r.append((k,len(el),"help",int((t>1e-12).sum()),"of which buggy",int(((t>1e-12)&(day.y[el]==1)).sum()),"hurt",int((t<-1e-12).sum())))
        print(p,d.date(),r)
print("\n== build-stub files counted as production"); 
for (p,d),g in al.groupby(["project","date"]): s=g.path.str.contains("stub",case=False); print(p,d.date(),"stub files",int(s.sum()),f"{s.mean():.0%}","lines",int(g.loc[s,'loc'].sum()),"positives",int(g.loc[s,'label'].sum()))
df=S["manifoldcf"]["df"]; s=df.path.str.contains("build-stub"); print(df[s&(df.label==1)].groupby("date").size().to_dict(), "of positives 2013-07-01", int(df[(df.date=="2013-07-01")].label.sum()))
print("5-6 line files read on test:",al[(al.project=="manifoldcf")&al.read_none&(al["loc"].between(5,6))].groupby("date").size().to_dict())
print("\n== multi-date positives"); Q=al[al.label==1]
for p,g in Q.groupby("project"):
    z=g.groupby("group").agg(n=("date","size"),dates=("date",lambda s:", ".join(sorted(str(v.date()) for v in s))),file=("path",lambda s:s.iloc[-1].split("/")[-1]),found_none=("read_none","sum"),found_C=("read_C","sum")); z=z[z.n>1].sort_values(["n","dates"],ascending=False); print(p,len(z)); print(z.to_string(index=False))
print("\n== distinct buggy files found, none:"); 
for p,g in Q.groupby("project"): print(p,{m:(int(g["read_"+m].sum()),int(g[g["read_"+m]].group.nunique())) for m in ["none","A","B","C"]},"distinct positives",g.group.nunique())
print("\n== dev positives and overlaps")
for p in S:
    snap=pd.read_parquet(f"data/processed/snapshots_{p}.parquet"); pos=snap[(snap.label==1)&(snap.group_name=="middle")]; ds=sorted(pos.date.unique()); st={d:set(pos[pos.date==d].group) for d in ds}
    print(p,"middle pos",{str(d.date()):len(st[d]) for d in ds},"distinct",len(set.union(*st.values())),"adjacent overlaps",[len(st[a]&st[b]) for a,b in zip(ds,ds[1:])])
print("\n== cayenne reach"); 
for p,g in Q.groupby("project"): print(p,"no history",int((g.case=="nothing").sum()),"no recent commits",int((g.n_commit_items==0).sum()),"no past fix",int((g.n_fix_items==0).sum()),"of",len(g))
