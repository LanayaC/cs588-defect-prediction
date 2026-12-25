# What changed in the method (methodology v2), and why

This file lists every change from the draft method to the method of the submitted study. The draft method is "Method v2 - draft", which ran as the pilot on manifoldcf and cayenne. For each change it gives what was done before, what is done now, the reason in one or two lines, and where the code is.
- **Evidence for every reason:** `analysis_2026-12-16/IMPLEMENTATION_PLAN.md` on the branch `old-method`. Weak-point codes such as A4 or D6 refer to its section 1.
- **How to run everything, step by step:** [RUNNING.md](RUNNING.md).
- **The study's settings:** [study_settings.py](study_settings.py).
- **Every decision made after a result was known, with its date:** [deviations_from_draft.md](deviations_from_draft.md).

## The research questions

| RQ | Question | Changes that answer it | On the development dates |
|---|---|---|---|
| RQ1 | Can LightGBM beat simple rules? | M4 (simple rankings), M6 (base model), M7 (ranking) | **Partly.** Small LightGBM + Equation 1 (0.287) clearly beats random, smallest first and largest first. It does not clearly beat the change and past-fix rankings, and past fixes is ahead of it (0.314) |
| RQ2 | Does reading file history help? | M9–M13 | **No difference found:** `llm` 0.285 against `base` 0.287 (−0.002, −0.039 to +0.036). FAIL |
| RQ3 | How many files should Qwen read? | M14 | **No strategy is clearly best** at any budget |

All three questions share the same evaluation (M1–M3, M5):
- The test is the newest 3 dates of the 12 hand-labelled projects.
- Development numbers come from rolling evaluation over the middle dates.
- The metric is recall at 20% of lines of code.

The questions were restated as these three on 2026-12-24 (deviation V24). Before that, the study had two questions: the present RQ2 and RQ3.

## 1. At a glance

| # | Topic | Draft (pilot) | Now |
|---|---|---|---|
| M1 | Test set | newest 3 dates of manifoldcf and cayenne (opened early) | newest 3 dates of the **12 hand-labelled projects**; manifoldcf and cayenne only for quick checks of the code |
| M2 | Label | `label` (any change by a fix commit) | **`label_clean`** (a hand-labelled bug-fix line changed the file); `label` as a sensitivity check |
| M3 | Evaluation | one split, pooled recall, file bootstrap, ties broken by smaller file | **rolling** (each date trained on all earlier dates of the same project), mean over project-dates, **commit-level** intervals, **random tie-break**, more metrics |
| M4 | Baselines | random and the placebo | **7 simple rankings** on every date |
| M5 | Win rule | 2 points of recall, 6 comparisons | **one primary comparison**; win rule 0.02 with the interval above 0 (V21); a power simulation shows what the test can detect |
| M6 | Base model | LightGBM, 200 trees, 31 leaves | four candidates compared on the dev dates; the group chose **small LightGBM + Equation 1** (V16) |
| M7 | Ranking | Equation 1 | **score per line**, Equation 1 and **classify-before-sort** compared; Equation 1 chosen with the base model |
| M9 | LLM arm: the file's history | 6 facts, summed | redone: **commit-type shares** + 3 fix-item facts, answered by Qwen3-8B; workaround, revert and unlinked fix dropped |
| M10 | Fact form | sums of probabilities | **any** (max) and **share** (mean); values below 0.001 set to 0 |
| M11 | Prompts and masking | answer before evidence, "quote" placeholder, pilot keys only | **evidence first**, no placeholder, **all 12 projects' keys masked** |
| M12 | Re-scoring | 2 re-scoring models + swap rules | **one model on all files**; LLM facts are extra columns (0 if none) |
| M13 | Controls | control model + non-retrained placebo | **counts, 3 random columns, non-LLM version, rounded, retrained shuffles** |
| M14 | Budget and picking | ridge selectors A/B/C, 10% of files | **budget curves** at 5, 10, 20, 50 and 100% of files: **top**-scored against **random** files; one LLM run; no learned picking |
| M15 | Other signals | – | fix recency, design-pattern roles, code-reading signals: **not adopted** |

There is no M8: it was a second LLM arm, withdrawn before it was run (deviations V7 and V14). The other numbers stay as they are, because the code and the deviations log cite them.

## 2. The changes, one by one

### M1. Test set: the 12 hand-labelled projects
- **Before:** the test was the newest 3 dates of manifoldcf and cayenne. It was opened on 2026-12-15, before the open decisions were settled (D6).
- **Now:** the test is the newest 3 dates of 12 projects, 36 project-dates in all: ant-ivy, commons-math, wss4j, commons-configuration, commons-vfs, opennlp, commons-compress, parquet-mr, giraph, commons-jcs, commons-net and santuario-java.
  - manifoldcf and cayenne are the **pilot**. The runners take `--pilot` to run on their development dates, on `label`, as a quick check that the code works.
  - Pilot results are not part of the study, and the pilot is not reported with the test (V25).
- **Why:**
  - The pilot test is open, so it can no longer choose anything.
  - It had 6 dates and 64 independent fix groups, and one manifoldcf file was worth 2.6 points of recall (A4, A5).
  - The 12 projects are already built and hand-labelled, and their newest dates were closed.
