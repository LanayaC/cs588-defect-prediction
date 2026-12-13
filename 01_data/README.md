# 01_data - Data preparation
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
