"""Global error handling.

All error responses use a single problem-style envelope::

    {"type": "...", "title": "...", "status": 422, "detail": "...", "trace_id": "..."}

Unhandled exceptions never leak stack traces or internal messages to clients; the
details are logged server-side and correlated by ``trace_id``.
"""

from __future__ import annotations

import logging
import uuid

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("agrismart.errors")


def problem_response(
    *,
    status_code: int,
    title: str,
    detail: str,
    trace_id: str,
    type_: str = "about:blank",
    extra: dict[str, object] | None = None,
) -> JSONResponse:
    body: dict[str, object] = {
        "type": type_,
        "title": title,
        "status": status_code,
        "detail": detail,
        "trace_id": trace_id,
    }
    if extra:
        body["errors"] = extra
    return JSONResponse(status_code=status_code, content=body)


def _register_handlers(app: FastAPI) -> None:
    from app.schemas.common import ApiHTTPError

    @app.exception_handler(ApiHTTPError)
    async def _api_http_error(request: Request, exc: ApiHTTPError) -> JSONResponse:
        trace_id = getattr(request.state, "trace_id", str(uuid.uuid4()))
        return problem_response(
            status_code=exc.status_code,
            title=exc.title,
            detail=exc.detail,
            trace_id=trace_id,
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http_exception(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        trace_id = getattr(request.state, "trace_id", str(uuid.uuid4()))
        return problem_response(
            status_code=exc.status_code,
            title=str(exc.detail),
            detail=str(exc.detail),
            trace_id=trace_id,
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        trace_id = getattr(request.state, "trace_id", str(uuid.uuid4()))
        field_errors = [
            {
                "field": ".".join(str(part) for part in error.get("loc", [])),
                "message": error.get("msg", "invalid value"),
            }
            for error in exc.errors()
        ]
        return problem_response(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            title="Request validation failed",
            detail="One or more request fields are invalid.",
            trace_id=trace_id,
            extra={"fields": field_errors},
        )

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
        trace_id = getattr(request.state, "trace_id", str(uuid.uuid4()))
        logger.exception(
            "Unhandled exception",
            extra={"trace_id": trace_id, "path": request.url.path},
        )
        return problem_response(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            title="Internal server error",
            detail="An unexpected error occurred. Reference the trace_id when reporting.",
            trace_id=trace_id,
        )


def configure_error_handling(app: FastAPI) -> None:
    """Attach middleware + handlers that produce safe, uniform error bodies."""
    _register_handlers(app)

    @app.middleware("http")
    async def _trace_context(request: Request, call_next):
        request.state.trace_id = request.headers.get("X-Trace-Id") or str(uuid.uuid4())
        response = await call_next(request)
        response.headers["X-Trace-Id"] = request.state.trace_id
        return response
