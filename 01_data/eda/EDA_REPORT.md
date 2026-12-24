# EDA report: SmartSHARK 2.2, manifoldcf + cayenne

First full pass, 2026-11-26, on the pilot projects for the draft method. At the time, the pilot's final test was
still closed. No label, fix count or other outcome was computed for the newest 3 dates; for those dates the EDA
used only file counts, LOC, and history from before each date. Every number below can be reproduced with the
scripts in this folder (see "How to reproduce").

The draft's hand-check step (`06_manual_inputs.py`, the C2 sample in `hand_labels/`) is on the branch
`old-method`, with the rest of the draft method. The study itself runs on 12 other projects
(IMPLEMENTED_METHODOLOGY.md, M1).

## 1. Data and project choice
- **Source.** SmartSHARK 2.2 small (https://doi.org/10.25625/MLODEH), restored into a portable
  MongoDB 4.4.29: 39.4 M documents restored, 0 failures. The git repositories come from the
  copies stored in the same release (`repository_data` GridFS), so commit hashes match exactly.
- **The small release has no `people` or `identity` collection.** Commits carry only `author_id`.
- **Fields used:**
  - `commit.labels.validated_bugfix`: the hand-checked bug fix flag
  - `commit.fixed_issue_ids`: the validated links
  - `issue.issue_type_verified`
  - `file_action` with modes A/M/D/R/C and `old_file_id`
  - `issue_comment.created_at`
  - `event` rows with status `desc` and `title`, which store old and new values, so a report
    can be rebuilt as it was on any date
- **Project choice.** Projects are ranked by validated fix commits that touch production Java
  (`outputs/eda/01_project_ranking.csv`):

  | rank | project | validated fixes touching prod. Java | usable dates (oldest/middle/test) |
  |---|---|---|---|
  | 1 | kylin | 971 | 4 (0/0/3), **excluded: no training dates** |
  | 2 | **manifoldcf** | 593 | 13 (6/4/3) |
  | 3 | **cayenne** | 590 | 17 (8/6/3) |
  | 4 | tika (backup 3) | 507 | 18 (9/6/3) |
  | 5 | nutch (backup 4) | 485 | 22 (11/8/3) |

## 2. Table 2 (ready to paste)

| Project | Oldest (train models) | Middle (train selectors) | Newest (final test) |
|---|---|---|---|
| manifoldcf | 2012-07-01 – 2015-01-01 (6 dates) | 2015-07-01 – 2017-01-01 (4 dates) | 2017-07-01 – 2018-07-01 (3 dates) |
| cayenne | 2009-07-01 – 2013-01-01 (8 dates) | 2013-07-01 – 2016-01-01 (6 dates) | 2016-07-01 – 2017-07-01 (3 dates) |

Every label window ends exactly on the next date; the script checks this.
- manifoldcf history: commits from 2010-01-11 to 2019-01-08.
- cayenne history: commits from 2007-01-21 to 2018-06-08. Its issue tracker starts in 2003
  because it was imported from an older tracker.

## 3. Decision log (made during the EDA, before any model)

| # | Decision | Why |
|---|---|---|
| D1 | History and labels come from **main-branch commits only** (`trunk` / `master`). Merge commits are not counted. | 187 of 671 (manifoldcf) and 196 of 850 (cayenne) validated fixes are off main. Of these, 182 and 193 fix an issue that is also fixed on main: they are backports. Counting them would count each bug twice. |
| D2 | **Renames:** SmartSHARK's rename records, plus renames detected by git (`-M`, no rename limit). A rename is kept only if it is unambiguous: the old file goes to one new file, or both have the same file name. | SmartSHARK records big module moves as add + delete; for example, cayenne-core → cayenne-server in 2013 lost all history. It also has junk renames: one old file was "renamed" into 281 unrelated files. |
| D3 | **Identity is time-aware.** A file inherits only its own earlier names, and never the history of a file that is still alive on the date. An ancestor claimed by two live files goes to neither. In the label window, a file follows its own renames forward. | A global union of renames merged up to 103 unrelated files into one, and inflated cayenne labels about 5× (240 vs 41 positives on 2010-01-01). |
| D4 | **Copies (mode C) start a new file.** | This follows the paper. It explains most of the remaining disagreement with `git log --follow`, which follows copies: 43/60 (cayenne) and 37/60 (manifoldcf) sampled files agree, and in the cases read by hand the disagreement was a copy. |
| D5 | **Authors** = distinct SmartSHARK `author_id`. | The small release has no identity records or e-mails, so Sec. 3.1's merge-by-email fallback cannot be applied. **The paper text needs to change.** |
| D6 | **Production filter.** Excluded: test directories (including `itests/`), test-named classes, examples/tutorials, generated directories, Cayenne `_Name.java` cgen superclasses, and benchmark/profiler code. | Each rule was checked by hand on samples (`03_snapshot_eda.txt`, 3a). |
| D7 | **Time** = committer date. | — |
| D8 | **"Lines of code"** = lizard NLOC. Physical lines are also stored. | The tester budget and Eq. 1 use the same measure. |
| D9 | **The C2 sample is frozen** (seed 42): 60 fix items and 100 commit items from the oldest dates, at most 3 per file, split into revise and held-out halves. | Stored in `hand_labels/c2_sample_ids.csv` (ids only). |

## 4. Findings

### 4.1 Labels (oldest + middle dates only)
- **Positives are rare and fall over time.**
  - manifoldcf: 2.6–8.1% of files on oldest dates, but only 0.9–1.6% on middle dates (9–16 files per date).
  - cayenne: 1.1–4.7% on oldest dates, 0.3–1.8% on middle dates (5–29 files).
- **New files carry few positives,** except cayenne 2015-01-01 (17 of 29).
- **Persistence:** P(fixed again in the next window | fixed now) is 0.20 for manifoldcf
  (base rate 0.034) and 0.07 for cayenne (base rate 0.016).
- **Tangling:**
  - The median validated fix touches 1 production file. The 99th percentile is 13 files
    (manifoldcf) and 21 (cayenne).
  - The largest fix commits are branch pull-ups or mixed "bug fixing + redesign" commits:
    65 files (manifoldcf) and 118 files (cayenne).
  - 74 of 484 (manifoldcf) and 251 of 654 (cayenne) main-branch fixes touch no production
    Java file at all; they change tests, docs or non-Java files.

### 4.2 The six facts
- **Size and history facts are heavily skewed.** Skew is 4–18 raw and drops to 0–3 after
  `log1p`, which supports the log transform before the ridge.
- **Many files have no history.** 74–80% (manifoldcf) and 56–79% (cayenne) of file-dates have
  0 recent changes or 0 past fixes.
- **Two pairs of facts are nearly duplicates:**
  - `changes_12m` vs `authors_12m`: Spearman 0.97
  - `loc` vs `methods` / `max_ccn`: 0.87 and 0.83
- **Every fact has some signal on its own** (AUC 0.67–0.80 on training dates).
- **No lizard failures, and no zero-LOC files.**
- **Drift:** manifoldcf activity collapses after 2015. Mean changes per file per 12 months:
  1.62 (oldest) → 0.49 (middle) → 0.20 (test dates).

### 4.3 Table 3 and the LLM budget
- **Share of file-dates in each case:**

  | case | manifoldcf | cayenne |
  |---|---|---|
  | both histories | 8.9% | 12.9% |
  | commits only | 17.4% | 30.7% |
  | fixes only | 11.2% | 8.5% |
  | nothing to read | 62.4% | 47.9% |

  Per-date counts are in `outputs/eda/06_table3_cases.csv`.
- **New files on the test dates:** 14–21 per date (manifoldcf) and 112–225 per date (cayenne).
- **The budget cap binds in manifoldcf.** By the end, few files have recent commits: 92 and 57
  on the last two test dates, out of more than 1,000. So **K = 10% is capped on 2 of the 3
  manifoldcf test dates** (and on 1 middle date). On those dates, Methods A and B read *every*
  file with recent commits, which makes them **identical**. The draft's B-against-A comparison is then decided only by
  cayenne and one manifoldcf date. Meanwhile "fixes only" (quiet) files grow to 180–210 per
  date, which only Method C can reach.
- **Histories are short.** Eligible files have a median of 1 past fix and 2 recent commits.
  Only 2–8% have ≥ 5 fixes, and 1–5% have ≥ 10 commits.

### 4.4 Text the LLM would read, and the offline cost
- **Commit messages:**
  - Median 15 tokens.
  - 17.7% have ≤ 3 words, so expect many "unclear" answers.
  - 4.3% use fix-like words but have no issue link (a keyword proxy for Fact 1).
- **Past-fix items:**
  - Median 348 tokens, 99th percentile 7,983 tokens.
  - **Maximum 113,193 tokens, beyond Qwen3-8B's 32k context.** A truncation rule is needed.
- **Rebuilding text as of the date matters little:** 0.4% of comments are dropped, 0.2% of
  items had their title or description edited later, and every earlier version could be
  recovered.
- **Masking is needed.** 81% of commit messages end with a `git-svn-id` line that contains
  the repository URL, and 59% mention an issue key (`CAY-…`, `CONNECTORS-…`). Both name the
  project.
- **Offline run, both histories, every eligible file and date:**
  - 53k calls as listed, but **11.1k unique inputs**.
  - 12.4 M input tokens.
  - **About 1–3.5 GPU-hours** on one consumer GPU, at an assumed 1–3k tokens/s.
  - The GPU-machine decision is therefore not a bottleneck.

### 4.5 Effort-aware structure (oldest + middle dates, placeholder score; descriptive only)
- **Random ranking** gives about 0.20 recall@20%, as expected.
- **Smallest-first:** 0.24 (manifoldcf) and 0.24 (cayenne).
- **Placeholder score** (`log1p(past_fixes)`), recall@20% under each ranking:

  | ranking | manifoldcf | cayenne |
  |---|---|---|
  | Eq. 1 | 0.22 | 0.34 |
  | ÷ LOC | 0.33 | 0.33 |
  | plain | 0.17 | 0.34 |

- **Under Eq. 1 in manifoldcf, the tester's 20% of lines covers only 18–27 files,** because a
  few very large files (up to 7.5k NLOC) fill the budget. A bounded discount (at most ÷2) hardly
  moves them. This is a placeholder score, so **Eq. 1 is not changed**. The planned comparison
  with plain and ÷LOC rankings will test it properly.

### 4.6 Power (paper Sec. 4, conclusion validity)
- **Expected positives on the test dates** (middle-date rate × test file counts): about 14 per
  date (manifoldcf) and 17 per date (cayenne), so **about 94 pooled over 6 dates**.
- **The 2-point threshold** is therefore about **1.9 files**.
- For two *independent* rankings, the 95% bootstrap interval of a recall difference would be
  about 26 points wide. The real methods share most of their ranking, so the paired interval
  will be much narrower, but "promising" or "unclear" remains the likely outcome. This supports
  what Sec. 4 already says.
- **The threshold is not changed.**

## 5. Open points for the team
1. **Truncation rule** for long bug-fix items (max 113k tokens vs a 32k context). Proposal:
   keep the commit message, title and description, then add comments oldest-first until a
   fixed token cap such as 6k. Decide this before the prompts are frozen.
2. **Masking:** strip `git-svn-id` lines and replace issue keys (`CAY-123` → `ISSUE-1`) in
   commit and bug-report text.
3. **Paper text updates:**
   - authors (D5)
   - main-branch rule (D1)
   - rename backup with git (D2–D3)
   - fill in Table 2 (above)
   - note that A = B on capped manifoldcf dates (4.3)
   - Figure 1 vs Eq. 1 (already a ToDo)
4. **`hand_labels/README.md`** says "20 files". The paper's C2 uses 160 *items* (60 fixes and
   100 commits), and the sample is now frozen in `hand_labels/c2_sample_ids.csv`.
