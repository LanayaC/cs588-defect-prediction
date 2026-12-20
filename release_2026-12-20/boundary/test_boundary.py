"""The boundary rule on made-up data. Usage: python -m pytest release_2026-12-20/boundary/test_boundary.py"""
import numpy as np
import pandas as pd
import pytest

import boundary as B

O = np.arange(10)                       # reading order 0..9
L = np.full(10, 10)                     # total 100, budget 20: files 0 and 1 inside
ALL = np.ones(10, bool)
S = lambda m: set(np.flatnonzero(m).tolist())



def test_exact_cutoff():
    assert B.n_inside(O, L) == 2                                    # exactly 20% is still inside
    assert B.n_inside(O, [10, 11, 9] + [10] * 7) == 1               # 21 > 20: stop before
    assert B.n_inside(O, [30, 1] + [10] * 8) == 0                   # first file too large: nothing inside, no skipping


def test_stops_at_first_too_large_file():
    l = np.array([10, 50, 1, 1, 1, 1, 1, 1, 1, 33]); assert B.n_inside(O, l) == 1


def test_even_and_odd_k():
    l = np.array([2, 2, 2, 2, 2, 8, 8, 8, 8, 8])                    # total 50, budget 10: 0-4 inside
    assert B.n_inside(O, l) == 5
    assert S(B.pick_boundary(O, l, ALL, 4)) == {4, 3, 5, 6}
    assert S(B.pick_boundary(O, l, ALL, 5)) == {4, 3, 5, 6, 7}       # odd: one more from outside
    assert S(B.pick_boundary(O, l, ALL, 1)) == {5}


def test_shortage_inside_and_outside():
    assert S(B.pick_boundary(O, L, ALL, 8)) == {0, 1, 2, 3, 4, 5, 6, 7}
    l = np.array([1] * 8 + [40, 2])                                  # total 50: 0-7 inside, 2 outside
    assert B.n_inside(O, l) == 8
    assert S(B.pick_boundary(O, l, ALL, 6)) == {8, 9, 7, 6, 5, 4}
    l0 = np.array([30] + [10] * 9); assert S(B.pick_boundary(O, l0, ALL, 4)) == {0, 1, 2, 3}   # nothing inside


def test_unreadable_files_count_for_the_cutoff_but_are_never_picked():
    r = ALL.copy(); r[[1, 2]] = False
    assert S(B.pick_boundary(O, L, r, 2)) == {0, 3}
    assert S(B.pick_boundary(O, L, r, 99)) == S(r)                    # K capped at the readable files


def test_no_readable():
    assert B.pick_boundary(O, L, ~ALL, 3).sum() == 0 and B.pick_boundary(O, L, ALL, 0).sum() == 0
    assert B.budget.n_to_read(10, 0, .05) == 0


def test_order_is_by_rank_not_by_row():
    o = O[::-1]; assert S(B.pick_boundary(o, L, ALL, 2)) == {8, 7}


def test_ties_vary_the_selection_and_metrics_are_averaged():
    n = 40; rng = np.random.default_rng(0)
    day = pd.DataFrame({"loc": 10, "path": [f"f{i:02d}" for i in range(n)], "label": rng.integers(0, 2, n)}); day["fix_commits"] = None
    tie = B.ties("p", "2010-01-01", n); key = np.zeros(n)
    m = B.selections(day, key, np.ones(n, bool), 6, tie)
    assert len(m) == 20 and all(x.sum() == 6 for x in m) and len({tuple(S(x)) for x in m}) > 1
    s = [x.astype(float) for x in m]
    met, f, rec = B.score_runs(day, "p", "2010-01-01", "eq1", s)
    assert met["recall_20"] == pytest.approx(np.mean(rec)) and met["recall_20"] == pytest.approx(f.mean())
    distinct = B.selections(day, np.arange(n)[::-1].astype(float), np.ones(n, bool), 6, tie)
    assert len({tuple(S(x)) for x in distinct}) == 1                   # no ties: every run picks the same files


def test_streams_are_repeatable_and_separate():
    a = B.stream(1, "p", "2010-01-01", 0).random(5)
    assert (a == B.stream(1, "p", "2010-01-01", 0).random(5)).all()
    assert all((a != B.stream(*x).random(5)).all() for x in [(2, "p", "2010-01-01", 0), (1, "q", "2010-01-01", 0), (1, "p", "2010-07-01", 0), (1, "p", "2010-01-01", 1)])


def test_no_label_input():
    import inspect
    for f in (B.pick_boundary, B.selections): assert not {"label", "fix_commits"} & set(inspect.signature(f).parameters)
    src = inspect.getsource(B.selections) + inspect.getsource(B.pick_boundary); assert ".label" not in src and "fix_commits" not in src
