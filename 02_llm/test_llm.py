"""Checks for the LLM runner: prompt versions, request keys, the response cache, and reading
answer probabilities from token logprobs. No model is run.
Usage: .venv/Scripts/python.exe -m pytest 02_llm/test_llm.py -q
"""
import copy
import math

import pandas as pd
import pytest

import llm
import run_qwen


def test_prompts_match_their_recorded_versions():
    for pid in llm.KIND_PROMPT.values():
        p = llm.load_prompt(pid)                   # raises if the text changed without a new version
        assert p["version"] and len(p["sha256"]) == 64


def test_prompt_hash_ignores_crlf_checkout(tmp_path, monkeypatch):
    for f in ("fix_item.txt", "fix_item.schema.json"):
        (tmp_path / f).write_bytes((llm.PROMPTS / f).read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    monkeypatch.setattr(llm, "PROMPTS", tmp_path)
    crlf = llm.prompt_hash("fix_item")
    monkeypatch.undo()
    assert crlf == llm.prompt_hash("fix_item")


def fake_request(text="hello", temperature=0.0):
    cfg = llm.load_config()
    cfg["sampling"]["temperature"] = temperature
    p = llm.load_prompt("commit_message")
    return llm.make_request(cfg, p, "{{ messages[0].content }}|{{ messages[1].content }}", text)


def test_request_key_changes_with_any_input():
    k = llm.request_key(fake_request())
    assert k == llm.request_key(fake_request())
    assert k != llm.request_key(fake_request(text="hello!"))
    assert k != llm.request_key(fake_request(temperature=0.1))


class FakeTok:
    def encode(self, s, add_special_tokens=False):
        return type("E", (), {"ids": list(range(len(s)))})()


def test_cache_calls_the_model_only_for_unsaved_keys(tmp_path, monkeypatch):
    monkeypatch.setattr(llm, "RESPONSES", tmp_path)
    reqs = {}
    rows = []
    for i, t in enumerate(["a", "b", "c"]):
        r = fake_request(t)
        k = llm.request_key(r)
        reqs[k] = r
        rows.append(dict(input_id=f"i{i}", kind="commit", key=k, prompt_id="commit_message",
                         prompt_version="v1", prompt_sha256="x"))
    rows = pd.DataFrame(rows)
    calls = []

    def generate(batch):
        calls.append(len(batch))
        return [{"text": "{}", "token_ids": [], "finish_reason": "stop", "logprobs": []} for _ in batch]
    run_qwen.generate_missing(rows, reqs, FakeTok(), generate, "run1")
    assert calls == [3] and all(llm.response_path(k).exists() for k in rows.key)
    saved = [llm.load_response(k) for k in rows.key]
    assert all(s["prompt_sha256"] == "x" and s["request"]["prompt_text"] for s in saved)
    todo = rows[[not llm.response_path(k).exists() for k in rows.key]]
    assert todo.empty                                  # a re-run has nothing to send


def response(tokens, alternatives):
    """A response in the saved format; alternatives: {position: [(token, logprob), ...]}."""
    vocab = sorted(set(tokens) | {t for alts in alternatives.values() for t, _ in alts})
    tid = {t: i for i, t in enumerate(vocab)}
    lps = [[[tid[t], lp, r + 1, t] for r, (t, lp) in enumerate(alternatives.get(i, [(tok, 0.0)]))]
           for i, tok in enumerate(tokens)]
    return {"text": "".join(tokens), "token_ids": [tid[t] for t in tokens], "logprobs": lps,
            "finish_reason": "stop"}, (lambda ids: "".join(vocab[i] for i in ids))


def test_value_probs_reads_the_answer_token_and_normalises_over_allowed_values():
    # fix_item v3: the three quotes come first, then the answers (change M11)
    toks = ['{"', 'high_risk_kind_quote', '":"', 'race condition', '","', 'cause_unclear_quote', '":"', 'no', '","',
            'partial_fix_quote', '":"', '","', 'high_risk_kind', '":"', 'yes', '","', 'cause_unclear', '":"', 'no',
            '","', 'partial_fix', '":"', 'no', '"}']
    resp, decode = response(toks, {14: [("yes", -0.2), ("no", -1.8), ("y", -5.0), ("maybe", -6.0)],
                                   18: [("no", -0.01), ("yes", -4.6)]})
    schema = llm.load_prompt("fix_item")["schema"]
    row = llm.parse_response(resp, schema, decode)
    a, b, c = math.exp(-0.2), math.exp(-5.0), math.exp(-1.8)
    assert row["json_ok"] and row["high_risk_kind"] == "yes"
    assert row["high_risk_kind_p_yes"] == pytest.approx((a + b) / (a + b + c))
    # the quote "no" of cause_unclear_quote is not mistaken for the answer
    assert row["cause_unclear_p_yes"] == pytest.approx(math.exp(-4.6) / (math.exp(-4.6) + math.exp(-0.01)))
    assert row["partial_fix"] == "no" and row["partial_fix_covered"] is False   # only "no" in its top-k
    assert row["high_risk_kind_evidence"] == "race condition"


def test_type_probabilities_over_four_values():
    toks = ['{"', 'type_quote', '":"', 'Fix', ' bug', '","', 'type', '":"', 'fix', '"}']
    resp, decode = response(toks, {8: [("fix", -0.1), ("clean", -2.5), ("behavior", -3.0), ("unc", -3.5)]})
    row = llm.parse_response(resp, llm.load_prompt("commit_message")["schema"], decode)
    z = sum(math.exp(x) for x in (-0.1, -2.5, -3.0, -3.5))
    assert row["type"] == "fix" and row["type_covered"] and row["type_evidence"] == "Fix bug"
    assert row["type_p_fix"] == pytest.approx(math.exp(-0.1) / z)
    assert row["type_p_cleanup"] == pytest.approx(math.exp(-2.5) / z)


def test_hosted_response_finds_the_answer_token_by_bytes():
    # run_openrouter.py: no token ids, only token strings and their UTF-8 byte lengths. The quote holds
    # a 2-byte character, so a character count and a byte count of the text before the answer differ.
    toks = ['{"', 'type_quote', '":"', 'Grö', 'ße fix', '","', 'type', '":"', 'fix', '"}']
    top = {8: [[None, -0.1, 1, "fix"], [None, -2.5, 2, "clean"]]}
    resp = {"text": "".join(toks), "tokens": toks, "token_ids": None,
            "token_nbytes": [len(t.encode("utf-8")) for t in toks],
            "logprobs": [top.get(i, [[None, 0.0, 1, t]]) for i, t in enumerate(toks)]}
    row = llm.parse_response(resp, llm.load_prompt("commit_message")["schema"], decode=None)
    assert row["type"] == "fix" and row["type_evidence"] == "Größe fix"
    assert row["type_p_fix"] == pytest.approx(math.exp(-0.1) / (math.exp(-0.1) + math.exp(-2.5)))


def test_truncated_json_still_gives_the_answers():
    toks = ['{"', 'type_quote', '":"', 'tidy up', '","', 'type', '":"', 'cleanup', '"']
    resp, decode = response(toks, {7: [("cleanup", -0.5), ("fix", -1.0)]})
    row = llm.parse_response(resp, llm.load_prompt("commit_message")["schema"], decode)
    assert not row["json_ok"] and row["type"] == "cleanup"


def test_draft_layout_answers_still_parse():
    """Saved draft answers (answers first, evidence object last) are still read the same way."""
    schema = {"properties": {"type": {"enum": ["fix", "behavior_change", "cleanup", "unclear"]},
                             "workaround": {"enum": ["yes", "no"]}, "evidence": {"type": "object"}}}
    toks = ['{"', 'type', '":"', 'fix', '","', 'workaround', '":"', 'no', '","', 'evidence', '":{"',
            'type', '":"', 'Fix', ' bug', '","', 'workaround', '":"', '"}}']
    resp, decode = response(toks, {3: [("fix", -0.1), ("clean", -2.5)], 7: [("no", -0.1), ("yes", -2.0)]})
    row = llm.parse_response(resp, schema, decode)
    assert row["type"] == "fix" and row["workaround"] == "no" and row["type_evidence"] == "Fix bug"
    assert row["workaround_p_yes"] == pytest.approx(math.exp(-2.0) / (math.exp(-2.0) + math.exp(-0.1)))


def test_report_answer_per_file():
    base = llm.load_prompt("report_files")["schema"]
    schema = llm.report_schema(base, 2)
    toks = ['{"', 'clues', '":"', 'NPE in Foo', '","', 'code_bug', '":"', 'yes', '","', 'F01', '":"', 'no',
            '","', 'F02', '":"', 'yes', '"}']
    resp, decode = response(toks, {7: [("yes", -0.1), ("no", -2.4)], 11: [("no", -0.3), ("yes", -1.4)]})
    row = llm.parse_response(resp, schema, decode)
    assert row["json_ok"] and row["clues"] == "NPE in Foo" and row["F02"] == "yes"
    assert row["code_bug_p_yes"] == pytest.approx(math.exp(-0.1) / (math.exp(-0.1) + math.exp(-2.4)))
    assert row["F01_p_yes"] == pytest.approx(math.exp(-1.4) / (math.exp(-1.4) + math.exp(-0.3)))


def test_config_pins_greedy_non_thinking_generation():
    cfg = llm.load_config()
    assert cfg["sampling"]["temperature"] == 0.0 and cfg["chat_template"]["enable_thinking"] is False
    assert cfg["engine"]["generation_config"] == "vllm"     # ignore the model's sampling defaults
    assert len(cfg["revision"]) == 40 and cfg["vllm_version"].count(".") == 2
    c2 = copy.deepcopy(cfg)
    assert c2 == cfg
