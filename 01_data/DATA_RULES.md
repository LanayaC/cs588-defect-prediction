# Pre-processing rules

How `01_data/build_snapshots.py` turns SmartSHARK 2.2 into one row per (project, prediction date, production
Java file). Every rule, in the order the build applies it, with the reason. Rules 1-3 were added on
2026-12-17 (branch `hand-labelled-data`); everything else is the original pipeline from the `data-analysis`
branch, with two bug fixes noted below. The numbers per project are at the end.

Source: the SmartSHARK 2.2 MongoDB dump (`smartshark_2_2`) and the git repositories of the projects, read
only. The column meanings are in `DATA_COLUMNS.md`; the summary per project is in `DATA_SUMMARY.md`.

## A. Projects

1. **19 projects with hand-labelled lines.** SmartSHARK has hand-validated bug-fix lines
   (`hunk.lines_verified`, at least 3 of 4 raters agree) for some projects. We kept the projects where at
   least 95% of the validated bug-fix commits have these line labels and that have at least 5 oldest dates.
   *Why:* `label_clean` needs the line labels, and the method needs enough training dates.
2. **manifoldcf and cayenne** are the two projects of the original pipeline. They have no hand line labels,
   so only `label` is meaningful for them. They are kept to compare with the original data.

## B. Commits

3. **Main branch only.** Every count uses commits reachable from the project's main branch (the branch
   `origin/HEAD` points to: `trunk` for wss4j, santuario-java, giraph and manifoldcf, `master` for the rest).
   *Why:* off-main validated fixes are almost all backports of fixes also made on the main branch.
4. **Merge commits are dropped.** They are not counted as changes, authors or fixes. *Why:* a merge repeats
   changes already counted in the merged commits.
5. **Bug-fix commit** = `labels.validated_bugfix = True` (the issue link was checked by hand in SmartSHARK).
6. **Time** = committer date, in UTC.

## C. Prediction dates

7. **Dates** are 1 January and 1 July, from 2 years after the first commit to 6 months before the last
   commit. *Why:* a file needs a history before the date and a full 6-month label window after it.
8. **Groups.** The newest 3 dates are the final test (`newest`, no labels). Of the others, the first 60%
   (rounded down) are `oldest`, the rest `middle`.

## D. Which files are on a date

9. **RULE 1 – snapshot from the mainline.** The files on date d are those of the newest commit on the
   *mainline* (the first-parent history of the main branch) whose commit time is at or before d 00:00 UTC.
   One general fallback: at a merge whose first parent has no production Java file and whose second parent
   has some, the mainline follows the second parent, because the code came in through that merge.
   *Why:* the old rule took the newest commit reachable from the main branch, which can be a commit on a side
   branch that was merged later; the date then shows files that were not on the main line yet. Example:
   cayenne on 2015-01-01 came from an unmerged feature branch, with 37 files not on master, 16 of them
   labelled buggy. The cut-off is midnight UTC, the same clock as the label window. The old cut-off was
   midnight in the build computer's time zone. The fallback is used once in all 21 projects: santuario-java's
   "Adding java trunk" merge (December 2010), without which its 14 dates before 2011 would have no files.
