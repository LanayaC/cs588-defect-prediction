"""Step 9: inputs for the manual work (oldest dates only; nothing from the test period).

1. Hand trace: one old and one new real file for two teammates to compute by hand.
2. Motivating example: files the base model would likely score low, whose history
   shows warning signs, and which then got a confirmed fix.
3. C2 sample: 60 past-fix items + 100 recent-commit items, at most 3 per file,
   split in half (prompt revision / held out). Seed 42. IDs only, no text.
Usage: .venv/Scripts/python.exe 01_data/eda/06_manual_inputs.py
"""
import re

import numpy as np
import pandas as pd

from common import OUT, PROJECTS, REPO

EXPORT = REPO / "data" / "export"
WARN = re.compile(r"\b(?:workaround|work around|revert(?:ed|ing)?|temporar(?:y|ily)|hack|again|"
                  r"re-?open(?:ed)?|partial(?:ly)?|still)\b", re.I)
SEED = 42


def main():
    rng = np.random.default_rng(SEED)
    s = pd.concat([pd.read_parquet(REPO / "data" / "processed" / f"snapshots_{p}.parquet")
                   for p in PROJECTS], ignore_index=True)
    old = s[s.group_name == "oldest"].copy()
    commits = pd.read_parquet(EXPORT / "commits.parquet").set_index("commit_id")
    cols = ["project", "date", "path", "loc", "methods", "max_ccn", "changes_12m",
            "authors_12m", "past_fixes", "is_new", "case", "label", "n_ids"]

    print("== 1. hand-trace candidates (one per project and kind; pick one old + one new)")
    old_pool = old[(~old.is_new) & (old.case == "both") & old.past_fixes.between(2, 5)
                   & old.changes_12m.between(2, 10) & (old.n_ids > 1)]
    new_pool = old[old.is_new & old.changes_12m.between(2, 10)]
    picks = []
    for p in PROJECTS:
        for kind, pool in (("old", old_pool), ("new", new_pool)):
            pp = pool[pool.project == p]
            if len(pp):
                picks.append(pp.iloc[[rng.integers(len(pp))]].assign(kind=kind))
    hand = pd.concat(picks)
    print(hand[["kind"] + cols].to_string(index=False))
    hand[["kind"] + cols + ["snapshot_commit", "llm_fix_commits", "llm_recent_commits"]].to_csv(
        OUT / "06_hand_trace_candidates.csv", index=False)

    print("\n== 2. motivating-example candidates (oldest dates)")
    # 'scored low' proxy: no past fix and below-median recent changes for its date
    med = old.groupby(["project", "date"]).changes_12m.transform("median")
    pool = old[(old.label == 1) & (old.past_fixes == 0) & (old.changes_12m <= med.clip(lower=1) + 1)
               & (old.case != "nothing")]

    def warnings(row):
        ids = list(row.llm_recent_commits) + list(row.llm_fix_commits)
        hits = [commits.at[c, "message"].split("\n")[0][:90] for c in ids
                if c in commits.index and WARN.search(commits.at[c, "message"] or "")]
        return hits

    pool = pool.assign(warn=pool.apply(warnings, axis=1))
    pool = pool[pool.warn.str.len() > 0]
    print(f"{len(pool)} candidates")
    for _, r in pool.head(8).iterrows():
        print(f"  {r.project} {r.date.date()} ...{r.path[-60:]}  (changes {r.changes_12m}, new {r.is_new})")
        for w in r.warn[:2]:
            print(f"      - {w!r}")
    pool[cols + ["warn"]].to_csv(OUT / "06_motivating_candidates.csv", index=False)

    print("\n== 3. C2 annotation sample (oldest dates, <= 3 items per file)")
    def sample(col, n, kind):
        it = old[["project", "date", "group", "path", col]].explode(col).dropna()
        it = it.rename(columns={col: "commit_id"})
        if kind == "fix":
            it = it.drop_duplicates(["commit_id", "date"])
        else:
            it = it.drop_duplicates("commit_id")       # a commit's text does not depend on the date
        it = it.sample(frac=1, random_state=SEED)
        it = it.groupby("group").head(3)                # at most 3 items per file
        out = it.head(n).copy()
        out["kind"] = kind
        out["half"] = np.where(np.arange(len(out)) % 2 == 0, "revise", "held_out")
        print(f"  {kind}: pool {len(it):,} items over {it.group.nunique():,} files -> sampled {len(out)}, "
              f"from {out.group.nunique()} files")
        return out
    c2 = pd.concat([sample("llm_fix_commits", 60, "fix"), sample("llm_recent_commits", 100, "commit")])
    c2 = c2[["kind", "half", "project", "date", "path", "commit_id"]]
    dest = REPO / "hand_labels" / "c2_sample_ids.csv"
    c2.to_csv(dest, index=False)
    print(f"  saved {len(c2)} item ids to {dest.relative_to(REPO)} (ids only, no text)")


if __name__ == "__main__":
    main()
