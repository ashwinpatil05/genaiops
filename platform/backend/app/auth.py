"""Bearer token authentication dependency."""

from fastapi import Depends, HTTPException, Request

from app.config import settings


def verify_token(request: Request) -> str:
    """FastAPI dependency: verify the Authorization: Bearer token."""
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")
    token = auth[7:]
    if token != settings.hitl_api_key:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return token
