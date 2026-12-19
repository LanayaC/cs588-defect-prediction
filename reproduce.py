"""Run every stage of the study in order. See "How to reproduce" in README.md.

  python reproduce.py                   all stages from the data zip (env ... final-test; see PLAN.md)
  python reproduce.py --from-dump       start from the SmartSHARK dump (MongoDB 4.4; hours, ~65 GB)
  python reproduce.py --list            list the stages
  python reproduce.py --only tests      one stage
  python reproduce.py --from base-model --to keyword-facts
  python reproduce.py --with-reports    also the open-report arm (M8; not part of this version of the study)

Run it with the project interpreter (.venv/Scripts/python.exe on Windows, .venv/bin/python
elsewhere). Stops at the first failing stage. llm-run needs the GPU machine unless every LLM
response is already saved (exit code 2 otherwise); without a GPU, 02_llm/run_openrouter.py is the hosted
alternative (another model: a reported deviation, see 02_llm/LLM_RUN.md).
The newest 3 dates stay closed: no stage reads their labels (the snapshots hold none).
"""
import hashlib
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent
PY = sys.executable
DUMP = REPO / "data" / "raw" / "smartshark_2_2_small.agz"
DUMP_MD5 = "3603ff0ad49ce74517c149c3f6dffcaa"
PLATFORM_ONLY = {"pywinpty"}          # in the lock (Windows) but not installable elsewhere
TESTS = ["test_repro.py", "01_data/eda/test_eda.py", "02_llm/test_items.py", "02_llm/test_inputs.py",
         "02_llm/test_llm.py", "02_llm/test_reports.py", "04_eval/test_metrics.py", "04_eval/test_study.py"]


def py(script, *args):
    return [PY, script, *args]


def check_env():
    want = (REPO / ".python-version").read_text().strip()
    have = ".".join(map(str, sys.version_info[:3]))
    if have != want:
        raise SystemExit(f"Python {have}; the study pins {want} (.python-version)")
    lock = {x.split("==")[0].lower(): x for x in (REPO / "requirements.lock").read_text().splitlines()
            if x and not x.startswith("#")}
    freeze = subprocess.run([PY, "-m", "pip", "freeze", "--all"], capture_output=True, text=True, check=True)
    have = {x.split("==")[0].lower(): x for x in freeze.stdout.splitlines() if "==" in x}
    diff = sorted(f"{lock.get(k, '-')}  vs installed  {have.get(k, '-')}" for k in set(lock) | set(have)
                  if lock.get(k) != have.get(k) and k not in PLATFORM_ONLY)
    if diff:
        raise SystemExit("installed packages differ from requirements.lock:\n  " + "\n  ".join(diff))
    print(f"Python {want}; {len(have)} packages match requirements.lock")


def check_dump_md5():
    h = hashlib.md5()
    with open(DUMP, "rb") as f:
        for block in iter(lambda: f.read(1 << 24), b""):
            h.update(block)
    if h.hexdigest() != DUMP_MD5:
        raise SystemExit(f"{DUMP.name}: MD5 {h.hexdigest()} != published {DUMP_MD5}")
    print(f"{DUMP.name}: MD5 OK")


def download_tokenizer():
    sys.path.insert(0, str(REPO / "02_llm"))
    import llm
    from huggingface_hub import hf_hub_download
    cfg = llm.load_config()
    for f in ("tokenizer.json", "tokenizer_config.json", "generation_config.json", "config.json"):
        p = llm.TOKENIZER_DIR / f
        if not p.exists() or llm.sha256(p.read_bytes()) != cfg["files_sha256"][f]:
            hf_hub_download(cfg["model"], f, revision=cfg["revision"], local_dir=str(llm.TOKENIZER_DIR))
        if llm.sha256(p.read_bytes()) != cfg["files_sha256"][f]:
            raise SystemExit(f"{p}: SHA-256 differs from llm_config.json")
    print(f"tokenizer files of {cfg['model']}@{cfg['revision'][:12]} present and verified")


def c2_sample_unchanged():
    """06_manual_inputs.py rewrites the frozen C2 sample; it must come out identical."""
    f = REPO / "hand_labels" / "c2_sample_ids.csv"
    committed = subprocess.run(["git", "show", f"HEAD:{f.relative_to(REPO).as_posix()}"], cwd=REPO,
                               capture_output=True, check=True).stdout
    if f.read_bytes().replace(b"\r\n", b"\n") != committed.replace(b"\r\n", b"\n"):
        raise SystemExit("hand_labels/c2_sample_ids.csv changed when rebuilt (seed or data differ)")
    print("C2 sample rebuilt identical to the committed one")


