"""Statistics over project-dates, with fix commits as the unit of resampling (change M3).

Positives come in commit-sized clumps: one fix commit can make 13 files positive. Resampling files
treats those 13 as 13 independent pieces of evidence and gives intervals that are too narrow
(weak points A4, G1). Here:

  found_table   per (method, project, date, positive file): the probability that the file is read
                within 20% of lines (mean over the random tie-breaks), with its fix commits
  commit_bootstrap_diff
                interval for mean_over_project_dates(recall A - recall B). Each replicate resamples
                the dates of each project (with replacement), then the fix commits of each date
                (with replacement). A positive with k fix commits counts 1/k through each of them,
                so without resampling the recall equals the file-level recall. Dates with no
                positives are left out, as in the point estimate. If a date has no fix-commit
                lists (old snapshot files), each positive is its own group and a warning is set.
  wilcoxon      signed-rank test over paired project-date values (exact up to 50 pairs, normal
                approximation with tie correction above); zero differences are dropped
  cliffs_delta  effect size between two sets of project-date values
"""
import math

import numpy as np
import pandas as pd

import seeds

N_BOOT = 2000


def found_vector(day: pd.DataFrame, key, ascending=False, budget=0.2, tie_rule="random",
                 rng=None, n_tiebreaks=20) -> np.ndarray:
    """For every row of `day`, the probability of being read within `budget` of the lines."""
    k = np.asarray(key, float)
    k = k if ascending else -k
    lines = day["loc"].to_numpy().astype(float)
    total = lines.sum()
    if tie_rule == "size":
        orders = [np.lexsort((day.path.to_numpy(), lines, k))]
    elif len(np.unique(k)) == len(k):
        orders = [np.argsort(k, kind="stable")]
    else:
        rng = rng or np.random.default_rng(0)
        orders = [np.lexsort((rng.random(len(k)), k)) for _ in range(n_tiebreaks)]
    hit = np.zeros(len(k))
    for o in orders:
        over = np.flatnonzero(np.cumsum(lines[o]) > budget * total)
        n = int(over[0]) if len(over) else len(o)
        hit[o[:n]] += 1
    return hit / len(orders)


class Clusters:
    """One date's positives as (commit x file) weights, for fast resampling of commits."""

    def __init__(self, fix_lists):
        self.grouped = all(len(x) for x in fix_lists)
        lists = [list(dict.fromkeys(x)) if len(x) else [f"_file{i}"] for i, x in enumerate(fix_lists)]
        commits = list(dict.fromkeys(c for x in lists for c in x))
        col = {c: j for j, c in enumerate(commits)}
        self.W = np.zeros((len(commits), len(lists)))        # commit x positive, rows sum per file = 1
        for i, x in enumerate(lists):
            for c in x:
                self.W[col[c], i] = 1.0 / len(x)
        self.n = len(commits)


def commit_bootstrap_diff(found_a: dict, found_b: dict, fixes: dict, projects: dict,
                          n_boot=N_BOOT, seed=seeds.BOOTSTRAP, level=0.95):
    """found_a/found_b: {(project, date): array over the date's positives}; fixes: {(project, date):
    list of fix-commit lists, same order}; projects: {project: [dates]}.
    Returns (mean difference, low, high, grouped_by_commits)."""
    keys = [(p, d) for p, ds in projects.items() for d in ds if len(fixes.get((p, d), []))]
    if not keys:
        return np.nan, np.nan, np.nan, False
    cl = {k: Clusters(fixes[k]) for k in keys}
    num_a = {k: cl[k].W @ found_a[k] for k in keys}          # per commit: found mass
    num_b = {k: cl[k].W @ found_b[k] for k in keys}
    den = {k: cl[k].W.sum(axis=1) for k in keys}
    point = np.mean([found_a[k].mean() - found_b[k].mean() for k in keys])
    by_project = {p: [k for k in keys if k[0] == p] for p in projects}
    by_project = {p: v for p, v in by_project.items() if v}
    rng = np.random.default_rng(seed)
    stats = np.empty(n_boot)
    for b in range(n_boot):
        diffs = []
        for p, ks in by_project.items():
            for j in rng.integers(0, len(ks), len(ks)):
                k = ks[j]
                m = np.bincount(rng.integers(0, cl[k].n, cl[k].n), minlength=cl[k].n)
                d = m @ den[k]
                if d > 0:
                    diffs.append((m @ num_a[k] - m @ num_b[k]) / d)
        stats[b] = np.mean(diffs) if diffs else np.nan
    a = (1 - level) / 2
    lo, hi = np.nanquantile(stats, [a, 1 - a])
    return float(point), float(lo), float(hi), all(cl[k].grouped for k in keys)


def _signed_rank_exact_p(ranks2: np.ndarray, w2: int) -> float:
    """Two-sided exact p for the sum of doubled positive ranks (integers) over all sign patterns."""
    total = int(ranks2.sum())
    dist = np.zeros(total + 1)
    dist[0] = 1.0
    for r in ranks2.astype(int):
        dist[r:] = dist[r:] + dist[:-r].copy() if r else dist * 2
    dist /= dist.sum()
    lo = min(w2, total - w2)
    return float(min(1.0, 2 * dist[:lo + 1].sum()))


def wilcoxon(a, b) -> dict:
    """Wilcoxon signed-rank test of paired values a vs b (two-sided)."""
    d = np.asarray(a, float) - np.asarray(b, float)
    d = d[~np.isnan(d) & (d != 0)]
    n = len(d)
    if n == 0:
        return {"n": 0, "W+": np.nan, "p": np.nan}
    ranks = pd.Series(np.abs(d)).rank(method="average").to_numpy()
    w_plus = ranks[d > 0].sum()
    if n <= 50:
        p = _signed_rank_exact_p(np.round(ranks * 2).astype(int), int(round(w_plus * 2)))
    else:
        mean = n * (n + 1) / 4
        _, counts = np.unique(ranks, return_counts=True)
        var = n * (n + 1) * (2 * n + 1) / 24 - (counts ** 3 - counts).sum() / 48
        z = (w_plus - mean - 0.5 * np.sign(w_plus - mean)) / math.sqrt(var)
        p = math.erfc(abs(z) / math.sqrt(2))
    return {"n": n, "W+": float(w_plus), "p": p}


def cliffs_delta(a, b) -> float:
    a = np.asarray(a, float)[~np.isnan(np.asarray(a, float))]
    b = np.asarray(b, float)[~np.isnan(np.asarray(b, float))]
    if not len(a) or not len(b):
        return np.nan
    gt = (a[:, None] > b[None, :]).sum()
    lt = (a[:, None] < b[None, :]).sum()
    return float((gt - lt) / (len(a) * len(b)))
