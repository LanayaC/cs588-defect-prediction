"""Checks of the 12 method projects before any modelling (Phase 1; analysis_2026-12-16/PLAN.md section 4).

Development dates only (oldest and middle); the newest 3 dates are counted (files) but never labelled.
Per project:
  dates            oldest / middle / newest
  files per date   median, min, max
  positives        per date under label and label_clean (dev dates), and the positive rate
  clumps           per dev date, the share of positives that come from the single largest fix commit
                   (needs label_clean_fix_commits from the methodology-v2 build); dates where one
                   commit makes more than half of the positives are listed (weak points A4, B2)
  identical rows   dev rows whose six facts equal a row with the other label (weak point B4)

Output: outputs/checks/project_checks.csv (one row per project) and project_dates.csv (per date)
Usage: .venv/Scripts/python.exe 01_data/checks/project_checks.py [--label label|label_clean] [--pilot] [project ...]
       (--pilot: manifoldcf and cayenne, old label only)
"""
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "03_models"))
from dev_data import FACTS, METHOD_PROJECTS, PILOT_PROJECTS, REPO, load_dev, load_newest_features  # noqa: E402


def clump_share(fix_lists) -> float:
    """Share of the date's positives that the single largest fix commit accounts for."""
    lists = [x for x in fix_lists if x is not None and len(x)]
    if not lists:
        return float("nan")
    c = Counter(cm for x in lists for cm in set(x))
    top = c.most_common(1)[0][0]
    return sum(top in x for x in lists) / len(lists)


def check(project: str, label: str):
    dev = load_dev(project, ["oldest", "middle"], label=label)
    new = load_newest_features(project)
    per = dev.groupby(["date", "group_name"]).agg(files=("label", "size"), positives=("label", "sum")).reset_index()
    if dev.fix_commits.notna().any():
        per["largest_commit_share"] = [clump_share(g.loc[g.label == 1, "fix_commits"])
                                       for _, g in dev.groupby(["date", "group_name"])]
    pos = dev[dev.label == 1][FACTS].drop_duplicates()
    neg = dev[dev.label == 0][FACTS].drop_duplicates()
    shared = len(pos.merge(neg, on=FACTS))
    row = {"project": project, "label": label,
           "oldest_dates": dev[dev.group_name == "oldest"].date.nunique(),
           "middle_dates": dev[dev.group_name == "middle"].date.nunique(),
           "newest_dates": new.date.nunique(),
           "files_per_date_median": float(per.files.median()), "files_min": int(per.files.min()),
           "files_max": int(per.files.max()),
           "positives_oldest": int(per.loc[per.group_name == "oldest", "positives"].sum()),
           "positives_middle": int(per.loc[per.group_name == "middle", "positives"].sum()),
           "positive_rate": dev.label.mean(),
           "buggy_fact_rows_also_clean": shared, "buggy_fact_rows": len(pos)}
    if "largest_commit_share" in per:
        row["dates_one_commit_over_half"] = int((per.largest_commit_share > 0.5).sum())
    return row, per.assign(project=project)


def main():
    pilot = "--pilot" in sys.argv
    label = sys.argv[sys.argv.index("--label") + 1] if "--label" in sys.argv else ("label" if pilot else "label_clean")
    skip = {"--label", label, "--pilot"}
    names = [a for a in sys.argv[1:] if a not in skip] or (PILOT_PROJECTS if pilot else METHOD_PROJECTS)
    rows, dates = [], []
    for p in names:
        r, d = check(p, label)
        rows.append(r)
        dates.append(d)
    dest = REPO / "outputs" / "checks"
    dest.mkdir(parents=True, exist_ok=True)
    out = pd.DataFrame(rows)
    out.to_csv(dest / "project_checks.csv", index=False)
    per = pd.concat(dates, ignore_index=True)
    per.to_csv(dest / "project_dates.csv", index=False)
    pd.set_option("display.width", 220)
    print(out.round(3).to_string(index=False))
    if "largest_commit_share" in per:
        big = per[per.largest_commit_share > 0.5]
        print(f"\nDev dates where one fix commit makes more than half of the positives ({label}):")
        print(big[["project", "date", "group_name", "positives", "largest_commit_share"]].round(2).to_string(index=False)
              if len(big) else "  none")
    else:
        print("\n(no fix-commit column in these snapshots: rebuild with the methodology-v2 build_snapshots.py)")


if __name__ == "__main__":
    main()