- **Code:**
  - `01_data/eda/common.py` holds `METHOD_PROJECTS`, `PILOT_PROJECTS` and `STUDY_PROJECTS`.
  - `PROJECTS` stays the pilot, because the data checks in `01_data/eda/` and `02_llm/keyword_counts.py` run on it.
  - Every runner in `04_eval/` defaults to the 12 projects.

### M2. Main label: `label_clean`
- **Before:** `label`: any change by a validated fix commit.
- **Now:** `label_clean` is the default everywhere. `label` is the secondary label (`secondary_label` in `study_settings.py`).
- **Why:** tangled and mechanical fix commits made many files "buggy" at once.
  - Three commits touched 249 of 350 cayenne positives on one date.
  - A package rename made 42 of 50 santuario-java files positive on one date (B2).
- **Code:**
  - `03_models/dev_data.py`: `load_dev(project, groups, label=...)` returns the chosen label as column `label`, so all evaluation code works with either label.
  - It refuses `label_clean` for the pilot projects, which have no hand labels.
- **Check added:** `01_data/checks/line_label_coverage.py` measures, per project and year, how many fix commits have hand line labels. If the newest years are thin, `label_clean` is too low exactly on the test dates (B6). Years below 90% are flagged `LOW`. Needs MongoDB.

### M3. Evaluation: rolling, per project-date, commit-level intervals
- **Before:**
  - one split (train on the oldest dates, score the middle dates);
  - pooled recall;
  - bootstrap over files;
  - ties broken by smaller file.
- **Now:**
  - **Rolling:** each middle date is scored by a model trained on *all earlier* dates. This is safe: a label covers the 6 months after its date, so it is fully known on the next date.
  - **Each project's models are trained on that project's own dates only** (`training: per_project` in `study_settings.py`).
    - A second mode, `--training all_projects`, trains one model on the dev rows of all 12 projects dated before the evaluated date and shares it across every project. It exists only for a check and is not the study's setting (M6).
    - Code: `--training` and `--out` in `04_eval/study.py` (`training_rows`), `harness.evaluate(train_df=..., fit_cache=...)`, `budget.evaluate_budgets`, `arm_controls.shuffled_recall` and `evaluate_final.fixed_training`.
  - **Unit:** the (project, date). Results are means over project-dates; pooled recall is also reported.
  - **Intervals:** a commit-level bootstrap. It resamples dates within each project, then fix commits within each date. A file fixed by k commits counts 1/k through each of them.
  - **Tests:** the Wilcoxon signed-rank test (exact up to 50 pairs) and Cliff's delta over project-dates.
  - **One tie rule for every ranking:** random, averaged over 20 tie-breaks.
  - **More metrics:** recall at 10/20/30% of lines, files read, lines read, clean files read before the first positive, Popt, average precision, and the share of fix commits found.
- **Why:**
  - One or two dates decided earlier results (C5, G2).
  - A file bootstrap treats a 13-file commit as 13 pieces of evidence, which makes intervals too narrow (A4, G1).
  - The smaller-file tie-break gave simple rules a hidden size bonus (C4).
  - Score per line must be judged together with how many files it reads (C3).
- **Code:**
  - `04_eval/harness.py`: `evaluate(mode="rolling" | "fixed")` and `summarize`.
  - `04_eval/stats.py`: bootstrap, Wilcoxon and Cliff's delta.
  - `04_eval/metrics.py`: `date_metrics` and `popt`. The draft's functions are kept, so the draft's scripts on `old-method` run on the same code.
  - `01_data/build_snapshots.py`: two new columns, `label_fix_commits` and `label_clean_fix_commits` (the fix commits behind each positive).
- **Which intervals are commit-level:**
  - The snapshot release of 2026-12-17 has no fix-commit columns. The Phase 3 tables of 2026-12-19 therefore have file-level intervals, and the output says so (`grouped_by_commits = False`).
  - The snapshots were rebuilt with the columns before the Qwen3-8B evaluation of 2026-12-20. Their development rows are otherwise identical, and every interval from then on is commit-level.
- **Checked:** in fixed-split mode, with the draft model, Equation 1 and the old tie rule, the harness reproduces the per-date recall of the draft's `evaluate_base.py` exactly. For example, manifoldcf has recall 0.20, 0.33, 0.44 and 0.25 on its four middle dates, with 16, 44, 109 and 61 files read, in both.

### M4. Simple rankings are required baselines
- **Before:** only random files and the placebo.
- **Now:** every result table has these 7 rankings on every date:
  - random, smallest first, largest first;
  - changes in 12 months, the same per line;
  - past fixes, the same per line.
- **Why:**
  - On the pilot test, "changes in 12 months" found 19 of 38 manifoldcf positives against the model's 10.
  - Smallest first found 129 of 422 cayenne positives against 87.
- **Code:** `04_eval/baselines.py` (`SIMPLE`, `simple_rankings`).
- This comparison is RQ1. Its development result is under M6.

