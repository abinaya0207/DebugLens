"""Regression checks for release review. Provider errors use test doubles only."""

import subprocess
from unittest.mock import Mock
import jwt
import pytest
from app import analysis
from app.auth import hashes
from app.db import DB, User, settings
from app.provider import enrich, failure_notice
from app.schemas import Advice, Input
from test_api import register


def scan(language, code):
    return analysis.Scan(Input(code=code, language=language)).result()


@pytest.mark.parametrize(
    "lang,sample,expected",
    [
        ("python", "def plus(a,b):\n    return a+b", {"Python AST", "Ruff", "Bandit"}),
        ("javascript", "export function plus(a,b) { return a+b; }", {"ESLint"}),
        (
            "java",
            "public class MathOps { public int plus(int a,int b) {return a+b;} }",
            {"Javac", "PMD"},
        ),
        (
            "typescript",
            "export function plus(a:number,b:number):number {return a+b;}",
            {"TypeScript"},
        ),
    ],
)
def test_clean(lang, sample, expected):
    r = scan(lang, sample)
    assert expected <= set(r.engines)
    assert r.complete and not r.findings and r.score == 100


@pytest.mark.parametrize(
    "lang,code,rule",
    [
        ("python", "def value():\n    return missing", "F821"),
        (
            "java",
            "class Input {\n int value(){return missing;}\n}",
            "compiler.err.cant.resolve.location",
        ),
        ("javascript", "function value(){\n return missing;\n}\nvalue();", "no-undef"),
        ("typescript", "export function value(){\n return missing;\n}", "TS2304"),
    ],
)
def test_positions(lang, code, rule):
    f = next(f for f in scan(lang, code).findings if f.rule == rule)
    assert f.line == 2 and f.severity == "error"
    assert f.snippet[f.column - 1 :].startswith("missing")


@pytest.mark.parametrize(
    "lang,code",
    [
        ("python", "def pairs(xs):\n    return [(x,y) for x in xs for y in xs]"),
        (
            "javascript",
            "export function pairs(xs){const r=[];for(const x of xs)for(const y of xs)r.push(x+y);return r}",
        ),
        (
            "typescript",
            "export function pairs(xs:number[]){const r:number[]=[];for(const x of xs)for(const y of xs)r.push(x+y);return r}",
        ),
        (
            "java",
            "import java.util.*;\nclass Pairs {List<Integer> pairs(int n){List<Integer> r=new ArrayList<>(); for(int i=0;i<n;i++){for(int j=0;j<n;j++){r.add(i+j);}}return r;}}",
        ),
    ],
)
def test_output(lang, code):
    r = scan(lang, code)
    assert r.complexity.time == r.complexity.output_space == "O(n^2)"
    assert r.complexity.space == "O(1)" and r.deductions["Nested loops"] == 5


@pytest.mark.parametrize(
    "body,time,aux,out",
    [
        (
            "r=[]\nfor x in xs:\n    for y in xs:\n        r.append(x+y)\nreturn r",
            "O(n^2)",
            "O(1)",
            "O(n^2)",
        ),
        (
            "r=[]\nfor x in xs:\n    for y in xs:\n        r.append(x+y)\nreturn len(r)",
            "O(n^2)",
            "O(n^2)",
            "O(1)",
        ),
        (
            "for x in xs:\n    print(x)\nfor y in xs:\n    print(y)",
            "O(n)",
            "O(1)",
            "O(1)",
        ),
        ("return sorted(xs)", "O(n log n)", "O(n)", "O(n)"),
        ("return f(xs[1:]) if xs else 1", "Unknown", "Unknown", "Unknown"),
        ("return sum(xs)", "O(n)", "O(1)", "O(1)"),
    ],
)
def test_python_estimates(body, time, aux, out):
    r = scan("python", "def f(xs):\n    " + body.replace("\n", "\n    "))
    assert (r.complexity.time, r.complexity.space, r.complexity.output_space) == (
        time,
        aux,
        out,
    )


