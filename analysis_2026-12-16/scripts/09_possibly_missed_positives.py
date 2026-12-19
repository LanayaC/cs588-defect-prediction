from core import *
al=pd.read_pickle(WORK/"all_test.pkl"); att=pd.read_pickle(WORK/"att.pkl")
d="2016-07-01"; a=al[(al.project=="cayenne")&(al.date==d)].set_index("group"); b=att[(att.project=="cayenne")&(att.test_date==d)]
miss=set(b.group)-set(a[a.label==1].index)
for g in miss: print(a.path[g].replace("src/main/java/org/apache/cayenne/","~/"),"->",b[b.group==g].path.iloc[0].replace("src/main/java/org/apache/cayenne/","~/"),"| new fixes",b[b.group==g].commit_id.nunique(),"read none/A/C",a.read_none[g],a.read_A[g],a.read_C[g])
print("untraced positives"); 
for (p,dd) in (("cayenne","2016-07-01"),("cayenne","2017-01-01")):
    g=al[(al.project==p)&(al.date==dd)&(al.label==1)]; u=g[~g.group.isin(att[(att.project==p)&(att.test_date==dd)].group)]; print(p,dd,[x.split("/")[-1] for x in u.path])
