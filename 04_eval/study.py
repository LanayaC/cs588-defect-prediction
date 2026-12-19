"""Shared command-line options and loaders for the methodology-v2 runners in 04_eval/.

Options (all runners):
  --projects P [P ...]   default: the 12 method projects (common.METHOD_PROJECTS)
  --pilot                manifoldcf and cayenne instead, with the old `label` (they have no hand labels)
  --label L              label_clean (default, change M2) or label (the looser draft label)
  --boot N               bootstrap replicates for intervals (default stats.N_BOOT)
  --learner, --ranking   the Phase-3 choice; default: read from PROTOCOL.md settings, else small/per_line
Outputs go to outputs/study/<runner>/ (git-ignored), with the label and project set in the file names.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "03_models"))
sys.path.insert(0, str(ROOT))
import protocol  # noqa: E402
import stats  # noqa: E402
from dev_data import FACTS, METHOD_PROJECTS, PILOT_PROJECTS, REPO, load_dev  # noqa: E402,F401

OUT = REPO / "outputs" / "study"


def parser(desc: str) -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=desc)
    p.add_argument("--projects", nargs="+", default=None)
    p.add_argument("--pilot", action="store_true")
    p.add_argument("--label", default=None, choices=["label", "label_clean"])
    p.add_argument("--boot", type=int, default=stats.N_BOOT)
    p.add_argument("--learner", default=None)
    p.add_argument("--ranking", default=None)
    return p


def resolve(args):
    """Fill projects, label, learner and ranking; returns args."""
    if args.pilot:
        args.projects = args.projects or PILOT_PROJECTS
        args.label = args.label or "label"
    args.projects = args.projects or METHOD_PROJECTS
    args.label = args.label or "label_clean"
    s = {}
    try:
        s = protocol.settings()
    except SystemExit:
        pass
    choice = OUT / "phase3" / f"choice_{args.label}.json"
    picked = json.loads(choice.read_text()) if choice.exists() else {}
    args.learner = args.learner or (s.get("base_learner") if s.get("base_learner") not in (None, "", "TBD") else None) \
        or picked.get("learner") or "small"
    args.ranking = args.ranking or (s.get("ranking") if s.get("ranking") not in (None, "", "TBD") else None) \
        or picked.get("ranking") or "per_line"
    return args


def out_dir(name: str) -> Path:
    d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    return d


def load(project: str, label: str, extra_columns=()):
    return load_dev(project, ["oldest", "middle"], extra_columns=extra_columns, label=label)


def middle_dates(df):
    return sorted(df.loc[df.group_name == "middle", "date"].unique())
