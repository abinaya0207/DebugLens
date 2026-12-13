"""Adapters produce findings without importing or running submitted programs."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from contextvars import ContextVar
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from .db import settings
from .schemas import Complexity, Finding, Result

ROOT = Path(__file__).resolve().parents[1]
startup_probe = ContextVar("startup_probe", default=False)
SECRET = re.compile(
    r"""(?i)(?:password|passwd|pwd|secret|api[_-]?key|token|authorization)['"]?\s*[:=]\s*(?:['"\x60][^'"\x60\n]+|[\w./+-]{6,})|-----BEGIN [\w ]*PRIVATE KEY|(?:AKIA|AIza|ghp_|sk-|github_pat_)[\w-]{12,}|bearer\s+[\w.-]{8,}|://[^/\s:]+:[^/\s@]+@"""
)


def detect(code):
    for lang, pattern in [
        (
            "java",
            r"\b(?:public\s+(?:class|static|interface|enum)|package\s+\w+;|System\.out|import java\.|class \w+\s*\{[\s\S]{0,500}?\b(?:int|void|String)\s+\w+)",
        ),
        (
            "python",
            r"(?m)^\s*(?:def |from \w+ import|class \w+[^\n{]*:|print\(|async def |import \w+\s*$)|\b(?:None|True|False)\b",
        ),
        (
            "typescript",
            r"\b(?:interface |type \w+\s*=|(?:let|const|var) \w+\s*:)|:\s*(?:number|string|boolean|unknown|any)\b",
        ),
        ("javascript", r"=>|[;{}]|\b(?:let|const|var|function|console\.)"),
    ]:
        if re.search(pattern, code):
            return lang
    return "python"


def run(args, folder, allowed=(0, 1), timeout=12):
    env = {
        k: v
        for k, v in os.environ.items()
        if k.upper() in {"PATH", "SYSTEMROOT", "WINDIR", "JAVA_HOME", "LANG", "LC_ALL"}
    }
    env.update(TEMP=str(folder), TMP=str(folder), HOME=str(folder), TMPDIR=str(folder))
    linux_limits = sys.platform.startswith("linux") and shutil.which("prlimit")
    isolated = settings.production or settings.parser_isolation
    if isolated and not linux_limits:
        raise OSError("Parser isolation requires Linux and prlimit")
    if linux_limits:
        caps = ["--cpu=12", "--fsize=4194304", "--nofile=256", "--core=0"]
        if args[0] == sys.executable:
            caps.append("--as=402653184")
        if isolated:
            caps.append("--nproc=96")
            env["PATH"] = "/usr/local/bin:/usr/bin:/bin"
            env["RAYON_NUM_THREADS"] = "2"
            args = ["/usr/local/bin/parser-guard", *args]
        args = [linux_limits, *caps, "--", *args]
    with (
        tempfile.TemporaryFile(dir=folder) as out,
        tempfile.TemporaryFile(dir=folder) as errors,
    ):
        p = subprocess.run(
            args,
            check=False,
            cwd=folder,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=out,
            stderr=errors if startup_probe.get() else subprocess.DEVNULL,
            timeout=timeout,
            shell=False,
            close_fds=True,
        )
        if startup_probe.get() and p.returncode != 0:
            # Only classify fixed startup fixtures. Never log tool text or arguments.
            errors.seek(0)
            out.seek(0)
            diagnostic = (errors.read(8192) + out.read(1024)).lower()
            out.seek(0, 2)
            if p.returncode not in allowed or not out.tell():
                tags = [
                    tag
                    for tag in (
                        "thread",
                        "eagain",
                        "resource temporarily unavailable",
                        "permission denied",
                        "out of memory",
                        "operation not permitted",
                        "no such file",
                        "cannot allocate",
                        "eacces",
                        "stack",
                        "failed to start",
                    )
                    if tag.encode() in diagnostic
                ]
                print(
                    "Startup worker exit", p.returncode, "categories", tags, flush=True
                )
        if p.returncode not in allowed or out.tell() > 4_194_304:
            raise ValueError("tool failed")
        out.seek(0)
        return json.load(out)


