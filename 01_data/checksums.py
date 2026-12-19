"""SHA-256 checksums of every data file the study reads (data/export, data/processed).

The list is committed as 01_data/data_checksums.sha256 (checksums only, no data), so anyone
with the data zip can confirm they have the exact files. See 01_data/PROVENANCE.md.
Usage:
  .venv/Scripts/python.exe 01_data/checksums.py --check   exit 1 if a file is missing or differs
  .venv/Scripts/python.exe 01_data/checksums.py --write   after a deliberate rebuild of the data
"""
import hashlib
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DIRS = ["data/export", "data/processed"]
LIST = REPO / "01_data" / "data_checksums.sha256"
HEADER = ("# sha256  path (relative to the repo root). Data built by 01_data/build_snapshots.py and\n"
          "# 01_data/export_tables.py from SmartSHARK 2.2 small; see 01_data/PROVENANCE.md.\n")


def file_sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def current() -> dict:
    return {f"{d}/{f.name}": file_sha256(f) for d in DIRS for f in sorted((REPO / d).iterdir()) if f.is_file()}


def recorded() -> dict:
    rows = [x.split("  ", 1) for x in LIST.read_text(encoding="utf-8").splitlines() if x and not x.startswith("#")]
    return {p: h for h, p in rows}


def main(argv):
    if "--write" in argv:
        cur = current()
        LIST.write_text(HEADER + "".join(f"{h}  {p}\n" for p, h in cur.items()), encoding="utf-8", newline="\n")
        print(f"wrote {len(cur)} checksums to {LIST.relative_to(REPO)}")
        return 0
    want, bad = recorded(), 0
    for p, h in want.items():
        f = REPO / p
        status = "MISSING" if not f.exists() else ("OK" if file_sha256(f) == h else "DIFFERS")
        bad += status != "OK"
        print(f"  {status:8s} {p}")
    print(f"{len(want) - bad} of {len(want)} data files match {LIST.relative_to(REPO)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
