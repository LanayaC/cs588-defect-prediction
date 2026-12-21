# What changed in the method (methodology-v2), and why

This file lists the parts of [`analysis_2026-12-16/IMPLEMENTATION_PLAN.md`](analysis_2026-12-16/IMPLEMENTATION_PLAN.md) that are now in the code. For each change it gives what was done before, what is done now, the reason in one or two lines, and where the code is.
- Full evidence for every reason: the plan, sections 1–2. Weak-point codes such as A4 or D6 refer to its section 1.
- How to run everything, step by step: [PLAN.md](PLAN.md).
- The settings of the study and the final test: [study_settings.py](study_settings.py). **PROTOCOL.md, `protocol.py` and the freeze check described below (M5) were removed on 2026-12-21 (deviation V23).**

**Revision of 2026-12-19 (group decision).** Three things changed since the first version of this file:
- **The open-report arm (M8) will not be run in this study,** for time, and no result of it will be reported. Its code stays in the repository, unit-tested, as a documented design (`reproduce.py --with-reports` would run it). The history arm (M9–M11) is now the only LLM arm, so `main_arm: history`.
- **The budget is back, without a selector (M14).** The LLM reads every file once (the 100% budget). Smaller budgets (5, 10, 20 and 50% of files) are simulated by hiding the answers of the files that were not picked. Files are picked by a simple rule, the highest base-model scores, and compared with random picking. Nothing learned does the picking: there is no ridge model.
- **The primary comparison is unchanged:** the LLM model at 100% against the base model, with the controls (M13). The budget curves are secondary.

**What the study asks now:**
- **RQ1:** Does adding the LLM's reading of each file's history (commit types, and the three fix-item answers) to the base model find more future bug-fix files in the first 20% of lines? The gain must also beat the controls: the counts, a keyword version, random columns and shuffled answers.
- **RQ2:** When the LLM may read only 5–50% of the files, does reading the files the base model scores highest beat reading random files, and how much of the 100% result is kept?

**Status words used below:**
- **Done:** the code is written and was checked, by unit tests or by a run on the pilot data (manifoldcf, cayenne).
- **Ready, needs data:** the code is written and unit-tested, but it needs data that only exists after a MongoDB re-export, a snapshot rebuild or a GPU run.
- **Not run:** written and unit-tested, but the group decided not to run it in this study; no result of it is reported.
- **Not done:** deliberately left out; the reason is given.

## 1. At a glance

