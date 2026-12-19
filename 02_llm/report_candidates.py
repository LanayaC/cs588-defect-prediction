"""Candidate files for one open bug report on one date (change M8, step 1). No LLM, no file content.

Up to MAX candidates, taken in this priority order (each source adds files not yet taken):
  1. stack     project files named in a pasted stack trace (`at org.x.Y.m(Y.java:12)` -> .../org/x/Y.java),
               nearest the error first
  2. commit    files changed by earlier commits (before d) that link to the report or mention its key
               (partial fixes), newest commit first
  3. mention   class names in the text that are the name of a file on the date. A name counts if it is
               CamelCase with 2+ capitals, or written as Name.java, or part of a package path, or at least
               10 letters long (so "The", "When", "Test" do not count)
  4. search    BM25 between the report's words and the words of each path (split on / . _ - and
               camelCase), highest score first
The final list is sorted by PATH, so the LLM is not anchored by the search order. Every candidate keeps
its source flags, its BM25 score and rank, and its priority (1 = first taken); these are also the
non-LLM facts of the Phase-5 control (report_facts.py).
"""
import math
import re
from collections import Counter, defaultdict

import numpy as np

MAX = 20
FRAME = re.compile(r"\bat\s+((?:[A-Za-z_$][\w$]*\.)+)([\w$<>]+)\s*\(\s*([\w$]+)\.java(?::\d+)?\s*\)")
CLASS_TOKEN = re.compile(r"(?<![\w$])((?:[a-z_][\w]*\.)*)([A-Z][A-Za-z0-9_]*)(\.java)?\b")
CAMEL = re.compile(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|\d+")
STOP = set("""a an and are as at be been but by can could did do does for from had has have how i if in into is it
its may me might my no not of on or our should so some such than that the their them then there these they this
those to too use used using was we were what when where which while who why will with would you your java org
apache src main com net jar class file files method methods null new get set test tests issue bug error exception
patch fix fixed version see also please thanks thank attached attachment line lines code""".split())


def words(text: str) -> list:
    """Lower-case words of a text or a path, camelCase split, 3+ letters, no stop words."""
    out = []
    for tok in re.split(r"[^A-Za-z0-9]+", text or ""):
        for w in CAMEL.findall(tok):
            w = w.lower()
            if len(w) >= 3 and w not in STOP and not w.isdigit():
                out.append(w)
    return out


class DateIndex:
    """The files of one project on one date, indexed for the four sources."""

    def __init__(self, paths, file_ids):
        self.paths, self.file_ids = list(paths), list(file_ids)
        self.by_id = {f: i for i, f in enumerate(self.file_ids)}
        self.by_path = {p: i for i, p in enumerate(self.paths)}
        self.by_name, self.by_suffix = defaultdict(list), defaultdict(list)
        for i, p in enumerate(self.paths):
            segs = p.split("/")
            self.by_name[segs[-1][:-5] if segs[-1].endswith(".java") else segs[-1]].append(i)
            for j in range(len(segs)):
                self.by_suffix["/".join(segs[j:])].append(i)
        docs = [Counter(words(p)) for p in self.paths]
        self.doc_len = np.array([sum(c.values()) for c in docs], float)
        self.avg_len = self.doc_len.mean() if len(docs) else 1.0
        self.post = defaultdict(list)
        for i, c in enumerate(docs):
            for w, tf in c.items():
                self.post[w].append((i, tf))

    def bm25(self, query_words, k1=1.2, b=0.75) -> np.ndarray:
        s = np.zeros(len(self.paths))
        n = len(self.paths)
        for w in set(query_words):
            plist = self.post.get(w)
            if not plist:
                continue
            idf = math.log(1 + (n - len(plist) + 0.5) / (len(plist) + 0.5))
            for i, tf in plist:
                s[i] += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * self.doc_len[i] / self.avg_len))
        return s


def stack_files(text: str, idx: DateIndex) -> list:
    out = []
    for m in FRAME.finditer(text or ""):
        pkg = m.group(1).rstrip(".").split(".")
        cls = pkg[-1].split("$")[0] if pkg and pkg[-1][:1].isupper() else m.group(3)
        pkg = pkg[:-1] if pkg and pkg[-1][:1].isupper() else pkg
        for i in idx.by_suffix.get("/".join(pkg + [cls + ".java"]), []):
            if i not in out:
                out.append(i)
    return out


def mentioned_files(text: str, idx: DateIndex) -> list:
    out = []
    for m in CLASS_TOKEN.finditer(text or ""):
        name, pkg, dotjava = m.group(2), m.group(1), m.group(3)
        if name not in idx.by_name:
            continue
        caps = sum(ch.isupper() for ch in name)
        if not (caps >= 2 and any(ch.islower() for ch in name)) and not dotjava and not pkg and len(name) < 10:
            continue
        hits = idx.by_name[name]
        if pkg:                                        # a package path narrows it down
            narrowed = [i for i in hits if idx.paths[i].endswith(pkg.replace(".", "/") + name + ".java")]
            hits = narrowed or hits
        for i in hits:
            if i not in out:
                out.append(i)
    return out


def candidates(text: str, earlier: list, idx: DateIndex, max_n: int = MAX) -> list:
    """`earlier`: snapshot indices changed by earlier commits on this report, newest commit first.
    Returns one dict per candidate (sorted by path) with its sources and search scores."""
    stack = stack_files(text, idx)
    mention = mentioned_files(text, idx)
    score = idx.bm25(words(text))
    order = np.lexsort((np.array(idx.paths), -score))
    rank = np.empty(len(score), int)
    rank[order] = np.arange(1, len(score) + 1)
    search = [i for i in order if score[i] > 0]
    taken = []
    for src in (stack, earlier, mention, search):
        for i in src:
            if i not in taken:
                taken.append(i)
            if len(taken) >= max_n:
                break
        if len(taken) >= max_n:
            break
    out = [{"path": idx.paths[i], "file_id": idx.file_ids[i], "priority": p + 1,
            "in_stack": i in stack, "stack_depth": stack.index(i) if i in stack else -1,
            "earlier_commit": i in earlier, "mentioned": i in mention,
            "bm25_score": float(score[i]), "bm25_rank": int(rank[i]) if score[i] > 0 else 0}
           for p, i in enumerate(taken)]
    out.sort(key=lambda c: c["path"])
    for s, c in enumerate(out, 1):
        c["slot"] = s
    return out
