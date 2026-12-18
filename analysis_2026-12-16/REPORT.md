# Why the method does not work: checks on every branch, with examples from the data

16 December 2026. Based on the `final_dates_test` branch, which contains the work of all the others. I reran `04_eval/final_test.py`: its three result files are byte-identical to the committed ones. Everything below that goes beyond the committed analysis comes from `scripts/` in this folder.

**These are final-test numbers, and that test is already open.** They explain what went wrong. They must not be used to pick settings; pick those on the middle dates or on a new project.

Terms used here:
- **Positive**: a file that gets a validated bug fix in the 6 months after the date.
- **Base model**: the LightGBM model on the six facts, ranked with Equation 1. This is the "none" method (no re-scoring).
- **Dev dates**: the middle group of dates.

## 1. Short answer

1. **No method fills recall at 20% of lines.** The best possible ranking would find 38 of 38 positives in manifoldcf and 371 of 422 in cayenne. The base model finds 10 and 87, and C finds 9 and 85.
2. **The base model is not clearly better than reading files in random order.** Random order finds about 7.5 on average in manifoldcf and 84 in cayenne. It does at least as well as the base model in 19% and 38% of 3,000 random orders.
3. **In manifoldcf, no LLM method finds a single positive that the base model misses.** They only lose some.
4. **The positives are not independent.** One commit creates 13 of the 18 positives on manifoldcf 2017-07-01. Three commits touch 249 of the 350 on cayenne 2017-01-01.

## 2. Does any method fill recall at 20% of lines?

Positives found in the first 20% of lines (quantile rule):

| Test date | Positives | Best possible | none | A | B | C | Placebo (mean) | Score per line | Changes 12m | Smallest first | Random order (mean) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| manifoldcf 2017-07-01 | 18 | 18 | 4 | 2 | 2 | 4 | 5.2 | 6 | 6 | 1 | 3.6 |
| manifoldcf 2018-01-01 | 7 | 7 | 2 | 2 | 2 | 2 | 2.3 | 3 | 5 | 0 | 1.4 |
| manifoldcf 2018-07-01 | 13 | 13 | 4 | 2 | 2 | 3 | 3.4 | 7 | 8 | 2 | 2.6 |
| **manifoldcf, all** | **38** | **38** | **10** | **6** | **6** | **9** | **11.0** | **16** | **19** | **3** | **7.6** |
| cayenne 2016-07-01 | 54 | 54 | 9 | 12 | 9 | 10 | 10.4 | 14 | 13 | 17 | 10.7 |
| cayenne 2017-01-01 | 350 | 299 | 72 | 68 | 72 | 69 | 66.2 | 76 | 63 | 110 | 69.8 |
| cayenne 2017-07-01 | 18 | 18 | 6 | 6 | 6 | 6 | 6.0 | 9 | 7 | 2 | 3.6 |
| **cayenne, all** | **422** | **371** | **87** | **86** | **87** | **85** | **82.7** | **99** | **83** | **129** | **84.1** |

- **The line budget is used, but on the wrong files.** The methods read 87% to 100% of the allowed lines.
- **Only one date has a ceiling below 100%.** On cayenne 2017-01-01 the positives hold 34% of all lines, so 299 of 350 is the maximum.
- **Full recall costs far more than 20%.** To reach every positive, the base model has to read 51% to 79% of the lines in manifoldcf and 94% to 100% in cayenne. A and C are about the same.
- **Changes 12m is not a safe winner.** It is best in manifoldcf here, but no better than the base model on cayenne test dates or manifoldcf dev dates.

## 3. The positives on each test date, and whether they overlap

Every positive is listed by name, with the methods that find it, in [POSITIVES.md](POSITIVES.md). The same list with more columns is in [tables/final_test_positives.csv](tables/final_test_positives.csv), and the positives of the oldest and middle dates are in [tables/oldest_and_middle_positives.csv](tables/oldest_and_middle_positives.csv).

