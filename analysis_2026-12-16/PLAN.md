# Plan for the next round

18 December 2026. What to change in the method, in what order, and what to check whenever new data comes in. The evidence for every point is in [REPORT.md](REPORT.md); the section numbers below refer to it. Everything here is a proposal for the group to decide.

Terms:
- **Buggy file**: a file that gets a validated bug fix in the 6 months after the date (a positive).
- **Fix commit**: a commit that SmartSHARK marks as a validated bug fix.
- **Dev dates**: the middle group of dates, used to build and choose.
- **Test dates**: the dates opened once, at the end.

The manifoldcf and cayenne test dates are already open. Their numbers below explain what went wrong. They must not be used to choose settings.

## 1. Rules for the next round

1. **One untouched test.** The final test comes from projects nobody has looked at yet (tika, nutch). It is opened once, after everything is frozen.
2. **Every choice is made on dev dates** and written in `deviations_from_draft.md` before the test is opened.
3. **Count fix commits as well as files.** One commit marked 13 of the 18 buggy files on manifoldcf 2017-07-01, and one marked 114 files on cayenne 2017-01-01. Counting only files makes one edit look like many independent bugs.
4. **Each step has to pass a check on dev dates before the next starts** (section 2). If the base model and the ranking are weak, the LLM cannot be judged.
5. **Always compare against simple rules.** On the test dates the base model was not clearly better than reading files in random order (REPORT 1).

## 2. Order of work

| # | Step | Done when |
|---|---|---|
| 0 | Housekeeping (section 5) | Branches merged, READMEs current, deviations logged |
| 1 | Fix the labels (3.1) | Labels rebuilt with git renames, stub files removed, large-commit rule written down |
| 2 | Fix the evaluation (3.2) | Per-commit recall, commit-level intervals and the simple baselines run on all dev dates |
| 3 | Base model and ranking (3.3) | The chosen pair beats every simple baseline on the dev dates of both projects |
| 4 | Hand check of the LLM questions (3.4) | Agreement with two people reaches the draft's level (kappa at least 0.6) before the full run |
| 5 | Re-scoring (3.5) | On dev dates it beats both its no-LLM control and the shuffled-facts placebo |
| 6 | Selector (3.6), only if step 5 passes | A selector that knows the true gain beats method A by more than the win rule on dev dates |
| 7 | New projects (section 4) | All checks in section 4 done, without reading their test-date labels |
| 8 | Final test, once | Everything above frozen and logged |

If step 5 fails, the study still has a result: report that the LLM facts did not help, and why.

## 3. What changes in the method, and why

### 3.1 Labels

**Follow file moves with git, not only SmartSHARK.**
- Old: the final-test labels used SmartSHARK's rename records only.
- What went wrong: on cayenne 2016-07-01, nine files moved from `cayenne-server` to `cayenne-dbsync` and were then fixed, for example `DropColumnToDb`, `MergerToken` and `FiltersConfig`. They are labelled clean, so that date has 54 buggy files instead of about 63 (REPORT 4.2).
- Change: build every label, including the test dates, with `01_data/build_snapshots.py` and the git repositories.

**Remove stub code from "production files".**
- Old: `build-stub` folders count as production code.
- What went wrong: 110 manifoldcf files (11%) are stand-ins for vendor libraries. On 2013-07-01, 24 FileNet stub files of 4 to 8 lines are labelled buggy. The base model learned that tiny files with no history are risky. It now reads 15 or 16 of them on every test date, and none is buggy (REPORT 4.4).
- Change: add `build-stub` to the production filter, rebuild the snapshots and retrain. Check every new project for similar folders (section 4).

