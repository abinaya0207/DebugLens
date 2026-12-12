"""Build tests from an explicit numeric-list contract. Never infer expected values from submitted code."""

from typing import Literal

from pydantic import BaseModel, Field

from .schemas import Case, Language


class Contract(BaseModel):
    language: Language
    function: str = Field(pattern=r"^[A-Za-z_][A-Za-z0-9_]{0,63}$")
    operation: Literal["mean", "sum", "maximum"]


class Suite(BaseModel):
    cases: list[Case]
    tests: str
    contract: str


def generate(data: Contract) -> Suite:
    py = data.language == "python"
    java = data.language == "java"
    ts = data.language == "typescript"
    name = data.function
    op = data.operation
    purpose = f"{op} of a nonempty collection of finite numbers"
    rows = []
    for kind, values in [("normal", [2, 4, 6]), ("edge", [-5, -1]), ("boundary", [0])]:
        expected = {
            "mean": sum(values) / len(values),
            "sum": sum(values),
            "maximum": max(values),
        }[op]
        rows.append((kind, str(values), str(expected), False))
    error = "ValueError" if py else "IllegalArgumentException" if java else "TypeError"
    missing = "TypeError" if py else error
    rows.extend(
        [
            ("invalid", "None" if py else "null", missing, True),
            ("empty", "[]", error, True),
            (
                "exception",
                "[float('nan')]" if py else "[Double.NaN]" if java else "[NaN]",
                error,
                True,
            ),
        ]
    )
    if py:
        out = f"import pytest\nfrom solution import {name}\n"
    elif java:
        out = "import org.junit.jupiter.api.Test;\nimport static org.junit.jupiter.api.Assertions.*;\n\nclass SolutionTest {\n"
    else:
        out = f"import {{ expect, test }} from 'vitest';\nimport {{ {name} }} from './solution';\n"
    cases = []
    for kind, args, expected, throws in rows:
        if java and args.startswith("["):
            args = "new double[]{" + args[1:-1] + "}"
        if ts and args == "null":
            args = "null as unknown as number[]"
        cases.append(Case(kind=kind, inputs=args, expected=expected))
        call = ("Solution." if java else "") + name + "(" + args + ")"
        if py:
            statement = (
                f"with pytest.raises({expected}):\n        {call}"
                if throws
                else f"assert {call} == pytest.approx({expected})"
            )
            out += f"\n\ndef test_{kind}():\n    {statement}\n"
        elif java:
            statement = (
                f"assertThrows({error}.class, () -> {call})"
                if throws
                else f"assertEquals({expected}, {call}, 1e-9)"
            )
            out += f"\n    @Test void test_{kind}() {{\n        {statement};\n    }}\n"
        else:
            statement = (
                f"expect(() => {call}).toThrow({error})"
                if throws
                else f"expect({call}).toBeCloseTo({expected})"
            )
            out += f"\ntest('{kind}', () => {{\n  {statement};\n}});\n"
    if java:
        out += "}\n"
    return Suite(
        cases=cases,
        tests=out,
        contract=f"Assumes {purpose}. Reject missing input with {missing} and empty or nonfinite input with {error}.",
    )
