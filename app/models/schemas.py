"""Pydantic schema definitions for the DX transformer."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class TransformRequest(BaseModel):
    """Flexible request model that accepts and echoes arbitrary JSON fields."""

    model_config = ConfigDict(extra="allow")


class HealthResponse(BaseModel):
    """Health endpoint response schema."""

    status: str
    timestamp: str
