"""Keyword frequency of the proposed LLM labels, to decide which labels to keep.

Items (oldest and middle dates only; the newest 3 dates are never read), see items.py:
  fix items     unique (validated fix commit, date): commit message + linked issue title,
                description and comments as on the date
  commit items  unique commits among the last 10 commits in the 12 months before a date
For each label: matching items and % per project and item type, the most frequent matched
terms, and random examples to judge the keywords.

Matching is case-insensitive. Stack-trace frames ("at pkg.Class.method(File.java:12)",
anywhere in the text) are removed first, because almost every Java stack trace contains
"Thread". Labels 4-5 look at the commit message only; label 6 applies to commit items only
(fix items are validated fixes with an issue link by definition) and reuses the fix-like
regex of 05_text_eda.py. Extra rows: label 1 split into its three parts, null pointer
(not part of label 1, shown for reference), and label 2 on the commit message only.
Label 1 leaves out the bare words thread/threads/threaded/threading (log-line thread names);
compounds such as thread-safe and multi-threaded still count. Null pointers were taken out
of label 1 (fact 1) on 2026-12-13.

Output (git-ignored): outputs/02_llm/keyword_counts.csv, keyword_terms.csv, keyword_examples.csv
Usage: .venv/Scripts/python.exe 02_llm/keyword_counts.py
"""
import re
from collections import Counter

import numpy as np
import pandas as pd

from items import EXPORT, REPO, Texts, dev_item_lists
from dev_data import PROJECTS  # noqa: E402  (on sys.path via items)
import seeds  # noqa: E402  (repo root, on sys.path via dev_data)

OUT = REPO / "outputs" / "02_llm"
N_EXAMPLES = 3          # printed per label
N_SAVED = 25            # saved per label x project x item type
# stack-trace frames anywhere in the text (also "[java] at ..." Ant output and flattened traces)
FRAMES = re.compile(r"\bat\s+[\w$.<>/]+\((?:[\w$.-]+\.(?:java|scala|groovy|kt)(?::\d+)?|Native Method|Unknown Source)\)"
                    r"|\.\.\. \d+ (?:more|common frames omitted)|Exception in thread \"[^\"\n]*\"")
FIXLIKE = re.compile(r"\b(?:fix(?:e[sd])?|bug|npe|nullpointer|exception|crash|broken|wrong|error)\b", re.I)
A = "['’]"         # straight or typographic apostrophe

L1_PARTS = {   # label 1 is the union of these; each is also reported as a breakdown row
    # no bare thread/threads/threaded/threading: ManifoldCF logs name the thread on every line
    # ("(Worker thread '8') - Error tossed"), so pasted logs matched without being about threads
    "L1a": ("concurrency", r"multi[- ]?thread|thread[- ]?safe|\bdeadlock|\blivelock|\brace\b"
                           r"|\bracy\b|\bsynchroni[sz]|\bconcurren"),
    "L1b": ("boundary", r"off[- ]by[- ]one|overflow|IndexOutOfBounds|out of bounds"),
    "L1c": ("resource", r"\bleak|not closed|never closed|unclosed|too many open files|OutOfMemory|out of memory"),
}
NULL_POINTER = r"\bNPE\b|null ?pointer"   # not part of label 1; reported for reference
L2_PATTERN = (r"work-?around|\btemporar(?:y|ily)\b|partial(?:ly)? fix|fix(?:es|ed)? partially|\bfollow[- ]?up\b"
              r"|\bfor now\b|\bhack|\bstop-?gap|\bband-?aid|\binterim\b")

