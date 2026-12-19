# 01_data - Data preparation

## This branch: `hand-labelled-data`
Builds the snapshot data for the 19 SmartSHARK projects that have hand-validated bug-fix lines,
plus manifoldcf and cayenne. The method runs on 12 of them; see `release_files/README.md`.

What changed from İlayda's version (`data-analysis` branch):
- **Clean label:** new `label_clean` and `label_clean_checked` columns. A fix counts only where it has a
  hand-labelled bug-fix line, and `package`/`import` lines do not count (rule 2). `label` is unchanged.
- **Rule 1:** each date's files come from the mainline (first-parent history) at 00:00 UTC, never from a
  side branch.
- **Rule 3:** the production filter also drops sandbox, experimental, proposal, user-guide, template,
  test-data, generated and vendor/stub folders, plus generated code found by its header.
- **Build fixes:** main branches for the 19 projects; MongoDB port set by `SMARTSHARK_MONGO_PORT` (27018 for
  the local 4.4 restore); deterministic `group` tie-break; no crash on a date with no history yet; every
  count written to `data/processed/build_log_<project>.json` and `build_log_<project>_dates.csv`.

Where things are:
| What | Where |
|---|---|
| The rules in plain English, with their effect per project | [DATA_RULES.md](DATA_RULES.md) |
| The rules in code | `build_snapshots.py` (rules 1 and 2), `eda/common.py` (rule 3) |
| Columns, summary per project, known limits | [DATA_COLUMNS.md](DATA_COLUMNS.md), [DATA_SUMMARY.md](DATA_SUMMARY.md), [KNOWN_LIMITS.md](KNOWN_LIMITS.md) |
| Checks (rebuild vs. test build, second rebuild, independent recount, samples) | `checks/`, results in `checks/output/` |
| Hand-over folder and zip for the team Drive (git-ignored) | `make_release.py` → `release_hand_labelled/` |
| Checksums of the built data | `hand_labelled_checksums.sha256` |

Rebuild: `SMARTSHARK_MONGO_PORT=27018 .venv/Scripts/python.exe 01_data/build_snapshots.py <project ...>`
(name the projects; with no arguments it builds only manifoldcf and cayenne). It takes about 15 minutes for all 21.

---
Will hold the scripts that turn SmartSHARK 2.2 into CSV tables:
snapshots (1 Jan / 1 Jul), labels (validated bug fix in the next 6 months),
and the 6 basic facts per file (defined in the paper).
Data is not stored here. Teammates get the exported CSVs as a dated zip
on Google Drive.

## Local setup (Windows, Git Bash)
- Python: the project `.venv` (Python 3.13).
- Portable MongoDB 4.4.29 + database tools 100.9.5, unzipped into `data/mongodb/`
  (git-ignored, no admin rights or Windows service needed).
- SmartSHARK 2.2 small backup in `data/raw/smartshark_2_2_small.agz` (39 GB,
  https://doi.org/10.25625/MLODEH).
- `bash 01_data/mongo.sh start|stop|status|restore` starts, stops, checks, or
  restores the database into `data/db/` (about 65 GB).
- MongoDB is only an intermediate step. Everything needed is exported to
  CSV/Parquet, and all later work reads those files.
- Install the packages with `.venv/Scripts/python.exe -m pip install -r requirements.txt`.

## Scripts
| Script | Output (all git-ignored) |
|---|---|
| `extract_repos.py` | git repos from the release into `data/repos/<p>/<p>` |
| `build_snapshots.py` | `data/processed/snapshots_<p>.parquet`: one row per (date, production Java file) with the six facts, the case (Table 3), the LLM item lists, and the label (empty on the final-test dates) |
| `export_tables.py --csv` | `data/export/`: commits, file_actions, files, issues, comments, issue_events (46 MB for 2 projects; for the team Drive zip) |
| `eda/` | EDA steps 0-9; findings and decisions in [eda/EDA_REPORT.md](eda/EDA_REPORT.md) |
| `checksums.py --check` | compares every file in `data/export/` and `data/processed/` with `data_checksums.sha256` (committed). Source, dump MD5 and build commit: [PROVENANCE.md](PROVENANCE.md) |

Projects: manifoldcf and cayenne (backups: tika and nutch); see the EDA report.

Status: data prepared, first EDA pass done.
