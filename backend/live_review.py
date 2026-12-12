"""Manual live provider regression. Only synthetic fixtures, no execution."""

import os
import secrets
import httpx

FIXTURES = {
    "python": (
        "def average(values):\n    return sum(values) / count",
        "average",
        "For None raise TypeError. For an empty list raise ValueError. Return the arithmetic mean for numeric lists.",
    ),
    "javascript": (
        "export function total(values) {\n  return values.reduce((s,x) => s + x, 0) + missing;\n}",
        "total",
        "Return the sum of the finite numbers, including duplicates. Empty array should return zero. Throw TypeError for invalid input.",
    ),
    "typescript": (
        "export function total(values: number[]): number {\n  return values.reduce((s,x) => s + x, 0) + missing;\n}",
        "total",
        "Preserve the exported number[] signature. Sum all finite numbers, including duplicates. Empty arrays return zero. Invalid values throw TypeError.",
    ),
    "java": (
        "public class Solution {\n    public static int total(int[] values) {\n        int sum = 0;\n        for (int x : values) sum += x;\n        return missing;\n    }\n}",
        "total",
        "Keep class Solution and the static signature. Sum every element including duplicates, return zero for an empty array and reject null with IllegalArgumentException.",
    ),
}


def check():
    if os.environ.get("DEBUGLENS_LIVE_GEMINI") != "1":
        raise SystemExit("This test requires explicit Gemini opt-in.")
    with httpx.Client(
        base_url="http://127.0.0.1:8000/api/", timeout=108, trust_env=False
    ) as client:
        health = client.get("health").raise_for_status().json()
        assert health["ai"] and not health["guest_ai"]
        account = (
            client.post(
                "register",
                json={
                    "email": secrets.token_hex(10) + "@example.org",
                    "password": secrets.token_urlsafe(32),
                },
            )
            .raise_for_status()
            .json()
        )
        headers = {"Authorization": "Bearer " + account["token"]}
        try:
            for language, (code, name, expected) in FIXTURES.items():
                data = {
                    "language": language,
                    "code": code,
                    "expected": expected,
                    "ai": True,
                }
                report = (
                    client.post("analyze", headers=headers, json=data)
                    .raise_for_status()
                    .json()
                )
                advice = report["advice"]
                if not advice:
                    reason = next(
                        (
                            s
                            for s in (
                                "quota",
                                "budget",
                                "conflicting",
                                "invalid data",
                                "unreachable",
                                "denied",
                            )
                            if any(s in n for n in report["notices"])
                        ),
                        "provider unavailable",
                    )
                    print(language, reason, flush=True)
                    if reason in ("quota", "budget", "denied"):
                        break
                    continue
                corrected = advice["corrected"]
                after = (
                    client.post(
                        "static",
                        headers=headers,
                        json={"language": language, "code": corrected},
                    )
                    .raise_for_status()
                    .json()
                )
                print(
                    language,
                    "causes",
                    len(advice["hypotheses"]),
                    "test kinds",
                    len({c["kind"] for c in advice["cases"]}),
                    "same function in correction and tests",
                    name in corrected and name in advice["tests"],
                    "complexity fields",
                    len(advice["costs"]),
                    "before",
                    len(report["findings"]),
                    "after",
                    len(after["findings"]),
                    "complete",
                    after["complete"],
                    "None contract indicators" if language == "python" else "",
                    all(
                        k in corrected and k in advice["tests"]
                        for k in ("None", "TypeError", "ValueError")
                    )
                    if language == "python"
                    else "",
                    flush=True,
                )
        finally:
            client.delete("me", headers=headers).raise_for_status()
            print("Temporary account deleted.")


if __name__ == "__main__":
    check()