# key, name, scope ("text" = whole item, "message" = commit message only), pattern, main label?
LABELS = [
    ("L1", "Concurrency / boundary / resource bug", "text", "|".join(p for _, p in L1_PARTS.values()), True),
    *[(k, f"  of which {name}", "text", p, False) for k, (name, p) in L1_PARTS.items()],
    ("L1d", "  null pointer (not part of label 1)", "text", NULL_POINTER, False),
    ("L2", "Partial / temporary / workaround fix", "text", L2_PATTERN, True),
    ("L2m", "  same, commit message only", "message", L2_PATTERN, False),
    ("L3", "Unclear cause / intermittent / can't reproduce", "text",
     rf"can(?:no|{A}|not )t reproduce|could(?:n{A}t| not) reproduce|unable to reproduce|not reproducible"
     rf"|\bintermittent|\bflak(?:y|ey|iness)\b|\bsometimes\b|\brandom(?:ly)?\b|\bsporadic|\boccasional(?:ly)?\b"
     rf"|not sure why|no idea why|don{A}t know why", True),
    ("L4", "Self-admitted shortcut (commit message)", "message",
     r"\bTODO\b|\bFIXME\b|\bXXX\b|\bhack|quick (?:and|&|n'?) dirty|clean ?up later|\bkludge", True),
    ("L5", "Revert (commit message)", "message",
     r"\brevert(?:s|ed|ing)?\b|this reverts commit", True),
    ("L6", "Fix-like commit, no issue link", "unlinked", FIXLIKE.pattern, True),
]
MAIN = [k for k, *_, main in LABELS if main]
KIND_NAME = {"fix": "past-fix items", "commit": "commit messages"}


def build_items(T: Texts, project: str) -> pd.DataFrame:
    fix, rec = dev_item_lists(project)
    missing = (set(fix.commit_id) | set(rec.commit_id)) - set(T.commits.index)
    assert not missing, f"{len(missing)} listed commits not in commits.parquet"
    rows = []
    for cid, d in fix.drop_duplicates()[["commit_id", "date"]].itertuples(index=False):
        msg, issue_text = T.fix_item(cid, d)
        rows.append(dict(project=project, kind="fix", commit_id=cid, date=d,
                         message=msg, text=msg + issue_text, linked=True))
    for cid in rec.commit_id.unique():
        msg, linked = T.commit_item(cid)
        rows.append(dict(project=project, kind="commit", commit_id=cid, date=pd.NaT,
                         message=msg, text=msg, linked=linked))
    out = pd.DataFrame(rows)
    n_fix = int((out.kind == "fix").sum())
    print(f"{project}: {len(fix):,} past-fix items as listed -> {n_fix:,} unique (fix, date); "
          f"{len(rec):,} commit items as listed -> {len(out) - n_fix:,} unique commits")
    return out


