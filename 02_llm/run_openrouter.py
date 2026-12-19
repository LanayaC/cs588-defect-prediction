"""Hosted alternative to run_qwen.py, for machines without a GPU: the same inputs, prompts and
schemas, sent to one fixed OpenRouter provider (02_llm/llm_config_openrouter.json).

NOT the pinned study model. llm_config_openrouter.json names the model and provider; answers from it
are a deviation (another model, bf16 on a hosted server, no seed) and must be reported as such.

How it matches run_qwen.py:
  - inputs, prompts (versioned, hash-checked) and JSON schemas are the same; the system prompt and
    the input text go as chat messages, thinking off (reasoning disabled);
  - every request is keyed by the sha256 of everything that defines it (backend, model, provider,
    sampling, schema, prompt id/version/hash, messages) and saved in the same response cache
    (data/llm/responses/); the keys differ from the vLLM ones, so the two never mix;
  - answers.parquet (or report_answers.parquet) has the same columns, so history_facts.py and
    report_facts.py run unchanged. Probabilities come from the top-20 logprobs at the answer token
    (llm.value_probs; the token is found by byte offsets, as the API returns no token ids).
Extra columns: backend, model, provider, evidence_first (each quote field written before its answer).

The API key is read from the environment variable named in the config (OPENROUTER_API_KEY) and is
never written to the cache, the manifest or any output.

Usage:
  .venv/Scripts/python.exe 02_llm/run_openrouter.py [--arm reports] --dry-run   requests, saved, missing, cost estimate
  .venv/Scripts/python.exe 02_llm/run_openrouter.py [--arm reports] [--limit N]  call the API for missing ones, then parse
Exit code 2: responses still missing (API errors); rerun to retry only those.
"""
import concurrent.futures as cf
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.request

import pandas as pd

import llm
from run_qwen import ARMS

CONFIG = llm.HERE / "llm_config_openrouter.json"


def load_config() -> dict:
    return json.loads(llm.read_text(CONFIG))


def make_request(cfg: dict, prompt: dict, text: str, schema=None, max_tokens=None) -> dict:
    """Everything that defines one hosted generation; its sha256 keys the cache."""
    return {
        "backend": cfg["backend"], "model": cfg["model"], "provider": cfg["provider"],
        "reasoning": cfg["reasoning"],
        "sampling": {**cfg["sampling"], **({"max_tokens": max_tokens} if max_tokens else {})},
        "response_format": {"type": "json_schema",
                            "json_schema": {"name": prompt["id"], "strict": cfg["strict_schema"],
                                            "schema": schema or prompt["schema"]}},
        "prompt_id": prompt["id"], "prompt_version": prompt["version"], "prompt_sha256": prompt["sha256"],
        "messages": [{"role": "system", "content": prompt["system"]}, {"role": "user", "content": text}],
    }


def build_requests(cfg: dict, inputs: pd.DataFrame):
    prompts = {k: llm.load_prompt(p) for k, p in llm.KIND_PROMPT.items()}
    rows, reqs = [], {}
    n_cand = inputs.n_candidates if "n_candidates" in inputs else [None] * len(inputs)
    for iid, kind, text, n in zip(inputs.input_id, inputs.kind, inputs.text, n_cand):
        p = prompts[kind]
        schema, mt = (llm.report_schema(p["schema"], int(n)), cfg["report_max_tokens"]) if kind == "report" else (None, None)
        req = make_request(cfg, p, text, schema, mt)
        key = llm.request_key(req)
        reqs[key] = req
        rows.append(dict(input_id=iid, kind=kind, key=key, prompt_id=p["id"], prompt_version=p["version"],
                         prompt_sha256=p["sha256"], n_chars=len(p["system"]) + len(text)))
    return pd.DataFrame(rows), reqs


