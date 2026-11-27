"""Steps 3-8 of the EDA plan, on data/processed/snapshots_<project>.parquet.

Label-dependent analyses use ONLY oldest/middle dates (train_rows()); the newest
3 dates are used only for file counts and LOC (paper Sec. 3.5, plan constraint 1).
Usage: .venv/Scripts/python.exe 01_data/eda/03_snapshot_eda.py
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import skew
from sklearn.metrics import roc_auc_score

from common import OUT, PROJECTS, REPO, db, exclusion_reason

sys.path.insert(0, str(Path(__file__).parents[1]))
from build_snapshots import MAIN_BRANCH, git, repo_path  # noqa: E402

FACTS = ["loc", "methods", "max_ccn", "changes_12m", "authors_12m", "past_fixes"]
PROCESSED = REPO / "data" / "processed"
pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 30)


def load():
    return pd.concat([pd.read_parquet(PROCESSED / f"snapshots_{p}.parquet") for p in PROJECTS],
                     ignore_index=True)


def train_rows(df):
    """The only door to labels: never returns final-test rows."""
    t = df[df.group_name != "newest"]
    assert t.label.notna().all()
    return t


def section(title):
    print(f"\n{'=' * 8} {title} {'=' * 8}")


# ---- recall at 20% of LOC ---------------------------------------------------------------
def recall20(day, key, ascending=False):
    """Read files in order of `key` until 20% of LOC; stop before the first file that overflows."""
    d = day.assign(_k=key).sort_values(["_k", "loc", "path"], ascending=[ascending, True, True])
    budget = 0.2 * d["loc"].sum()
    over = np.flatnonzero(d["loc"].cumsum().to_numpy() > budget)
    read = d.iloc[: over[0] if len(over) else len(d)]
    return read.label.sum(), d.label.sum(), len(read)


def eq1(day, s):
    pct = day["loc"].rank(method="max", pct=True)   # share of files with <= LOC
    return s / (1 + pct)


# ---- step 3: file universe and data quality ---------------------------------------------
def step3(df):
    section("3a. production-Java filter: what each rule removes (all .java paths ever)")
    D = db()
    for p in PROJECTS:
        pid = D.project.find_one({"name": p})["_id"]
        vcs = [v["_id"] for v in D.vcs_system.find({"project_id": pid})]
        paths = [f["path"] for f in D.file.find({"vcs_system_id": {"$in": vcs}, "path": {"$regex": r"\.java$"}})]
        reasons = pd.Series([exclusion_reason(x) or "kept" for x in paths]).value_counts()
        print(f"{p}: {len(paths)} .java paths -> {reasons.to_dict()}")
        rng = np.random.default_rng(42)
        for r in reasons.index.drop("kept", errors="ignore"):
            ex = [x for x in paths if exclusion_reason(x) == r]
            print(f"   e.g. {r}: {list(rng.choice(ex, size=min(3, len(ex)), replace=False))}")

    section("3b. identity: renames, delete/re-add, LOC")
    for p in PROJECTS:
        s = df[df.project == p]
        print(f"{p}: lineages ever ranked {s.group.nunique()} | file-dates with >=1 earlier name "
              f"{(s.n_ids > 1).mean():.0%} (max names {s.n_ids.max()}) | lizard failures "
              f"{int(s.lizard_failed.sum())} | zero-LOC files {int((s['loc'] == 0).sum())}")
    for p in PROJECTS:
        r = repo_path(p)
        log = git(r, "log", MAIN_BRANCH[p], "--no-merges", "--name-status", "--format=@%H",
                  "--diff-filter=AD", "--", "*.java").decode().splitlines()
        events = pd.Series([ln.split("\t")[-1] for ln in log if ln[:1] in "AD"])
        adds = pd.Series([ln.split("\t")[-1] for ln in log if ln.startswith("A")]).value_counts()
        print(f"{p}: .java paths added more than once on main (deleted and re-added): "
              f"{int((adds > 1).sum())} of {len(adds)}")

    section("3c. commit-level corner cases (main branch, non-merge)")
    D = db()
    for p in PROJECTS:
        main = set(git(repo_path(p), "rev-list", MAIN_BRANCH[p]).decode().split())
        pid = D.project.find_one({"name": p})["_id"]
        vcs = [v["_id"] for v in D.vcs_system.find({"project_id": pid})]
        cs = [c for c in D.commit.find({"vcs_system_id": {"$in": vcs}},
                                       {"revision_hash": 1, "message": 1, "parents": 1,
                                        "labels.validated_bugfix": 1, "linked_issue_ids": 1})
              if c["revision_hash"] in main and len(c.get("parents", [])) <= 1]
        msg = pd.Series([c.get("message") or "" for c in cs]).str.strip()
        words = msg.str.split().str.len()
        svn = msg.str.contains(r"git-svn-id", regex=False).mean()
        print(f"{p}: {len(cs)} commits | empty msg {(msg == '').sum()} | <=3 words {(words <= 3).sum()} "
              f"| median words {words.median():.0f} | git-svn-id trailer {svn:.0%} "
              f"| linked to an issue {np.mean([bool(c.get('linked_issue_ids')) for c in cs]):.0%}")

    section("3d. tangling proxy: production files touched per validated fix commit")
    for p in PROJECTS:
        s = df[df.project == p]
        # recompute from file_action: files per fix commit among ranked groups
        D = db()
        pid = D.project.find_one({"name": p})["_id"]
        vcs = [v["_id"] for v in D.vcs_system.find({"project_id": pid})]
        main = set(git(repo_path(p), "rev-list", MAIN_BRANCH[p]).decode().split())
        fixes = {c["_id"]: c["committer_date"] for c in D.commit.find(
            {"vcs_system_id": {"$in": vcs}, "labels.validated_bugfix": True},
            {"revision_hash": 1, "committer_date": 1}) if c["revision_hash"] in main}
        fids = set(s.file_id)
        from bson import ObjectId
        per = pd.Series({cid: 0 for cid in fixes})
        for fa in D.file_action.find({"commit_id": {"$in": list(fixes)}}, {"commit_id": 1, "file_id": 1}):
            if str(fa["file_id"]) in fids:
                per[fa["commit_id"]] += 1
        q = per.describe(percentiles=[.5, .9, .99])
        print(f"{p}: {len(per)} fix commits | touch 0 production files {int((per == 0).sum())} | "
              f"median {q['50%']:.0f}, p90 {q['90%']:.0f}, p99 {q['99%']:.0f}, max {int(q['max'])}")
        big = per.sort_values(ascending=False).head(3)
        for cid, n in big.items():
            c = D.commit.find_one({"_id": cid}, {"message": 1, "committer_date": 1})
            print(f"   {n:4d} files  {c['committer_date'].date()}  {c['message'][:90]!r}")


# ---- step 4: labels -----------------------------------------------------------------
def step4(df):
    section("4. labels per date (oldest + middle only)")
    t = train_rows(df)
    per = t.groupby(["project", "date", "group_name"]).agg(
        files=("label", "size"), positives=("label", "sum"),
        new_files=("is_new", "sum"),
        positives_new=("label", lambda x: int(x[t.loc[x.index, "is_new"]].sum()))).reset_index()
    per["rate"] = (per.positives / per.files).round(3)
    print(per.to_string(index=False))
    per.to_csv(OUT / "04_labels_per_date.csv", index=False)

    print("\npersistence P(label=1 at next date | label=1 now):")
    for p in PROJECTS:
        s = t[t.project == p].pivot_table(index="group", columns="date", values="label")
        ds = sorted(s.columns)
        a = [(s[d1] == 1) & s[d2].notna() for d1, d2 in zip(ds, ds[1:])]
        num = sum(((s[d1] == 1) & (s[d2] == 1)).sum() for d1, d2 in zip(ds, ds[1:]))
        den = sum(x.sum() for x in a)
        base = t[t.project == p].label.mean()
        print(f"  {p}: {num / den:.2f} (base rate {base:.3f})")


# ---- step 5: the six facts ------------------------------------------------------------
def step5(df):
    section("5. six basic facts (all dates: facts use only pre-date information)")
    rows = []
    for p in PROJECTS:
        s = df[df.project == p]
        for f in FACTS:
            x = s[f].astype(float)
            rows.append({"project": p, "fact": f, "median": x.median(), "p90": x.quantile(.9),
                         "max": x.max(), "zeros": round((x == 0).mean(), 2),
                         "skew": round(skew(x.dropna()), 1),
                         "skew_log1p": round(skew(np.log1p(x.dropna())), 1)})
    print(pd.DataFrame(rows).to_string(index=False))
    print("\nSpearman correlation (both projects, all dates):")
    print(df[FACTS].corr(method="spearman").round(2).to_string())

    print("\nunivariate AUC per fact vs label (oldest + middle only; sanity check, not selection):")
    t = train_rows(df)
    print(pd.DataFrame({p: {f: round(roc_auc_score(t[t.project == p].label, t[t.project == p][f]), 3)
                            for f in FACTS} for p in PROJECTS}).to_string())

    print("\ndrift: median LOC and mean changes_12m per group:")
    print(df.groupby(["project", "group_name"])[["loc", "changes_12m", "past_fixes"]]
          .agg({"loc": "median", "changes_12m": "mean", "past_fixes": "mean"}).round(2).to_string())


# ---- step 6: LLM eligibility (Table 3) and budget ----------------------------------------
def step6(df):
    section("6a. Table 3 cases per date (all dates: uses only pre-date information)")
    t3 = (df.groupby(["project", "group_name", "date"]).case.value_counts().unstack(fill_value=0)
          .join(df.groupby(["project", "group_name", "date"]).is_new.sum().rename("new_files")))
    t3["files"] = df.groupby(["project", "group_name", "date"]).size()
    print(t3.to_string())
    t3.to_csv(OUT / "06_table3_cases.csv")
    print("\nshare of file-dates per case:")
    print(df.groupby("project").case.value_counts(normalize=True).unstack().round(3).to_string())

    section("6b. budget K vs cap (files with recent commits)")
    g = df.groupby(["project", "date"])
    k = pd.DataFrame({"files": g.size(), "with_recent": g.changes_12m.apply(lambda x: (x > 0).sum()),
                      "candidates_C": g.case.apply(lambda x: (x != "nothing").sum())})
    for b in (5, 10, 20):
        raw = np.maximum(1, (k.files * b // 100))
        k[f"K{b}"] = np.minimum(raw, k.with_recent)
        k[f"K{b}_capped"] = raw > k.with_recent
    print(k.to_string())
    k.to_csv(OUT / "06_budget.csv")

    section("6c. history depth for LLM-eligible files")
    e = df[df.case != "nothing"]
    print(e.groupby("project").agg(
        fixes_ge5=("past_fixes", lambda x: round((x >= 5).mean(), 3)),
        fixes_median_if_any=("past_fixes", lambda x: x[x > 0].median()),
        changes_ge10=("changes_12m", lambda x: round((x >= 10).mean(), 3)),
        changes_median_if_any=("changes_12m", lambda x: x[x > 0].median())).to_string())


# ---- step 7: effort-aware structure (oldest + middle only) ------------------------------
def step7(df):
    section("7. effort-aware structure on oldest + middle dates (placeholder score = past_fixes)")
    t = train_rows(df)
    rng = np.random.default_rng(42)
    res = []
    for (p, d), day in t.groupby(["project", "date"]):
        s = np.log1p(day.past_fixes) + 1e-3 * np.log1p(day.changes_12m)
        variants = {
            "smallest_first": (day["loc"], True),
            "placeholder_plain": (s, False),
            "placeholder_div_loc": (s / day["loc"].clip(lower=1), False),
            "placeholder_eq1": (eq1(day, s), False),
        }
        r = {"project": p, "date": d.date(), "positives": int(day.label.sum())}
        for name, (key, asc) in variants.items():
            found, tot, nread = recall20(day, key, asc)
            r[name] = found / tot if tot else np.nan
            r[f"n_read_{name}"] = nread
        rand = [recall20(day, pd.Series(rng.random(len(day)), index=day.index))[0] for _ in range(20)]
        r["random_mean"] = np.mean(rand) / r["positives"] if r["positives"] else np.nan
        res.append(r)
    out = pd.DataFrame(res)
    out.to_csv(OUT / "07_recall20_baselines.csv", index=False)
    cols = ["project", "date", "positives", "smallest_first", "placeholder_plain",
            "placeholder_div_loc", "placeholder_eq1", "random_mean",
            "n_read_smallest_first", "n_read_placeholder_eq1"]
    print(out[cols].round(3).to_string(index=False))
    print("\nmacro mean recall@20% per project:")
    print(out.groupby("project")[cols[3:8]].mean().round(3).to_string())


# ---- step 8: power -------------------------------------------------------------------
def step8(df):
    section("8. power: expected positives on test dates and what 2 points means")
    t = train_rows(df)
    mid_rate = t[t.group_name == "middle"].groupby("project").label.mean()
    test_files = df[df.group_name == "newest"].groupby("project").date.value_counts().groupby("project").mean()
    exp = (mid_rate * test_files).round(1)
    total = (exp * 3).sum()
    print(pd.DataFrame({"middle_rate": mid_rate.round(4), "test_files_per_date": test_files,
                        "expected_positives_per_test_date": exp}).to_string())
    print(f"expected pooled positives over 6 test dates: {total:.0f}; "
          f"2 pp of that = {0.02 * total:.1f} files")
    # bootstrap width of a recall difference, simulated: two rankings that find
    # each positive independently with prob 0.30 and 0.32
    rng = np.random.default_rng(42)
    n = int(round(total))
    widths = []
    for _ in range(200):
        a = rng.random(n) < 0.30
        b = rng.random(n) < 0.32
        idx = rng.integers(0, n, (1000, n))
        diff = b[idx].mean(1) - a[idx].mean(1)
        widths.append(np.percentile(diff, 97.5) - np.percentile(diff, 2.5))
    print(f"simulated 95% CI width for a recall difference with {n} positives "
          f"(independent rankings, worst case): about {np.mean(widths) * 100:.0f} points")


if __name__ == "__main__":
    df = load()
    for step in (step3, step4, step5, step6, step7, step8):
        step(df)