def snippet(text: str, rx: re.Pattern, width=140) -> str:
    m = rx.search(text)
    if not m:
        return re.sub(r"\s+", " ", text)[: 2 * width]
    a, b = max(0, m.start() - width), min(len(text), m.end() + width)
    s = text[a:m.start()] + "[[" + m.group(0) + "]]" + text[m.end():b]
    return ("..." if a else "") + re.sub(r"\s+", " ", s).strip() + ("..." if b < len(text) else "")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    T = Texts()
    items = pd.concat([build_items(T, p) for p in PROJECTS], ignore_index=True)
    items["text_c"] = items.text.map(lambda s: FRAMES.sub("", s))
    items["msg_c"] = items.message.map(lambda s: FRAMES.sub("", s))
    ext = pd.read_parquet(EXPORT / "issues.parquet").set_index("issue_id").external_id
    items["label_id"] = [
        (f"{'/'.join(ext.get(i, '?') for i in T.commits.at[c, 'fixed_issue_ids'])} "
         f"fix {T.commits.at[c, 'hash'][:8]} as of {d.date()}") if k == "fix" else f"commit {T.commits.at[c, 'hash'][:8]}"
        for k, c, d in zip(items.kind, items.commit_id, items.date)]

    rng = np.random.default_rng(seeds.KEYWORD_EXAMPLES)
    N = items.groupby(["project", "kind"]).size()
    colname = {(p, k): f"{p} {KIND_NAME[k]} (n={N[(p, k)]:,})" for p in PROJECTS for k in ("fix", "commit")}
    table, terms_out, examples_out = [], [], []
    print("\nPatterns (case-insensitive):")
    for key, name, scope, pattern, _ in LABELS:
        rx = re.compile(pattern, re.I)
        name = name.strip()
        print(f"  {key} {name}: {pattern}")
        src = items.text_c if scope == "text" else items.msg_c
        found = src.map(lambda s: rx.search(s) is not None).astype(bool)
        if scope == "unlinked":
            applies = items.kind == "commit"
            hit = applies & ~items.linked.astype(bool) & found
        else:
            applies = pd.Series(True, index=items.index)
            hit = found
        items[key] = hit

        row = {"label": f"{key} {name}"}
        for (p, k), col in colname.items():
            sel = (items.project == p) & (items.kind == k)
            if not applies[sel].any():
                row[col] = "-"
            else:
                n = int(hit[sel].sum())
                row[col] = f"{n:,} ({n / N[(p, k)]:.1%})"
        table.append(row)

        cnt = Counter()
        for s in src[hit]:
            cnt.update({m.group(0).lower() for m in rx.finditer(s)})
        terms_out += [{"label": key, "term": t, "items": n} for t, n in cnt.most_common()]
        for (p, k), g in items[hit].groupby(["project", "kind"]):
            pick = g.sample(min(N_SAVED, len(g)), random_state=seeds.KEYWORD_EXAMPLES)
            examples_out += [{"label": key, "project": p, "kind": k, "item": i, "snippet": snippet(s, rx)}
                             for i, s in zip(pick.label_id, src[pick.index])]
        items.loc[hit, f"{key}_snip"] = [snippet(s, rx) for s in src[hit]]
        items.loc[hit, f"{key}_terms"] = [", ".join(sorted({m.group(0).lower() for m in rx.finditer(s)}))
                                          for s in src[hit]]

    # sensitivity checks
    rx1 = re.compile(LABELS[0][3], re.I)     # label 1, full pattern
    with_frames = items.text.map(lambda s: rx1.search(s) is not None)
    print(f"\nL1 if stack-trace frames were kept: {int(with_frames.sum()):,} items instead of {int(items.L1.sum()):,}")
    rx_thread = re.compile(r"\bthread(?:s|ed|ing)?\b|" + LABELS[0][3], re.I)
    with_thread = items.text_c.map(lambda s: rx_thread.search(s) is not None)
    print(f"L1 if bare thread/threads/threaded/threading were kept: {int(with_thread.sum()):,} items "
          f"instead of {int(items.L1.sum()):,}")

    fx = items[items.kind == "fix"]
    print("\nPast-fix items counted per unique fix commit (any date) instead of per (fix, date):")
    for p in PROJECTS:
        g = fx[fx.project == p].groupby("commit_id")[[k for k in MAIN if k != "L6"]].any()
        print(f"  {p} ({len(g):,} fix commits): " + ", ".join(f"{k} {g[k].mean():.1%}" for k in g.columns))

    print("\nMost frequent matched terms (items containing the term; all projects and item types):")
    terms = pd.DataFrame(terms_out)
    for key in MAIN:
        t = terms[terms.label == key].head(8)
        print(f"  {key}: " + ", ".join(f"{a} {b:,}" for a, b in zip(t.term, t["items"])))

    print(f"\n{N_EXAMPLES} random matching examples per label (seed {seeds.KEYWORD_EXAMPLES}; "
          f"[[...]] = first match):")
    for key, name, *_, main in LABELS:
        if not main:
            continue
        hits = items.index[items[key]]
        print(f"\n  {key} {name}")
        for i in rng.choice(hits, size=min(N_EXAMPLES, len(hits)), replace=False):
            r = items.loc[i]
            print(f"   - {r.project}, {KIND_NAME[r.kind][:-1]}: {r.label_id} | terms: {r[f'{key}_terms']}")
            print(f"     {r[f'{key}_snip']}")

    out = pd.DataFrame(table).set_index("label")
    out.to_csv(OUT / "keyword_counts.csv")
    terms.to_csv(OUT / "keyword_terms.csv", index=False)
    pd.DataFrame(examples_out).to_csv(OUT / "keyword_examples.csv", index=False)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_colwidth", 60)
    print("\nMatching items, count (% of items), oldest + middle dates:")
    print(out.to_string())


if __name__ == "__main__":
    main()
