# Data summary: 21 projects after rules 1-3

One row per project. Dates: number of prediction dates in the oldest / middle / newest group. Files per date: mean (min-max) number of production Java files on a date. Buggy counts are rows (file x date) on the labelled dates (oldest + middle); the newest 3 dates are the closed final test and have no labels. **label** = changed by a validated bug-fix commit in the next 6 months; **label_clean** = that change has a hand-labelled bug-fix line (not package/import). Unchecked = buggy under `label`, 0 under `label_clean`, and at least one of its fixes has no hand line labels (`label_clean_checked` = False). Sorted by clean-buggy rows.

| Project | Dates old / mid / new | Rows | Files per date | Buggy (`label`) | Buggy (`label_clean`) | Clean-buggy oldest | Clean-buggy middle | Unchecked |
|---|---|---:|---|---:|---:|---:|---:|---:|
| ant-ivy | 10 / 8 / 3 | 8,865 | 422 (283-481) | 346 | 319 | 267 | 52 | 12 |
| commons-math | 13 / 9 / 3 | 13,794 | 552 (115-919) | 350 | 270 | 137 | 133 | 21 |
| wss4j | 12 / 9 / 3 | 6,725 | 280 (108-474) | 253 | 232 | 114 | 118 | 7 |
| commons-configuration | 13 / 9 / 3 | 3,848 | 154 (49-258) | 135 | 125 | 90 | 35 | 0 |
| commons-vfs | 14 / 10 / 3 | 6,153 | 228 (164-248) | 131 | 124 | 78 | 46 | 0 |
| opennlp | 6 / 5 / 3 | 8,039 | 574 (464-667) | 134 | 123 | 52 | 71 | 0 |
| commons-compress | 13 / 9 / 3 | 2,477 | 99 (19-198) | 124 | 113 | 32 | 81 | 2 |
| parquet-mr | 2 / 2 / 3 | 2,922 | 417 (362-475) | 124 | 109 | 87 | 22 | 8 |
| giraph | 4 / 4 / 3 | 9,575 | 870 (348-1117) | 108 | 106 | 83 | 23 | 0 |
| commons-jcs | 15 / 10 / 3 | 7,620 | 272 (188-338) | 156 | 101 | 34 | 67 | 1 |
| commons-net | 15 / 10 / 3 | 4,178 | 149 (109-176) | 85 | 80 | 37 | 43 | 3 |
| santuario-java | 16 / 11 / 3 | 9,021 | 301 (145-444) | 129 | 78 | 15 | 63 | 2 |
| commons-bcel | 16 / 11 / 3 | 10,858 | 362 (334-378) | 61 | 58 | 0 | 58 | 1 |
| commons-collections | 16 / 11 / 3 | 8,784 | 293 (254-522) | 67 | 54 | 22 | 32 | 1 |
| commons-io | 15 / 10 / 3 | 2,432 | 87 (36-119) | 49 | 46 | 28 | 18 | 1 |
| gora | 5 / 4 / 3 | 2,323 | 194 (130-277) | 50 | 44 | 28 | 16 | 0 |
| commons-scxml | 10 / 8 / 3 | 1,882 | 90 (78-116) | 41 | 39 | 19 | 20 | 0 |
| commons-validator | 15 / 10 / 3 | 1,455 | 52 (20-64) | 25 | 25 | 10 | 15 | 0 |
| commons-digester | 15 / 11 / 3 | 3,327 | 115 (38-173) | 24 | 23 | 4 | 19 | 0 |
| manifoldcf (no hand labels) | 6 / 4 / 3 | 10,550 | 812 (534-947) | 270 | – | – | – | 270 |
| cayenne (no hand labels) | 8 / 6 / 3 | 27,837 | 1637 (1482-1982) | 341 | – | – | – | 341 |
| **19 hand-labelled projects** | 225 / 161 / 57 | **114,278** | | **2,392** | **2,069** | **1,137** | **932** | **59** |

manifoldcf and cayenne have no hand-validated line labels in SmartSHARK, so their `label_clean` is always 0 and every buggy row is unchecked; use only `label` for them.
