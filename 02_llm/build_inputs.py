"""Build the deduplicated LLM inputs: every listed item on every date (oldest, middle, newest).

Items (paper Table 4), from the snapshot item lists via items.all_item_lists, which reads the
item-list columns only (never the label column):
  fix     one per (validated fix commit, date): the commit message, then each bug report it
          fixes (title and description as on the date), then the comments of those reports
          written before the date, oldest first. Reports created on or after the date are
          left out.
  commit  one per recent commit: its message.
Only text from before each date is used (the listed commits are all older than the date).

Masking: git-svn-id lines are removed; issue keys (the project's own, two misspellings of
them seen in the text, and other Apache JIRA keys) become ISSUE-1, ISSUE-2, ... in order of
first appearance within the input.
Truncation: the text is cut at the token cap (llm_config.json, 6,000 Qwen3 tokens, pinned
tokenizer), with a marker line. Because of the order above, the message, titles and
descriptions come first and comments are added oldest first until the cap.
Inputs with identical text become one input (one LLM call).

Output (git-ignored):
  data/llm/inputs.parquet     one row per unique input: input_id, kind, text, n_tokens,
                              n_tokens_full, truncated, n_comments
  data/llm/input_map.parquet  one row per listed item: project, date, group_name, group, path,
                              file_id, kind, commit_id, linked (commit has an issue link), input_id
Usage: .venv/Scripts/python.exe 02_llm/build_inputs.py [--pilot] [project ...]
       (default since methodology-v2: the 12 method projects; --pilot: manifoldcf and cayenne)
"""
import re
import sys
from collections import Counter

import pandas as pd

import llm
from items import Texts, all_item_lists
from dev_data import METHOD_PROJECTS, PROJECTS  # noqa: E402  (on sys.path via items)

SVN_LINE = re.compile(r"(?m)^[ \t]*git-svn-id:.*(?:\n|$)")
# methodology-v2 (change M11, weak point B7): the draft masked only the pilot's keys (CAY-, CONNECTORS-)
# and four others, so on the 12 projects keys such as MATH-123 would reach the LLM and name the project.
# Keys are now masked for every JIRA prefix in this list, plus every prefix found in the issues export
# (the study projects' own keys). A generic [A-Z]+-\d+ pattern is NOT used: it would also mask UTF-8,
# ORA-01754, LICENSE-2.0 and similar (test_inputs.py). The new projects' keys are matched in upper case
# only, so "commons-math-2.0.jar" stays as it is.
KNOWN_PREFIXES = [
    "CONNECTOR", "CONNECOTRS", "DERBY", "HTTPCLIENT", "SOLR", "JCR",                       # draft list
    "IVY", "MATH", "WSS", "CONFIGURATION", "VFS", "OPENNLP", "COMPRESS", "PARQUET", "GIRAPH", "JCS",
    "NET", "SANTUARIO",                                                                    # 12 method projects
    "WSS4J",                                     # misspelling of WSS- seen in a wss4j commit message ("WSS4J-126")
    "BCEL", "COLLECTIONS", "IO", "GORA", "SCXML", "VALIDATOR", "DIGESTER",                 # other hand-labelled
    "LANG", "CODEC", "BEANUTILS", "LOGGING", "DBCP", "POOL", "CLI", "JEXL", "CSV", "TEXT", "FILEUPLOAD",
    "HADOOP", "HDFS", "MAPREDUCE", "YARN", "HIVE", "HBASE", "ZOOKEEPER", "AVRO", "THRIFT", "ARROW", "SPARK",
    "LUCENE", "TIKA", "NUTCH", "PDFBOX", "AXIS2", "AXIOM", "WSCOMMONS", "RAMPART", "CXF", "XERCESJ",
    "XALANJ", "XMLBEANS", "ANT", "MAVEN", "SUREFIRE", "LOG4J2", "JDK"]


def _export_prefixes():
    f = llm.REPO / "data" / "export" / "issues.parquet"
    if not f.exists():
        return set()
    ext = pd.read_parquet(f, columns=["external_id"]).external_id.dropna().astype(str)
    return set(ext.str.extract(r"^([A-Z][A-Z0-9]+)-\d+$")[0].dropna())


def key_pattern(extra=()) -> re.Pattern:
    prefixes = sorted(set(KNOWN_PREFIXES) | set(extra), key=lambda s: (-len(s), s))
    return re.compile(r"\b(?:(?i:cay|connectors)-\d+"                 # pilot keys, any case (draft rule)
                      r"|(?:" + "|".join(map(re.escape, prefixes)) + r")-\d+)\b")


ISSUE_KEY = key_pattern(_export_prefixes())
CUT_MARK = "\n[... cut at the length limit]"


def mask(text: str) -> str:
    """Remove git-svn-id lines; replace issue keys by ISSUE-n in order of first appearance."""
    text = SVN_LINE.sub("", text.replace("\r\n", "\n"))
    ids = {}

    def repl(m):
        k = m.group(0).upper()
        if k not in ids:
            ids[k] = f"ISSUE-{len(ids) + 1}"
        return ids[k]
    return ISSUE_KEY.sub(repl, text).strip()


