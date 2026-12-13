"""Control-plane tests. The Linux container runs the real boundary at startup."""

import subprocess
from unittest.mock import Mock

import certifi
import pytest
from fastapi.testclient import TestClient

from app import analysis, preflight
from app.db import database_options, settings
from app.main import app


def test_isolation_is_mandatory_at_startup(monkeypatch):
    monkeypatch.setattr(settings, "parser_isolation", True)
    monkeypatch.setattr(preflight, "run", Mock(return_value=False))
    with pytest.raises(RuntimeError, match="boundary check failed"):
        with TestClient(app):
            pytest.fail("An unsafe worker was allowed to start")


def test_missing_linux_limits_never_falls_back(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "parser_isolation", True)
    monkeypatch.setattr(analysis.shutil, "which", lambda path: None)
    launch = Mock()
    monkeypatch.setattr(subprocess, "run", launch)
    with pytest.raises(OSError, match="requires Linux"):
        analysis.run(["node"], tmp_path)
    launch.assert_not_called()


def test_guard_precedes_tool_and_drops_parent_secrets(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "parser_isolation", True)
    monkeypatch.setattr(analysis.sys, "platform", "linux")
    monkeypatch.setattr(analysis.shutil, "which", lambda path: "/usr/bin/prlimit")
    for key in (
        "JWT_SECRET",
        "GEMINI_API_KEY",
        "DATABASE_URL",
        "NODE_OPTIONS",
        "PYTHONPATH",
    ):
        monkeypatch.setenv(key, "synthetic")
    launch = Mock(side_effect=subprocess.TimeoutExpired("test", 1))
    monkeypatch.setattr(subprocess, "run", launch)
    with pytest.raises(subprocess.TimeoutExpired):
        analysis.run(["node", "analyze.cjs"], tmp_path)
    args = launch.call_args.args[0]
    options = launch.call_args.kwargs
    assert args[0] == "/usr/bin/prlimit"
    assert args[-3:] == ["/usr/local/bin/parser-guard", "node", "analyze.cjs"]
    assert "--nproc=96" in args
    assert "synthetic" not in options["env"].values()
    assert options["close_fds"] and not options["shell"]


def test_degraded_isolated_engine_stops_startup(monkeypatch):
    monkeypatch.setattr(settings, "parser_isolation", True)
    monkeypatch.setattr(preflight, "run", Mock(return_value=True))
    monkeypatch.setattr(
        preflight.Scan, "result", Mock(return_value=Mock(complete=False))
    )
    with pytest.raises(RuntimeError, match="unavailable for python"):
        preflight.check()


def test_liveness_and_health(client):
    assert client.get("/api/live").json() == {"status": "ok"}
    data = client.get("/api/health").json()
    assert data["status"] == "ok" and not data["parser_isolation"]


def test_database_trust_store_preserves_full_tls_verification():
    url = "postgresql+psycopg://db.invalid/app?sslmode=verify-full"
    assert database_options(url + "&sslrootcert=system") == {
        "sslrootcert": certifi.where()
    }
    assert database_options(url + "&sslrootcert=/custom.pem") == {}
    assert database_options("sqlite:///test.db") == {}