def test_penalties_and_floor():
    obj = analysis.Scan(Input(code=("x" * 101 + "\n") * 22, language="python"))
    obj.depth = 6
    for i in range(10):
        obj.add("Rules", "sample", i + 1, 1, "Example", "error")
    obj.add("Rules", "sample2", 12, 1, "Example", "warning", category="Security")
    import unittest.mock

    with unittest.mock.patch.dict(
        analysis.ANALYZERS, python=("input.py", lambda s: None)
    ):
        result = obj.result()
    assert list(result.deductions.values()) == [100, 4, 5, 10, 15, 3]
    assert result.score == 0


def test_timeout(monkeypatch):
    monkeypatch.setattr(
        analysis, "run", Mock(side_effect=subprocess.TimeoutExpired("worker", 1))
    )
    r = scan("python", "print(1)")
    assert not r.complete and len(r.notices) == 3 and r.complexity.time == "Unknown"


def test_auth_hash_expiry_and_cors(client):
    headers = register(client)
    with DB() as db:
        user = db.query(User).one()
        assert user.password.startswith("$argon2id$") and hashes.verify(
            user.password, "sample test passphrase 85"
        )
    token = headers["Authorization"].split()[1]
    claims = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    expired = jwt.encode({**claims, "exp": 1}, settings.jwt_secret, algorithm="HS256")
    assert (
        client.get(
            "/api/me", headers={"Authorization": "Bearer " + expired}
        ).status_code
        == 401
    )
    for origin, status in [
        ("http://localhost:5173", 200),
        ("https://other.invalid", 400),
    ]:
        r = client.options(
            "/api/analyze",
            headers={"Origin": origin, "Access-Control-Request-Method": "POST"},
        )
        assert r.status_code == status


def test_ai_budget(client, monkeypatch):
    headers = register(client)
    monkeypatch.setattr(settings, "gemini_api_key", "offline-test")
    monkeypatch.setattr(settings, "ai_limit", 0)
    r = client.post(
        "/api/analyze", headers=headers, json={"code": "print(missing)", "ai": True}
    ).json()
    assert "budget" in r["notices"][0] and r["findings"] and not r["advice"]


def test_conflicting_generated_tests(monkeypatch):
    monkeypatch.setattr(settings, "gemini_api_key", "offline-test")
    body = Input(code="def avg(xs):\n    return sum(xs)/len(xs)", ai=True)
    result = analysis.Scan(body).result()
    model = Mock()
    model.suggest.return_value = Advice(
        hypotheses=[],
        corrected="def avg(xs):\n    if not xs: return 0\n    return sum(xs)/len(xs)",
        changes=["guard"],
        optimization="linear",
        tests="import pytest\ndef test_null():\n    with pytest.raises(TypeError):\n        avg(None)",
        cases=[
            {"kind": kind, "inputs": "[1]", "expected": "1"}
            for kind in ("normal", "edge", "boundary", "invalid", "empty", "exception")
        ],
    )
    enrich(body, result, False, model)
    assert "conflicting" in result.notices[-1] and result.advice is None


@pytest.mark.parametrize(
    "code,word",
    [(403, "denied"), (404, "unavailable"), (429, "quota"), (503, "unreachable")],
)
def test_provider_notices(code, word):
    err = RuntimeError("private")
    err.code = code
    assert word in failure_notice(err) and "private" not in failure_notice(err)


def test_average_contract_distinguishes_missing_and_empty_inputs():
    from app.testgen import Contract, generate

    result = generate(Contract(language="python", operation="mean", function="average"))
    cases = {case.kind: case.expected for case in result.cases}
    assert cases["invalid"] == "TypeError" and cases["empty"] == "ValueError"
    assert "pytest.raises(TypeError):\n        average(None)" in result.tests
    assert "pytest.raises(ValueError):\n        average([])" in result.tests
