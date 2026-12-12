"""Only parse. Run outside the API process with a bounded lifetime."""

import ast
import json
from pathlib import Path

code = Path("input.py").read_text("utf8")
lines = code.split("\n")
rows = []
depth = work = sort = aux = output = 0
recursive = False


def inspect_costs(tree):
    """Count syntactic nesting, treating distinct functions separately."""

    def scope(root):
        global depth, work, sort, recursive, aux, output
        returned = set()
        allocations = {}
        growth = {}

        def visit(n, d, target=""):
            global depth, work, sort, recursive, aux, output
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                scope(n)
                return
            if isinstance(n, (ast.For, ast.AsyncFor, ast.While)):
                for child in ast.iter_child_nodes(n):
                    visit(child, d + int(isinstance(child, ast.stmt)))
                depth = max(depth, d + 1)
                return
            if isinstance(n, (ast.Assign, ast.AnnAssign)):
                lhs = n.targets[0] if isinstance(n, ast.Assign) else n.target
                if isinstance(lhs, ast.Name):
                    target = lhs.id
                    if isinstance(n.value, (ast.List, ast.Dict, ast.Set)) or (
                        isinstance(n.value, ast.Call)
                        and getattr(n.value.func, "id", "") in ("set", "dict", "list")
                    ):
                        allocations[target] = d
                if isinstance(lhs, ast.Subscript) and isinstance(lhs.value, ast.Name):
                    key = lhs.value.id
                    growth[key] = max(growth.get(key, 0), d - allocations.get(key, 0))
            if isinstance(n, ast.Return):
                target = "@output"
                if isinstance(n.value, ast.Name):
                    returned.add(n.value.id)
            if isinstance(
                n, (ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp)
            ):
                levels = len(n.generators)
                depth = max(depth, d + levels)
                if not isinstance(n, ast.GeneratorExp):
                    growth[target] = max(growth.get(target, 0), levels)
                d += levels
            if isinstance(n, ast.Call):
                name = getattr(n.func, "id", getattr(n.func, "attr", ""))
                if name and name == getattr(root, "name", None):
                    recursive = True
                obj = getattr(getattr(n.func, "value", None), "id", "")
                if name in ("append", "extend", "add", "update", "insert"):
                    extra = int(name in ("extend", "update"))
                    work = max(work, d + extra)
                    growth[obj] = max(
                        growth.get(obj, 0), d + extra - allocations.get(obj, 0)
                    )
                if name in ("sorted", "sort"):
                    sort = max(sort, d + 1)
                    aux = max(aux, 1)
                if name in (
                    "sum",
                    "min",
                    "max",
                    "any",
                    "all",
                    "count",
                    "index",
                    "copy",
                    "list",
                    "set",
                    "dict",
                    "reversed",
                    "join",
                ):
                    if n.args or obj:
                        work = max(work, d + 1)
                if name in ("sorted", "copy", "list", "dict", "set", "join") and (
                    n.args or obj
                ):
                    growth[target] = max(1, growth.get(target, 0))
            if isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Slice):
                work = max(work, d + 1)
                growth[target] = max(1, growth.get(target, 0))
            for child in ast.iter_child_nodes(n):
                visit(
                    child,
                    d,
                    target
                    if isinstance(n, (ast.Assign, ast.AnnAssign, ast.Return))
                    else "",
                )

        for child in root.body:
            visit(child, 0)
        for key, power in growth.items():
            if key in returned or key == "@output":
                output = max(output, power)
            else:
                aux = max(aux, power)

    scope(tree)


def add(n, rule, title, why, action):
    prefix = lines[n.lineno - 1].encode("utf8")[: n.col_offset].decode("utf8")
    rows.append(
        [n.lineno, len(prefix.encode("utf-16-le")) // 2 + 1, rule, title, why, action]
    )


def walk(n):
    if (
        isinstance(n, ast.BinOp)
        and isinstance(n.op, (ast.Div, ast.FloorDiv, ast.Mod))
        and isinstance(n.right, ast.Constant)
        and n.right.value == 0
    ):
        add(
            n.right,
            "DL001",
            "Division by zero",
            "A zero divisor raises ZeroDivisionError on this path.",
            "Check the divisor and define the zero case.",
        )
    if (
        isinstance(n, ast.Subscript)
        and isinstance(n.value, (ast.Tuple, ast.List))
        and isinstance(n.slice, ast.Constant)
        and type(n.slice.value) is int
        and n.slice.value >= len(n.value.elts)
        and not any(isinstance(i, ast.Starred) for i in n.value.elts)
    ):
        add(
            n,
            "DL002",
            "Index outside sequence",
            "This literal has fewer elements than the index requires.",
            "Use a valid index or check length first.",
        )
    if (
        isinstance(n, ast.Attribute)
        and isinstance(n.value, ast.Constant)
        and n.value.value is None
    ):
        add(
            n,
            "DL003",
            "Attribute on None",
            "This value is None.",
            "Check for a missing value before access.",
        )
    for _, block in ast.iter_fields(n):
        if isinstance(block, list):
            for a, b in zip(block, block[1:]):
                if isinstance(a, (ast.Return, ast.Raise, ast.Break, ast.Continue)):
                    add(
                        b,
                        "DL004",
                        "Unreachable statement",
                        "The preceding statement exits this block.",
                        "Move needed work before the exit.",
                    )
    for child in ast.iter_child_nodes(n):
        walk(child)


try:
    tree = ast.parse(code)
    inspect_costs(tree)
    walk(tree)
except SyntaxError:
    pass  # Ruff supplies syntax locations.
print(json.dumps([rows[:100], [depth, work, sort, aux, output, recursive]]))
