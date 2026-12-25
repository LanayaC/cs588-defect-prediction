# release_2026-12-22: the final test

22 December 2026 · 12 method projects · newest 3 dates, opened once · deviation V26

**Result:** no win for RQ2. On `label_clean`, `history:llm` scores 0.394 against `base` 0.300 at 20% of lines (+0.094,
interval −0.001 to +0.191). It does not beat the `counts` and `nonllm` controls or past fixes, and the `rounded`
control scores higher (0.463). Full write-up: [test_results.md](test_results.md).

## What was run

- **When and at which commit:** 2026-12-22, 23:17 to 23:39 (`results/test/run_log.csv`), at `6959599` plus changes that
  were uncommitted at the time. Those changes are the local llama.cpp backend (now in `02_llm/`) and exploratory
  base-model work that is not part of the study; they are kept on the local branch `base-blend-past-fixes`.
- **Settings:** `study_settings.py`, unchanged (small LightGBM + Equation 1, per-project training on all development
  dates, history arm, win rule 0.02, 100 retrained shuffles).
- **LLM answers (V26):** Qwen3-8B rerun locally through llama.cpp `llama-server` b13628 with the official Q4_K_M GGUF
  (`02_llm/llm_config_local.json`), not vLLM with AWQ. The same 14,491 inputs, prompts, schemas and greedy decoding.
  ```
  .venv/Scripts/python.exe 02_llm/run_openrouter.py --config 02_llm/llm_config_local.json
  .venv/Scripts/python.exe 02_llm/history_facts.py
  ```
- **Test labels:** `01_data/build_snapshots.py --open-test` on the 12 method projects; the rebuilt development rows
  are identical to the earlier snapshot files.
- **Evaluation:** `04_eval/evaluate_final.py` (Phase 7, RUNNING.md), and, first, `04_eval/arm_controls.py` on the
  development dates with the same answers.

## Files

| Path | What |
|---|---|
| [test_results.md](test_results.md) | The write-up: RQ1, RQ2 (with every metric) and RQ3 on the test |
| `results/test/summary_<label>.csv` | Every method on the test: recall at 10/20/30%, Popt, AP, files read, the interval against `base` |
| `results/test/per_date_<label>.csv`, `per_project_<label>.csv` | The same per project-date and per project |
| `results/test/primary_<label>.json` | The primary comparison: `llm` − `base`, the controls, past fixes, the shuffle share |
| `results/test/shuffles_<label>.csv` | The 100 retrained shuffles |
| `results/test/budget_curve_*`, `budget_summary_*` | RQ3: top against random picking at 5–100% |
| `results/test/attribution_*` | Each control row against `llm` as the reference (the interval is control − `llm`) |
| `results/test/summary_<label>_no_dominant.csv` | Without the 12 dates where one fix commit makes up over half the bug-fix files |
| `results/test/run_log.csv` | Start and end of the single test run |
| `results/dev/` | Phase 5 rerun on the development dates (`label_clean`) with the local answers: summary, per date, shuffles, verdict (FAIL: `llm` 0.286 against `base` 0.287) and each LLM fact's AUC within the same item count |

Tables only: no LLM inputs or answers and no per-file labels (the inputs contain developer e-mail addresses).
`SHA256SUMS` lists every file; check with `sha256sum -c SHA256SUMS` from this folder.
