# Effect of rules 1-3 per project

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

## Rule 1: dates whose snapshot commit changed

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

## Rule 2: hunks whose hand-labelled bug-fix lines are only package/import lines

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

## Rule 3: files dropped per new filter (summed over all dates, final build)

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

## Earlier filter rules: files dropped per rule (summed over all dates, final build)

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

## File identity counts (final build)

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