### M5. One primary comparison and a fixed win rule
- **Before:** "C beats A and the placebo by 2 points"; three swap rules and six comparisons were reported.
- **Now:**
  - **One primary comparison** (`main_arm` in `study_settings.py`): `history:llm` against `base`. It uses the mean recall at 20% of lines over the 36 test project-dates, with a commit-level 95% interval.
  - **The win rule:** the gain must be at least `win_rule_recall` = 0.02, with the interval above 0 (V21).
  - **The test rules (V22):**
    - To say the gain comes from the LLM, `llm` must also beat its controls (M13), and fewer than 5% of the 100 test shuffles may reach it.
    - To say it helps in practice, `llm` must also beat past fixes.
  - **`04_eval/power.py`** simulates the 36 test dates from the dev dates, keeping how positives clump into fix commits. It prints the smallest difference the test would detect with power ≥ 0.8. It was planned as the source of the win rule but was not used for it (V21).
  - **The test runs once.** `evaluate_final.py` logs every start in `run_log.csv` and warns on a repeat. The freeze check planned here (PROTOCOL.md and `protocol.py`) was removed before the test was opened (V23). The settings were therefore not frozen in a committed file in advance. They are in `study_settings.py`.
- **Why:** 2 points was less than one manifoldcf file (A5). Many comparisons on few positives make one look good by chance (A3, G3).
- **Power on the 12 projects:**
  - The 2026-12-19 simulation gave 0.04, but it overstated power: the simulated new method could never lose a file.
  - Corrected on 2026-12-21, the simulated method loses files too. The smallest detectable difference is now 0.15, and the power for a true gain of 0.02 is 0.08.
  - So the test can detect only a large gain.
- **Code:** `04_eval/power.py`, `04_eval/evaluate_final.py`, `study_settings.py`.

### M6. Base model: smaller, regularised candidates
- **Before:** LightGBM with 200 trees, 31 leaves, at least 20 files per leaf and no early stopping. It memorises: AUC 0.98 on training files against 0.74 and 0.67 on dev dates (C1).
- **Now:** four learners, all with fixed settings (not tuned):

  | Name | What it is |
  |---|---|
  | `draft` | the draft model, unchanged (reported as the draft row) |
  | `small` | LightGBM with 4 leaves, at least 50 files per leaf, L2 penalty 10; the number of trees is chosen by early stopping on the last training date (at most 300, patience 20), then the model is refit on all training dates |
  | `small_pct` | `small` on the six facts turned into percentiles within each date (against drift, B5) |
  | `logreg` | logistic regression on log(1 + fact), standardised, L2 penalty 1 (plain numpy, no scikit-learn) |

- **The choice rule:** `04_eval/select_base.py` evaluates all 4 learners × 3 rankings, plus the simple rankings, rolling over the middle dates. Then:
  1. it finds the best pair;
  2. it keeps the pairs whose interval against the best includes 0;
  3. it takes the simplest of those;
  4. it checks that the choice beats **every** simple ranking.

  If the choice fails step 4, the LLM arm still uses the chosen learner and ranking. The best simple ranking is then added as a row that the `llm` row must also beat (M13). On the pilot (10 project-dates), no pair beat every simple ranking; this is why step 4 exists.
