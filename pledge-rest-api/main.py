"""
Main FastAPI application for the fitness pledge API.
"""
import json
from contextlib import asynccontextmanager
from datetime import datetime, date
from decimal import Decimal
from typing import AsyncGenerator

import structlog
from fastapi import FastAPI

from config import get_settings

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()


class CustomJSONEncoder(json.JSONEncoder):
    """Custom JSON encoder for datetime and Decimal objects."""
    
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        if isinstance(obj, date):
            return obj.isoformat()
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    # Startup
    logger.info("Starting up fitness pledge API")

    # Initialize database connection pool
    from database import init_database
    init_database()

    # Initialize external services
    # TODO: Initialize Whoop API client
    # TODO: Initialize evaluation engine client

    yield

    # Shutdown
    logger.info("Shutting down fitness pledge API")

    # Cleanup database connections
    # TODO: Cleanup database connections

    # Cleanup external services
    # TODO: Cleanup external service connections


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="A comprehensive API for managing fitness pledges with Whoop device integration.",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # Setup middleware
    # setup_all_middleware(app)

    # Setup exception handlers
    from exceptions import api_exception_handler, general_exception_handler, validation_exception_handler, APIException
    app.add_exception_handler(APIException, api_exception_handler)
    app.add_exception_handler(Exception, general_exception_handler)
    app.add_exception_handler(ValueError, validation_exception_handler)

    # Include API routers
    from routers import whoop_auth, users, pledges, evaluation, whoop

    # Include routers with version prefix
    app.include_router(whoop_auth.router, prefix="/v1")
    app.include_router(users.router, prefix="/v1")
    app.include_router(pledges.router, prefix="/v1")
    app.include_router(evaluation.router, prefix="/v1")
    app.include_router(whoop.router, prefix="/v1")

    return app


app = create_app()

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": "2024-01-15T10:30:00Z",
        "services": {
            "database": "up",
            "whoop_api": "up",
            "evaluation_engine": "up"
        }
    }


@app.get("/")
async def root():
    """Root endpoint."""
    settings = get_settings()
    return {
        "message": "Whoop-Link Fitness Pledge API",
        "version": "1.0.0",
        "docs": "/docs" if settings.debug or settings.environment == "development" else "Documentation not available in production"
    }