| Test date | Files | Positives | Rate | Also positive on an oldest or middle date | With no history at all |
|---|---|---|---|---|---|
| manifoldcf 2017-07-01 | 1,041 | 18 | 1.7% | 14 | 1 |
| manifoldcf 2018-01-01 | 1,047 | 7 | 0.7% | 7 | 0 |
| manifoldcf 2018-07-01 | 1,058 | 13 | 1.2% | 8 | 2 |
| cayenne 2016-07-01 | 1,840 | 54 | 2.9% | 15 | 18 |
| cayenne 2017-01-01 | 1,899 | 350 | 18.4% | 105 | 133 |
| cayenne 2017-07-01 | 1,999 | 18 | 0.9% | 8 | 1 |

### Overlap between test dates (same file, renames followed)

| Project | 1st and 2nd date | 1st and 3rd | 2nd and 3rd | All three | Different files |
|---|---|---|---|---|---|
| manifoldcf | 2 | 4 | 3 | 1 | 30 of 38 |
| cayenne | 15 | 1 | 11 | 1 | 396 of 422 |

- **manifoldcf repeats (7 files):** `HttpPoster` on all three dates; `DCTM`, `ElasticSearchIndex`, `ConfluenceClient`, `ConfluenceRepositoryConnector`, `Configuration` and `JiraSession` on two.
- **cayenne repeats (25 files):** `ServerModule` on all three dates, and 24 files on two. None, A, B and C never find `ServerModule`; ranking by recent changes finds it all three times.
- **The base model's 10 finds in manifoldcf are only 6 different files.** `HttpPoster` counts three times, `DCTM` and `Configuration` twice each.
- **The two projects need different signals.** In manifoldcf 29 of 38 positives had been buggy before. In cayenne only 128 of 422 had, so history says nothing about most of them.

### Overlap between methods

| Test date | none | Found by none, A, near line, B and C alike | Found by any LLM method but not by none | Found by none, lost by C | Found by none, lost by A |
|---|---|---|---|---|---|
| manifoldcf 2017-07-01 | 4 | 2 | **0** | 0 | 2 |
| manifoldcf 2018-01-01 | 2 | 2 | **0** | 0 | 0 |
| manifoldcf 2018-07-01 | 4 | 2 | **0** | 1 | 2 |
| cayenne 2016-07-01 | 9 | 7 | 5 | 0 | 2 |
| cayenne 2017-01-01 | 72 | 44 | 27 | 5 | 21 |
| cayenne 2017-07-01 | 6 | 5 | 2 | 0 | 1 |

"Any LLM method" = A, near line, B, C or all_commit. Compared with none, C adds only 3 positives over all six dates and loses 6.

### Middle (dev) dates

| Project | Positives per date | Different files | Shared by neighbouring dates | Found by the base model |
|---|---|---|---|---|
| manifoldcf | 15, 15, 9, 16 | 47 of 55 | 3, 1, 2 | 16 |
| cayenne | 13, 29, 7, 29, 5, 7 | 86 of 90 | 1, 1, 0, 0, 0 | 19 |

## 4. Weak points, with examples

### 4.1 The label counts files, but bugs arrive as commits
- **manifoldcf 2017-07-01:** 13 of 18 positives come from one commit, "Tentative fix". The bug report is about the SharePoint connector, and the fix replaced one HTTP redirect setting. The same commit touched `JiraSession`, `LivelinkConnector`, `TikaExtractor`, `HttpPoster` and others. All 18 positives trace to only 8 commits.
- **cayenne 2017-01-01:** the largest commit marks 114 production files. It is "Bug in CayenneRuntimeException using wrong specified string in Formatter plus cleanup": one mechanical edit across the code base. The next two mark 97 ("Global Modeler update and bug fixing", with new icons) and 51.
- **Why it matters:** a file's own history says little about that kind of edit. The 95% intervals also resample files as if they were independent, so they are too narrow.

### 4.2 The final-test labels probably miss 9 positives on cayenne 2016-07-01
- **What happened:** nine files moved from `cayenne-server` to `cayenne-dbsync` during the window and then got a validated fix. Examples are `DropColumnToDb`, `MergerToken` and `FiltersConfig`. They are labelled clean.
- **Cause:** `final_labels.py` had no git-detected renames, so it lost these files when they moved.
- **Size:** 54 positives would become 63. The 99.97% agreement hides this kind of error because almost all files are clean. None, A and C find none of the nine.

