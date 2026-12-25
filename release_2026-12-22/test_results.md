# Test results (Phase 7), 22 December 2026

The test was opened and run once on 2026-12-22 (`results/test/run_log.csv`: started 23:17, finished 23:39, at commit
`6959599` plus changes that were uncommitted at the time; they are kept on the local branch `base-blend-past-fixes`).
Qwen3-8B was rerun locally through llama.cpp with a 4-bit GGUF, not through vLLM with AWQ (deviation V26).

**Verdict for RQ2: no win on either label.** On `label_clean`, `history:llm` finds 0.094 more bug-fix files than
`base`. That is well above the 2-point margin, but the interval's lower end is −0.0006, just below 0. On `label` the
gain is +0.050, with the interval from −0.007. Neither beats the `counts` or `nonllm` controls or past fixes. So none
of the claims in V22 can be made.

## Setup

- **Settings:** `study_settings.py`, unchanged: `small` LightGBM + Equation 1, per-project training on all
  development dates, history arm, win rule 0.02 with the interval above 0, 100 retrained shuffles.
- **Test dates:** each of the 12 method projects' newest 3 dates (between 2016-07-01 and 2018-07-01).
  - 36 project-dates and 16,732 file-dates in all.
  - `label_clean`: 147 bug-fix files. 29 of the 36 project-dates have at least one; the other 7 have none and
    cannot be scored for recall.
  - `label`: 30 project-dates with a bug-fix file, 156 bug-fix files.
  - Per project, from 1 bug-fix file (santuario-java) to 25 (opennlp). On a date with 4 bug-fix files, one more
    file found moves recall by 0.25.
- **Training rows:** the 12 test models were trained on 66,485 file-dates with 1,780 bug-fix files.
- **LLM answers:** 14,491 of 14,491, rebuilt locally. JSON parsed 100%, no answer cut off.
- **Phase 5 rerun on the development dates with these answers** (`results/dev/`): FAIL, as with the 20 December
  answers.
  - `llm` 0.286 against `base` 0.287 and `past_fixes` 0.313. With the vLLM answers it was 0.285.
  - No retrained shuffle reached `llm`.

## RQ1: can LightGBM beat simple rules? (test, `label_clean`)

