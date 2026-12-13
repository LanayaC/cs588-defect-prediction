"""Checks for the as-of-date item text and the keyword patterns.
Usage: .venv/Scripts/python.exe -m pytest 02_llm/test_items.py -q
"""
import re

import pandas as pd
import pytest

from items import Texts, clean_message
from keyword_counts import FRAMES, LABELS

PAT = {k: re.compile(p, re.I) for k, _, _, p, _ in LABELS}
T0 = pd.Timestamp("2014-01-01")


def fake_texts():
    t = object.__new__(Texts)
    t.issues = {"i1": {"title": "new title", "desc": "new desc"}}
    t.events = {"i1": pd.DataFrame({
        "field": ["title", "title"], "old_value": ["old title", "middle title"],
        "created_at": pd.to_datetime(["2014-02-01", "2014-03-01"])})}
    t.comments = {"i1": pd.DataFrame({
        "comment": ["first", "second", "after the date"],
        "created_at": pd.to_datetime(["2013-01-01", "2013-06-01", "2014-01-01"])})}
    return t


def test_issue_as_of_undoes_later_edits_and_drops_later_comments():
    a = fake_texts().issue_as_of("i1", T0)
    assert a["title"] == "old title"          # value before the first edit on/after the date
    assert a["desc"] == "new desc"            # never edited
    assert a["comments"] == ["first", "second"]


def test_clean_message_removes_svn_trailer():
    msg = "Fix CONNECTORS-1 race\n\ngit-svn-id: https://svn.apache.org/repos/asf/x/trunk@1 13f79535"
    assert clean_message(msg) == "Fix CONNECTORS-1 race"


def test_frames_removed_but_exception_kept():
    text = ("Caused by: java.lang.NullPointerException\n"
            "    [java] \tat java.lang.Thread.run(Thread.java:613)\n"
            "\tat org.x.Foo.bar(Native Method) ... 12 more\n"
            'Exception in thread "main" java.lang.Error')
    out = FRAMES.sub("", text)
    assert "Thread" not in out and "NullPointerException" in out


@pytest.mark.parametrize("label,text,hit", [
    ("L1", "fix race condition in the job queue", True),
    ("L1", "added a trace statement", False),
    ("L1", "IThreadContext threadContext = ...", False),
    ("L1", "NPE when the folder is empty", False),               # null pointers are not fact 1
    ("L1", "java.lang.NullPointerException at startup", False),
    ("L1", "ArrayIndexOutOfBoundsException in the parser", True),
    ("L1a", "worker threads deadlock on shutdown", True),
    ("L1a", "ERROR (Worker thread '8') - Error tossed", False),   # log-line thread name
    ("L1a", "the threads are started twice", False),
    ("L1a", "this class is not thread safe", True),
    ("L1a", "fails in a multi-threaded crawl", True),
    ("L1d", "java.lang.NullPointerException", True),
    ("L3", "I can’t reproduce this", True),
    ("L3", "Cannot reproduce on trunk", True),
    ("L4", "TODO: remove after 3.1", True),
    ("L5", "This reverts commit 1234abcd", True),
    ("L5", "revertible change", False),
])
def test_patterns(label, text, hit):
    assert (PAT[label].search(text) is not None) is hit