def python_tools(scan):
    def parse():
        rows, metrics = run(
            [sys.executable, "-I", ROOT / "app/python_worker.py"], scan.folder, (0,)
        )
        scan.metrics(metrics)
        for line, c, r, title, why, action in rows:
            scan.add("AST", r, line, c, title, "error", why, action)

    def lint():
        ruff = Path(sys.executable).with_name("ruff.exe" if os.name == "nt" else "ruff")
        cmd = [
            str(ruff) if ruff.exists() else "ruff",
            "check",
            "--isolated",
            "--no-cache",
            "--ignore-noqa",
            "--output-format=json",
            "--select=E4,E7,E9,F,B,SIM,C90",
            "input.py",
        ]
        rows = run(cmd, scan.folder)
        for row in rows[:100]:
            pos = row["location"]
            rule = row["code"] or "syntax"
            scan.add(
                "Ruff",
                rule,
                pos["row"],
                scan.column(pos["row"], pos["column"] - 1),
                row["message"],
                "error"
                if rule.startswith(("F82", "E9", "invalid", "syntax"))
                else "warning",
                action=(row.get("fix") or {}).get("message"),
            )
        if any((row.get("fix") or {}).get("applicability") == "safe" for row in rows):
            run([*cmd, "--fix"], scan.folder)
            candidate = (scan.folder / "input.py").read_text("utf8")
            if candidate.strip() and candidate != scan.code:
                scan.corrected = candidate
                scan.changes = list(
                    dict.fromkeys(
                        row["fix"]["message"]
                        for row in rows
                        if (row.get("fix") or {}).get("applicability") == "safe"
                        and row["fix"].get("message")
                    )
                )

    def security():
        result = run(
            [
                sys.executable,
                "-I",
                "-m",
                "bandit",
                "-q",
                "--ignore-nosec",
                "-f",
                "json",
                "input.py",
            ],
            scan.folder,
        )
        if result["errors"]:
            scan.notices.append("Bandit could not parse the snippet.")
        for row in result["results"][:100]:
            scan.add(
                "Bandit",
                row["test_id"],
                row["line_number"],
                scan.column(row["line_number"], row["col_offset"], byte=True),
                row["issue_text"],
                "error" if row["issue_severity"] == "HIGH" else "warning",
                category="Security",
            )

    scan.check("Python AST", parse)
    scan.check("Bandit", security)
    scan.check("Ruff", lint)


def web_tools(scan):
    engine = "ESLint" if scan.lang == "javascript" else "TypeScript"

    def check():
        rows, metrics = run(
            ["node", "--max-old-space-size=256", ROOT / "analyze.cjs", scan.lang],
            scan.folder,
            (0,),
            30 if settings.parser_isolation else 12,
        )
        scan.metrics(metrics)
        for line, c, r, t, s in rows:
            scan.add(engine, r, line, c, t, s)

    scan.check(engine, check)


