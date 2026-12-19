# Weak points of the method, what changes, and why

18 December 2026, updated 19 December. A review of every branch (the line ends at `hand-labelled-data`, 17 December), [REPORT.md](REPORT.md), [PLAN.md](PLAN.md) and Murat's "Project Failures" document. Where this file and PLAN.md disagree, this file is newer. PLAN.md's section 4 (checks before new data) and section 5 (housekeeping) still hold and are referred to below.

How to read it:
- Section 1 lists the weak points.
- Section 2 has the checks run for this review.
- **Section 3 lists every change to the method, each with its reason and evidence.**
- Section 4 is the order of work.

Sources are marked: **[R]** REPORT.md, **[M]** Murat's document, **[P]** PLAN.md, **[new]** found in this review. All new checks use development dates only (train on the oldest dates, score the middle dates). No test label was read.

Terms: *positive* = file with a validated bug fix in the 6 months after the date; *dev dates* = oldest and middle dates; *test dates* = the newest 3 dates of a project.

## 0. Summary

1. **The next test set already exists.** The `hand-labelled-data` branch adds 19 SmartSHARK projects with hand-checked bug-fix lines and a cleaner label, `label_clean`: a fix counts only where a hand-labelled bug-fix line changed the file. 12 of the projects have enough positives for the method (`01_data/release_files/README.md`), and their newest 3 dates are still closed (M1, M2).
2. **The LLM's measured gain was mostly a weak control.** With the team's LightGBM settings, three columns of random numbers raise the control almost as much as the LLM facts do. With a smaller model the control is much stronger, and the LLM adds +0.002 to +0.012 AUC (section 2.1).
3. **History text is close to its limit, so the LLM should read something else.**
   - Commit messages and bug reports are shared by every file of a commit, so the LLM can't tell those files apart.
   - The best history-text signal we found (commit type) moves 0–2 found files, and a keyword rule does as well (section 2.3).
   - Because the LLM may not read code, the proposed main input is **bug reports that are still open on the date, matched to file paths** (M8). History text stays as a second arm, expected to be negative (M9).
4. **The largest available gain needs no LLM.** A smaller model ranked by score per line raises dev recall at 20% of lines from 0.241 to 0.385 (manifoldcf) and from 0.285 to 0.366 (cayenne) (section 2.2, M6, M7).

## 1. Weak points

### A. Study design

- **A1. The budget is not a real constraint [new].** The method assumes reading file histories is expensive, so only 10% of files get the LLM. But reading every history of every file on every date of both projects took:
  - 4,341 unique inputs;
  - about 800k input tokens (commit inputs 76k, fix inputs 725k);
  - about 7 minutes on one GPU (deviations D3).

  The selector solves a problem the data does not have.
- **A2. The budget counts files, but files cost different amounts [new].** One file's past-fix history is a median of 468 tokens (90th percentile 2,958); its recent-commit history is 51 tokens. C, which may pick fix history, spends about 9 times more LLM work per chosen file than A and B, which read only commits.
- **A3. Many choices made on few positives [new].** Three swap rules, A/B/C, two kinds of history, sums against counts and two selector targets were all compared on 36 to 73 dev positives per case. The test reported 3 rules × 6 differences with no primary comparison stated beforehand.
- **A4. Positives come in commit-sized clumps [R][M][P].** One commit made 13 of 18 positives on manifoldcf 2017-07-01. In cayenne, 422 test positives come from 44 independent groups.
- **A5. The win rule is smaller than one file [R][M][P].** One manifoldcf test file is 2.6 points; the rule is 2 points.

### B. Data and labels

- **B1. Stub files and lost renames [R][P].** Fixed in the build on `hand-labelled-data`: rule 3 drops 1,387 manifoldcf stub rows, and renames use git. Still open: `04_eval/final_labels.py` builds the manifoldcf/cayenne test labels without git renames (nine missed cayenne positives).
- **B2. Large and tangled fix commits [R][P].** Mostly solved for the 12 projects by `label_clean`. Remaining clumps are in `01_data/KNOWN_LIMITS.md`; for example, BCEL-209 gives 28 of commons-bcel's 58 positives.
- **B3. The label is "fixed soon", not "faulty now" [new].** A bug added and fixed inside the 6-month window makes the file positive. A bug present on the date but fixed after 6 months is a negative. This belongs in the threats to validity. A second label built from bug-introducing changes (SZZ) would test it; SmartSHARK stores SZZ links per file change, but check the field in the 2.2 dump first.
- **B4. Identical rows with different labels [M].** 58 of 242 buggy training rows in manifoldcf and 77 of 275 in cayenne have exactly the same six facts as a clean row.
- **B5. Drift, with no response in the method [new].** Positive rates fall from 2.6–8.1% (manifoldcf oldest dates) to 0.7–1.7% (test), and changes per file per year fall from 1.62 to 0.20 (EDA 4.1, 4.2).
- **B6. Hand line labels may thin out on newer fixes [new].** Projects were kept if at least 95% of their validated fixes have line labels *overall*. If the newest years are less covered, `label_clean` is too low on exactly the test dates.
- **B7. Issue-key masking is hard-coded for the two pilot projects [new].** `02_llm/build_inputs.py:37` masks `CAY-`, `CONNECTORS-` and four other prefixes. On the 12 new projects, keys such as `MATH-123` would reach the LLM.
- **B8. History counts include side-branch commits; the snapshot uses the mainline [known limit].** Minor; keep as a stated limit.
- **B9. The export can't tell which issues were open on a date [new].** `01_data/export_tables.py` exports each issue's *final* status, resolution and type, and only title/description edits from the issue events. Deciding "open on date *d*" from the final status leaks the future.

### C. Base model and ranking

- **C1. The base model memorises [R][M][P].** 200 trees × 31 leaves for 242 to 275 positives, and no early stopping. AUC is 0.98 on training files against 0.74 and 0.67 on dev dates. Dev log loss is best at about 50 trees (manifoldcf) and 10 to 20 (cayenne).
- **C2. Equation 1 is almost the plain score order [R][M][P].** Rank correlation 0.99. On manifoldcf 2017-07-01, the five largest files read are all clean and use 58% of the budget.
- **C3. Score per line has a known trap [new].** Rankings that divide by size read many tiny files. They score well on "recall at 20% of lines" while asking a tester to open many files and pass many false alarms first (Huang, Xia and Lo; check the papers before citing).
- **C4. Tie-breaking changes results [M].** `metrics.reading_order` breaks ties by smaller file, so simple rules get a hidden file-size bonus (0.760 against 0.879 AUC for the same rule).
- **C5. One split, a few dates decide [R][P].** In cayenne, 36 of the 45 dev positives found by "changes in 12 months" come from two dates.

