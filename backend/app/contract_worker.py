"""Conservative syntax-only checks of generated Python and Pytest text."""

import ast
import json
import re
from pathlib import Path


def null_behavior(fn):
    """Recognize direct first-argument guards without evaluating the function."""
    args = fn.args.posonlyargs + fn.args.args
    if not args:
        return None
    name = args[0].arg

    def matches(expr):
        return isinstance(expr, ast.Name) and expr.id == name

    for branch in fn.body:
        if not isinstance(branch, ast.If):
            continue
        test = branch.test
        guards = (
            test.values
            if isinstance(test, ast.BoolOp) and isinstance(test.op, ast.Or)
            else [test]
        )
        for guard in guards:
            negative = (
                isinstance(guard, ast.UnaryOp)
                and isinstance(guard.op, ast.Not)
                and matches(guard.operand)
            )
            explicit = (
                isinstance(guard, ast.Compare)
                and matches(guard.left)
                and isinstance(guard.ops[0], (ast.Is, ast.Eq))
                and isinstance(guard.comparators[0], ast.Constant)
                and guard.comparators[0].value is None
            )
            if not (negative or explicit):
                continue
            action = branch.body[0]
            if isinstance(action, ast.Return) and (
                action.value is None or isinstance(action.value, ast.Constant)
            ):
                return "return"
            if isinstance(action, ast.Raise):
                kind = (
                    action.exc.func if isinstance(action.exc, ast.Call) else action.exc
                )
                return getattr(kind, "id", None)
    return None


def consistent(data):
    corrected = ast.parse(data["corrected"])
    tests = ast.parse(data["tests"])
    guards = {
        f.name: null_behavior(f)
        for f in corrected.body
        if isinstance(f, ast.FunctionDef)
    }
    for node in ast.walk(tests):
        if not isinstance(node, (ast.With, ast.Assert)):
            continue
        expected = "return"
        if isinstance(node, ast.With):
            cm = node.items[0].context_expr
            if (
                not isinstance(cm, ast.Call)
                or getattr(cm.func, "attr", "") != "raises"
                or not cm.args
            ):
                continue
            expected = getattr(cm.args[0], "id", None)
        for call in ast.walk(node):
            if not isinstance(call, ast.Call) or not call.args:
                continue
            actual = guards.get(getattr(call.func, "id", None))
            if (
                actual
                and isinstance(call.args[0], ast.Constant)
                and call.args[0].value is None
            ):
                if (
                    expected
                    and actual != expected
                    and not (
                        expected in ("Exception", "BaseException")
                        and actual != "return"
                    )
                ):
                    return False
    if len(guards) == 1 and "return" in guards.values():
        for case in data["cases"]:
            if re.fullmatch(
                r"(?:\w+\s*=\s*|\w+\()?None\)?", case["inputs"].strip()
            ) and re.search(r"\b\w+Error\b", case["expected"]):
                return False
    return True


if __name__ == "__main__":
    try:
        print(
            json.dumps(consistent(json.loads(Path("response.json").read_text("utf8"))))
        )
    except (SyntaxError, ValueError, RecursionError):
        print("false")