10. **Production Java only.** A `.java` file is dropped if any folder or file name in its path matches
    one of these rules (case-insensitive unless noted). The rows dropped per rule are at the end.

    | Rule | Drops | Pattern |
    |---|---|---|
    | `test_dir` | test folders | `test`, `tests`, `testing`, `it`, `itest(s)`, `test-suite`, `testcase(s)` |
    | `test_name` | test classes (case-sensitive) | `Test*.java`, `*Test.java`, `*Tests.java`, `*TestCase.java`, `*IT.java` |
    | `example_dir` | examples | `example(s)`, `sample(s)`, `demo(s)`, `tutorial(s)` |
    | `generated_dir` | build output | `generated`, `gen-src`, `target`, `build` |
    | `generated_name` | Cayenne generated superclasses (case-sensitive) | `_Name.java` |
    | `benchmark_dir` | benchmarks | `benchmark(s)`, `jmh`, `perf`, `*profiler` |
    | `site_doc_dir` | web site and docs | `site`, `xdocs`, `doc(s)` |
    | **RULE 3** `sandbox_dir` | unreleased side projects | any folder with `sandbox` in its name |
    | **RULE 3** `experimental_dir` | trial code, not released | any folder with `experimental` in its name |
    | **RULE 3** `proposal_dir` | design drafts | `proposal(s)` |
    | **RULE 3** `userguide_dir` | documentation written in Java | `userguide`, `user-guide` |
    | **RULE 3** `template_dir` | inputs to a code generator | `template(s)` |
    | **RULE 3** `test_data_dir` | test input files | `testdata`, `test-data`, `test_data` |
    | **RULE 3** `generated_dir_2` | more generated-source folders | `generated-*`, `generated_*`, `src-gen`, `src_gen`, `gen-java`, `gen_java` |
    | **RULE 3** `vendor_dir` | other people's code and stubs | `vendor`, `vendored`, `third-party`, `thirdparty`, `third_party`, any folder ending in `stub` or `stubs` |

    The exact regular expressions are in `01_data/eda/common.py` (`EXCLUDE_RULES`).
