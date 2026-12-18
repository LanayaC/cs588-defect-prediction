from core import *
S=get(); out=[]
for p in S:
    df=S[p]["df"]; snap=pd.read_parquet(ROOT/f"data/processed/snapshots_{p}.parquet")
    df=df.merge(snap[["project","date","path","file_id","group","is_new","case","first_commit"]],on=["project","date","path","file_id"],validate="1:1"); S[p]["full"]=df
    pos=df[df.label==1]
    print(f"\n===== {p}: positives by date"); 
    g=df.groupby(["group_name","date"],sort=False).agg(files=("label","size"),pos=("label","sum")).reset_index().sort_values("date"); print(g.to_string())
    dates=sorted(df[df.group_name=="newest"].date.unique())
    sets={d:set(pos[pos.date==d].group) for d in dates}; psets={d:set(pos[pos.date==d].path) for d in dates}
    for d in dates: assert len(sets[d])==(pos.date==d).sum(),(d,len(sets[d]),(pos.date==d).sum())
    for i,a in enumerate(dates):
        for b in dates[i+1:]: print("overlap",a.date(),b.date(),"lineage",len(sets[a]&sets[b]),"path",len(psets[a]&psets[b]), sorted(x.split('/')[-1] for x in psets[a]&psets[b])[:25])
    print("in all 3:",len(set.intersection(*sets.values())),"distinct positive files over 3 dates:",len(set.union(*sets.values())),"of",sum(map(len,sets.values())))
    dev=pos[pos.group_name!="newest"]; dg=set(dev.group); old=set(pos[pos.group_name=="oldest"].group); mid=set(pos[pos.group_name=="middle"].group)
    for d in dates: print(d.date(),"pos",len(sets[d]),"also positive on an oldest date",len(sets[d]&old),"on a middle date",len(sets[d]&mid),"either",len(sets[d]&dg),"| file existed in dev dates",len(sets[d]&set(df[df.group_name!='newest'].group)))
    print("distinct positive lineages: oldest",len(old),"of",(pos.group_name=="oldest").sum(),"middle",len(mid),"of",(pos.group_name=="middle").sum(),"old&mid",len(old&mid))
    c=pos[pos.group_name=="newest"].groupby(["date","case"]).size().unstack(fill_value=0); print(c.to_string())
    print("is_new among test positives:",pos[pos.group_name=="newest"].groupby("date").is_new.sum().to_dict())
    for d,x,day in S[p]["days"]:
        sc=S[p]["sc"][("quantile",d)]; y=day.y; o=day.order(day.base); rank=np.empty(len(y),int); rank[o]=np.arange(1,len(y)+1)
        t=x[["project","date","path","loc","changes_12m","authors_12m","past_fixes","base","rescore_commit","rescore_fix","rescore_commit_ctrl","rescore_fix_ctrl","n_fix_items","n_commit_items","dist_line","label"]].copy(); t["base_reading_rank"]=rank; t["files_on_date"]=len(y)
        for m in ["none","A","near_line","B","C","all_commit"]: 
            f=np.zeros(len(y),bool); f[read_set(day,day.order(sc[m]))]=True; t["read_"+m]=f
        for m in ["random","placebo"]:
            f=np.zeros(len(y)); 
            for s in sc[m]: f[read_set(day,day.order(s))]+=1
            t["read_"+m+"_share"]=f/len(sc[m])
        b=day.base; 
        for nm,key,src in [("score_per_line",b/np.maximum(day.loc,1),0),("changes_12m",((x.changes_12m+1e-6*x["loc"])/(1+day.pct)).to_numpy(),0),("smallest_first",-day.loc,0)]:
            f=np.zeros(len(y),bool); f[read_set(day,np.argsort(-key,kind="stable"))]=True; t["read_"+nm]=f
        t["A_score"]=sc["A"]; t["C_score"]=sc["C"]
        out.append(t)
al=pd.concat(out); al=al.merge(pd.concat([S[p]["full"] for p in S])[["project","date","path","group","case","is_new"]],on=["project","date","path"],validate="1:1")
al.to_pickle(WORK/"all_test.pkl")
P=al[al.label==1]
print(P.groupby(["project","date"])[[c for c in P if c.startswith("read_")]].sum().round(1).T.to_string())
print("\nmethod overlap (found by none & A & C ...)")
for (p,d),g in P.groupby(["project","date"]):
    print(p,d.date(),"n",len(g),"found by at least one of none/A/near/B/C:",(g[["read_none","read_A","read_near_line","read_B","read_C"]].any(axis=1)).sum(),"by all five:",(g[["read_none","read_A","read_near_line","read_B","read_C"]].all(axis=1)).sum(),"| + score/line, changes, smallest:",g[["read_none","read_A","read_near_line","read_B","read_C","read_score_per_line","read_changes_12m","read_smallest_first"]].any(axis=1).sum(), "never incl random/placebo:", ((g[[c for c in g if c.startswith('read_')]].astype(float).sum(axis=1))==0).sum())
m=P[P.project=="manifoldcf"].copy(); m["f"]=m.path.str.split("/").str[-1]; m["d"]=m.date.dt.date
for c in ["read_none","read_A","read_B","read_C","read_score_per_line","read_changes_12m"]: m[c]=m[c].map({True:"Y",False:"."})
print(m.sort_values(["d","base_reading_rank"])[["d","f","loc","changes_12m","past_fixes","base","rescore_commit","rescore_fix","base_reading_rank","read_none","read_A","read_B","read_C","read_placebo_share","read_score_per_line","read_changes_12m","case"]].round(3).to_string(index=False))
