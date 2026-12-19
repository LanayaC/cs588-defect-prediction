# What changed in the method (methodology-v2), and why

This file lists the parts of [`analysis_2026-12-16/IMPLEMENTATION_PLAN.md`](analysis_2026-12-16/IMPLEMENTATION_PLAN.md) that are now in the code. For each change it gives what was done before, what is done now, the reason in one or two lines, and where the code is.
- Full evidence for every reason: the plan, sections 1–2. Weak-point codes such as A4 or D6 refer to its section 1.
- How to run everything, step by step: [PLAN.md](PLAN.md).
- The decisions to freeze before the test: [PROTOCOL.md](PROTOCOL.md).

**Status words used below:**
- **Done:** the code is written and was checked, by unit tests or by a run on the pilot data (manifoldcf, cayenne).
- **Ready, needs data:** the code is written and unit-tested, but it needs data that only exists after a MongoDB re-export, a snapshot rebuild or a GPU run.
- **Not done:** deliberately left out; the reason is given.

## 1. At a glance

| # | Topic | Before (draft, pilot) | Now | Status |
|---|---|---|---|---|
| M1 | Test set | newest 3 dates of manifoldcf and cayenne (already opened) | newest 3 dates of the **12 hand-labelled projects**; manifoldcf and cayenne are the pilot | Done |
| M2 | Label | `label` (any change by a fix commit) | **`label_clean`** (a hand-labelled bug-fix line changed the file); `label` as a sensitivity check | Done |
| M3 | Evaluation | one split, pooled recall, file bootstrap, ties broken by smaller file | **rolling** (each date trained on all earlier dates), mean over project-dates, **commit-level** intervals, **random tie-break**, more metrics | Done (commit grouping needs the rebuild) |
| M4 | Baselines | random and the placebo | **7 simple rankings** on every date | Done |
| M5 | Win rule | 2 points of recall, 6 comparisons | rule from a **power simulation**; **one primary comparison** in PROTOCOL.md; test guarded until frozen | Done (rule still TBD) |
| M6 | Base model | LightGBM, 200 trees, 31 leaves | candidates: **small LightGBM with early stopping**, **logistic regression**, small LightGBM on percentiles; draft kept | Done |
| M7 | Ranking | Equation 1 | **score per line**, Equation 1 and **classify-before-sort** compared | Done |
| M8 | What the LLM reads (main arm) | file histories | **bug reports open on the date + up to 20 candidate file paths** | Ready, needs data |
| M9 | History-text arm | 6 facts, summed | redone: **commit-type shares** + 3 fix-item facts; expected negative | Done (needs a GPU re-run) |
| M10 | Fact form | sums of probabilities | **any** (max) and **share** (mean); values below 0.001 set to 0 | Done |
| M11 | Prompts and masking | answer before evidence, "quote" placeholder, pilot keys only | **evidence first**, no placeholder, **all 12 projects' keys masked** | Done (hand check not done) |
| M12 | Re-scoring | 2 re-scoring models + swap rules | **one model on all files**; LLM facts are extra columns (0 if none) | Done |
| M13 | Controls | control model + non-retrained placebo | **counts, 3 random columns, non-LLM version, rounded, retrained shuffles** | Done |
| M14 | Budget and selector | ridge selectors A/B/C, 10% of files | **paused**; no ridge model is trained | Not done (by design) |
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

  If the choice fails step 4, the LLM arms build on the best simple ranking instead. The group copies the choice into PROTOCOL.md.
- **Why:** one untuned small setting raised the no-LLM control's AUC by 0.05 to 0.17 (plan, section 2.1).
- **Code:** `03_models/learners.py`, `04_eval/select_base.py`.
- **Pilot run (dev dates, old label):**
  - mean recall at 20% of lines: draft + Equation 1 0.261, small + per line 0.336, logreg + per line 0.386;
  - the best simple ranking, changes in 12 months per line, scored 0.369.

  With only 10 project-dates, no pair beat every simple ranking. This is why the step 4 rule exists.

### M7. Ranking: score per line, with Equation 1 still reported
- **Before:** Equation 1, score / (1 + size percentile). Its order is almost the plain score order (rank correlation 0.99), so a few huge files use up the budget (C2).
- **Now:** three rankings are compared in Phase 3:
  - `per_line`: score / lines of code;
  - `eq1`: the draft's Equation 1;
  - `cbs`, classify before sort: the top 20% of files by score are read smallest first, then the rest by score. This answers the known trap of score per line, which reads many tiny files (C3).

  "Files read" is reported next to recall.
- **Code:** `04_eval/baselines.py` (`MODEL_RANKINGS`).

### M8. Main LLM arm: bug reports open on the date, matched to file paths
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
  - **It needs no code:** paths and pasted stack traces only, subject to decision 1 in PROTOCOL.md.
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

### M9. History-text arm: redone, expected to be negative
- **Before:** six yes/no facts (high-risk kind, cause unclear, partial fix, unlinked fix, workaround, revert), summed over the items.
- **Now:**
  - The commit prompt asks only for the commit **type** (`commit_message` v2).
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
- **Pilot run (dev dates, old label, draft prompts):** the arm fails its controls. llm 0.363 against base 0.386, counts 0.383 and keyword version 0.423. This is as expected, and it is reported as a negative result.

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
  - The issue keys of all 12 projects are masked (`IVY-`, `MATH-`, `WSS-`, `CONFIGURATION-`, `VFS-`, `OPENNLP-`, `COMPRESS-`, `PARQUET-`, `GIRAPH-`, `JCS-`, `NET-`, `SANTUARIO-`), plus every key prefix found in the exported issues.
