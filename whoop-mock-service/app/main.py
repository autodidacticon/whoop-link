"""Main application for WHOOP Mock Service."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.middleware import ErrorSimulationMiddleware, RateLimitMiddleware
from app.routers import fitness, oauth, user


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    print("🚀 WHOOP Mock Service starting up...")
    print(f"📍 Running on {settings.host}:{settings.port}")
    print(f"🔐 Mock Client ID: {settings.mock_client_id}")
    print(f"⚡ Rate limiting: {'enabled' if settings.rate_limit_enabled else 'disabled'}")
    print(
        f"🎲 Error simulation: {'enabled' if settings.error_simulation_enabled else 'disabled'}"
    )

    yield

    # Shutdown
    print("👋 WHOOP Mock Service shutting down...")


app = FastAPI(
    title="WHOOP Mock Service",
    description="Synthetic WHOOP API for testing",
    version="0.1.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add custom middleware
app.add_middleware(RateLimitMiddleware)
app.add_middleware(ErrorSimulationMiddleware)

# Include routers
app.include_router(oauth.router)
app.include_router(user.router)
app.include_router(fitness.router)
app.include_router(fitness.router_v2)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "whoop-mock-service",
        "version": "0.1.0",
    }


@app.get("/")
async def root():
    """Root endpoint with service information."""
    return {
        "service": "WHOOP Mock Service",
        "version": "0.1.0",
        "description": "Synthetic WHOOP API for testing",
        "endpoints": {
            "oauth": "/oauth",
            "user": "/v1/user",
            "cycles": "/v1/cycle",
            "recovery": "/v1/recovery",
            "workouts": "/v1/workout",
            "health": "/health",
            "docs": "/docs",
        },
    }
