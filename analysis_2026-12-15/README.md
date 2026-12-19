# Analysis of 15 December 2026: why the method does not work yet

Follow-up checks after the final test (see `final_dates_test/README.md`). The final test dates were opened before the method was frozen (`deviations_from_draft.md`, D6), so **nothing here may be used to choose settings**: a choice made from final-test numbers is tuning on the test. Choices have to be made on the development dates (the middle group of snapshot dates).

One-page summary: [`outcomes/findings_summary.pdf`](outcomes/findings_summary.pdf) (the same content as a web page: `outcomes/findings_summary.html`).

## Outcomes in short

Buggy files found in the first 20% of lines (final test, 3 dates pooled, quantile swap rule):

| Project | No re-scoring | A: riskiest files | C: full method | Placebo | Win rule met? |
|---|---|---|---|---|---|
| manifoldcf | 26.3% | 15.8% | 23.7% | 28.8% | No |
| cayenne | 20.6% | 20.4% | 20.1% | 19.6% | No |

Seven weaknesses (script that shows each in brackets):

1. **The base model overfits.** Smaller trees or a logistic regression rank files much better on the development dates (manifoldcf 0.74 to 0.90, cayenne 0.67 to 0.79; 0.5 = chance). In cayenne, ranking by changes in the last 12 months alone finds 50% of buggy files against 21% for the model. (07)
2. **The ranking formula loses buggy files.** Buggy files are large (manifoldcf median 766 lines against 45 for clean files). Score per line finds 38% instead of 29% on manifoldcf development dates, and 42% instead of 26% on its final test dates. (06, 07)
3. **The language model has little to read.** Commit messages have a median of 12 to 22 tokens; "workaround" is "yes" for 1 to 2% of them; the plain count of history items ranks files as well as or better than every language-model fact in 9 of 12 cases. (03)
4. **The gain does not carry over.** With the language-model facts the re-scoring model beats its control on every development-date check, but on the final test it loses (manifoldcf bug-fix history -0.088 with a 95% confidence interval below 0, cayenne commit history -0.035). (04)
5. **The two scores are on different scales.** The raw re-score is lower than the base score for 60 to 87% of the same files. The quantile rule keeps the base scale but still applies the re-score's order. (09)
6. **The selector has nothing to learn.** On the development dates only 3 to 24 files per project and history type have a non-zero target, and only 0 to 9 a positive one (manifoldcf bug-fix history: none). Its 11 inputs overlap heavily (for example changes in 12 months against commit item count: correlation 1.0). (09)
7. **The test is too small and noisy.** manifoldcf finds 2 to 4 buggy files per date, so gaps between methods are 1 to 4 files; method A loses positives whose own score the re-score pushed down (02). In cayenne, 350 of the 422 final-test buggy files sit on 2017-01-01, almost all from 3 large commits.

What holds: our final-test labels match the team's rule on the development dates for 99.97 to 99.99% of files, and every buggy file traces to a hand-validated fix commit (01).

Other metrics (precision, F1 score, effort curve score, clean files before the first buggy one, recall at k files, average precision) do not change the conclusion; on the cayenne development dates the base model reads 57 clean files on average before the first buggy one (08).

## Folder

| Path | What it is |
|---|---|
| `scripts/` | The analysis code, numbered in the order of the questions it answers |
| `runs/` | The printed output of each script, from the run made when this folder was committed |
| `outcomes/` | The summary PDF and page, and the tables written by scripts 03 and 08 |
| `SHA256SUMS` | Checksums of `runs/` and `outcomes/` |

| Script | Question it answers | Dates it reads |
|---|---|---|
| `01_trace_labels_to_fix_commits.py` | Does every buggy file trace to a real fix commit? | final test (manifoldcf 2017-07-01) |
| `02_where_the_test_lost_files.py` | Which buggy files did methods A and C gain or lose, and why? | final test |
| `03_language_model_answer_statistics.py` | What did the language model answer, per item and per file? | all |
| `04_ranking_quality_per_project.py` | Does re-scoring rank better than the base model and the control? | development and final test |
| `05_base_model_against_simple_rules.py` | Does the base model beat reading the smallest files first? | development and final test |
| `06_ordering_and_file_size.py` | How much does the size handling in the ranking formula matter? | final test |
| `07_base_model_settings_sweep.py` | Would other LightGBM settings or a simpler model do better? | development only |
| `08_metrics_per_method.py` | Do precision, F1 score and file-level recall tell a different story? | development and final test |
| `09_training_sizes_scale_selector.py` | Training set sizes, the scale gap, selector inputs and targets | development and final test |
| `10_build_summary_pdf.py` | Builds `outcomes/findings_summary.pdf` | none |

## How to rerun

The scripts need the data built by the team pipeline (`data/processed/snapshots_*.parquet`, `data/export/`), the language-model answers (`data/llm/`, also in `release_2026-12-15/labelled_data/`), the development-date scores from `03_models/` and the final-test labels from `04_eval/final_labels.py`. Then, from anywhere:

```
.venv/bin/python analysis_2026-12-15/scripts/02_where_the_test_lost_files.py
```

Each script finds the repository root by itself. Random parts use the repository seeds (`seeds.py`), so reruns print the same numbers. Scripts 04 and 08 take a few minutes (bootstrap and placebo shuffles).

The PDF builder needs reportlab, which is not in the project requirements; use a separate environment so the locked one stays unchanged:

```
python -m venv ~/pdfenv && ~/pdfenv/bin/pip install reportlab matplotlib
~/pdfenv/bin/python analysis_2026-12-15/scripts/10_build_summary_pdf.py analysis_2026-12-15/outcomes/findings_summary.pdf
```

## Related work checked

No paper found uses our setup (SmartSHARK, a 6-month window, a language model reading file history under a call budget). Closest: Herbold, Trautsch, Trautsch and Ledel (Empirical Software Engineering, 2022) include manifoldcf and cayenne but use release-based labels and a cost measure; Guo, Shepperd and Li (EASE 2024) report recall at 20% effort of about 0.15 when ranking by score alone and about 0.59 when ranking by score per line, on other datasets; König and others (arXiv, 2026) label SmartSHARK bug-fix commits with local language models (F1 score about 0.64, reading the code change as well as the message). These figures were read by an agent from the papers and should be checked against the PDFs before they are cited.
