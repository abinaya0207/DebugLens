"""Exercise the local Compose entrypoint with known fixtures. Never request AI."""

from urllib.request import Request, urlopen
import json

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


def check():
    with urlopen(base + "/workspace", timeout=15) as response:
        assert b"DebugLens" in response.read()
    with urlopen(base + "/api/health", timeout=15) as response:
        health = json.load(response)
        assert health["status"] == "ok" and not health["guest_ai"]
    for language, (code, engines, rule) in checks.items():
        req = Request(
            base + "/api/static",
            json.dumps({"language": language, "code": code}).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urlopen(req, timeout=110) as response:
            data = json.load(response)
        assert engines.issubset(data["engines"]), language
        assert rule in {f["rule"] for f in data["findings"]}, language
        print(language, "passed")


if __name__ == "__main__":
    check()
