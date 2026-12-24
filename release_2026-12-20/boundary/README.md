# Boundary strategy (RQ3, deviation V20)

`boundary.py` lets Qwen read the files nearest the 20% inspection cutoff of the base ranking. It imports `04_eval/budget.py` unchanged, so top and random stay the same. The results are in [development_results.md](../development_results.md), and the full tables are in `../results/`.

Run from the repository root, with the packages of `requirements.lock`:

```
python -m pytest release_2026-12-20/boundary/test_boundary.py
python release_2026-12-20/boundary/boundary.py --data DATA_DIR --out OUT_DIR
python release_2026-12-20/boundary/boundary.py --data DATA_DIR --out OUT_DIR --label label
```

| Option | Meaning | Default |
|---|---|---|
| `--data` | Folder with `processed/snapshots_<project>.parquet` and `llm/history_facts.parquet` (written by `02_llm/history_facts.py`) | `data/` |
| `--out` | Output folder; the tables go to `budget_history/` inside it | `outputs/study/` |
| `--label` | `label_clean` or `label` | `label_clean` |

The tests use made-up data and need no snapshots. The script reads development dates only and needs no GPU. Its output holds averages and one row per project and date, never files.