| Row | Recall@20% | Popt | vs `base` (95%, commit-level) |
|---|---:|---:|---|
| `changes_12m` | 0.364 | **0.633** | +0.059 (−0.084, +0.194) |
| `past_fixes` | 0.325 | 0.571 | +0.023 (−0.082, +0.136) |
| `past_fixes_per_line` | 0.307 | 0.575 | +0.007 (−0.128, +0.128) |
| **`base`** (`small/eq1`) | **0.300** | 0.574 | |
| `draft` (the draft's model) | 0.287 | 0.537 | −0.013 (−0.132, +0.100) |
| `largest_first` | 0.264 | 0.554 | −0.036 (−0.105, +0.038) |
| `changes_12m_per_line` | 0.247 | 0.601 | −0.050 (−0.208, +0.093) |
| `random` | 0.193 | 0.487 | −0.106 (−0.211, −0.013) |
| `smallest_first` | 0.173 | 0.446 | −0.127 (−0.258, −0.010) |

As on the development dates: the base model clearly beats random and smallest first, but not the change and
past-fix rankings. Changes in the last 12 months and past fixes are ahead on test, without a clear interval.

## RQ2: does reading file history help? (`label_clean`)

| Row | Recall@20% | Files read | vs `base` (95%, commit-level) |
|---|---:|---:|---|
| `history:llm` | **0.394** | 22.6 | **+0.094 (−0.001, +0.191)** |
| `history:rounded` (control) | 0.463 | 24.7 | +0.163 (+0.088, +0.240) |
| `changes_12m` | 0.364 | 38.1 | +0.059 (−0.084, +0.194) |
| `history:nonllm` (control) | 0.348 | 24.9 | +0.048 (−0.006, +0.119) |
| `past_fixes` | 0.325 | 29.0 | +0.023 (−0.082, +0.136) |
| `base` (`small/eq1`) | 0.300 | 23.4 | |
| `history:counts` (control) | 0.300 | 23.4 | 0.000 |
| `history:random3` (control) | 0.284 | 22.3 | −0.016 (−0.062, +0.004) |

- **Shuffles:** 3 of the 100 retrained shuffles (3%) reach `llm` (rule: under 5%).
- **Controls:** `llm` beats `random3`, but not `counts` or `nonllm`.
- **Past fixes:** `llm` minus past fixes is +0.071 (−0.060, +0.209), so `llm` is not clearly ahead.
- **`rounded` scores above `llm`.** It uses the same LLM facts rounded to two decimals, and its interval against
  `base` excludes 0. Rounding cannot add information. So small changes in the LLM facts move the LightGBM splits a
  lot, and at least part of the `llm` row's gain is unstable.
- **`counts` equals `base` everywhere:** the trees never split on the two item counts. Any difference between
  `llm` and `base` comes from the 10 LLM columns.
- **One commit dominates some dates:** on 12 of the 36 test dates, one fix commit makes up more than half of the
  bug-fix files. `results/test/summary_label_clean_no_dominant.csv` gives the results without those dates.

### Every metric, `llm` minus `base`

Script: `analysis_2026-12-23/all_metrics.py`, run on `results/{dev,test}/per_date_label_clean.csv`. The 95% bootstrap
resamples project-dates (5,000 draws, seed 0), so its recall@20% interval differs from the official commit-level one
above. There is no correction for testing 7 metrics, and every Wilcoxon p-value is 0.07 or higher. "Better / worse"
counts project-dates; for clean files before the first bug-fix file, fewer is better.

| Metric | Development (88 project-dates) | Better / worse | Test (29) | Better / worse |
|---|---|---:|---|---:|
| Recall@10% | **−0.034** (−0.073, −0.002) | 14 / 19 | −0.042 (−0.172, +0.080) | 5 / 5 |
| Recall@20% | −0.001 (−0.040, +0.040) | 17 / 19 | +0.094 (−0.038, +0.240) | 8 / 3 |
| Recall@30% | +0.023 (−0.016, +0.064) | 23 / 18 | **+0.116** (+0.014, +0.245) | 9 / 2 |
| Popt | +0.007 (−0.009, +0.023) | 40 / 47 | **+0.035** (+0.005, +0.071) | 19 / 10 |
| Average precision | **−0.026** (−0.048, −0.005) | 39 / 48 | +0.001 (−0.045, +0.041) | 16 / 12 |
| Clean files before the first | −0.2 (−3.9, +3.4) | 32 / 43 | −8.8 (−31.1, +6.5) | 13 / 8 |
| Fix commits found at 20% | −0.014 (−0.062, +0.035) | 16 / 21 | +0.087 (−0.054, +0.236) | 8 / 5 |

- **Development:** the LLM columns rearrange the ranking without improving it. The very top gets slightly worse
  (recall@10%, average precision), the deeper part slightly better, and overall (Popt) it is flat.
- **Test:** the gain is in the middle and deeper part of the list (recall@30%, Popt), not at the top. On Popt,
  `changes_12m` alone (0.633) is ahead of `llm` (0.610), and `rounded` ties it (0.611).

### `label` (sensitivity)

| Row | Recall@20% | vs `base` (95%) |
|---|---:|---|
| `history:llm` | 0.401 | +0.050 (−0.007, +0.134) |
| `history:rounded` | 0.398 | +0.047 (−0.037, +0.143) |
| `base` | 0.351 | |
| `past_fixes` | 0.343 | −0.010 (−0.113, +0.112) |

4% of the shuffles reach `llm`. `llm` again beats `random3`, but not `counts` or `nonllm`.

## RQ3: how many files should Qwen read? (test, `label_clean`)

From `results/test/budget_curve_label_clean_history.csv`. Qwen's answers are used for the given share of the files,
picked by the base score (top) or at random (20 draws). Training always uses every file's answers. The boundary
strategy (V20) was development-only and was not run on the test (V22).

| Budget | Top | Random | Top − random (95%) | LLM items read per date, top / random |
|---|---:|---:|---|---:|
| 5% | 0.284 | 0.293 | −0.009 (−0.053, +0.037) | 123 / 57 |
| 10% | 0.394 | 0.310 | **+0.084 (+0.016, +0.151)** | 202 / 115 |
| 20% | 0.394 | 0.335 | **+0.059 (+0.018, +0.102)** | 328 / 231 |
| 50% | 0.394 | 0.382 | +0.013 (−0.001, +0.023) | 533 / 491 |
| 100% | 0.394 | 0.394 | | 596 / 596 |

(`base` is 0.300 at every budget.)

- **On test, top-scored picking at 10% already keeps the whole 100% result (0.394);** random picking is at 0.310 there and 0.382 at 50%.
  At 10% and 20% the top − random interval is above 0.
- On the development dates (release_2026-12-20) no strategy was clearly best. This test result builds on the
  RQ2 gain, which is itself not a win, so it does not show that reading the top files helps; it shows where in the
  list the test's gain came from. A top pick also reads more items per file, because high-scored files have more
  history.

## What these results say

- **The data is too small to decide.** With 29 project-dates the study can only detect large effects; the power
  analysis gives 0.15 as the smallest detectable difference. The LLM row's +0.094 is large, but its interval
  touches 0.
- **The direction is positive on both labels, while the development dates showed no gain.** Together with the
  `rounded` row, this reads more like instability than a reliable gain from the LLM. The study should report it as
  "no win; inconclusive", not as evidence that the LLM helps or does not.
- **The Qwen answers are only partly validated.** The two-reviewer check was done after the test
  ([hand_labels/README.md](../hand_labels/README.md)).
  - Commit type, 140 items: kappa 0.61 between the reviewers, and 0.70 and 0.72 between Qwen and each reviewer.
    It meets the rule of 0.6, just.
  - The three fix-item questions, 20 items: too few to judge. The reviewers agree on `partial_fix` at kappa 0.23
    only.
  - These answers also come from a different engine and quantization than the 20 December ones (V26).
