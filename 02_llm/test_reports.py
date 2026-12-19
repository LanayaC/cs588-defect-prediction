"""Checks for the open-report arm (change M8) and the methodology-v2 prompt helpers, on made-up data:
open-on-date logic, candidate files (stack trace, class names, path search), file facts, the per-report
schema, and issue-key masking. No model is run, no data files are needed.
Usage: .venv/Scripts/python.exe -m pytest 02_llm/test_reports.py -q
"""
import numpy as np
import pandas as pd
import pytest

import build_inputs
import llm
import report_facts
from open_reports import IssueStates
from report_candidates import DateIndex, candidates, mentioned_files, stack_files, words

T = pd.Timestamp


# ---------------------------------------------------------------- open on date d
def states():
    issues = pd.DataFrame([
        # reopened bug: open, resolved, reopened
        dict(issue_id=1, status="Reopened", resolution="Unresolved", issue_type="Bug", created_at=T("2020-01-01"),
             external_id="MATH-1", project="p"),
        # no status event, closed today: cannot tell when it closed
        dict(issue_id=2, status="Closed", resolution="Fixed", issue_type="Bug", created_at=T("2020-01-01"),
             external_id="MATH-2", project="p"),
        # became a bug only later
        dict(issue_id=3, status="Open", resolution=None, issue_type="Bug", created_at=T("2020-01-01"),
             external_id="MATH-3", project="p"),
        # status events but no resolution event; final resolution set
        dict(issue_id=4, status="Resolved", resolution="Fixed", issue_type="Bug", created_at=T("2020-01-01"),
             external_id="MATH-4", project="p"),
        # never changed, still open
        dict(issue_id=5, status="Open", resolution="Unresolved", issue_type="Bug", created_at=T("2020-01-01"),
             external_id="MATH-5", project="p"),
    ])
    ev = pd.DataFrame([
        dict(issue_id=1, field="status", old_value="Open", new_value="Resolved", created_at=T("2020-06-01")),
        dict(issue_id=1, field="resolution", old_value=None, new_value="Fixed", created_at=T("2020-06-01")),
        dict(issue_id=1, field="status", old_value="Resolved", new_value="Reopened", created_at=T("2020-09-01")),
        dict(issue_id=1, field="resolution", old_value="Fixed", new_value=None, created_at=T("2020-09-01")),
        dict(issue_id=3, field="issuetype", old_value="Improvement", new_value="Bug", created_at=T("2020-08-01")),
        dict(issue_id=4, field="status", old_value="Open", new_value="Resolved", created_at=T("2020-08-01")),
    ])
    return IssueStates(issues, ev)


@pytest.mark.parametrize("issue,d,want", [
    (1, "2019-12-01", "not_created"),
    (1, "2020-03-01", "open"),
    (1, "2020-07-01", "closed"),
    (1, "2020-10-01", "open"),
    (1, "2020-06-01", "open"),            # a change ON d is not yet in effect (changes strictly before d)
    (2, "2020-03-01", "status_unknown"),
    (3, "2020-03-01", "not_bug"),         # the type on d, not the final type
    (3, "2020-09-01", "open"),
    (4, "2020-03-01", "open"),            # final resolution "Fixed" has no event: the status decides
    (4, "2020-09-01", "closed"),
    (5, "2020-03-01", "open"),
])
def test_open_on_date(issue, d, want):
    assert states().open_bug(issue, T(d)) == want


# ---------------------------------------------------------------- candidate files
PATHS = ["src/main/java/org/apache/commons/math/linear/RealMatrixImpl.java",
         "src/main/java/org/apache/commons/math/linear/MatrixUtils.java",
         "src/main/java/org/apache/commons/math/stat/Frequency.java",
         "src/main/java/org/apache/commons/math/util/Test.java",
         "src/main/java/org/apache/commons/math/ode/Integrator.java"]


def index():
    return DateIndex(PATHS, [f"id{i}" for i in range(len(PATHS))])


def test_words_split_camel_case_and_drop_stop_words():
    assert words("RealMatrixImpl.java") == ["real", "matrix", "impl"]
    assert words("the src/main/java path") == ["path"]


def test_stack_frames_map_to_files_inner_classes_too():
    text = ("java.lang.NullPointerException\n"
            "  at org.apache.commons.math.stat.Frequency$Counter.add(Frequency.java:88)\n"
            "  at org.apache.commons.math.linear.RealMatrixImpl.<init>(RealMatrixImpl.java:12)\n"
            "  at java.util.ArrayList.get(ArrayList.java:5)\n")
    assert stack_files(text, index()) == [2, 0]                    # nearest the error first; JDK frame ignored


