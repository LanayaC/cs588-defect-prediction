# Known limits

Problems in the data that no general rule fixes. Numbers are from the final data; they come from
`01_data/checks/known_limits_numbers.py` (output in `01_data/checks/output/known_limits_numbers.txt`).

## Code that is not the product but stays in

| Project | Path | Rows | Buggy (`label` / `label_clean`) | Why no rule removes it |
|---|---|---:|---|---|
| commons-math | `src/mantissa/` (a copy of the Mantissa library, imported in 2006 by MATH-161; on 7 dates) | 558 | 0 / 0 | The folder has the library's own name. Only a rule "package outside the project's namespaces" would catch it, and that rule would also remove real code elsewhere (santuario-java's `org.jcp.xml.dsig`, parquet-mr's classes in Hive's packages). |
| commons-jcs | `auxiliary-builds/` (separately built cache plug-ins: JavaGroups, JDK 1.4; on all 28 dates) | 573 | 0 / 0 | The name does not say it is not product code. |
| wss4j | `interop/` (interoperability code, on 9 dates) | 123 | 0 / 0 | "interop" is not a test-folder name in general. |
| giraph | `FakeTime.java` (a test helper in main code) | 11 | 0 / 0 | A single file; no one-off exceptions. |

None of these rows is buggy, so they only add easy negatives.

## Fix commits that are not (only) bug fixes

- **santuario-java `XMLDSigRI.java` on 2011-07-01** stays clean-buggy. Its bug-fix lines in the SANTUARIO-187
  package-rename commit are class names in strings (`"org.jcp.xml.dsig.internal.dom.DOMXMLSignatureFactory"` →
  `"org.apache.jcp..."`), not `package`/`import` lines, so rule 2 does not remove them. It is 1 of the 8
  clean-buggy files on that date. The commit is linked to an unrelated issue ("Reusing XMLSignature for signing
  and verifying fails on same thread"); SmartSHARK's hand-checked links still contain such errors.
- **Very large fix commits.** A few validated fixes change 20 or more production files with real hand-labelled
  bug-fix lines, so one commit makes many files buggy on one date:

  | Project | Commit | Date | Issue | Files with real bug-fix lines | Clean-buggy rows it touches |
  |---|---|---|---|---:|---:|
  | commons-bcel | 763333c2 | 2015-07-19 | BCEL-209 | 28 | 28 |
  | opennlp | 1703abc2 | 2014-02-04 | OPENNLP-600 | 34 | 32 |
  | commons-jcs | 3842ab2e | 2014-01-06 | JCS-102 (typesafe group cache rework) | 34 | 32 |
  | parquet-mr | e3b95020 | 2015-07-01 | PARQUET-251 | 27 | 24 |
  | ant-ivy | 32038d1b | 2008-08-29 | IVY-232 | 25 | 23 |
  | wss4j | 454d82a8 | 2013-06-08 | WSS-442 | 40 | 0 (its files were created after the 2013-01-01 date) |
  | giraph | 4309753f | 2012-08-09 | GIRAPH-259 | 39 | 0 (before giraph's first date) |
  | giraph | d65c1e7d | 2012-11-13 | GIRAPH-386 | 20 | 0 (before giraph's first date) |

  Rows touched are counted without following renames. They are real hand-labelled fixes, so no rule drops
  them, but they make the labels of those dates lumpy. For example, BCEL-209 alone gives 28 of
  commons-bcel's 58 clean-buggy rows.
- **Rule 2 only ignores `package` and `import` lines.** A comment or blank line that the raters marked as
  bug-fixing still counts.

## Labels

- **manifoldcf and cayenne have no hand line labels.** Their `label_clean` is always 0 and all their buggy
  rows are unchecked; use `label` only.
- **59 unchecked rows** in the 19 hand-labelled projects (`label_clean_checked` = False): buggy under
  `label`, but at least one of the fixes has no hand line labels for the file, so `label_clean` = 0 is a
  guess. Most are in commons-math (21), ant-ivy (12), parquet-mr (8) and wss4j (7).
- **Few positives in some groups.** santuario-java has 15 clean-buggy rows over 16 oldest dates;
  commons-bcel has none in its oldest dates; commons-digester has 4 and commons-validator 10.
- **Few dates in some projects.** parquet-mr has 2 oldest and 2 middle dates, giraph 4 and 4, gora 5 and 4.

## History and identity

- **Only the snapshot uses the mainline (rule 1).** History counts and labels use every non-merge commit
  reachable from the main branch, including side-branch commits on their own dates, before they were merged.
- **Renames are guessed.** SmartSHARK's renames are based on similarity; the build keeps only unambiguous
  ones (one old file to one new file, or the same file name). A wrongly kept or dropped rename moves history
  or a label to the wrong file. How many were dropped per project is in `DATA_RULES.md`.
- **Shared earlier names are dropped.** When two live files claim the same earlier name, neither inherits its
  history (63 times in commons-math, 40 in commons-collections, 30 in giraph, 6 in parquet-mr, 1,045 in
  manifoldcf).
- **Authors are SmartSHARK author ids.** The same person with two e-mail addresses counts as two authors.
