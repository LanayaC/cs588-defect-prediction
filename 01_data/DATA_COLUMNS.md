# Columns of the snapshot files

One file per project: `snapshots_<project>.parquet` (and `.csv` in the release folder). One row = one
production Java file on one prediction date. 28 columns, in file order. "Before d" means strictly before
the prediction date d (00:00 UTC); all times are commit (committer) times in UTC.

| Column | Type | Meaning |
|---|---|---|
| `project` | text | SmartSHARK project name, e.g. `commons-math`. |
| `date` | date | Prediction date d (1 January or 1 July). |
| `group_name` | text | Which part of the timeline d is in: `oldest` (first 60% of the dates with labels), `middle` (the remaining dates with labels) or `newest` (last 3 dates, the final test, with no labels). |
| `path` | text | Path of the file in the repository on date d. |
| `blob` | text | Git blob hash of the file's content on date d. |
| `file_id` | text | SmartSHARK `file` id of this path. |
| `unmapped` | bool | Always False: files without a SmartSHARK id are dropped (kept for the build's own bookkeeping). |
| `loc` | int | Lines of code (non-blank, non-comment) measured by lizard. |
| `methods` | int | Number of methods and constructors lizard finds. |
| `max_ccn` | int | Highest cyclomatic complexity of any method in the file (0 if it has none). |
| `physical_lines` | int | All lines of the file, including blank and comment lines. |
| `lizard_failed` | bool | True if lizard could not parse the file (never happens in this data). |
| `n_ids` | int | Number of file ids whose history is counted for this file: the file itself plus its earlier names (renames before d). |
| `group` | text | Stable id for following the same file across dates: the file id of its oldest earlier name. Not related to `group_name`. |
| `llm_fix_commits` | list of text | SmartSHARK commit ids of the last 5 validated bug-fix commits before d that changed the file (or an earlier name), oldest first. |
| `llm_recent_commits` | list of text | SmartSHARK commit ids of the last 10 commits in the 12 months before d that changed the file (or an earlier name), oldest first. |
| `changes_12m` | int | Number of commits that changed the file (or an earlier name) in the 12 months before d. |
| `authors_12m` | int | Number of different authors of those commits. |
| `past_fixes` | int | Number of validated bug-fix commits that changed the file (or an earlier name) at any time before d. |
| `first_commit` | datetime | Time of the first commit that changed the file or an earlier name. |
| `is_new` | bool | True if `first_commit` is in the 12 months before d. |
| `case` | text | `both` (past fixes and recent changes), `commits_only` (recent changes, no past fix), `fixes_only` (past fixes, no recent change) or `nothing`. |
| `label` | int (0/1, empty on newest) | 1 if a validated bug-fix commit changed the file (or the name it was renamed to) in the 6 months from d. Empty on the 3 newest dates. |
| `label_clean` | int (0/1, empty on newest) | 1 if such a fix commit has at least one hand-labelled bug-fix line in this file that is not a `package` or `import` statement. Always 0 for manifoldcf and cayenne (no hand labels). Empty on the 3 newest dates. |
| `label_clean_checked` | bool (empty on newest) | False if `label` = 1 and `label_clean` = 0 and at least one of the fixes has no hand line labels for this file, so its 0 is not checked by hand. True otherwise. Empty on the 3 newest dates. |
| `label_fix_commits` | list of text | SmartSHARK commit ids of the validated bug-fix commits in the 6 months from d that make `label` = 1: every such commit that changed the file (or the name it was renamed to), sorted, each once. Empty list when `label` = 0 and on the 3 newest dates. **Outcome, not a feature: see below.** |
| `label_clean_fix_commits` | list of text | The same, only the fix commits that make `label_clean` = 1: the file's change in that commit has at least one hand-labelled bug-fix line that is not a `package` or `import` statement. Empty list when `label_clean` = 0 and on the 3 newest dates; always empty for manifoldcf and cayenne. **Outcome, not a feature: see below.** |
| `snapshot_commit` | text | Git hash of the mainline commit whose files make up date d. |

**`label_fix_commits` and `label_clean_fix_commits` come from the 6 months AFTER the date.** They are part
of the outcome, like `label` and `label_clean`: a list is non-empty exactly when its label is 1. Never use
them, or anything computed from them (such as their length), as a model feature, a baseline, a selector input
or a ranking key; that would hand the model the answer. They are only for grouping rows when computing
confidence intervals: rows made buggy by the same fix commit are resampled together, because one commit that
fixes 13 files is one piece of evidence, not 13.

Commits counted everywhere are non-merge commits reachable from the main branch. A "validated bug-fix commit"
is one with `labels.validated_bugfix = True` in SmartSHARK. The full rules are in `DATA_RULES.md`.
