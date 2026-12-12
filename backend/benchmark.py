"""Rebuild benchmark evidence and the landing page example from real engines."""

import json
from pathlib import Path
from app.analysis import Scan
from app.schemas import Input

samples = [
    (
        "python",
        "import math\n\ndef calculate_average(numbers):\n    total = sum(numbers)\n    return total / count\n    print(total)\n\nscores = [85, 92, 78, 96]\nprint(calculate_average(scores))",
        ["F401", "F821", "DL004"],
    ),
    (
        "javascript",
        "function getTotal(items) {\n  const tax = 0.2;\n  return items.reduce((a, b) => a + b, 0) + fee;\n  console.log(items);\n}\ngetTotal([10, 20]);",
        ["no-unused-vars", "no-undef", "no-unreachable"],
    ),
    (
        "typescript",
        'function greet(name: string | null) {\n  const size: number = "large";\n  return name.toUpperCase();\n}\ngreet(null);',
        ["TS2322", "TS18047"],
    ),
    (
        "java",
        "public class Input {\n    public int average(int sum) {\n        int count = 3;\n        return sum / 0;\n    }\n}",
        ["UnusedLocalVariable", "DL001"],
    ),
    ("python", "print([4,5][2])\nprint(2 / 0)", ["DL002", "DL001"]),
    ("python", "def broken(:\n    pass", ["invalid-syntax"]),
    ("python", "import random\nprint(random.random())", ["B311"]),
    (
        "javascript",
        "if (true) { document.body.innerHTML = value; }",
        ["no-constant-condition", "HTML"],
    ),
    ("javascript", "const = ;", ["syntax"]),
    ("typescript", "const a: string = 42;\nconsole.log(missing)", ["TS2322", "TS2304"]),
    ("typescript", "function f(x: number) {return x; return 3;}", ["TS7027"]),
    ("java", "public class Input { private int unused; }", ["UnusedPrivateField"]),
    (
        "java",
        "public class Input { void f( { }",
        ["compiler.err.illegal.start.of.type"],
    ),
    (
        "java",
        "import java.util.List;\npublic class Demo { public int value(){return missing;} }",
        ["UnnecessaryImport", "compiler.err.cant.resolve.location"],
    ),
    (
        "typescript",
        'import { trial } from "./unavailable";\nexport const amount: number=1;',
        ["TS6133"],
    ),
    ("typescript", "export const amount: number = ;", ["TS1109"]),
    ("javascript", 'import { trial } from "./unused";', ["no-unused-vars"]),
    ("python", 'password = "fixture only"', ["B105"]),
    ("java", 'class Demo { String password = "fixture only"; }', ["B105"]),
    ("typescript", 'export const password: string = "fixture only";', ["B105"]),
]


def main():
    root = Path(__file__).resolve().parents[1]
    examples = {}
    rows = []
    extras = 0
    found = total = 0
    for i, (lang, code, want) in enumerate(samples, 1):
        result = Scan(Input(language=lang, code=code)).result()
        actual = {f.rule for f in result.findings}
        hits = len(actual.intersection(want))
        total += len(want)
        found += hits
        extras += len(actual.difference(want))
        row = f"| {i} | {lang} | {', '.join(want)} | {', '.join(sorted(actual))} | {hits}/{len(want)} |"
        print(row, result.notices, flush=True)
        rows.append(row)
        if i <= 4:
            examples[lang] = {
                "code": code,
                "findings": [f.model_dump() for f in result.findings],
            }
    if found != total:
        raise SystemExit(
            "Benchmark regression. Existing preview and benchmark files preserved."
        )
    (root / "frontend/src/samples.json").write_text(
        json.dumps(examples, indent=2), encoding="utf8"
    )
    doc = f"""# Analyzer benchmark

Detected **{found} of {total}** labeled rule occurrences ({found / total:.1%}) across {len(samples)} snippets.

The run also produced {extras} extra distinct rule occurrences. These are unlabelled findings, so they cannot be counted as either correct or false alarms without further review. The separate clean-file tests cover one example per language and are excluded from this denominator.

| Sample | Language | Expected rules | Observed rules | Matched |
|---|---|---|---|---|
{chr(10).join(rows)}

Run `python benchmark.py` in backend with all engines installed. Cases and labels live in `backend/benchmark.py`. Each expected rule counts once per snippet. Extra diagnostics are listed and do not change coverage. The fixtures target implemented checks, so this is a regression measure. It cannot establish general recall, precision, runtime correctness or security. No AI calls or program execution. The first four results also populate the landing page examples.
"""
    (root / "BENCHMARK.md").write_text(doc, encoding="utf8")


if __name__ == "__main__":
    main()
