"""Upload and sign-in rate limits (specification section 15)."""

from fastapi import Request
from slowapi import Limiter

from app.config import get_settings


def client_address(request: Request) -> str:
    # Nginx sets X-Real-IP; the API port is not published, so clients cannot bypass it.
    forwarded = request.headers.get("x-real-ip")
    if forwarded:
        return forwarded
    return request.client.host if request.client else "unknown"


limiter = Limiter(
    key_func=client_address,
    storage_uri=get_settings().ratelimit_storage_uri or get_settings().redis_url,
)

analyze_limit = limiter.shared_limit(lambda: get_settings().analyze_rate_limit, scope="analyze")

# Stops the review queue being flooded.
feedback_limit = limiter.shared_limit("20/hour", scope="feedback")

# Slows down password guessing.
auth_limit = limiter.shared_limit("10/minute", scope="auth")
