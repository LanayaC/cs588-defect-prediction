"""Step 2: prediction dates per group (Table 2) and activity timelines.

Uses only commit/issue timestamps (no labels), so it is safe for test dates.
Usage: .venv/Scripts/python.exe 01_data/eda/02_timeline.py
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from common import OUT, PROJECTS, db, prediction_dates, split_dates

D = db()


def main():
    rows, fig, axes = [], *plt.subplots(len(PROJECTS), 1, figsize=(10, 3.2 * len(PROJECTS)))
    for ax, name in zip(axes, PROJECTS):
        pid = D.project.find_one({"name": name})["_id"]
        vcs = [v["_id"] for v in D.vcs_system.find({"project_id": pid})]
        its = [i["_id"] for i in D.issue_system.find({"project_id": pid})]
        commits = pd.DataFrame(list(D.commit.find(
            {"vcs_system_id": {"$in": vcs}}, {"committer_date": 1, "author_date": 1})))
        issues = pd.DataFrame(list(D.issue.find(
            {"issue_system_id": {"$in": its}}, {"created_at": 1})))

        first, last = commits.committer_date.min(), commits.committer_date.max()
        dates = prediction_dates(first.to_pydatetime(), last.to_pydatetime())
        g = split_dates(dates)
        for grp, ds in g.items():
            rows.append({"project": name, "group": grp, "first": ds[0].date(),
                         "last": ds[-1].date(), "n_dates": len(ds)})

        # label windows: each must end exactly on the next date
        for a, b in zip(dates, dates[1:]):
            assert (pd.Timestamp(a) + pd.DateOffset(months=6)) == pd.Timestamp(b)

        # odd timestamps: author date far from committer date, or outside the span
        gap = (commits.committer_date - commits.author_date).abs().dt.days
        print(f"{name}: {len(commits)} commits {first.date()}..{last.date()}, "
              f"{len(issues)} issues {issues.created_at.min().date()}..{issues.created_at.max().date()}, "
              f"author/committer date gap >30 days: {(gap > 30).sum()}")

        cm = commits.set_index("committer_date").resample("MS").size()
        im = issues.dropna().set_index("created_at").resample("MS").size()
        ax.plot(cm.index, cm.values, label="commits / month")
        ax.plot(im.index, im.values, label="issues created / month", alpha=0.8)
        colors = {"oldest": "#4c72b0", "middle": "#dd8452", "newest": "#c44e52"}
        for grp, ds in g.items():
            for d in ds:
                ax.axvline(d, color=colors[grp], lw=0.8, alpha=0.6)
        ax.set_title(f"{name}: lines = prediction dates (blue oldest, orange middle, red final test)")
        ax.legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "02_timeline.png", dpi=120)

    t2 = pd.DataFrame(rows)
    t2.to_csv(OUT / "02_table2_dates.csv", index=False)
    print(t2.to_string(index=False))


if __name__ == "__main__":
    main()
