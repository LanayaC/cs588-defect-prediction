"""Shared helpers for the EDA (and later the pipeline).

- production_java(path): which files count as production Java (paper, Sec. 3.1)
- prediction_dates(first_commit, data_end): 1 Jan / 1 Jul dates and the
  oldest / middle / newest split (paper, Sec. 3.1, Table 2)
"""
import os
import re
from datetime import datetime
from pathlib import Path

import pandas as pd
from pymongo import MongoClient

DB_NAME = "smartshark_2_2"
# Chosen 2026-11-26 by the paper's rule (most validated bug fixes touching
# production Java); kylin skipped: only 4 usable dates, none for training.
PROJECTS = ["manifoldcf", "cayenne"]
BACKUP_PROJECTS = ["tika", "nutch"]
# methodology-v2 (IMPLEMENTED_METHODOLOGY.md, change M1): the study now runs on the 12 hand-labelled
# projects with enough clean-buggy files (01_data/release_files/README.md). manifoldcf and cayenne are
# the pilot, whose test dates were opened early. PROJECTS stays the pilot: the EDA scripts run on it, and
# extract_repos.py and build_snapshots.py build it when no project is named.
PILOT_PROJECTS = ["manifoldcf", "cayenne"]
METHOD_PROJECTS = ["ant-ivy", "commons-math", "wss4j", "commons-configuration", "commons-vfs", "opennlp",
                   "commons-compress", "parquet-mr", "giraph", "commons-jcs", "commons-net", "santuario-java"]
STUDY_PROJECTS = METHOD_PROJECTS + PILOT_PROJECTS
REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "outputs" / "eda"          # git-ignored
OUT.mkdir(parents=True, exist_ok=True)


MONGO_PORT = int(os.environ.get("SMARTSHARK_MONGO_PORT", "27017"))   # e.g. 27018 for the 4.4 restore


def db():
    return MongoClient(f"mongodb://127.0.0.1:{MONGO_PORT}")[DB_NAME]


# ---- production Java filter --------------------------------------------------
# Each rule has a name so step 3 can count what it removes.
EXCLUDE_RULES = {
    "test_dir": re.compile(r"(^|/)(src/)?(test|tests|testing|it|itests?|test-?suite|testcases?)(/|$)", re.I),
    "test_name": re.compile(r"(^|/)(Test[^/]*|[^/]*(Test|Tests|TestCase|IT))\.java$"),
    "example_dir": re.compile(r"(^|/)(examples?|samples?|demos?|tutorials?)(/|$)", re.I),
    "generated_dir": re.compile(r"(^|/)(generated|gen-src|target|build)(/|$)", re.I),
    # Cayenne cgen writes entity superclasses as _Name.java (checked by hand in step 3)
    "generated_name": re.compile(r"(^|/)_[A-Z]\w*\.java$"),
    "benchmark_dir": re.compile(r"(^|/)(benchmarks?|jmh|perf|[\w-]*profiler)(/|$)", re.I),
    "site_doc_dir": re.compile(r"(^|/)(site|xdocs|docs?)(/|$)", re.I),

    # ---- RULE 3 (hand-labelled-data branch): folders that hold code which is not the product.
    # Each pattern matches one whole folder name anywhere in the path, case-insensitive.
    # Sandboxes are unreleased side projects kept in the repo.
    # e.g. commons-jcs `sandbox/yajcache/...` (1,228 rows), commons-vfs `sandbox/...` (352 rows)
    "sandbox_dir": re.compile(r"(^|/)[\w.-]*sandbox[\w.-]*(/|$)", re.I),
    # Experimental code is a trial that is not part of the released library.
    # e.g. commons-math `src/experimental/...` (282 rows), commons-jcs `src/experimental/...` (655 rows)
    "experimental_dir": re.compile(r"(^|/)[\w.-]*experimental[\w.-]*(/|$)", re.I),
    # Proposals are design drafts for a possible future version.
    # e.g. commons-net `proposal/ftp2/src/java/...` (66 rows)
    "proposal_dir": re.compile(r"(^|/)proposals?(/|$)", re.I),
    # User-guide code is documentation that happens to be written in Java.
    # e.g. commons-math `src/userguide/java/...` (127 rows)
    "userguide_dir": re.compile(r"(^|/)user-?guide(/|$)", re.I),
    # Templates are inputs to a code generator, not compiled product code.
    # e.g. giraph `giraph-core/templates/...` (46 rows)
    "template_dir": re.compile(r"(^|/)templates?(/|$)", re.I),
    # Test data is input for tests, even when it is a .java file.
    # e.g. commons-vfs `src/test-data/code/...` (8 rows)
    "test_data_dir": re.compile(r"(^|/)test[-_]?data(/|$)", re.I),
    # More names for folders of generated sources (the first generated_dir rule only knows
    # `generated`, `gen-src`, `target`, `build`). No hits in the 21 projects today; kept so a
    # new project with `generated-sources/` or `src-gen/` is handled the same way.
    "generated_dir_2": re.compile(r"(^|/)(generated[-_]\w+|src[-_]gen|gen[-_]java)(/|$)", re.I),
    # Vendored libraries and stubs are someone else's code, copied in so the project compiles.
    # e.g. manifoldcf `connectors/*/build-stub/...` (1,387 rows of stub classes for closed SDKs)
    "vendor_dir": re.compile(r"(^|/)(vendor|vendored|third[-_]?party|thirdparty|[\w-]*stubs?)(/|$)", re.I),
}


