"""Checks for the methodology-v2 evaluation code on small made-up data (no data files needed):
metrics (Popt, tie rule), statistics (commit bootstrap, Wilcoxon, Cliff's delta), rankings, learners,
the harness (no training on the evaluated date or later), the protocol guard and the arm controls.
Usage: .venv/Scripts/python.exe -m pytest 04_eval/test_study.py -q
"""
import numpy as np
import pandas as pd
import pytest

import arm_controls  # first: puts 03_models and the repo root on sys.path
import baselines
import evaluate_final
import harness
import learners
import protocol
import stats
from dev_data import FACTS
from metrics import date_metrics, popt


# ---------------------------------------------------------------- metrics
def test_popt_is_one_for_the_optimal_order_and_zero_for_the_worst():
    y = np.array([1, 1, 0, 0])
    w = np.array([10, 40, 20, 30])
    assert popt(y, w) == pytest.approx(1.0)                       # positives first, densest first
    assert popt(y[[3, 2, 1, 0]], w[[3, 2, 1, 0]]) == pytest.approx(0.0)   # negatives, then largest positive


def day(loc, label, path=None, **cols):
    n = len(loc)
    return pd.DataFrame({"loc": loc, "label": label, "path": path or [f"f{i}" for i in range(n)], **cols})


def test_tie_rule_random_averages_and_size_rule_is_the_draft_rule():
    d = day([10, 10, 80], [1, 0, 0], path=["a", "b", "c"])
    key = [1.0, 1.0, 0.0]                                          # a and b tie; 10% budget reads one file
    assert date_metrics(d, key, tie_rule="size", budgets=(0.1,))["recall_10"] == 1.0   # path a first
    r = date_metrics(d, key, tie_rule="random", rng=np.random.default_rng(1), n_tiebreaks=400,
                     budgets=(0.1,))["recall_10"]
    assert 0.4 < r < 0.6


def test_found_vector_mean_is_the_recall():
    d = day([10, 20, 30, 40, 50, 60, 70, 80, 90, 100], [1, 0, 1, 0, 0, 1, 0, 0, 0, 1])
    key = np.arange(10, 0, -1).astype(float)
    f = stats.found_vector(d, key)
    assert f[d.label == 1].mean() == pytest.approx(date_metrics(d, key)["recall_20"])


# ---------------------------------------------------------------- statistics
def test_clusters_split_a_file_over_its_commits():
    c = stats.Clusters([["c1"], ["c1", "c2"], []])
    assert c.W.shape == (3, 3)                                     # c1, c2 and the commit-less file
    assert np.allclose(c.W.sum(axis=0), 1.0)
    assert not c.grouped


def test_commit_bootstrap_point_and_degenerate_intervals():
    fixes = {("p", 1): [["a"], ["a"], ["b"]], ("p", 2): [["c"], ["d"]]}
    projects = {"p": [1, 2]}
    a = {("p", 1): np.array([1.0, 1.0, 0.0]), ("p", 2): np.array([1.0, 0.0])}
    b = {("p", 1): np.array([0.0, 0.0, 0.0]), ("p", 2): np.array([0.0, 0.0])}
    point, lo, hi, grouped = stats.commit_bootstrap_diff(a, b, fixes, projects, n_boot=300)
    assert point == pytest.approx(np.mean([2 / 3, 1 / 2]))
    assert grouped and lo <= point <= hi
    same = stats.commit_bootstrap_diff(a, a, fixes, projects, n_boot=50)
    assert same[1] == same[2] == 0.0
    allfound = {k: np.ones(len(v)) for k, v in a.items()}
    full = stats.commit_bootstrap_diff(allfound, b, fixes, projects, n_boot=50)
    assert full[1] == full[2] == pytest.approx(1.0)


def test_wilcoxon_exact_small_case():
    r = stats.wilcoxon([1, 2, 3, 4, 5], [0, 0, 0, 0, 0])
    assert r["n"] == 5 and r["W+"] == 15 and r["p"] == pytest.approx(2 / 32)
    assert stats.wilcoxon([1, 2], [1, 2])["n"] == 0                # zero differences are dropped


def test_cliffs_delta():
    assert stats.cliffs_delta([3, 4], [1, 2]) == 1.0
    assert stats.cliffs_delta([1, 2], [1, 2]) == 0.0


