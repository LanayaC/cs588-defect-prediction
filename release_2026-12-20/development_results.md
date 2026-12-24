# Development results with Qwen3-8B (Phases 5 and 6)

20 December 2026 · 12 projects · Provisional

Qwen's history features did not measurably improve the LightGBM base model, and no way of choosing which files Qwen reads was clearly best. These results use development dates only. The final test was not run and its labels stay closed. The two-reviewer check of Qwen's answers is still open.

## Setup

- **Code:** commit `4d26308`, unchanged. The boundary strategy below is a separate script.
- **Snapshots:** rebuilt with the fix-commit columns. Their development rows are otherwise identical to the 2026-12-17 release.
- **Qwen answers:** the 14,491 Qwen3-8B answers described in [README.md](README.md).
- **Base model:** small LightGBM + Equation 1 on six file facts, trained per project.
- **Evaluation:** rolling over the middle dates, each trained on all earlier dates of the same project. There are 88 project-dates with a bug-fix file.
- **Metric:** recall when reading 20% of the lines of code, averaged over project-dates. All 95% intervals are grouped by fix commits.

All 19 methods in [`release_2026-12-19/base_models/phase3/`](../release_2026-12-19/base_models/phase3/) were reproduced on every date, for both labels. `small/eq1` scored 0.286773 on `label_clean` and 0.281245 on `label`.

RQ1 (can LightGBM beat simple rules?) uses no LLM; its development table is in [release_2026-12-19](../release_2026-12-19/README.md), section 2.

## RQ2: does reading file history help?

**Verdict: FAIL on both labels.**

| Row (`label_clean`) | Recall | `llm` minus row (95% interval) |
|---|---:|---|
| **`llm`** (base + counts + Qwen features) | **0.2848** | |
| `base` (LightGBM, six facts) | 0.2868 | −0.0020 (−0.039, +0.036) |
| `counts` | 0.2868 | −0.0020 (−0.039, +0.036) |
| `random3` | 0.2628 | +0.022 (−0.021, +0.079) |
| `nonllm` (keyword features) | 0.2775 | +0.007 (−0.042, +0.059) |
| `rounded` | 0.2815 | +0.003 (−0.023, +0.032) |
| past fixes (simple ranking) | 0.3129 | −0.026 (−0.079, +0.033) |

- **Rounding and ties:** tied files are ordered at random, separately for the recalls and the differences. A difference can therefore deviate slightly from subtracting two recalls, as for past fixes.
- **Shuffles:** 7.5% of the 40 retrained shuffles reach `llm`. The rule needs fewer than 5%.
- **Changes to the inspection list:** against `base`, `llm` gains 43 bug-fix files and loses 34.
- **`label` (sensitivity):** `llm` 0.2656 against `base` 0.2812, −0.016 (−0.058, +0.026). 57.5% of the shuffles reach `llm`.
- **Without the two `cause_unclear` features (V19):** 0.2833. That is −0.0015 (−0.007, +0.005) against `llm` and −0.0034 (−0.040, +0.035) against `base`.

## RQ3: how many files should Qwen read?

Three strategies pick the same number of files, K:

- **Top:** the files with the highest base score.
- **Random:** 20 draws per date.
- **Boundary (V20):** the files nearest the 20% inspection cutoff of the base model's Equation 1 order, where Qwen has the best chance of changing the decision. It takes floor(K/2) files from inside the cutoff and the rest from outside, and fills any shortage from the other side. Tied scores are averaged over 20 seeded orders. No label or Qwen answer is used to pick files.

| Budget | K (median files) | Top | Random | Boundary | Boundary − top (95%) | Boundary − random (95%) |
|---|---:|---:|---:|---:|---|---|
| **5%** | 16 | 0.2924 | 0.2800 | 0.2864 | −0.006 (−0.044, +0.029) | +0.006 (−0.037, +0.045) |
| 10% | 33 | 0.2745 | 0.2776 | 0.2712 | −0.003 (−0.015, +0.007) | −0.006 (−0.035, +0.025) |
| 20% | 67 | 0.2842 | 0.2751 | 0.2860 | +0.002 (−0.001, +0.007) | +0.011 (−0.013, +0.043) |
| 50% | 159.5 | 0.2848 | 0.2693 | 0.2848 | 0.000 | +0.016 (−0.0003, +0.036) |
| 100% | 207 | 0.2848 | = `llm` | = `llm` | | |

K is the number of files Qwen reads on a date; at 100% it reads every file that has history. The medians are over the 88 project-dates and are the same for both labels.

For `label` (sensitivity; `base` 0.2812):

| Budget | Top | Random | Boundary | Boundary − top (95%) | Boundary − random (95%) |
|---|---:|---:|---:|---|---|
| 5% | 0.2631 | 0.2723 | 0.2625 | −0.001 (−0.036, +0.038) | −0.010 (−0.039, +0.023) |
| 10% | 0.2594 | 0.2733 | 0.2579 | −0.001 (−0.019, +0.014) | −0.015 (−0.045, +0.017) |
| 20% | 0.2688 | 0.2726 | 0.2678 | −0.001 (−0.006, +0.004) | −0.005 (−0.032, +0.025) |
| 50% | 0.2656 | 0.2632 | 0.2656 | 0.000 | +0.002 (−0.012, +0.019) |
| 100% | 0.2656 | = `llm` | = `llm` | | |

No interval between strategies excludes zero, on either label.

The full RQ3 tables are in `results/` (`rq3_*.csv`), and the boundary script is in [boundary/](boundary/README.md).

**Why 5% is the main boundary comparison.** Reading 20% of the lines covers a median of about 13 files. At the 5% budget K has a median of 16 files, so boundary has to choose. At 10%, 20% and 50%, half of K already covers every inspected file on 69%, 92% and 100% of the dates, and boundary and top share 92% to 96% of their files.

At 5% (`label_clean`):

| Strategy | Bug-fix files gained / lost against `base` | Found in total (`base`: 172 of 754) | History items per date |
|---|---:|---:|---:|
| Top | 40 / 32 | 180 | 133 |
| Boundary | 40 / 27 | 185 | 114 |
| Random | 5.7 / 7.8 | 170 | 55 |

- Boundary and top select 60% of the same files. Either one shares 8% with random.
- 156 bug-fix files are found by both boundary and top, 29 only by boundary and 24 only by top.
- Boundary finds more files in total but has a lower mean recall, because every project-date counts equally.

## What these results do not show

- They do not prove that Qwen has no effect. The RQ2 interval still allows a gain or loss of about 0.04.
- They do not show that the three strategies are equally good.
- They do not show that past fixes beats the model.
- They say nothing about whether Qwen's answers are correct. That needs the two reviewers.

## Known issue: Wilcoxon p-values

`stats.wilcoxon` drops only differences that are exactly zero. Averaged rows can differ by rounding noise (below 1e-9), which it counts as real differences. On the budget table of 2026-12-19, rounding first changes p from 0.0056 to 0.0086 at 10% and from 0.032 to 0.043 at 50%. The recalls and intervals are not affected, and no conclusion here uses these p-values.
