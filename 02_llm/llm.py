"""Shared code for the LLM step: pinned settings, versioned prompts, prompt rendering,
request keys, the response cache, and reading answers with their probabilities.

Pinned settings: 02_llm/llm_config.json (model revision, file hashes, vLLM version, engine
and sampling settings, chat template hash). Prompts: 02_llm/prompts/<id>.txt (system message)
and <id>.schema.json (JSON output schema); each has a version and a sha256 recorded in
prompts/versions.json, and loading a prompt whose text no longer matches its recorded hash
fails, so every change gets a new version.

Request key: sha256 of the canonical JSON of everything that defines one generation (model,
revision, tokenizer hash, vLLM version, engine and sampling settings, prompt id, version and
hash, schema, and the exact rendered prompt text). Each raw response is saved under its key
(data/llm/responses/<k[:2]>/<key>.json.gz); a re-run reads saved responses and calls the
model only for keys it has not seen.
"""
import functools
import gzip
import hashlib
import json
import math
import os
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
CONFIG_FILE = HERE / "llm_config.json"
PROMPTS = HERE / "prompts"
TOKENIZER_DIR = REPO / "data" / "tokenizer"
LLM_DATA = REPO / "data" / "llm"
RESPONSES = LLM_DATA / "responses"
KIND_PROMPT = {"fix": "fix_item", "commit": "commit_message", "report": "report_files"}
REPORT_FIELDS = ("clues", "code_bug")          # then F01 ... Fn (one per candidate file)


def sha256(data) -> str:
    return hashlib.sha256(data.encode("utf-8") if isinstance(data, str) else data).hexdigest()


def canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def read_text(path: Path) -> str:
    """File text with LF line endings, whatever git's checkout did."""
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def load_config() -> dict:
    return json.loads(read_text(CONFIG_FILE))


# ---------------------------------------------------------------- prompts
def prompt_content(prompt_id: str) -> dict:
    return {"system": read_text(PROMPTS / f"{prompt_id}.txt").strip(),
            "schema": json.loads(read_text(PROMPTS / f"{prompt_id}.schema.json"))}


def prompt_hash(prompt_id: str) -> str:
    return sha256(canonical(prompt_content(prompt_id)))


def load_prompt(prompt_id: str) -> dict:
    """The prompt with its version and hash; fails if the text changed without a new version."""
    rec = json.loads(read_text(PROMPTS / "versions.json"))[prompt_id]
    p = prompt_content(prompt_id)
    h = sha256(canonical(p))
    if h != rec["sha256"]:
        raise RuntimeError(f"prompt {prompt_id} changed (sha256 {h[:12]} != recorded {rec['sha256'][:12]}): "
                           "give it a new version in 02_llm/prompts/versions.json")
    return {"id": prompt_id, "version": rec["version"], "sha256": h, **p}


# ---------------------------------------------------------------- tokenizer and chat template
def check_tokenizer_files(cfg: dict) -> None:
    for f in ("tokenizer.json", "tokenizer_config.json"):
        p = TOKENIZER_DIR / f
        if not p.exists():
            raise FileNotFoundError(f"{p} missing: run `python reproduce.py --only tokenizer`")
        if sha256(p.read_bytes()) != cfg["files_sha256"][f]:
            raise RuntimeError(f"{p} is not the pinned file (sha256 differs)")


def load_tokenizer(cfg: dict):
    from tokenizers import Tokenizer
    check_tokenizer_files(cfg)
    return Tokenizer.from_file(str(TOKENIZER_DIR / "tokenizer.json"))


def chat_template(cfg: dict) -> str:
    check_tokenizer_files(cfg)
    t = json.loads((TOKENIZER_DIR / "tokenizer_config.json").read_text(encoding="utf-8"))["chat_template"]
    if sha256(t) != cfg["chat_template"]["sha256"]:
        raise RuntimeError("chat template differs from the pinned one")
    return t


@functools.lru_cache(maxsize=4)
def _compiled(template: str):
    import jinja2
    import jinja2.ext
    from jinja2.sandbox import ImmutableSandboxedEnvironment

    def raise_exception(msg):
        raise jinja2.exceptions.TemplateError(msg)

    env = ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True,
                                        extensions=[jinja2.ext.loopcontrols])
    env.globals["raise_exception"] = raise_exception
    return env.from_string(template)


def render(template: str, cfg: dict, system: str, user: str) -> str:
    """The exact prompt string, rendered like transformers' apply_chat_template."""
    ct = cfg["chat_template"]
    return _compiled(template).render(
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        add_generation_prompt=ct["add_generation_prompt"], enable_thinking=ct["enable_thinking"])


# ---------------------------------------------------------------- requests and cache
def report_schema(base: dict, n: int) -> dict:
    """The report_files schema for a report with n candidate files: clues, code_bug, F01..Fn
    (methodology-v2, change M8). The stored schema has F01..F20; fields past n are dropped."""
    keep = list(REPORT_FIELDS) + [f"F{i:02d}" for i in range(1, n + 1)]
    missing = [k for k in keep if k not in base["properties"]]
    if missing:
        raise ValueError(f"report schema has no field {missing[0]} (at most 20 candidates)")
    return {**base, "properties": {k: base["properties"][k] for k in keep}, "required": keep}


