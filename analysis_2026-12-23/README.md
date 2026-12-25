# analysis_2026-12-23: the numbers behind the presentation

Small, read-only scripts that print the numbers used in the slides about the pipeline and the LLM labelling.
None of them changes a setting or a result of the study. Run from anywhere with the project interpreter, for
example `.venv/Scripts/python.exe analysis_2026-12-23/caps.py`.

`all_metrics.py` reads only the committed tables in `release_2026-12-22/results/`. The others need the local
data: the snapshots in `data/processed/` and the LLM files in `data/llm/` (inputs, input map, answers, history
facts). That data is not in git, because the inputs contain developer e-mail addresses. Some scripts print file
paths with their labels. Those prints stay on screen; nothing is written to disk.

| Script | What it prints | Key numbers |
|---|---|---|
| `all_metrics.py` | `llm` − `base` on every metric (recall at 10/20/30%, Popt, AP, clean files before the first, fix commits found), development and test, with project-date bootstrap intervals | Test: recall@30% +0.116 (+0.014, +0.245), Popt +0.035; development: flat. Used in `release_2026-12-22/test_results.md` |
| `train_counts.py` | Training rows of every distinct model: the 12 test models and the 96 rolling development models | Test models: 66,485 file-dates, 1,780 bug-fix files; development models: 660 to 10,415 rows |
| `cases.py` | The four item cases (nothing to read, past fixes only, commits only, both), their share and bug-fix rate; example files at commons-net 2015-07-01 | Nothing to read: 35% of file-dates, 0.6% fixed later; both: 14%, 7.4% |
| `caps.py` | How often the caps (10 recent commits, 5 past fixes) cut a file's history, and a check that the item counts equal the facts below the caps | The caps bind on 3.3% of file-dates; every check gives 1.0 |
| `tokens.py` | Token sizes per item and per file-date | Commit items: median 19 tokens; fix items: median 482; 2.23M unique tokens |
| `five_fixes.py` | The 5 fix items of FTPClient.java (commons-net, 2015-07-01), each answer with P(yes), and the file's `any` / `share` facts | high_risk_kind: any 0.991, share 0.198 |
| `e2e_check.py` | Example 1: IMAPSClient.java (commons-net, 2015-07-01) under `base` and `llm` | Rank 29 → 20; still outside the 20% budget |
| `e2e_mover.py` | Example 2: FTPClientConfig.java (commons-net, 2015-01-01): its 18 inputs, items and answers, and rank under both models | Rank 26 → 4; recall on that date 0.167 → 0.500 |
| `movers.py [in\|out]` | Later-fixed files that `llm` moves into (`in`) or out of (`out`) the 20% budget, over all development dates | 43 in, 39 out |

The examples are single cases picked to show the mechanics. They are not evidence that the LLM helps: over the
development dates, about as many bug-fix files move out of the budget as into it.
