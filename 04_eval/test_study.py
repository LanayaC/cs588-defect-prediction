"""Checks for the methodology-v2 evaluation code on small made-up data (no data files needed):
metrics (Popt, tie rule), statistics (commit bootstrap, Wilcoxon, Cliff's delta), rankings, learners,
the harness (no training on the evaluated date or later), the protocol guard, the arm controls and
the budget curves.
Usage: .venv/Scripts/python.exe -m pytest 04_eval/test_study.py -q
"""
import numpy as np
import pandas as pd
import pytest

import arm_controls  # first: puts 03_models and the repo root on sys.path
import baselines
import budget
import evaluate_final
import harness
import learners
import stats
import study_settings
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


@pytest.mark.parametrize("name", list(learners.LEARNERS))
def test_a_saved_model_loads_back_with_the_same_scores(name, tmp_path):
    import model_io
    df = synthetic()
    tr, te = df[df.date < df.date.max()], df[df.date == df.date.max()]
    m = learners.make(name).fit(tr, FACTS)
    info = model_io.save(m, tmp_path)
    back = model_io.load(tmp_path / info["file"])
    assert info["file"] == f"{name}.{'json' if name == 'logreg' else 'txt'}"
    assert back.cols == FACTS
    assert np.allclose(back.predict(te), m.predict(te), rtol=0, atol=1e-12)


def test_the_logreg_file_scores_without_the_repository(tmp_path):
    """The README's numpy-only recipe gives the same scores as the learner."""
    import json

    import model_io
    df = synthetic()
    m = learners.make("logreg").fit(df, FACTS)
    d = json.loads((tmp_path / model_io.save(m, tmp_path)["file"]).read_text())
    x = (np.log1p(df[d["columns"]].to_numpy(float).clip(0)) - d["mean"]) / d["sd"]
    assert np.allclose(1 / (1 + np.exp(-(d["intercept"] + x @ np.array(d["weights"])))), m.predict(df))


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


def test_one_model_for_all_projects_trains_on_earlier_dates_of_every_project_once_per_date(monkeypatch):
    fits = []

    class Spy(Recorder):
        def fit(self, df, cols):
            fits.append((sorted(df.date.unique()), sorted(df.project.unique())))
            return super().fit(df, cols)

    monkeypatch.setattr(learners, "make", lambda name: Spy())
    a, b = synthetic(seed=1), synthetic(seed=2).assign(project="toy2")
    pool = pd.concat([a, b], ignore_index=True)
    dates = sorted(a.date.unique())
    m = [harness.Method("x", "rec", tuple(FACTS), "per_line")]
    cache = {}
    for df in (a, b):
        harness.evaluate(df, m, dates[2:], train_df=pool, fit_cache=cache)
    assert fits == [([x for x in dates if x < d], ["toy", "toy2"]) for d in dates[2:]]   # once per date, not per project


def test_percentiles_are_within_each_project_and_date():
    a, b = synthetic(seed=1), synthetic(seed=2).assign(project="toy2", loc=lambda d: d["loc"] * 100)
    both = learners.within_date_percentiles(pd.concat([a, b], ignore_index=True), FACTS)
    alone = learners.within_date_percentiles(a, FACTS)
    assert np.allclose(both.iloc[:len(a)].to_numpy(), alone.to_numpy())


def test_summarize_reports_differences_against_the_reference():
    df = synthetic()
    dates = sorted(df.date.unique())
    ms = [harness.Method("base", "logreg", tuple(FACTS), "per_line")] + harness.simple_methods(["random"])
    metrics, found, fixes = harness.evaluate(df, ms, dates[2:])
    s = harness.summarize(metrics, found, fixes, reference="base", n_boot=50)
    assert s.loc["base", "diff_vs_ref"] == 0
    assert s.loc["random", "diff_vs_ref"] == pytest.approx(s.loc["random", "recall_20"] - s.loc["base", "recall_20"])
    assert s.loc["random", "ci_low"] <= s.loc["random", "ci_high"]


