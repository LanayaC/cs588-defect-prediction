"""Check data/processed/snapshots_<project>.parquet against the figures in EDA_REPORT.md
(rows, columns, dates, label rates on oldest/middle dates).

The final test stays closed: `label` is read only for oldest/middle rows (pyarrow row
filter at read time). For newest rows the script only counts non-empty labels, as
test_eda.py does; it never computes a sum or rate there.

Output: printed tables + outputs/eda/07_check_snapshots.csv. Exit code 1 if any check
does not match the report, apart from the explained differences listed in KNOWN.
Usage: .venv/Scripts/python.exe 01_data/eda/07_check_snapshots.py
"""
import sys

import pandas as pd
import pyarrow.parquet as pq

from common import OUT, PROJECTS, REPO

PROCESSED = REPO / "data" / "processed"
TRAIN = [("group_name", "in", ["oldest", "middle"])]

# column order produced by build_snapshots.py (snapshot() + 3 columns inserted at front)
EXPECTED_COLS = ["project", "date", "group_name", "path", "blob", "file_id", "unmapped",
                 "loc", "methods", "max_ccn", "physical_lines", "lizard_failed", "n_ids",
                 "group", "llm_fix_commits", "llm_recent_commits", "changes_12m",
                 "authors_12m", "past_fixes", "first_commit", "is_new", "case", "label",
                 "snapshot_commit"]
SIX_FACTS = ["loc", "methods", "max_ccn", "changes_12m", "authors_12m", "past_fixes"]

# figures from EDA_REPORT.md (first full pass, 2026-11-26)
REPORT = {
    "manifoldcf": dict(n=(6, 4, 3),
                       ranges={"oldest": ("2012-07-01", "2015-01-01"),
                               "middle": ("2015-07-01", "2017-01-01"),
                               "newest": ("2017-07-01", "2018-07-01")},
                       rate={"oldest": (2.6, 8.1), "middle": (0.9, 1.6)},
                       pos_middle=(9, 16), base=0.034, exp_test=14),
    "cayenne": dict(n=(8, 6, 3),
                    ranges={"oldest": ("2009-07-01", "2013-01-01"),
                            "middle": ("2013-07-01", "2016-01-01"),
                            "newest": ("2016-07-01", "2017-07-01")},
                    rate={"oldest": (1.1, 4.7), "middle": (0.3, 1.8)},
                    pos_middle=(5, 29), base=0.016, exp_test=17),
}

# Differences already reported and explained (project, check, parquet value): shown as KNOWN,
# not counted as mismatches. Any other difference still fails the check.
KNOWN = {
    ("manifoldcf", "label rate range on oldest dates (4.1)", "3.9-8.1%"):
        "report says 2.6%; the parquet's lowest oldest-date rate is 3.9% (2014-01-01); "
        "found 2026-12-13, the report figure looks stale",
}

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 30)
results = []


def check(project, what, expected, found, ok):
    status = "OK" if ok else ("KNOWN" if (project, what, str(found)) in KNOWN else "MISMATCH")
    results.append((project, what, str(expected), str(found), status))


