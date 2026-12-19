"""Step 0: inventory of the restored SmartSHARK 2.2 database.

Prints every collection with its document count, and, for the collections the
paper relies on, the field names (with types and fill rate) seen in a sample.
Read-only. Usage: .venv/Scripts/python.exe 01_data/eda/00_schema.py
"""
import os
from collections import Counter, defaultdict

from pymongo import MongoClient

PORT = os.environ.get("SMARTSHARK_MONGO_PORT", "27017")   # e.g. 27018 for the 4.4 restore
DB = MongoClient(f"mongodb://127.0.0.1:{PORT}")["smartshark_2_2"]
KEY_COLLECTIONS = [
    "project", "vcs_system", "issue_system", "commit", "file_action", "file",
    "issue", "issue_comment", "event", "people", "identity",
]
SAMPLE = 2000


def flatten(doc, prefix=""):
    for k, v in doc.items():
        name = f"{prefix}{k}"
        if isinstance(v, dict) and v:
            yield from flatten(v, name + ".")
        else:
            yield name, type(v).__name__, v


def describe(coll):
    present, types = Counter(), defaultdict(Counter)
    n = 0
    for doc in DB[coll].aggregate([{"$sample": {"size": SAMPLE}}]):
        n += 1
        for name, t, v in flatten(doc):
            if v not in (None, [], "", {}):
                present[name] += 1
            types[name][t] += 1
    print(f"\n## {coll}  (sample {n})")
    for name in sorted(types):
        ts = ",".join(t for t, _ in types[name].most_common(3))
        print(f"  {name:<45} {ts:<25} filled {present[name] / max(n, 1):6.1%}")


if __name__ == "__main__":
    print("# collections")
    for c in sorted(DB.list_collection_names()):
        print(f"  {c:<40} {DB[c].estimated_document_count():>12,}")
    for c in KEY_COLLECTIONS:
        if c in DB.list_collection_names():
            describe(c)
        else:
            print(f"\n## {c}: MISSING")
