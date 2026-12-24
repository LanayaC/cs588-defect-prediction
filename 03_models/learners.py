"""Base-model candidates (change M6). Every learner: fit(train_df, cols) -> self; predict(df) -> scores.

  draft       the draft model, unchanged: LightGBM, 200 trees, 31 leaves, at least 20 files per
              leaf (the draft's 03_models/base_model.py, on branch old-method). Kept as the reported draft model.
  small       LightGBM, 4 leaves, at least 50 files per leaf, L2 penalty 10, learning rate 0.05; the
              number of trees is chosen by early stopping on the LAST training date (max 300,
              patience 20, binary log loss), then the model is refit on all training dates with
              that many trees. If the last date has no positive, 100 trees.
  small_pct   `small` on the six facts turned into percentiles within each date (answers drift,
              weak point B5: activity and positive rates fall a lot over time). Other columns
              (LLM facts, counts) are used as they are.
  logreg      logistic regression on log(1 + x) of every column, standardised on the training rows,
              L2 penalty 1.0 (Newton's method, no scikit-learn).

Why: the draft model memorises (AUC 0.98 on training files against 0.74 and 0.67 on dev dates;
dev log loss is best at 10-50 trees, weak point C1). One untuned small setting raised the no-LLM
control's AUC by 0.05 to 0.17 (IMPLEMENTATION_PLAN.md section 2.1, branch old-method). Settings are
fixed here, not tuned.
All learners are deterministic (seed seeds.LIGHTGBM, one thread).
"""
import lightgbm as lgb
import numpy as np
import pandas as pd

import seeds
from dev_data import FACTS

DRAFT_PARAMS = dict(objective="binary", learning_rate=0.05, num_leaves=31, min_data_in_leaf=20,
                    seed=seeds.LIGHTGBM, deterministic=True, force_row_wise=True, num_threads=1, verbose=-1)
DRAFT_ROUNDS = 200          # the draft's number of trees
SMALL_PARAMS = dict(objective="binary", learning_rate=0.05, num_leaves=4, min_data_in_leaf=50, lambda_l2=10.0,
                    seed=seeds.LIGHTGBM, deterministic=True, force_row_wise=True, num_threads=1, verbose=-1)
SMALL_MAX_ROUNDS, SMALL_PATIENCE, SMALL_FALLBACK, SMALL_MIN_ROUNDS = 300, 20, 100, 10
LOGREG_L2 = 1.0


def within_date_percentiles(df: pd.DataFrame, cols) -> pd.DataFrame:
    """The six facts as percentiles within each date (within each project and date when df holds several
    projects; for one project that is the same); other columns unchanged."""
    out = df[cols].astype(float).copy()
    six = [c for c in cols if c in FACTS]
    if six:
        keys = ["project", "date"] if "project" in df else ["date"]
        out[six] = df.groupby(keys)[six].rank(method="average", pct=True).to_numpy()
    return out


class _LGBM:
    params, pct = DRAFT_PARAMS, False

    def __init__(self):
        self.model, self.cols, self.rounds = None, None, None

    def _x(self, df):
        return within_date_percentiles(df, self.cols) if self.pct else df[self.cols].astype(float)

    def _rounds(self, df):
        return DRAFT_ROUNDS

    def fit(self, df, cols):
        self.cols = list(cols)
        self.rounds = self._rounds(df)
        self.model = lgb.train(self.params, lgb.Dataset(self._x(df), df.label.to_numpy()), self.rounds)
        return self

    def predict(self, df):
        return self.model.predict(self._x(df))


class Draft(_LGBM):
    name = "draft"


class Small(_LGBM):
    name, params = "small", SMALL_PARAMS

    def _rounds(self, df):
        last = df.date.max()
        tr, va = df[df.date < last], df[df.date == last]
        if tr.label.nunique() < 2 or va.label.nunique() < 2:
            return SMALL_FALLBACK
        m = lgb.train({**self.params, "metric": "binary_logloss"},
                      lgb.Dataset(self._x(tr), tr.label.to_numpy()), SMALL_MAX_ROUNDS,
                      valid_sets=[lgb.Dataset(self._x(va), va.label.to_numpy())],
                      callbacks=[lgb.early_stopping(SMALL_PATIENCE, verbose=False)])
        return max(int(m.best_iteration or SMALL_FALLBACK), SMALL_MIN_ROUNDS)


class SmallPct(Small):
    name, pct = "small_pct", True


class LogReg:
    name = "logreg"

    def __init__(self, l2=LOGREG_L2):
        self.l2, self.w, self.cols, self.mu, self.sd = l2, None, None, None, None

    def _x(self, df):
        x = np.log1p(df[self.cols].astype(float).clip(lower=0).to_numpy())
        x = (x - self.mu) / self.sd
        return np.hstack([np.ones((len(x), 1)), x])

    def fit(self, df, cols):
        self.cols = list(cols)
        raw = np.log1p(df[self.cols].astype(float).clip(lower=0).to_numpy())
        self.mu, self.sd = raw.mean(axis=0), raw.std(axis=0)
        self.sd[self.sd == 0] = 1.0
        x, y = self._x(df), df.label.to_numpy().astype(float)
        w = np.zeros(x.shape[1])
        pen = np.full(x.shape[1], self.l2)
        pen[0] = 0.0                                          # no penalty on the intercept
        for _ in range(100):
            p = 1 / (1 + np.exp(-x @ w))
            g = x.T @ (p - y) + pen * w
            h = (x * (p * (1 - p))[:, None]).T @ x + np.diag(pen) + 1e-9 * np.eye(len(w))
            step = np.linalg.solve(h, g)
            w -= step
            if np.abs(step).max() < 1e-8:
                break
        self.w = w
        return self

    def predict(self, df):
        return 1 / (1 + np.exp(-self._x(df) @ self.w))


LEARNERS = {"draft": Draft, "small": Small, "small_pct": SmallPct, "logreg": LogReg}
SIMPLICITY = {"logreg": 1, "small": 2, "small_pct": 3, "draft": 4}     # used to break near-ties (Phase 3)


def make(name: str):
    return LEARNERS[name]()
