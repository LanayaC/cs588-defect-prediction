"""Run the real build (01_data/build_snapshots.py, unchanged) but write its output to another folder.

Used for the determinism check: a second full rebuild, compared file by file with data/processed.
Usage: python 01_data/checks/rebuild_to_folder.py <out_dir> [project ...]   (SMARTSHARK_MONGO_PORT=27018)
Reads MongoDB and the git repos only; writes only to <out_dir>.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build_snapshots as bs  # noqa: E402

if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    bs.PROCESSED = out
    for p in sys.argv[2:] or bs.PROJECTS:
        bs.build(p)