def java_tools(scan):
    vm_options = (
        ["-XX:TieredStopAtLevel=1", "-XX:+UseSerialGC"]
        if settings.parser_isolation
        else []
    )

    def compiler():
        target = (
            [ROOT / "app", "Inspect"]
            if settings.parser_isolation
            else ["empty", ROOT / "app/Inspect.java"]
        )
        rows, metrics = run(
            [
                "java",
                "-Xmx144m",
                *vm_options,
                "-XX:ActiveProcessorCount=2",
                "--class-path",
                *target,
            ],
            scan.folder,
            (0,),
            22,
        )
        scan.metrics(metrics)
        for line, col, rule, syntax in rows:
            title = (
                "Invalid Java syntax"
                if syntax
                else "Unresolved Java name"
                if "resolve" in rule
                else "Java type or declaration error"
            )
            scan.add(
                "Javac",
                rule,
                line,
                col,
                title,
                "error",
                rule.replace("compiler.err.", "").replace(".", " "),
                "Check declarations, imports and types in this standalone source file."
                if not syntax
                else "Check the highlighted statement, braces and punctuation.",
                category="Syntax" if syntax else "Logic",
            )

    scan.check("Javac", compiler)

    def check():
        lib = ROOT / "pmd-bin-7.17.0/lib/*"
        result = run(
            [
                "java",
                "-Xmx192m",
                *vm_options,
                "-XX:ActiveProcessorCount=2",
                "-cp",
                lib,
                "net.sourceforge.pmd.cli.PmdCli",
                "check",
                "-d",
                "Input.java",
                "-R",
                "category/java/errorprone.xml,category/java/bestpractices.xml,category/java/security.xml,category/java/codestyle.xml/UnnecessaryImport",
                "-f",
                "json",
                "--no-progress",
                "--threads",
                "1",
            ],
            scan.folder,
            (0, 4, 5),
            35 if settings.parser_isolation else 20,
        )
        for file in result["files"]:
            for v in file["violations"][:100]:
                scan.add(
                    "PMD",
                    v["rule"],
                    v["beginline"],
                    v["begincolumn"],
                    v["description"],
                    "warning",
                    category="Security" if "Security" in v["ruleset"] else "Logic",
                )
        for e in result.get("processingErrors", []) or []:
            msg = e["message"]
            if any(f.category == "Syntax" for f in scan.findings):
                scan.notices.append(
                    "PMD could not parse this Java source. See compiler diagnostics."
                )
                continue
            m = re.search(r"line (\d+), column (\d+)", msg)
            scan.add(
                "PMD",
                "parse",
                int(m[1]) if m else 1,
                int(m[2]) if m else 1,
                "Java parser rejected the file",
                "error",
                "Check syntax and provide a complete Java class.",
                "Check braces, declarations and statement endings.",
            )

    scan.check("PMD", check)
    for i, line in enumerate(scan.lines, 1):
        m = re.search(r"[/%]\s*0\s*[;)]", line)
        if m:
            scan.add("Rules", "DL001", i, m.start() + 1, "Zero divisor", "warning")


ANALYZERS = {
    "python": ("input.py", python_tools),
    "javascript": ("input.js", web_tools),
    "typescript": ("input.ts", web_tools),
    "java": ("Input.java", java_tools),
}

