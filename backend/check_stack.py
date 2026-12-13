"""Exercise the local Compose entrypoint with known fixtures. Never request AI."""

import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from time import monotonic
from urllib.error import HTTPError
from urllib.request import Request, urlopen

base = "http://127.0.0.1:8080"
checks = {
    "python": ("print(missing)", {"Ruff", "Bandit", "Python AST"}, "F821"),
    "javascript": ("console.log(missing);", {"ESLint"}, "no-undef"),
    "typescript": ("console.log(missing);", {"TypeScript"}, "TS2304"),
    "java": (
        "public class Check { public int get() { return missing; } }",
        {"Javac", "PMD"},
        "compiler.err.cant.resolve.location",
    ),
}


def request(language):
    code = checks[language][0]
    return Request(
        base + "/api/static",
        json.dumps({"language": language, "code": code}).encode(),
        headers={"Content-Type": "application/json"},
    )


def check():
    with urlopen(base + "/workspace", timeout=15) as response:
        assert b"DebugLens" in response.read()
    with urlopen(base + "/api/health", timeout=15) as response:
        health = json.load(response)
        assert health["status"] == "ok" and not health["guest_ai"]
        assert health["parser_isolation"], "Container parser isolation is mandatory"
    for language, (_, engines, rule) in checks.items():
        start = monotonic()
        with urlopen(request(language), timeout=110) as response:
            data = json.load(response)
        assert data["complete"] and engines.issubset(data["engines"]), (
            language,
            data["engines"],
        )
        assert rule in {f["rule"] for f in data["findings"]}, language
        print(language, "passed", round(monotonic() - start, 2), "seconds", flush=True)


def check_admission():
    """Probe a bounded burst through the proxy using the single default slot."""
    barrier = Barrier(3, timeout=10)

    def concurrent_request(_):
        barrier.wait()
        try:
            with urlopen(request("java"), timeout=110) as response:
                assert json.load(response)["complete"]
                return response.status
        except HTTPError as error:
            assert error.code == 503 and "busy" in json.load(error)["detail"]
            return error.code

    with ThreadPoolExecutor(max_workers=3) as pool:
        statuses = sorted(pool.map(concurrent_request, range(3)))
    assert statuses == [200, 503, 503], statuses
    print("Concurrent Java burst", statuses)

    # Four previous requests and all three admission attempts count toward 15.
    for index in range(9):
        contract = Request(
            base + "/api/tests",
            json.dumps(
                {"language": "python", "function": "average", "operation": "mean"}
            ).encode(),
            headers={
                "Content-Type": "application/json",
                "X-Forwarded-For": f"192.0.2.{index + 1}",
            },
        )
        try:
            with urlopen(contract, timeout=10) as response:
                assert index < 8 and response.status == 200
        except HTTPError as error:
            assert index == 8 and error.code == 429
            print("Proxy guest limit enforced")


if __name__ == "__main__":
    check()
    check_admission()
