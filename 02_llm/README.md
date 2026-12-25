# 02_llm: the LLM arm (file history)

Qwen3-8B reads each file's history as it stood on each prediction date. Its answers become extra facts for the base model (RQ2). The history is the file's recent commit messages, and its past bug fixes with the bug reports they closed. No code is shown to the model.

- **Model:** Qwen3-8B-AWQ (https://huggingface.co/Qwen/Qwen3-8B-AWQ), pinned revision, served with vLLM 0.35.0. Thinking is off, decoding is greedy, and JSON output is forced by a schema. All settings are in `llm_config.json`.
- **How a request is built, cached and turned into probabilities:** [LLM_RUN.md](LLM_RUN.md).
- **Why these questions and facts:** [../IMPLEMENTED_METHODOLOGY.md](../IMPLEMENTED_METHODOLOGY.md), M9–M11.

## The questions and the facts

| Read from | Question (prompt) | Facts per file and date (`history_facts.py`) |
|---|---|---|
| each recent commit message | type: fix, behavior change, cleanup or unclear (`commit_message` v2) | `llm_type_share_<type>`: the mean probability over the file's recent commits |
| each past bug-fix item (commit message + the bug report it fixed) | high-risk kind (concurrency, boundary or resource), cause unclear, partial fix: yes/no (`fix_item` v3) | `llm_<question>_any` (max) and `llm_<question>_share` (mean) over the file's past fixes |
| – | – | `n_commit_items`, `n_fix_items`: the item counts (no LLM) |

- Each prompt asks for a quote from the input before each answer, and probabilities below 0.001 are set to 0.
- `keyword_facts.py` gives a keyword version of every fact on the same text (`kw_*`), for the `nonllm` control.

## Files

| File | What it does |
|---|---|
| `items.py` | Rebuilds the items as they were on each date: past-fix items (commit message + linked issue title, description and earlier comments; an issue created after the date is left out) and recent commit messages. `all_item_lists` reads the item lists without reading the label column. |
| `build_inputs.py` | The deduplicated LLM inputs, every listed item on every date. Removes `git-svn-id` lines, replaces issue keys with ISSUE-n (the keys of all 12 projects and every prefix found in the exported issues), and cuts at 6,000 tokens (message, titles and descriptions first, then comments oldest first). |
| `prompts/` | `fix_item.txt` and `commit_message.txt` (system prompts) and their JSON schemas. Versions and SHA-256 are in `versions.json`; an edited prompt is refused until it gets a new version. |
| `llm.py` | Pinned settings, prompt loading, chat-template rendering, request keys, the response cache, and answer probabilities from token logprobs. |
| `run_qwen.py` | Runs Qwen through the response cache (`--dry-run` only counts). Writes `answers.parquet`. |
| `history_facts.py` | The facts above, plus their keyword versions, per file and date. |
| `keyword_facts.py` | Keyword versions of the answers, including `kw_type`, a fixed keyword rule for the commit type. |
| `keyword_counts.py` | Keyword frequency of the candidate labels on the pilot's oldest and middle dates, used to choose the draft's facts. |
| `llm_config.json`, `requirements-gpu.txt` | Pins: model revision and file hashes, vLLM version, every generation setting. |
| `run_openrouter.py`, `llm_config_openrouter.json` | Optional backend for machines without a GPU (below). |
| `test_items.py`, `test_inputs.py`, `test_llm.py` | Tests: as-of text, masking, truncation, no label read, cache, probabilities, both answer layouts. |

Outputs (git-ignored), all in `data/llm/`:
- `inputs.parquet`, `input_map.parquet`, `keyword_facts.parquet`;
- `requests.parquet`, `responses/`, `runs/`, `answers.parquet`, `history_facts.parquet`.

The keyword counts go to `outputs/02_llm/` instead.

Run everything through `reproduce.py` (see the root README), or one stage with, for example, `.venv/bin/python reproduce.py --only llm-inputs`.

## The study's run
- **Run:** Qwen3-8B-AWQ on one NVIDIA L40S, 2026-12-20. Every one of the 14,491 inputs (12,465 commits and 2,026 fixes) got a complete, valid JSON answer.
- **Record:** the run record and the automatic evidence audit are in [../release_2026-12-20/README.md](../release_2026-12-20/README.md).
- **Not committed:** the inputs and answers. The inputs contain developer e-mail addresses from the bug trackers.
- **Hand check:** done after the run (V17) by two reviewers (`hand_labels/`, 2026-12-22, on the local Qwen3-8B answers, V26): commit type meets the rule (reviewers kappa 0.61; Qwen 0.70 and 0.72 with each); the fix questions have only 20 items and `partial_fix` fails it (0.23); see [../hand_labels/README.md](../hand_labels/README.md).

## Optional: the hosted backend (no GPU)
`run_openrouter.py` sends the same inputs, prompts and schemas to one fixed OpenRouter provider (`llm_config_openrouter.json`: `qwen/qwen3.5-9b` on `primeintellect/bf16`, thinking off, temperature 0, top-20 logprobs). It writes the same `answers.parquet`.
- **It is another model than the pinned one.** Use it only to try the pipeline; no reported result uses it (deviation V15).
- **The API key** is read from `OPENROUTER_API_KEY` and is never saved.
- Details: [LLM_RUN.md](LLM_RUN.md).
