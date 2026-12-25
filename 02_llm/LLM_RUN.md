# Running Qwen and reading its confidence

The study's run: 14,491 inputs with Qwen3-8B-AWQ on 2026-12-20; its record is in
[../release_2026-12-20/README.md](../release_2026-12-20/README.md).

## What is pinned (02_llm/llm_config.json)
| What | Value |
|---|---|
| Model | `Qwen/Qwen3-8B-AWQ`, revision `4da05a8edb55c6046cce958586c33b61da07bb79`; SHA-256 of the weights, tokenizer and configs recorded |
| vLLM | 0.35.0 (pins torch 2.14.0, xgrammar 0.2.9); `02_llm/requirements-gpu.txt` |
| Decoding | greedy: temperature 0, top_p 1, top_k 0 (off), min_p 0, repetition penalty 1, seed 0 |
| Output | at most 300 tokens; JSON forced by the prompt's schema, no extra keys; compact JSON requested (`disable_any_whitespace`), but most responses of the study's run have extra spacing (deviation V18) |
| Logprobs | top 20 per generated token; `logprobs_mode` `raw_logprobs` |
| Model defaults | `generation_config: "vllm"`. The model's own file asks for temperature 0.6, top_p 0.95, top_k 20; it is ignored |
| Thinking | off: chat template rendered with `enable_thinking=false` (adds an empty `<think></think>` block) |
| Chat template | the one in `tokenizer_config.json` at the pinned revision; its SHA-256 is checked before use |
| Engine | float16, context 8,192 tokens (longest prompt: 6,633), `VLLM_BATCH_INVARIANT=1` |
| Input cap | 6,000 tokens of item text (the system prompt is not counted) |

Prompts: `prompts/fix_item.txt` and `prompts/commit_message.txt`, with `*.schema.json`.
Their versions and hashes are in `prompts/versions.json`. Each saved response and each row of
`answers.parquet` carries the prompt id, version and hash.

## How an input reaches the model
1. `build_inputs.py` writes the masked, capped item texts (`data/llm/inputs.parquet`).
2. `run_qwen.py` renders the prompt itself with the pinned chat template, tokenizes it with
   the pinned tokenizer, and passes the token ids to vLLM (`TokensPrompt`). vLLM's own chat
   template and tokenizer handling play no part.
3. **Request key:** SHA-256 of everything that defines the generation: model, revision,
   tokenizer hash, vLLM version, engine, environment and sampling settings, prompt id, version
   and hash, schema, and the exact rendered prompt.
4. Each raw response is saved under its key in `data/llm/responses/` (gzipped JSON). It holds
   the request, text, token ids, finish reason and the top-20 logprobs of every token.
5. A re-run reads saved responses and sends only unseen keys to the model. A new prompt
   version or setting gives new keys; old responses stay under their own keys.

## Confidence: the probability of each answer
- **Quotes come before the answers** (`fix_item` v3, `commit_message` v2). The schema asks for a
  quote from the input before each answer (`{"high_risk_kind_quote":"...",...,"high_risk_kind":"yes",...}`),
  so the model points at its evidence first, and the output holds no placeholder text it could copy
  (M11). The draft prompts put the answers first (`{"high_risk_kind":"yes",...,"evidence":{...}}`);
  `llm.parse_response` reads both layouts.
- **Each answer value has its own token** (checked with the pinned tokenizer):
  - "yes" and "no" are single tokens (ids 9693 and 2152).
  - The four type values start with different tokens: `fix`, `behavior`, `cleanup`, `unc`.
- **What vLLM returns:** with `logprobs=20`, the 20 most likely tokens and their
  log-probabilities at every generated position. `raw_logprobs` means before any logits
  processor such as temperature or top-k (vLLM 0.35.0 source).
- **The formula:** at the token where an answer value starts,
  p(yes) = P(tokens that begin "yes") / (P(tokens that begin "yes") + P(tokens that begin "no")).
  Tokens that begin "yes" include "yes" and "y". The type is handled the same way over its
  four values.
- **Unaffected by the JSON grammar mask.** vLLM's docs don't say whether the mask is applied
  before raw logprobs are taken. Tokens that begin no allowed value are ignored, so the result
  is the same either way.
- **Covered flag:** `covered = False` marks an answer where one value had no candidate in the
  top 20. Its probability (0 or 1) is then only a bound.
- **Implementation:** `llm.value_probs`, tested on synthetic logprobs in `test_llm.py`.
- **Output columns in `answers.parquet`:**
  - `<fact>_p_yes` for each yes/no fact
  - `type_p_fix`, `type_p_behavior_change`, `type_p_cleanup`, `type_p_unclear`
  - the evidence quote and whether it appears in the input text

## First run on the GPU machine
1. **Set up:** Python 3.13.1 venv, `pip install -r 02_llm/requirements-gpu.txt`, then
   `python reproduce.py --only tokenizer`. Copy `data/llm/inputs.parquet` from the laptop, or
   rebuild it with `--only llm-inputs`, which needs the data zip.
2. **Smoke test:** `python 02_llm/run_qwen.py --limit 20` generates 20 responses and writes a
   run manifest (`data/llm/runs/<run_id>.json`) with the versions, GPU and pip freeze.
