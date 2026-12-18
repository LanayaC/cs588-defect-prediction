"""Write the full lists of buggy (positive) files to analysis_2026-12-16/tables/. Run after 02 and 03."""
from core import *
OUT=ROOT/"analysis_2026-12-16"/"tables"; OUT.mkdir(parents=True,exist_ok=True)
al=pd.read_pickle(WORK/"all_test.pkl"); att=pd.read_pickle(WORK/"att.pkl")
P=al[al.label==1].copy(); P["date"]=P.date.dt.date.astype(str)
n=att.groupby(["project","test_date","group"]).commit_id.agg(["nunique",lambda s:" ".join(sorted(set(s)))]).reset_index(); n.columns=["project","date","group","fix_commits_in_window","fix_commit_ids"]
P=P.merge(n,on=["project","date","group"],how="left")
P["test_dates_positive"]=P.groupby(["project","group"]).date.transform("size")
dev=[]
for p in ft.PROJECTS:
    s=pd.read_parquet(f"data/processed/snapshots_{p}.parquet"); s=s[s.group_name!="newest"]; s=s[s.label==1].copy(); s["date"]=s.date.dt.date.astype(str)
    b=pd.read_parquet(f"outputs/03_models/base_scores_{p}.parquet"); b["date"]=b.date.dt.date.astype(str)
    r=[]
    for d,g in b.groupby("date"):
        g=g.reset_index(drop=True).rename(columns={"score":"base"}); day=ft.Day(g); f=np.zeros(len(g),bool); f[read_set(day,day.order(day.base))]=True; r.append(g[["date","path","base"]].assign(found_by_base_model=f))
    dev.append(s.merge(pd.concat(r),on=["date","path"],how="left"))
D=pd.concat(dev); seen=D.groupby(["project","group"]).date.agg(lambda x:" ".join(x)).rename("earlier_positive_dates").reset_index(); P=P.merge(seen,on=["project","group"],how="left")
cols=["project","date","path","loc","changes_12m","past_fixes","case","is_new","base","base_reading_rank","files_on_date","read_none","read_A","read_near_line","read_B","read_C","read_all_commit","read_random_share","read_placebo_share","read_score_per_line","read_changes_12m","read_smallest_first","test_dates_positive","earlier_positive_dates","fix_commits_in_window","fix_commit_ids","group"]
P=P.sort_values(["project","date","base_reading_rank"])[cols].rename(columns={"group":"file_lineage","case":"history"}); P.round(4).to_csv(OUT/"final_test_positives.csv",index=False)
D=D[["project","group_name","date","path","loc","changes_12m","past_fixes","case","is_new","base","found_by_base_model","group"]].rename(columns={"group":"file_lineage","case":"history"}); D.round(4).to_csv(OUT/"oldest_and_middle_positives.csv",index=False)
print(len(P),P.groupby(["project","date"]).size().to_dict()); print(len(D),D.groupby(["project","group_name"]).size().to_dict()); print(D[D.group_name=="middle"].groupby("project").found_by_base_model.sum())
