"""Checks for the LLM inputs: masking, truncation, text layout, no label read, keyword facts.
Usage: .venv/Scripts/python.exe -m pytest 02_llm/test_inputs.py -q
"""
import re

import pandas as pd
import pytest

import items
import llm
from build_inputs import CUT_MARK, commit_text, cut, fix_text, mask
from keyword_facts import FACTS, REVERT


def test_mask_removes_svn_lines_and_numbers_keys_in_order():
    text = ("CAY-12 fix, see cay-7 and CAY-12 again; DERBY-4066, CONNECOTRS-1202\n"
            "git-svn-id: https://svn.apache.org/repos/asf/cayenne/trunk@1 13f79535\n")
    assert mask(text) == "ISSUE-1 fix, see ISSUE-2 and ISSUE-1 again; ISSUE-3, ISSUE-4"


@pytest.mark.parametrize("text", ["charset=UTF-8", "ORA-01754: a table", "branches/STABLE-1.1/x",
                                  "licenses/LICENSE-2.0", "mcf-jcifs-connector-1.0.jar", "Cayenne-3.0"])
def test_mask_leaves_non_keys(text):
    assert mask(text) == text


def test_fix_text_layout_message_reports_then_comments():
    t = fix_text({"message": "msg", "reports": [("CAY-1", "t1", "d1"), ("CAY-2", "t2", "")],
                  "comments": [("CAY-2", "early"), ("CAY-1", "late")]})
    assert t.index("msg") < t.index("t1") < t.index("d1") < t.index("t2") < t.index("early") < t.index("late")
    assert "Description:\n(empty)" in t and "[Comment 1 on CAY-2]\nearly" in t


def test_fix_parts_merges_comments_of_all_issues_oldest_first():
    t = object.__new__(items.Texts)
    t.commits = pd.DataFrame({"message": ["m"], "fixed_issue_ids": [["a", "b", "late"]]}, index=["c1"])
    t.issues = {i: {"title": i, "desc": "", "external_id": i.upper(), "created_at": pd.Timestamp(ts)}
                for i, ts in [("a", "2013-01-01"), ("b", "2013-01-01"), ("late", "2014-02-01")]}
    t.events = {}
    t.comments = {"a": pd.DataFrame({"comment": ["a2"], "created_at": pd.to_datetime(["2013-03-01"])}),
                  "b": pd.DataFrame({"comment": ["b1"], "created_at": pd.to_datetime(["2013-02-01"])})}
    p = t.fix_parts("c1", pd.Timestamp("2014-01-01"))
    assert [k for k, _, _ in p["reports"]] == ["A", "B"]          # issue created after the date left out
    assert p["comments"] == [("B", "b1"), ("A", "a2")]


def test_all_item_lists_never_reads_the_label(monkeypatch):
    asked = {}

    def fake_read(path, columns=None, **kw):
        asked["columns"] = columns
        return pd.DataFrame({c: [] for c in columns})
    monkeypatch.setattr(items.pd, "read_parquet", fake_read)
    items.all_item_lists("cayenne")
    assert "label" not in asked["columns"] and asked["columns"] == items.ITEM_COLUMNS


@pytest.fixture(scope="module")
def tok():
    try:
        return llm.load_tokenizer(llm.load_config())
    except FileNotFoundError:
        pytest.skip("pinned tokenizer not downloaded (python reproduce.py --only tokenizer)")


def test_cut_keeps_the_start_and_stays_under_the_cap(tok):
    text = "Commit message:\nfirst words\n" + "word " * 5000
    out, n_full, was_cut = cut(text, tok, 1000)
    assert was_cut and n_full > 1000 and out.startswith("Commit message:\nfirst words") and out.endswith(CUT_MARK)
    assert len(tok.encode(out, add_special_tokens=False).ids) <= 1000
    assert cut("short", tok, 1000) == ("short", 1, False)


def test_keyword_patterns_do_not_match_the_layout_text():
    layout = {"fix": fix_text({"message": "", "reports": [("ISSUE-1", "", "")], "comments": [("ISSUE-1", "")]})
                     + "\nComments, oldest first: none" + CUT_MARK,
              "commit": commit_text("") + CUT_MARK}
    for col, (kind, pats) in FACTS.items():          # each fact runs on its own input kind only
        assert not any(p.search(layout[kind]) for p in pats), col


@pytest.mark.parametrize("msg,hit", [
    ("Revert ISSUE-1 changes.", True),
    ("ISSUE-1 Revert changes", True),
    ("ISSUE-1 revert r1300187", True),
    ("undoing ISSUE-1 commits", True),
    ("Undo inadvertant commit of diagnostics", True),
    ("ISSUE-1 Clean-up from issue ISSUE-2 changes are rolled back before", True),
    ("This reverts commit 1a2b3c4d5e.", True),
    ("ISSUE-1 Undo/Redo support in modeler", False),
    ("ISSUE-1 Modeler cannot undo pasting of obj (db) entity", False),
    ("ISSUE-1 Change in Preferences reverts old settings to default value", False),
    ("Commit for ISSUE-2 undid many LiveLink connector changes inadvertantly.", False),
    ("fixed excessive events added to undo list", False),
])
def test_revert_regex(msg, hit):
    assert (REVERT.search(commit_text(msg)) is not None) is hit
