#!/usr/bin/env python3
"""
Quick integration test to verify mock service OAuth flow.
Run this to ensure the mock service is working correctly.
"""

import requests

BASE_URL = "http://localhost:8001"
CLIENT_ID = "mock_client_id"
CLIENT_SECRET = "mock_client_secret"
REDIRECT_URI = "http://localhost:3000/api/auth/callback/whoop"


def test_oauth_flow():
    """Test the complete OAuth flow."""
    print("🧪 Testing WHOOP Mock Service OAuth Flow\n")

    # Step 1: Get authorization code
    print("1. Getting authorization code...")
    auth_url = f"{BASE_URL}/oauth/authorize"
    params = {
        "response_type": "code",
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "scope": "read:profile read:cycles read:recovery read:workout offline",
        "state": "test_state",
    }

    try:
        response = requests.get(auth_url, params=params, allow_redirects=False, timeout=5)
        if response.status_code != 302:
            print(f"   ❌ Expected 302 redirect, got {response.status_code}")
            return False

        redirect_location = response.headers.get("Location", "")
        if "code=" not in redirect_location:
            print(f"   ❌ No code in redirect: {redirect_location}")
            return False

        code = redirect_location.split("code=")[1].split("&")[0]
        print(f"   ✅ Authorization code: {code[:20]}...\n")

    except requests.exceptions.ConnectionError:
        print("   ❌ Connection failed - is the mock service running on port 8001?")
        print("      Start it with: uv run uvicorn app.main:app --port 8001")
        return False
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

    # Step 2: Exchange code for tokens
    print("2. Exchanging code for tokens...")
    token_url = f"{BASE_URL}/oauth/token"
    token_data = {
        "grant_type": "authorization_code",
        "code": code,
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "redirect_uri": REDIRECT_URI,
    }

    try:
        response = requests.post(token_url, data=token_data, timeout=5)
        if response.status_code != 200:
            print(f"   ❌ Token exchange failed: {response.status_code}")
            print(f"      Response: {response.text}")
            return False

        tokens = response.json()
        access_token = tokens.get("access_token")
        if not access_token:
            print(f"   ❌ No access token in response: {tokens}")
            return False

        print(f"   ✅ Access token: {access_token[:30]}...")
        print(f"   ✅ User ID: {tokens.get('user_id')}\n")

    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

    # Step 3: Get user profile
    print("3. Getting user profile...")
    headers = {"Authorization": f"Bearer {access_token}"}
    try:
        response = requests.get(
            f"{BASE_URL}/v1/user/profile/basic", headers=headers, timeout=5
        )
        if response.status_code != 200:
            print(f"   ❌ Profile request failed: {response.status_code}")
            return False

        profile = response.json()
        print(f"   ✅ Name: {profile.get('first_name')} {profile.get('last_name')}")
        print(f"   ✅ Email: {profile.get('email')}\n")

    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

    print("✅ All tests passed! Mock service is working correctly.\n")
    return True


if __name__ == "__main__":
    success = test_oauth_flow()
    exit(0 if success else 1)
