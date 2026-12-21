"""Power simulation: which difference in recall can the test dates detect? (change M5)

The draft's win rule (2 points of recall) was smaller than one manifoldcf file (weak point A5). Here
the test is simulated from the development data, keeping the commit clumps:
  - each project contributes its 3 test dates; each simulated test date copies one of the project's
    middle dates (drawn with replacement): its positives and which fix commits made them;
  - the reference method finds each fix commit's positives with probability p0 (its dev recall at
    20%); the new method with p0 + delta. The new method also LOSES some positives the reference finds:
    a share `loss` of all positives (--loss), and gains loss + delta. Without losses (--loss 0, the
    version of 2026-12-19) the two methods never disagree in the reference's favour and power is
    overstated. Positives of one commit are found together, which is what clumping does to the evidence;
  - a simulated study "wins" when the commit-level 95% interval of the difference (stats.py) is above 0.
Power = share of simulated studies that win. The smallest delta with power >= 0.8 is the smallest
difference the test can detect; the win rule in study_settings.py should not be smaller.

Outputs (outputs/study/power/): power_<label>.csv
Usage: .venv/Scripts/python.exe 04_eval/power.py [--pilot] [--label ...] [--p0 0.35] [--loss 0.045] [--sims 100] [--boot 200]
       (--p0 default: the Phase-3 choice's mean dev recall at 20%, if select_base.py has run)
"""
import json

import numpy as np
import pandas as pd

import study  # first: puts the repo root and 03_models on sys.path
import seeds  # noqa: E402
import stats  # noqa: E402

DELTAS = [0.02, 0.04, 0.06, 0.08, 0.10, 0.12, 0.15, 0.20]
TEST_DATES = 3
# Share of positives the base finds and the LLM model loses on the dev dates: 34 of 754 (label_clean, Qwen3-8B;
# release_2026-12-20/development_results.md, RQ1).
LOSS = 34 / 754


def templates(df):
    """Per middle date: the fix-commit lists of its positives (each positive its own group if unknown)."""
    out = []
    for _, day in df[df.group_name == "middle"].groupby("date"):
        pos = day[day.label == 1]
        if not len(pos):
            continue
        if day.fix_commits.notna().all() and all(len(x) for x in pos.fix_commits):
            out.append([list(x) for x in pos.fix_commits])
        else:
            out.append([[f"_f{i}"] for i in range(len(pos))])
    return out


def simulate(tmpl: dict, p0: float, delta: float, sims: int, boot: int, rng, loss: float = LOSS):
    """(power, mean half-width of the 95% interval)."""
    if not (0 <= loss <= p0 and loss + delta <= 1 - p0):
        raise ValueError("need 0 <= loss <= p0 and loss + delta <= 1 - p0")
    wins, half = 0, []
    for s in range(sims):
        fa, fb, fixes, projects = {}, {}, {}, {}
        for p, ts in tmpl.items():
            projects[p] = []
            for j in range(TEST_DATES):
                lists = ts[rng.integers(len(ts))]
                commits = sorted({c for x in lists for c in x})
                u = dict(zip(commits, rng.random(len(commits))))
                first = np.array([u[x[0]] for x in lists])
                k = (p, j)
                fb[k] = (first < p0).astype(float)
                # lost: the lowest `loss` of the found range; gained: loss + delta just above it
                fa[k] = ((first >= loss) & (first < p0 + loss + delta)).astype(float)
                fixes[k] = lists
                projects[p].append(j)
        _, lo, hi, _ = stats.commit_bootstrap_diff(fa, fb, fixes, projects, n_boot=boot,
                                                  seed=int(rng.integers(1 << 31)))
        wins += lo > 0
        half.append((hi - lo) / 2)
    return wins / sims, float(np.mean(half))


def main():
    ap = study.parser(__doc__)
    ap.add_argument("--p0", type=float, default=None)
    ap.add_argument("--loss", type=float, default=LOSS)
    ap.add_argument("--sims", type=int, default=100)
    ap.set_defaults(boot=200)
    args = study.resolve(ap.parse_args())
    out = study.out_dir("power")
    tmpl, per_date = {}, []
    for p in args.projects:
        df = study.load(p, args.label)
        tmpl[p] = templates(df)
        per_date += [len(x) for x in tmpl[p]]
    tmpl = {p: t for p, t in tmpl.items() if t}
    p0 = args.p0
    if p0 is None:
        choice = study.OUT / "phase3" / f"choice_{args.label}.json"
        summ = study.OUT / "phase3" / f"summary_{args.label}.csv"
        if choice.exists() and summ.exists():
            pick = json.loads(choice.read_text())["choice"]
            p0 = float(pd.read_csv(summ, index_col=0).loc[pick, "recall_20"])
        else:
            p0 = 0.35
    rng = np.random.default_rng(seeds.POWER)
    mean_pos = float(np.mean(per_date))
    rows = []
    for d in DELTAS:
        pw, half = simulate(tmpl, p0, d, args.sims, args.boot, rng, args.loss)
        rows.append({"delta_recall": d, "power": pw, "files_per_date": d * mean_pos,
                     "ci_half_width": half, "loss": args.loss, "p0": p0, "sims": args.sims})
        print(f"  delta {d:.2f} (about {d * mean_pos:.1f} files per test date): power {pw:.2f}, interval +-{half:.3f}", flush=True)
    res = pd.DataFrame(rows)
    res.to_csv(out / f"power_{args.label}.csv", index=False)
    ok = res[res.power >= 0.8]
    print(f"\n{len(tmpl)} projects x {TEST_DATES} test dates; reference recall p0 = {p0:.3f}; "
          f"mean positives per dev middle date {mean_pos:.1f} ({args.label})")
    if len(ok):
        print(f"Smallest detectable difference (power >= 0.8): {ok.delta_recall.min():.2f} recall "
              f"= about {ok.files_per_date.min():.1f} files per test date. Set the win rule at least this large.")
    else:
        print("No difference in the grid reaches power 0.8: the test cannot confirm a gain of 0.20 or less.")


if __name__ == "__main__":
    main()
