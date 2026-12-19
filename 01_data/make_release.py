"""Make the hand-over folder release_hand_labelled/ from data/processed, check it, and zip it.

Contents:
  parquet/snapshots_<project>.parquet   the final snapshot file per project (copied as is)
  csv/snapshots_<project>.csv           the same rows as CSV (list columns as JSON arrays)
  README.md, DATA_SUMMARY.md, DATA_RULES.md, DATA_COLUMNS.md, KNOWN_LIMITS.md, example.py
  SHA256SUMS.txt                        checksum of every other file in the folder
Then loads every file once and checks: no empty file, no missing value except the three label columns on
the newest dates, no duplicate rows, CSV = parquet. Finally writes release_hand_labelled.zip next to it.
Also writes data/processed/SHA256SUMS.txt for the final data files.

Usage: python 01_data/make_release.py
Output of the checks: 01_data/checks/output/release_check.txt
"""
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
REL = ROOT / "release_hand_labelled"
ZIP = ROOT / "release_hand_labelled.zip"
DOCS = ["README.md", "DATA_SUMMARY.md", "DATA_RULES.md", "DATA_COLUMNS.md", "KNOWN_LIMITS.md", "example.py"]
LABELS = ["label", "label_clean", "label_clean_checked"]
LISTS = ["llm_fix_commits", "llm_recent_commits", "label_fix_commits", "label_clean_fix_commits"]
# (the last two since methodology-v2; older snapshot files do not have them)
P21 = ["ant-ivy", "commons-math", "wss4j", "commons-vfs", "commons-configuration", "opennlp", "santuario-java",
       "commons-compress", "commons-net", "commons-jcs", "giraph", "parquet-mr", "commons-collections",
       "commons-bcel", "commons-io", "gora", "commons-scxml", "commons-validator", "commons-digester",
       "manifoldcf", "cayenne"]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_sums(folder, files):
    lines = [f"{sha256(folder / f)}  {f}" for f in files]
    (folder / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def to_csv(df, path):
    out = df.copy()
    for c in [c for c in LISTS if c in out]:
        out[c] = out[c].apply(lambda v: json.dumps(list(v)))
    out.to_csv(path, index=False, lineterminator="\n", date_format="%Y-%m-%dT%H:%M:%S")


def read_csv(path):
    df = pd.read_csv(path, dtype={"file_id": str, "group": str, "blob": str, "snapshot_commit": str},
                     parse_dates=["date", "first_commit"], keep_default_na=False, na_values=[""])
    for c in [c for c in LISTS if c in df]:
        df[c] = df[c].apply(json.loads)
    return df


def problems(df, name):
    """Empty file, missing values outside the newest-date labels, duplicate rows."""
    out = []
    if df.empty:
        out.append(f"{name}: no rows")
    newest = df.group_name == "newest"
    for c in df.columns:
        na = df[c].isna()
        if c in LABELS:
            if na[~newest].any():
                out.append(f"{name}: {int(na[~newest].sum())} missing `{c}` on labelled dates")
            if (~na[newest]).any():
                out.append(f"{name}: {int((~na[newest]).sum())} `{c}` values on newest dates (should be empty)")
        elif na.any():
            out.append(f"{name}: {int(na.sum())} missing `{c}`")
    flat = df.assign(**{c: df[c].apply(tuple) for c in LISTS if c in df})
    for what, d in [("full rows", flat.duplicated()), ("(date, path)", df.duplicated(["date", "path"])),
                    ("(date, file_id)", df.duplicated(["date", "file_id"]))]:
        if d.any():
            out.append(f"{name}: {int(d.sum())} duplicate {what}")
    return out


if __name__ == "__main__":
    # checksum file for the final data
    data_files = sorted(f.name for f in DATA.iterdir() if f.is_file() and f.name != "SHA256SUMS.txt")
    write_sums(DATA, data_files)

    if REL.exists():
        shutil.rmtree(REL)
    (REL / "parquet").mkdir(parents=True)
    (REL / "csv").mkdir()
    for p in P21:
        shutil.copy2(DATA / f"snapshots_{p}.parquet", REL / "parquet" / f"snapshots_{p}.parquet")
        to_csv(pd.read_parquet(DATA / f"snapshots_{p}.parquet"), REL / "csv" / f"snapshots_{p}.csv")
    for f in ["DATA_SUMMARY.md", "DATA_RULES.md", "DATA_COLUMNS.md", "KNOWN_LIMITS.md"]:
        shutil.copy2(ROOT / "01_data" / f, REL / f)
    for f in ["README.md", "example.py"]:
        shutil.copy2(ROOT / "01_data" / "release_files" / f, REL / f)
    files = sorted(str(f.relative_to(REL)).replace("\\", "/") for f in REL.rglob("*") if f.is_file())
    write_sums(REL, files)

    # load every file once and check it
    report, bad = [], []
    for f in sorted(REL.rglob("*")):
        if not f.is_file():
            continue
        rel = str(f.relative_to(REL)).replace("\\", "/")
        if f.stat().st_size == 0:
            bad.append(f"{rel}: empty file")
        if f.suffix == ".parquet":
            df = pd.read_parquet(f)
            bad += problems(df, rel)
            report.append(f"{rel:<55} {len(df):>7} rows  {df.shape[1]} columns  "
                          f"label=1: {int(df.label.sum())}  label_clean=1: {int(df.label_clean.sum())}")
        elif f.suffix == ".csv":
            df = read_csv(f)
            bad += problems(df, rel)
            pq = pd.read_parquet(REL / "parquet" / f.name.replace(".csv", ".parquet"))
            same = (len(df) == len(pq) and list(df.columns) == list(pq.columns)
                    and (df.path == pq.path).all() and (df.date == pq.date).all()
                    and df.label.fillna(-1).astype(int).eq(pq.label.fillna(-1).astype(int)).all()
                    and df.label_clean.fillna(-1).astype(int).eq(pq.label_clean.fillna(-1).astype(int)).all()
                    and (df.llm_fix_commits.apply(list) == pq.llm_fix_commits.apply(list)).all())
            if not same:
                bad.append(f"{rel}: differs from the parquet file")
            report.append(f"{rel:<55} {len(df):>7} rows  {df.shape[1]} columns  same as parquet: {same}")
        else:
            text = f.read_text(encoding="utf-8")
            report.append(f"{rel:<55} {len(text.splitlines()):>7} lines")
    for line in (REL / "SHA256SUMS.txt").read_text().splitlines():
        h, name = line.split("  ", 1)
        if sha256(REL / name) != h:
            bad.append(f"{name}: checksum does not match")
    # the example must run
    ex = subprocess.run([sys.executable, "example.py"], cwd=REL, capture_output=True, text=True)
    report += ["", "example.py output:", ex.stdout.strip() or ex.stderr.strip()]
    if ex.returncode:
        bad.append("example.py failed")

    if ZIP.exists():
        ZIP.unlink()
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(REL.rglob("*")):
            if f.is_file():
                z.write(f, Path(REL.name) / f.relative_to(REL))
    with zipfile.ZipFile(ZIP) as z:
        zip_ok = z.testzip() is None and len(z.namelist()) == len(files) + 1
    report += ["", f"zip: {ZIP.name} {ZIP.stat().st_size / 1e6:.1f} MB, {len(files) + 1} files, intact: {zip_ok}"]
    if not zip_ok:
        bad.append("zip check failed")
    report += ["", "PROBLEMS:" if bad else "ALL CHECKS PASSED: no empty files, no missing values outside the "
               "newest-date labels, no duplicate rows, CSV = parquet, checksums match, example runs."] + bad
    text = "\n".join(report)
    print(text)
    (ROOT / "01_data" / "checks" / "output" / "release_check.txt").write_text(text + "\n", encoding="utf-8")
