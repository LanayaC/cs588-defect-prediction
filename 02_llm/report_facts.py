"""Facts of the report arm per file and date (change M8; Appendix A of IMPLEMENTATION_PLAN.md).

Per (report r, candidate file f): q = P(code_bug) x P(F = yes), from report_answers.parquet; values
below FLOOR are set to 0 (change M10). Per file and date, over the open reports that list it:

  n_reports           number of those reports (no LLM; it is in every control row)
  report_p_max        largest q
  report_share        share of those reports with q > 0.5
  report_p_sum        sum of q (sensitivity check only: it grows with the number of reports)
  non-LLM versions (the Phase-5 control "an LLM is not needed"; no LLM call):
  nl_mentioned        reports that name the file's class
  nl_stack            reports whose stack trace has the file
  nl_search_top3      reports whose path search ranks the file in its top 3
  nl_earlier_commit   reports with an earlier commit that changed the file

Why max and share, not sum or count: large central classes are candidates for many reports, so a sum or a
yes-count would repeat what `loc` and `changes_12m` already say (weak point D3). Both LLM facts are weighted
by P(code_bug), so feature requests and build problems count for little even when they name the file.
A file in no open report gets 0 everywhere. Worked example in IMPLEMENTATION_PLAN.md, Appendix A.

If report_answers.parquet does not exist yet, only the non-LLM facts are written (LLM columns empty), so the
non-LLM control and the candidate checks can run before the GPU run.
Output (git-ignored): data/llm/report_facts.parquet
Usage: .venv/Scripts/python.exe 02_llm/report_facts.py
"""
import numpy as np
import pandas as pd

import llm

KEY = ["project", "date", "group_name", "path", "file_id"]
FLOOR = 1e-3
SHARE_CUT = 0.5
COUNTS = ["n_reports"]
LLM_COLS = ["report_p_max", "report_share"]
SENSITIVITY = ["report_p_sum"]
NL_COLS = ["nl_mentioned", "nl_stack", "nl_search_top3", "nl_earlier_commit"]


def pairs() -> pd.DataFrame:
    """One row per (project, date, report, candidate) with p_bug, p_file and q (NaN without answers)."""
    cand = pd.read_parquet(llm.LLM_DATA / "report_candidates.parquet")
    rmap = pd.read_parquet(llm.LLM_DATA / "report_map.parquet")
    pr = cand.merge(rmap[["project", "date", "issue_id", "input_id"]], on=["project", "date", "issue_id"],
                    how="left", validate="m:1")
    f = llm.LLM_DATA / "report_answers.parquet"
    if f.exists():
        ans = pd.read_parquet(f)
        assert set(pr.input_id) <= set(ans.input_id), "a report input has no answer: run run_qwen.py --arm reports"
        fcols = [c for c in ans.columns if c.startswith("F") and c.endswith("_p_yes")]
        long = ans[["input_id"] + fcols].melt(id_vars="input_id", var_name="col", value_name="p_file")
        long["slot"] = long.col.str[1:3].astype(int)
        pr = pr.merge(long[["input_id", "slot", "p_file"]].dropna(subset=["p_file"]), on=["input_id", "slot"],
                      how="left", validate="m:1")
        pr = pr.merge(ans[["input_id", "code_bug_p_yes"]].rename(columns={"code_bug_p_yes": "p_bug"}),
                      on="input_id", how="left", validate="m:1")
    else:
        pr["p_bug"] = pr["p_file"] = np.nan
    q = (pr.p_bug * pr.p_file).astype(float)
    pr["q"] = q.where(q.isna() | (q >= FLOOR), 0.0)
    return pr


def aggregate(pr: pd.DataFrame, qcol: str = "q") -> pd.DataFrame:
    """File facts from pair rows (qcol: the per-pair LLM value; shuffled copies use other columns)."""
    x = pr.assign(_q=pr[qcol], _yes=(pr[qcol] > SHARE_CUT).astype(float).where(pr[qcol].notna()),
                  _top3=(pr.bm25_rank.between(1, 3)).astype(int))
    g = x.groupby(KEY, sort=True)
    out = pd.DataFrame({"n_reports": g.issue_id.nunique(),
                        "report_p_max": g._q.max(), "report_share": g._yes.mean(), "report_p_sum": g._q.sum(min_count=1),
                        "nl_mentioned": g.mentioned.sum(), "nl_stack": g.in_stack.sum(),
                        "nl_search_top3": g._top3.sum(), "nl_earlier_commit": g.earlier_commit.sum()})
    return out.reset_index()


def attach(df: pd.DataFrame, facts: pd.DataFrame) -> pd.DataFrame:
    """Left-join file facts onto snapshot rows; files in no open report get 0."""
    cols = COUNTS + LLM_COLS + SENSITIVITY + NL_COLS
    keep = [c for c in cols if c in facts]
    out = df.merge(facts[KEY + keep], on=KEY, how="left", validate="1:1")
    out[keep] = out[keep].astype(float).fillna(0.0)
    return out


def main():
    pr = pairs()
    ff = aggregate(pr)
    ff.to_parquet(llm.LLM_DATA / "report_facts.parquet", index=False)
    have = pr.q.notna().all()
    print(f"{len(ff):,} file-dates in at least one open report ({len(pr):,} report-candidate pairs); "
          f"LLM answers {'present' if have else 'NOT present: only the non-LLM facts are filled'}")
    for p, x in ff.groupby("project"):
        print(f"  {p:22s} reports per listed file: median {x.n_reports.median():.0f}; "
              + (f"report_p_max mean {x.report_p_max.mean():.3f}; share > 0 {(x.report_p_max > 0).mean():.1%}"
                 if have else ""))


if __name__ == "__main__":
    main()
