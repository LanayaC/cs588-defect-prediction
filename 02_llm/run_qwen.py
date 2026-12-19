"""Run Qwen3-8B-AWQ on the LLM inputs, through the response cache (see llm.py, LLM_RUN.md).

1. For each input in data/llm/inputs.parquet: render its prompt (pinned chat template,
   non-thinking mode) and build the request and its sha256 key.
2. Responses already saved under their key are read back. Only missing ones go to vLLM
   (GPU machine, vllm==0.35.0); each batch is saved as soon as it is done, with the run id.
   Every generating run also writes a manifest (versions, GPU, pip freeze) to data/llm/runs/.
3. Every response is parsed into data/llm/answers.parquet: the answers, the probability of
   each answer value (from the token logprobs), the evidence quotes, and the prompt id,
   version and hash.

--arm (methodology-v2): history (default; inputs/requests/answers.parquet, prompts fix_item and
commit_message) or reports (report_inputs/report_requests/report_answers.parquet, prompt
report_files with a schema cut to each report's candidates and max_tokens from llm_config.json
report_arm). Both share the response cache.

Usage:
  .venv/Scripts/python.exe 02_llm/run_qwen.py [--arm reports] --dry-run   requests, saved and missing; no model
  python 02_llm/run_qwen.py [--arm reports] [--limit N]                   generate missing (GPU), then parse
Exit code 2: responses are missing and vLLM is not available on this machine.
"""
import datetime as dt
import json
import os
import platform
import subprocess
import sys

import pandas as pd

import llm

BATCH = 256


ARMS = {   # --arm: (inputs file, requests file, answers file)
    "history": ("inputs.parquet", "requests.parquet", "answers.parquet"),
    "reports": ("report_inputs.parquet", "report_requests.parquet", "report_answers.parquet"),
}


def request_overrides(cfg: dict, prompt: dict, kind: str, n_candidates=None):
    """(schema, sampling) overrides of one request: none for the history arm; for a report, the
    schema with its n candidate fields and the report arm's max_tokens (methodology-v2, M8)."""
    if kind != "report":
        return None, None
    return llm.report_schema(prompt["schema"], int(n_candidates)), {"max_tokens": cfg["report_arm"]["max_tokens"]}


def build_requests(cfg: dict, inputs: pd.DataFrame, tok):
    """(one row per input: input_id, kind, key, prompt id/version/sha256, n_prompt_tokens;
        {key: request})"""
    template = llm.chat_template(cfg)
    prompts = {k: llm.load_prompt(p) for k, p in llm.KIND_PROMPT.items()}
    rows, reqs = [], {}
    n_cand = inputs.n_candidates if "n_candidates" in inputs else [None] * len(inputs)
    for iid, kind, text, n in zip(inputs.input_id, inputs.kind, inputs.text, n_cand):
        p = prompts[kind]
        schema, sampling = request_overrides(cfg, p, kind, n)
        req = llm.make_request(cfg, p, template, text, schema=schema, sampling=sampling)
        key = llm.request_key(req)
        reqs[key] = req
        rows.append(dict(input_id=iid, kind=kind, key=key, prompt_id=p["id"], prompt_version=p["version"],
                         prompt_sha256=p["sha256"],
                         n_prompt_tokens=len(tok.encode(req["prompt_text"], add_special_tokens=False).ids)))
    return pd.DataFrame(rows), reqs


def generate_missing(todo: pd.DataFrame, reqs: dict, tok, generate, run_id: str) -> int:
    """Send the requests in `todo` to `generate` in batches; save each response under its key.
    generate(list of (request, prompt_token_ids)) -> list of response dicts."""
    todo = todo.sort_values("key")                    # fixed batch composition
    for start in range(0, len(todo), BATCH):
        chunk = todo.iloc[start:start + BATCH]
        batch = [(reqs[k], tok.encode(reqs[k]["prompt_text"], add_special_tokens=False).ids) for k in chunk.key]
        for r, resp in zip(chunk.itertuples(index=False), generate(batch)):
            llm.save_response({"key": r.key, "input_id": r.input_id, "prompt_id": r.prompt_id,
                               "prompt_version": r.prompt_version, "prompt_sha256": r.prompt_sha256,
                               "request": reqs[r.key], "response": resp, "run_id": run_id})
        print(f"  saved {min(start + BATCH, len(todo)):,} of {len(todo):,}", flush=True)
    return len(todo)