| # | Topic | Before (draft, pilot) | Now | Status |
|---|---|---|---|---|
| M1 | Test set | newest 3 dates of manifoldcf and cayenne (already opened) | newest 3 dates of the **12 hand-labelled projects**; manifoldcf and cayenne are the pilot | Done |
| M2 | Label | `label` (any change by a fix commit) | **`label_clean`** (a hand-labelled bug-fix line changed the file); `label` as a sensitivity check | Done |
| M3 | Evaluation | one split, pooled recall, file bootstrap, ties broken by smaller file | **rolling** (each date trained on all earlier dates of the same project), mean over project-dates, **commit-level** intervals, **random tie-break**, more metrics | Done (commit grouping needs the rebuild) |
| M4 | Baselines | random and the placebo | **7 simple rankings** on every date | Done |
| M5 | Win rule | 2 points of recall, 6 comparisons | rule from a **power simulation**; **one primary comparison** in PROTOCOL.md; test guarded until frozen | Done (rule still TBD) |
| M6 | Base model | LightGBM, 200 trees, 31 leaves | candidates: **small LightGBM with early stopping**, **logistic regression**, small LightGBM on percentiles; draft kept | Done; the group chose **small LightGBM + Equation 1** (2026-12-19, V16) |
| M7 | Ranking | Equation 1 | **score per line**, Equation 1 and **classify-before-sort** compared | Done |
| M8 | Open-report arm | – | bug reports open on the date + up to 20 candidate file paths | **Not run** in this study (time); code kept |
| M9 | History-text arm (**the main arm**) | 6 facts, summed | redone: **commit-type shares** + 3 fix-item facts; workaround, revert and unlinked fix dropped | Done; run on the 12 projects with hosted answers (2026-12-19): **FAIL** (provisional: the study's model is Qwen3-8B) |
| M10 | Fact form | sums of probabilities | **any** (max) and **share** (mean); values below 0.001 set to 0 | Done |
| M11 | Prompts and masking | answer before evidence, "quote" placeholder, pilot keys only | **evidence first**, no placeholder, **all 12 projects' keys masked** | Done (hand check not done) |
| M12 | Re-scoring | 2 re-scoring models + swap rules | **one model on all files**; LLM facts are extra columns (0 if none) | Done |
| M13 | Controls | control model + non-retrained placebo | **counts, 3 random columns, non-LLM version, rounded, retrained shuffles** | Done |
| M14 | Budget and picking | ridge selectors A/B/C, 10% of files | **budget curves** at 5, 10, 20, 50 and 100% of files: the files with the **highest base score** against **random** files; one LLM run; no ridge | Done |
| M15 | Other signals | – | fix recency, design-pattern roles, code-reading signals: **not adopted** | Not done (by design) |

## 2. The changes, one by one

### M1. Test set: the 12 hand-labelled projects
- **Before:** the test was the newest 3 dates of manifoldcf and cayenne. It was opened on 2026-12-15, before the open decisions were settled.
- **Now:** the test is the newest 3 dates of ant-ivy, commons-math, wss4j, commons-configuration, commons-vfs, opennlp, commons-compress, parquet-mr, giraph, commons-jcs, commons-net and santuario-java (36 project-dates). manifoldcf and cayenne are the **pilot**: reported separately, on `label` only.
- **Why:**
  - The pilot test is open, so it can no longer choose anything.
  - It had 6 dates and 64 independent fix groups, and one manifoldcf file was worth 2.6 points of recall (A4, A5).
  - The 12 projects are already built and hand-labelled, and their newest dates are closed.
- **Code:**
  - `01_data/eda/common.py`: `METHOD_PROJECTS`, `PILOT_PROJECTS`, `STUDY_PROJECTS`. `PROJECTS` stays the pilot, so the draft scripts are unchanged.
  - Every new runner defaults to the 12 projects; `--pilot` switches to the pilot.

### M2. Main label: `label_clean`
- **Before:** `label`: any change by a validated fix commit.
- **Now:** `label_clean` is the default everywhere. `label` is the secondary label (PROTOCOL.md `secondary_label`).
- **Why:** tangled and mechanical fix commits made many files "buggy" at once. Three commits touched 249 of 350 cayenne positives on one date. A package rename made 42 of 50 santuario-java files positive on one date (B2).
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
  - **Each project's models are trained on that project's own dates only** (`training: per_project` in PROTOCOL.md). A second mode, `--training all_projects` (one model trained on the dev rows of all 12 projects dated before the evaluated date, shared by every project), exists only for a check and is not the study's setting (M6, M9). Code: `--training` and `--out` in `04_eval/study.py` (`training_rows`), `harness.evaluate(train_df=..., fit_cache=...)`, `budget.evaluate_budgets`, `arm_controls.shuffled_recall`, `evaluate_final.fixed_training` (in that mode, no test row of any project would enter the pool).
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
  - `04_eval/metrics.py`: `date_metrics` and `popt`. The old functions are kept unchanged for the draft scripts.
  - `01_data/build_snapshots.py`: two new columns, `label_fix_commits` and `label_clean_fix_commits` (the fix commits behind each positive).
- **Note:** snapshot files built before this change have no fix-commit columns. The intervals then treat each positive as its own group, and the output says so: `grouped_by_commits = False`. Rebuild the snapshots (PLAN.md, Phase 1) to get commit-level intervals.
- **Checked:** in fixed-split mode, with the draft model, Equation 1 and the old tie rule, the harness reproduces `evaluate_base.py`'s per-date recall exactly. For example, manifoldcf has recall 0.20, 0.33, 0.44 and 0.25 on its four middle dates, with 16, 44, 109 and 61 files read, in both.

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

### M5. Win rule from a power simulation, one primary comparison, guarded test
- **Before:** "C beats A and the placebo by 2 points"; three swap rules and six comparisons were reported.
- **Now:**
  - `04_eval/power.py` simulates the 36 test dates from the dev dates, keeping how positives clump into fix commits. It prints the smallest difference that would be detected with power ≥ 0.8, in recall and in files per date. That difference is the lowest allowed value of `win_rule_recall`.
  - PROTOCOL.md states **one** primary comparison: `<main_arm>:llm` against `base`.
  - Every script that reads test labels calls `protocol.assert_frozen()`:
    - `dev_data.load_test`;
    - `build_snapshots.py --open-test`;
    - `evaluate_final.py`.

    It refuses unless PROTOCOL.md says `Status: FROZEN` and has no uncommitted change.
- **Why:** 2 points was less than one manifoldcf file (A5). Many comparisons on few positives make one look good by chance (A3, G3).
- **Code:** `04_eval/power.py`, `protocol.py`, `PROTOCOL.md`.
- **Pilot run (dev dates, old label):** the smallest detectable difference was 0.10 recall (about 1.5 files per date). This is only a check that the code runs. The real value comes from the 12 projects.
- **12 projects (2026-12-19), and a flaw:** the simulation gives 0.04 (reference recall 0.287, small LightGBM + Equation 1), but it overstates the power. The simulated new method finds every positive the reference finds (the same random draw per fix commit), so its difference can never be negative; real rankings also lose files (`llm` is worse than `base` on 18 of 88 dev dates). As a rough guide, the dev interval of `llm` − `base` (±0.041 over 88 dates) gives about 0.09 for 36 test dates (with logistic regression + per line as the base: ±0.058, about 0.13). `power.py` must be fixed before `win_rule_recall` is set (PLAN.md, step 4).

### M6. Base model: smaller, regularised candidates
- **Before:** LightGBM with 200 trees, 31 leaves, at least 20 files per leaf and no early stopping. It memorises: AUC 0.98 on training files against 0.74 and 0.67 on dev dates (C1).
- **Now:** four learners, all with fixed settings (not tuned):

  | Name | What it is |
  |---|---|
  | `draft` | the draft model, unchanged (kept as the reported draft model) |
  | `small` | LightGBM with 4 leaves, at least 50 files per leaf, L2 penalty 10; the number of trees is chosen by early stopping on the last training date (at most 300, patience 20), then the model is refit on all training dates |
  | `small_pct` | `small` on the six facts turned into percentiles within each date (against drift, B5) |
  | `logreg` | logistic regression on log(1 + fact), standardised, L2 penalty 1 (plain numpy, no scikit-learn) |

- **Choice:** `04_eval/select_base.py` evaluates all 4 learners × 3 rankings, plus the simple rankings, rolling over the middle dates:
  1. it finds the best pair;
  2. it keeps the pairs whose interval against the best includes 0;
  3. it takes the simplest of those;
  4. it checks that the choice beats **every** simple ranking.

  If the choice fails step 4, the LLM arms still use the chosen learner and ranking, and the best simple ranking is added as a row that the `llm` row must also beat (section 5). The group copies the choice into PROTOCOL.md.
- **Why:** one untuned small setting raised the no-LLM control's AUC by 0.05 to 0.17 (plan, section 2.1).
- **Code:** `03_models/learners.py`, `04_eval/select_base.py`; `04_eval/base_models.py` and `03_models/model_io.py` (the per-project table and the shared models).
- **Pilot run (dev dates, old label):**
  - mean recall at 20% of lines: draft + Equation 1 0.261, small + per line 0.336, logreg + per line 0.386;
  - the best simple ranking, changes in 12 months per line, scored 0.369.

  With only 10 project-dates, no pair beat every simple ranking. This is why the step 4 rule exists.
- **commons-math and wss4j (2026-12-19; dev dates, `label_clean`, 18 project-dates, file-level intervals):** mean recall at 20% of lines.

  | Learner | `eq1` | `per_line` | `cbs` |
  |---|---|---|---|
  | `draft` (LightGBM, 200 trees) | 0.310 | 0.315 | **0.368** (best) |
  | `small` (LightGBM) | 0.273 | 0.354 | 0.280 |
  | `small_pct` | 0.219 | 0.280 | 0.270 |
  | `logreg` (logistic regression) | 0.205 | **0.307** (choice) | 0.298 |

  - **The choice is logistic regression + per line:** the simplest pair whose interval against the best (draft + cbs) includes 0. Its difference to the draft model as it was run (draft + Equation 1) is −0.003 (−0.155 to +0.141).
  - **By project:** commons-math 0.389, wss4j 0.226. With Equation 1, logistic regression drops to 0.187 and 0.224.
  - **Cost:** per line reads many small files: 309 files per date on average, against 98 for draft + cbs at the same 20% of lines.
  - **It fails step 4:** it beats random and largest-first, but not smallest-first, changes in 12 months (count or per line), or past fixes (count or per line). The best simple ranking is past fixes per line, 0.301. So the history arm (M9) and the budget curves (M14) use logistic regression + per line, with `past_fixes_per_line` as a row the `llm` row must also beat.
- **All 12 method projects (2026-12-19; release of 2026-12-17, dev dates, `label_clean`, 88 project-dates with a positive, file-level intervals; `04_eval/base_models.py`):** mean recall at 20% of lines.

  | Learner | `eq1` | `per_line` | `cbs` |
  |---|---|---|---|
  | `draft` (LightGBM, 200 trees) | 0.255 (the report's setup) | 0.281 | 0.243 |
  | `small` (LightGBM) | **0.287** (best) | 0.215 | 0.214 |
  | `small_pct` | 0.245 | 0.221 | 0.203 |
  | `logreg` (logistic regression) | 0.236 | 0.231 (choice) | 0.211 |

  - **No pair is clearly better than the report's setup** (draft + Equation 1): every interval against it includes 0.
  - **LightGBM against logistic regression:** with the same ranking, the report's LightGBM is ahead on all three rankings pooled, and with per line on 8 of the 12 projects. None of these differences is clear.
  - **A simple ranking does best:** past fixes, 0.314 with 23 files per date, is ahead of every learned pair pooled (+0.056 against the report's setup, −0.006 to +0.118). On 8 of the 12 projects the best simple ranking beats the best learned pair.
  - **The Phase 3 rule picks logistic regression + per line again:** 10 of the 12 pairs are "as good as the best", so the simplicity order decides. The rule's pick is 0.056 below the best (−0.126 to +0.014), reads 126 files per date against 19 for small + Equation 1, and beats none of the 7 simple rankings with an interval above 0, not even random (0.197).
  - **The group chose small LightGBM + Equation 1 instead (2026-12-19; deviation V16; `base_learner: small`, `ranking: eq1` in PROTOCOL.md).** Why:
    - with 10 of 12 pairs "as good", the rule came down to "take the simplest"; logistic regression + per line was in that set only because its results vary more from date to date (logistic regression + Equation 1, at 0.236, was not);
    - small + Equation 1 is the best pair on the main metric, reads about 19 files per date instead of 126, and has a much higher average precision (0.184 against 0.043);
    - it clearly beats random (+0.090), smallest first (+0.096) and largest first (+0.110); it does not clearly beat the change and past-fix rankings, and past fixes is 0.025 ahead of it (−0.028 to +0.079), so the `llm` row must also beat past fixes.
  - **Against it:** its lead over the rule's pick is not clear (+0.056, −0.014 to +0.126), it comes mostly from commons-jcs and commons-vfs, and it is behind on ant-ivy, commons-math and commons-net. The best of 12 pairs is also likely to be a little lucky.
  - The decision was made on Phase 3 results, after the history arm had been run with the rule's pick (which failed); both runs are reported (M9).
  - `select_base.py` now writes both: `rule_choice` (the rule's pick) and `choice` (the pair from PROTOCOL.md), and checks step 4 for the pair used; `arm_controls.py` refuses a Phase 3 file written for another base.
  - **Shared models:** each learner fit once per project on all its dev dates (what the final test would use), saved as LightGBM text files and logistic-regression JSON with a manifest per project, a README, in `release_2026-12-19/base_models/` (committed on purpose; a zip is also written to `outputs/base_models/`). `select_base.py`'s choice file is not changed by this run.
- **One model for all 12 projects (2026-12-19; dev dates, `label_clean`; `04_eval/pooled_training.py`):** the same learners, rankings, dates and tie-breaks, but the model of date d is trained on the dev rows of all 12 projects dated before d (up to 66,485 rows and 1,780 positives) instead of the project's own rows.
  - **LightGBM does not change:** every interval includes 0 (the report's setup 0.255 → 0.252).
  - **Logistic regression + per line gains:** 0.231 → 0.297, +0.066 (+0.012 to +0.120), Wilcoxon p 0.007; better on 10 of the 12 projects. This is 1 of 12 comparisons, so one interval above 0 could be chance.
  - **A project unlike the others can lose:** giraph, the largest, falls from 0.521 to 0.125 with the report's setup.
  - Not adopted: it is a check. Each project keeps its own models (`training: per_project`). The LLM arm was also run this way on 2026-12-19, as a check (M9).
- **Why the best model changes from project to project:** mostly noise. A project-date has 4 to 15 positives, and the best of the 12 pairs on one half of a project's dates is the best on the other half only 17% of the time (chance 8%; `release_2026-12-19/analysis/winner_stability.txt`).

### M7. Ranking: score per line, with Equation 1 still reported
- **Before:** Equation 1, score / (1 + size percentile). Its order is almost the plain score order (rank correlation 0.99), so a few huge files use up the budget (C2).
- **Now:** three rankings are compared in Phase 3:
  - `per_line`: score / lines of code;
  - `eq1`: the draft's Equation 1;
  - `cbs`, classify before sort: the top 20% of files by score are read smallest first, then the rest by score. This answers the known trap of score per line, which reads many tiny files (C3).

  "Files read" is reported next to recall.
- **Code:** `04_eval/baselines.py` (`MODEL_RANKINGS`).

### M8. Open-report arm: bug reports open on the date, matched to file paths
> **Not run in this study (group decision, 2026-12-19).** Left out for time; no result of this arm will be reported. Everything below is written and unit-tested and stays as a documented design. Running it would also need an export with status events, which the 2026-12-19 export does not have. On the pilot, an upper bound of its go/no-go number (dev positives fixed for a report *created* before the date) was 24.1%, already under the 25% threshold (cayenne 39%, manifoldcf 6%).

- **Before:** the LLM read each file's history (fix items and commit messages). All files of one commit got the same answer (D1, D10).
- **Now:** for each bug report that was **open on date d**, the LLM reads the report as it stood on d and a numbered list of up to 20 **candidate file paths** (no file content). It answers:
  - `clues`, the report's own words that point to the fault (written first);
  - `code_bug`: is this a bug in the project's Java code?
  - `F01` … `F20`: would a fix for this report change this file?

  Per (report, file), q = P(code_bug) × P(F = yes), with values below 0.001 set to 0. The facts per file and date are:

  | Fact | Meaning | LLM? |
  |---|---|---|
  | `n_reports` | open reports that list the file as a candidate | no (in every control row) |
  | `report_p_max` | the largest q | yes |
  | `report_share` | share of those reports with q > 0.5 | yes |
  | `report_p_sum` | sum of q | yes, sensitivity check only |

- **Why:**
  - **The label asks this.** A positive is a file that gets a fix in the next 6 months, and many of those fixes answer reports that are already open.
  - **It is file-specific,** unlike history text.
  - **It is information the six facts don't have.**
  - **It needs no code:** paths and pasted stack traces only, which the group decided are not code (decision 1, 2026-12-19).
- **The steps and their code:**

  | Step | Code | Notes |
  |---|---|---|
  | Export the change events of status, resolution and type | `01_data/export_tables.py` | needs MongoDB; writes `event_fields.csv` to show which fields exist |
  | Which reports were open on each date | `02_llm/open_reports.py` | status, resolution and type rebuilt **as of d** from the events (B9); the hand-validated type is not used, because it was set years later |
  | Go/no-go: share of dev positives fixed for an already open report | `02_llm/checks/open_report_coverage.py --coverage` | **go if ≥ 25%**, otherwise the arm is dropped |
  | Candidate files per report | `02_llm/report_candidates.py` | in order: files in a stack trace, files changed by earlier commits that mention the report, class names in the text, then path search (BM25); the final list is shown **sorted by path**, so the search order does not anchor the LLM |
  | LLM inputs | `02_llm/report_inputs.py` | report text as of d, keys masked, cut at 2,500 tokens |
  | Candidate recall | `open_report_coverage.py --candidates` | improve the search first if below 60% |
  | LLM run | `02_llm/run_qwen.py --arm reports` | prompt `report_files` v1, schema cut to each report's candidates, `max_tokens` 400 |
  | Facts | `02_llm/report_facts.py` | runs without answers too (non-LLM facts only) |
  | Localisation quality | `open_report_coverage.py --quality` | the LLM's hit@1 and hit@3 against the search order |

- **Status:** Ready, needs data. It needs the re-export with status events (MongoDB) and a GPU run. The parts that need no data are unit-tested: the as-of logic, stack frames, class-name rules, search, facts and schema.

### M9. History-text arm: redone; the main arm
- **What the LLM reads is unchanged:** each file's recent commits and its past fixes (with the bug reports they fixed). What changed is what is taken from the answers.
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
  - The study still owes an honest answer to "does reading history text help?".
- **Code:** `02_llm/history_facts.py` (new; the draft's `llm_facts.py` is kept to reproduce the draft results) and `02_llm/prompts/`.
- **Pilot runs (dev dates, old label):** the arm fails its controls both times, as expected. It is reported as a negative result.
  - With the draft prompts' saved answers (Qwen3-8B): llm 0.363 against base 0.386, counts 0.383 and keyword version 0.423.
  - With the new prompts, on the hosted Qwen3.5-9B (2026-12-19; a deviation, see LLM backend under section 3): llm 0.394 against base 0.386 (difference +0.008, interval −0.07 to +0.09), counts 0.383 and keyword version 0.423. 10% of the 40 shuffles reach llm. Among files with the same number of commits, only the "fix" share carries a signal (AUC 0.61; keyword version 0.58); the three fix-item facts are at chance (0.50–0.52).
- **commons-math and wss4j (2026-12-19; dev dates, `label_clean`, hosted Qwen3.5-9B; 4,851 inputs, $0.23, no failures):** the arm fails its controls again, but less clearly.
  - Every model row is logistic regression + per line, the Phase 3 choice (M6), refit for each project and date; `base` is that model without the LLM facts.
  - llm 0.373 against base 0.307: difference +0.066, interval −0.034 to +0.185, Wilcoxon p 0.15. The interval is file-level, because the 2026-12-17 release has no fix-commit columns.
  - The controls: counts 0.296, keyword version 0.320, rounded 0.375, random3 0.258, best simple ranking `past_fixes_per_line` 0.301. llm beats only random3.
  - None of the 40 shuffles reaches llm (mean 0.297, max 0.359). So the real answers do more than three extra columns of noise; the gain is just too small for 18 project-dates (the smallest detectable difference here is 0.12).
  - By project: commons-math 0.389 → 0.420, wss4j 0.226 → 0.327. Most of the gain is wss4j.
  - Among files with the same number of items: "fix" share 0.55 (keyword version 0.52), "cleanup" share 0.46, high-risk kind 0.53, partial fix 0.44, cause unclear 0.51.
- **All 12 method projects (2026-12-19; dev dates, `label_clean`, 88 project-dates, file-level intervals; each project's own models; hosted Qwen3.5-9B, 14,491 answers, run `openrouter-20261219T144828Z`, $0.51 for the 9,627 new ones; no hand check yet):** **FAIL**.
  - **Provisional:** the study's model is Qwen3-8B (group decision 2026-12-19); this run is redone with its answers.
  - Every model row is small LightGBM + Equation 1, the group's base (M6), refit for each project and date.
  - llm 0.289 against base 0.287: +0.003 (−0.040 to +0.042). counts 0.287, random3 0.263, keyword version 0.277, rounded 0.298, past fixes 0.313 (llm −0.021, −0.082 to +0.038). llm clearly beats none of them.
  - 5.0% of the 40 shuffles reach llm (mean 0.264, max 0.299); the rule needs fewer than 5%.
  - counts equals base: the item counts repeat `changes_12m` and `past_fixes` (equal in 97% and 99% of rows on commons-math; rank correlation 1.0), so a tree makes the same splits.
  - By date: llm better on 25, tied on 45, worse on 18. By project: llm ahead on 7 of 12, by at most 0.077 (wss4j, parquet-mr); commons-net and opennlp lose most (−0.046).
  - At the top of the list llm is worse: recall at 10% 0.126 against 0.175; average precision 0.160 against 0.184.
  - Among files with the same number of items (independent of the base): "fix" share 0.540 (keyword 0.516), "cleanup" share 0.456, every fix-item fact 0.48–0.51.
  - **Sensitivity, `label`:** llm 0.257 against base 0.281 (−0.024, −0.069 to +0.018); 47.5% of the shuffles reach llm; past fixes clearly ahead of llm (+0.055, +0.005 to +0.109). FAIL.
  - **The earlier run with the rule's pick as the base** (logistic regression + per line; `12_projects_base_logreg_per_line/`): llm 0.260 against base 0.231, +0.029 (−0.029 to +0.086); 2.5% of the shuffles reach llm; past fixes 0.314 (llm −0.050, −0.125 to +0.023); the largest gains where that base was very weak (commons-jcs 0.064 → 0.215, commons-vfs 0.083 → 0.233, giraph 0.088 → 0.199). On `label` +0.004. FAIL. Its llm (0.260) stays below small + Equation 1 without the LLM (0.287).
  - **Check, not the study's setting: one model for all 12 projects** (`--training all_projects`; logistic regression + per line, the best pair there): base 0.297, llm 0.283 (−0.014, −0.059 to +0.029), 32.5% of the shuffles reach llm; FAIL.
  - **Together:** the LLM facts mostly make up for a weak base model. A stronger base without the LLM, small + Equation 1 per project (0.287) or logistic regression trained on all projects (0.297), is level with or above every row with the LLM facts.
  - Tables: `release_2026-12-19/history_arm/12_projects/`, `12_projects_base_logreg_per_line/` and `12_projects_check_one_model_for_all/`; the release README, section 5.

### M10. Facts as "any" and "share", near-zero set to 0
- **Before:** sums of answer probabilities (deviation D4).
- **Now:** history facts are max ("any") and mean ("share") over the file's items. Report facts are max and the share above 0.5. Probabilities below 0.001 are set to 0. Sums are kept only as a sensitivity row (`llm_sum`, report arm).
- **Why:**
  - Sums grow with the number of items (D3).
  - Their advantage came from differences between values like 10⁻¹⁶ (D4) and from an overfit control (D5).
- **Code:** `02_llm/history_facts.py`, `02_llm/report_facts.py`.

### M11. Prompts and masking
- **Before:**
  - the answer came before the evidence, and the output template held the word "quote" (40% of commit answers copied it, D8);
  - issue keys were masked for the pilot projects only (B7).
- **Now:**
  - Every prompt asks for the evidence first: `<question>_quote` fields, or `clues`. There is no placeholder text.
  - `llm.parse_response` still reads the draft's answers, so the saved responses stay valid.
  - The issue keys of all 12 projects are masked (`IVY-`, `MATH-`, `WSS-`, `CONFIGURATION-`, `VFS-`, `OPENNLP-`, `COMPRESS-`, `PARQUET-`, `GIRAPH-`, `JCS-`, `NET-`, `SANTUARIO-`), plus every key prefix found in the exported issues. `WSS4J-` is masked too: one wss4j commit message misspells its key as "WSS4J-126" (found on the 2026-12-19 export).
- **Prompt versions:** `fix_item` v3, `commit_message` v2, `report_files` v1, each with its SHA-256 in `versions.json`. The old versions are listed in its history.
- **Code:** `02_llm/build_inputs.py` (`KNOWN_PREFIXES`, `key_pattern`), `02_llm/prompts/`, `02_llm/llm.py`.
- **Not done:** the hand check of a new sample before the full run (kappa ≥ 0.6). It needs two people (PLAN.md, Phase 4b).
- **Not masked (found 2026-12-19):** git commit hashes, SVN revision numbers, URLs, `#` references and e-mail addresses. They reached the LLM in 462 of 4,851 commons-math and wss4j inputs (9.5%; 396 of the 516 past-fix inputs) and 581 of 4,341 pilot inputs (13.4%), mostly in bug-report comments. The group decided not to re-run: it is reported as a threat to validity, and the remaining projects keep the same masking.

### M12. Re-scoring: one model, no swap rules
- **Before:** one re-scoring model per kind of history, and a raw, quantile or ratio rule to swap re-scores into the base ranking.
- **Now:** one model on all files: the Phase-3 learner with the six facts plus an arm's columns, set to 0 where a file has none. Its score goes straight into the Phase-3 ranking.
- **Why:**
  - The separate models were on different scales: the re-score was below the base score for 60–87% of the same files (E1).
  - The quantile rule needed the LLM for every file in the pool (E2).
  - The ratio rule multiplied by 0.01 to 35 (E3).
  - The pools handed out different scores (E4).
- **Code:** `04_eval/arm_controls.py`, `04_eval/evaluate_final.py`. They use `harness.Method(learner, columns, ranking)`.

### M13. Controls for any LLM gain
- **Before:** a control model without the LLM facts, and a placebo that shuffled facts within a date and was not retrained in the final test (D6).
- **Now:** for each arm, `04_eval/arm_controls.py` trains these rows, all with the same learner, ranking and tie rule:

  | Row | Columns | Rules out |
  |---|---|---|
  | `base` | the six facts | – |
  | `counts` | + item counts | "it's just the number of items" (D2) |
  | `random3` | + counts + 3 random columns | "extra columns alone help" (D5) |
  | `nonllm` | + counts + the non-LLM version (keyword rule; for reports: mentions, stack frames, earlier commits, search top 3) | "no LLM needed" |
  | `rounded` | + counts + LLM facts rounded to 2 decimals | "the gain lives in near-zero digits" (D4) |
  | `llm` | + counts + LLM facts | – |
  | `shuffled` × 40 | + counts + LLM facts shuffled within (date, item count), or among one report's candidates; **retrained each time** | "the content of the answers doesn't matter" (D6) |
  | `llm_sum` (reports) | + counts + the sum | sensitivity only |

- **Pass rule:**
  - `llm` beats `base`, `counts`, `random3` and `nonllm` (interval above 0);
  - `rounded` still beats `counts`;
  - fewer than 5% of the shuffles reach `llm`.
- **Extra analyses:**
  - history arm: the AUC of each fact *within files of the same item count*;
  - report arm: recall counting only positives that were not fixed in the previous 12 months.

### M14. Budget: simple picking at five budgets, no selector (revised 2026-12-19)
- **Draft:** two ridge selectors predicted, per file, the benefit of reading its fixes or its commits. Methods A, B and C read 10% of the files.
- **First version of this branch:** paused; no budget at all.
- **Now:** budget curves. On each evaluation date, for each budget b in 5, 10, 20, 50 and 100% of files:

  | Step | Rule |
  |---|---|
  | Files that can be read | at least one recent commit or past fix (`n_commit_items` + `n_fix_items` > 0) |
  | How many are read (K) | b × the production files on the date, rounded down, at least 1, at most the readable files |
  | **top** | the K readable files with the **highest base-model score** (the raw score, not the size-adjusted ranking); ties: smaller file, then path |
  | **random** | K readable files drawn at random; 20 draws per date (seed `seeds.BUDGET`), averaged |
  | Score of a picked file | the `llm` model of Phase 5 (six facts + counts + LLM facts) |
  | Score of a readable file that was **not** picked | the `counts` model (six facts + counts): the same learner on the same rows, without the LLM facts, because its answers are hidden |
  | Score of a file with nothing to read | the `llm` model: its LLM facts are 0 and known without any LLM call |
  | Ranking, tie rule, dates | as in Phase 5 (the Phase-3 ranking, random tie-break, rolling over the middle dates; trained on all dev dates in the test) |

  So the 100% budget **is** the `llm` row, and a budget changes only whose LLM answers are used.
- **The LLM runs once.** It reads every readable file at every date; smaller budgets reuse the saved answers. This is the paper's "offline run, then simulate the budget" design, without the selectors.
- **Reported per budget (secondary):**
  - the recall at 20% of lines of top and random, with `base`, `counts` and `llm` as references;
  - top minus random, with a commit-level 95% interval, Wilcoxon and Cliff's delta;
  - random's spread over its 20 draws;
  - what the LLM read: the files (K), the share of readable files, and the LLM items (the calls a team would pay for).
- **Why:**
  - **It keeps the paper's question** (where is a limited LLM budget best spent?) without a learned selector. The ridge selectors' targets were at least 97% zeros, their R² was below 0 on left-out dates (F1), and their dev numbers used later dates (F2).
  - **Random picking is the fair comparison:** same K, same models, only the choice of files differs.
  - **The raw base score is the obvious rule a team would use** ("read the files most likely to need a fix"), whatever their size.
  - **The counts model for hidden answers** keeps the two scores on one scale. A single LLM model with 0 in place of hidden answers would read 0 as "the LLM said no to everything" and move those files for reasons unrelated to reading. Mixing the base model with a re-scoring model had a scale gap of 60–87% of files (E1).
  - **One run is realistic here:** reading every pilot history took about 7 GPU-minutes (A1), or $0.23 on the hosted backend.
- **Pilot run (dev dates, old label, hosted Qwen3.5-9B answers):** no budget shows a difference. Top minus random is +0.010 at 5%, −0.008 at 10%, +0.008 at 20% and +0.002 at 50%; no interval lies above 0, and the curve stays between `counts` (0.383) and `llm` (0.394). At the same K, the top-scored files have about 2.4 times as many history items as random files (5%: 485 against 202), so equal file budgets are not equal LLM costs (A2).
- **commons-math and wss4j (2026-12-19; dev dates, `label_clean`, file-level intervals):** top picking is ahead of random picking at every budget, but no interval lies above 0.
  - The models are logistic regression + per line (the Phase 3 choice); top picking uses that model's raw base score.
  - Top / random: 5% 0.331 / 0.295 (+0.036, −0.021 to +0.105); 10% 0.315 / 0.294 (+0.021, −0.033 to +0.081); 20% 0.344 / 0.300 (+0.044, −0.020 to +0.115); 50% 0.357 / 0.334 (+0.023, −0.031 to +0.082); 100% 0.373 (llm). counts is 0.296.
  - Items read, top against random: 274 vs 106 at 5%, 478 vs 216 at 10%, 772 vs 437 at 20%, 1,351 vs 1,087 at 50%, of 1,841 at 100%. At 20%, top reads 42% of the items.
- **All 12 method projects (2026-12-19; each project's own models, small LightGBM + Equation 1, hosted answers, provisional):** top picking is ahead of random picking at every budget, but no interval lies above 0.
  - Top / random: 5% 0.282 / 0.278 (+0.005, −0.030 to +0.040); 10% 0.292 / 0.272 (+0.020, −0.012 to +0.052, Wilcoxon p 0.006); 20% 0.291 / 0.269 (+0.022, −0.008 to +0.050); 50% 0.289 / 0.275 (+0.015, −0.001 to +0.031); 100% 0.289 (llm). base and counts are 0.287.
  - Every point is within 0.02 of base.
  - Items read, top against random: 133 vs 55 at 5%, 227 vs 113 at 10%, 372 vs 227 at 20%, 643 vs 554 at 50%, of 818 at 100%.
  - With the rule's pick (logistic regression + per line) as the base: top / random at 20% 0.270 / 0.235 (+0.036, −0.004 to +0.077); 100% 0.260; base 0.231.
  - Check with one model for all projects: top and random level at every budget (−0.016 to +0.007), all below that base (0.297).
- **Code:** `04_eval/budget.py` (dev run and the functions), `04_eval/evaluate_final.py` (`run_budgets`, on the test dates), `reproduce.py` stage `budget`, settings `budgets` and `budget_draws` in PROTOCOL.md.
- `03_models/selector.py` and `rescore_model.py` stay only to reproduce the draft results.

### M15. Ideas not adopted
Fix recency, design-pattern roles from class names, and history signals that read the file's own changes are not implemented. The reasons are in the plan, section M15.

## 3. What did not change
- **Data rules:** snapshot dates, file selection, the six facts and the label rules (`01_data/DATA_RULES.md`). The rebuild only **adds** the two fix-commit columns; `check_rebuild_vs_existing.py` checks that everything else is identical.
- **LLM setup:** Qwen3-8B-AWQ at the pinned revision, vLLM 0.35.0, greedy decoding and the response cache. Probabilities still come from logprobs (`llm.value_probs`). **The study's answers come from this model (group decision 2026-12-19).**
- **LLM backend for machines without a GPU (added 2026-12-19):** `02_llm/run_openrouter.py` sends the same inputs, prompts and schemas to one fixed OpenRouter provider (`02_llm/llm_config_openrouter.json`: `qwen/qwen3.5-9b`, `primeintellect/bf16`, thinking off, temperature 0, top-20 logprobs). It writes the same `answers.parquet`, so everything after it runs unchanged. **It is not the pinned model** (another model, a hosted server, no seed), so results from it are a deviation and must be reported as such. Every LLM result of 2026-12-19 used it and is provisional. The API key is read from `OPENROUTER_API_KEY` and is never saved.
- **The history-arm inputs:** the same items, except the wider masking.
- **The draft scripts:** `base_model.py`, `evaluate_base.py`, `rescore_model.py`, `selector.py`, `final_labels.py`, `final_test.py` and `llm_facts.py` still run unchanged, so the draft results stay reproducible.
- **Seeds:** in `seeds.py`. Three were added: `POWER`, `CONTROLS` and `BUDGET`.

## 4. Not implemented, and why

| Item from the plan | Why not |
|---|---|
| Open-report arm (M8) | Not run in this study (group decision 2026-12-19, time). Code kept and unit-tested; `reproduce.py --with-reports` |
| A learned selector (ridge or any other model) for M14 | Dropped: files are picked by the base score or at random (M14) |
| B1: pilot test labels with git renames (`04_eval/final_labels.py`) | Post-mortem only; it changes nothing in the new test |
| M11 hand check before the full run | Needs two people; the sample and kappa are a manual step (PLAN.md, Phase 4b) |
| H3: committed data (`release_2026-12-15/`, `final_dates_test/labels/`) | A group decision; this branch adds no data |
| B3: a second, SZZ-based label | Threat to validity only; the SZZ field in the 2.2 dump must be checked first |
| Jev-style decision models, trained decision-tree controls | Discussed and dropped |

## 5. Where the code differs from the plan

| Plan | Code | Why |
|---|---|---|
| Mask every key with `\b[A-Z][A-Z0-9]+-\d+\b` | A list of known prefixes plus the prefixes found in the exported issues | The generic pattern also masks `UTF-8`, `ORA-01754` and `LICENSE-2.0`, which carry meaning |
| `llm` must beat every row, `rounded` included | `rounded` must still beat `counts` | `rounded` is nearly the same as `llm` by design, so "beat it" would fail every time; the plan's intent ("the gain is not in near-zero digits") is what is tested |
| If the base choice beats no simple ranking (M6 step 4), the LLM arms build on the best simple ranking | The arms keep the chosen learner and ranking; the best simple ranking is added as a row the `llm` row must also beat, and the verdict says whether it did | A simple ranking such as past fixes per line has no model to add LLM facts to. Comparing against it keeps the plan's point: an LLM gain must also beat the best cheap ranking |
| 40 retrained shuffles | 40 in Phase 5; `test_shuffles: 20` on the test dates | Test-time cost; set in PROTOCOL.md, so it can be raised before the freeze |
| `03_models/candidates.py`, `02_llm/candidates.py`, edit `llm_facts.py` | `03_models/learners.py`, `02_llm/report_candidates.py`, new `02_llm/history_facts.py` | Names say what the files hold; the draft's `llm_facts.py` stays to reproduce the draft |
| `reproduce.py` stages `llm-facts`, `rescore`, `evaluate`, `final-test` | Stages `project-checks`, `select-base`, `power`, `history-facts`, `arm-history`, `budget`, `final-test`; the report stages (`open-reports`, `report-coverage`, `report-inputs`, `report-run`, `arm-reports`) only with `--with-reports` | They follow the phases of the plan |
| Phase 6: a selector with a token budget | Budget curves with simple picking (`04_eval/budget.py`) | Group decision of 2026-12-19: no learned picking (M14) |
| Phase 7 test script name | `04_eval/evaluate_final.py` | Named like `evaluate_base.py`; a `test_*.py` name would be collected by pytest |
| Python 3.13.1 | The local `.venv` on this machine was made with 3.14.0 (the only Python installed) | The code runs on both. The `env` stage and `test_repro.py`'s version test fail on 3.14, as they should; use 3.13.1 for the real runs |

## 6. How it was checked
- **Unit tests:** `04_eval/test_study.py` (39 tests) and `02_llm/test_reports.py` (20 tests), both on made-up data. `02_llm/test_llm.py` (11 tests) was updated to the new prompt layouts, keeps a test that the draft answers still parse, and tests the hosted backend's answer positions. They cover:
  - Popt and the tie rule;
  - the bootstrap's point estimate and its degenerate cases;
  - the exact Wilcoxon test;
  - classify before sort;
  - that rolling mode never trains on the evaluated date or later;
  - the protocol guard;
  - the control rows;
  - the shuffles;
  - open-on-date (reopened reports, a type changed later, missing events);
  - stack frames and class names;
  - masking;
  - saving and reloading every learner (the same scores), and the README's numpy-only recipe for logistic regression;
  - the budget step: how many files a budget reads, top picking and its tie rule, seeded random picking, the fallback to the `counts` model for hidden answers, and that a budget covering every readable file gives exactly the `llm` row;
  - one model for all projects: the `training` setting and `--training`; a model cache is refused without a shared pool; each date's model is fit once and sees only earlier rows of every project (rolling, budget curves); each shuffle retrains on the shuffled pool; the test pool holds no test row and ends before each project's first test date;
  - the base model: the group's pair from PROTOCOL.md replaces the rule's pick and must be a candidate; the history arm takes the past-fixes row only from a Phase 3 file written for its own base.
- **Whole suite (2026-12-19):** 137 tests; 135 pass. The two failures are expected on this machine: the Python-version check (the venv uses 3.14), and the checksum list, because the two hand-labelled release snapshots (commons-math, wss4j) were copied into `data/processed/` for a dev run and are not in the pinned list.
- **End-to-end runs on the pilot data** (dev dates; the test runner with the freeze guard bypassed in a scratch script and made-up settings, nothing committed): `select_base.py`, `power.py`, `project_checks.py`, `history_facts.py`, `arm_controls.py --arm history`, `budget.py` and `evaluate_final.py`. On 2026-12-19 the history arm was rerun with the new prompts through `run_openrouter.py` (4,341 inputs, $0.23, no failures, every answer valid JSON with the evidence first).
- **On commons-math and wss4j (release of 2026-12-17, `label_clean`, dev dates):** `select_base.py` and `power.py`; then, with the text export of 2026-12-19, `build_inputs.py`, `keyword_facts.py`, `run_openrouter.py` (4,851 inputs, $0.23, no failures, every answer valid JSON with the evidence first), `history_facts.py`, `arm_controls.py --arm history` and `budget.py`. Results are under M9 and M14. The release has no fix-commit columns, so every interval of these runs is file-level; the printed headers now say which level was used.
- **On the 12 method projects (release of 2026-12-17, `label_clean`, dev dates):** `base_models.py` and `pooled_training.py` (results under M6); then `select_base.py`, `power.py`, `arm_controls.py --arm history` (both labels) and `budget.py`, first with the rule's pick and then with small LightGBM + Equation 1 (results under M9 and M14). The Phase 3 tables of every rerun are identical to the first. Every table of 2026-12-19 is in `release_2026-12-19/`.
- **On the 12 method projects (2026-12-19; each project's own models):** `select_base.py` (both labels), `power.py`, `run_openrouter.py` (9,627 new requests, $0.51, no failures), `history_facts.py`, `arm_controls.py --arm history` (both labels) and `budget.py`; as a check, the same with one model for all projects. A rerun of the per-project Phase 3 with the new code gave the released tables exactly (12 projects, `label_clean`). Results under M5, M6, M9 and M14.
- **Never run, by decision:** the report arm (M8). Its scripts were only unit-tested; the one number from real data is the pilot upper bound under M8.

## 7. Files

**New:**
- repo root: `protocol.py`, `PROTOCOL.md`, `PLAN.md`, this file;
- `01_data/checks/`: `line_label_coverage.py`, `project_checks.py`;
- `02_llm/`: `history_facts.py`, `open_reports.py`, `report_candidates.py`, `report_inputs.py`, `report_facts.py`, `checks/open_report_coverage.py`, `prompts/report_files.txt`, `prompts/report_files.schema.json`, `test_reports.py`, `run_openrouter.py` and `llm_config_openrouter.json` (hosted backend);
- `03_models/learners.py`, `model_io.py`;
- `04_eval/`: `harness.py`, `stats.py`, `baselines.py`, `study.py`, `select_base.py`, `base_models.py`, `pooled_training.py`, `power.py`, `arm_controls.py`, `budget.py`, `evaluate_final.py`, `test_study.py`.

**Changed:**
- `01_data/`: `build_snapshots.py` (fix-commit columns, `--open-test`), `export_tables.py` (status, resolution and type events), `eda/common.py` (project lists), `make_release.py`, `checks/check_rebuild_vs_existing.py` (the new columns);
- `02_llm/`: `build_inputs.py` (masking), `keyword_facts.py` (`kw_type`), `llm.py` (per-request schema, report fields; answer positions from token byte lengths for the hosted backend), `run_qwen.py` (`--arm`), `llm_config.json` (`report_arm`), `prompts/` (new versions), `test_llm.py`, `checks/open_report_coverage.py` (a clear stop when the fix-commit columns are missing);
- `03_models/dev_data.py` (label choice, `load_test`);
- `04_eval/metrics.py` (`date_metrics`, `popt`), `04_eval/evaluate_final.py` (budget curves on the test dates);
- repo root: `reproduce.py` (stages; report stages behind `--with-reports`), `seeds.py` (`BUDGET`).