# ---------------------------------------------------------------- settings
def test_the_final_test_reads_its_settings_and_refuses_an_undecided_one(monkeypatch):
    s = evaluate_final.settings()
    assert (s["base_learner"], s["ranking"], s["main_arm"]) == ("small", "eq1", "history")
    assert (s["win_rule_recall"], s["test_shuffles"], len(s["projects"])) == (0.02, 100, 12)
    monkeypatch.setitem(study_settings.SETTINGS, "win_rule_recall", "TBD")
    with pytest.raises(SystemExit, match="win_rule_recall"):
        evaluate_final.settings()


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


# ---------------------------------------------------------------- budget curves (M14, revised)
def test_budget_reads_a_share_of_all_files_capped_at_the_readable_ones():
    assert budget.n_to_read(100, 30, 0.05) == 5
    assert budget.n_to_read(100, 3, 0.05) == 3                     # capped at the readable files
    assert budget.n_to_read(10, 5, 0.05) == 1                      # at least one file
    assert budget.n_to_read(100, 0, 0.5) == 0                      # nothing to read
    assert budget.n_to_read(100, 80, 1.0) == 80


def test_top_picks_the_highest_base_scores_among_readable_files():
    d = day([10, 30, 20, 40, 50], [0] * 5, path=["a", "b", "c", "d", "e"])
    score = np.array([0.9, 0.8, 0.8, 0.1, 0.95])
    readable = np.array([True, True, True, True, False])           # e scores highest but has nothing to read
    assert list(np.flatnonzero(budget.pick_top(d, score, readable, 2))) == [0, 2]   # tie b/c: smaller file c


def test_random_picking_stays_within_readable_files_and_is_seeded():
    readable = np.array([True, False, True, True, False, True])
    a, b = (budget.pick_random(readable, 2, np.random.default_rng(3)) for _ in range(2))
    assert np.array_equal(a, b) and a.sum() == 2 and not (a & ~readable).any()


def test_hidden_answers_fall_back_to_the_counts_model():
    llm, cnt = np.array([0.9, 0.8, 0.7, 0.6]), np.array([0.1, 0.2, 0.3, 0.4])
    readable = np.array([True, True, True, False])                 # the last file has nothing to read
    picked = np.array([True, False, False, False])
    assert list(budget.mixed_score(llm, cnt, readable, picked)) == [0.9, 0.2, 0.3, 0.6]
    assert np.array_equal(budget.mixed_score(llm, cnt, readable, readable), llm)   # 100% = the llm row


def budget_data():
    df = synthetic(n_dates=4, n_files=80)
    rng = np.random.default_rng(0)
    df["n_commit_items"] = rng.integers(0, 3, len(df))
    df["n_fix_items"] = rng.integers(0, 2, len(df))
    has = (df.n_commit_items + df.n_fix_items > 0).to_numpy()
    for c in arm_controls.ARMS["history"]["llm"]:
        df[c] = rng.random(len(df)) * has
    return df, sorted(df.date.unique())


def test_budget_rows_and_a_budget_covering_every_readable_file_equals_llm():
    df, dates = budget_data()
    m, f, x, dr = budget.evaluate_budgets(df, "history", "logreg", "per_line", dates[2:],
                                          budgets=(0.1, 0.99, 1.0), draws=3)
    assert set(m.method) == {"base", "counts", "llm", "top_010", "random_010", "top_099", "random_099"}
    assert len(dr) == 3 * 2 * 2                                    # draws x random rows x dates
    ref = m[m.method == "llm"].set_index("date")
    for name in ("top_099", "random_099"):                         # 99% of 80 files > readable files
        cur = m[m.method == name].set_index("date")
        assert np.allclose(cur.recall_20, ref.recall_20) and np.allclose(cur.popt, ref.popt)
        assert (cur.share_readable_read == 1.0).all()
    k = m[m.method == "top_010"].llm_files
    assert (k == 8).all()                                          # 10% of 80 files


