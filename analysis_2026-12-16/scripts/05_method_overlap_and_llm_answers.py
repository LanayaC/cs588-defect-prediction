from core import *
from sklearn.metrics import roc_auc_score
S=get(); al=pd.read_pickle(WORK/"all_test.pkl"); att=pd.read_pickle(WORK/"att.pkl")
P=al[al.label==1]
print("== union minus none"); 
M=["read_A","read_near_line","read_B","read_C","read_all_commit"]
for (p,d),g in P.groupby(["project","date"]): print(p,d.date(),"none",int(g.read_none.sum()),"new files found by any LLM method",int((g[M].any(axis=1)&~g.read_none).sum()),"none's files lost by at least one",int((g.read_none&~g[M].all(axis=1)).sum()), "C new",int((g.read_C&~g.read_none).sum()),"C lost",int((g.read_none&~g.read_C).sum()),"A new",int((g.read_A&~g.read_none).sum()),"A lost",int((g.read_none&~g.read_A).sum()),"A∩C",int((g.read_A&g.read_C).sum()))
print("\n== same read set? (A,B,near,all) "); 
for (p,d),g in al.groupby(["project","date"]): print(p,d.date(),"commit-eligible",int((g.n_commit_items>0).sum()),"budget",min(round(.1*len(g)),int((g.n_commit_items>0).sum())),"A scores==B scores files read equal", (g.read_A==g.read_B).all(),(g.read_A==g.read_near_line).all(),(g.read_A==g.read_all_commit).all(), "| A chosen demoted/promoted", int((g.A_score<g.base).sum()), int((g.A_score>g.base).sum()), "| C", int((g.C_score<g.base).sum()), int((g.C_score>g.base).sum()), "| positives: C demoted",int(((g.C_score<g.base)&(g.label==1)).sum()),"promoted",int(((g.C_score>g.base)&(g.label==1)).sum()))
print("\n== 13-file manifoldcf commit"); a=att[(att.project=="manifoldcf")&(att.test_date=="2017-07-01")]; c=a.commit_id.value_counts().index[0]
inp=pd.read_parquet("data/llm/inputs.parquet").set_index("input_id"); ans=pd.read_parquet("data/llm/answers.parquet").set_index("input_id")
i=a[a.commit_id==c].input_id.iloc[0]; print(sorted(x.split('/')[-1] for x in a[a.commit_id==c].path)); print(inp.text[i][:1800]); print(ans.loc[i,["high_risk_kind","cause_unclear","partial_fix","cause_unclear_evidence","partial_fix_evidence"]].to_dict())
print("\n== commit-weighted recall (each fix commit counts once: mean share of its positive files found)")
for (p,d),b in att.groupby(["project","test_date"]):
    g=al[(al.project==p)&(al.date==d)&(al.label==1)].set_index("group"); b=b[b.group.isin(g.index)]
    r={m:b.assign(f=b.group.map(g["read_"+m]).astype(float)).groupby("commit_id").f.mean().mean() for m in ["none","A","B","C","score_per_line","changes_12m","smallest_first"]}
    print(p,d,"commits",b.commit_id.nunique(),{k:round(v,3) for k,v in r.items()}, "file recall none",round(g.read_none.mean(),3))
print("\n== LLM evidence")
com=ans[ans.kind=="commit"]; fx=ans[ans.kind=="fix"]
print("type_evidence == 'quote':",(com.type_evidence.str.strip().str.lower()=="quote").sum(),"of",len(com)," top:",com.type_evidence.value_counts().head(5).to_dict())
for q in ["workaround"]: print(q,com[q].value_counts().to_dict(), com[com[q]=="yes"][q+"_evidence"].value_counts().head(8).to_dict())
for q in ["high_risk_kind","cause_unclear","partial_fix"]:
    e=fx[q+"_evidence"].str.strip().str.lower(); print(q,fx[q].value_counts().to_dict(),"evidence=='quote'",(e=="quote").sum(),"among yes",((e=="quote")&(fx[q]=="yes")).sum())
w=com[com.type_evidence.str.strip().str.lower()!="quote"]; print("evidence in text among non-'quote':",w.type_evidence_in_text.astype(float).mean())
print("\n== words"); t=inp[inp.kind=="commit"].text.str.replace("Commit message:\n","",regex=False); print(t.str.split().str.len().describe().to_string()); print(t.sample(14,random_state=3).str[:160].to_list())
print("\n== items per input, shared history")
im=pd.read_parquet("data/llm/input_map.parquet"); print("slots",len(im),"unique inputs",im.input_id.nunique())
for (p,d),g in al.groupby(["project","date"]):
    k=im[(im.project==p)&(im.date==d)&(im.kind=="commit")].groupby("group").commit_id.agg(lambda s:tuple(sorted(s))); lab=g.set_index("group").label
    z=pd.DataFrame({"k":k,"y":lab.reindex(k.index)}); n=z.groupby("k").y.agg(["size","sum"]); tw=n[n["size"]>1]; mix=tw[(tw["sum"]>0)&(tw["sum"]<tw["size"])]
    print(p,d.date(),"files with commits",len(z),"share whose commit history is identical to another file",round(tw["size"].sum()/len(z),2),"| positives in a mixed twin group",int(mix["sum"].sum()),"of",int(z.y.sum()))