### 4.3 A few huge files eat the budget, and Equation 1 does not stop them
- **manifoldcf 2017-07-01:** the five largest files read are all clean and use 58% of the budget. `JobManager` alone (7,504 lines) uses 19%. Reading then stops at `SharedDriveConnector` (4,013 lines), which is buggy.
- **manifoldcf 2018-07-01:** `JobManager` is now buggy, with 38 past fixes. It is the next file in the order but no longer fits, so reading stops with 13% of the budget unused.
- **Cause:** Equation 1 divides a score by at most 2, while scores differ by a factor of 100 or more. Its order is almost the plain score order (rank correlation 0.99).
- **Score per line** finds 16 instead of 10 on the manifoldcf test dates, and 21 instead of 16 on its dev dates.

### 4.4 The base model memorises
- **Training against new dates:** AUC (0.5 = chance, 1 = perfect) is 0.98 on its own training files. On the dev dates it is 0.74 (manifoldcf) and 0.67 (cayenne).
- **Example:** on 2013-07-01, 24 of manifoldcf's 61 positives were 4 to 8-line FileNet stub files with no history. The model learned that 5 to 6-line files with no history are risky. It gives them 0.088, about 23 times the median score.
- **Result:** on every manifoldcf test date, 15 or 16 of the 38 to 45 files read are such files, for example `IBreakCheck` and `IPollingHook`. None is buggy.
- **Data cleaning:** 110 `build-stub` files (11% of manifoldcf) count as production code. They are stand-ins for vendor libraries and should be filtered out.

### 4.5 The LLM facts describe commits, not files
- **Shared text:** 48% to 78% of files with recent commits have exactly the same commit list as another file, so they get exactly the same LLM facts. Of 212 positives with recent commits, 93 share their list with a clean file.
- **Example:** on manifoldcf 2018-01-01, nine files have one recent commit, "Tentative fix for ISSUE-1". One `JiraSession` is buggy; the other eight are clean. The LLM cannot tell them apart.
- **Little to read:** the median commit message is 9 words. `Configuration` is buggy, and its messages are "More changes", "Finish rework of Configuration class" and "Start the process of removing json dependency".
- **Nothing to read:** 152 of 422 cayenne positives have no history. A and B read only recent commits, so they cannot reach 234 of the 422, or 14 of the 38 in manifoldcf.
- **Prompt fault:** in 1,415 of 3,543 commit answers (40%) the evidence field is the literal word "quote", copied from the output template. The answers were never checked by hand.

### 4.6 The re-scoring model is unstable
- **Example:** `ModifiedHttpSolrClient` on 2018-07-01 is buggy, has 9 past fixes, and is second in the base order.
- **LLM answers:** it answered "yes" six times over the file's five past fixes: twice high-risk, twice cause unclear, twice partial fix.
- **Result:** the score falls from 0.495 (base) to 0.186 (same model without LLM facts) to **0.012** (with them). Both A and C lose the file.
- **Most of the drop is not caused by the answers.** With all its LLM facts set to 0, the re-scoring model still gives this file 0.029, against 0.186 from the control. The two tree models already disagree by a factor of 6 before any answer is used.
- **In manifoldcf the "partial fix" answers point the other way.** Among files with the same number of past fixes, more "partial fix" answers go with fewer later bugs: AUC 0.40 to 0.44 on the oldest, middle and test dates (0.5 = no link). The raw rates hide this: files with about two partial fixes were buggy 22% of the time against 9.5% overall, but only because they have more past fixes.
- *Corrected on 18 December: an earlier version said the drop contradicted the training data.*

