import os
import secrets
from datetime import UTC, datetime

import certifi
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import JSON, DateTime, ForeignKey, String, create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


class Config(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", hide_input_in_errors=True
    )
    database_url: str = Field(
        default="sqlite:///debuglens.db", repr=False, exclude=True
    )
    jwt_secret: str = Field(
        default_factory=lambda: secrets.token_hex(32), repr=False, exclude=True
    )
    origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    gemini_api_key: str = Field(default="", repr=False, exclude=True)
    gemini_model: str = "gemini-3.1-flash-lite"
    guest_ai: bool = False
    ai_limit: int = Field(default=12, ge=0, le=10000)
    analysis_slots: int = Field(default=1, ge=1, le=4)
    guest_limit: int = 15
    user_limit: int = 100
    production: bool = False
    parser_isolation: bool = False


# Docker can use a private file mounted by Render outside the application tree.
# The native developer environment still reads its own .env.
settings = Config(_env_file=os.environ.get("DEBUGLENS_ENV_FILE", ".env"))
if len(settings.jwt_secret) < 32:
    raise RuntimeError(
        "Use a random JWT_SECRET of at least 32 characters or omit it in local development."
    )
if settings.production and (
    settings.guest_ai
    or not settings.parser_isolation
    or "jwt_secret" not in settings.model_fields_set
    or len(settings.jwt_secret) < 32
    or not settings.database_url.startswith("postgresql+psycopg://")
    or make_url(settings.database_url).query.get("sslmode")
    not in ("require", "verify-ca", "verify-full")
    or any(not o.startswith("https://") for o in settings.origins.split(","))
):
    raise RuntimeError(
        "Production requires parser isolation, disabled guest AI, JWT, TLS PostgreSQL and HTTPS origins"
    )


def database_options(url):
    query = make_url(url).query
    # Bundled libpq can search a different CA directory from the host OS.
    if query.get("sslmode") == "verify-full" and query.get("sslrootcert") in (
        None,
        "system",
    ):
        return {"sslrootcert": certifi.where()}
    return {}


engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    hide_parameters=True,
    connect_args=database_options(settings.database_url),
)
if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def foreign_keys(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")


DB = sessionmaker(engine, expire_on_commit=False)


def session():
    with DB() as db:
        yield db


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    password: Mapped[str]
    version: Mapped[str] = mapped_column(default=lambda: secrets.token_hex(16))
    preferences: Mapped[dict] = mapped_column(JSON, default=dict)


class Record(Base):
    __tablename__ = "analyses"
    id: Mapped[str] = mapped_column(primary_key=True)
    owner: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    language: Mapped[str] = mapped_column(index=True)
    created: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    summary: Mapped[dict] = mapped_column(JSON)
    report: Mapped[dict] = mapped_column(JSON, deferred=True)


class Diagnostic(Base):
    __tablename__ = "diagnostics"
    id: Mapped[int] = mapped_column(primary_key=True)
    record: Mapped[str] = mapped_column(
        ForeignKey("analyses.id", ondelete="CASCADE"), index=True
    )
    severity: Mapped[str] = mapped_column(index=True)
    rule: Mapped[str] = mapped_column(index=True)
    category: Mapped[str]


class Usage(Base):
    __tablename__ = "usage"
    key: Mapped[str] = mapped_column(primary_key=True)
    hour: Mapped[int] = mapped_column(index=True)
    count: Mapped[int]


def utcnow():
    return datetime.now(UTC)
