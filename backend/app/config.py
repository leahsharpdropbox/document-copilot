from __future__ import annotations

from pathlib import Path
from typing import List

from pydantic import Field, HttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    supabase_url: HttpUrl = Field(..., description="Supabase project URL")
    supabase_anon_key: str = Field(
        ..., min_length=1, description="Supabase anon public key"
    )
    supabase_service_role_key: str = Field(
        ..., min_length=1, description="Supabase service role key"
    )
    database_url: str = Field(..., min_length=1, description="Postgres database URL")
    database_password: str | None = Field(
        None, description="Optional database password"
    )
    gemini_api_key: str = Field(..., min_length=1, description="Gemini API key")
    gemini_embedding_model: str = Field(
        ..., min_length=1, description="Gemini embeddings model"
    )
    gemini_embedding_dimensions: int = Field(
        ..., gt=0, description="Embedding vector dimensions"
    )
    gemini_llm_model: str = Field(..., min_length=1, description="Gemini chat model")
    allowed_origins: str = Field(
        ..., description="Comma-separated list of allowed CORS origins"
    )

    model_config = SettingsConfigDict(
        env_file=[
            str(Path(__file__).resolve().parents[1] / ".env"),
            str(Path(__file__).resolve().parents[2] / ".env"),
        ],
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    def get_allowed_origins_list(self) -> List[str]:
        return [
            origin.strip()
            for origin in self.allowed_origins.split(",")
            if origin.strip()
        ]


settings = Settings()
