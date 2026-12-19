"""Summary and rule-effect tables for the final data (data/processed), as markdown.

Writes:
  01_data/DATA_SUMMARY.md                 one row per project: dates, rows, files per date, buggy files
                                          under both labels, clean-buggy in oldest / middle, unchecked
  01_data/checks/output/summary_21.csv    the same numbers as CSV
  01_data/checks/output/rule_effects.md   per project and rule: before -> after (rows, buggy, clean),
                                          dates whose snapshot commit changed, files dropped per new filter
Inputs: data/processed (after the rules), data/processed_before_rules (before),
        01_data/checks/rules_test_harness/summary.csv (each rule alone, from the one-off test builds;
        local only, not in git).
Usage: python 01_data/checks/summary_tables.py. Read-only except for the files above.
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
NEW, OLD = ROOT / "data" / "processed", ROOT / "data" / "processed_before_rules"
OUT = Path(__file__).parent / "output"
HARNESS = Path(__file__).parent / "rules_test_harness" / "summary.csv"
P19 = ["ant-ivy", "commons-math", "wss4j", "commons-vfs", "commons-configuration", "opennlp", "santuario-java",
       "commons-compress", "commons-net", "commons-jcs", "giraph", "parquet-mr", "commons-collections",
       "commons-bcel", "commons-io", "gora", "commons-scxml", "commons-validator", "commons-digester"]
P21 = P19 + ["manifoldcf", "cayenne"]
NEW_FILTERS = ["sandbox_dir", "experimental_dir", "proposal_dir", "userguide_dir", "template_dir",
               "test_data_dir", "generated_dir_2", "vendor_dir", "generated_code_marker"]


def stats(df):
    lab = df[df.group_name != "newest"]
    n_dates = df.groupby("group_name").date.nunique()
    per_date = df.groupby("date").size()
    return dict(old=int(n_dates.get("oldest", 0)), mid=int(n_dates.get("middle", 0)), new=int(n_dates.get("newest", 0)),
                rows=len(df), files_per_date=round(per_date.mean()), files_min=int(per_date.min()),
                files_max=int(per_date.max()), buggy=int(lab.label.sum()), clean=int(lab.label_clean.sum()),
                clean_old=int(lab.loc[lab.group_name == "oldest", "label_clean"].sum()),
                clean_mid=int(lab.loc[lab.group_name == "middle", "label_clean"].sum()),
                unchecked=int((lab.label_clean_checked == False).sum()))  # noqa: E712


def fmt(n):
    return f"{n:,}"


rows = []
for p in P21:
    rows.append(dict(project=p, hand_labelled=p in P19, **stats(pd.read_parquet(NEW / f"snapshots_{p}.parquet"))))
S = pd.DataFrame(rows)
order = S[S.hand_labelled].sort_values("clean", ascending=False).project.tolist() + ["manifoldcf", "cayenne"]
S = S.set_index("project").loc[order].reset_index()
OUT.mkdir(exist_ok=True)
S.to_csv(OUT / "summary_21.csv", index=False)

md = ["# Data summary: 21 projects after rules 1-3", "",
      "One row per project. Dates: number of prediction dates in the oldest / middle / newest group. "
      "Files per date: mean (min-max) number of production Java files on a date. Buggy counts are rows "
      "(file x date) on the labelled dates (oldest + middle); the newest 3 dates are the closed final test "
      "and have no labels. **label** = changed by a validated bug-fix commit in the next 6 months; "
      "**label_clean** = that change has a hand-labelled bug-fix line (not package/import). "
      "Unchecked = buggy under `label`, 0 under `label_clean`, and at least one of its fixes has no hand "
      "line labels (`label_clean_checked` = False). Sorted by clean-buggy rows.", "",
      "| Project | Dates old / mid / new | Rows | Files per date | Buggy (`label`) | Buggy (`label_clean`) "
      "| Clean-buggy oldest | Clean-buggy middle | Unchecked |",
      "|---|---|---:|---|---:|---:|---:|---:|---:|"]
for _, r in S.iterrows():
    name = r.project if r.hand_labelled else f"{r.project} (no hand labels)"
    clean = [fmt(r.clean), fmt(r.clean_old), fmt(r.clean_mid)] if r.hand_labelled else ["–", "–", "–"]
    md.append(f"| {name} | {r.old} / {r.mid} / {r.new} | {fmt(r.rows)} | {r.files_per_date} ({r.files_min}-{r.files_max}) "
              f"| {fmt(r.buggy)} | {clean[0]} | {clean[1]} | {clean[2]} | {fmt(r.unchecked)} |")
h = S[S.hand_labelled]
md.append(f"| **19 hand-labelled projects** | {h.old.sum()} / {h.mid.sum()} / {h.new.sum()} | **{fmt(h.rows.sum())}** | "
          f"| **{fmt(h.buggy.sum())}** | **{fmt(h.clean.sum())}** | **{fmt(h.clean_old.sum())}** | "
          f"**{fmt(h.clean_mid.sum())}** | **{fmt(h.unchecked.sum())}** |")
md += ["", "manifoldcf and cayenne have no hand-validated line labels in SmartSHARK, so their `label_clean` "
       "is always 0 and every buggy row is unchecked; use only `label` for them.", ""]
(ROOT / "01_data" / "DATA_SUMMARY.md").write_text("\n".join(md), encoding="utf-8")

# ---- rule effects --------------------------------------------------------------------
H = pd.read_csv(HARNESS)
eff = ["# Effect of rules 1-3 per project", "",
       "Before = the build without the rules (data/processed_before_rules). Each rule alone = test build with "
       "only that rule on (not in git). After = the final build with all three rules. "
       "Buggy and clean count rows (file x date) on the labelled dates.", "",
       "| Project | Rows before → after | Buggy (`label`) before → rule 1 → rule 3 → after "
       "| Clean (`label_clean`) before → rule 1 → rule 2 → rule 3 → after |",
       "|---|---|---|---|"]
for p in order:
    g = H[H.project == p].set_index("variant")
    b, a = stats(pd.read_parquet(OLD / f"snapshots_{p}.parquet")), S.set_index("project").loc[p]
    assert (b["rows"], b["buggy"], b["clean"]) == tuple(g.loc["existing", ["rows", "buggy", "clean"]]), p
    cl = (f"{b['clean']} → {g.loc['r1', 'clean']} → {g.loc['r2', 'clean']} → {g.loc['r3', 'clean']} → **{a.clean}**"
          if p in P19 else "–")
    eff.append(f"| {p} | {fmt(b['rows'])} → **{fmt(a.rows)}** | {b['buggy']} → {g.loc['r1', 'buggy']} → "
               f"{g.loc['r3', 'buggy']} → **{a.buggy}** | {cl} |")

eff += ["", "## Rule 1: dates whose snapshot commit changed", "",
        "| Project | Date | Group | Files before → after | Buggy before → after | Clean before → after |",
        "|---|---|---|---|---|---|"]
n_changed = 0
for p in order:
    ob = pd.read_csv(OLD / f"build_log_{p}_dates.csv").set_index("date")
    nb = pd.read_csv(NEW / f"build_log_{p}_dates.csv").set_index("date")
    old = pd.read_parquet(OLD / f"snapshots_{p}.parquet")
    new = pd.read_parquet(NEW / f"snapshots_{p}.parquet")
    for d in nb.index:
        if ob.at[d, "snapshot_commit"] != nb.at[d, "snapshot_commit"]:
            n_changed += 1
            o, n = old[old.date == d], new[new.date == d]
            lab = n.group_name.iat[0] != "newest"
            eff.append(f"| {p} | {d} | {n.group_name.iat[0]} | {len(o)} → {len(n)} | "
                       + (f"{int(o.label.sum())} → {int(n.label.sum())} | " if lab else "– | ")
                       + (f"{int(o.label_clean.sum())} → {int(n.label_clean.sum())} |" if lab and p in P19 else "– |"))
eff += ["", f"{n_changed} dates in total; all other dates keep their commit. File counts after also include "
        "rule 3.", "", "## Rule 2: hunks whose hand-labelled bug-fix lines are only package/import lines", "",
        "| Project | Hunks | Clean before → rule 2 alone |", "|---|---:|---|"]
for p in P19:
    j = json.loads((NEW / f"build_log_{p}.json").read_text())
    g = H[H.project == p].set_index("variant")
    eff.append(f"| {p} | {j.get('hunks_bugfix_lines_only_package_import', 0)} | "
               f"{g.loc['existing', 'clean']} → {g.loc['r2', 'clean']} |")
eff += ["", "## Rule 3: files dropped per new filter (summed over all dates, final build)", "",
        "| Project | " + " | ".join(f"`{k}`" for k in NEW_FILTERS) + " | Total |",
        "|---|" + "---:|" * (len(NEW_FILTERS) + 1)]
for p in order:
    t = json.loads((NEW / f"build_log_{p}.json").read_text())["totals"]
    v = [t.get(f"dropped_filter_{k}", 0) for k in NEW_FILTERS]
    eff.append(f"| {p} | " + " | ".join(fmt(x) if x else "·" for x in v) + f" | {fmt(sum(v))} |")
OLD_FILTERS = ["test_dir", "test_name", "example_dir", "generated_dir", "generated_name", "benchmark_dir",
               "site_doc_dir"]
eff += ["", "## Earlier filter rules: files dropped per rule (summed over all dates, final build)", "",
        "A file is counted under the first rule that matches it. Java files in tree = all .java blobs on "
        "all dates; kept = production files in the data.", "",
        "| Project | Java files in tree | " + " | ".join(f"`{k}`" for k in OLD_FILTERS) + " | Kept |",
        "|---|---:|" + "---:|" * (len(OLD_FILTERS) + 1)]
for p in order:
    t = json.loads((NEW / f"build_log_{p}.json").read_text())["totals"]
    eff.append(f"| {p} | {fmt(t['java_files_in_tree'])} | "
               + " | ".join(fmt(t.get(f'dropped_filter_{k}', 0)) or "·" for k in OLD_FILTERS)
               + f" | {fmt(t['files_kept'])} |")
eff += ["", "## File identity counts (final build)", "",
        "Renames kept = rename edges used to follow a file across names; dropped = ambiguous edges (one old "
        "file renamed into several unrelated files). Shared ancestors = earlier names claimed by two live files "
        "on a date, given to neither (summed over dates). Paths with >1 id = paths that map to more than one "
        "SmartSHARK file id (the last id is used). Unmapped = files in git with no SmartSHARK id (dropped).", "",
        "| Project | Main branch | Renames kept | Renames dropped | Shared ancestors | Paths with >1 id "
        "| Unmapped | Lizard failed |", "|---|---|---:|---:|---:|---:|---:|---:|"]
for p in order:
    j = json.loads((NEW / f"build_log_{p}.json").read_text())
    t = j["totals"]
    eff.append(f"| {p} | {j['main_branch']} | {fmt(j['rename_edges_kept'])} | {fmt(j['rename_edges_dropped_ambiguous'])} "
               f"| {fmt(t['shared_ancestor_names_dropped'])} | {fmt(j['paths_with_more_than_one_file_id'])} "
               f"| {fmt(t['dropped_unmapped_path'])} | {fmt(t['lizard_failed'])} |")
(OUT / "rule_effects.md").write_text("\n".join(eff) + "\n", encoding="utf-8")
print("wrote 01_data/DATA_SUMMARY.md, output/summary_21.csv, output/rule_effects.md")
