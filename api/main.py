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
from middleware import setup_all_middleware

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

    # External services (Whoop API client and evaluation engine) are initialized
    # on-demand via their respective modules -- no explicit startup step needed.

    # Start token refresh scheduler
    from apscheduler.schedulers.asyncio import AsyncIOScheduler
    from token_refresh_service import get_token_refresh_service

    settings = get_settings()
    scheduler = AsyncIOScheduler()
    token_service = get_token_refresh_service()

    # Schedule token refresh job using configurable interval from settings
    scheduler.add_job(
        token_service.refresh_expiring_tokens,
        'interval',
        minutes=settings.evaluation_interval_minutes,
        id='token_refresh_job',
        name='Refresh expiring WHOOP tokens',
        replace_existing=True
    )

    scheduler.start()
    logger.info("Token refresh scheduler started", interval_minutes=settings.evaluation_interval_minutes)

    yield

    # Shutdown
    logger.info("Shutting down fitness pledge API")

    # Shutdown scheduler
    scheduler.shutdown()
    logger.info("Token refresh scheduler stopped")

    # Database connection pool is managed by SQLAlchemy engine disposal;
    # no explicit cleanup needed as the engine handles it on process exit.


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
    from routers import whoop_auth, users, pledges

    # Include routers with version prefix
    app.include_router(whoop_auth.router, prefix="/v1")
    app.include_router(users.router, prefix="/v1")
    app.include_router(pledges.router, prefix="/v1")

    return app


app = create_app()
setup_all_middleware(app)

@app.get("/v1/health")
async def health_check():
    """Health check endpoint with real service checks."""
    from datetime import datetime, timezone
    from sqlalchemy import text
    from database import get_db_session

    services = {}
    overall_healthy = True

    # Check database connectivity
    try:
        db = get_db_session()
        try:
            db.execute(text("SELECT 1"))
            services["database"] = "up"
        finally:
            db.close()
    except Exception as e:
        services["database"] = f"down: {str(e)}"
        overall_healthy = False

    return {
        "status": "healthy" if overall_healthy else "unhealthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "services": services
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