### D. LLM facts

- **D1. All files of a commit get the same answer [R][M][P].** 48% to 78% of files with recent commits share their whole commit list with another file.
- **D2. The item count is already in the control [new, verified].** `n_commit_items = min(changes_12m, 10)` and `n_fix_items = min(past_fixes, 5)` in 100% of rows of both projects, by construction (`build_snapshots.py:414-428`). A tree model with the six facts already knows the item count. PLAN.md 3.5 says the control lacks it, which is true only for logistic regression.
- **D3. Sums count items [M][R].** A sum of probabilities over items grows with the number of items.
- **D4. Near-zero probabilities carry the "gain" [M], confirmed [new].** Trees split on values like 10⁻¹⁶. Rounding to 3 decimals removes the manifoldcf commit gain under both model settings (section 2.1).
- **D5. "Beats the control" is not evidence [new].** Random columns lift the team's control by +0.003 to +0.075 AUC; in cayenne commits they beat the real facts (0.642 against 0.601) (section 2.1).
- **D6. The placebo is built wrongly [new].**
  - (a) Shuffling sums within a date gives 19.3% (manifoldcf) and 11.8% (cayenne) of files with fix history a sum larger than their number of items, which is impossible. So the placebo destroys the count as well as the content.
  - (b) `final_test.py:143` scores shuffled facts with models trained on real facts, and does not retrain.
- **D7. Facts that are almost always zero [M].** Revert: 0 for 98–99% of files. Workaround: "yes" for 1.3% of commit inputs. Unlinked fix: forced to 0 by the issue link for 65–79% of files.
- **D8. The hand check was skipped, and the template leaked [R][P].** In 40% of commit answers the evidence field is the literal word "quote". **[new]** The schema asks for the answer *before* the evidence.
- **D9. Little to read [R][M].** Median commit input 18 tokens. Inputs are cut at 6,000 tokens. Qwen3 may have seen these Apache projects in training (deviations D1).
- **D10. History text can sort commits, but not files [new, tested].** The best history-text answer, commit type, carries real signal: files whose recent commits are mostly cleanup are safer. But in the full ranking it adds 0–2 found files, and a keyword rule does as well (section 2.3).

### E. Re-scoring and swap rules

- **E1. Two re-scoring models on different scales [R][M][P].** The re-score is below the base score for 60–87% of the same files.
- **E2. The quantile rule cannot be used under a budget [M].** It needs a re-score, and so the LLM, for every file in the pool. It also can only lower A's total by construction.
- **E3. The ratio rule multiplies by 0.01 to 35 [M].** It divides one overfit score by another.
- **E4. Pools hand out different scores [M].** The middle of the commit pool gets 0.0447 and the middle of the fix pool 0.0114 (manifoldcf 2018-01-01).

### F. Selector

- **F1. A target that is at least 97% zeros, and does not match its use [M][R].** The target measures one swap; the method swaps 57–200 files at once. R² on a left-out date is below 0 for all four selectors.
- **F2. Dev numbers use the future [new].** `selector.py:173` trains the selector for middle date *d* on all other middle dates, including later ones.
- **F3. C compares two models' outputs as if on one scale [new].** `selector.py:185`.
- **F4. A and B choose from commit history only; C from both [M].**
- **F5. In manifoldcf the budget covers almost every file with recent commits [R][M][P].** A, B, near-line and random become the same method on two test dates.
- **F6. Selector inputs shift at test time [new].** The selector learns from rolling-run scores but is applied to scores from models trained on all dev dates.

### G. Evaluation

- **G1. Bootstrap over files [R][M][P].** Intervals are too narrow when positives come from shared commits.
- **G2. Pooled recall is dominated by one date [R].** 350 of cayenne's 422 test positives are on 2017-01-01.
- **G3. No pre-declared primary comparison [new].** See A3.

### H. Repository and process

- **H1. Nothing is merged into `main` [R][P].** This branch (`ilayda`) is cut from `main`, so the scripts in `scripts/` need code from the other branches.
- **H2. `reproduce.py` stops at `llm-run` [new].** LLM facts, re-scoring, selectors and the final test are not stages.
- **H3. Committed data against the team rule [new].** `release_2026-12-15/` and `final_dates_test/labels/` hold parquet files and models in git.

## 2. Checks run for this review

