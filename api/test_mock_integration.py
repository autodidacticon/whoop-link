#!/usr/bin/env python3
"""
Test script to verify backend API integration with WHOOP mock service.
"""
import asyncio
import os
import sys

# Set environment for mock mode
os.environ["WHOOP_API_MODE"] = "mock"
os.environ["WHOOP_MOCK_URL"] = "http://localhost:8001"
os.environ["WHOOP_CLIENT_ID"] = "mock_client_id"
os.environ["WHOOP_CLIENT_SECRET"] = "mock_client_secret"


async def test_whoop_oauth():
    """Test WHOOP OAuth integration."""
    print("🧪 Testing Backend API with Mock WHOOP Service\n")

    from auth import whoop_oauth

    # Test 1: Check configuration
    print("1. Checking WhoopOAuth configuration...")
    print(f"   Mode: {whoop_oauth.settings.whoop_api_mode}")
    print(f"   Base URL: {whoop_oauth.base_url}")
    print(f"   Token URL: {whoop_oauth.token_url}")
    print(f"   Auth URL: {whoop_oauth.auth_url}")
    print(f"   Profile URL: {whoop_oauth.profile_url}")
    print(f"   ✅ Configuration loaded\n")

    # Test 2: Generate authorization URL
    print("2. Generating authorization URL...")
    redirect_uri = "http://localhost:3000/api/auth/callback/whoop"
    auth_url = whoop_oauth.get_authorization_url(redirect_uri, state="test_state")
    print(f"   Auth URL: {auth_url}")
    if "localhost:8001" in auth_url and "mock_client_id" in auth_url:
        print(f"   ✅ Authorization URL is using mock service\n")
    else:
        print(f"   ❌ Authorization URL is not using mock service\n")
        return False

    # Test 3: Exchange authorization code for token
    print("3. Simulating OAuth flow...")
    import httpx

    try:
        # Get authorization code from mock service
        async with httpx.AsyncClient() as client:
            # Step 3a: Get authorization code
            auth_response = await client.get(
                auth_url.split("?")[0],
                params={
                    "response_type": "code",
                    "client_id": "mock_client_id",
                    "redirect_uri": redirect_uri,
                    "scope": "read:cycles read:recovery read:workout read:sleep read:profile offline",
                    "state": "test_state",
                },
                follow_redirects=False,
            )

            if auth_response.status_code != 302:
                print(f"   ❌ Expected 302 redirect, got {auth_response.status_code}")
                return False

            redirect_location = auth_response.headers.get("Location", "")
            if "code=" not in redirect_location:
                print(f"   ❌ No code in redirect: {redirect_location}")
                return False

            code = redirect_location.split("code=")[1].split("&")[0]
            print(f"   ✅ Got authorization code: {code[:20]}...")

            # Step 3b: Exchange code for token using WhoopOAuth
            token_data = await whoop_oauth.exchange_code_for_token(code, redirect_uri)
            print(f"   ✅ Got access token: {token_data['access_token'][:30]}...")
            print(f"   ✅ User ID: {token_data.get('user_id')}\n")

            # Test 4: Get user info
            print("4. Getting user profile...")
            user_info = await whoop_oauth.get_user_info(token_data["access_token"])
            print(f"   ✅ User ID: {user_info.get('user_id')}")
            print(f"   ✅ Email: {user_info.get('email')}")
            print(f"   ✅ Name: {user_info.get('first_name')} {user_info.get('last_name')}\n")

            # Test 5: Refresh token
            if "refresh_token" in token_data:
                print("5. Testing token refresh...")
                refresh_data = await whoop_oauth.refresh_access_token(
                    token_data["refresh_token"]
                )
                print(f"   ✅ Refreshed access token: {refresh_data['access_token'][:30]}...\n")

            print("✅ All tests passed! Backend is correctly configured for mock service.\n")
            return True

    except Exception as e:
        print(f"   ❌ Error: {e}\n")
        import traceback

        traceback.print_exc()
        return False


if __name__ == "__main__":
    # Check if mock service is running
    import httpx

    try:
        response = httpx.get("http://localhost:8001/health", timeout=2)
        if response.status_code != 200:
            print("❌ Mock service is not responding correctly on port 8001")
            print("   Start it with: cd whoop-mock-service && uv run python -m uvicorn app.main:app --port 8001")
            sys.exit(1)
    except Exception:
        print("❌ Mock service is not running on port 8001")
        print("   Start it with: cd whoop-mock-service && uv run python -m uvicorn app.main:app --port 8001")
        sys.exit(1)

    success = asyncio.run(test_whoop_oauth())
    sys.exit(0 if success else 1)