def call(cfg: dict, req: dict, api_key: str) -> dict:
    """One API call -> the response in the cache's form (text, tokens, byte lengths, top logprobs)."""
    body = {"model": req["model"], "messages": req["messages"], "provider": req["provider"],
            "reasoning": req["reasoning"], "response_format": req["response_format"], **req["sampling"]}
    http = urllib.request.Request(cfg["url"], data=json.dumps(body).encode("utf-8"),
                                  headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(http, timeout=cfg["timeout_s"]) as r:
        out = json.load(r)
    if "error" in out:
        raise RuntimeError(str(out["error"])[:300])
    ch = out["choices"][0]
    lp = (ch.get("logprobs") or {}).get("content")
    if not lp:
        raise RuntimeError("no logprobs in the response")
    return {"text": ch["message"].get("content") or "", "finish_reason": ch.get("finish_reason"),
            "tokens": [t["token"] for t in lp],
            "token_nbytes": [len(t["bytes"]) if t.get("bytes") is not None else len(t["token"].encode("utf-8"))
                             for t in lp],
            "token_ids": None,
            "logprobs": [[[None, x["logprob"], rank, x["token"]] for rank, x in enumerate(t.get("top_logprobs") or [], 1)]
                         for t in lp],
            "usage": out.get("usage"), "provider": out.get("provider"), "model": out.get("model"), "id": out.get("id")}


def generate_missing(cfg: dict, todo: pd.DataFrame, reqs: dict, run_id: str, api_key: str):
    """Call the API for every missing request, in parallel; save each answer as soon as it arrives."""
    def one(r):
        for attempt in range(cfg["retries"] + 1):
            try:
                resp = call(cfg, reqs[r.key], api_key)
                llm.save_response({"key": r.key, "input_id": r.input_id, "prompt_id": r.prompt_id,
                                   "prompt_version": r.prompt_version, "prompt_sha256": r.prompt_sha256,
                                   "request": reqs[r.key], "response": resp, "run_id": run_id})
                return resp.get("usage") or {}, None
            except (OSError, RuntimeError, KeyError, ValueError) as e:   # OSError: URL, HTTP, timeout, reset
                err = e.read().decode("utf-8", "replace")[:200] if isinstance(e, urllib.error.HTTPError) else str(e)[:200]
                if attempt == cfg["retries"]:
                    return None, f"{r.input_id}: {err}"
                time.sleep(2 ** attempt)

    done, cost, errors = 0, 0.0, []
    with cf.ThreadPoolExecutor(cfg["workers"]) as ex:
        for usage, err in ex.map(one, todo.itertuples(index=False)):
            done += 1
            if err:
                errors.append(err)
            else:
                cost += usage.get("cost") or 0.0
            if done % 200 == 0 or done == len(todo):
                print(f"  {done:,} of {len(todo):,} done; {len(errors)} failed; cost so far ${cost:.4f}", flush=True)
    return len(todo) - len(errors), cost, errors


def evidence_first(text: str, schema: dict) -> bool | None:
    """True if every <field>_quote (or clues) is written before its answer field."""
    fields = list(llm.enum_fields(schema))
    pairs = [(f"{f}_quote", f) for f in fields if f"{f}_quote" in schema["properties"]]
    if "clues" in schema["properties"]:
        pairs += [("clues", f) for f in fields]
    if not pairs:
        return None
    pos = lambda k: text.find(f'"{k}"')  # noqa: E731
    return all(0 <= pos(q) < pos(a) for q, a in pairs)


def collect(rows: pd.DataFrame, inputs: pd.DataFrame) -> pd.DataFrame:
    text = inputs.set_index("input_id").text
    out = []
    for r in rows.itertuples(index=False):
        rec = llm.load_response(r.key)
        resp, schema = rec["response"], rec["request"]["response_format"]["json_schema"]["schema"]
        row = {"input_id": r.input_id, "kind": r.kind, "key": r.key, "prompt_id": r.prompt_id,
               "prompt_version": r.prompt_version, "prompt_sha256": r.prompt_sha256, "run_id": rec["run_id"],
               "backend": rec["request"]["backend"], "model": resp.get("model"), "provider": resp.get("provider"),
               "evidence_first": evidence_first(resp["text"], schema)}
        row.update(llm.parse_response(resp, schema, decode=None))
        for f in llm.enum_fields(schema):
            q = row.get(f"{f}_evidence")
            row[f"{f}_evidence_in_text"] = (" ".join(q.split()) in " ".join(text[r.input_id].split())) if q else None
        out.append(row)
    return pd.DataFrame(out)


def main(argv):
    arm = argv[argv.index("--arm") + 1] if "--arm" in argv else "history"
    f_inputs, f_requests, f_answers = ARMS[arm]
    cfg = load_config()
    inputs = pd.read_parquet(llm.LLM_DATA / f_inputs)
    rows, reqs = build_requests(cfg, inputs)
    rows["saved"] = [llm.response_path(k).exists() for k in rows.key]
    rows.drop(columns="saved").to_parquet(llm.LLM_DATA / f_requests.replace(".parquet", "_openrouter.parquet"), index=False)

    print(f"Backend {cfg['backend']}: model {cfg['model']}, provider {cfg['provider']['only']}, "
          f"reasoning {cfg['reasoning']}, temperature {cfg['sampling']['temperature']}")
    for (k, pid, ver), x in rows.groupby(["kind", "prompt_id", "prompt_version"]):
        print(f"  {k:6s} prompt {pid} {ver}: {len(x):,} requests, {int(x.saved.sum()):,} saved, "
              f"{int((~x.saved).sum()):,} missing; about {x.n_chars.sum() / 4 / 1e6:.2f}M input tokens (chars / 4)")
    todo = rows[~rows.saved].sort_values("key")
    if "--limit" in argv:
        todo = todo.head(int(argv[argv.index("--limit") + 1]))
    if "--dry-run" in argv:
        return 0
    if len(todo):
        api_key = os.environ.get(cfg["api_key_env"])
        if not api_key:
            print(f"{len(todo):,} responses are missing and {cfg['api_key_env']} is not set.")
            return 2
        run_id = "openrouter-" + dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        t0 = time.time()
        n, cost, errors = generate_missing(cfg, todo, reqs, run_id, api_key)
        d = llm.LLM_DATA / "runs"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{run_id}.json").write_text(json.dumps(
            {"run_id": run_id, "generated": n, "failed": len(errors), "errors": errors[:50], "cost_usd": cost,
             "seconds": round(time.time() - t0), "config": cfg}, indent=1), encoding="utf-8")
        print(f"run {run_id}: {n:,} saved, {len(errors)} failed, cost ${cost:.4f}, {time.time() - t0:.0f} s")
        for e in errors[:5]:
            print("   ", e)
        rows["saved"] = [llm.response_path(k).exists() for k in rows.key]
    if not rows.saved.all():
        print(f"{int((~rows.saved).sum()):,} responses still missing; {f_answers} not written (rerun to retry)")
        return 2
    ans = collect(rows, inputs)
    ans.to_parquet(llm.LLM_DATA / f_answers, index=False)
    print(f"{f_answers}: {len(ans):,} rows; JSON parsed {ans.json_ok.mean():.1%}; "
          f"evidence before answers {ans.evidence_first.dropna().astype(bool).mean():.1%}; finish 'length' {(ans.finish_reason == 'length').mean():.1%}")
    for f in sorted({c[:-len('_covered')] for c in ans.columns if c.endswith('_covered')}):
        print(f"  {f}: answered {ans[f].notna().mean():.1%}, probability covered {ans[f + '_covered'].mean():.1%}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