# ---- RULE 3, second part: generated code found by its content -----------------------
# Generated files often sit in normal source folders next to hand-written code, so no folder
# rule can find them. Code generators write a signature into the file header; a .java file
# whose first 60 lines contain one of these signatures is generated and not production code.
# e.g. cayenne `.../exp/parser/ExpressionParser.java` ("Generated By:JJTree&JavaCC"), giraph's
# primitive-type classes ("AUTO-GENERATED class"), wss4j's JAXB bindings, opennlp's Snowball
# stemmers. Hand-written files next to them (cayenne's ASTxxx.java) have no signature and stay.
GENERATED_CODE_MARKER = re.compile(
    r"Generated By:\s*(JavaCC|JJTree)"                       # JavaCC / JJTree parsers
    r"|generated by the JavaTM Architecture for XML Binding"  # JAXB (xjc)
    r"|auto-generated from WSDL"                             # Axis WSDL2Java
    r"|generated automatically by the Snowball"              # Snowball stemmers
    r"|AUTO-GENERATED (class|file)"                          # template generators (giraph)
    r"|@(javax\.annotation\.)?Generated\s*\("                # @Generated annotation
    r"|DO NOT EDIT")
GENERATED_MARKER_LINES = 60


def is_generated_code(text: str) -> bool:
    """True if the file's first GENERATED_MARKER_LINES lines carry a code-generator signature."""
    return bool(GENERATED_CODE_MARKER.search("\n".join(text.splitlines()[:GENERATED_MARKER_LINES])))


def exclusion_reason(path: str):
    """Name of the first rule that excludes a .java path, or None if production (by path;
    the generated-code marker needs the file content and is applied in build_snapshots.py)."""
    for name, rx in EXCLUDE_RULES.items():
        if rx.search(path):
            return name
    return None


def production_java(path: str) -> bool:
    return path.endswith(".java") and exclusion_reason(path) is None


# Same filter as a MongoDB $regex, for pre-filtering inside aggregations
# (Python production_java() stays the source of truth).
JAVA_REGEX = r"\.java$"


# ---- prediction dates ------------------------------------------------------------
def _half_year_dates(start: datetime, end: datetime):
    y = start.year
    out = []
    while True:
        for m in (1, 7):
            d = datetime(y, m, 1)
            if d > end:
                return out
            if d >= start:
                out.append(d)
        y += 1


def _add_months(d: datetime, months: int) -> datetime:
    # pandas clamps the day (31 Mar - 1 month = 28/29 Feb)
    return (pd.Timestamp(d) + pd.DateOffset(months=months)).to_pydatetime()


def prediction_dates(first_commit: datetime, data_end: datetime):
    """Usable dates: >= first_commit + 2 years, and date + 6 months <= data_end."""
    start = _add_months(first_commit, 24)
    last_ok = _add_months(data_end, -6)
    return _half_year_dates(start, last_ok)


def split_dates(dates):
    """Newest 3 = final test; of the rest, earliest floor(60%) = oldest, rest = middle."""
    if len(dates) < 5:
        return {"oldest": [], "middle": [], "newest": dates[-3:]}
    test = dates[-3:]
    rest = dates[:-3]
    k = int(len(rest) * 0.6)
    return {"oldest": rest[:k], "middle": rest[k:], "newest": test}
