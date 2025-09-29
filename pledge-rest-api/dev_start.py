#!/usr/bin/env python3
"""
Development startup script for the fitness pledge API.
"""
import os
import sys

# Set development environment variables
os.environ["DEBUG"] = "true"
os.environ["ENVIRONMENT"] = "development"
os.environ["LOG_LEVEL"] = "INFO"
os.environ["LOG_FORMAT"] = "console"

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    import uvicorn
    from config import get_settings
    
    settings = get_settings()
    
    print("🚀 Starting Fitness Pledge API in DEVELOPMENT mode")
    print(f"📱 App: {settings.app_name} v{settings.app_version}")
    print(f"🌍 Environment: {settings.environment}")
    print(f"🐛 Debug mode: {settings.debug}")
    print(f"🌐 Server: http://{settings.host}:{settings.port}")
    print(f"📚 Swagger UI: http://{settings.host}:{settings.port}/docs")
    print(f"📖 ReDoc: http://{settings.host}:{settings.port}/redoc")
    print(f"🔧 OpenAPI JSON: http://{settings.host}:{settings.port}/openapi.json")
    print("=" * 60)
    
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
        log_level=settings.log_level.lower(),
    )
