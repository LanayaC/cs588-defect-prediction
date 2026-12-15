# Final dates test (opened early on 2026-12-15)

The methods were run on the newest 3 dates of each project, the closed final test, **before the method was
frozen**, at the team's request. Any change made after this run is made with these results known and must be
reported that way (`deviations_from_draft.md`, D6).

## The labels for the newest dates were made by us

The team's dataset (`data/processed/snapshots_<project>.parquet`, built from SmartSHARK 2.2 by
`01_data/build_snapshots.py`) leaves the label empty on the newest 3 dates, so that the final test stays closed.
**We labelled those dates ourselves** with `04_eval/final_labels.py`. The files are in `labels/`.

- **Rule:** the same as `build_snapshots.py`. A file is labelled 1 if a SmartSHARK validated bug-fix commit
  (`labels.validated_bugfix`, main branch, no merge) touches it, or the file it is renamed into, in the 6 months
  after the date.
- **Input:** the exported SmartSHARK tables in the team data zip (`data/export/`: commits, file_actions, files).
- **Difference from the team's build:** `build_snapshots.py` also follows renames that git detects
  (`git log -M`). The git repositories were not on our machine, so only SmartSHARK's own rename records were used.
- **Validation:** the same code was run on the oldest and middle dates, where the team's labels exist:

  | Project | Rows compared | Team positives | Ours | Both | Rows that agree |
  |---|---|---|---|---|---|
  | manifoldcf | 8,813 | 297 | 296 | 296 | 99.99% |
  | cayenne | 22,416 | 365 | 360 | 359 | 99.97% |

  So the newest-date labels may miss a few positives, from renames that only git detects.
- **Checks on the team's dataset:** all 14 data files match `01_data/data_checksums.sha256`. The snapshot check
  (`reproduce.py --only eda`) passes 38 of 38, with 1 known stale figure in the EDA report. No file failed lizard,
  has 0 lines, or appears twice on a date.

### Labelled positives per test date

| Project | Date | Files | Positives | Rate |
|---|---|---|---|---|
| manifoldcf | 2017-07-01 | 1,041 | 18 | 1.7% |
| manifoldcf | 2018-01-01 | 1,047 | 7 | 0.7% |
| manifoldcf | 2018-07-01 | 1,058 | 13 | 1.2% |
| cayenne | 2016-07-01 | 1,840 | 54 | 2.9% |
| cayenne | 2017-01-01 | 1,899 | **350** | **18.4%** |
| cayenne | 2017-07-01 | 1,999 | 18 | 0.9% |

**cayenne 2017-01-01 is unusual.** The EDA expected about 17 positives per test date. Three commits that
SmartSHARK marks as validated bug fixes touch 198, 119 and 65 files: "Global Modeler update and bug fixing",
CAY-2077 and CAY-2210. They are tangled commits: a fix mixed with other work. Across both projects only 4
validated fix commits touch 50 or more files; the fourth is in the training dates (cayenne, 2013, 56 files). The
label rule was kept as it is, and results are also shown without this date.

## What was run

`04_eval/final_test.py`:
- **Models:**
  - base and re-scoring models trained on all oldest and middle dates;
  - selectors as fit on the middle dates (`release_2026-12-15/models/selectors/`).
- **Budget:** 10% of each date's files, capped at the files with recent commits (57 to 200 LLM calls per date).
- **Methods:**
  - `none`: no LLM, base scores only;
  - `random`: random files, 20 repeats;
  - `A`: the riskiest files, recent commits;
  - `near_line`: the files closest to the 20% line, recent commits;
  - `B`: the selector's files, recent commits;
  - `C`: the selector's files, history kind chosen per file;
  - `placebo`: C with the LLM facts shuffled between files, 20 shuffles;
  - `all_commit`: every file with recent commits re-scored (reference only, larger budget).
- **Swap rules:** all three (raw, quantile, ratio).
- **Metric:** recall at 20% LOC (Eq. 1 order), per date and pooled over the 3 dates.
- **Intervals:** 95% paired bootstrap, resampling files within each date, 1,000 repeats.

## Results

Pooled recall at 20% LOC, quantile rule (all rules: `results/final_test_pooled.csv`):

| Project | Positives | none | random | A | B | C | placebo |
|---|---|---|---|---|---|---|---|
| manifoldcf | 38 | 0.263 | 0.171 | 0.158 | 0.158 | 0.237 | 0.288 |
| cayenne | 422 | 0.206 | 0.200 | 0.204 | 0.206 | 0.201 | 0.196 |
| cayenne without 2017-01-01 | 72 | 0.208 | 0.217 | 0.250 | 0.208 | 0.222 | 0.229 |

- **C − A:** manifoldcf +0.079 [−0.033, +0.156]; cayenne −0.002 [−0.027, +0.030].
- **C − placebo:** manifoldcf −0.051 [−0.094, +0.049]; cayenne +0.005 [−0.008, +0.017].
- **The draft's win rule is not met** in either project under any rule. The rule asks for C to beat A and the
  placebo by 2 points or more, with the interval above 0.
  - On manifoldcf, C beats A, but the placebo does as well, and re-scoring with recent commits (A, B) drops
    below no LLM.
  - On cayenne all methods are within about 1 point of each other.

## Files

| Path | What it is |
|---|---|
| `labels/final_labels_<project>.parquet` | Our labels for the newest 3 dates: project, date, path, file_id, label |
| `results/final_test_per_date.csv` | Every method and rule per test date: files, positives, budget, found, recall, AP |
| `results/final_test_pooled.csv` | Recall pooled over the 3 test dates |
| `results/final_test_differences.csv` | Pooled differences (C−A, C−placebo, B−A, C−B, C−none, A−none) with 95% intervals |
| `SHA256SUMS` | Hashes of these files under the paths where the scripts write them |

## How to replicate

Follow `release_2026-12-15/README.md`, steps 1 to 5. Then, from the repo root:
```
.venv/bin/python 04_eval/final_labels.py     # labels, plus the agreement check on oldest and middle dates
.venv/bin/python 04_eval/final_test.py       # about 4 minutes on a laptop CPU
sha256sum -c final_dates_test/SHA256SUMS
```