def test_class_names_count_only_when_they_look_like_classes():
    idx = index()
    assert mentioned_files("MatrixUtils.inverse fails", idx) == [1]
    assert mentioned_files("This Test fails", idx) == []           # one capital, short: an English word
    assert mentioned_files("see Test.java", idx) == [3]
    assert mentioned_files("Integrator diverges", idx) == [4]      # >= 10 letters


def test_search_ranks_path_words():
    s = index().bm25(words("wrong frequency counts"))
    assert int(np.argmax(s)) == 2 and (s > 0).sum() == 1


def test_candidates_priority_cap_and_path_order():
    text = "at org.apache.commons.math.ode.Integrator.run(Integrator.java:3)\nMatrixUtils and frequency"
    c = candidates(text, earlier=[0], idx=index(), max_n=3)
    assert [x["path"] for x in c] == sorted(x["path"] for x in c)  # shown to the LLM in path order
    assert [x["slot"] for x in c] == [1, 2, 3]
    by_pri = {x["priority"]: x["path"].rsplit("/", 1)[1] for x in c}
    assert by_pri == {1: "Integrator.java", 2: "RealMatrixImpl.java", 3: "MatrixUtils.java"}
    first = next(x for x in c if x["priority"] == 1)
    assert first["in_stack"] and first["stack_depth"] == 0


# ---------------------------------------------------------------- file facts
def test_aggregate_max_share_and_counts():
    key = dict(project="p", date=T("2020-01-01"), group_name="middle")
    pr = pd.DataFrame([
        dict(**key, path="A.java", file_id="a", issue_id=1, q=0.9, bm25_rank=1, mentioned=True, in_stack=False,
             earlier_commit=False),
        dict(**key, path="A.java", file_id="a", issue_id=2, q=0.2, bm25_rank=5, mentioned=False, in_stack=True,
             earlier_commit=False),
        dict(**key, path="B.java", file_id="b", issue_id=1, q=0.0, bm25_rank=2, mentioned=False, in_stack=False,
             earlier_commit=True),
    ])
    f = report_facts.aggregate(pr).set_index("path")
    assert f.loc["A.java", "n_reports"] == 2 and f.loc["B.java", "n_reports"] == 1
    assert f.loc["A.java", "report_p_max"] == 0.9 and f.loc["A.java", "report_share"] == 0.5
    assert f.loc["A.java", "report_p_sum"] == pytest.approx(1.1)
    assert (f.loc["A.java", "nl_mentioned"], f.loc["A.java", "nl_stack"], f.loc["A.java", "nl_search_top3"]) == (1, 1, 1)
    assert f.loc["B.java", "nl_earlier_commit"] == 1
    snap = pd.DataFrame([dict(**key, path=p, file_id=i) for p, i in [("A.java", "a"), ("C.java", "c")]])
    out = report_facts.attach(snap, f.reset_index()).set_index("path")
    assert out.loc["C.java", "n_reports"] == 0 and out.loc["C.java", "report_p_max"] == 0


# ---------------------------------------------------------------- prompts and masking
def test_report_schema_keeps_only_the_listed_files():
    base = llm.load_prompt("report_files")["schema"]
    s = llm.report_schema(base, 3)
    assert list(s["properties"]) == ["clues", "code_bug", "F01", "F02", "F03"]
    assert s["required"] == list(s["properties"])
    with pytest.raises(ValueError):
        llm.report_schema(base, 21)


def test_evidence_fields_come_before_answers_in_the_history_schemas():
    for pid, answers in (("fix_item", ("high_risk_kind", "cause_unclear", "partial_fix")),
                         ("commit_message", ("type",))):
        props = list(llm.load_prompt(pid)["schema"]["properties"])
        for a in answers:
            assert props.index(f"{a}_quote") < props.index(a), (pid, a)


def test_masking_hides_issue_keys_but_not_versions_or_charsets():
    text = "MATH-123 broke it, see MATH-123 and IVY-7; cay-12 too. commons-math-2.0.jar, UTF-8, ORA-01754"
    out = build_inputs.mask(text)
    assert out.startswith("ISSUE-1 broke it, see ISSUE-1 and ISSUE-2; ISSUE-3 too.")
    assert "commons-math-2.0.jar" in out and "UTF-8" in out and "ORA-01754" in out