def fix_text(parts: dict) -> str:
    out = ["Commit message:", parts["message"] or "(empty)"]
    for key, title, desc in parts["reports"]:
        out += ["", f"Bug report {key}", f"Title: {title}", "Description:", desc or "(empty)"]
    if parts["reports"]:
        out += ["", "Comments, oldest first:" + ("" if parts["comments"] else " none")]
        for i, (key, c) in enumerate(parts["comments"], 1):
            out += [f"[Comment {i} on {key}]", c]
    return "\n".join(out)


def commit_text(message: str) -> str:
    return "Commit message:\n" + (message or "(empty)")


def cut(text: str, tok, cap: int):
    """(text cut to at most `cap` tokens with a marker line, tokens before the cut, cut?)"""
    enc = tok.encode(text, add_special_tokens=False)
    n_full = len(enc.ids)
    if n_full <= cap:
        return text, n_full, False
    keep = cap - len(tok.encode(CUT_MARK, add_special_tokens=False).ids)
    while True:                       # re-encoding can merge across the cut: shrink until it fits
        out = text[:enc.offsets[keep][0]].rstrip() + CUT_MARK
        if len(tok.encode(out, add_special_tokens=False).ids) <= cap:
            return out, n_full, True
        keep -= 8


def main():
    cfg = llm.load_config()
    tok = llm.load_tokenizer(cfg)
    cap = cfg["input_cap_tokens"]
    T = Texts()
    names = [a for a in sys.argv[1:] if not a.startswith("--")]
    projects = names or (PROJECTS if "--pilot" in sys.argv else METHOD_PROJECTS)
    items = pd.concat([all_item_lists(p) for p in projects], ignore_index=True)
    items["linked"] = [T.commit_item(c)[1] if k == "commit" else True
                       for k, c in zip(items.kind, items.commit_id)]

    # text per unique item: (fix commit, date) or commit
    item_key = [(k, c, d if k == "fix" else None) for k, c, d in zip(items.kind, items.commit_id, items.date)]
    items["item_key"] = item_key
    texts, n_comments = {}, {}
    for key in dict.fromkeys(item_key):
        k, c, d = key
        if k == "fix":
            parts = T.fix_parts(c, d)
            texts[key], n_comments[key] = mask(fix_text(parts)), len(parts["comments"])
        else:
            texts[key], n_comments[key] = mask(commit_text(T.commit_item(c)[0])), 0

    # unique inputs: identical text (and kind) -> one input
    rows, input_of = {}, {}
    for key, text in texts.items():
        iid = llm.sha256(key[0] + "\n" + text)[:16]
        input_of[key] = iid
        if iid not in rows:
            short, n_full, was_cut = cut(text, tok, cap)
            rows[iid] = dict(input_id=iid, kind=key[0], text=short,
                             n_tokens=len(tok.encode(short, add_special_tokens=False).ids),
                             n_tokens_full=n_full, truncated=was_cut, n_comments=n_comments[key])
    inputs = pd.DataFrame(rows.values()).sort_values(["kind", "input_id"]).reset_index(drop=True)
    items["input_id"] = items.item_key.map(input_of)
    imap = items.drop(columns="item_key").sort_values(["project", "date", "path", "kind", "commit_id"])
    assert inputs.n_tokens.max() <= cap and imap.input_id.notna().all()

    llm.LLM_DATA.mkdir(parents=True, exist_ok=True)
    inputs.to_parquet(llm.LLM_DATA / "inputs.parquet", index=False)
    imap.to_parquet(llm.LLM_DATA / "input_map.parquet", index=False)

    # ---- report
    print("Listed items -> unique items -> unique inputs, per project, kind and date group:")
    rep = []
    for (p, k, g), x in imap.groupby(["project", "kind", "group_name"]):
        uk = x.drop_duplicates(["commit_id", "date"] if k == "fix" else ["commit_id"])
        rep.append({"project": p, "kind": k, "dates": g, "n_dates": x.date.nunique(), "listed": len(x),
                    "unique_items": len(uk), "unique_inputs": x.input_id.nunique()})
    rep = pd.DataFrame(rep)
    print(rep.to_string(index=False))
    tot = imap.groupby("kind").agg(listed=("input_id", "size"), unique_inputs=("input_id", "nunique"))
    print(f"\nAll projects and dates: {len(imap):,} listed items -> {len(inputs):,} unique inputs "
          f"({', '.join(f'{k} {v:,}' for k, v in tot.unique_inputs.items())})")
    print("\nTokens per input (pinned Qwen3 tokenizer; the system prompt is not counted):")
    for k, x in inputs.groupby("kind"):
        print(f"  {k:6s} n={len(x):,}  median {x.n_tokens.median():.0f}  p95 {x.n_tokens.quantile(.95):.0f}  "
              f"max {x.n_tokens.max():,}  cut at {cap:,}: {int(x.truncated.sum()):,} "
              f"(longest before the cut {x.n_tokens_full.max():,})  total {x.n_tokens.sum():,}")
    left = Counter(m.group(1) for t in inputs.text for m in re.finditer(r"\b([A-Z][A-Z0-9]+)-\d+\b", t)
                   if m.group(1) != "ISSUE")
    print("\nKey-like tokens left after masking (prefix: count):", dict(left.most_common(15)))
    print(f"git-svn-id lines left: {int(inputs.text.str.contains('git-svn-id:').sum())}")


if __name__ == "__main__":
    main()
