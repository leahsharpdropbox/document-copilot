from __future__ import annotations

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from app.config import settings
from app.auth.routes import router as auth_router
from app.api.chat import router as chat_router
from app.auth import CurrentUser, get_current_user

app = FastAPI(title="Document Copilot Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_allowed_origins_list(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(chat_router)


@app.get("/health", tags=["health"])
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/me", tags=["auth"])
async def me(user: CurrentUser = Depends(get_current_user)) -> dict[str, str]:
    return {"id": user.id, "email": user.email}


if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000)
