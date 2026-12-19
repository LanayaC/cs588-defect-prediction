# 02_llm - LLM history features
An LLM reads a file's history and answers yes/no questions about it. Those answers become
the LLM features.
Model: Qwen3-8B-AWQ (https://huggingface.co/Qwen/Qwen3-8B-AWQ), pinned revision, served with
vLLM 0.35.0, non-thinking mode, temperature 0, JSON output. All settings are in
`llm_config.json`; the run plan and the confidence method are in [LLM_RUN.md](LLM_RUN.md).
GPU machine: not decided yet.

## Facts
| # | Read from | Fact | Source |
|---|---|---|---|
| 1 | past bug-fix items | high-risk kind (concurrency, boundary or resource), yes/no | Qwen |
| 2 | past bug-fix items | cause unclear, intermittent or not reproduced, yes/no | Qwen |
| 3 | past bug-fix items | fix admitted as partial, temporary or a workaround, yes/no | Qwen |
| 4 | recent commit messages | type fix / behavior change / cleanup / unclear; fact 4 = "fix" with no SmartSHARK issue link | Qwen + link |
| 5 | recent commit messages | admitted workaround, yes/no | Qwen |
| 6 | recent commit messages | revert | regex (`keyword_facts.REVERT`) |

`keyword_facts.py` gives a keyword version of each fact on the same text, for the comparison.

## Files
| File | What it does |
|---|---|
| `items.py` | Rebuilds the items (paper Table 4) as they were on each date: past-fix items (commit message + linked issue title, description and earlier comments; an issue created after the date is left out) and recent commit messages. `all_item_lists` reads the item lists for every date without reading the label column. |
| `build_inputs.py` | The deduplicated LLM inputs, every listed item on every date. Removes `git-svn-id` lines, replaces issue keys with ISSUE-n, and cuts at 6,000 tokens (message, titles and descriptions first, then comments oldest first). |
| `prompts/` | `fix_item.txt` and `commit_message.txt` (system prompts) and their JSON schemas. Versions and SHA-256 are recorded in `versions.json`; an edited prompt is refused until it gets a new version. |
| `llm.py` | Pinned settings, prompt loading, chat-template rendering, request keys, the response cache, and answer probabilities from token logprobs. |
| `run_qwen.py` | Runs Qwen through the response cache (`--dry-run` counts only). Writes `answers.parquet`. |
| `keyword_facts.py` | Keyword versions of the six facts. |
| `keyword_counts.py` | Keyword frequency of the candidate labels (oldest + middle dates) that was used to choose the facts. Label 1 leaves out bare "thread(s)", because ManifoldCF log lines name the thread. |
| `llm_config.json`, `requirements-gpu.txt` | Pins: model revision and file hashes, vLLM version, every generation setting. |
| `test_items.py`, `test_inputs.py`, `test_llm.py` | Tests: as-of text, masking, truncation, no label read, revert regex, cache, probabilities. |

Outputs (git-ignored), all in `data/llm/`:
- `inputs.parquet`, `input_map.parquet`, `keyword_facts.parquet`
- `requests.parquet`, `responses/`, `runs/`, `answers.parquet`
- The keyword counts go to `outputs/02_llm/` instead.

Run everything through `reproduce.py` (see the root README), or one stage with, for example,
`.venv/Scripts/python.exe reproduce.py --only llm-inputs`.

Status: prompts written (fix_item v2: null pointers do not count for fact 1; commit_message
v1); 4,341 inputs built; Qwen not run yet.

## Methodology v2
The facts table above is the draft's. Methodology-v2 has two LLM arms; see
[../IMPLEMENTED_METHODOLOGY.md](../IMPLEMENTED_METHODOLOGY.md) (M8-M11) and [../PLAN.md](../PLAN.md) (Phases 4a, 4b).

**History-text arm (M9):** the same items, with new prompt versions (`fix_item` v3 and `commit_message` v2;
evidence first, no placeholder, the commit prompt asks only the type), and the issue keys of all 12 projects
masked.

| File | What it does |
|---|---|
| `history_facts.py` | Per file and date: item counts, commit-type shares, and any/share of the 3 fix-item facts (values below 0.001 set to 0), plus their keyword versions. Replaces `llm_facts.py` for the new study (kept for the draft). |
| `keyword_facts.py` | Adds `kw_type`, the frozen keyword rule for commit type (analysis script 17). |

**Open-report arm (M8; not in this version of the study, 2026-12-19):** the LLM reads a bug report open on the date plus up to 20 candidate file paths, and says which files a fix would change.

| File | What it does |
|---|---|
| `open_reports.py` | Reports open on each date (status, resolution and type rebuilt as of the date from the issue events). |
| `report_candidates.py` | Candidate files: stack-trace frames, earlier commits on the report, class names, path search (BM25); listed in path order. |
| `report_inputs.py` | The LLM input per (report, date): the report as of the date (masked, cut at 2,500 tokens), earlier commits, candidates. |
| `prompts/report_files.txt` | The prompt (v1): `clues`, `code_bug`, `F01`...`F20`; the schema is cut to each report's candidates. |
| `report_facts.py` | Per file and date: `n_reports`, `report_p_max`, `report_share` (`report_p_sum` as a sensitivity check), and the non-LLM facts `nl_*`. |
| `checks/open_report_coverage.py` | Go/no-go (coverage), candidate recall, and LLM-against-search quality (hit@1, hit@3). |
| `test_reports.py` | Tests of the above on made-up data. |

`run_qwen.py --arm reports` runs the report arm through the same response cache; the default arm is the
history arm.

**Hosted backend (no GPU):** `run_openrouter.py` sends the same inputs, prompts and schemas to one fixed
OpenRouter provider (`llm_config_openrouter.json`: `qwen/qwen3.5-9b` on `primeintellect/bf16`, thinking off,
temperature 0, top-20 logprobs) and writes the same `answers.parquet`. It is another model than the pinned one,
so its answers are a reported deviation. The API key comes from `OPENROUTER_API_KEY` and is never saved.
Details: [LLM_RUN.md](LLM_RUN.md).