### 4.7 Re-scoring and the selector have almost nothing to gain
- **manifoldcf test, recent commits (A and B):** of 266 possible single-file swaps, none helps and 3 hurt.
- **Dev dates, best case:** a selector that already knows each file's true single-swap gain reaches only 0.264 (past fixes) and 0.280 (recent commits) in manifoldcf, against 0.264 with no LLM. In cayenne it reaches 0.329 and 0.339, against 0.259.
- **Training signal:** in manifoldcf the selector sees 1 helpful swap among 1,595 candidates. All 7 non-zero examples for past fixes are harmful.
- **No choice to make:** on two of three manifoldcf dates the budget covers every file with recent commits, so A and B are the same method.

### 4.8 Shuffled LLM facts do as well as real ones
- In manifoldcf the placebo finds 11.0 positives on average and C finds 9. The lead comes mainly from two huge files, `JobManager` and `SharedDriveConnector`.
- That is luck with big files, but it also means there is no sign that the LLM's content helps.

### 4.9 The test cannot detect the effect it looks for
- In manifoldcf one file is 2.6 points, so the 2-point win rule is smaller than one file.
- 83% of the cayenne positives sit on one unusual date. Without it, 72 positives remain: none finds 15, A 18, B 15, C 16 and the placebo 16.5.

## 5. Check of the statements in the summary document

| Statement | Result |
|---|---|
| Pooled recall table; win rule not met | Confirmed, byte for byte |
| 1. Simpler models rank much better (0.74 to 0.90, 0.67 to 0.79) | True for AUC, **misleading for your metric**. With Equation 1, logistic regression finds fewer manifoldcf dev positives (9 against 16). The clear gain comes only together with score per line: 19 (manifoldcf) and 37 (cayenne), against 16 and 19 now |
| 1. Changes alone finds 50% in cayenne, the model 21% | Confirmed (45 and 19 of 90), **but 36 of the 45 come from two dates**. On the cayenne test dates it finds 83, the model 87 |
| 2. Score per line finds 38% instead of 29% | Confirmed (21 and 16 of 55) |
| 3. The item count beats every LLM fact in 9 of 12 cases | **Not reproduced: 7 of 12** with the probability facts the models use, 11 of 12 with the yes-counts |
| 4. Re-scoring beat its control on every dev check, then lost on the test | **Partly.** All four dev differences are positive, but only one interval excludes 0. On the test it lost in two of four cases and was slightly ahead in two (+0.009, +0.023). Only the manifoldcf bug-fix loss has an interval below 0 |
| 5. Re-score below base score for 60 to 87% of files | Confirmed |
| 6. 0 to 9 helpful files; about 5 independent inputs | Confirmed |
| 7. 350 of 422 on one date, almost all from 3 commits | 350 is right. **"Almost all" is too strong:** the 3 commits touch 249 (71%), and 217 have no other fix |
| Every buggy file traces to a validated fix | The committed script checks one date only (18 of 18). I could trace 419 of 429 on four dates. The last date of each project cannot be checked without the raw export |
| Labels match on 99.97 to 99.99% of files | Confirmed in the README, but see 4.2 |

## 6. What each branch contains

The branches form one line, each adding to the one before. Nothing has been merged into `main`.

| Branch | Adds |
|---|---|
| `main` | Folder skeleton and READMEs only |
| `data-analysis` | Snapshot builder, data exploration and report, sample for the hand check |
| `base-model` | LightGBM base model, metrics, dev evaluation, keyword counts |
| `llm-labels` | Prompts, Qwen runner, checksums and tests |
| `selector-rank-target` | LLM facts, re-scoring models, selectors, deviations log, data and model release |
| `final_dates_test` | Final-test labels and results, analysis of 15 December |

The README on `final_dates_test` is out of date: it still says that Qwen has not been run and that the final test is closed.

## 7. What I would do, in order

1. **Fix the labels.** Restore the files lost in module moves, remove the stub files, and decide how to count commits that touch many files. Details in 7.1.
2. **Change the ranking and the base model together.** On the dev dates, logistic regression with score per line finds 56 of 145 positives against 35 now. A simpler model alone does not help in manifoldcf.
3. **Add three required baselines:** random order, changes in 12 months, and smallest first.
4. **Fix the "quote" template and do the hand check before the next run.** Code changes stay out of the LLM's input (decided 18 December). The text-only file-level signals tested so far add nothing beyond the item count (`scripts/13_text_only_file_signals.py`), so be ready to report the LLM step as a negative result.
5. **Make re-scoring stable before judging the LLM:** one model on all files, a simpler model, and a control that also knows the number of history items. Constrain the direction of a fact only if it points the same way on the dev dates.
6. **Pause the selector** until perfect selection shows a clear gain on the dev dates.
7. **Add projects** (tika, nutch) for a fresh test.

