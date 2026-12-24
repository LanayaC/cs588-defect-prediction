# CS588: the pilot (draft) method — reference branch

> **This branch is frozen and will not be merged into `main`.** It keeps the first version of the
> method (the "draft method"), its pilot results and the analyses that led to methodology v2.
> The submitted study is on `main`.

This branch is a snapshot of commit `6959599` with only this README changed. It also contains the
methodology-v2 code as it stood on that date, because the pilot scripts share modules with it
(`03_models/dev_data.py`, `04_eval/metrics.py`, `02_llm/items.py`, `02_llm/llm.py`,
`02_llm/run_qwen.py`, `01_data/eda/common.py`).

## The draft method in one paragraph

Two projects (manifoldcf and cayenne, SmartSHARK 2.2) were used, with snapshots every 1 January and
1 July and the label "a validated bug fix in the next 6 months" (`label`). A **base LightGBM** model
(200 trees, 31 leaves) on six file facts ranked the files with Equation 1. **Qwen3-8B-AWQ** read each
file's past bug-fix items and recent commit messages and answered yes/no questions. Those answers fed
two **re-scoring LightGBM models**, one per kind of history. **Ridge selectors** chose which 10% of
files to re-score, and a **swap rule** (raw, quantile or ratio) put the new score in place of the base
score. The methods compared were `none`, `random`, `A` (riskiest files), `near_line`, `B`, `C` (the
selector with the history kind chosen per file) and `placebo`. The metric was recall at 20% of lines of
code.

## What happened

- The final test (the newest 3 dates) was **opened early**, on 2026-12-15, before the method was
  frozen (`deviations_from_draft.md`, D6). The draft's win rule was not met on either project.
- Two follow-up analyses explained why. The base model overfits, the ranking formula loses large
  buggy files, the LLM has little text to read, the selector has almost nothing to learn from, and
  the test is small and noisy.
- Those findings led to **methodology v2**: 12 hand-labelled projects, `label_clean`, a smaller base
  model, rolling evaluation, one model on all files, controls for any LLM gain, and budget curves
  instead of selectors. See `IMPLEMENTED_METHODOLOGY.md` and `main`.

## Where the pilot material is

| Path | What it is |
|---|---|
| `03_models/base_model.py` | Base LightGBM, trained on the oldest dates, scores the middle dates |
| `03_models/rescore_model.py` | Re-scoring LightGBM models (six facts + 3 LLM probability sums), fixed and rolling runs |
| `03_models/selector.py` | Ridge selectors and the three swap rules; dev check on the middle dates |
| `02_llm/llm_facts.py` | The draft's per-file LLM facts (yes-counts, probability sums, keyword versions) |
| `04_eval/evaluate_base.py` | Base model on the middle dates: Equation 1, plain score, score per line, smallest first, random |
| `04_eval/final_labels.py` | Our labels for the newest 3 dates (the test opened early) |
| `04_eval/final_test.py` | The pilot final test: every method, all three swap rules, bootstrap intervals |
| `01_data/eda/` | EDA of manifoldcf and cayenne (`EDA_REPORT.md`); `06_manual_inputs.py` draws the hand-check sample |
| `hand_labels/c2_sample_ids.csv` | The frozen 160-item sample for the draft's hand check (D3) |
| `release_2026-12-15/` | Models, labelled data, LLM inputs and answers, and middle-date results of the pilot run |
| `final_dates_test/` | The pilot test: labels for the newest dates and the results |
| `analysis_2026-12-15/` | Why the method does not work yet (scripts, printed runs, a one-page PDF) |
| `analysis_2026-12-16/` | A review of every branch: `REPORT.md`, `POSITIVES.md`, and `IMPLEMENTATION_PLAN.md` (the weak points and the evidence behind every v2 change) |
| `deviations_from_draft.md` | D1–D6 and O1–O2: every change from the draft, with dates |

## Running the pilot

From the repo root, with the environment in `requirements.lock` (Python 3.13.1) and the pilot data
in `data/processed/` and `data/export/`:

```
python reproduce.py --only base-model     # 03_models/base_model.py
python reproduce.py --only eval-base      # 04_eval/evaluate_base.py
python 02_llm/llm_facts.py                # needs data/llm/answers.parquet
python 03_models/rescore_model.py
python 03_models/selector.py
python 04_eval/final_labels.py            # opens the test labels
python 04_eval/final_test.py
```

The pilot LLM run used the prompts `fix_item` v2 and `commit_message` v1. The prompt files on this
branch are the later v2 versions. To rerun the pilot LLM step exactly, check out commit `5e6a0ad`,
which is the code of `release_2026-12-15/`. Its saved answers are in
`release_2026-12-15/labelled_data/llm/answers.parquet`.

**Privacy:** `release_2026-12-15/labelled_data/llm/inputs.parquet` holds commit and issue text,
including developer e-mail addresses from public Apache mailing lists. Do not republish it outside the
team.
