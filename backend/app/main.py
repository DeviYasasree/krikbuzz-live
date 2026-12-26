import time
from contextlib import asynccontextmanager
from typing import Any, Dict

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.core.logging import get_logger, setup_logging
from app.core.security import hash_password
from app.db.factory import create_database_store
from app.models.schemas import HealthResponse
from app.routers import auth, matches, ws
from app.services.ai_service import AIService
from app.services.rate_limiter import ChatRateLimiter
from app.services.simulator import MatchSimulator
from app.services.ws_hub import WebSocketHub

setup_logging()
logger = get_logger(__name__)


async def _bootstrap_admin(db, settings) -> None:
    """Securely bootstrap an admin account strictly from environment variables."""
    email = settings.admin_email.strip().lower()
    password = settings.admin_password
    if email and password:
        if len(password) < 8:
            logger.warning("ADMIN_PASSWORD is shorter than 8 characters; skipping admin bootstrap.")
            return
        await db.upsert_admin_user(
            email=email,
            password_hash=hash_password(password),
            name=settings.admin_name.strip() or "Match Admin",
        )
        logger.info("Bootstrapped admin account from environment variables.", extra={"extra_data": {"email": email}})


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    if settings.is_production and settings.jwt_secret.startswith("dev-only"):
        logger.warning("SECURITY WARNING: Default JWT_SECRET detected in production. Set a strong random secret!")

    db = await create_database_store(settings)
    await _bootstrap_admin(db, settings)

    hub = WebSocketHub(redis_url=settings.redis_url)
    await hub.start()

    ai = AIService(settings)
    limiter = ChatRateLimiter(
        max_messages=settings.chat_rate_limit_max,
        window_seconds=settings.chat_rate_limit_window_seconds,
    )
    simulator = MatchSimulator(
        db=db,
        hub=hub,
        ai=ai,
        demo_match_id=settings.demo_match_id,
        interval_seconds=settings.demo_ball_interval_seconds,
    )

    app.state.settings = settings
    app.state.db = db
    app.state.hub = hub
    app.state.ai = ai
    app.state.rate_limiter = limiter
    app.state.simulator = simulator

    await simulator.ensure_demo_match()
    if settings.demo_simulator_enabled:
        await simulator.start()

    logger.info(
        "Krikbuzz Live backend ready.",
        extra={
            "extra_data": {
                "db_mode": db.mode,
                "redis_enabled": hub.redis_enabled,
                "ai_gemini_active": ai.is_gemini_active,
                "simulator_enabled": settings.demo_simulator_enabled,
            }
        },
    )

    try:
        yield
    finally:
        await simulator.stop()
        await hub.stop()
        await db.close()
        logger.info("Krikbuzz Live backend shut down cleanly.")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Krikbuzz Live API",
        version="1.0.0",
        description="Real-time cricket match centre with race-free WebSocket replay, predictions, moderated chat, Match Pulse, Cricket IQ, and grounded AI.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_timer(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 1)
        response.headers["X-Process-Time-Ms"] = str(duration_ms)
        return response

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_: Request, exc: HTTPException):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        logger.error(f"Unhandled error on {request.method} {request.url.path}: {exc}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"detail": "An internal server error occurred."},
        )

    @app.get("/api/health", response_model=HealthResponse, tags=["health"])
    async def health() -> Dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/health/details", tags=["health"])
    async def health_details(request: Request) -> Dict[str, Any]:
        return {
            "status": "ok",
            "db_mode": request.app.state.db.mode,
            "redis_enabled": request.app.state.hub.redis_enabled,
            "ai_mode": "gemini" if request.app.state.ai.is_gemini_active else "fallback",
            "demo_viewers": request.app.state.hub.get_viewer_count(request.app.state.settings.demo_match_id),
            "simulator_enabled": request.app.state.settings.demo_simulator_enabled,
        }

    app.include_router(auth.router)
    app.include_router(matches.router)
    app.include_router(ws.router)
    return app


app = create_app()