All on the released data (`release_2026-12-15`, the build before rules 1–3), dev dates only, LightGBM 4.7 (not the locked version; it reproduced the team's D4 numbers exactly).

**Model settings:**
- "Team" = `base_model.PARAMS`.
- "Small" = 4 leaves, at least 50 files per leaf, L2 penalty 10, 100 trees. This is one setting chosen once, not tuned.

**Recall** = recall at 20% of lines, mean over middle dates, reading until the next file would pass 20% of the date's lines.

### 2.1 LLM facts against controls (`scripts/14_llm_gain_vs_controls.py`)

Files with that kind of history only, as in `rescore_model.py`. Shuffles and random columns: 30 repeats.

| AUC on middle dates | Model | Control | Real LLM sums | Control + 3 random columns | Sums shuffled within date × item count (share ≥ real) | Real, 3 decimals | Yes-counts |
|---|---|---|---|---|---|---|---|
| manifoldcf, past fixes (36 pos.) | team | 0.779 | 0.795 | 0.782 | 0.785 (30%) | 0.787 | 0.755 |
| | small | **0.829** | 0.832 | 0.824 | 0.828 (27%) | 0.839 | 0.834 |
| manifoldcf, recent commits (36) | team | 0.761 | 0.804 | 0.774 | 0.763 (0%) | **0.751** | 0.744 |
| | small | **0.811** | 0.823 | 0.809 | 0.806 (0%) | **0.812** | 0.813 |
| cayenne, past fixes (48) | team | 0.548 | 0.621 | **0.610** | 0.602 (23%) | 0.606 | 0.561 |
| | small | **0.717** | 0.725 | 0.723 | 0.723 (40%) | 0.726 | 0.726 |
| cayenne, recent commits (73) | team | 0.567 | 0.601 | **0.642** | 0.598 (53%) | 0.534 | 0.556 |
| | small | **0.708** | 0.710 | 0.710 | 0.702 (23%) | 0.704 | 0.708 |

What it shows:
- **The team's control is weak because it overfits.** Random columns raise it by 0.003 to 0.075. A smaller model raises it by 0.05 to 0.17 without any LLM input.
- **With the smaller model, the LLM adds +0.002 to +0.012.**
- **The one case where real facts beat every shuffle** (manifoldcf commits) loses its gain when rounded to 3 decimals: 0.823 → 0.812, against a control of 0.811.
- **Yes-counts do as well as sums**, so the reason given for D4 no longer holds.

### 2.2 Base model and ranking (`scripts/15_fix_recency_signal.py`, first rows)

All files. Trained on the oldest dates except the first (which has no previous date), scored on the middle dates.

| Recall at 20% of lines | manifoldcf (55 pos.) | cayenne (90 pos.) |
|---|---|---|
| Team model, Equation 1 (what was run) | 0.241 | 0.285 |
| Team model, score per line | 0.366 | 0.251 |
| Small model, Equation 1 | 0.210 | 0.345 |
| **Small model, score per line** | **0.385** | **0.366** |

- In manifoldcf most of the gain comes from ranking by score per line.
- In cayenne it comes from the smaller model.
- Only the two together win in both projects.
- REPORT.md agrees: logistic regression with score per line found 56 of 145 dev positives, against 35.

### 2.3 Other history signals (`scripts/15`, `16`, `17`)

| Signal | What it is | Result |
|---|---|---|
| Fix recency (script 15) | "Fixed in the last 6 / 12 months", from the previous dates' labels; the cache idea of Kim et al. (ICSE 2007) | Small model, score per line: manifoldcf 0.385 → **0.340**, cayenne 0.366 → 0.366. Only 18% (manifoldcf) and 4% (cayenne) of dev positives were fixed in the previous half-year |
| Commit type mix (script 16) | The LLM's unused `type` answer (fix / behavior change / cleanup / unclear), as shares per file | Real signal among files with the same number of commits. Cleanup share is protective (AUC 0.70 manifoldcf, 0.61 cayenne, read inverted); fix share is risky in manifoldcf (0.69). Only 3% of count-preserving shuffles match it in manifoldcf, 23% in cayenne |
| Commit type vs keywords (script 17) | Same counts from the LLM or from a keyword rule written before seeing results; all files | Found at 20% of lines (score per line): manifoldcf 18 → 18 (LLM) / 19 (keywords) of 55; cayenne 34 → 36 (LLM) / 34 (keywords) of 90. LLM and keyword types agree on 45% of commits |
| Who has history | Share of dev positives with no history at all | 17–18% (manifoldcf), 11–17% (cayenne) |

What it shows: the LLM can classify commits, and that classification does make the change count cleaner. But the effect on the ranking is a file or two, and a keyword rule gets most of it. The cause is D1. The only thing that differs between files of one commit is *which* commits they have, and counts already capture most of that.

### 2.4 Design-pattern roles from class names (`scripts/18_name_roles.py`)

Roles from the class name only (`*Factory`, `*Adapter`, `*Builder`, `*Listener`, `*Exception`, `Abstract*`, ...).

- **Some roles are clearly riskier, consistently.**
  - manifoldcf `*Connector`: 0.229 and 0.066 against base rates 0.047 and 0.011.
  - cayenne `*Adapter`: 0.132 and 0.032 against 0.020 and 0.008.
  - `*Exception` classes are never buggy.
- **The model gains nothing from them.** Found files: manifoldcf 18 → 18, cayenne 34 → 36. The six facts already pick those files out, because they are large and change often.
- **The literature agrees the effect is weak.** It is mixed (Vokáč 2004; Gatrell & Counsell 2011; Mohammed & Elish 2015), and largely goes through size and change frequency.

**Limits of all checks:** one data split, 55 and 90 dev positives, two projects, the old build.

## 3. What changes in the method, and why

Each change: what was done before, what replaces it, why (with the evidence), and how we will know it worked. Each needs an entry in `deviations_from_draft.md` saying it was decided after the pilot test was opened.

### M1. Test set: the newest 3 dates of the 12 hand-labelled projects
- **Old:** the newest 3 dates of manifoldcf and cayenne (already opened); PLAN.md proposed tika and nutch.
- **New:** the newest 3 dates of the 12 projects in `release_files/README.md`. manifoldcf and cayenne become the pilot.
- **Why:**
  - The pilot test is open and can no longer choose anything.
  - It had 6 dates and 64 independent fix groups, and one file was worth 2.6 points (A4, A5).
  - The 12 projects give 36 untouched dates and about 300 expected positives (middle-date rate × 3, summed). They are already built and labelled on the dev dates, and tika and nutch are not.
- **Check:** the power calculation in Phase 2 shows what difference the 36 dates can detect.

### M2. Main label: `label_clean`
- **Old:** `label`: any change by a validated fix commit.
- **New:** `label_clean`: the change has a hand-labelled bug-fix line, not a package or import line. `label` stays as a sensitivity check.
- **Why:**
  - Tangled and mechanical fix commits made many files "buggy" at once: three commits touched 249 of 350 cayenne positives on one date (B2).
  - In santuario-java, a package rename marked as a fix made 42 of 50 files on one date positive.
  - `label_clean` removes such files using hand checks rather than a size cut-off.
- **Check:** B6 coverage per year is above 90% in the newest years; otherwise flag the project before the test.

### M3. Evaluation: rolling, per project-date, commit-level intervals
- **Old:**
  - one fixed split (train on the oldest dates, score the middle dates);
  - pooled recall;
  - bootstrap over files;
  - ties broken by smaller file.
- **New:**
  - each middle date scored by a model trained on all earlier dates;
  - the unit is (project, date);
  - intervals resample fix commits within a date and dates within a project;
  - one tie rule for all rankings (average over random tie-breaks);
  - also report files read, clean files read before the first positive, recall at 10% and 30%, and fix commits found.
- **Why:**
  - One or two dates decided earlier results (C5, G2).
  - Bootstrapping files treats one 13-file commit as 13 pieces of evidence (A4, G1).
  - The size tie-break gave simple rules a hidden bonus (C4).
  - Score per line needs the "files read" count to be judged fairly (C3).
- **Check:** in fixed-split mode the harness reproduces `evaluate_base.py` for the pilot.

### M4. Simple rankings are required baselines
- **Old:** no re-scoring, random files and the placebo.
- **New:** also random, smallest first, lines of code, changes in 12 months, past fixes, each per line too, on every date.
- **Why:**
  - On the pilot test, "changes in 12 months" found 19 of 38 manifoldcf positives against the model's 10.
  - Smallest first found 129 of 422 in cayenne against 87.
  - The base model was not clearly better than random order (REPORT 1).
- **Check:** every result table has these rows.

### M5. Win rule from a power calculation, and one primary comparison declared in advance
- **Old:** C beats A and the placebo by 2 points; three swap rules and six comparisons were reported.
- **New:** the rule is stated in files and fix commits, set at least as large as the difference the 36 test dates can detect (simulated from dev rates and commit clump sizes). One primary comparison is written in `PROTOCOL.md` before the test. Proposed: the base model retrained with the main arm's LLM facts against the base model (Phase 7).
- **Why:** 2 points was less than one manifoldcf file (A5), and many comparisons on few positives make one look good by chance (A3, G3).
- **Check:** `PROTOCOL.md` is frozen before the test is opened.

### M6. Base model: a smaller, regularised model
- **Old:** LightGBM, 200 trees, 31 leaves, at least 20 files per leaf, no early stopping (`03_models/base_model.py`).
- **New:** candidates chosen on dev dates. The current model stays as the reported draft model.
  1. Small LightGBM (4–8 leaves, at least 50 files per leaf, L2 penalty), with the number of trees chosen by early stopping on the last training date.
  2. Logistic regression on log(1 + fact).
  3. Candidate 1 on facts turned into percentiles within each date.
- **Why:**
  - The model memorises: AUC 0.98 on training files against 0.74 and 0.67 on dev dates, and dev log loss is best at 10–50 trees (C1).
  - One untuned small setting raises the no-LLM control's AUC by 0.05 to 0.17 (section 2.1), and raises recall in cayenne from 0.285 to 0.345 with Equation 1 (section 2.2).
  - Candidate 3 answers drift (B5): activity and positive rates fall a lot over time, and percentiles within a date remove the level.
- **Check:** the chosen model and ranking beat every simple ranking (M4) over the project-dates, with the commit-level interval above 0.

### M7. Ranking: score per line, with Equation 1 still reported
- **Old:** Equation 1, score / (1 + size percentile).
- **New:** score per line; Equation 1 reported as the draft's ranking; "classify before sort" (top 20% by score, then smallest first) as a third option.
- **Why:**
  - Equation 1 divides by at most 2, so its order is almost the plain score order (rank correlation 0.99), and a few huge files use up the budget (C2).
  - Score per line finds more in all four pilot cases and raises manifoldcf dev recall from 0.241 to 0.366 with the current model (section 2.2).
  - Classify before sort is the literature's answer to score per line reading many tiny files (C3).
- **Check:** recall at 20% of lines together with files read; if score per line wins only by reading far more files, prefer classify before sort.

### M8. What the LLM reads: open bug reports matched to file paths (main LLM arm)
- **Old:** the LLM reads each file's history: the last 5 fix items (commit message and bug report) and the last 10 commit messages.
- **New:**
  - For each bug report that is open on date *d*, the LLM reads the report as it was on *d* (title, description, comments before *d*, any pasted stack traces).
  - It also reads a list of up to 20 candidate **file paths**: no file content.
  - It answers, per candidate, whether a fix for this report would most likely change that file.
  - Per file and date, the model gets three facts over the open reports that list the file:
    - the number of such reports;
    - the strongest answer (max);
    - the share of "yes" answers.

    The prompt, the LLM's output, the features and a worked example are in Appendix A.
- **Why:**
  - **The label asks this.** A positive is a file that gets a validated fix in the next 6 months, and many such fixes answer bugs that are already reported on *d*. Mapping open reports to files predicts that directly.
  - **It is file-specific.** The answer is per (report, file), so files of one commit no longer share an answer, which fixes the root cause in D1 and D10.
  - **It is new information.** Open reports are not in the six facts. History text mostly repeats the counts (D2, D3, section 2.3).
  - **It needs no code.** The rule that the LLM may not read code rules out every file-specific history signal in the literature (section M15).
  - **It is known to work in related settings.** Finding the files for a bug report is an established task with learned rankers (Ye et al., FSE 2014). LLM pipelines are reported to pick the right file first for roughly 60–73% of issues (Agentless, SWE-bench Lite, Python projects; resolved issues, not open ones).
  - **It can be checked.** SmartSHARK links later fixes to their issues, so the true files are known on dev dates.
- **Conditions:**
  - File paths and pasted stack traces must count as allowed (decision 1 in section 5).
  - The coverage check must pass: at least about 25% of dev positives fixed by an issue that was already open on *d*.
  - Status, resolution and type must be rebuilt as of *d* (B9).
- **Check:** the LLM's hit@1 beats text search on dev dates, and the file facts beat their non-LLM versions in Phase 5.

### M9. History-text facts: kept as a second arm, redone, expected to be negative
- **Old:** six yes/no facts (high-risk kind, cause unclear, partial fix, unlinked fix, workaround, revert), summed over items.
- **New:** the history-text facts become the second arm:
  - commit type shares (fix / behavior change / cleanup / unclear) replace unlinked fix, workaround and revert;
  - the three fix-item facts are kept as shares;
  - all are judged with the controls of M13.
- **Why:**
  - Commit type is the only history-text answer with a signal among files with the same number of commits (section 2.3).
  - Workaround and revert are almost always zero, and unlinked fix is forced to zero by the issue link (D7).
  - The study still needs an honest answer to its original question ("does reading history text help?"). On the evidence so far, the answer is likely "no, beyond counts, because files of one commit cannot be told apart". That is a finding if it is shown with the proper controls.
- **Check:** Phase 5 table; a negative result is reported, not dropped.

### M10. Facts as "any" and "share", with near-zero probabilities set to 0
- **Old:** sums of answer probabilities (deviations D4).
- **New:** "any yes" and "share of yes" per file, next to the item count. Probabilities below 0.001 are set to 0. Sums kept only as a sensitivity check.
- **Why:**
  - Sums grow with the number of items (D3).
  - Their advantage came from differences between near-zero probabilities (D4) and from an overfit control (D5).
  - With a smaller model, yes-counts do as well as sums (section 2.1), so the reason for D4 no longer holds.
- **Check:** the rounding row in Phase 5 changes nothing.

### M11. Prompts and inputs
- **Old:**
  - Answer before evidence, and the "quote" placeholder in the output template.
  - Issue keys masked only for the pilot projects.
  - Hand check after the full run.
- **New:**
  - Evidence ("clues") before the answer, and no placeholder text.
  - Every JIRA-style key masked (`\b[A-Z][A-Z0-9]+-\d+\b`).
  - A hand check before the full run, as the draft planned. For M8, true files are known automatically, so the hand check covers only the `code_bug` question.
- **Why:**
  - 40% of commit answers copied the word "quote" (D8).
  - With the answer first, the model commits before it quotes anything (D8).
  - On the 12 projects, keys like `MATH-123` would reach the LLM and name the project (B7).
- **Check:** no key left in a scan of all inputs; kappa ≥ 0.6 on the hand-checked question.

### M12. Re-scoring: one model, no swap rules
- **Old:** a re-scoring model per kind of history, trained on files with that history, and a swap rule (raw, quantile or ratio) to put re-scores into the base ranking.
- **New:** one model on all files: the M6 model plus the LLM facts, set to 0 where a file has none. The score of this model is the ranking score.
- **Why:**
  - Separate models sit on different scales: the re-score is below the base score for 60–87% of the same files (E1).
  - The quantile rule needs the LLM for every file in the pool and can only lower A's total (E2).
  - The ratio rule multiplies by 0.01 to 35 (E3).
  - Pools hand out different scores (E4).
  - One model removes all four problems.
- **Check:** none needed beyond Phase 5.

### M13. Controls for any LLM gain
- **Old:** a control model without the LLM facts, and a placebo that shuffles facts within a date (not retrained in the final test).
- **New:** for each arm, the LLM version must beat all of:
  - the item count;
  - three random columns;
  - a keyword version (the keyword rule of script 17 for history; class-name mentions, stack frames, linked commits and path search for M8);
  - a placebo that shuffles within (date, item count), or for M8 among the candidates of the same report, **retrained**, 40 times;
  - the facts rounded to 2 decimals.
- **Why:**
  - Random columns raised the team's control by up to 0.075 AUC (D5).
  - The old placebo destroyed the count too and made impossible rows (D6a), and was not retrained (D6b).
  - Keyword rules did as well as the LLM for commit type (section 2.3).
- **Check:** the Phase 5 rule.

### M14. Budget and selector: paused (no ridge models in the current plan)
- **Old:**
  - ridge regression selectors (`03_models/selector.py`) choose 10% of files to re-score, with a rank-based target;
  - A and B use commit history, C uses both;
  - C compares the outputs of two ridge models;
  - targets are single swaps;
  - leave-one-date-out uses later dates.
- **New:** the selectors are paused until an LLM arm passes Phase 5, so **no ridge model is trained in Phases 0–5**. The only linear model left is logistic regression, which is a base-model candidate (M6). It predicts the label directly and is not a selector. If the selector is resumed (Phase 6):
  - budget in tokens or unique inputs;
  - A, B and C choose from the same pool;
  - training on earlier dates only;
  - a target for the whole chosen set;
  - one model and one scale for all kinds of history, so C no longer compares two models' outputs;
  - the perfect selector checked first.

  The model for a learned selector is not fixed. Ridge is still an option, judged against the perfect selector and the simple rules (A, near-line, random).
- **Why:**
  - **The budget was not a real constraint (A1).** Reading every history of every file on every date of the pilot cost about 7 GPU-minutes. A selector solves a problem the pilot data does not have.
  - **Files cost very different amounts (A2).** Fix history is a median of 468 tokens per file, commit history 51. A budget counted in files does not measure the work.
  - **The ridge selectors learned nothing that carried over (F1).** The target is at least 97% zeros and measures one swap, while the method swaps 57–200 files at once. R² on a left-out date is below 0 for all four selectors.
  - **Their dev numbers used the future (F2).** `selector.py:173` trains the selector for middle date *d* on all other middle dates, including later ones.
  - **C compared two ridge outputs as if they were on one scale (F3).** It was also judged on a larger pool than A and B (F4).
  - **Why it may come back:** for M8 the cost is real again (one LLM call per open report and date), so choosing which reports or files to read can matter there.
- **Check:** the perfect selector beats A by the win rule on dev dates before a learned one is built. If it does not, no learned selector can, and the selector is reported as not needed.
- **Alternative for the group (decision 6 in section 5):** keep the selector as a **secondary result** even if no LLM arm passes, because it was the draft's main idea. It would be redone as above and run on the history-text arm, and reported next to the perfect selector. Cost: Phase 6 work regardless of the Phase 5 result.

### M15. Considered and not adopted
| Idea | Why not |
|---|---|
| Fix recency ("fixed in the last 6/12 months") | Lowers manifoldcf recall (0.385 → 0.340), no change in cayenne; only 4–18% of positives were recently fixed (section 2.3). The literature agrees: the bug cache is not much better than a naive model (Rahman et al., FSE 2011) |
| Design-pattern roles from class names | 0–2 more files found; the risky roles are already picked out by size and history (section 2.4); mixed literature |
| History signals that read the file's own changes: core fix count, fragile fixes, recurring problems, essential changes | The most promising history signals in the literature (Herbold et al. 2022; Yin et al. 2011; Park et al.; Kawrykow & Robillard 2011), but they need the file's diff, which the no-code rule forbids. They are the next step if the rule changes. H1 (core fix count) could be bounded first without the LLM, using the hand line labels |
| Code smells, semantic code features, LLM reading whole files | Need code. Code metrics also barely change between dates and keep flagging the same files (Rahman & Devanbu, ICSE 2013) |
| Commit message quality | Still shared by all files of a commit (D1) |

## 4. Implementation plan

Each phase has a "done when" check on dev dates; the next phase starts only after it passes. The "Change" column points to section 3. All paths are on the `hand-labelled-data` line of branches.

### Phase 0. Repository and protocol

| Task | Where | Change | Done when |
|---|---|---|---|
| Merge the branch line into `main` by pull request; rebase `ilayda` on it | git | H1 | `main` holds the pipeline and both analysis folders |
| Write `PROTOCOL.md` before any new modelling: main label, test set, primary metric and comparison, win rule, candidates, repeats | repo root | M1, M2, M5 | Signed off by the group |
| Add `reproduce.py` stages: `llm-facts`, `rescore`, `evaluate`, `final-test` (refuses to run unless `PROTOCOL.md` is frozen) | `reproduce.py` | H2 | `--list` shows the whole path |
| One deviations entry per change in section 3 | `deviations_from_draft.md` | all | |
| Decide on committed data; update the root README and `hand_labels/README.md` | | H3 | |

### Phase 1. Data

| Task | Where | Change | Done when |
|---|---|---|---|
| `load_dev(project, groups, label="label_clean")`; the 12 projects in `PROJECTS` | `03_models/dev_data.py`, `01_data/eda/common.py` | M1, M2 | Every script takes the label as a parameter |
| New column `label_fix_commits` (the fix commits behind each positive) | `01_data/build_snapshots.py:434-448` | M3 | Rebuild matches the old labels row for row |
| Line-label coverage of fix commits per year (commit level only) | `01_data/checks/` | M2 (B6) | Table per project |
| PLAN.md section 4 checks for the 12 projects | `01_data/checks/project_checks.py` | M1 | Table in `DATA_SUMMARY.md` |
| Re-export issue status, resolution and type-change events from MongoDB (find the field names with `D.event.distinct("status")`) | `01_data/export_tables.py` | M8 (B9) | Each issue's status and type can be rebuilt for any date |
| **Coverage check:** share of dev positives fixed by an issue that was open on *d* (status and type as of *d*) | `02_llm/checks/open_report_coverage.py` | M8 | **Go if at least about 25%; otherwise M8 is dropped** |
| Pilot test labels with git renames (post-mortem only) | `04_eval/final_labels.py` | B1 | cayenne 2016-07-01 has about 63 positives |

### Phase 2. Evaluation harness, before any model change

| Task | Where | Change | Done when |
|---|---|---|---|
| Rolling harness: a ranker is `(train_rows, day_rows) -> score` | `04_eval/harness.py` | M3 | Reproduces `evaluate_base.py` in fixed-split mode |
| Metrics: recall at 10/20/30%, files read, clean files before the first positive, Popt, budget used, fix commits found | `04_eval/metrics.py` | M3 | Unit-tested on hand-made dates |
| One tie rule for every ranking | `metrics.reading_order` | M3 (C4) | |
| Simple rankings | `04_eval/baselines.py` | M4 | |
| Commit-level intervals; Wilcoxon and Cliff's delta over project-dates | `04_eval/stats.py` | M3 (G1) | |
| Power simulation; win rule set from it | `04_eval/power.py` | M5 | Rule written in `PROTOCOL.md` |

### Phase 3. Base model and ranking

| Task | Where | Change | Done when |
|---|---|---|---|
| Candidates: current LightGBM, small LightGBM with early stopping, logistic regression, small LightGBM on percentile facts | `03_models/candidates.py` | M6 | |
| Rankings: Equation 1, score per line, classify before sort | `04_eval/metrics.py` | M7 | |
| Choose by mean recall at 20% of lines over project-dates; if a simpler pair is within the interval of the best, take it | harness | M6, M7 | The chosen pair beats every simple ranking with the commit-level interval above 0. **If none does, the LLM arms build on the best simple ranking** |

### Phase 4a. Open bug reports → file paths (if Phase 1's coverage check passed)

| Task | Where | Change | Done when |
|---|---|---|---|
| Open reports per date: created before *d*, not resolved on *d*, type Bug on *d*; text as of *d* (`items.issue_as_of`); keys masked, class names kept | `02_llm/open_reports.py` | M8, M11 | |
| Up to 20 candidates per report: class names in the text, project frames in stack traces, files of earlier commits mentioning the key, path text search; **listed in path order** so the LLM is not anchored by the search rank | `02_llm/candidates.py` | M8 | **Candidate recall** (true files among the 20) reported per project; improve the search first if below about 60% |
| Non-LLM facts: open reports naming the class, ranking the file in the search's top 3, with an earlier commit changing the file | `02_llm/report_facts.py` | M13 | |
| Prompt `report_files` (Appendix A) and its schema generated in code; `max_tokens` 400; count calls and tokens before the run | `02_llm/prompts/`, `versions.json`, `run_qwen.py` | M8, M11 | Cost estimate agreed |
| Facts per (file, date): `n_reports` (no LLM), `report_p_max` and `report_share` (LLM, each per report weighted by P(code_bug)); `report_p_sum` only as a sensitivity check. Definitions and an example in Appendix A | `02_llm/report_facts.py` | M8, M10 | A file in no open report gets 0 for all three |
| Localisation quality on dev dates: hit@1 and hit@3, LLM against search | `02_llm/checks/` | M8 | LLM hit@1 above the search's |

### Phase 4b. History-text arm, redone

| Task | Where | Change | Done when |
|---|---|---|---|
| Mask every JIRA-style key | `02_llm/build_inputs.py:37`, `test_inputs.py` | M11 | No key left in a scan |
| New prompt versions: evidence before answer, no placeholder | `02_llm/prompts/` | M11 | Old versions still load |
| Hand check before the run (new 160-item sample from the 12 projects' oldest dates) | `hand_labels/` | M11 | kappa ≥ 0.6 |
| Facts: commit type shares; fix-item facts as any/share; probabilities below 0.001 set to 0; drop workaround, revert and unlinked fix | `02_llm/llm_facts.py` | M9, M10 | |
| Keyword version of every fact (script 17's rule, frozen) | `02_llm/keyword_facts.py` | M13 | |

### Phase 5. Does either LLM arm help? (no budget, no selector)

One model for all files (M12). For each arm, every row is the Phase-3 model plus the inputs listed:

| Inputs added | What it rules out |
|---|---|
| — | |
| item counts | the count (D2, D3) |
| 3 random columns | a gain from extra columns alone (D5) |
| non-LLM version (keywords; for M8: mentions, stack frames, linked commits, path search) | "an LLM is not needed" |
| LLM facts shuffled within (date, item count), or among a report's candidates for M8; retrained, 40 times | the content of the answers (D6) |
| LLM facts rounded to 2 decimals | near-zero digits (D4) |
| **LLM facts** | |

- **Done when:** the LLM row beats every other row on recall at 20% of lines (mean over project-dates, commit-level interval above 0), and fewer than 5% of shuffles reach it.
- **History arm, also:** compare files with the same item count.
- **Open-report arm, also:** report separately on positives that were *not* fixed in the previous 12 months. That is where an LLM has to add something; Hesamolhokama et al. (arXiv 2025) argue that labels carried over from earlier versions inflate file-level accuracy.
- **If an arm fails:** report it as a negative result with this table.

### Phase 6. Budget and selector (only if an arm passes Phase 5, or if the group keeps it as a secondary result)

No ridge model is trained before this phase. See M14 for the reasons.

| Task | Where | Change | Done when |
|---|---|---|---|
| Budget in tokens or unique inputs, not files | `03_models/selector.py` | M14 (A2) | |
| A, B and C choose from the same pool; one model and one scale for all kinds of history | `03_models/selector.py:185` | M14 (F3, F4) | |
| Train only on earlier dates | `03_models/selector.py:173` | M14 (F2) | Each dev date's selector sees only earlier dates |
| Perfect selector (knows which swaps help) | `03_models/selector.py` | M14 | Beats A by the win rule on dev dates; **otherwise stop here and report that no selector is needed** |
| Learned selector, with a target for the whole chosen set; ridge is one candidate | `03_models/selector.py` | M14 (F1) | Beats A, near-line and random by the win rule on dev dates |

### Phase 7. Freeze and test once

- Mark `PROTOCOL.md` frozen, tag the commit, and record the data checksums.
- Run the test on the newest 3 dates of the 12 projects, once. Report these models:

  | Model | Why it is reported |
  |---|---|
  | Draft base model: team LightGBM, Equation 1 | What the draft proposed; shows how much M6 and M7 alone changed |
  | Base model: the Phase-3 model and ranking | The reference for the LLM arms |
  | Base model retrained with the LLM facts, for each arm (M8, M9) | The draft's question: does the model rank better with the LLM facts? |
  | Base model retrained with the control inputs of Phase 5 (item counts, random columns, non-LLM version, shuffled LLM facts) | Shows whether a gain comes from the LLM's answers or from what the controls also have |
  | Every simple ranking (M4) | Shows whether any model is needed |
  | Selector, if Phase 6 ran | |

  Both arms are reported, even one that failed Phase 5: a negative result on untouched dates is stronger than one on dev dates.

- **Primary comparison:**
  - The base model retrained with the main arm's LLM facts against the base model, on recall at 20% of lines, over project-dates, with the win rule (M5).
  - To say the gain comes from the LLM, the retrained model must also beat the Phase 5 control rows.
  - The final wording is fixed in `PROTOCOL.md`.
- **Same conditions for every model:**
  - the same learner and settings (the number of trees is chosen by early stopping separately for each model, by the same rule);
  - the same training dates and rows;
  - the same ranking;
  - the same tie rule.

  The only difference between the base model and the retrained one is the added columns.
- **Breakdowns:**
  - per date, per project, and pooled;
  - with and without dates that have one dominant fix commit;
  - `label_clean` and `label`.
- Report manifoldcf and cayenne as the pilot whose test was opened early.

### Phase 8. Write-up

- **The question:** what can an LLM that reads only project text add to file-level defect prediction? Two text sources answer it:
  - history text: M9, expected negative, with the reason D1 and the evidence in sections 2.1 and 2.3;
  - open bug reports: M8.
- **Threats to validity:**
  - the label measures "fixed soon" (B3);
  - Qwen3 may have seen these projects, a larger risk for M8, which reads reports whose fixes are public;
  - inputs are cut at 6,000 tokens;
  - drift;
  - SmartSHARK link errors.

## 5. Decisions for the group

1. **Does "no code" allow file paths and stack traces pasted into bug reports?** If not, M8 is dropped, and the study is M6/M7 plus the history-text arm (M9).
2. Test set and label: M1 and M2.
3. Order: the "does the LLM help on all files" test (Phase 5) before any budget or selector work (M14).
4. Withdraw D4 (sums) and the quantile and ratio rules (M10, M12).
5. The candidate list (M6, M7), and the win rule from the power calculation (M5).
6. The selector (M14): paused unless an LLM arm passes Phase 5 (the plan as written), or kept as a secondary result whatever Phase 5 shows, because it was the draft's main idea.

## Appendix A. M8: prompt, output, features and an example (text and paths only)

System prompt (`02_llm/prompts/report_files.txt`):
```
You read one bug report from an open-source Java project, as it stood on a given date, and a
numbered list of candidate source files of the project on that date. Decide which files a fix
for this report would most likely change.

Rules
- Use only the report and the candidate list. Do not use anything you may know about the project
  or the issue.
- Issue keys are replaced by ISSUE-1, ISSUE-2, ... . Long texts are cut at a length limit; judge
  only what is shown.
- The fix may change a file the report does not name: the class that throws the error, computes
  the wrong value, or implements the behavior the report describes. Judge from the path and the
  class name.
- In a stack trace, the frames in the project's own code nearest to the error are the strongest
  clue. Library frames (java.*, javax.*, other products) are not candidates.
- A fix usually changes one to three files. Answer "yes" only for files you expect the fix to
  change, not for every related file.

Questions
1. clues: First copy the words of the report that point to where the fault is: class, method or
   field names, error messages, stack frames, settings or features. At most 30 words; "" if none.
2. code_bug: Does the report describe wrong behavior of the project's own Java code that a code
   change would fix? Answer "no" for a feature request, a question, or a documentation, build,
   test, dependency or other-product problem.
3. F01 ... F20: Would a fix for this report most likely change this candidate file?
   If code_bug is "no", answer "no" for every file.

Output
Return only this JSON object, with no other text:
{"clues":"...","code_bug":"yes or no","F01":"yes or no",...,"F20":"yes or no"}
```

User message, built by code:
```
Bug report ISSUE-1, as of the prediction date. Reported 2016-03-02; 4 comments so far.
Title: <title as of d>
Description:
<description as of d>
Comments, oldest first:
[Comment 1] ...
Earlier commits that mention ISSUE-1:
- "Partial fix for ISSUE-1, shutdown still throws" changed F07, F12
Candidate files:
F01 cayenne-server/src/main/java/org/apache/cayenne/access/DataContext.java
F02 cayenne-server/src/main/java/org/apache/cayenne/access/DataDomain.java
...
```

**Schema:** `clues` (string), then `code_bug` and `F01`–`F20`, each `{"enum": ["yes", "no"]}`, in that order. `llm.value_probs` reads P(yes) per file unchanged.

**Size:** report text cut at about 2,500 tokens (title, description and stack traces first, then the first and last comments). The whole call fits the current 8,192-token context.

### What the LLM returns

One call per open report and date. The output follows the schema, for example:
```json
{"clues": "NullPointerException in DataContext.commitChanges ...",
 "code_bug": "yes",
 "F01": "no", "F02": "no", "F03": "yes", ..., "F20": "no"}
```
The text answers are not used directly. `llm.value_probs` turns each yes/no field's log-probabilities into:
- **P(code_bug):** how likely the report is a real code bug (not a feature request, documentation, build or other-product problem);
- **P(Fk = yes)** for each candidate *k*: how likely a fix for this report changes that file.

`clues` is not a feature. It makes the model quote its evidence before answering, and it is what the hand check reads.

The signal for report *r* and file *f* is **P(code_bug) × P(F = yes)**. Values below 0.001 are set to 0 (M10).

### Features of the model (M12)

One row per (file, date), all files, label `label_clean`. Each date's model is trained on all earlier dates.

| # | Feature | Source | When *f* is in no open report |
|---|---|---|---|
| 1–6 | `loc`, `methods`, `max_ccn`, `changes_12m`, `authors_12m`, `past_fixes` (or their percentiles within the date, if Phase 3 picks those) | as before | — |
| 7 | `n_reports`: open reports that list *f* as a candidate | candidate step, no LLM | 0 |
| 8 | `report_p_max`: the largest P(code_bug) × P(F = yes) over those reports | LLM | 0 |
| 9 | `report_share`: share of those reports where P(code_bug) × P(F = yes) > 0.5 | LLM | 0 |

`report_p_sum` (the sum over reports) is kept only as a sensitivity check.

Why these and not sums or counts:
- **Max and share don't grow with the number of reports.** A sum or a yes-count does, and large central classes are candidates for many reports. That is the D3 problem again, and it would repeat what `loc` and `changes_12m` already say.
- **`n_reports` is a feature on its own,** so the control row in Phase 5 has it too. The LLM then gets credit only for *which* reports point at the file, not for *how many* list it (as D2 did for item counts).
- **Both LLM facts are weighted by P(code_bug),** so feature requests and build problems count for little even when they name the file.

The model's score goes straight into the ranking chosen in Phase 3; there is no swap rule. In Phase 5, the other rows replace features 8 and 9 with:
- nothing;
- random columns;
- the non-LLM versions;
- the LLM values shuffled among the same report's candidates;
- the LLM values rounded to 2 decimals.

### Example

`DataContext.java` on 2016-07-01 is a candidate in three open reports:

| Report | P(code_bug) | P(F = yes) | P(code_bug) × P(F = yes) |
|---|---|---|---|
| r1 | 0.90 | 0.80 | 0.72 |
| r2 | 0.30 | 0.60 | 0.18 |
| r3 | 0.95 | 0.05 | 0.05 |

The file's features 7–9 are:
- `n_reports` = 3;
- `report_p_max` = 0.72;
- `report_share` = 1/3 (only r1 is above 0.5).

`report_p_sum` would be 0.95. A file listed in ten reports with 0.10 each would reach a similar sum (1.0) with much weaker evidence, which is why the sum is not a main feature.

## Appendix B. Literature cited

- Herbold et al., [A fine-grained data set and analysis of tangling in bug fixing commits](https://arxiv.org/abs/2011.06244v4), EMSE 2022
- Yin et al., [How do fixes become bugs?](https://www.eecg.utoronto.ca/~yuan/papers/incorrect_fix_abstract.html), FSE 2011
- Park, Kim, Bae, [An empirical study of supplementary patches in open source projects](https://www.doi.org/10.1007/s10664-016-9432-x), EMSE
- Kawrykow & Robillard, [Non-essential changes in version histories](https://2011.icse-conferences.org/content/non-essential-changes-version-histories.html), ICSE 2011
- Kim et al., [Predicting faults from cached history](https://www.st.cs.uni-saarland.de/edu/softmine2007/Papers/kim-icse-2007.pdf), ICSE 2007; Rahman et al., [BugCache for inspections: hit or miss?](https://unpaywall.org/10.1145%2F2025113.2025157), FSE 2011
- Rahman & Devanbu, [How, and why, process metrics are better](https://2013.icse-conferences.org/content/how-and-why-process-metrics-are-better.html), ICSE 2013
- Ye, Bunescu, Liu, [Learning to rank relevant files for bug reports using domain knowledge](https://bibtex.github.io/FSE-2014-YeBL.html), FSE 2014
- Xia et al., [Agentless](https://arxiv.org/html/2407.01489v2), 2024
- Hesamolhokama et al., [From illusion to insight: change-aware file-level software defect prediction](https://arxiv.org/abs/2512.23875v1), arXiv 2025
- Vokáč, [Defect frequency and design patterns](https://www.simula.no/research/defect-frequency-and-design-patterns-empirical-study-industrial-code), TSE 2004; Gatrell & Counsell, [Faults and their relationship to implemented patterns](https://igi-global.com/article/faults-their-relationship-implemented-patterns/65562), 2011; Mohammed & Elish, [Quantitative analysis of fault density in design patterns](https://psau.sa.elsevierpure.com/en/publications/quantitative-analysis-of-fault-density-in-design-patterns-an-empi), IST 2015
- Huang, Xia, Lo: effort-aware just-in-time defect prediction, ICSME 2017 and EMSE 2019 (to be checked before citing)