def test_budget_curve_ends_at_the_llm_row():
    df, dates = budget_data()
    m, f, x, dr = budget.evaluate_budgets(df, "history", "logreg", "per_line", dates[2:],
                                          budgets=(0.1, 1.0), draws=3)
    c = budget.curve(m, f, x, dr, (0.1, 1.0), n_boot=50).set_index("budget")
    assert c.loc[1.0, "top_recall_20"] == pytest.approx(m[m.method == "llm"].recall_20.mean())
    assert c.loc[0.1, "top_minus_random"] == pytest.approx(c.loc[0.1, "top_recall_20"] - c.loc[0.1, "random_recall_20"])
    assert c.loc[0.1, "ci_low"] <= c.loc[0.1, "ci_high"]


# ---------------------------------------------------------------- one model for all projects (training: all_projects)
def history_frame(seed, project, months=0, n_dates=4):
    df = synthetic(n_dates=n_dates, n_files=60, seed=seed).assign(project=project)
    df["date"] = df.date + pd.DateOffset(months=months)
    rng = np.random.default_rng(seed)
    df["n_commit_items"] = rng.integers(0, 3, len(df))
    df["n_fix_items"] = rng.integers(0, 2, len(df))
    for c in arm_controls.ARMS["history"]["llm"]:
        df[c] = rng.random(len(df)) * (df.n_commit_items + df.n_fix_items > 0)
    return df


class Spy(Recorder):
    fits = []

    def fit(self, df, cols):
        Spy.fits.append(df.copy())
        return super().fit(df, cols)


def test_a_model_cache_needs_a_shared_pool():
    df = synthetic()
    m = [harness.Method("x", "logreg", tuple(FACTS), "per_line")]
    with pytest.raises(ValueError):
        harness.evaluate(df, m, sorted(df.date.unique())[2:], fit_cache={})
    with pytest.raises(ValueError):
        budget.evaluate_budgets(history_frame(0, "toy"), "history", "logreg", "per_line", [], fit_cache={})


def test_the_training_setting_comes_from_the_settings_and_the_command_line_wins(tmp_path, monkeypatch):
    import study
    monkeypatch.setitem(study_settings.SETTINGS, "training", "all_projects")
    monkeypatch.setattr(study, "OUT", study.OUT)                    # resolve() may move it; restored afterwards
    args = study.resolve(study.parser("").parse_args(["--out", str(tmp_path)]))
    assert args.training == "all_projects" and study.OUT == tmp_path.resolve()
    args = study.resolve(study.parser("").parse_args(["--out", str(tmp_path), "--training", "per_project"]))
    assert args.training == "per_project"
    monkeypatch.setitem(study_settings.SETTINGS, "training", "TBD")
    assert study.resolve(study.parser("").parse_args(["--out", str(tmp_path)])).training == "per_project"


def test_each_shuffle_retrains_one_model_for_all_projects_on_the_shuffled_rows(monkeypatch):
    import study
    monkeypatch.setattr(learners, "make", lambda name: Spy())
    frames = {"toy": history_frame(1, "toy"), "toy2": history_frame(2, "toy2")}
    llm = next(m for m in arm_controls.methods("history", "logreg", "per_line") if m.name == "llm")
    rng = np.random.default_rng(0)
    Spy.fits = []
    arm_controls.shuffled_recall(frames, llm, "history", "all_projects", rng)
    arm_controls.shuffled_recall(frames, llm, "history", "all_projects", rng)
    middle = study.middle_dates(frames["toy"])
    assert len(Spy.fits) == 2 * len(middle)                         # once per date per shuffle: no reuse
    pool = pd.concat(frames.values(), ignore_index=True)
    for tr in Spy.fits:
        assert set(tr.project) == {"toy", "toy2"}
        orig = pool.loc[tr.index, "llm_type_share_fix"].to_numpy()  # the same rows, unshuffled
        assert not np.allclose(tr.llm_type_share_fix.to_numpy(), orig)
    Spy.fits = []
    arm_controls.shuffled_recall(frames, llm, "history", "per_project", rng)
    assert len(Spy.fits) == 2 * len(middle) and all(tr.project.nunique() == 1 for tr in Spy.fits)