3. **Check these 20:**
   - the JSON parses
   - the quotes come before the answers (schema order kept: evidence first, M11)
   - both values appear in the top 20 at each answer token (`covered`)
   - the probabilities are not all 0 or 1
4. **Check repeatability:** move those 20 responses aside and run again. Text and token ids
   should match exactly.
   - If `VLLM_BATCH_INVARIANT=1` is not supported for AWQ kernels, set it to `"0"` in
     `llm_config.json`. This changes every request key, by design.
   - Record the outcome here.
5. **Full run:** `python 02_llm/run_qwen.py`.
   - Size, for the 12 projects: 14,491 inputs, 14,487 distinct requests (four inputs render to the
     same request after truncation).
   - It writes `data/llm/answers.parquet`.
6. **Archive:** zip `data/llm/responses/` and `data/llm/runs/` with a date onto the team
   Drive. They are the study's record of the LLM step.

## Why the cache, not regeneration, is the guarantee
Greedy decoding on another GPU, driver or batch mix can still change a token, because of
floating-point differences. The saved responses are what the study used. Anyone with the
same inputs, prompts and settings reads them by key and gets the same answers.

## Environment record: the pilot run with the draft prompts (2026-12-15, RTX 5070 Ti 16 GB, WSL2 Ubuntu 24.04, driver 616.92)
This first run used the draft prompts (`fix_item` v2, `commit_message` v1) on the pilot's 4,341 inputs.
Its answers belong to the draft method (branch `old-method`). It is kept here for the setup notes and
the repeatability check.
- **Environment:** Python 3.13.1, vLLM 0.35.0, torch 2.14.0+cu130 (sm_120 supported).
  `requirements-gpu.txt` cannot be installed as written: vllm 0.35.0 needs numba 0.65.0, which
  needs numpy < 2.5, and the file pins numpy 2.5.5. Installed with an override to numpy 2.4.6;
  every other pin resolved unchanged. numpy is not part of the request key; the run manifests
  record the full `pip freeze`.
- **Dry run:** 4,341 requests, 2,801,106 prompt tokens, longest 6,646. The 2.79 M / 6,633 above
  were measured with fix_item v1; v2 is 13 tokens longer (798 x 13 = 10,374), which accounts for
  the whole difference.
- **Smoke test (20 calls, run 20261215T103855Z):** all four checks pass on 20/20: JSON parses,
  answers before evidence, covered at every answer token, no probability exactly 0 or 1.
- **Repeatability (step 4):** the same 20 requests run again (run 20261215T104017Z) gave identical
  text, token ids and top-20 logprobs on 20/20. `VLLM_BATCH_INVARIANT=1` works with the AWQ kernels;
  `llm_config.json` unchanged. The second set is kept apart in `data/llm/repeatability/`.
- **Full run (run 20261215T105353Z):** 4,321 new responses in about 7 minutes; with the smoke test,
  4,341/4,341 saved. JSON parsed 100%, every finish reason `stop`, every answer covered.

## Methodology v2: the study's run
- The prompts `fix_item` v3 and `commit_message` v2 change every request key, so the whole history was
  generated again: `run_qwen.py` on one NVIDIA L40S, 2026-12-20.
- All 14,491 inputs got complete, valid JSON answers. The 160 review items gave the same answers,
  probabilities and quotes on a second run.
- The run ran before the two-reviewer check of the answers (deviation V17). The check was done on
  2026-12-22, on the local rerun's answers (V26): [../hand_labels/README.md](../hand_labels/README.md).
- The responses, the run records and the answers are kept in a private backup: the inputs contain
  developer e-mail addresses from the bug trackers.
- Record and evidence audit: [../release_2026-12-20/README.md](../release_2026-12-20/README.md).

## Without a GPU: the hosted backend (`run_openrouter.py`)
- **What it is:** the same inputs, prompt versions and JSON schemas, sent to one fixed OpenRouter provider
  (`llm_config_openrouter.json`): `qwen/qwen3.5-9b`, provider `primeintellect/bf16` with no fallback, thinking
  off, temperature 0, top-20 logprobs. The provider accepts no seed.
- **It is not the pinned model** (Qwen3.5-9B in bf16 on a hosted server, not Qwen3-8B-AWQ on our vLLM).
  Use it only to try the pipeline: no reported result uses it (deviation V15). Use one backend for a
  whole run.
- **Cache:** each request is keyed by the sha256 of everything that defines it (backend, model, provider,
  sampling, schema, prompt id/version/hash, messages) and saved in `data/llm/responses/`; the keys never
  collide with the vLLM ones. Reruns send only the missing requests. A manifest per run (counts, cost,
  errors, config; never the key) goes to `data/llm/runs/openrouter-<time>.json`.
- **Probabilities:** the API returns token strings, not ids, so the answer token is found by UTF-8 byte
  offsets (`llm._token_at`); the probability is computed as before from the top-20 logprobs.
- **Commands** (the key only in the shell, never in a file):
  ```
  .venv/Scripts/python.exe 02_llm/run_openrouter.py --dry-run
  .venv/Scripts/python.exe 02_llm/run_openrouter.py --limit 20     # read 5 answers by hand
  .venv/Scripts/python.exe 02_llm/run_openrouter.py
  ```
