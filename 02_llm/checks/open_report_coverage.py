"""Go / no-go checks of the report arm (change M8), on development dates only.

  --coverage    share of dev positives that were fixed for a bug report already OPEN on the date.
                Needs open_reports.parquet and the positives' fix commits (label_clean_fix_commits from the
                methodology-v2 build). GO if at least COVERAGE_GO (about 25%); otherwise the arm cannot help
                much and is dropped (IMPLEMENTATION_PLAN.md, Phase 1).
  --candidates  candidate recall: for open reports fixed within 6 months of the date, the share of the
                fix's files (production files on the date) among the report's candidates. Improve the
                candidate search first if below CANDIDATES_OK (about 60%).
  --quality     hit@1 and hit@3: is a true file the top candidate (top 3), ranked by the LLM's P(F = yes)
                against the search order (priority)? Needs report_answers.parquet. The LLM should beat search.
Default: every check whose inputs exist.

Output: outputs/study/report_checks/{coverage,candidates,quality}_<label>.csv
Usage: .venv/Scripts/python.exe 02_llm/checks/open_report_coverage.py [--coverage] [--candidates] [--quality]
       [--label label_clean] [--pilot] [project ...]
"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / "03_models"))
import llm  # noqa: E402
from dev_data import METHOD_PROJECTS, PILOT_PROJECTS, REPO, load_dev  # noqa: E402

EXPORT = REPO / "data" / "export"
OUT = REPO / "outputs" / "study" / "report_checks"
COVERAGE_GO, CANDIDATES_OK = 0.25, 0.60


def fix_commits_table(projects):
    c = pd.read_parquet(EXPORT / "commits.parquet",
                        columns=["project", "commit_id", "committer_date", "on_main", "is_merge",
                                 "validated_bugfix", "fixed_issue_ids"])
    return c[c.project.isin(projects) & c.on_main & ~c.is_merge & c.validated_bugfix]


def coverage(projects, label):
    opened = pd.read_parquet(llm.LLM_DATA / "open_reports.parquet")
    issues_of = fix_commits_table(projects).set_index("commit_id").fixed_issue_ids.map(
        lambda v: set(map(str, v)) if v is not None else set()).to_dict()
    rows = []
    for p in projects:
        df = load_dev(p, ["oldest", "middle"], label=label)
        if df.fix_commits is None or df.fix_commits.isna().all():
            raise SystemExit(f"{p}: snapshots have no fix-commit column; rebuild with the methodology-v2 build")
        open_on = opened[opened.project == p].groupby("date").issue_id.apply(set).to_dict()
        for d, day in df[df.label == 1].groupby("date"):
            o = open_on.get(d, set())
            hit = [bool(set().union(*(issues_of.get(c, set()) for c in fc)) & o) if len(fc) else False
                   for fc in day.fix_commits]
            rows.append({"project": p, "date": d, "group_name": day.group_name.iloc[0], "positives": len(day),
                         "fixed_for_open_report": sum(hit)})
    out = pd.DataFrame(rows)
    out["share"] = out.fixed_for_open_report / out.positives
    tot = out.fixed_for_open_report.sum() / out.positives.sum()
    print("\nCoverage: dev positives fixed for a bug report already open on the date")
    print(out.groupby("project")[["positives", "fixed_for_open_report"]].sum().assign(
        share=lambda x: x.fixed_for_open_report / x.positives).round(3).to_string())
    print(f"All: {tot:.1%}  -> {'GO' if tot >= COVERAGE_GO else 'NO-GO'} (threshold {COVERAGE_GO:.0%})")
    return out


def true_files(projects):
    """{(project, date, issue_id): set of file_ids its fixes change within 6 months of the date}"""
    rmap = pd.read_parquet(llm.LLM_DATA / "report_map.parquet")
    rmap = rmap[rmap.project.isin(projects) & (rmap.group_name != "newest")]
    c = fix_commits_table(projects)
    fa = pd.read_parquet(EXPORT / "file_actions.parquet", columns=["project", "commit_id", "file_id"])
    files_of = fa[fa.project.isin(projects)].groupby("commit_id").file_id.apply(lambda s: set(map(str, s))).to_dict()
    by_issue = {}
    for cid, t, iss in zip(c.commit_id, c.committer_date, c.fixed_issue_ids):
        for i in (iss if iss is not None else []):
            by_issue.setdefault(str(i), []).append((t, cid))
    out = {}
    for r in rmap.itertuples(index=False):
        end = r.date + pd.DateOffset(months=6)
        fs = set().union(*[files_of.get(cid, set()) for t, cid in by_issue.get(str(r.issue_id), []) if r.date <= t < end])
        if fs:
            out[(r.project, r.date, r.issue_id)] = fs
    return out


def candidate_recall(projects, truth):
    cand = pd.read_parquet(llm.LLM_DATA / "report_candidates.parquet")
    cand = cand[cand.project.isin(projects)]
    snap_ids = {}
    rows = []
    for (p, d, i), g in cand.groupby(["project", "date", "issue_id"]):
        t = truth.get((p, d, i))
        if not t:
            continue
        if (p, d) not in snap_ids:
            s = pd.read_parquet(REPO / "data" / "processed" / f"snapshots_{p}.parquet", columns=["date", "file_id"])
            for dd, x in s.groupby("date"):
                snap_ids[(p, dd)] = set(x.file_id.astype(str))
        t = t & snap_ids.get((p, d), set())
        if t:
            found = t & set(g.file_id.astype(str))
            rows.append({"project": p, "date": d, "issue_id": i, "true_files": len(t), "found": len(found)})
    out = pd.DataFrame(rows)
    if not len(out):
        print("\nCandidate recall: no dev report with a fix in production files")
        return out
    out["recall"] = out.found / out.true_files
    r = out.recall.mean()
    print(f"\nCandidate recall over {len(out):,} dev (report, date) pairs with a fix in production files: "
          f"mean {r:.1%}; reports with at least one true file among the candidates {(out.found > 0).mean():.1%} "
          f"-> {'OK' if r >= CANDIDATES_OK else 'improve the candidate search first'} (threshold {CANDIDATES_OK:.0%})")
    print(out.groupby("project").recall.mean().round(3).to_string())
    return out


def quality(projects, truth):
    sys.path.insert(0, str(HERE.parent))
    from report_facts import pairs
    pr = pairs()
    pr = pr[pr.project.isin(projects) & (pr.group_name != "newest")]
    if pr.p_file.isna().all():
        print("\nQuality: no LLM answers yet (report_answers.parquet)")
        return pd.DataFrame()
    rows = []
    for (p, d, i), g in pr.groupby(["project", "date", "issue_id"]):
        t = truth.get((p, d, i))
        if not t:
            continue
        g = g.assign(is_true=g.file_id.astype(str).isin(t))
        if not g.is_true.any():
            continue
        llm_order = g.sort_values(["p_file", "priority"], ascending=[False, True])
        search_order = g.sort_values("priority")
        rows.append({"project": p, "date": d, "issue_id": i,
                     "llm_hit1": bool(llm_order.is_true.iloc[0]), "llm_hit3": bool(llm_order.is_true.iloc[:3].any()),
                     "search_hit1": bool(search_order.is_true.iloc[0]),
                     "search_hit3": bool(search_order.is_true.iloc[:3].any())})
    out = pd.DataFrame(rows)
    print(f"\nLocalisation on {len(out):,} dev (report, date) pairs with a true file among the candidates:")
    print(out.groupby("project")[["llm_hit1", "search_hit1", "llm_hit3", "search_hit3"]].mean().round(3).to_string())
    m = out[["llm_hit1", "search_hit1", "llm_hit3", "search_hit3"]].mean()
    print(f"All: LLM hit@1 {m.llm_hit1:.1%} vs search {m.search_hit1:.1%}; hit@3 {m.llm_hit3:.1%} vs {m.search_hit3:.1%}"
          f" -> {'LLM better' if m.llm_hit1 > m.search_hit1 else 'LLM NOT better than search'}")
    return out


def main():
    argv = sys.argv[1:]
    label = argv[argv.index("--label") + 1] if "--label" in argv else None
    names = [a for a in argv if not a.startswith("--") and a != label]
    pilot = "--pilot" in argv
    projects = names or (PILOT_PROJECTS if pilot else METHOD_PROJECTS)
    label = label or ("label" if pilot else "label_clean")
    which = [c for c in ("coverage", "candidates", "quality") if f"--{c}" in argv] or ["coverage", "candidates", "quality"]
    OUT.mkdir(parents=True, exist_ok=True)
    if "coverage" in which:
        coverage(projects, label).to_csv(OUT / f"coverage_{label}.csv", index=False)
    if {"candidates", "quality"} & set(which) and (llm.LLM_DATA / "report_candidates.parquet").exists():
        truth = true_files(projects)
        if "candidates" in which:
            candidate_recall(projects, truth).to_csv(OUT / f"candidates_{label}.csv", index=False)
        if "quality" in which:
            quality(projects, truth).to_csv(OUT / f"quality_{label}.csv", index=False)
    elif {"candidates", "quality"} & set(which):
        print("\nreport_candidates.parquet missing: run 02_llm/report_inputs.py first")


if __name__ == "__main__":
    main()
