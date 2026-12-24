"""Reproducibility checks: seeds recorded in one place, pins and checksum files well formed.
Usage: .venv/Scripts/python.exe -m pytest test_repro.py -q
"""
import json
import re
import sys
from pathlib import Path

import seeds

REPO = Path(__file__).resolve().parent


def text(rel):
    return (REPO / rel).read_text(encoding="utf-8")


def test_eda_seeds_equal_the_recorded_ones():
    assert set(re.findall(r"default_rng\((\d+)\)", text("01_data/eda/03_snapshot_eda.py"))) == {str(seeds.EDA_RANDOM)}
    assert re.findall(r"random_state=(\d+)", text("01_data/eda/04_lineage_check.py")) == [str(seeds.LINEAGE_SAMPLE)]


def test_our_scripts_take_their_seeds_from_seeds_py():
    for rel in ["03_models/learners.py", "04_eval/harness.py", "04_eval/budget.py", "02_llm/keyword_counts.py"]:
        src = text(rel)
        assert "import seeds" in src and not re.search(r"(random_state=|default_rng\()\d", src), rel
    cfg = json.loads(text("02_llm/llm_config.json"))
    assert cfg["engine"]["seed"] == cfg["sampling"]["seed"] == seeds.VLLM


def test_python_version_and_lock_file():
    want = text(".python-version").strip()
    assert ".".join(map(str, sys.version_info[:3])) == want, f"run with Python {want}"
    lines = [x for x in text("requirements.lock").splitlines() if x and not x.startswith("#")]
    assert lines and all(re.fullmatch(r"[A-Za-z0-9_.\-\[\]]+==[^=\s]+", x) for x in lines)


def test_checksum_file_lists_every_data_file():
    rows = [x.split("  ", 1) for x in text("01_data/data_checksums.sha256").splitlines() if x and not x.startswith("#")]
    assert rows and all(len(h) == 64 for h, _ in rows)
    listed = {p for _, p in rows}
    on_disk = {f"{d}/{f.name}" for d in ("data/export", "data/processed") if (REPO / d).exists()
               for f in (REPO / d).iterdir() if f.is_file()}
    assert on_disk <= listed, f"not in the checksum file: {sorted(on_disk - listed)}"


def test_the_dump_build_covers_every_study_project():
    sys.path.insert(0, str(REPO / "01_data" / "eda"))
    import common
    import reproduce
    assert reproduce.STUDY_PROJECTS == common.STUDY_PROJECTS
