import asyncio
import logging
import threading
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from . import auth, history, preflight
from .analysis import Scan
from .db import session, settings
from .provider import Gemini, enrich
from .schemas import Input, Result
from .testgen import Contract, Suite, generate


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.production or settings.parser_isolation:
        await asyncio.to_thread(preflight.check)
    yield


app = FastAPI(title="DebugLens", version="1.0", lifespan=lifespan)
app.include_router(auth.router, prefix="/api", tags=["Account"])
app.include_router(history.router, prefix="/api", tags=["History"])
slots = threading.BoundedSemaphore(settings.analysis_slots)


def error(status, detail):
    return JSONResponse({"detail": detail}, status_code=status)


@app.exception_handler(RequestValidationError)
async def invalid(req, exc):
    return error(
        422,
        "Invalid request. Check "
        + ", ".join(str(e["loc"][-1]) for e in exc.errors()[:5])
        + ".",
    )


@app.middleware("http")
async def guard(req: Request, call_next):
    try:
        if req.method in ("POST", "PUT", "PATCH"):
            if (
                req.headers.get("transfer-encoding")
                or not req.headers.get("content-length", "").isascii()
                or not req.headers.get("content-length", "").isdigit()
            ):
                return error(411, "Content length required.")
            if (
                len(req.headers["content-length"]) > 8
                or int(req.headers["content-length"]) > 240000
            ):
                return error(413, "Request too large.")
        response = await asyncio.wait_for(call_next(req), 100)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response
    except TimeoutError:
        return error(504, "Request timed out.")
    except Exception as exc:
        logging.getLogger("debuglens").error("Request failed (%s)", type(exc).__name__)
        return error(500, "Request failed. Check service availability.")


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins.split(","),
    allow_methods=["GET", "POST", "DELETE", "PUT"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.get("/api/live")
def live():
    """Process liveness after startup checks, without waking idle PostgreSQL."""
    return {"status": "ok"}


@app.get("/api/health")
def health(db=Depends(session)):
    db.execute(text("SELECT 1 FROM usage LIMIT 1"))
    return {
        "status": "ok",
        "parser_isolation": settings.parser_isolation,
        "ai": bool(settings.gemini_api_key and settings.ai_limit),
        "guest_ai": settings.guest_ai,
        "guest_limit": settings.guest_limit,
        "user_limit": settings.user_limit,
    }


@app.post("/api/tests", tags=["Analysis"])
def tests(
    data: Contract, req: Request, db=Depends(session), user=Depends(auth.optional)
) -> Suite:
    auth.limit(
        db,
        "user:" + str(user.id) if user else "guest:" + req.client.host,
        settings.user_limit if user else settings.guest_limit,
    )
    return generate(data)


@app.post(
    "/api/analyze",
    tags=["Analysis"],
    description="Hybrid analysis. AI opt-in requests diagnosis, corrections and test generation together.",
)
@app.post(
    "/api/static",
    tags=["Analysis"],
    description="Force static checks including security, complexity, quality and available safe fixes.",
)
@app.post(
    "/api/report",
    tags=["Analysis"],
    description="Generate a downloadable JSON report from a new submission.",
)
def analyze(
    data: Input, req: Request, db=Depends(session), user=Depends(auth.optional)
) -> Result:
    if data.save_source and not user:
        raise HTTPException(401, "Sign in to store source.")
    if req.url.path.endswith("/static"):
        data.ai = False
    auth.limit(
        db,
        "user:" + str(user.id) if user else "guest:" + req.client.host,
        settings.user_limit if user else settings.guest_limit,
    )
    if not slots.acquire(blocking=False):
        raise HTTPException(503, "Analyzers busy. Please retry shortly.")
    try:
        limited = False
        if data.ai and settings.gemini_api_key and user:
            try:
                auth.limit(db, "gemini:global", settings.ai_limit)
            except HTTPException as exc:
                if exc.status_code != 429:
                    raise
                data.ai = False
                limited = True
        result = Scan(data).result()
        if limited:
            result.notices.append(
                "Hourly Gemini budget reached. Static results retained."
            )
        enrich(data, result, user is None, Gemini())
        if user:
            history.archive(db, user, result, data.code if data.save_source else None)
        if req.url.path.endswith("/report"):
            return JSONResponse(
                result.model_dump(mode="json"),
                headers={"Content-Disposition": "attachment; filename=debuglens.json"},
            )
        return result
    finally:
        slots.release()
