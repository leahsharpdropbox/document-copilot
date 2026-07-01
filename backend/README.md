# Document Copilot Backend

FastAPI backend for the document copilot service.

## Run

- `uvicorn app.main:app --reload --port 8000`

## Migrations

- `alembic revision --autogenerate -m "init"`
- `alembic upgrade head`

## Notes

- Ensure `DATABASE_URL` is set in `.env` before running Alembic.
- The DB user model is now `User` and also exported as `Profile` for backward compatibility.
