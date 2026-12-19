# Data provenance

## Source
- **SmartSHARK 2.2, small version** (MongoDB dump): DOI
  [10.25625/MLODEH](https://doi.org/10.25625/MLODEH) (GRO.data, file id 35641); release page
  https://smartshark.github.io/dbreleases/.
- **File:** `smartshark_2_2_small.agz`, 39,040,934,197 bytes,
  **MD5 `3603ff0ad49ce74517c149c3f6dffcaa`** (published value). `python reproduce.py --from-dump`
  checks it before restoring.
- **Restore:** MongoDB 4.4.29 with MongoDB database tools 100.9.5 (`01_data/mongo.sh`).
- **Projects:** manifoldcf and cayenne. Their git repositories come from the dump itself
  (GridFS collection `repository_data`, `01_data/extract_repos.py`). Nothing else is downloaded.

## Derived data (what every later step reads)
- Built with `01_data/extract_repos.py`, `build_snapshots.py` and `export_tables.py --csv` at
  commit `e863e1963de2ab59c5f8475ba6fa2d3f023edca6` (branch data-analysis, 2026-11-27). These
  scripts have not changed since.
- All parquet files were written by pyarrow 26.0.1 (`created_by` in the file metadata), the
  version in `requirements.lock`.
- Shared with the team as a dated zip on the team Google Drive. Data is never in git.
- **Checksums:** SHA-256 of all 14 files in `01_data/data_checksums.sha256`. Check with
  `python 01_data/checksums.py --check`.

| File | Rows | Bytes |
|---|---:|---:|
| data/export/comments.parquet | 14,003 | 3,005,795 |
| data/export/commits.parquet | 12,555 | 1,629,673 |
| data/export/file_actions.parquet | 191,503 | 1,546,661 |
| data/export/files.parquet | 45,313 | 1,262,322 |
| data/export/issue_events.parquet | 963 | 507,957 |
| data/export/issues.parquet | 4,037 | 1,791,901 |
| data/processed/snapshots_cayenne.parquet | 28,154 | 867,093 |
| data/processed/snapshots_manifoldcf.parquet | 11,959 | 305,919 |

The `.csv` files in `data/export/` are copies of the same tables, for teammates.

## Other pinned inputs
- **Tokenizer and chat template:** Qwen/Qwen3-8B-AWQ at revision
  `4da05a8edb55c6046cce958586c33b61da07bb79`. `python reproduce.py --only tokenizer` downloads
  them into `data/tokenizer/`; their SHA-256 values are in `02_llm/llm_config.json`.
- **Hand-label sample (C2):** `hand_labels/c2_sample_ids.csv`, committed (ids only, seed 42).

## Rebuilding from the dump
Parquet bytes can differ when rebuilt with other library versions or on another OS. The
checksums identify the exact files the study used. If a rebuild gives different checksums,
compare the tables' contents before using them.