def check_project(p):
    """Run all checks for one project; return its expected positives per test date."""
    f = PROCESSED / f"snapshots_{p}.parquet"
    r = REPORT[p]
    print(f"\n{'=' * 30} {p} {'=' * 30}")

    # ---- columns (schema only) ----
    schema = pq.read_schema(f)
    cols = schema.names
    print(f"{len(cols)} columns:")
    for fld in schema:
        print(f"  {fld.name:20s} {fld.type}")
    check(p, "columns = build_snapshots.py output (names + order)", f"{len(EXPECTED_COLS)} cols",
          f"{len(cols)} cols", cols == EXPECTED_COLS)
    if cols != EXPECTED_COLS:
        print("  missing:", sorted(set(EXPECTED_COLS) - set(cols)),
              " extra:", sorted(set(cols) - set(EXPECTED_COLS)))
    check(p, "six facts present", "all 6", [c for c in SIX_FACTS if c in cols],
          all(c in cols for c in SIX_FACTS))

    # ---- everything except label, all dates ----
    df = pd.read_parquet(f, columns=[c for c in cols if c != "label"])
    print(f"\nrows: {len(df):,}")
    check(p, "single project in file", p, sorted(df.project.unique()), list(df.project.unique()) == [p])
    nulls = df.isna().sum()
    print("empty values per column (label not read here):", dict(nulls[nulls > 0]) or "none")
    dup = int(df.duplicated(["date", "file_id"]).sum())
    dup_path = int(df.duplicated(["date", "path"]).sum())
    check(p, "no duplicate (date, file_id) / (date, path)", "0 / 0", f"{dup} / {dup_path}",
          dup == 0 and dup_path == 0)
    n_fail, n_zero = int(df.lizard_failed.sum()), int((df["loc"] <= 0).sum())
    check(p, "no lizard failures, no zero-LOC files (4.2)", "0 / 0", f"{n_fail} / {n_zero}",
          n_fail == 0 and n_zero == 0)

    # ---- dates ----
    per_date = (df.groupby(["group_name", "date"]).size().rename("files").reset_index()
                  .sort_values("date").reset_index(drop=True))
    print("\nfiles per date (all dates; counts only):")
    print(per_date.to_string(index=False))
    dates = per_date.date
    one_group = df.groupby("date").group_name.nunique().max() == 1
    in_order = per_date.group_name.map({"oldest": 0, "middle": 1, "newest": 2}).is_monotonic_increasing
    half_years = all(b == a + pd.DateOffset(months=6) for a, b in zip(dates[:-1], dates[1:]))
    starts_ok = all(d.day == 1 and d.month in (1, 7) for d in dates)
    ok = bool(one_group and in_order and half_years and starts_ok)
    check(p, "dates: 1 Jan/1 Jul, consecutive, one group each, groups in time order", True, ok, ok)
    n_found = tuple(int((per_date.group_name == g).sum()) for g in ("oldest", "middle", "newest"))
    check(p, "number of dates oldest/middle/newest (sec. 1, Table 2)", f"{sum(r['n'])} {r['n']}",
          f"{sum(n_found)} {n_found}", n_found == r["n"])
    for g, (a, b) in r["ranges"].items():
        d = per_date[per_date.group_name == g].date
        found = (str(d.min().date()), str(d.max().date())) if len(d) else None
        check(p, f"Table 2 {g} range", f"{a} - {b}", f"{found[0]} - {found[1]}" if found else None,
              found == (a, b))
    test_files = per_date[per_date.group_name == "newest"].files
    if p == "manifoldcf":
        check(p, "test dates have > 1,000 files (4.3)", "> 1000 each", list(test_files),
              bool((test_files > 1000).all()))

    # ---- final test closed: count non-empty labels on newest rows, nothing else ----
    t_new = pq.read_table(f, columns=["label"], filters=[("group_name", "==", "newest")])
    present = t_new.num_rows - t_new.column("label").null_count
    check(p, "final test closed: non-empty labels on newest rows", 0, present, present == 0)

    # ---- labels, oldest + middle only ----
    lab = pd.read_parquet(f, columns=["date", "group_name", "label", "is_new"], filters=TRAIN)
    assert set(lab.group_name) <= {"oldest", "middle"}
    check(p, "labels complete on oldest+middle rows", "0 empty", f"{int(lab.label.isna().sum())} empty",
          bool(lab.label.notna().all()))
    lab["label"] = lab.label.astype(int)
    lab["pos_new"] = lab.label * lab.is_new
    per = (lab.groupby(["group_name", "date"])
              .agg(files=("label", "size"), positives=("label", "sum"), pos_new=("pos_new", "sum"))
              .reset_index().sort_values("date").reset_index(drop=True))
    rate = 100 * per.positives / per.files            # unrounded; round once, below
    per["rate_%"] = rate.round(2)
    print("\nlabels per date (oldest + middle only):")
    print(per.to_string(index=False))

    for g in ("oldest", "middle"):
        s = rate[per.group_name == g]
        lo, hi = round(float(s.min()), 1), round(float(s.max()), 1)
        a, b = r["rate"][g]
        check(p, f"label rate range on {g} dates (4.1)", f"{a}-{b}%", f"{lo}-{hi}%", (lo, hi) == (a, b))
    s = per[per.group_name == "middle"]
    pos = (int(s.positives.min()), int(s.positives.max()))
    check(p, "positives per middle date (4.1)", f"{r['pos_middle'][0]}-{r['pos_middle'][1]}",
          f"{pos[0]}-{pos[1]}", pos == r["pos_middle"])
    base = round(float(lab.label.mean()), 3)
    check(p, "base rate, oldest+middle file-dates (4.1)", r["base"], base, base == r["base"])
    if p == "cayenne":
        row = per[per.date == pd.Timestamp("2010-01-01")]
        found = int(row.positives.iloc[0]) if len(row) else None
        check(p, "positives on 2010-01-01 (D3)", 41, found, found == 41)
        row = per[per.date == pd.Timestamp("2015-01-01")]
        found = f"{int(row.pos_new.iloc[0])} of {int(row.positives.iloc[0])}" if len(row) else None
        check(p, "new-file positives on 2015-01-01 (4.1)", "17 of 29", found, found == "17 of 29")

    # 4.6: middle-date rate x mean files per test date (uses test file COUNTS only)
    exp = float(lab[lab.group_name == "middle"].label.mean() * test_files.mean())
    check(p, "expected positives per test date = middle rate x test files (4.6)",
          f"about {r['exp_test']}", round(exp, 1), round(exp) == r["exp_test"])
    return exp


def main():
    pooled = sum(3 * check_project(p) for p in PROJECTS)
    check("both", "expected positives pooled over 6 test dates (4.6)", "about 94", round(pooled, 1),
          abs(pooled - 94) < 1.5)

    out = pd.DataFrame(results, columns=["project", "check", "report", "parquet", "result"])
    out.to_csv(OUT / "07_check_snapshots.csv", index=False)
    print(f"\n{'=' * 30} comparison with EDA_REPORT.md {'=' * 30}")
    print(out.to_string(index=False))
    n_bad = int((out.result == "MISMATCH").sum())
    for (p, what, found), why in KNOWN.items():
        print(f"KNOWN  {p}: {what}: parquet {found}. {why}")
    print(f"\n{n_bad} mismatches out of {len(out)} checks ({int((out.result == 'KNOWN').sum())} known)")
    return 1 if n_bad else 0


if __name__ == "__main__":
    sys.exit(main())
