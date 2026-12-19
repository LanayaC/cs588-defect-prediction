"""Shared command-line options and loaders for the methodology-v2 runners in 04_eval/.

Options (all runners):
  --projects P [P ...]   default: the 12 method projects (common.METHOD_PROJECTS)
  --pilot                manifoldcf and cayenne instead, with the old `label` (they have no hand labels)
  --label L              label_clean (default, change M2) or label (the looser draft label)
  --boot N               bootstrap replicates for intervals (default stats.N_BOOT)
  --learner, --ranking   the base model; default: PROTOCOL.md `base_learner` and `ranking`, else the choice
                         in <out>/phase3/choice_<label>.json, else small/per_line
  --training T           per_project: each project's model is trained on its own earlier dates;
                         all_projects: one model, trained on the earlier dev dates of ALL the projects of the run
                         (calendar time), shared by every project evaluated on a date.
                         Default: PROTOCOL.md `training`, else per_project
  --out DIR              output folder instead of outputs/study/ (also where Phase-3's choice is read from)
Outputs go to outputs/study/<runner>/ (git-ignored), with the label and project set in the file names.
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "03_models"))
sys.path.insert(0, str(ROOT))
import protocol  # noqa: E402
import stats  # noqa: E402
from dev_data import FACTS, METHOD_PROJECTS, PILOT_PROJECTS, REPO, load_dev  # noqa: E402,F401

OUT = REPO / "outputs" / "study"
TRAINING = ("per_project", "all_projects")


def parser(desc: str) -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=desc)
    p.add_argument("--projects", nargs="+", default=None)
    p.add_argument("--pilot", action="store_true")
    p.add_argument("--label", default=None, choices=["label", "label_clean"])
    p.add_argument("--boot", type=int, default=stats.N_BOOT)
    p.add_argument("--learner", default=None)
    p.add_argument("--ranking", default=None)
    p.add_argument("--training", default=None, choices=TRAINING)
    p.add_argument("--out", default=None)
    return p


def given(s: dict, key: str):
    """A PROTOCOL.md setting, or None while it is missing or TBD."""
    return s.get(key) if s.get(key) not in (None, "", "TBD") else None


def protocol_settings() -> dict:
    """PROTOCOL.md's Settings block, or {} when it is missing or unreadable."""
    try:
        return protocol.settings()
    except SystemExit:
        return {}


def resolve(args):
    """Fill projects, label, training, output folder, learner and ranking; returns args."""
    global OUT
    if getattr(args, "out", None):
        OUT = Path(args.out).resolve()
    if args.pilot:
        args.projects = args.projects or PILOT_PROJECTS
        args.label = args.label or "label"
    args.projects = args.projects or METHOD_PROJECTS
    args.label = args.label or "label_clean"
    s = protocol_settings()
    args.training = getattr(args, "training", None) or given(s, "training") or "per_project"
    if args.training not in TRAINING:
        raise SystemExit(f"training must be one of {TRAINING}, not {args.training!r}")
    choice = OUT / "phase3" / f"choice_{args.label}.json"
    picked = json.loads(choice.read_text()) if choice.exists() else {}
    args.learner = args.learner or given(s, "base_learner") or picked.get("learner") or "small"
    args.ranking = args.ranking or given(s, "ranking") or picked.get("ranking") or "per_line"
    return args


def training_rows(frames, training: str):
    """harness.evaluate's extra arguments for a training mode. frames: the dev rows of every project of the
    run (dict or list). all_projects: one shared pool and one shared model cache (a model is fit once per
    date and columns); per_project: nothing (each project trains on its own rows).
    Build it again whenever the rows change (e.g. a shuffle), so no model is reused across them."""
    if training == "per_project":
        return {}
    pool = pd.concat(list(frames.values()) if isinstance(frames, dict) else list(frames), ignore_index=True)
    return {"train_df": pool, "fit_cache": {}}


def out_dir(name: str) -> Path:
    d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    return d


def load(project: str, label: str, extra_columns=()):
    return load_dev(project, ["oldest", "middle"], extra_columns=extra_columns, label=label)


def middle_dates(df):
    return sorted(df.loc[df.group_name == "middle", "date"].unique())
