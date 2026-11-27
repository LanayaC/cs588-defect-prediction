"""Extract the chosen projects' git repositories from the SmartSHARK release
(GridFS bucket `repository_data`) into data/repos/<project>/<project>.
Usage: .venv/Scripts/python.exe 01_data/extract_repos.py [project ...]
"""
import sys
import tarfile
from pathlib import Path

import gridfs

sys.path.insert(0, str(Path(__file__).parent / "eda"))
from common import BACKUP_PROJECTS, PROJECTS, REPO, db  # noqa: E402


def main(projects):
    fs = gridfs.GridFS(db(), collection="repository_data")
    for p in projects:
        dest = REPO / "data" / "repos" / p
        if (dest / p / ".git").exists():
            print(f"{p}: already extracted, skipped (delete {dest.relative_to(REPO)} to redo)")
            continue
        dest.mkdir(parents=True, exist_ok=True)
        f = fs.find_one({"filename": f"{p}.tar.gz"})
        if f is None:
            print(f"{p}: no repository archive in the release")
            continue
        with tarfile.open(fileobj=f, mode="r:gz") as tar:
            tar.extractall(dest, filter="data")
        print(f"{p}: {f.length / 1e6:.0f} MB -> {dest.relative_to(REPO)}")


if __name__ == "__main__":
    main(sys.argv[1:] or PROJECTS)
