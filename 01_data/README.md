# 01_data: data preparation

Turns the SmartSHARK 2.2 dump into the tables every later step reads.
- **Snapshots:** one row per (project, prediction date, production Java file), on 1 January and 1 July. Each row holds the six file facts, the LLM item lists and the labels. The labels stay empty on the newest 3 dates, which are the final test.
- **Export tables:** commits, file actions, files, issues, comments and issue events, from which the LLM inputs are built.

The build covers the 19 SmartSHARK projects with hand-validated bug-fix lines, plus manifoldcf and cayenne. The study uses 12 of them, with manifoldcf and cayenne as the pilot ([release_files/README.md](release_files/README.md)).

## The rules
- **`label_clean`** (the study's label): a fix counts only where it changed a hand-labelled bug-fix line of the file, and `package`/`import` lines do not count. `label` (any change by a fix commit) is kept for comparison, and `label_clean_checked` marks rows whose 0 was never checked by hand.
- **Mainline only:** each date's files come from the mainline (first-parent history) at 00:00 UTC, never from a side branch.
- **Production filter:** test code is dropped, and so are sandbox, experimental, proposal, user-guide, template, test-data, generated and vendor/stub folders, plus generated code found by its header.
- **Fix-commit columns:** `label_fix_commits` and `label_clean_fix_commits` list the fix commits behind each positive, for the commit-level intervals.
- **`--open-test`** (final test only) also labels the newest 3 dates and writes them to a separate file, `test_labels_<project>.parquet`.

| What | Where |
|---|---|
| The rules in plain English, with their effect per project | [DATA_RULES.md](DATA_RULES.md) |
| The rules in code | `build_snapshots.py`, `eda/common.py` (the production filter) |
| Columns, summary per project, known limits | [DATA_COLUMNS.md](DATA_COLUMNS.md), [DATA_SUMMARY.md](DATA_SUMMARY.md), [KNOWN_LIMITS.md](KNOWN_LIMITS.md) |
| Source, dump MD5 and build details | [PROVENANCE.md](PROVENANCE.md) |
| Checks of the build (rebuild against the earlier build, second rebuild, independent recount, samples) | `checks/`, results in `checks/output/` |
| EDA of the pilot projects (made for the draft method) | [eda/EDA_REPORT.md](eda/EDA_REPORT.md) |

## Scripts

| Script | Output (all git-ignored) |
|---|---|
| `extract_repos.py <project ...>` | git repositories from the dump into `data/repos/<p>/<p>` |
| `build_snapshots.py <project ...>` | `data/processed/snapshots_<p>.parquet`, and every count in `build_log_<p>.json` and `build_log_<p>_dates.csv` |
| `export_tables.py --csv [project ...]` | `data/export/`: commits, file_actions, files, issues, comments, issue_events (parquet, and csv copies) |
| `checks/project_checks.py` | per-project tables of the 12 method projects (dates, files, positives, clumps); Phase 1 in [../RUNNING.md](../RUNNING.md) |
| `checks/line_label_coverage.py` | the share of fix commits with hand line labels, per project and year (needs MongoDB) |
| `make_release.py` | a release folder and zip of the snapshots (`release_hand_labelled/`) |
| `checksums.py --check` / `--write` | compares the data files with `data_checksums.sha256`, or records them |
| `eda/` | EDA steps 0–5 and 7 on the pilot projects; `common.py` holds the project lists and the date split |

Name the projects when you run `extract_repos.py` or `build_snapshots.py`: with no arguments they build only the pilot. `reproduce.py --from-dump` names all 14. Building all 21 projects takes about 15 minutes.

## The two checksum files
- **`data_checksums.sha256`** is what the `data` stage checks (`checksums.py --check`). It covers the pilot's export tables, the snapshots of the 14 study projects (12 method projects and the pilot) and the build logs of the 12 method projects.
- **`hand_labelled_checksums.sha256`** records the hand-labelled build of 2026-12-17: the snapshots and build logs of all 21 projects. It is a record only; no script reads it.

## Local setup for the build
- **MongoDB:** portable MongoDB 4.4.29 and database tools 100.9.5, unzipped into `data/mongodb/` (git-ignored; no admin rights or service needed).
- **Dump:** the SmartSHARK 2.2 small dump in `data/raw/smartshark_2_2_small.agz` (39 GB, https://doi.org/10.25625/MLODEH).
- **`bash 01_data/mongo.sh start|stop|status|restore`** starts, stops, checks, or restores the database into `data/db/` (about 65 GB).
  - The default port is 27017; set `SMARTSHARK_MONGO_PORT=27018` to read a second, local 4.4 restore.
  - MongoDB is only an intermediate step: everything later reads the exported parquet files.