GUIDANCE = {
    "DL001": (
        "A zero divisor may yield invalid results or an arithmetic error.",
        "Define zero handling before division.",
    ),
    "F401": (
        "The imported name is never read in this file.",
        "Remove the import unless it deliberately triggers initialization.",
    ),
    "F841": (
        "This assignment is never read.",
        "Remove the dead assignment or use the value.",
    ),
    "no-unused-vars": (
        "This binding is never used.",
        "Check for a missing use or remove the redundant binding.",
    ),
    "UnusedLocalVariable": (
        "A local is declared but unused.",
        "Check whether the algorithm should use this variable.",
    ),
    "TS6133": (
        "A declaration is never read.",
        "Remove unused code or integrate it into the calculation.",
    ),
    "TS2304": (
        "The symbol has no visible definition.",
        "Check for a typo or missing declaration. External modules are excluded.",
    ),
    "F821": (
        "The name has no visible binding here.",
        "Check spelling, scope and imports before this use.",
    ),
    "no-undef": (
        "This identifier is absent from the current scope.",
        "Declare it or correct the name.",
    ),
    "no-unreachable": (
        "An earlier exit skips this statement.",
        "Move needed work before the exit.",
    ),
    "TS2322": (
        "The supplied value conflicts with the declared type.",
        "Validate or convert the value at its source.",
    ),
    "TS18047": ("This expression can be null.", "Narrow the type with a null check."),
    "B105": (
        "A secret in source may leak through logs or version control.",
        "Rotate exposed credentials and use a secret store.",
    ),
    "B608": (
        "Interpolated queries may let data alter SQL logic.",
        "Use bound parameters.",
    ),
    "B602": (
        "Shell interpretation can turn data into commands.",
        "Avoid shell invocation and use fixed argument lists.",
    ),
    "B311": (
        "Predictable values can compromise tokens.",
        "Use the secrets module for security-sensitive values.",
    ),
    "B301": (
        "Untrusted serialized data may trigger code execution.",
        "Use validated data-only formats.",
    ),
    "B307": (
        "Dynamic evaluation can execute untrusted text.",
        "Parse a restricted data format instead.",
    ),
    "B108": (
        "Shared file names may expose or overwrite data.",
        "Use private temporary files.",
    ),
}
RULES = [
    ("B105", SECRET, "Possible embedded credential"),
    ("B307", re.compile(r"\beval\s*\("), "Dynamic evaluation"),
    ("HTML", re.compile(r"\.innerHTML\s*="), "HTML injection risk"),
    (
        "B608",
        re.compile(
            r"""(?i)\b(?:SELECT |UPDATE |DELETE FROM |INSERT INTO ).*(?:\+|\$\{|%\w)"""
        ),
        "Dynamic SQL",
    ),
    (
        "B602",
        re.compile(r"(?:Runtime\.getRuntime\(\)\.exec|child_process\.exec)\s*\("),
        "Command construction",
    ),
]
GUIDANCE["HTML"] = (
    "Untrusted HTML may run scripts in the browser.",
    "Use textContent or a vetted sanitizer.",
)