def vllm_generator(cfg: dict):
    """A generate() for generate_missing, backed by vLLM, and the run information.
    Imported here only: the laptop has no vLLM and needs none while answers are saved."""
    for k, v in cfg["env"].items():
        os.environ[k] = v                             # before vLLM is imported
    import vllm
    from vllm import LLM, SamplingParams
    from vllm.inputs import TokensPrompt
    from vllm.sampling_params import StructuredOutputsParams
    if vllm.__version__ != cfg["vllm_version"]:
        raise SystemExit(f"vLLM {vllm.__version__} is installed; the study pins {cfg['vllm_version']}")
    engine = LLM(model=cfg["model"], revision=cfg["revision"], tokenizer_revision=cfg["revision"],
                 **cfg["engine"])

    def generate(batch):
        params = [SamplingParams(**r["sampling"], structured_outputs=StructuredOutputsParams(**r["structured_outputs"]))
                  for r, _ in batch]
        outs = engine.generate([TokensPrompt(prompt_token_ids=ids) for _, ids in batch], params, use_tqdm=False)
        res = []
        for o in outs:
            c = o.outputs[0]
            res.append({"text": c.text, "token_ids": list(c.token_ids), "finish_reason": c.finish_reason,
                        "cumulative_logprob": c.cumulative_logprob, "n_prompt_tokens": len(o.prompt_token_ids),
                        "logprobs": [[[t, lp.logprob, lp.rank, lp.decoded_token] for t, lp in pos.items()]
                                     for pos in (c.logprobs or [])]})
        return res

    import torch
    info = {"vllm": vllm.__version__, "torch": torch.__version__, "cuda": torch.version.cuda,
            "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None}
    return generate, info


def write_manifest(run_id: str, cfg: dict, info: dict, n: int) -> None:
    freeze = subprocess.run([sys.executable, "-m", "pip", "freeze", "--all"],
                            capture_output=True, text=True).stdout.splitlines()
    m = {"run_id": run_id, "generated": n, "python": platform.python_version(), "platform": platform.platform(),
         **info, "config": cfg, "pip_freeze": freeze}
    d = llm.LLM_DATA / "runs"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{run_id}.json").write_text(json.dumps(m, indent=1), encoding="utf-8")


def collect(rows: pd.DataFrame, inputs: pd.DataFrame, tok) -> pd.DataFrame:
    """Parse every saved response into one table (answers.parquet)."""
    text = inputs.set_index("input_id").text
    out = []
    for r in rows.itertuples(index=False):
        rec = llm.load_response(r.key)
        row = {"input_id": r.input_id, "kind": r.kind, "key": r.key, "prompt_id": r.prompt_id,
               "prompt_version": r.prompt_version, "prompt_sha256": r.prompt_sha256, "run_id": rec["run_id"]}
        schema = rec["request"]["structured_outputs"]["json"]        # the schema this request used
        row.update(llm.parse_response(rec["response"], schema, tok.decode))
        for f in llm.enum_fields(schema):
            q = row.get(f"{f}_evidence")
            row[f"{f}_evidence_in_text"] = (" ".join(q.split()) in " ".join(text[r.input_id].split())) if q else None
        out.append(row)
    return pd.DataFrame(out)


def main(argv):
    arm = argv[argv.index("--arm") + 1] if "--arm" in argv else "history"
    f_inputs, f_requests, f_answers = ARMS[arm]
    cfg = llm.load_config()
    tok = llm.load_tokenizer(cfg)
    inputs = pd.read_parquet(llm.LLM_DATA / f_inputs)
    rows, reqs = build_requests(cfg, inputs, tok)
    rows["saved"] = [llm.response_path(k).exists() for k in rows.key]
    rows.drop(columns="saved").to_parquet(llm.LLM_DATA / f_requests, index=False)

    print(f"Model {cfg['model']}@{cfg['revision'][:12]}, vLLM {cfg['vllm_version']}, "
          f"temperature {cfg['sampling']['temperature']}, max tokens {cfg['sampling']['max_tokens']}")
    for (k, pid, ver, h), x in rows.groupby(["kind", "prompt_id", "prompt_version", "prompt_sha256"]):
        print(f"  {k:6s} prompt {pid} {ver} ({h[:12]}): {len(x):,} requests, {int(x.saved.sum()):,} saved, "
              f"{int((~x.saved).sum()):,} missing; prompt tokens total {x.n_prompt_tokens.sum():,}, "
              f"max {x.n_prompt_tokens.max():,}")
    todo = rows[~rows.saved]
    if "--limit" in argv:
        todo = todo.sort_values("key").head(int(argv[argv.index("--limit") + 1]))
    if "--dry-run" in argv:
        return 0
    if len(todo):
        try:
            generate, info = vllm_generator(cfg)
        except ImportError:
            print(f"{len(todo):,} responses are missing and vLLM is not installed here: "
                  "run this on the GPU machine (see 02_llm/LLM_RUN.md).")
            return 2
        run_id = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        n = generate_missing(todo, reqs, tok, generate, run_id)
        write_manifest(run_id, cfg, info, n)
        rows["saved"] = [llm.response_path(k).exists() for k in rows.key]
    if not rows.saved.all():
        print(f"{int((~rows.saved).sum()):,} responses still missing; {f_answers} not written")
        return 2
    ans = collect(rows, inputs, tok)
    ans.to_parquet(llm.LLM_DATA / f_answers, index=False)
    print(f"{f_answers}: {len(ans):,} rows; JSON parsed {ans.json_ok.mean():.1%}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