- **Why:** one untuned small setting raised the no-LLM control's AUC by 0.05 to 0.17 (plan, section 2.1).
- **Code:** `03_models/learners.py`, `04_eval/select_base.py`; `04_eval/base_models.py` and `03_models/model_io.py` (the per-project table and the shared models).
- **Result on the 12 method projects** (2026-12-19). Setup: snapshot release of 2026-12-17, dev dates, `label_clean`, 88 project-dates with a positive, file-level intervals, `04_eval/base_models.py`. Mean recall at 20% of lines:

  | Learner | `eq1` | `per_line` | `cbs` |
  |---|---|---|---|
  | `draft` (LightGBM, 200 trees) | 0.255 (the draft's setup) | 0.281 | 0.243 |
  | `small` (LightGBM) | **0.287** (best) | 0.215 | 0.214 |
  | `small_pct` | 0.245 | 0.221 | 0.203 |
  | `logreg` (logistic regression) | 0.236 | 0.231 (the rule's pick) | 0.211 |

  - **No pair is clearly better than the draft's setup** (draft + Equation 1): every interval against it includes 0.
  - **The rule picks logistic regression + per line.** 10 of the 12 pairs count as "as good as the best", so the simplicity order decides. That pick is 0.056 below the best (−0.126 to +0.014) and reads 126 files per date against 19 for small + Equation 1. It beats none of the 7 simple rankings with an interval above 0, not even random (0.197).
  - **The group chose small LightGBM + Equation 1 instead** (2026-12-19; deviation V16; `base_learner: small`, `ranking: eq1`). Why:
    - with 10 of 12 pairs "as good", the rule came down to "take the simplest". Logistic regression + per line was in that set only because its results vary more from date to date; logistic regression + Equation 1, at 0.236, was not;
    - small + Equation 1 is the best pair on the main metric. It reads about 19 files per date instead of 126, and its average precision is much higher (0.184 against 0.043).
  - **Against that choice:**
    - Its lead over the rule's pick is not clear (+0.056, −0.014 to +0.126).
    - The lead comes mostly from commons-jcs and commons-vfs, and the model is behind on ant-ivy, commons-math and commons-net.
    - The best of 12 pairs is also likely to be a little lucky.
    - The decision came after the LLM arm had been tried with the rule's pick on provisional hosted answers (V15, V16). That run is not reported.
  - `select_base.py` writes both picks: `rule_choice` (the rule's) and `choice` (the pair in `study_settings.py`), and checks step 4 for the pair used. `arm_controls.py` refuses a Phase 3 file written for another base model.
  - **Shared models:** each learner is fit once per project on all its dev dates, which is what the final test uses. The models are saved as LightGBM text files and logistic-regression JSON, with a manifest per project, in `release_2026-12-19/base_models/`.
- **RQ1 on the development dates:** small LightGBM + Equation 1 against every simple ranking (`release_2026-12-19/base_models/phase3/vs_choice_label_clean.csv`; row minus the model, file-level intervals).

  | Simple ranking | Recall at 20% | Minus the model (95% interval) |
  |---|---:|---|
  | random | 0.197 | −0.090 (−0.153, −0.030) |
  | smallest first | 0.191 | −0.096 (−0.182, −0.006) |
  | largest first | 0.177 | −0.110 (−0.161, −0.064) |
  | changes in 12 months | 0.247 | −0.038 (−0.098, +0.023) |
  | changes in 12 months per line | 0.244 | −0.043 (−0.126, +0.047) |
  | past fixes | 0.314 | +0.025 (−0.028, +0.079) |
  | past fixes per line | 0.298 | +0.011 (−0.064, +0.082) |

  - The model clearly beats the three rankings that ignore history.
  - It is not clearly different from the four history rankings, and past fixes is ahead of it.
  - Step 4 therefore fails, and the `llm` row must also beat past fixes.
  - `label` gives the same picture ([release_2026-12-19/README.md](release_2026-12-19/README.md), section 2).
- **One model for all 12 projects** (a check; `04_eval/pooled_training.py`): the same learners, rankings, dates and tie-breaks. The model of date d is trained on the dev rows of all 12 projects dated before d (up to 66,485 rows and 1,780 positives) instead of the project's own rows.
  - **LightGBM does not change:** every interval includes 0 (the draft's setup goes from 0.255 to 0.252).
  - **Logistic regression + per line gains** from 0.231 to 0.297, +0.066 (+0.012 to +0.120), and is better on 10 of the 12 projects. This is 1 of 12 comparisons, so one interval above 0 could be chance.
  - **A project unlike the others can lose:** giraph, the largest, falls from 0.521 to 0.125 with the draft's setup.
  - Not adopted: each project keeps its own models (`training: per_project`). Tables: `release_2026-12-19/base_models/single_model/`.
- **Why the best model changes from project to project:** mostly noise.
  - A project-date has 4 to 15 positives.
  - The best of the 12 pairs on one half of a project's dates is the best on the other half only 17% of the time, against 8% by chance (`release_2026-12-19/analysis/winner_stability.txt`).

### M7. Ranking: score per line, with Equation 1 still reported
- **Before:** Equation 1, score / (1 + size percentile). Its order is almost the plain score order (rank correlation 0.99), so a few huge files use up the budget (C2).
- **Now:** three rankings are compared in Phase 3:
  - `per_line`: score / lines of code;
  - `eq1`: the draft's Equation 1;
  - `cbs`, classify before sort: the top 20% of files by score are read smallest first, then the rest by score. This addresses the known trap of score per line, which reads many tiny files (C3).

  "Files read" is reported next to recall. With the small LightGBM, Equation 1 came out best (M6).
- **Code:** `04_eval/baselines.py` (`MODEL_RANKINGS`).

### M9. The LLM arm: what Qwen reads from each file's history
- **What the LLM reads is unchanged from the draft:** each file's recent commit messages and its past fixes, with the bug reports they fixed. What changed is what is taken from the answers.
- **Before:** six yes/no facts (high-risk kind, cause unclear, partial fix, unlinked fix, workaround, revert), summed over the items.
- **Now:**
  - The commit prompt asks only for the commit **type**: fix, behavior change, cleanup or unclear (`commit_message` v2). The LLM already answered this in the draft, but the answer was never used.
  - The fix-item prompt keeps its three questions (`fix_item` v3).
  - The facts per file and date (`02_llm/history_facts.py`) are:
    - the counts `n_commit_items` and `n_fix_items`;
    - `llm_type_share_<fix|behavior_change|cleanup|unclear>`;
    - `llm_<question>_any` and `llm_<question>_share` for the three fix-item questions.
  - Workaround, revert and unlinked fix are dropped.
- **Why:**
  - Commit type is the only history answer with a signal among files with the same number of commits (plan, section 2.3).
  - Workaround and revert are almost always 0, and unlinked fix is forced to 0 by the issue link (D7).
- **Code:** `02_llm/history_facts.py` and `02_llm/prompts/`. The draft's `llm_facts.py` is on `old-method`.
- **The LLM run** (2026-12-20; [release_2026-12-20/README.md](release_2026-12-20/README.md)):
  - Setup: the pinned Qwen3-8B-AWQ on vLLM 0.35.0, on one NVIDIA L40S.
  - All 14,491 inputs (12,465 commits and 2,026 fixes) got complete, valid JSON answers.
  - It ran before the two-reviewer hand check (V17). The check was done afterwards; see M11.
- **Result on the 12 projects (RQ2)** (2026-12-20; [release_2026-12-20/development_results.md](release_2026-12-20/development_results.md)). Setup: dev dates, `label_clean`, 88 project-dates, commit-level intervals. Each project has its own small LightGBM + Equation 1, refit for each date, and `base` is that model without the LLM facts. **FAIL.**

  | Row | Recall at 20% | `llm` minus row (95% interval) |
  |---|---:|---|
  | **`llm`** | **0.285** | |
  | `base` | 0.287 | −0.002 (−0.039, +0.036) |
  | `counts` | 0.287 | −0.002 (−0.039, +0.036) |
  | `random3` | 0.263 | +0.022 (−0.021, +0.079) |
  | `nonllm` (keyword version) | 0.278 | +0.007 (−0.042, +0.059) |
  | `rounded` | 0.282 | +0.003 (−0.023, +0.032) |
  | past fixes | 0.313 | −0.026 (−0.079, +0.033) |

  - 7.5% of the 40 retrained shuffles reach `llm`; the rule needs fewer than 5%.
  - Against `base`, `llm` finds 43 bug-fix files that `base` misses and misses 34 that `base` finds.
  - **`counts` equals `base`:** the item counts repeat `changes_12m` and `past_fixes`. On commons-math they are equal in 97% and 99% of rows, with rank correlation 1.0, so a tree makes the same splits.
  - **`label` (sensitivity):** `llm` 0.266 against `base` 0.281, −0.016 (−0.058, +0.026); 57.5% of the shuffles reach `llm`. FAIL.
  - **Without the two `cause_unclear` facts (V19):** 0.283, no different from `llm` or `base`.
  - **What this does not show:** that Qwen has no effect. The interval still allows a gain or a loss of about 0.04.
- **Final test (RQ2)** (2026-12-22; [release_2026-12-22/test_results.md](release_2026-12-22/test_results.md)). Setup: the newest 3 dates, 29 project-dates with a bug-fix file, models trained on all dev dates, answers from the local llama.cpp rerun (V26). **No win:** `llm` 0.394 against `base` 0.300, +0.094 (−0.001, +0.191). It beats `random3` but not `counts` or `nonllm`, 3% of the 100 shuffles reach it, and it is not clearly ahead of past fixes (+0.071, −0.060 to +0.209). The `rounded` control scores 0.463 (+0.163, +0.088 to +0.240), so small changes in the facts move the trees a lot. The gain sits deeper in the list (recall@30% +0.116, Popt +0.035) than at the top (recall@10% −0.042). On `label`: +0.050 (−0.007, +0.134).
- **Earlier runs, not reported:** before the Qwen3-8B run, the pipeline was tried on answers from a hosted Qwen3.5-9B (V15). Those answers were provisional, and their results are not part of the study.

### M10. Facts as "any" and "share", near-zero set to 0
- **Before:** sums of answer probabilities (deviation D4).
- **Now:** the facts are the max ("any") and the mean ("share") over the file's items. Probabilities below 0.001 are set to 0. Sums are not used.
- **Why:**
  - Sums grow with the number of items (D3).
  - Their advantage came from differences between values like 10⁻¹⁶ (D4) and from an overfit control (D5).
- **Code:** `02_llm/history_facts.py`.

### M11. Prompts and masking
- **Before:**
  - the answer came before the evidence, and the output template held the word "quote" (40% of commit answers copied it, D8);
  - issue keys were masked for the pilot projects only (B7).
- **Now:**
  - Every prompt asks for the evidence first: a `<question>_quote` field before each answer. There is no placeholder text.
  - `llm.parse_response` still reads the draft's answer layout, so the draft's saved responses remain readable.
  - **Masking:** the issue keys of all 12 projects are masked (`IVY-`, `MATH-`, `WSS-`, `CONFIGURATION-`, `VFS-`, `OPENNLP-`, `COMPRESS-`, `PARQUET-`, `GIRAPH-`, `JCS-`, `NET-`, `SANTUARIO-`), plus every key prefix found in the exported issues. `WSS4J-` is masked too, because one wss4j commit message misspells its key as "WSS4J-126".
- **Prompt versions:** `fix_item` v3 and `commit_message` v2, each with its SHA-256 in `02_llm/prompts/versions.json`. The old versions are listed in its history.
- **Code:** `02_llm/build_inputs.py` (`KNOWN_PREFIXES`, `key_pattern`), `02_llm/prompts/`, `02_llm/llm.py`.
- **Hand check, after the full run** (kappa ≥ 0.6 between two people; V17: Qwen3-8B was run on every input first). Done on 2026-12-22 by two reviewers (`hand_labels/`, 2026-12-22, on the local Qwen3-8B answers, V26): commit type meets the rule (reviewers kappa 0.61; Qwen 0.70 and 0.72 with each); the fix questions have only 20 items and `partial_fix` fails it (0.23). The prompts could not be revised after it, because the run and the test came first. Details: [hand_labels/README.md](hand_labels/README.md).
- **Evidence audit** (automatic, [release_2026-12-20/README.md](release_2026-12-20/README.md)):
  - Unmatched-quote rates, per field: 0.6% of the non-empty `type` quotes and 24.6% of the `cause_unclear` quotes cannot be found in the input.
  - 33 affirmative `cause_unclear` answers quote wording from the prompt that is not in the input. This led to the check without those facts (V19).
- **Not masked** (found 2026-12-19): git commit hashes, SVN revision numbers, URLs, `#` references and e-mail addresses.
  - They reached the LLM in 462 of 4,851 commons-math and wss4j inputs (9.5%), mostly in bug-report comments.
  - The group decided not to re-run. It is reported as a threat to validity, and every project keeps the same masking.

### M12. Re-scoring: one model, no swap rules
- **Before:** one re-scoring model per kind of history, and a raw, quantile or ratio rule to swap re-scores into the base ranking.
- **Now:** one model on all files. It is the Phase-3 learner with the six facts plus the LLM arm's columns, set to 0 where a file has none. Its score goes straight into the Phase-3 ranking.
- **Why:**
  - The separate models were on different scales: the re-score was below the base score for 60–87% of the same files (E1).
  - The quantile rule needed the LLM for every file in the pool (E2).
  - The ratio rule multiplied by 0.01 to 35 (E3).
  - The pools handed out different scores (E4).
- **Code:** `04_eval/arm_controls.py` and `04_eval/evaluate_final.py`. Both use `harness.Method(learner, columns, ranking)`.

### M13. Controls for any LLM gain
- **Before:** a control model without the LLM facts, and a placebo that shuffled facts within a date and was not retrained in the final test (D6).
- **Now:** `04_eval/arm_controls.py` trains these rows, all with the same learner, ranking and tie rule:

  | Row | Columns | Rules out |
  |---|---|---|
  | `base` | the six facts | – |
  | `counts` | + item counts | "it's just the number of items" (D2) |
  | `random3` | + counts + 3 random columns | "extra columns alone help" (D5) |
  | `nonllm` | + counts + the keyword version of each LLM fact | "no LLM needed" |
  | `rounded` | + counts + LLM facts rounded to 2 decimals | "the gain lives in near-zero digits" (D4) |
  | `llm` | + counts + LLM facts | – |
  | `shuffled` | + counts + LLM facts shuffled within (date, item count); **retrained each time**; 40 on the dev dates, 100 on the test dates (V22) | "the content of the answers doesn't matter" (D6) |
  | best simple ranking | – (past fixes, because the base model fails M6 step 4) | "a cheap ranking does as well" |

- **Pass rule:**
  - `llm` beats `base`, `counts`, `random3`, `nonllm` and the best simple ranking (interval above 0);
  - `rounded` still beats `counts`;
  - fewer than 5% of the shuffles reach `llm`.
- **Extra analysis:** the AUC of each fact *within files of the same item count* (`within_count_auc_<label>.csv`).

### M14. Budget: simple picking at five budgets, no selector
- **Draft:** two ridge selectors predicted, per file, the benefit of reading its fixes or its commits. Methods A, B and C read 10% of the files.
- **Now:** budget curves. On each evaluation date, for each budget b in 5, 10, 20, 50 and 100% of files:

  | Step | Rule |
  |---|---|
  | Files that can be read | at least one recent commit or past fix (`n_commit_items` + `n_fix_items` > 0) |
  | How many are read (K) | b × the production files on the date, rounded down, at least 1, at most the readable files |
  | **top** | the K readable files with the **highest base-model score** (the raw score, not the size-adjusted ranking); ties: smaller file, then path |
  | **random** | K readable files drawn at random; 20 draws per date (seed `seeds.BUDGET`), averaged |
  | Score of a picked file | the `llm` model of M13 (six facts + counts + LLM facts) |
  | Score of a readable file that was **not** picked | the `counts` model (six facts + counts): the same learner on the same rows, without the LLM facts, because its answers are hidden |
  | Score of a file with nothing to read | the `llm` model: its LLM facts are 0 and known without any LLM call |
  | Ranking, tie rule, dates | as in M13 (the Phase-3 ranking, random tie-break, rolling over the middle dates; trained on all dev dates in the test) |

  So the 100% budget **is** the `llm` row, and a budget changes only whose LLM answers are used.
- **The LLM runs once.** It reads every readable file at every date, and the smaller budgets reuse the saved answers. This is the paper's "offline run, then simulate the budget" design, without the selectors.
- **Reported per budget:**
  - the recall at 20% of lines of top and random, with `base`, `counts` and `llm` as references;
  - top minus random, with a commit-level 95% interval, Wilcoxon and Cliff's delta;
  - random's spread over its 20 draws;
  - what the LLM read: the files (K), the share of readable files, and the LLM items (the calls a team would pay for).
- **A third strategy, development only: boundary (V20).** Qwen reads the files nearest the base model's 20% inspection cutoff, where an answer has the best chance of changing the decision. Code: `release_2026-12-20/boundary/`.
- **Why:**
  - **It keeps the paper's question** (where is a limited LLM budget best spent?) without a learned selector. The ridge selectors' targets were at least 97% zeros, their R² was below 0 on left-out dates (F1), and their dev numbers used later dates (F2).
  - **Random picking is the fair comparison:** same K, same models, only the choice of files differs.
  - **The raw base score is the obvious rule a team would use** ("read the files most likely to need a fix"), whatever their size.
  - **The counts model for hidden answers** keeps the two scores on one scale. A single LLM model with 0 in place of hidden answers would read 0 as "the LLM said no to everything". It would then move those files for reasons unrelated to reading. Mixing the base model with a re-scoring model had a scale gap on 60–87% of files (E1).
  - **One run is realistic here:** reading every pilot history took about 7 GPU-minutes (A1).
- **Result on the 12 projects (RQ3)** (2026-12-20; [release_2026-12-20/development_results.md](release_2026-12-20/development_results.md)). Setup: dev dates, `label_clean`, commit-level intervals, Qwen3-8B answers. `base` scores 0.287 and `llm` 0.285.

  | Budget | K (median files) | Top | Random | Boundary | Top − random (95% interval) |
  |---|---:|---:|---:|---:|---|
  | 5% | 16 | 0.292 | 0.280 | 0.286 | +0.012 (−0.021, +0.048) |
  | 10% | 33 | 0.274 | 0.278 | 0.271 | −0.003 (−0.032, +0.026) |
  | 20% | 67 | 0.284 | 0.275 | 0.286 | +0.009 (−0.015, +0.041) |
  | 50% | 159.5 | 0.285 | 0.269 | 0.285 | +0.016 (−0.000, +0.036) |
  | 100% | 207 | 0.285 | = `llm` | = `llm` | |

  - No interval between strategies excludes 0, on either label.
  - At the same K the costs differ: top-scored files have more history. At 5%, top reads 133 history items per date, boundary 114 and random 55.
- **Code:** `04_eval/budget.py` (the dev run and the functions), `04_eval/evaluate_final.py` (`run_budgets`, on the test dates), the `reproduce.py` stage `budget`, and `budgets` and `budget_draws` in `study_settings.py`. The draft's `selector.py` and `rescore_model.py` are on `old-method`.

### M15. Ideas not adopted
Fix recency, design-pattern roles from class names, and history signals that read the file's own changes are not implemented. The reasons are in the plan, section M15 (branch `old-method`).

## 3. What did not change
- **Data rules:** snapshot dates, file selection, the six facts and the label rules (`01_data/DATA_RULES.md`).
  - The rebuild only **adds** the two fix-commit columns.
  - `01_data/checks/check_rebuild_vs_existing.py` checks that everything else is identical.
- **LLM setup:** Qwen3-8B-AWQ at the pinned revision, vLLM 0.35.0, greedy decoding and the response cache. Probabilities still come from logprobs (`llm.value_probs`).
- **An optional backend for machines without a GPU:** `02_llm/run_openrouter.py` sends the same inputs, prompts and schemas to one fixed OpenRouter provider (`02_llm/llm_config_openrouter.json`: `qwen/qwen3.5-9b`). It writes the same `answers.parquet`, so everything after it runs unchanged.
  - **It is not the pinned model** (another model, a hosted server, no seed), so it can only be used to try the pipeline.
  - No reported result uses it (V15).
  - The API key is read from `OPENROUTER_API_KEY` and is never saved.
- **The LLM inputs:** the same items as in the draft, except the wider masking.
- **Seeds:** in `seeds.py`. Three were added: `POWER`, `CONTROLS` and `BUDGET`.

## 4. Not implemented, and why

| Item from the plan | Why not |
|---|---|
| A learned selector (ridge or any other model) for M14 | Dropped: files are picked by the base score or at random (M14) |
| B1: pilot test labels with git renames | A post-mortem of the pilot only; it changes nothing in the new test (`04_eval/final_labels.py` on `old-method`) |
| M11 hand check before the full run | Not done before the run (V17); done after it on 2026-12-22 (`hand_labels/`); `partial_fix` fails the rule |
| B3: a second, SZZ-based label | Threat to validity only; the SZZ field in the 2.2 dump would have to be checked first |
| Jev-style decision models, trained decision-tree controls | Discussed and dropped |

## 5. Where the code differs from the plan

| Plan | Code | Why |
|---|---|---|
| Mask every key with `\b[A-Z][A-Z0-9]+-\d+\b` | A list of known prefixes plus the prefixes found in the exported issues | The generic pattern also masks `UTF-8`, `ORA-01754` and `LICENSE-2.0`, which carry meaning |
| `llm` must beat every row, `rounded` included | `rounded` must still beat `counts` | `rounded` is nearly the same as `llm` by design, so "beat it" would fail every time. The plan's intent ("the gain is not in near-zero digits") is what is tested |
| If the base choice beats no simple ranking (M6 step 4), the LLM arm builds on the best simple ranking | The arm keeps the chosen learner and ranking; the best simple ranking is a row the `llm` row must also beat | A simple ranking such as past fixes has no model to add LLM facts to. Comparing against it keeps the plan's point: an LLM gain must also beat the best cheap ranking |
| 40 retrained shuffles | 40 on the dev dates; 100 on the test dates (`test_shuffles`) | With 20, a single shuffle reaching `llm` already fails the 5% rule (V22) |
| A frozen PROTOCOL.md and a guard in every script that reads test labels | `study_settings.py`; `evaluate_final.py` logs and warns on a repeated run | Removed before the test was opened (V23) |
| `03_models/candidates.py`, edit `llm_facts.py` | `03_models/learners.py`, new `02_llm/history_facts.py` | The names say what the files hold |
| `reproduce.py` stages `llm-facts`, `rescore`, `evaluate`, `final-test` | Stages `project-checks`, `select-base`, `power`, `history-facts`, `arm-history`, `budget`, `final-test` | They follow the phases of the plan |
| Phase 6: a selector with a token budget | Budget curves with simple picking (`04_eval/budget.py`) | Group decision of 2026-12-19: no learned picking (M14) |
| Phase 7 test script name | `04_eval/evaluate_final.py` | A `test_*.py` name would be collected by pytest |
| Python 3.13.1 | Pinned (`.python-version`, `requirements.lock`) | The code also runs on 3.12 and 3.14; there the `env` stage and the version test fail, as they should |

## 6. How it was checked
- **Unit tests:** 121 tests on made-up data, run by `reproduce.py --only tests`.
  - `04_eval/test_study.py` (43 tests) covers:
    - Popt and the tie rule;
    - the bootstrap's point estimate and its degenerate cases;
    - the exact Wilcoxon test;
    - classify before sort;
    - that rolling mode never trains on the evaluated date or later;
    - the control rows and the shuffles;
    - saving and reloading every learner (the same scores), and the numpy-only recipe for logistic regression;
    - the budget step: how many files a budget reads, top picking and its tie rule, seeded random picking, the fallback to the `counts` model for hidden answers, and that a budget covering every readable file gives exactly the `llm` row;
    - one model for all projects: each date's model is fit once and sees only earlier rows, and the test pool holds no test row;
    - the base model: the group's pair replaces the rule's pick, and the past-fixes row comes only from a Phase 3 file written for the same base;
    - the final test: its settings, its claims, a repeated run, and the corrected power simulation.
  - `02_llm/test_llm.py` (10), `test_items.py` (20) and `test_inputs.py` (24) cover:
    - the prompt layouts, and that the draft's answers still parse;
    - the hosted backend's answer positions;
    - the as-of text, masking and truncation;
    - that no label is read;
    - the response cache and the probabilities.
  - `04_eval/test_metrics.py` (9), `01_data/eda/test_eda.py` (10) and `test_repro.py` (5) cover the metrics, the data rules, the pinned environment and the project list of the dump build. Some of these tests need the data files and skip without them.
  - `release_2026-12-20/boundary/test_boundary.py` (10) covers the boundary strategy.
- **Whole suite, 2026-12-24:** run on Python 3.12 with the locked package versions. 115 pass and 5 skip (they need the data files). 1 fails: the Python-version check, as it should off 3.13.1.
- **Runs on the 12 method projects** (dev dates, `label_clean` and `label`):
  - 2026-12-19, on the snapshot release of 2026-12-17: `base_models.py`, `pooled_training.py`, `select_base.py` and `power.py` (results under M5 and M6, tables in `release_2026-12-19/`).
  - 2026-12-20: the Qwen3-8B run, then `history_facts.py`, `arm_controls.py`, `budget.py` and the boundary script on the rebuilt snapshots (results under M9 and M14, tables in `release_2026-12-20/`). All 19 Phase 3 methods were reproduced on every date, for both labels, on the rebuilt snapshots.
  - 2026-12-21: the corrected `power.py` (M5).
- **Every runner was also tried on the pilot** (`--pilot`, dev dates, `label`) before its long run.

## 7. Files

**New:**
- repo root: `study_settings.py`, `RUNNING.md`, this file;
- `01_data/checks/`: `line_label_coverage.py`, `project_checks.py`;
- `02_llm/`: `history_facts.py`; `run_openrouter.py` and `llm_config_openrouter.json` (the optional hosted backend);
- `03_models/`: `learners.py`, `model_io.py`;
- `04_eval/`: `harness.py`, `stats.py`, `baselines.py`, `study.py`, `select_base.py`, `base_models.py`, `pooled_training.py`, `power.py`, `arm_controls.py`, `budget.py`, `evaluate_final.py`, `test_study.py`;
- `release_2026-12-20/boundary/`: the boundary strategy (V20).

**Changed:**
- `01_data/`:
  - `build_snapshots.py` (fix-commit columns, `--open-test`);
  - `export_tables.py` (a project argument);
  - `eda/common.py` (project lists);
  - `make_release.py`;
  - `checks/check_rebuild_vs_existing.py` (the new columns).
- `02_llm/`:
  - `build_inputs.py` (masking);
  - `keyword_facts.py` (`kw_type`);
  - `llm.py` (a schema per request; evidence-first answers; answer positions from token byte lengths for the hosted backend);
  - `prompts/` (new versions);
  - `test_llm.py`.
- `03_models/dev_data.py` (label choice, `load_test`).
- `04_eval/metrics.py` (`date_metrics`, `popt`).
- repo root: `reproduce.py` (stages), `seeds.py` (`POWER`, `CONTROLS`, `BUDGET`).

**Moved to the branch `old-method`:** the draft's models and evaluation (`03_models/base_model.py`, `rescore_model.py`, `selector.py`; `04_eval/evaluate_base.py`, `final_test.py`, `final_labels.py`; `02_llm/llm_facts.py`), the hand-check sample of the draft prompts (`01_data/eda/06_manual_inputs.py`, `hand_labels/`), the pilot release (`release_2026-12-15/`), the pilot test labels (`final_dates_test/`) and the analyses (`analysis_2026-12-15/`, `analysis_2026-12-16/`).