class Scan:
    def __init__(self, data):
        self.lang = detect(data.code) if data.language == "auto" else data.language
        self.code = data.code
        self.lines = self.code.splitlines()
        self.findings = []
        self.notices = []
        self.engines = ["Rules"]
        self.depth = 0
        self.recursive = False
        self.work = self.sort = self.aux = self.output = 0
        self.complete = True
        self.has_metrics = False
        self.corrected = None
        self.changes = []

    def column(self, line, offset, byte=False):
        if not 1 <= line <= len(self.lines):
            return 1
        text = self.lines[line - 1]
        prefix = (
            text.encode()[:offset].decode(errors="ignore") if byte else text[:offset]
        )
        return len(prefix.encode("utf-16-le")) // 2 + 1

    def metrics(self, metrics):
        self.depth, self.work, self.sort, self.aux, self.output, self.recursive = (
            metrics
        )
        self.has_metrics = True

    def check(self, name, fn):
        try:
            fn()
            self.engines.append(name)
        except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
            self.complete = False
            self.notices.append(f"{name} failed or timed out. Coverage is incomplete.")

    def add(
        self,
        source,
        rule,
        line,
        col,
        title,
        severity,
        why=None,
        action=None,
        category="Logic",
    ):
        if len(self.findings) >= 150:
            return
        if category != "Security" and (
            "unused" in title.lower()
            or "never" in title.lower()
            or rule in ("F401", "F841", "C901", "UnnecessaryImport", "TS6192", "TS6133")
        ):
            category = "Maintainability"
        if rule in ("parse", "syntax", "invalid-syntax") or rule.startswith(
            ("TS10", "TS11")
        ):
            category = "Syntax"
        for prev in self.findings:
            if (prev.line, prev.rule) == (line, rule) and (
                source == "Rules" or prev.column == col
            ):
                if source not in prev.source:
                    prev.source += " + " + source
                return
        reason, fix = GUIDANCE.get(
            rule,
            (
                title,
                "Review this operation and use a safer API."
                if category == "Security"
                else "Check the highlighted expression against its declaration and surrounding control flow.",
            ),
        )
        snippet = self.lines[line - 1][:240] if 0 < line <= len(self.lines) else ""
        self.findings.append(
            Finding(
                source=source,
                rule=rule,
                line=max(1, line),
                column=max(1, col),
                title=title[:350],
                severity=severity,
                explanation=why or reason,
                action=action or fix,
                category=category,
                snippet=snippet,
            )
        )

    def result(self):
        filename, analyzer = ANALYZERS[self.lang]
        with tempfile.TemporaryDirectory() as folder:
            self.folder = Path(folder)
            (self.folder / filename).write_bytes(self.code.encode())
            analyzer(self)
        for i, line in enumerate(self.lines, 1):
            for rule, pattern, title in RULES:
                m = pattern.search(line)
                if m:
                    self.add(
                        "Rules",
                        rule,
                        i,
                        self.column(i, m.start()),
                        title,
                        "warning",
                        category="Security",
                    )
        if len(self.findings) >= 100:
            self.complete = False
            self.notices.append(
                "Output capped. Split large files to review more findings."
            )
        self.findings.sort(key=lambda f: (f.line, f.column))
        costs = {
            "Errors × 10": sum(10 for f in self.findings if f.severity == "error"),
            "Warnings × 4": sum(4 for f in self.findings if f.severity == "warning"),
            "Security × 5 extra": sum(
                5 for f in self.findings if f.category == "Security"
            ),
            "Lines over 100 characters (max 10)": min(
                10, sum(len(line) > 100 for line in self.lines)
            ),
            "Nested loops": min(15, max(0, self.depth - 1) * 5),
            "No comment in 20+ lines": 3
            if len(self.lines) >= 20
            and not re.search(r'(?m)^\s*(#|//|/\*|""")', self.code)
            else 0,
        }
        return Result(
            id=uuid4().hex,
            created=datetime.now(UTC),
            language=self.lang,
            findings=self.findings,
            complexity=self.estimate(),
            score=max(0, 100 - sum(costs.values())),
            deductions=costs,
            notices=self.notices,
            complete=self.complete
            and not self.notices
            and not any(f.category == "Syntax" for f in self.findings),
            engines=self.engines,
            corrected=self.corrected,
            changes=self.changes,
        )

    def estimate(self):
        d = self.depth

        def order(power, log=False):
            if power == 0:
                return "O(1)"
            base = "n" if power == 1 else f"n^{power}"
            return "O(" + base + (" log n" if log else "") + ")"

        unknown = not self.has_metrics or any(
            f.category == "Syntax" for f in self.findings
        )
        if unknown or self.recursive:
            return Complexity(
                time="Unknown",
                space="Unknown",
                output_space="Unknown",
                depth=d,
                explanation="Direct recursion detected. Cost depends on branching, base cases and stack depth."
                if self.recursive
                else "A parse error or unavailable structural analyzer prevents a reliable estimate.",
                suggestion="Derive the recurrence and check termination before optimizing."
                if self.recursive
                else "Resolve syntax and analyzer notices, then reanalyse.",
            )
        power = max(d, self.work, self.sort)
        explanation = f"Maximum loop depth {d}. Sequential loops use the largest cost. Assume n iterations per loop, constant-size values and amortized constant-time appends."
        if self.work:
            explanation += " Recognized collection scans include a linear pass."
        if self.sort:
            explanation += " Comparison sorting assumes n log n work and allows a linear temporary buffer."
        if self.aux or self.output:
            explanation += " Growth follows the number of enclosing iterations. Directly returned collections count as output, other buffers as auxiliary."
        explanation += " Estimates can miss aliases, indirect calls, dependent bounds and library internals."
        if self.output >= 2:
            tip = "Materializing all results may require this much space. Keep duplicates and order. Stream only if callers accept a lazy interface."
        elif d > 1:
            tip = "Look for redundant scans. Preserve ordering, duplicate counts and all requested combinations when considering an index."
        else:
            tip = "Profile with representative inputs. Preserve input mutation and error handling when comparing approaches."
        return Complexity(
            time=order(power, bool(self.sort and self.sort == power)),
            space=order(self.aux),
            output_space=order(self.output),
            depth=d,
            explanation=explanation,
            suggestion=tip,
        )
