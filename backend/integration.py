"""Opt-in, loopback-only HTTP integration check. Use against a disposable development database."""

import secrets
import httpx


def check():
    with httpx.Client(
        base_url="http://127.0.0.1:8000/api/", timeout=60, trust_env=False
    ) as client:
        assert client.get("health").json()["status"] == "ok"
        users = []
        try:
            for _ in range(2):
                account = {
                    "email": secrets.token_hex(10) + "@example.org",
                    "password": secrets.token_urlsafe(32),
                }
                session = (
                    client.post("register", json=account).raise_for_status().json()
                )
                headers = {"Authorization": "Bearer " + session["token"]}
                users.append(headers)
                assert (
                    client.get("me", headers=headers).json()["email"]
                    == account["email"]
                )
                login = client.post("login", json=account).raise_for_status().json()
                headers["Authorization"] = "Bearer " + login["token"]
            owner, other = users
            sample = {"code": "import os\nprint(1)", "language": "python"}
            report = (
                client.post("static", headers=owner, json=sample)
                .raise_for_status()
                .json()
            )
            path = "history/" + report["id"]
            assert client.get(path, headers=other).status_code == 404
            assert client.delete(path, headers=other).status_code == 404
            assert client.get(path, headers=owner).json()["code"] is None
            assert report["corrected"] and report["findings"][0]["rule"] == "F401"
            updated = client.post(
                "report",
                headers=owner,
                json={"code": report["corrected"], "save_source": True},
            ).raise_for_status()
            assert updated.json()["findings"] == []
            assert (
                client.get("history/" + updated.json()["id"], headers=owner).json()[
                    "code"
                ]
                == report["corrected"]
            )
            assert len(client.get("history?q=F401", headers=owner).json()) == 1
            assert client.delete("history", headers=owner).status_code == 204
            assert client.get("history", headers=owner).json() == []
            print(
                "HTTP registration, login, owner isolation, storage consent, filtering, reanalysis and deletion passed"
            )
        finally:
            for u in users:
                client.delete("me", headers=u).raise_for_status()


if __name__ == "__main__":
    check()