11. **RULE 3 – generated code, by content.** A `.java` file is also dropped if its first 60 lines contain a
    code-generator signature: `Generated By:JavaCC` / `Generated By:JJTree` (parsers),
    `generated by the JavaTM Architecture for XML Binding` (JAXB), `auto-generated from WSDL` (Axis),
    `generated automatically by the Snowball` (stemmers), `AUTO-GENERATED class` / `AUTO-GENERATED file`
    (giraph's templates), `@Generated(` and `DO NOT EDIT`.
    *Why for rule 3:* this code is not written or fixed by the project's developers, so predicting defects
    in it is meaningless, and it can be very large (commons-jcs had 1,883 sandbox and experimental rows,
    manifoldcf 1,387 rows of stub classes for closed SDKs). Generated files sit in normal source folders
    next to hand-written code (cayenne's `ExpressionParser.java` next to its hand-written `ASTxxx.java`), so
    only their content can find them. Every new pattern was checked against all kept paths of the 21
    projects; none of them hits real product code.
12. **No one-off exceptions.** No rule names a single file or a single project.

## E. File identity over time

13. **Path to file id.** Each path is mapped to its SmartSHARK `file` id. Where a path has more than one id,
    the last one is used. Files with no id are dropped (none in this data).
14. **Renames.** A file is followed across renames: SmartSHARK's renames (`file_action` mode R) plus the
    renames `git log -M` finds on the main branch (SmartSHARK records big module moves as add + delete). A
    rename is kept only if the old file goes to exactly one new file, or old and new have the same file
    name. *Why:* SmartSHARK's similarity-based renames sometimes send one old file to hundreds of unrelated
    new files. A copy (mode C) starts a new file. A path deleted and added again keeps its id and history.
15. **History is time-aware.** A file on date d inherits only the history of its own earlier names (renames
    before d), never of a file that is itself present on d. An earlier name claimed by two live files is
    given to neither. *Why:* a global merge of all rename chains would join unrelated files.
16. **Stable id** (`group`): the id of the file's oldest earlier name. When two earlier names were first
    seen on the same date, the smallest id wins (bug fix: the original code picked one at random).

## F. Features

17. **Size and complexity** come from lizard on the file content on date d (`loc`, `methods`, `max_ccn`,
    `physical_lines`).
18. **History counts** use the file and its earlier names: commits and authors in the 12 months before d,
    bug-fix commits at any time before d, the first commit, and the last 5 fixes and last 10 commits (the
    commit lists the LLM reads). A file is `is_new` if its first commit is in the 12 months before d.
    (Bug fix: a date with no commit or no fix yet crashed the original code.)

## G. Labels (oldest and middle dates only)

19. **`label`** = 1 if a validated bug-fix commit changes the file, or the file it is renamed into, in the
    6 months from d (`[d, d + 6 months)`).
20. **`label_clean`** = the same, but the fix only counts if the file's change has at least one
    hand-labelled bug-fix line.
21. **RULE 2 – package and import lines do not count.** For `label_clean`, a hand-labelled bug-fix line
    that is only a `package` or `import` statement is ignored. If all of a hunk's bug-fix lines are such
    lines, the hunk counts as checked by hand and not bug-fixing.
    *Why:* when a fix commit also moves a package, the raters marked the changed package and import lines
    as bug-fixing, so every moved file looked fixed. Example: santuario-java commit 1a1ff9e0
    "[SANTUARIO-187] - Rename org.jcp package" is marked as a bug fix (its linked issue is unrelated). In 44 of its
    45 production files the only bug-fix lines are `package org.jcp...` → `package org.apache.jcp...`, and
    42 of the 50 clean-buggy files on 2011-07-01 had no other fix (see
    `01_data/checks/output/santuario_187_lines.md`).
22. **`label_clean_checked`** = False when `label` = 1, `label_clean` = 0 and at least one of those fixes
    has no hand line labels for the file, so the 0 was not checked by hand. True otherwise.
23. **The newest 3 dates have no labels** (the final test is closed); their three label columns are empty.

## H. Checks run on this data

- The build with rules 1-3 equals, row for row, a separate test build that added the three rules
  to the unchanged old code (`01_data/checks/output/check_rules_rebuild.txt`).
- A second full rebuild with a different hash seed gives identical files (same file).
- An independent recount (its own MongoDB queries, git calls and copy of every rule, no build code) finds the
  same snapshot commit, the same files and the same three labels on every date of every project
  (`01_data/checks/output/recount_labels.txt`).
- 3 random clean-buggy files per project, with their fix commit, bug ID and hand-labelled lines, for checking
  by eye (`01_data/checks/output/clean_label_samples.md`).

## Effect per project

Generated by `01_data/checks/summary_tables.py` (also in `01_data/checks/output/rule_effects.md`).

Before = the build without the rules (data/processed_before_rules). Each rule alone = one-off test build with only that rule on (not in git). After = the final build with all three rules. Buggy and clean count rows (file x date) on the labelled dates.

| Project | Rows before → after | Buggy (`label`) before → rule 1 → rule 3 → after | Clean (`label_clean`) before → rule 1 → rule 2 → rule 3 → after |
|---|---|---|---|
| ant-ivy | 8,865 → **8,865** | 346 → 346 → 346 → **346** | 320 → 320 → 319 → 320 → **319** |
| commons-math | 14,204 → **13,794** | 350 → 350 → 350 → **350** | 271 → 271 → 270 → 271 → **270** |
| wss4j | 7,196 → **6,725** | 253 → 253 → 253 → **253** | 232 → 232 → 232 → 232 → **232** |
| commons-configuration | 3,932 → **3,848** | 135 → 135 → 135 → **135** | 126 → 126 → 125 → 126 → **125** |
| commons-vfs | 6,513 → **6,153** | 135 → 135 → 131 → **131** | 127 → 127 → 127 → 124 → **124** |
| opennlp | 8,168 → **8,039** | 134 → 134 → 134 → **134** | 123 → 123 → 123 → 123 → **123** |
| commons-compress | 2,477 → **2,477** | 124 → 124 → 124 → **124** | 113 → 113 → 113 → 113 → **113** |
| parquet-mr | 2,922 → **2,922** | 124 → 124 → 124 → **124** | 109 → 109 → 109 → 109 → **109** |
| giraph | 10,133 → **9,575** | 108 → 108 → 108 → **108** | 106 → 106 → 106 → 106 → **106** |
| commons-jcs | 9,503 → **7,620** | 156 → 156 → 156 → **156** | 103 → 103 → 101 → 103 → **101** |
| commons-net | 4,258 → **4,178** | 109 → 85 → 109 → **85** | 99 → 80 → 99 → 99 → **80** |
| santuario-java | 9,170 → **9,021** | 129 → 129 → 129 → **129** | 124 → 124 → 78 → 124 → **78** |
| commons-bcel | 10,858 → **10,858** | 61 → 61 → 61 → **61** | 58 → 58 → 58 → 58 → **58** |
| commons-collections | 8,784 → **8,784** | 67 → 67 → 67 → **67** | 54 → 54 → 54 → 54 → **54** |
| commons-io | 2,432 → **2,432** | 49 → 49 → 49 → **49** | 46 → 46 → 46 → 46 → **46** |
| gora | 2,331 → **2,323** | 50 → 50 → 50 → **50** | 44 → 44 → 44 → 44 → **44** |
| commons-scxml | 1,922 → **1,882** | 40 → 41 → 40 → **41** | 38 → 39 → 38 → 38 → **39** |
| commons-validator | 1,455 → **1,455** | 25 → 25 → 25 → **25** | 25 → 25 → 25 → 25 → **25** |
| commons-digester | 3,327 → **3,327** | 24 → 24 → 24 → **24** | 23 → 23 → 23 → 23 → **23** |
| manifoldcf | 11,959 → **10,550** | 297 → 297 → 270 → **270** | – |
| cayenne | 28,154 → **27,837** | 365 → 349 → 357 → **341** | – |

### Rule 1: dates whose snapshot commit changed

| Project | Date | Group | Files before → after | Buggy before → after | Clean before → after |
|---|---|---|---|---|---|
| ant-ivy | 2009-07-01 | oldest | 357 → 357 | 22 → 22 | 20 → 20 |
| ant-ivy | 2017-07-01 | newest | 481 → 481 | – | – |
| commons-math | 2008-07-01 | oldest | 329 → 300 | 6 → 6 | 6 → 6 |
| commons-math | 2014-07-01 | middle | 909 → 895 | 15 → 15 | 9 → 9 |
| commons-math | 2016-01-01 | middle | 825 → 808 | 3 → 3 | 3 → 3 |
| commons-compress | 2017-07-01 | newest | 196 → 196 | – | – |
| commons-net | 2007-01-01 | oldest | 125 → 125 | 0 → 0 | 0 → 0 |
| commons-net | 2008-01-01 | oldest | 125 → 125 | 11 → 9 | 10 → 8 |
| commons-net | 2008-07-01 | oldest | 127 → 125 | 2 → 3 | 2 → 3 |
| commons-net | 2009-01-01 | oldest | 126 → 125 | 11 → 2 | 10 → 2 |
| commons-net | 2009-07-01 | oldest | 128 → 125 | 1 → 1 | 1 → 1 |
| commons-net | 2010-01-01 | oldest | 128 → 125 | 4 → 0 | 4 → 0 |
| commons-net | 2010-07-01 | oldest | 130 → 125 | 10 → 0 | 6 → 0 |
| commons-bcel | 2014-01-01 | middle | 368 → 368 | 1 → 1 | 1 → 1 |
| commons-collections | 2013-07-01 | middle | 285 → 285 | 1 → 1 | 1 → 1 |
| gora | 2014-01-01 | oldest | 143 → 136 | 7 → 7 | 5 → 5 |
| gora | 2015-07-01 | middle | 170 → 169 | 1 → 1 | 1 → 1 |
| gora | 2016-01-01 | middle | 171 → 171 | 9 → 9 | 8 → 8 |
| gora | 2017-01-01 | middle | 257 → 257 | 3 → 3 | 3 → 3 |
| commons-scxml | 2008-07-01 | oldest | 84 → 78 | 18 → 19 | 17 → 18 |
| commons-scxml | 2009-01-01 | oldest | 86 → 78 | 0 → 0 | 0 → 0 |
| commons-scxml | 2010-07-01 | oldest | 91 → 78 | 0 → 0 | 0 → 0 |
| commons-scxml | 2011-07-01 | oldest | 91 → 78 | 0 → 0 | 0 → 0 |
| manifoldcf | 2013-01-01 | oldest | 650 → 548 | 43 → 43 | – |
| manifoldcf | 2014-07-01 | oldest | 923 → 814 | 39 → 39 | – |
| manifoldcf | 2015-07-01 | middle | 974 → 858 | 15 → 15 | – |
| cayenne | 2015-01-01 | middle | 1711 → 1666 | 29 → 13 | – |
| cayenne | 2016-01-01 | middle | 1783 → 1766 | 7 → 7 | – |

28 dates in total; all other dates keep their commit. File counts after also include rule 3.

### Rule 2: hunks whose hand-labelled bug-fix lines are only package/import lines

| Project | Hunks | Clean before → rule 2 alone |
|---|---:|---|
| ant-ivy | 239 | 320 → 319 |
| commons-math | 108 | 271 → 270 |
| wss4j | 115 | 232 → 232 |
| commons-vfs | 32 | 127 → 127 |
| commons-configuration | 45 | 126 → 125 |
| opennlp | 123 | 123 → 123 |
| santuario-java | 89 | 124 → 78 |
| commons-compress | 40 | 113 → 113 |
| commons-net | 36 | 99 → 99 |
| commons-jcs | 52 | 103 → 101 |
| giraph | 155 | 106 → 106 |
| parquet-mr | 81 | 109 → 109 |
| commons-collections | 16 | 54 → 54 |
| commons-bcel | 23 | 58 → 58 |
| commons-io | 14 | 46 → 46 |
| gora | 46 | 44 → 44 |
| commons-scxml | 21 | 38 → 38 |
| commons-validator | 5 | 25 → 25 |
| commons-digester | 4 | 23 → 23 |

### Rule 3: files dropped per new filter (summed over all dates, final build)

| Project | `sandbox_dir` | `experimental_dir` | `proposal_dir` | `userguide_dir` | `template_dir` | `test_data_dir` | `generated_dir_2` | `vendor_dir` | `generated_code_marker` | Total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ant-ivy | · | · | · | · | · | · | · | · | · | 0 |
| commons-math | · | 282 | · | 127 | · | · | · | · | · | 409 |
| wss4j | 206 | · | · | · | · | · | · | · | 265 | 471 |
| commons-configuration | · | · | · | · | · | · | · | · | 84 | 84 |
| commons-vfs | 352 | · | · | · | · | 8 | · | · | · | 360 |
| opennlp | · | · | · | · | · | · | · | · | 129 | 129 |
| commons-compress | · | · | · | · | · | · | · | · | · | 0 |
| parquet-mr | · | · | · | · | · | · | · | · | · | 0 |
| giraph | · | · | · | · | 46 | · | · | · | 512 | 558 |
| commons-jcs | 1,228 | 655 | · | · | · | · | · | · | · | 1,883 |
| commons-net | · | · | 143 | · | · | · | · | · | · | 143 |
| santuario-java | · | · | · | · | · | · | · | · | 149 | 149 |
| commons-bcel | · | · | · | · | · | · | · | · | · | 0 |
| commons-collections | · | · | · | · | · | · | · | · | · | 0 |
| commons-io | · | · | · | · | · | · | · | · | · | 0 |
| gora | · | · | · | · | · | · | · | · | · | 0 |
| commons-scxml | · | · | · | · | · | · | · | · | · | 0 |
| commons-validator | · | · | · | · | · | · | · | · | · | 0 |
| commons-digester | · | · | · | · | · | · | · | · | · | 0 |
| manifoldcf | · | · | · | · | · | · | · | 1,387 | 13 | 1,400 |
| cayenne | · | · | · | · | · | · | · | · | 289 | 289 |

### Earlier filter rules: files dropped per rule (summed over all dates, final build)

A file is counted under the first rule that matches it. Java files in tree = all .java blobs on all dates; kept = production files in the data.

| Project | Java files in tree | `test_dir` | `test_name` | `example_dir` | `generated_dir` | `generated_name` | `benchmark_dir` | `site_doc_dir` | Kept |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ant-ivy | 11,983 | 2,695 | 0 | 423 | 0 | 0 | 0 | 0 | 8,865 |
| commons-math | 23,199 | 8,422 | 566 | 0 | 0 | 0 | 0 | 8 | 13,794 |
| wss4j | 10,315 | 3,041 | 20 | 58 | 0 | 0 | 0 | 0 | 6,725 |
| commons-configuration | 7,318 | 3,362 | 24 | 0 | 0 | 0 | 0 | 0 | 3,848 |
| commons-vfs | 8,847 | 2,209 | 0 | 125 | 0 | 0 | 0 | 0 | 6,153 |
| opennlp | 9,895 | 1,702 | 15 | 10 | 0 | 0 | 0 | 0 | 8,039 |
| commons-compress | 3,926 | 1,435 | 0 | 14 | 0 | 0 | 0 | 0 | 2,477 |
| parquet-mr | 4,232 | 1,101 | 0 | 173 | 0 | 0 | 36 | 0 | 2,922 |
| giraph | 12,724 | 1,461 | 65 | 890 | 45 | 0 | 130 | 0 | 9,575 |
| commons-jcs | 13,311 | 3,759 | 49 | 0 | 0 | 0 | 0 | 0 | 7,620 |
| commons-net | 6,434 | 1,338 | 0 | 775 | 0 | 0 | 0 | 0 | 4,178 |
| santuario-java | 14,172 | 3,790 | 56 | 1,156 | 0 | 0 | 0 | 0 | 9,021 |
| commons-bcel | 13,062 | 1,058 | 30 | 1,116 | 0 | 0 | 0 | 0 | 10,858 |
| commons-collections | 14,552 | 5,768 | 0 | 0 | 0 | 0 | 0 | 0 | 8,784 |
| commons-io | 4,634 | 2,202 | 0 | 0 | 0 | 0 | 0 | 0 | 2,432 |
| gora | 3,518 | 924 | 0 | 251 | 20 | 0 | 0 | 0 | 2,323 |
| commons-scxml | 3,147 | 1,252 | 0 | 0 | 0 | 0 | 0 | 13 | 1,882 |
| commons-validator | 3,406 | 1,895 | 0 | 56 | 0 | 0 | 0 | 0 | 1,455 |
| commons-digester | 6,693 | 2,410 | 0 | 956 | 0 | 0 | 0 | 0 | 3,327 |
| manifoldcf | 14,797 | 2,847 | 0 | 0 | 0 | 0 | 0 | 0 | 10,550 |
| cayenne | 48,493 | 19,731 | 1 | 603 | 0 | 17 | 15 | 0 | 27,837 |

### File identity counts (final build)

Renames kept = rename edges used to follow a file across names; dropped = ambiguous edges (one old file renamed into several unrelated files). Shared ancestors = earlier names claimed by two live files on a date, given to neither (summed over dates). Paths with >1 id = paths that map to more than one SmartSHARK file id (the last id is used). Unmapped = files in git with no SmartSHARK id (dropped).

| Project | Main branch | Renames kept | Renames dropped | Shared ancestors | Paths with >1 id | Unmapped | Lizard failed |
|---|---|---:|---:|---:|---:|---:|---:|
| ant-ivy | master | 1,176 | 61 | 0 | 0 | 0 | 0 |
| commons-math | master | 3,996 | 453 | 63 | 0 | 0 | 0 |
| wss4j | trunk | 2,775 | 117 | 0 | 0 | 0 | 0 |
| commons-configuration | master | 889 | 33 | 0 | 0 | 0 | 0 |
| commons-vfs | master | 1,434 | 238 | 0 | 0 | 0 | 0 |
| opennlp | master | 819 | 16 | 0 | 0 | 0 | 0 |
| commons-compress | master | 81 | 0 | 0 | 0 | 0 | 0 |
| parquet-mr | master | 1,165 | 82 | 6 | 0 | 0 | 0 |
| giraph | trunk | 1,395 | 223 | 30 | 0 | 0 | 0 |
| commons-jcs | master | 1,895 | 210 | 0 | 0 | 0 | 0 |
| commons-net | master | 293 | 1 | 0 | 0 | 0 | 0 |
| santuario-java | trunk | 1,839 | 129 | 0 | 0 | 0 | 0 |
| commons-bcel | master | 1,330 | 326 | 0 | 0 | 0 | 0 |
| commons-collections | master | 1,538 | 94 | 40 | 0 | 0 | 0 |
| commons-io | master | 259 | 2 | 0 | 0 | 0 | 0 |
| gora | master | 363 | 2 | 0 | 0 | 0 | 0 |
| commons-scxml | master | 346 | 23 | 0 | 0 | 0 | 0 |
| commons-validator | master | 183 | 0 | 0 | 0 | 0 | 0 |
| commons-digester | master | 1,062 | 2 | 0 | 0 | 0 | 0 |
| manifoldcf | trunk | 5,292 | 795 | 1,045 | 0 | 0 | 0 |
| cayenne | master | 13,879 | 4,036 | 0 | 0 | 0 | 0 |
