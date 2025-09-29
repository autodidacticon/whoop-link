#!/usr/bin/env python3
"""
Development setup script for the fitness pledge API.
"""
import os
import shutil

def setup_development_environment():
    """Set up development environment."""
    print("Setting up development environment...")
    
    # Copy environment file if it doesn't exist
    if not os.path.exists(".env"):
        if os.path.exists("env.example"):
            shutil.copy("env.example", ".env")
            print("✅ Created .env file from env.example")
        else:
            print("❌ env.example file not found")
    else:
        print("✅ .env file already exists")
    
    # Set development environment variables
    os.environ["DEBUG"] = "true"
    os.environ["ENVIRONMENT"] = "development"
    os.environ["LOG_LEVEL"] = "INFO"
    os.environ["LOG_FORMAT"] = "console"
    
    print("✅ Development environment configured")
    print("📝 You can now run: python start.py")
    print("🌐 Docs will be available at: http://localhost:8000/docs")

if __name__ == "__main__":
    setup_development_environment()
