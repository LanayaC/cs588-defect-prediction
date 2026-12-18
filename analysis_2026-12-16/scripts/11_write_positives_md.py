"""Write analysis_2026-12-16/POSITIVES.md: every buggy file of the six test dates, with the methods that find it."""
from core import *
P=pd.read_csv(ROOT/"analysis_2026-12-16/tables/final_test_positives.csv")
M=[("none","read_none"),("A","read_A"),("B","read_B"),("C","read_C"),("per line","read_score_per_line"),("changes","read_changes_12m"),("smallest","read_smallest_first")]
out=["# Every buggy file on the six final-test dates","","`x` = the file is inside the first 20% of lines for that ordering. none = base model with Equation 1; A, B, C = the LLM methods (quantile rule); per line = base score / lines; changes = changes in the last 12 months; smallest = smallest file first.","","Rank = position in the base model's reading order. Test dates = number of final-test dates on which the same file (renames followed) is buggy. Earlier = buggy on at least one oldest or middle date. The same data with more columns: [tables/final_test_positives.csv](tables/final_test_positives.csv).",""]
for (p,d),g in P.groupby(["project","date"]):
    out+=[f"## {p} {d}: {len(g)} buggy files of {g.files_on_date.iloc[0]}","","| File | Lines | Changes 12m | Past fixes | Rank | Test dates | Earlier | "+" | ".join(m for m,_ in M)+" |","|---|---|---|---|---|---|---|"+"---|"*len(M)]
    for _,r in g.iterrows():
        q=r.path.split("/"); mod=q[1] if q[0] in("connectors","framework","modeler","plugins","docs") else q[0]
        out.append(f"| {q[-1]} ({mod}) | {r['loc']} | {r.changes_12m} | {r.past_fixes} | {r.base_reading_rank} | {r.test_dates_positive} | {'yes' if isinstance(r.earlier_positive_dates,str) else ''} | "+" | ".join("x" if r[c] else "" for _,c in M)+" |")
    out+=["| **Found** | | | | | | | "+" | ".join(str(int(g[c].sum())) for _,c in M)+" |",""]
(ROOT/"analysis_2026-12-16/POSITIVES.md").write_text("\n".join(out)); print(len(out))
