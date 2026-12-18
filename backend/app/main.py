"""FastAPI application factory and entry point.

Run locally with:  uvicorn app.main:app --reload
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api.v1.router import AVAILABLE_MODULES, api_router
from app.core.config import get_settings
from app.core.errors import configure_error_handling
from app.core.logging import setup_logging

logger = logging.getLogger("agrismart.app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    setup_logging(settings.log_level)
    logger.info(
        "AgriSmart API starting",
        extra={"environment": settings.app_env, "version": __version__},
    )
    worker = None
    try:
        from app.workers.ingest import build_worker

        worker = build_worker()
        if worker is not None:
            await worker.start()
            app.state.ingestion_worker = worker
    except Exception as exc:  # DB/broker unavailable at boot must not kill the API.
        logger.warning(
            "Ingestion worker deferred",
            extra={"error": exc.__class__.__name__},
        )
    yield
    from app.workers.ingest import shutdown_worker

    await shutdown_worker(worker)
    logger.info("AgriSmart API shutting down")


def create_app() -> FastAPI:
    """Application factory: settings-driven CORS, logging and error handling."""
    settings = get_settings()
    setup_logging(settings.log_level)

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        summary="AgriSmart smart farming platform API.",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    configure_error_handling(app)
    app.include_router(api_router, prefix=settings.api_v1_prefix)

    @app.get("/", tags=["meta"])
    def root() -> dict[str, object]:
        return {
            "service": "agrismart-api",
            "version": __version__,
            "docs": "/docs",
            "api": settings.api_v1_prefix,
        }

    @app.get(f"{settings.api_v1_prefix}", tags=["meta"])
    def api_index() -> dict[str, object]:
        return {
            "version": "v1",
            "modules": AVAILABLE_MODULES,
        }

    return app


app = create_app()
