# 02_llm - LLM history features
Will hold the prompts and scripts that ask an LLM to read a file's history
and return 3 features.
Model: Qwen3-8B-AWQ (https://huggingface.co/Qwen/Qwen3-8B-AWQ), served with
vLLM, non-thinking mode, temperature 0, JSON output.
GPU machine: not decided yet.

| File | What it does |
|---|---|
| `items.py` | Builds the items the LLM reads (paper Table 4) as they were on each date: past-fix items (commit message + linked issue title, description and earlier comments) and recent commit messages. Oldest and middle dates only, through `03_models/dev_data.py`. Same text as `01_data/eda/05_text_eda.py`, except comments are in time order. |
| `keyword_counts.py` | Keyword frequency of the proposed labels per project and item type, most frequent terms, and random examples, to decide which labels to keep. Label 1 leaves out bare "thread(s)" (ManifoldCF log lines name the thread). |
| `test_items.py` | Tests for the as-of-date text and the keyword patterns. |

Run from the repo root: `.venv/Scripts/python.exe 02_llm/keyword_counts.py`
Outputs (git-ignored): `outputs/02_llm/keyword_counts.csv`, `keyword_terms.csv`,
`keyword_examples.csv` (25 random examples per label, project and item type).

Status: keyword count done; labels and prompts not decided yet.
