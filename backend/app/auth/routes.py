from __future__ import annotations

from fastapi import APIRouter, Depends

from app.auth import get_current_user, CurrentUser

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/me")
async def me(user: CurrentUser = Depends(get_current_user)) -> dict:
    """Return the current authenticated user."""
    return {"id": user.id, "email": user.email}
