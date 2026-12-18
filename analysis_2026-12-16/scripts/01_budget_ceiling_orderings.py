from core import *
S=get()
print("== budget use and ceiling, quantile rule")
rows=[]
for p in S:
    for d,x,day in S[p]["days"]:
        tot=day.loc.sum(); lim=.2*tot; y=day.y
        posl=np.sort(day.loc[y==1]); ceil=np.searchsorted(np.cumsum(posl)>lim,True)
        r=dict(project=p,date=d.date(),files=len(x),pos=int(y.sum()),total_loc=int(tot),budget_loc=int(lim),pos_loc=int(posl.sum()),pos_loc_share=posl.sum()/tot,ceiling=int(ceil))
        for m in ["none","A","B","C","near_line","all_commit"]:
            o=day.order(S[p]["sc"][("quantile",d)][m]); rs=read_set(day,o)
            r[m]=f"{int(y[rs].sum())}/{len(rs)}f/{day.loc[rs].sum()/lim:.0%}"
        rows.append(r)
print(pd.DataFrame(rows).to_string())
print("\n== orderings on test dates (found counts)")
rng=np.random.default_rng(0); rows=[]
for p in S:
    for d,x,day in S[p]["days"]:
        y=day.y; loc=day.loc; lim=day.limit
        keys={"eq1 base":day.base/(1+day.pct),"plain base":day.base,"base/LOC":day.base/np.maximum(loc,1),"smallest":-loc,"changes12m eq1":(x.changes_12m+1e-6*loc).to_numpy()/(1+day.pct),"changes12m (tie small)":x.changes_12m-1e-6*loc,"changes/LOC":x.changes_12m/np.maximum(loc,1),"past_fixes (tie small)":x.past_fixes-1e-6*loc,"oracle(small pos first)":y-1e-9*loc}
        r=dict(project=p,date=d.date(),pos=int(y.sum()))
        for k,v in keys.items():
            o=np.argsort(-np.asarray(v,float),kind="stable"); r[k]=int(y[read_set(day,o)].sum())
        # skip rule with eq1
        o=day.order(day.base); s=0; got=0
        for i in o:
            if s+loc[i]<=lim: s+=loc[i]; got+=y[i]
        r["eq1 skip-big"]=int(got)
        r["random reading"]=np.mean([y[read_set(day,rng.permutation(len(y)))].sum() for _ in range(500)])
        rows.append(r)
t=pd.DataFrame(rows); print(t.round(1).to_string()); g=t.groupby("project").sum(numeric_only=True); print(g.round(1).to_string()); print(g.div(g.pos,axis=0).round(3).to_string())
