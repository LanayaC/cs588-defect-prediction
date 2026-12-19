"""PROTOCOL.md: the frozen study protocol, and the guard that keeps the test dates closed.

PROTOCOL.md has a line `Status: DRAFT` or `Status: FROZEN`, and a `## Settings` section with one
`key: value` per line inside a fenced code block. Stages that read test labels or pick the final
models call assert_frozen(); it fails unless the status is FROZEN and PROTOCOL.md has no uncommitted
change (so what was frozen is in git).

  settings()       {key: value} from the Settings block (strings; split lists yourself)
  is_frozen()      True when Status: FROZEN
  assert_frozen()  exit with a message unless frozen and committed
"""
import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parent
PROTOCOL = REPO / "PROTOCOL.md"


def _text() -> str:
    if not PROTOCOL.exists():
        raise SystemExit("PROTOCOL.md is missing (repo root)")
    return PROTOCOL.read_text(encoding="utf-8")


def status() -> str:
    m = re.search(r"^Status:\s*\**\s*([A-Za-z]+)", _text(), re.M)
    return m.group(1).upper() if m else "MISSING"


def is_frozen() -> bool:
    return status() == "FROZEN"


def settings() -> dict:
    """The key: value lines of the first fenced block after '## Settings'."""
    text = _text()
    m = re.search(r"^## Settings.*?```[a-z]*\n(.*?)```", text, re.S | re.M)
    if not m:
        raise SystemExit("PROTOCOL.md has no '## Settings' code block")
    out = {}
    for line in m.group(1).splitlines():
        line = line.split("#", 1)[0].strip()
        if ":" in line:
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def committed() -> bool:
    r = subprocess.run(["git", "status", "--porcelain", "--", PROTOCOL.name], cwd=REPO,
                       capture_output=True, text=True)
    return r.returncode == 0 and r.stdout.strip() == ""


def assert_frozen(what: str) -> None:
    if not is_frozen():
        raise SystemExit(f"{what} needs PROTOCOL.md frozen (`Status: FROZEN`); it is {status()}. "
                         "Fill in the settings, get the group's sign-off, then freeze and commit it.")
    if not committed():
        raise SystemExit(f"{what}: PROTOCOL.md has uncommitted changes; commit the frozen version first")