def test_budget_models_for_all_projects_are_fit_once_per_date_on_earlier_rows(monkeypatch):
    import study
    monkeypatch.setattr(learners, "make", lambda name: Spy())
    frames = {"toy": history_frame(1, "toy"), "toy2": history_frame(2, "toy2")}
    train = study.training_rows(frames, "all_projects")
    middle = study.middle_dates(frames["toy"])
    Spy.fits = []
    for df in frames.values():
        budget.evaluate_budgets(df, "history", "logreg", "per_line", middle, budgets=(0.1, 1.0), draws=2, **train)
    assert len(Spy.fits) == 3 * len(middle)                         # base, counts, llm; shared by both projects
    for tr, d in zip(Spy.fits, [d for d in middle for _ in range(3)]):
        assert set(tr.project) == {"toy", "toy2"} and tr.date.max() < d


def test_the_test_pool_holds_no_test_row_and_ends_before_each_projects_first_test_date(monkeypatch):
    a = history_frame(1, "p1", n_dates=5)                           # 2010-01 .. 2012-01; tests 2011-07, 2012-01
    b = history_frame(2, "p2", months=12, n_dates=5)                # 2011-01 .. 2013-01; tests 2012-07, 2013-01
    frames = {"p1": a, "p2": b}
    dev = {p: sorted(df.date.unique())[:3] for p, df in frames.items()}
    tr = evaluate_final.fixed_training(frames, dev, "all_projects")
    pool = tr["p1"]["train_df"]
    assert tr["p2"]["train_df"] is pool and tr["p1"]["fit_cache"] is tr["p2"]["fit_cache"]
    assert set(zip(pool.project, pool.date)) == {(p, d) for p in dev for d in dev[p]}   # dev rows only
    assert all(d < pd.Timestamp("2011-07-01") for d in tr["p1"]["train_dates"])
    assert pd.Timestamp("2011-01-01") in tr["p1"]["train_dates"]                   # p2's first dev date
    assert tr["p2"]["train_dates"] == sorted(pool.date.unique())
    assert evaluate_final.fixed_training(frames, dev, "per_project") == {p: {"train_dates": dev[p]} for p in dev}
    monkeypatch.setattr(learners, "make", lambda name: Spy())
    Spy.fits = []
    tests = sorted(set(a.date) - set(dev["p1"]))
    harness.evaluate(a, [harness.Method("x", "rec", tuple(FACTS), "per_line")], tests, mode="fixed", **tr["p1"])
    assert len(Spy.fits) == 1                                       # one fixed model for both test dates
    seen = set(zip(Spy.fits[0].project, Spy.fits[0].date))
    assert ("p2", pd.Timestamp("2011-01-01")) in seen and all(d < pd.Timestamp("2011-07-01") for _, d in seen)


# ---------------------------------------------------------------- the base model the group chose
def test_the_groups_base_replaces_the_rules_pick_and_must_be_a_candidate():
    import select_base
    assert select_base.pick_used("logreg/per_line", None, None, False) == ("logreg/per_line", "rule")
    assert select_base.pick_used("logreg/per_line", "small", "eq1", False) == ("small/eq1", "study_settings.py (group decision)")
    assert select_base.pick_used("logreg/per_line", "small", "eq1", True)[1] == "command line"
    with pytest.raises(SystemExit, match="both"):
        select_base.pick_used("logreg/per_line", "small", None, False)
    with pytest.raises(SystemExit, match="not a Phase-3 candidate"):
        select_base.pick_used("logreg/per_line", "ridge", "eq1", False)