**Decide how to count large fix commits.**
- Old: a file is buggy if any fix commit touches it, however many other files that commit touches.
- What went wrong: on cayenne 2017-01-01, "Bug in CayenneRuntimeException using wrong specified string in Formatter plus cleanup" marks 114 files, and two more commits mark 97 and 51. Together they touch 249 of the 350 buggy files (REPORT 4.1).
- Change: keep the current label for the main metric. Also report recall per fix commit, and a check without commits above a size cut-off taken from the dev dates. The 99th percentile there is 13 production files in manifoldcf and 21 in cayenne.

### 3.2 Evaluation

**Intervals that resample commits, not files.**
- Old: the bootstrap resamples files as if they were independent.
- What went wrong: the 18 buggy files on manifoldcf 2017-07-01 come from only 8 commits, so the intervals are too narrow.
- Change: resample fix commits, or whole dates, and report both file and commit counts.

**A win rule the test can actually detect.**
- Old: C must beat A and the placebo by 2 points.
- What went wrong: in manifoldcf one file is worth 2.6 points, so 2 points is less than one file (REPORT 4.9). And 350 of cayenne's 422 test buggy files sit on one date.
- Change: state the rule in files and fix commits, and before choosing it work out how many fix commits the test needs to detect it. Report results with and without unusual dates.

**Simple rules as required baselines.**
- Old: the baselines were no re-scoring, random files and the placebo.
- What went wrong:
  - In manifoldcf, ranking by changes in the last 12 months found 19 of 38 test buggy files, against 10 for the base model.
  - In cayenne, smallest-first found 129 of 422, against 87. It also beat the model on cayenne dev dates (0.30 against 0.21).
  - Neither rule wins everywhere: changes in 12 months found 83 against 87 on the cayenne test dates, and smallest-first found only 3 of 38 in manifoldcf.
- Change: report random order, smallest first, changes in 12 months and score per line on every date.

**Look at more than one number.**
- Report recall at 10%, 20% and 30% of lines, the lines needed to find all buggy files, and the share of the budget actually used. On manifoldcf 2018-07-01, 13% of the budget went unused because the next file did not fit.

### 3.3 Base model and ranking

**Choose the model and the ranking together.**
- Old: LightGBM with 31 leaves, ranked by Equation 1.
- What went wrong:
  - The model memorises: AUC is 0.98 on its own training files, 0.74 and 0.67 on the dev dates.
  - Equation 1 divides the score by at most 2, so its order is almost the plain score order (rank correlation 0.99). On manifoldcf 2017-07-01 the five largest files read are all clean and use 58% of the budget; `JobManager` alone (7,504 lines) uses 19% (REPORT 4.3).
  - A simpler model alone makes recall worse: with Equation 1, logistic regression finds 9 manifoldcf dev buggy files, against 16.
- Change: choose among a few candidates on the dev dates only, and judge each pair by recall, not AUC. The best pair found so far is logistic regression with score per line: 56 of 145 dev buggy files, against 35 now. Changing Equation 1 is a deviation from the draft, so report Equation 1 as well.
- Tried, no effect: skipping a file that does not fit and reading the next smaller one gave the same counts on every test date.

**Use more than one dev split.**
- Old: train on the oldest dates, score the middle dates once.
- What went wrong: one or two dates can drive a result. In cayenne, 36 of the 45 dev buggy files found by "changes in 12 months" come from two dates, 2014-01-01 and 2015-01-01.
- Change: rolling evaluation, where each dev date is scored by a model trained on all earlier dates. Report every date, not only the total.

**Look at what the model reads.**
- For each dev date, list the first 50 files the ranking reads. The stub-file problem would have been visible in that list.

### 3.4 LLM inputs and questions

**The LLM reads commit messages and bug reports only.**
- Decided 18 December: the LLM is not given code changes.
- Old: every file a commit touches gets the same answers.
- What went wrong:
  - 48% to 78% of files with recent commits have exactly the same commit list as another file.
  - On manifoldcf 2018-01-01, nine files have one recent commit, "Tentative fix for ISSUE-1". One `JiraSession` is buggy; the other eight are clean.
  - On cayenne 2016-07-01, 64 files share one commit, "Java 7 short implied generics declarations", and 2 of them are buggy.
  - The median commit message is 9 words. The buggy `Configuration` file's messages were "More changes", "Finish rework of Configuration class" and "Start the process of removing json dependency" (REPORT 4.5).
