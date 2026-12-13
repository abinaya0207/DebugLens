"""A disposable SQLite database. Never reuse the deployment database."""

import os
import tempfile
from pathlib import Path
import pytest

temp = tempfile.TemporaryDirectory()
os.environ.update(
    DATABASE_URL="sqlite:///" + (Path(temp.name) / "suite.db").as_posix(),
    GEMINI_API_KEY="",
    PRODUCTION="false",
    PARSER_ISOLATION="false",
    JWT_SECRET=os.urandom(32).hex(),
    GUEST_LIMIT="15",
    USER_LIMIT="100",
    GUEST_AI="false",
    ORIGINS="http://localhost:5173",
    AI_LIMIT="12",
)
from fastapi.testclient import TestClient
from app.main import app
from app.db import Base, engine


@pytest.fixture()
def client():
    Base.metadata.create_all(engine)
    with TestClient(app) as test:
        yield test
    Base.metadata.drop_all(engine)
    engine.dispose()
