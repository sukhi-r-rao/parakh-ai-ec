"""Response model for GET /health."""

from typing import Literal

from pydantic import BaseModel

State = Literal["ok", "down"]


class Components(BaseModel):
    """State of each part of the system."""

    api: State
    database: State
    redis: State
    worker_fast: State
    worker_heavy: State


class HealthResponse(BaseModel):
    """``degraded`` means the API works but a worker queue is unavailable."""

    status: Literal["ok", "degraded"]
    components: Components
