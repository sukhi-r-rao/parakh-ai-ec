"""Lets the frontend enforce the same limits as the backend."""

from fastapi import APIRouter

from app.limits import Limits, get_limits

router = APIRouter()


@router.get("/limits", response_model=Limits)
def read_limits() -> Limits:
    return get_limits()
