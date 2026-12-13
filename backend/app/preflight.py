"""Local-only deployment checks. Never pass submitted text to the probe."""

import sys
import tempfile
from pathlib import Path
from time import monotonic

from .analysis import Scan, run, startup_probe
from .db import settings
from .schemas import Input

# A fixed program exercises the same child boundary used for every parser.
PROBE = """
import json, os, resource, socket, subprocess
from pathlib import Path

def denied(operation):
    try:
        operation()
    except PermissionError:
        return True
    return False

Path("writable").write_text("ok")
checks = [
    os.geteuid() != 0,
    not any(name in os.environ for name in ("DATABASE_URL","JWT_SECRET","GEMINI_API_KEY")),
    denied(lambda: Path("../private").read_bytes()),
    denied(lambda: Path("../escape").touch()),
    denied(lambda: socket.socket(socket.AF_INET, socket.SOCK_STREAM)),
    denied(lambda: socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)),
    denied(lambda: subprocess.run(["/usr/bin/true"])),
    resource.getrlimit(resource.RLIMIT_CPU)[0] == 12,
    resource.getrlimit(resource.RLIMIT_FSIZE)[0] == 4194304,
    resource.getrlimit(resource.RLIMIT_CORE)[0] == 0,
    resource.getrlimit(resource.RLIMIT_NOFILE)[0] == 256,
    resource.getrlimit(resource.RLIMIT_AS)[0] == 402653184,
    resource.getrlimit(resource.RLIMIT_NPROC)[0] == 96,
]
print(json.dumps(all(checks)))
"""

FIXTURES = {
    "python": ("print(missing)", {"Python AST", "Ruff", "Bandit"}, "F821"),
    "java": (
        "class Demo { int get(){return missing;} }",
        {"Javac", "PMD"},
        "compiler.err.cant.resolve.location",
    ),
    "typescript": ("export const x: number = missing;", {"TypeScript"}, "TS2304"),
    "javascript": ("console.log(missing);", {"ESLint"}, "no-undef"),
}


def check():
    token = startup_probe.set(True)
    try:
        _check()
    finally:
        startup_probe.reset(token)


def _check():
    if not settings.parser_isolation:
        raise RuntimeError("Container isolation must be enabled")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        work = root / "job"
        work.mkdir()
        (root / "private").write_text("synthetic test")
        if run([sys.executable, "-I", "-S", "-c", PROBE], work, (0,), 10) is not True:
            raise RuntimeError("Parser boundary check failed")
    failed = []
    for lang, (code, required, rule) in FIXTURES.items():
        start = monotonic()
        result = Scan(Input(language=lang, code=code)).result()
        peak = Path("/sys/fs/cgroup/memory.peak")
        try:
            memory = str(int(peak.read_text()) // 1048576) + " MiB"
        except (OSError, ValueError):
            memory = "unavailable"
        print(
            f"{lang} preflight {monotonic() - start:.2f}s, cgroup peak {memory}, engines {result.engines}",
            flush=True,
        )
        if (
            not result.complete
            or not required.issubset(result.engines)
            or rule not in {item.rule for item in result.findings}
        ):
            failed.append(lang)
    if failed:
        raise RuntimeError(f"Isolated analyzer unavailable for {', '.join(failed)}")


if __name__ == "__main__":
    check()
