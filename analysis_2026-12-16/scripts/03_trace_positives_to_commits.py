from core import *
al=pd.read_pickle(WORK/"all_test.pkl")
im=pd.read_parquet("data/llm/input_map.parquet"); inp=pd.read_parquet("data/llm/inputs.parquet").set_index("input_id"); ans=pd.read_parquet("data/llm/answers.parquet").set_index("input_id")
fx=im[im.kind=="fix"]
nxt={("manifoldcf","2017-07-01"):"2018-01-01",("manifoldcf","2018-01-01"):"2018-07-01",("cayenne","2016-07-01"):"2017-01-01",("cayenne","2017-01-01"):"2017-07-01"}
att=[]
for (p,d),n in nxt.items():
    a=fx[(fx.project==p)&(fx.date==d)]; b=fx[(fx.project==p)&(fx.date==n)]
    old=set(zip(a.group,a.commit_id)); known=set(a.commit_id)
    b=b[[ (g,c) not in old for g,c in zip(b.group,b.commit_id)]]; b=b[~b.commit_id.isin(known)]
    P=al[(al.project==p)&(al.date==d)&(al.label==1)]; ga=set(al[(al.project==p)&(al.date==d)].group)
    b=b[b.group.isin(ga)]
    sizes=b.groupby("commit_id").group.nunique().sort_values(ascending=False)
    cov=set(b.group)&set(P.group)
    print(f"\n== {p} {d}: positives {len(P)}, matched to a new fix commit via the next snapshot {len(cov)}; files with new fix but not labelled: {len(set(b.group)-set(P.group))}; distinct fix commits {len(sizes)}")
    s=0
    covered=set()
    for c,k in sizes.head(12).items():
        fs=set(b[b.commit_id==c].group)&set(P.group); covered|=fs
        t=inp.text[b[b.commit_id==c].input_id.iloc[0]]; print(f"  {k:4d} files (cumulative positives covered {len(covered)}) linked={b[b.commit_id==c].linked.iloc[0]} :: {t[:230]!r}")
    att.append(b.assign(test_date=d))
    only=b.groupby("group").commit_id.agg(set); big=set(sizes.head(3).index)
    if p=="cayenne" and d=="2017-01-01":
        print("  positives whose ONLY new fix commits are the 3 largest:",sum(1 for g in set(P.group)&set(only.index) if only[g]<=big), "touched by any big:",sum(1 for g in set(P.group)&set(only.index) if only[g]&big))
        rest=[g for g in set(P.group)&set(only.index) if not(only[g]<=big)]; print("  positives with at least one other fix commit:",len(rest))
        q=P[P.group.isin([g for g in only.index if only[g]<=big])]; print("  median loc big-only:",q["loc"].median(), "found by none/A/C/score_per_line/smallest",q[["read_none","read_A","read_C","read_score_per_line","read_smallest_first"]].sum().to_dict())
        q=P[P.group.isin(rest)]; print("  median loc rest:",q["loc"].median(), q[["read_none","read_A","read_B","read_C","read_score_per_line","read_smallest_first","read_changes_12m"]].sum().to_dict(), len(q))
pd.concat(att).to_pickle(WORK/"att.pkl")
