import pytest
from app.db import settings


def register(client, name="owner"):
    data = {"email": name + "@example.org", "password": "sample test passphrase 85"}
    res = client.post("/api/register", json=data)
    assert res.status_code == 201, res.text
    return {"Authorization": "Bearer " + res.json()["token"]}


def test_account(client):
    headers = register(client)
    assert client.get("/api/me").status_code == 401
    assert client.get("/api/me", headers=headers).json()["email"] == "owner@example.org"
    prefs = {"level": "technical", "theme": "light", "font": 18}
    assert (
        client.put("/api/me/preferences", json=prefs, headers=headers).json() == prefs
    )
    assert client.post("/api/logout", headers=headers).status_code == 204
    assert client.get("/api/me", headers=headers).status_code == 401
    data = {"email": "owner@example.org", "password": "sample test passphrase 85"}
    assert client.post("/api/register", json=data).status_code == 409
    assert (
        client.post(
            "/api/login", json={**data, "password": "other passphrase"}
        ).status_code
        == 401
    )
    session = client.post("/api/login", json=data).json()
    assert session["preferences"] == prefs
    assert (
        client.delete(
            "/api/me", headers={"Authorization": "Bearer " + session["token"]}
        ).status_code
        == 204
    )
    assert client.post("/api/login", json=data).status_code == 401


def test_private_history(client):
    a, b = register(client), register(client, "second")
    data = {"code": "import os\nprint(superprivate)", "language": "python"}
    res = client.post("/api/analyze", headers=a, json=data)
    assert res.status_code == 200, res.text
    path = "/api/history/" + res.json()["id"]
    assert "superprivate" not in client.get(path, headers=a).text
    assert client.get(path, headers=b).status_code == 404
    assert client.delete(path, headers=b).status_code == 404
    assert client.get("/api/history", headers=b).json() == []
    assert (
        len(
            client.get(
                "/api/history?language=python&severity=error&q=F821", headers=a
            ).json()
        )
        == 1
    )
    assert client.get("/api/history?day=2000-01-01", headers=a).json() == []
    assert client.delete(path, headers=a).status_code == 204
    saved = client.post(
        "/api/analyze", headers=a, json={**data, "save_source": True}
    ).json()
    assert (
        client.get("/api/history/" + saved["id"], headers=a).json()["code"]
        == data["code"]
    )
    assert client.delete("/api/history", headers=a).status_code == 204
    assert client.get("/api/history", headers=a).json() == []


@pytest.mark.parametrize(
    "data",
    [
        {"code": " "},
        {"code": "a" * 32001},
        {"code": "x", "language": "shell"},
        {"code": "x", "plugin": "test"},
        {"code": "a\n" * 1201},
    ],
)
def test_validation(client, data):
    response = client.post("/api/analyze", json=data)
    assert response.status_code == 422
    assert "plugin" not in response.text or "test" not in response.text


def test_limits(client, monkeypatch):
    monkeypatch.setattr(settings, "guest_limit", 1)
    assert client.get("/api/health").json()["status"] == "ok"
    assert (
        client.post(
            "/api/register", json={"email": "bad", "password": "bad"}
        ).status_code
        == 422
    )
    assert client.post("/api/analyze", json={"code": "x" * 250000}).status_code == 413
    assert (
        client.post("/api/analyze", json={"code": "x", "save_source": True}).status_code
        == 401
    )
    a = client.post("/api/analyze", json={"code": "print(y)", "ai": True}).json()
    assert a["advice"] is None and "unavailable" in a["notices"][0]
    assert client.post("/api/analyze", json={"code": "x"}).status_code == 429


def test_fix_report(client):
    first = client.post("/api/report", json={"code": "import os\nprint(1)"})
    assert "attachment" in first.headers["content-disposition"]
    assert len(first.json()["findings"]) == 1
    second = client.post(
        "/api/static", json={"code": first.json()["corrected"], "ai": True}
    ).json()
    assert not second["findings"] and not second["notices"]


@pytest.mark.parametrize(
    "language,framework",
    [
        ("python", "pytest"),
        ("java", "junit"),
        ("javascript", "vitest"),
        ("typescript", "vitest"),
    ],
)
def test_contract_generation(client, language, framework):
    args = dict(language=language, operation="mean", function="average")
    response = client.post("/api/tests", json=args)
    assert response.status_code == 200
    suite = response.json()
    assert len(suite["cases"]) == 6 and framework in suite["tests"]
    assert suite["cases"][0]["expected"] == "4.0"
    assert "average(" in suite["tests"]
    assert (
        client.post("/api/tests", json={**args, "function": "bad()"}).status_code == 422
    )


def test_no_secret_echo(client):
    res = client.post(
        "/api/login", json={"email": "invalid", "password": "private value here"}
    )
    assert "private" not in res.text
    assert (
        client.get("/api/me", headers={"Authorization": "Bearer malformed"}).status_code
        == 401
    )