- Checked, no gain: two text-only ways to make the facts file-specific.
  - **Mention:** does the item's text name the file's class, or in manifoldcf its connector?
  - **Focus:** how few files did the item's commit touch?
  - Among files with the same number of items, these reach AUC 0.44 to 0.68, with no consistent direction across dates. Added to a logistic regression with the six facts and the item count, they stay within the range of 20 shuffled versions in all 8 cases (`scripts/13_text_only_file_signals.py`).
- Change:
  - Before the run, measure how many files share identical input. If most do, the facts cannot rank them.
  - Plan the write-up for a negative result. "With history text only, the LLM facts add nothing beyond the number of history items" is a finding, as long as it is shown with the same-history-length comparison and a control that includes the item count.

**Run the hand check before the full run, as the draft planned.**
- Old: the full run came first; the hand check has still not been done.
- What went wrong: in 1,415 of 3,543 commit answers (40%) the evidence field is the literal word "quote", copied from the output template in the prompt. A hand check would have caught this.
- Change: fix the template, then use the frozen 160-item sample in `hand_labels/c2_sample_ids.csv` before the full run.

**Check first that the questions carry signal.**
- Old: six yes/no facts were chosen from keyword counts.
- What went wrong: "workaround" was "yes" for 45 of 3,543 commit messages. The plain number of history items ranked files at least as well as the best LLM fact in 7 of 12 cases.
- Change: drop or replace any question whose answers are almost always the same, or that adds nothing once files with the same number of items are compared. A sum over items grows with the number of items even when every answer is "no".

**Plan for files with nothing to read.**
- 152 of cayenne's 422 test buggy files have no history at all, and 234 have no recent commits. Methods that read only recent commits cannot reach them. Measure this share on every new project before choosing the history types.

### 3.5 Re-scoring

**One model for all files.**
- Old: separate re-scoring models, trained only on files with that kind of history.
- What went wrong: their scores are lower than the base score for 60% to 87% of the same files, so a swapped file drops for reasons unrelated to the LLM.
- Change: one model on all files, with "has history" flags and the LLM facts set to 0 where there is no history. One training set, one scale.

**Make re-scoring stable, and compare files with the same history length.**
- Old: a LightGBM re-scoring model per history type, compared with a control that has the six facts but not the number of history items.
- What went wrong:
  - For `ModifiedHttpSolrClient` (buggy, 9 past fixes) the LLM said yes six times, and the score fell from 0.495 to 0.012; both A and C lost the file. But with all its LLM facts set to 0 the model still gives 0.029, against 0.186 from the control. Most of the drop is the model, not the answers (REPORT 4.6).
  - Among files with the same number of past fixes, the past-fix facts carry almost nothing (AUC 0.40 to 0.59). In manifoldcf, more "partial fix" answers even go with fewer later bugs (0.40 to 0.44).
  - The LightGBM gain from the LLM facts on dev dates (+0.02 to +0.07 AUC over its control) is a gain over a weak model. A logistic regression with the six facts and the item count, and no LLM facts, ranks better than the LightGBM model with them in all four dev cases (for example cayenne past fixes: 0.72 against 0.62). Adding the LLM facts to that logistic regression changes its dev AUC by −0.005 to −0.001.
- Change: judge the LLM facts against a control that includes the item count, using a model that is not overfit, and compare files with the same number of items. Constrain the direction of a fact only where it points the same way on dev dates.

**Judge against the control and the placebo.**
- On manifoldcf test dates the placebo found 11.0 buggy files and C found 9. Keep both comparisons, and add the per-commit view.

### 3.6 Selector