- **Prompt versions:** `fix_item` v3, `commit_message` v2, `report_files` v1, each with its SHA-256 in `versions.json`. The old versions are listed in its history.
- **Code:** `02_llm/build_inputs.py` (`KNOWN_PREFIXES`, `key_pattern`), `02_llm/prompts/`, `02_llm/llm.py`.
- **Not done:** the hand check of a new sample before the full run (kappa ≥ 0.6). It needs two people (PLAN.md, Phase 4b).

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

### M14. Budget and selector: paused
- **Not done, by design.** No selector or ridge model is trained in this branch.
- **Why:**
  - The budget was not a real constraint: all pilot histories took about 7 GPU-minutes (A1).
  - The ridge selectors' targets were at least 97% zeros, and their R² was below 0 on left-out dates (F1).
  - Their dev numbers used later dates (F2).
- `03_models/selector.py` and `rescore_model.py` stay only to reproduce the draft results. Phase 6 (a selector redone with a token budget, earlier dates only, and a target for the whole chosen set) would come back only if an arm passes Phase 5, or if the group keeps it as a secondary result.

### M15. Ideas not adopted
Fix recency, design-pattern roles from class names, and history signals that read the file's own changes are not implemented. The reasons are in the plan, section M15.

## 3. What did not change
- **Data rules:** snapshot dates, file selection, the six facts and the label rules (`01_data/DATA_RULES.md`). The rebuild only **adds** the two fix-commit columns; `check_rebuild_vs_existing.py` checks that everything else is identical.
- **LLM setup:** Qwen3-8B-AWQ at the pinned revision, vLLM 0.35.0, greedy decoding and the response cache. Probabilities still come from logprobs (`llm.value_probs`).
- **The history-arm inputs:** the same items, except the wider masking.
- **The draft scripts:** `base_model.py`, `evaluate_base.py`, `rescore_model.py`, `selector.py`, `final_labels.py`, `final_test.py` and `llm_facts.py` still run unchanged, so the draft results stay reproducible.
- **Seeds:** in `seeds.py`. Two were added: `POWER` and `CONTROLS`.

## 4. Not implemented, and why

| Item from the plan | Why not |
|---|---|
| Phase 6 selector (M14) | Paused by design until an arm passes Phase 5 (decision 6) |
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
| 40 retrained shuffles | 40 in Phase 5; `test_shuffles: 20` on the test dates | Test-time cost; set in PROTOCOL.md, so it can be raised before the freeze |
| `03_models/candidates.py`, `02_llm/candidates.py`, edit `llm_facts.py` | `03_models/learners.py`, `02_llm/report_candidates.py`, new `02_llm/history_facts.py` | Names say what the files hold; the draft's `llm_facts.py` stays to reproduce the draft |
| `reproduce.py` stages `llm-facts`, `rescore`, `evaluate`, `final-test` | Stages `project-checks`, `select-base`, `power`, `history-facts`, `open-reports`, `report-coverage`, `report-inputs`, `report-run`, `arm-history`, `arm-reports`, `final-test` | They follow the phases of the plan |
| Phase 7 test script name | `04_eval/evaluate_final.py` | Named like `evaluate_base.py`; a `test_*.py` name would be collected by pytest |
| Python 3.13.1 | The local `.venv` on this machine was made with 3.14.0 (the only Python installed) | The code runs on both. The `env` stage and `test_repro.py`'s version test fail on 3.14, as they should; use 3.13.1 for the real runs |

## 6. How it was checked
- **Unit tests:** `04_eval/test_study.py` (19 tests) and `02_llm/test_reports.py` (20 tests), both on made-up data. `02_llm/test_llm.py` was updated to the new prompt layouts, and keeps a test that the draft answers still parse. They cover:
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
  - masking.
- **Whole suite:** 116 tests. 114 pass and 1 is skipped; the one failure is the Python-version check, which is expected on the 3.14 venv.
- **End-to-end runs on the pilot data** (dev dates; the test runner with the freeze guard bypassed in a scratch script and made-up settings, nothing committed): `select_base.py`, `power.py`, `project_checks.py`, `history_facts.py`, `arm_controls.py --arm history` and `evaluate_final.py`.
- **Not yet run on real data:** every script of the report arm (the export has no status events yet) and every script on the 12 projects. PLAN.md lists the order.

## 7. Files

**New:**
- repo root: `protocol.py`, `PROTOCOL.md`, `PLAN.md`, this file;
- `01_data/checks/`: `line_label_coverage.py`, `project_checks.py`;
- `02_llm/`: `history_facts.py`, `open_reports.py`, `report_candidates.py`, `report_inputs.py`, `report_facts.py`, `checks/open_report_coverage.py`, `prompts/report_files.txt`, `prompts/report_files.schema.json`, `test_reports.py`;
- `03_models/learners.py`;
- `04_eval/`: `harness.py`, `stats.py`, `baselines.py`, `study.py`, `select_base.py`, `power.py`, `arm_controls.py`, `evaluate_final.py`, `test_study.py`.

**Changed:**
- `01_data/`: `build_snapshots.py` (fix-commit columns, `--open-test`), `export_tables.py` (status, resolution and type events), `eda/common.py` (project lists), `make_release.py`, `checks/check_rebuild_vs_existing.py` (the new columns);
- `02_llm/`: `build_inputs.py` (masking), `keyword_facts.py` (`kw_type`), `llm.py` (per-request schema, report fields), `run_qwen.py` (`--arm`), `llm_config.json` (`report_arm`), `prompts/` (new versions), `test_llm.py`;
- `03_models/dev_data.py` (label choice, `load_test`);
- `04_eval/metrics.py` (`date_metrics`, `popt`);
- repo root: `reproduce.py` (stages), `seeds.py`.