### 7.1 Fixing the labels

The labels decide which file counts as buggy. There are three changes.

**1. Restore the files lost in module moves.**
- **Problem:** on cayenne 2016-07-01, nine files moved from `cayenne-server` to `cayenne-dbsync` during the window and then got a validated fix. Examples are `DropColumnToDb`, `MergerToken` and `FiltersConfig`. They are labelled clean (section 4.2).
- **Cause:** the team's rule counts them as buggy, but `04_eval/final_labels.py` had only SmartSHARK's rename records, not the ones git detects.
- **Fix:** rebuild the newest dates' labels with git-detected renames. `01_data/build_snapshots.py` already does this when the git repositories are in `data/repos/`. They are not in this repository, so this step needs the team's data machine.
- **Effect:** that date goes from 54 to about 63 buggy files. No method finds any of the nine, so recall there drops. Other dates may gain a few files too.

**2. Remove the stub files.**
- **Problem:** 110 manifoldcf files (11%) sit in `build-stub` folders. They are placeholders for vendor libraries, not ManifoldCF code, but the production filter keeps them.
- **Effect on the model:** on 2013-07-01, a training date, 24 FileNet stub files of 4 to 8 lines are labelled buggy. The base model learned from them that tiny files with no history are risky. On every test date it reads 15 or 16 such files, and none is buggy (section 4.4).
- **Fix:** add `build-stub` to the production filter in `01_data/eda/common.py`, rebuild the snapshots and retrain.
- **Scope:** this changes the training data and the middle-date results, not only the test. Every dev number quoted so far has to be recomputed.

**3. Decide how to count commits that touch many files.**
- **Problem:** one validated fix commit can mark dozens of files at once. On cayenne 2017-01-01 an error-message cleanup marks 114 files, and the next two commits mark 97 and 51. On manifoldcf 2017-07-01 one redirect fix marks 13 of the 18 buggy files (section 4.1).
- **Why it matters:** a file's own history says little about such an edit. The intervals also resample files as if they were independent, so they are too narrow.
- **Recommendation, in three parts:**
  - **Main metric:** keep the current label as it is, so the results stay comparable with the draft.
  - **Per-commit view:** add recall in which each fix commit counts once, and intervals that resample fix commits instead of files.
  - **Sensitivity check:** leave out fix commits that touch more production files than usual. Take the cut-off from the oldest and middle dates only, for example their 99th percentile: 13 files in manifoldcf, 21 in cayenne (EDA report, 4.1).
- **Effect:** the cut-off removes the three large cayenne commits. Cayenne 2017-01-01 then has about 133 buggy files instead of 350. It does not remove the 13-file manifoldcf commit, which is why the per-commit view is needed as well.

**Why the labels come first.**
- Every other change is judged against the labels. If the model or the ranking changes first, a gain cannot be told apart from label noise moving.
- Changes 2 and 3 also alter the training and middle dates, so any tuning done before them would be out of date.

**Recording.** All three changes are made after the final test was opened. Record each one in `deviations_from_draft.md` as decided with the results known. Each follows from a rule fixed in advance (the team's rename rule, the production-file definition, a cut-off taken from the dev dates), not from which choice scores best on the test.

## 8. Limits of these checks

- The raw SmartSHARK export and git repositories are not in the repository. Positives were traced to commits through the fix history stored in the next snapshot, so the last date of each project could not be traced.
- Commit sizes here count production files only. The team's 198, 119 and 65 count all files touched and could not be rechecked.
- Counts per date are small, so most gaps between methods are within chance.

To rerun: check out `final_dates_test`, put the release files where `release_2026-12-15/README.md` says, place this folder in the repository root, and run the files in `scripts/` in number order.
