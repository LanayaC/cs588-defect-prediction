"""Keyword versions of the six facts, on the same input text the LLM reads (for the comparison).

Per input in data/llm/inputs.parquet (every date), with stack-trace frames removed first
(keyword_counts.FRAMES). Patterns are the ones checked in keyword_counts.py:
  fix inputs
    kw_high_risk_kind   fact 1, label-1 pattern: concurrency / boundary / resource (no bare
                        "thread", no null pointer)
    kw_cause_unclear    fact 2, label-3 pattern
    kw_partial_fix      fact 3, label-2 pattern
  commit inputs
    kw_fixlike          fact 4 is kw_fixlike on a commit with no issue link
                        (input_map.linked); fix-like words of 01_data/eda/05_text_eda.py
    kw_workaround       fact 5, label-2 or label-4 pattern (workaround, temporary, hack,
                        TODO, FIXME, ...)
    revert              fact 6, REVERT below; reverts come from this regex in both versions
A fact that does not apply to the input kind is left empty.

Output (git-ignored): data/llm/keyword_facts.parquet
Usage: .venv/Scripts/python.exe 02_llm/keyword_facts.py
"""
import re

import pandas as pd

import llm
from keyword_counts import FIXLIKE, FRAMES, LABELS

PATTERN = {key: re.compile(p, re.I) for key, _, _, p, _ in LABELS}
ISSUE = r"ISSUE-\d+"
REVERT_VERB = r"(?:revert(?:s|ed|ing)?|undo(?:ing)?|undid|roll(?:ed|ing)?\s+back|back(?:ed|ing)?\s+out)"
REVERT = re.compile(
    # message (or a line of it) starts with a revert verb, after an optional issue key
    rf"^[ \t]*(?:{ISSUE}[ \t]*[:,-]?[ \t]*)?{REVERT_VERB}\b(?![ \t]*/[ \t]*redo)"
    r"|\bthis reverts commit\b"
    # revert verb + a revision, issue key, hash, or the word change / commit / patch
    rf"|\b{REVERT_VERB}\s+(?:(?:the|all|last|previous|recent|my|these|those|this|that|some)\s+){{0,3}}"
    rf"(?:r\d{{4,}}\b|{ISSUE}\b|[0-9a-f]{{7,40}}\b|changes?\b|commits?\b|patch(?:es)?\b)"
    r"|\b(?:changes?|commits?|patch(?:es)?)\s+(?:are|were|was|is|has been|have been)\s+"
    r"(?:rolled back|reverted|backed out|undone)\b",
    re.I | re.M)

FACTS = {   # column -> (input kind, pattern(s))
    "kw_high_risk_kind": ("fix", [PATTERN["L1"]]),
    "kw_cause_unclear": ("fix", [PATTERN["L3"]]),
    "kw_partial_fix": ("fix", [PATTERN["L2"]]),
    "kw_fixlike": ("commit", [FIXLIKE]),
    "kw_workaround": ("commit", [PATTERN["L2"], PATTERN["L4"]]),
    "revert": ("commit", [REVERT]),
}


def keyword_facts(inputs: pd.DataFrame) -> pd.DataFrame:
    clean = inputs.text.map(lambda s: FRAMES.sub("", s))
    out = inputs[["input_id", "kind"]].copy()
    for col, (kind, pats) in FACTS.items():
        hit = clean.map(lambda s: any(p.search(s) for p in pats))
        out[col] = hit.where(inputs.kind == kind).astype("boolean")
    return out


def main():
    inputs = pd.read_parquet(llm.LLM_DATA / "inputs.parquet")
    imap = pd.read_parquet(llm.LLM_DATA / "input_map.parquet")
    kf = keyword_facts(inputs)
    kf.to_parquet(llm.LLM_DATA / "keyword_facts.parquet", index=False)

    print("Inputs matching each keyword fact (all dates; text only, no outcome labels):")
    for col, (kind, _) in FACTS.items():
        x = kf.loc[kf.kind == kind, col]
        print(f"  {col:18s} {kind:6s} {int(x.sum()):5,} of {len(x):,} ({x.mean():.1%})")
    c = imap[imap.kind == "commit"].drop_duplicates(["project", "commit_id"]).merge(kf, on="input_id")
    c["kw_unlinked_fix"] = c.kw_fixlike & ~c.linked
    print("\nFact 4, keyword version (fix-like and no issue link), per unique recent commit:")
    for p, x in c.groupby("project"):
        print(f"  {p:10s} {int(x.kw_unlinked_fix.sum()):4,} of {len(x):,} ({x.kw_unlinked_fix.mean():.1%})")


if __name__ == "__main__":
    main()
