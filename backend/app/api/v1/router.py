"""Aggregates every v1 router module.

Adding a domain later means: create ``routes/<domain>.py`` with its own APIRouter,
import it here and include it in ``api_router``. Nothing else changes.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.routes import health

api_router = APIRouter()
api_router.include_router(health.router)

#: Modules exposed under /api/v1 today. The list drives the API index endpoint and is
#: the single place where shipped (versus planned) modules are recorded.
AVAILABLE_MODULES = ["health"]