def make_request(cfg: dict, prompt: dict, template: str, text: str, schema: dict | None = None,
                 sampling: dict | None = None) -> dict:
    """Everything that defines one generation. Its sha256 (request_key) keys the cache.
    schema / sampling: per-request overrides (the report arm: schema with n files, max_tokens 400);
    without them the request is the same as before methodology-v2, so saved responses stay valid."""
    return {
        "model": cfg["model"], "revision": cfg["revision"],
        "tokenizer_sha256": cfg["files_sha256"]["tokenizer.json"],
        "vllm_version": cfg["vllm_version"], "engine": cfg["engine"], "env": cfg["env"],
        "sampling": {**cfg["sampling"], **(sampling or {})},
        "structured_outputs": {**cfg["structured_outputs"], "json": schema or prompt["schema"]},
        "prompt_id": prompt["id"], "prompt_version": prompt["version"], "prompt_sha256": prompt["sha256"],
        "prompt_text": render(template, cfg, prompt["system"], text),
    }


def request_key(req: dict) -> str:
    return sha256(canonical(req))


def response_path(key: str) -> Path:
    return RESPONSES / key[:2] / f"{key}.json.gz"


def load_response(key: str):
    p = response_path(key)
    if not p.exists():
        return None
    with gzip.open(p, "rt", encoding="utf-8") as f:
        rec = json.load(f)
    assert rec["key"] == key, f"{p} holds key {rec['key']}"
    return rec


def save_response(rec: dict) -> None:
    """Write atomically; gzip mtime 0 so the same response gives the same bytes."""
    p = response_path(rec["key"])
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    with open(tmp, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as f:
        f.write(canonical(rec))
    os.replace(tmp, p)


# ---------------------------------------------------------------- answers and confidence
def enum_fields(schema: dict) -> dict:
    """Top-level answer fields and their allowed values, e.g. {'partial_fix': ['yes', 'no']}."""
    return {k: v["enum"] for k, v in schema["properties"].items() if "enum" in v}


def value_position(text: str, field: str, values) -> tuple:
    """(char index where the field's value starts, the value) for the top-level answer.
    The draft schemas put answers before the evidence object, so the first occurrence of the field
    whose value is an allowed value is the answer. The methodology-v2 schemas put the evidence first
    under other names (<field>_quote, clues), which this pattern does not match."""
    for m in re.finditer(rf'"{re.escape(field)}"\s*:\s*"', text):
        for v in values:
            if text.startswith(v + '"', m.end()):
                return m.end(), v
    return None, None


def _token_at(resp: dict, char: int, decode):
    """Index of the generated token that covers character `char` of the response text.
    vLLM responses carry token ids (decoded with the pinned tokenizer). Hosted responses
    (run_openrouter.py) carry no ids, only each token's UTF-8 byte length, so the position is
    found in bytes; without byte lengths, in characters of the token strings."""
    if resp.get("token_ids") is not None:
        ids = resp["token_ids"]
        return next((i for i in range(len(ids)) if len(decode(ids[:i + 1])) > char), None)
    if resp.get("token_nbytes") is not None:
        target, lengths = len(resp["text"][:char].encode("utf-8")), resp["token_nbytes"]
    else:
        target, lengths = char, [len(t) for t in resp.get("tokens") or []]
    acc = 0
    for i, n in enumerate(lengths):
        acc += n
        if acc > target:
            return i
    return None


def value_probs(resp: dict, field: str, values, decode) -> dict:
    """Answer for `field` and the probability of each allowed value.

    The probability comes from the top-k logprobs at the token where the value starts:
    the mass of the candidate tokens that begin each allowed value ("yes", "y", ...), divided
    by the total over all allowed values. Tokens that begin no allowed value are ignored, so
    the result is the same whether or not the JSON grammar mask was applied before the
    logprobs were taken (masking only removes such tokens).
    `decode(ids) -> str` decodes token ids with the pinned tokenizer.
    """
    out = {"answer": None, "probs": None, "covered": False}
    char, answer = value_position(resp["text"], field, values)
    if char is None:
        return out
    pos = _token_at(resp, char, decode)
    if pos is None or pos >= len(resp["logprobs"]):
        return out
    mass = {v: 0.0 for v in values}
    for token_id, logprob, _rank, decoded in resp["logprobs"][pos]:
        s = decoded if decoded is not None else decode([token_id])
        for v in values:
            if s and ((v + '"').startswith(s) or s.startswith(v + '"')):
                mass[v] += math.exp(logprob)
    total = sum(mass.values())
    out["answer"] = answer
    if total > 0:
        out["probs"] = {v: m / total for v, m in mass.items()}
        out["covered"] = all(m > 0 for m in mass.values())
    return out


def parse_response(resp: dict, schema: dict, decode) -> dict:
    """Answers, probabilities and evidence from one raw response."""
    row = {"finish_reason": resp.get("finish_reason")}
    try:
        obj = json.loads(resp["text"])
        row["json_ok"] = True
    except json.JSONDecodeError:
        obj, row["json_ok"] = {}, False
    ev = obj.get("evidence") if isinstance(obj.get("evidence"), dict) else {}
    for field, values in enum_fields(schema).items():
        r = value_probs(resp, field, values, decode)
        row[field] = r["answer"]
        row[f"{field}_covered"] = r["covered"]
        for v in values:
            if values == ["yes", "no"] and v == "no":
                continue                                  # p(no) = 1 - p(yes)
            row[f"{field}_p_{v}"] = r["probs"][v] if r["probs"] else None
        # draft: evidence.<field>; methodology-v2: <field>_quote (history) or one `clues` (reports)
        row[f"{field}_evidence"] = ev.get(field) if field in ev else obj.get(f"{field}_quote")
    if "clues" in obj:
        row["clues"] = obj.get("clues")
    return row
