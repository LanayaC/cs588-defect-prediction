# Hand-labelled defect data: SmartSHARK 2.2, 21 projects

1. **What:** one row per (project, prediction date, production Java file), for budget-aware file-level defect prediction (CS588). Dates are 1 January and 1 July.
2. **Files:** `parquet/` and `csv/` hold the same rows, one file per project. The columns are in `DATA_COLUMNS.md`, the rules in `DATA_RULES.md`, the counts in `DATA_SUMMARY.md` and the known problems in `KNOWN_LIMITS.md`.
3. **Use `label_clean`:** 1 if a validated bug-fix commit in the next 6 months changed the file in at least one hand-labelled bug-fix line (package and import lines do not count).
4. **`label`** is the looser rule: any change by a bug-fix commit. Keep it only for comparison.
5. **Projects for the method (12):** ant-ivy, commons-math, wss4j, commons-configuration, commons-vfs, opennlp, commons-compress, parquet-mr, giraph, commons-jcs, commons-net and santuario-java. Three of them are thin on the training side: santuario-java has only 15 clean-buggy rows in its 16 oldest dates, and giraph and parquet-mr have only 4 and 2 oldest dates.
6. **Data only:** the other 7 hand-labelled projects (commons-bcel, commons-collections, commons-io, gora, commons-scxml, commons-validator, commons-digester) have too few clean-buggy files for the method. manifoldcf and cayenne have no hand labels (`label_clean` is always 0); they are kept to compare on the old `label`.
7. **Dates:** `oldest` and `middle` dates (column `group_name`) have labels. The 3 `newest` dates of each project are the closed final test, so their labels are empty.
8. **Unchecked rows:** where `label_clean_checked` is False (59 rows in the 19 projects), the file is buggy under `label`, but its 0 under `label_clean` was never checked by hand.
9. **Quick start:** `python example.py` loads commons-math and counts its buggy files under both labels.
10. **Built** on 2026-12-17 by `01_data/build_snapshots.py` (branch `hand-labelled-data`). `SHA256SUMS.txt` holds a checksum for every file.