5. **Hand trace** (`outputs/eda/06_hand_trace_candidates.csv`): pick one old and one new file
   from the 4 candidates, compute the six facts, the case and the label by hand, and compare
   with `snapshots_<project>.parquet`.
6. **Motivating example:** best leads are in `outputs/eda/06_motivating_candidates.csv`, for
   example manifoldcf `ManifoldCFJettyShutdown.java` on 2015-01-01 ("Partial fix for
   CONNECTORS-1053. Shutdown still generates exceptions though."). The cayenne hits are
   keyword false positives.

## How to reproduce (Windows, Git Bash, from the repo root)
```
bash 01_data/mongo.sh start                       # portable MongoDB 4.4 (see 01_data/README.md)
.venv/Scripts/python.exe 01_data/eda/00_schema.py
.venv/Scripts/python.exe 01_data/eda/01_project_ranking.py
.venv/Scripts/python.exe 01_data/eda/02_timeline.py
# git repos from GridFS -> data/repos/<project>/<project> (see 01_data/README.md)
.venv/Scripts/python.exe 01_data/build_snapshots.py      # -> data/processed/snapshots_<p>.parquet
.venv/Scripts/python.exe 01_data/export_tables.py --csv  # -> data/export/*.parquet|csv
.venv/Scripts/python.exe 01_data/eda/03_snapshot_eda.py
.venv/Scripts/python.exe 01_data/eda/04_lineage_check.py
.venv/Scripts/python.exe 01_data/eda/05_text_eda.py      # needs data/tokenizer/tokenizer.json
.venv/Scripts/python.exe 01_data/eda/07_check_snapshots.py  # parquet vs this report; exit 1 on mismatch
```
Outputs (tables, plots, logs) go to `outputs/eda/` (git-ignored).