# ---------------------------------------------------------------- rankings
def test_cbs_reads_the_top_fifth_smallest_first():
    d = day([100, 5, 50, 10, 1, 1, 1, 1, 1, 1], [0] * 10)
    s = np.array([0.9, 0.8, 0.1, 0.2, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
    order = np.argsort(-baselines.cbs(d, s), kind="stable")
    assert list(order[:2]) == [1, 0]                               # top 20% = files 0 and 1, smaller first
    assert list(order[2:4]) == [3, 2]                              # then the rest by score


def test_per_line_divides_by_size():
    d = day([10, 100], [0, 0])
    assert list(baselines.per_line(d, [1.0, 1.0])) == [0.1, 0.01]


# ---------------------------------------------------------------- learners and harness
def synthetic(n_dates=4, n_files=120, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for t in range(n_dates):
        x = rng.poisson(3, size=(n_files, len(FACTS))) + 1
        risk = x[:, FACTS.index("changes_12m")] + rng.normal(0, 1, n_files)
        lab = (risk > np.quantile(risk, 0.85)).astype(int)
        df = pd.DataFrame(x * np.array([50, 5, 3, 1, 1, 1]), columns=FACTS)
        df["label"], df["date"] = lab, pd.Timestamp("2010-01-01") + pd.DateOffset(months=6 * t)
        df["path"] = [f"src/F{i}.java" for i in range(n_files)]
        df["file_id"] = [f"id{i}" for i in range(n_files)]
        df["project"], df["group_name"] = "toy", "oldest" if t < 2 else "middle"
        df["fix_commits"] = [[f"c{t}_{i % 7}"] if y else [] for i, y in enumerate(lab)]
        rows.append(df)
    return pd.concat(rows, ignore_index=True)


@pytest.mark.parametrize("name", list(learners.LEARNERS))
def test_learners_are_deterministic_and_find_the_signal(name):
    df = synthetic()
    tr, te = df[df.date < df.date.max()], df[df.date == df.date.max()]
    s1 = learners.make(name).fit(tr, FACTS).predict(te)
    s2 = learners.make(name).fit(tr, FACTS).predict(te)
    assert len(s1) == len(te) and np.isfinite(s1).all()
    assert np.allclose(s1, s2)
    assert s1[te.label.to_numpy() == 1].mean() > s1[te.label.to_numpy() == 0].mean()


class Recorder:
    seen = []

    def fit(self, df, cols):
        self.dates = sorted(df.date.unique())
        return self

    def predict(self, df):
        Recorder.seen.append((df.date.iloc[0], self.dates))
        return np.zeros(len(df))


def test_rolling_trains_only_on_earlier_dates_and_fixed_on_the_given_dates(monkeypatch):
    monkeypatch.setattr(learners, "make", lambda name: Recorder())
    df = synthetic()
    dates = sorted(df.date.unique())
    m = [harness.Method("x", "rec", tuple(FACTS), "per_line")]
    Recorder.seen = []
    harness.evaluate(df, m, dates[2:], mode="rolling")
    assert [(d, tr) for d, tr in Recorder.seen] == [(d, [x for x in dates if x < d]) for d in dates[2:]]
    Recorder.seen = []
    harness.evaluate(df, m, dates[2:], mode="fixed", train_dates=dates[:2])
    assert all(tr == dates[:2] for _, tr in Recorder.seen)


def test_summarize_reports_differences_against_the_reference():
    df = synthetic()
    dates = sorted(df.date.unique())
    ms = [harness.Method("base", "logreg", tuple(FACTS), "per_line")] + harness.simple_methods(["random"])
    metrics, found, fixes = harness.evaluate(df, ms, dates[2:])
    s = harness.summarize(metrics, found, fixes, reference="base", n_boot=50)
    assert s.loc["base", "diff_vs_ref"] == 0
    assert s.loc["random", "diff_vs_ref"] == pytest.approx(s.loc["random", "recall_20"] - s.loc["base", "recall_20"])
    assert s.loc["random", "ci_low"] <= s.loc["random", "ci_high"]


# ---------------------------------------------------------------- protocol guard
def test_protocol_settings_and_guard(tmp_path, monkeypatch):
    f = tmp_path / "PROTOCOL.md"
    f.write_text("# P\n\nStatus: DRAFT\n\n## Settings\n\n```text\nlabel: label_clean   # primary\n"
                 "win_rule_recall: TBD\n```\n", encoding="utf-8")
    monkeypatch.setattr(protocol, "PROTOCOL", f)
    assert protocol.settings() == {"label": "label_clean", "win_rule_recall": "TBD"}
    assert not protocol.is_frozen()
    with pytest.raises(SystemExit):
        protocol.assert_frozen("test")
    f.write_text(f.read_text(encoding="utf-8").replace("DRAFT", "FROZEN"), encoding="utf-8")
    monkeypatch.setattr(protocol, "committed", lambda: False)
    with pytest.raises(SystemExit, match="uncommitted"):
        protocol.assert_frozen("test")


# ---------------------------------------------------------------- arm controls
def test_every_control_row_holds_the_counts_and_only_llm_holds_llm_facts():
    for arm, spec in arm_controls.ARMS.items():
        rows = {m.name: set(m.cols) for m in arm_controls.methods(arm, "small", "per_line")}
        assert rows["base"] == set(FACTS)
        for name, cols in rows.items():
            if name != "base":
                assert set(spec["counts"]) <= cols, (arm, name)
            if name not in ("llm",):
                assert not set(spec["llm"]) & cols, (arm, name)


def test_history_shuffle_keeps_values_within_date_and_count():
    df = synthetic(n_dates=2, n_files=60)
    rng = np.random.default_rng(0)
    df["n_commit_items"] = rng.integers(0, 3, len(df))
    df["n_fix_items"] = rng.integers(0, 2, len(df))
    for c in arm_controls.ARMS["history"]["llm"]:
        df[c] = rng.random(len(df))
    out = arm_controls.shuffle_history(df, np.random.default_rng(1))
    for (_, _), g in df.groupby(["date", "n_commit_items"]):
        assert sorted(g.llm_type_share_fix) == sorted(out.loc[g.index, "llm_type_share_fix"])
    assert not np.allclose(out.llm_type_share_fix, df.llm_type_share_fix)


def test_dominant_dates():
    fixes = {("p", 1): [["a"], ["a"], ["b"]], ("p", 2): [["a"], ["b"]], ("p", 3): [[], []]}
    assert evaluate_final.dominant_dates(fixes) == {("p", 1)}
