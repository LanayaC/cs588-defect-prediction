from core import *
S=get(); p="manifoldcf"; df=S[p]["df"]; tr=df[df.group_name!="newest"]; m=ft.train_rescore(tr,"fix","p"); c=ft.train_rescore(tr,"fix","ctrl")
L=ft.KINDS["fix"][1]["p"]; cols=ft.features("fix","p")
for nm,d in (("ModifiedHttpSolrClient.java","2018-07-01"),("HttpPoster.java","2018-07-01")):
    r=df[(df.date==d)&df.path.str.endswith("/"+nm)&(df.n_fix_items>0)].head(1); print(nm,r[cols].T.iloc[:,0].round(2).to_dict())
    for lab,v in (("as answered",None),("all LLM facts = 0",(0,0,0)),("only high-risk kept",(r[L[0]].iloc[0],0,0)),("only cause-unclear kept",(0,r[L[1]].iloc[0],0)),("only partial-fix kept",(0,0,r[L[2]].iloc[0]))):
        q=r[cols].copy().astype(float)
        if v is not None: q[L]=v
        print("   ",lab,round(m.predict_proba(q)[0,1],3))
    print("    control",round(c.predict_proba(r[ft.features('fix','ctrl')])[0,1],3))
e=tr[tr.n_fix_items>0]; print("train fix rows",len(e),"pos",e.label.sum())
for f in L: print(f, e.groupby(pd.cut(e[f],[-1,.01,.5,1.5,2.5,5])).label.agg(["size","mean"]).round(3).to_dict("index"))
# how many real per-method diffs; excluding 2017-01-01 etc
al=pd.read_pickle(WORK/"all_test.pkl"); P=al[al.label==1]
for x,g in (("cayenne w/o 2017-01-01",P[(P.project=="cayenne")&(P.date!="2017-01-01")]),("manifoldcf",P[P.project=="manifoldcf"])):
    print(x,len(g),{c:round(float(g[c].astype(float).sum()),1) for c in g if c.startswith("read_")})
# Which files give placebo its lead over C in manifoldcf
g=P[P.project=="manifoldcf"]; t=g.assign(diff=g.read_placebo_share-g.read_C.astype(float)); print(t[t["diff"].abs()>.05][["date","path","loc","read_C","read_placebo_share","diff"]].assign(path=lambda z:z.path.str.split("/").str[-1]).to_string())
