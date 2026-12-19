"""Rankings: how a score (or a fact) becomes a reading order (changes M4 and M7).

A ranking returns a key per file; files are read from the highest key down. Ties are broken by the
one tie rule of metrics.date_metrics (random, averaged).

Model rankings (score s from a learner):
  eq1        s / (1 + size percentile)              the draft's Equation 1
  per_line   s / lines of code                       score per line
  cbs        classify before sort: the top 20% of files by s, smallest first, then the rest by s
             (answers the "score per line reads many tiny files" trap, weak point C3)

Simple rankings (no model; required on every date, change M4):
  random, smallest_first, largest_first (lines of code), changes_12m, changes_12m_per_line,
  past_fixes, past_fixes_per_line
"""
import numpy as np
import pandas as pd

from metrics import eq1 as _eq1

CBS_TOP = 0.2


def eq1(day: pd.DataFrame, s) -> np.ndarray:
    return _eq1(pd.Series(np.asarray(s, float), index=day.index), day["loc"]).to_numpy()


def per_line(day: pd.DataFrame, s) -> np.ndarray:
    return np.asarray(s, float) / day["loc"].clip(lower=1).to_numpy()


def cbs(day: pd.DataFrame, s) -> np.ndarray:
    s = np.asarray(s, float)
    n_top = max(1, int(np.ceil(CBS_TOP * len(s))))
    top = np.zeros(len(s), bool)
    top[np.argsort(-s, kind="stable")[:n_top]] = True
    small = 1.0 / (1.0 + day["loc"].clip(lower=0).to_numpy())       # in (0, 1]: smaller first
    rank = pd.Series(s).rank(pct=True).to_numpy() * 0.99             # in (0, 0.99]
    return np.where(top, 2.0 + small, rank)


MODEL_RANKINGS = {"eq1": eq1, "per_line": per_line, "cbs": cbs}


def simple_rankings(day: pd.DataFrame, rng: np.random.Generator) -> dict:
    """{name: key} for the simple rankings on one date."""
    loc = day["loc"].clip(lower=1).to_numpy().astype(float)
    return {
        "random": rng.random(len(day)),
        "smallest_first": -loc,
        "largest_first": loc,
        "changes_12m": day.changes_12m.to_numpy().astype(float),
        "changes_12m_per_line": day.changes_12m.to_numpy() / loc,
        "past_fixes": day.past_fixes.to_numpy().astype(float),
        "past_fixes_per_line": day.past_fixes.to_numpy() / loc,
    }


SIMPLE = ["random", "smallest_first", "largest_first", "changes_12m", "changes_12m_per_line",
          "past_fixes", "past_fixes_per_line"]