**Pause it until there is something to select.**
- Old: ridge selectors trained on the change in recall from swapping one file.
- What went wrong: on manifoldcf dev dates only 1 of 1,595 candidate swaps helped. Even a selector that knows each file's true gain reaches 0.264 and 0.280, against 0.264 with no LLM (REPORT 4.7). On two of three manifoldcf test dates the budget covered every file with recent commits, so A and B were the same method.
- Change: build the selector only if step 5 passes and the perfect selector shows a clear gain on dev dates. Before fixing the budget for a new project, count the files with each kind of history per date.

## 4. Checks before using new data (tika, nutch or any project)

Run every check that needs labels on the oldest and middle dates only. On the test dates use only what is known without labels: file counts, lines, and history before each date. The first EDA worked this way (`01_data/eda/EDA_REPORT.md`, 4.6).

| # | Check | Why: what happened in manifoldcf or cayenne |
|---|---|---|
| 1 | Confirm the main branch name | `build_snapshots.py` marks nutch's branch as "not yet checked" |
| 2 | History must run past the last label window | manifoldcf history ends 2019-01-08, only a week after its last window closes (2019-01-01) |
| 3 | List the largest folders and the smallest files; look for stubs, generated code, samples | 110 `build-stub` files in manifoldcf were counted as production code |
| 4 | Compare SmartSHARK renames with git renames | cayenne's 2013 move from `cayenne-core` to `cayenne-server` was stored as add plus delete; nine moved files lost their labels in 2016 |
| 5 | List fix commits above the size cut-off on the oldest and middle dates, and read their messages. On the test dates the frozen rule is applied without looking | Three cayenne commits touch 249 of 350 buggy files on one date |
| 6 | Buggy files and fix commits per oldest and middle date | cayenne 2017-01-01 has 18.4% buggy files; other dates have 0.3% to 4.7% |
| 7 | Drift over time | manifoldcf: 2.6% to 8.1% buggy files on the oldest dates, 0.7% to 1.7% on the test dates; changes per file fell from 1.62 to 0.20 a year |
| 8 | Share of buggy files that were buggy before (oldest and middle dates) | manifoldcf 29 of 38, cayenne 128 of 422; history helps much less in cayenne |
| 9 | Share of buggy files with no history, or no recent commits (oldest and middle dates) | cayenne: 152 and 234 of 422 |
| 10 | Share of the line budget taken by the largest files | `JobManager` alone was 19% of manifoldcf's budget |
| 11 | Files with recent commits per date, against the LLM budget | manifoldcf 2018-07-01 had only 57, so A and B became the same method |
| 12 | Share of files with identical commit histories | 48% to 78% in the current projects |
| 13 | Length of commit messages and bug reports | Median commit message 9 words; the longest bug-fix item was 113,193 tokens, far beyond the model's 32k context |
| 14 | Expected fix commits on the test dates, estimated from the middle-date rate, enough for the win rule | manifoldcf had 38 test buggy files, so one file was 2.6 points |

Record the results in the new project's data report, as `01_data/eda/EDA_REPORT.md` does for the current two.

## 5. Housekeeping

- **Merge and document:** nothing has been merged into `main`. Merge the branch line once the label fixes are in. Update the root README, which still says that Qwen has not been run and that the final test is closed.
- **Deviations log:** add entries for the label rebuild, the stub filter, the large-commit rule, the new evaluation and any ranking change. Say that each was decided after the manifoldcf and cayenne test dates were opened.
- **Summary document:** correct the statements that did not reproduce (REPORT 5). The item count beats the LLM facts in 7 of 12 cases, not 9. The three large commits touch 71% of that date's buggy files, not "almost all".
- **Hand-label README:** it says 20 files, but the frozen sample is 160 items (60 past fixes, 100 commit messages).
- **Reproducibility:** keep what works. The final test reran byte for byte; keep the seeds, the locked packages and the checksums for every new run.
