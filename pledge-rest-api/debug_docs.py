#!/usr/bin/env python3
"""
Debug script for the docs endpoint issues.
"""
import os
import sys

# Set development environment
os.environ["DEBUG"] = "true"
os.environ["ENVIRONMENT"] = "development"
os.environ["LOG_LEVEL"] = "INFO"

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def debug_docs():
    """Debug the docs endpoint."""
    try:
        print("🔍 Debugging docs endpoint...")
        
        # Import and check settings
        from config import get_settings
        settings = get_settings()
        print(f"📊 Settings:")
        print(f"   DEBUG: {settings.debug}")
        print(f"   ENVIRONMENT: {settings.environment}")
        print(f"   LOG_LEVEL: {settings.log_level}")
        
        # Import and check app
        from main import app
        print(f"✅ FastAPI app imported successfully")
        
        # Check app configuration
        print(f"📱 App configuration:")
        print(f"   Title: {app.title}")
        print(f"   Version: {app.version}")
        print(f"   Docs URL: {app.docs_url}")
        print(f"   ReDoc URL: {app.redoc_url}")
        print(f"   OpenAPI URL: {app.openapi_url}")
        
        # Test with TestClient
        from fastapi.testclient import TestClient
        client = TestClient(app)
        
        print(f"\n🧪 Testing endpoints...")
        
        # Test root
        response = client.get("/")
        print(f"   Root (/): {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"      Message: {data.get('message')}")
            print(f"      Docs: {data.get('docs')}")
        
        # Test health
        response = client.get("/health")
        print(f"   Health (/health): {response.status_code}")
        
        # Test docs
        response = client.get("/docs")
        print(f"   Docs (/docs): {response.status_code}")
        if response.status_code != 200:
            print(f"      Error: {response.text[:200]}...")
        
        # Test OpenAPI JSON
        response = client.get("/openapi.json")
        print(f"   OpenAPI JSON (/openapi.json): {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"      OpenAPI version: {data.get('openapi')}")
            print(f"      Info title: {data.get('info', {}).get('title')}")
        else:
            print(f"      Error: {response.text[:200]}...")
        
        # Test ReDoc
        response = client.get("/redoc")
        print(f"   ReDoc (/redoc): {response.status_code}")
        if response.status_code != 200:
            print(f"      Error: {response.text[:200]}...")
        
        print(f"\n✅ Debug complete!")
        
    except Exception as e:
        print(f"❌ Error during debug: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_docs()