def test_the_history_arm_takes_the_fallback_row_only_from_a_phase3_file_for_its_own_base(tmp_path):
    import json
    f = tmp_path / "choice_label_clean.json"
    assert arm_controls.fallback_row(f, "small", "eq1") is None                       # no Phase-3 run yet
    f.write_text(json.dumps({"choice": "small/eq1", "beats_every_simple_ranking": False,
                             "best_simple_ranking": "past_fixes"}))
    assert arm_controls.fallback_row(f, "small", "eq1") == "past_fixes"
    with pytest.raises(SystemExit, match="select_base.py again"):
        arm_controls.fallback_row(f, "logreg", "per_line")
    f.write_text(json.dumps({"choice": "small/eq1", "beats_every_simple_ranking": True,
                             "best_simple_ranking": "past_fixes"}))
    assert arm_controls.fallback_row(f, "small", "eq1") is None


def test_claims_follow_the_test_rules():
    ok = {"counts": True, "random3": True, "nonllm": True}
    c = evaluate_final.claims
    assert c(True, ok, 0.04, True) == {"improves_on_base": True, "gain_is_from_the_llm": True, "helps_in_practice": True}
    assert c(True, ok, 0.04, False)["helps_in_practice"] is False
    assert c(True, ok, 0.05, True)["gain_is_from_the_llm"] is False            # fewer than 5%, not 5%
    assert c(True, {**ok, "nonllm": False}, 0.0, True)["gain_is_from_the_llm"] is False
    assert not any(c(False, ok, 0.0, True).values())


def test_a_repeated_test_run_is_reported_but_not_stopped():
    started, finished = {"event": "started", "commit": "a"}, {"event": "finished", "commit": "a"}
    assert evaluate_final.repeat_warning([], "a") is None and evaluate_final.repeat_warning([started], "a") is None
    assert "another commit" in evaluate_final.repeat_warning([started], "b")
    assert "already been run" in evaluate_final.repeat_warning([started, finished], "a")


def test_the_final_run_reports_past_fixes_and_the_dates_used(tmp_path, monkeypatch):
    import study
    frames = {"toy": history_frame(1, "toy"), "toy2": history_frame(2, "toy2")}
    for df in frames.values():
        rng = np.random.default_rng(3)
        for c in arm_controls.RANDOM + arm_controls.ARMS["history"]["nonllm"]:
            df[c] = rng.random(len(df))
        for c in arm_controls.ARMS["history"]["llm"]:
            df[f"r2_{c}"] = df[c].round(2)
    last = max(frames["toy2"].date)
    frames["toy2"].loc[frames["toy2"].date == last, "label"] = 0               # a test date with no positive
    monkeypatch.setattr(study, "OUT", tmp_path)
    monkeypatch.setattr(evaluate_final, "frame", lambda p, label, arms: (
        frames[p], sorted(frames[p].date.unique())[:2], sorted(frames[p].date.unique())[2:]))
    s = {"training": "per_project", "base_learner": "logreg", "ranking": "per_line", "main_arm": "history",
         "win_rule_recall": 0.02, "test_shuffles": 2, "budgets": [0.1, 1.0], "budget_draws": 2}
    r = evaluate_final.run(s, "label_clean", list(frames), ["history"], 50, "toy")
    assert (r["project_dates"], r["project_dates_with_positives"]) == (4, 3)
    h = r["history"]
    lo, hi = h["llm_minus_past_fixes_ci"]
    assert lo <= hi and h["beats_past_fixes"] == (lo > 0)
    summ = pd.read_csv(tmp_path / "test" / "summary_toy.csv", index_col=0).recall_20
    assert abs(h["llm_minus_past_fixes"] - (summ["history:llm"] - summ["past_fixes"])) < 0.05
    assert set(r["claims"]) == {"improves_on_base", "gain_is_from_the_llm", "helps_in_practice"}


def test_power_is_lower_when_the_new_method_also_loses_files():
    import power
    tmpl = {"p": [[[f"c{i}"] for i in range(12)]], "q": [[[f"d{i}"] for i in range(12)]]}
    run = lambda loss: power.simulate(tmpl, 0.3, 0.1, 40, 100, np.random.default_rng(0), loss)
    (p_no, half_no), (p_loss, half_loss) = run(0.0), run(0.1)
    assert p_loss <= p_no and half_loss > half_no
