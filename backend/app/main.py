from __future__ import annotations
"""TableTak — FastAPI Application Entry Point."""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.api.v1 import orders, menu, tables, kitchen, auth
from app.seed import create_tables, seed_data

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown."""
    settings = get_settings()
    logger.info(f"Starting TableTak [{settings.app_env}] v{settings.app_version}")

    # Create DynamoDB tables (if DynamoDB is available)
    if settings.is_local:
        create_tables()  # Returns False if DynamoDB unavailable — that's fine

    # Always seed data (works for both DynamoDB and in-memory backends)
    try:
        await seed_data()
        logger.info("Database initialized and seeded")
    except Exception as e:
        logger.warning(f"Seed data failed: {e}")

    yield
    logger.info("Shutting down TableTak")


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="TableTak API",
        description="Agentic AI Restaurant Ordering Platform",
        version=settings.app_version,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # API v1 routes
    prefix = "/api/v1"
    app.include_router(auth.router, prefix=prefix)
    app.include_router(orders.router, prefix=prefix)
    app.include_router(menu.router, prefix=prefix)
    app.include_router(tables.router, prefix=prefix)
    app.include_router(kitchen.router, prefix=prefix)

    @app.get("/health")
    async def health():
        return {
            "status": "healthy",
            "service": "tabletak",
            "version": settings.app_version,
            "environment": settings.app_env,
        }

    return app


app = create_app()
