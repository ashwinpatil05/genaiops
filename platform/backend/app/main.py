"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from app.db import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(title="HITL Platform", version="0.1.0", lifespan=lifespan)

# Register routes
from app.routes.ingest import router as ingest_router
from app.routes.review import router as review_router
from app.routes.feedback import router as feedback_router

app.include_router(ingest_router)
app.include_router(review_router)
app.include_router(feedback_router)


@app.get("/health")
async def health():
    """Health check — verifies DB connectivity."""
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return {"status": "ok", "db": "ok"}
    except Exception as e:
        return {"status": "error", "db": str(e)}
