"""Shared response schemas: problem-style error envelope and status primitives."""

from __future__ import annotations

from pydantic import BaseModel, Field


class FieldError(BaseModel):
    field: str
    message: str


class ProblemDetail(BaseModel):
    """Uniform error body for every non-2xx response."""

    type: str = Field(default="about:blank")
    title: str
    status: int
    detail: str
    trace_id: str
    errors: dict[str, list[FieldError]] | None = None


class ComponentStatus(BaseModel):
    component: str
    status: str = Field(description="ok | unavailable")
    detail: str | None = None
