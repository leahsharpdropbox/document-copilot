from __future__ import annotations

from fastapi import Depends, HTTPException, Request, status
from pydantic import BaseModel

from app.database.supabase import get_anon_supabase_client


class CurrentUser(BaseModel):
    id: str
    email: str


def extract_bearer_token(authorization_header: str | None) -> str:
    """Extract JWT token from Authorization: Bearer <token> header."""
    if not authorization_header:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authorization header",
        )

    parts = authorization_header.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header format",
        )

    return parts[1]


# Use a function so tests can monkeypatch this module's reference
def _get_client():
    return get_anon_supabase_client()


async def get_current_user(request: Request) -> CurrentUser:
    """Verify Supabase JWT and return the current authenticated user.

    Raises 401 if token is missing, invalid, or expired.
    """
    authorization_header = request.headers.get("authorization")

    if not authorization_header:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authorization header",
        )

    token = extract_bearer_token(authorization_header)

    try:
        client = _get_client()
        user = client.auth.get_user(token)

        if not user or not user.user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token",
            )

        return CurrentUser(
            id=user.user.id,
            email=user.user.email,
        )
    except Exception as e:
        # Catch any token verification error (expired, malformed, etc.)
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        ) from e