# name -> (description, steps); a step is a command (list) or a Python function
DUMP_STAGES = {
    "dump": ("restore SmartSHARK 2.2 small into MongoDB 4.4 (data/raw/*.agz, see 01_data/README.md)",
             [check_dump_md5, ["bash", "01_data/mongo.sh", "start"], ["bash", "01_data/mongo.sh", "restore"]]),
    "build-data": ("EDA steps 0-2, git repos, snapshots and export tables (needs MongoDB)",
                   [py("01_data/eda/00_schema.py"), py("01_data/eda/01_project_ranking.py"),
                    py("01_data/eda/02_timeline.py"), py("01_data/extract_repos.py"),
                    py("01_data/build_snapshots.py"), py("01_data/export_tables.py", "--csv"),
                    py("01_data/eda/03_snapshot_eda.py"), py("01_data/eda/04_lineage_check.py")]),
}
STAGES = {
    "env": ("Python version and packages match .python-version and requirements.lock", [check_env]),
    "data": ("data files match 01_data/data_checksums.sha256", [py("01_data/checksums.py", "--check")]),
    "tokenizer": ("pinned Qwen3 tokenizer and chat template in data/tokenizer/", [download_tokenizer]),
    "tests": ("all unit tests", [[PY, "-m", "pytest", "-q", *TESTS]]),
    "eda": ("text EDA, C2 sample (must be unchanged), snapshot check",
            [py("01_data/eda/05_text_eda.py"), py("01_data/eda/06_manual_inputs.py"), c2_sample_unchanged,
             py("01_data/eda/07_check_snapshots.py")]),
    "base-model": ("LightGBM base model, trained on the oldest dates", [py("03_models/base_model.py")]),
    "eval-base": ("base model on the middle dates: recall@20% LOC and AP", [py("04_eval/evaluate_base.py")]),
    # ---- methodology-v2 (IMPLEMENTED_METHODOLOGY.md, PLAN.md): the 12 method projects, label_clean
    "project-checks": ("Phase 1: per-project checks of the 12 method projects (dev dates)",
                       [py("01_data/checks/project_checks.py")]),
    "select-base": ("Phase 3: base model and ranking on the dev dates (M4, M6, M7)", [py("04_eval/select_base.py")]),
    "power": ("Phase 2: smallest difference the test can detect -> win rule (M5)", [py("04_eval/power.py")]),
    "keyword-counts": ("keyword frequency of the candidate labels (oldest + middle dates)",
                       [py("02_llm/keyword_counts.py")]),
    "llm-inputs": ("deduplicated LLM inputs, every date, masked and capped", [py("02_llm/build_inputs.py")]),
    "keyword-facts": ("keyword versions of the six facts", [py("02_llm/keyword_facts.py")]),
    "llm-run": ("Qwen answers via the response cache (GPU for missing responses)", [py("02_llm/run_qwen.py")]),
    "history-facts": ("history-text facts per file and date: shares and any (M9, M10)",
                      [py("02_llm/history_facts.py")]),
    "arm-history": ("Phase 5: history-text arm against its controls (M9, M12, M13)",
                    [py("04_eval/arm_controls.py", "--arm", "history")]),
    "budget": ("Phase 6: budget curves, top-scored against random picking, 5-100% of files (M14)",
                [py("04_eval/budget.py", "--arm", "history")]),
    "final-test": ("Phase 7: the test, once; refuses unless PROTOCOL.md is frozen and committed",
                   [py("04_eval/evaluate_final.py")]),
}
# The open-report arm (M8) is left out of this version of the study (2026-12-19, time); its code is kept and
# runs only with --with-reports, after the history arm.
REPORT_STAGES = {
    "open-reports": ("bug reports open on each date, from issue change events (M8, B9)",
                     [py("02_llm/open_reports.py")]),
    "report-coverage": ("GO/NO-GO: share of dev positives fixed for an already-open report (M8)",
                        [py("02_llm/checks/open_report_coverage.py", "--coverage")]),
    "report-inputs": ("candidate files and LLM inputs per open report; non-LLM facts; candidate recall (M8)",
                      [py("02_llm/report_inputs.py"), py("02_llm/report_facts.py"),
                       py("02_llm/checks/open_report_coverage.py", "--candidates")]),
    "report-run": ("Qwen on the report inputs via the response cache (GPU for missing responses)",
                   [py("02_llm/run_qwen.py", "--arm", "reports"), py("02_llm/report_facts.py"),
                    py("02_llm/checks/open_report_coverage.py", "--quality")]),
    "arm-reports": ("Phase 5: open-report arm against its controls (M8, M12, M13)",
                    [py("04_eval/arm_controls.py", "--arm", "reports")]),
}


def run(name, desc, steps):
    print(f"\n=== {name}: {desc}", flush=True)
    t = time.time()
    for s in steps:
        if callable(s):
            s()
            continue
        print("$ " + " ".join(Path(x).name if x == PY else x for x in s), flush=True)
        r = subprocess.run(s, cwd=REPO)
        if r.returncode:
            print(f"\nStage {name} failed (exit {r.returncode}).")
            if name in ("llm-run", "report-run") and r.returncode == 2:
                print("Expected until the LLM responses exist: run this stage on the GPU machine, or use "
                      "02_llm/run_openrouter.py (02_llm/LLM_RUN.md, PLAN.md).")
            sys.exit(r.returncode)
    print(f"--- {name} done in {time.time() - t:.0f} s", flush=True)


def main(argv):
    stages = {**(DUMP_STAGES if "--from-dump" in argv else {}), **STAGES}
    if "--with-reports" in argv:                       # after arm-history, before budget
        names = list(stages)
        cut = names.index("budget")
        stages = {**{n: stages[n] for n in names[:cut]}, **REPORT_STAGES, **{n: stages[n] for n in names[cut:]}}
    if "--list" in argv:
        for n, (d, _) in {**DUMP_STAGES, **STAGES, **REPORT_STAGES}.items():
            tag = "  [--from-dump only]" if n in DUMP_STAGES else "  [--with-reports only]" if n in REPORT_STAGES else ""
            print(f"  {n:15s} {d}{tag}")
        return
    if "--only" in argv and argv[argv.index("--only") + 1] in REPORT_STAGES:
        stages = {**stages, **REPORT_STAGES}
    names = list(stages)
    if "--only" in argv:
        names = [argv[argv.index("--only") + 1]]
    else:
        if "--from" in argv:
            names = names[names.index(argv[argv.index("--from") + 1]):]
        if "--to" in argv:
            names = names[:names.index(argv[argv.index("--to") + 1]) + 1]
    for n in names:
        run(n, *stages[n])
    print("\nAll requested stages done.")


if __name__ == "__main__":
    main(sys.argv[1:])
