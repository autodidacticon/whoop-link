#!/usr/bin/env python3
"""Example usage of WHOOP Mock Service API."""

import requests

# Configuration
BASE_URL = "http://localhost:8001"
CLIENT_ID = "mock_client_id"
CLIENT_SECRET = "mock_client_secret"
REDIRECT_URI = "http://localhost:3000/callback"


def main():
    print("🏃 WHOOP Mock Service Example Usage\n")

    # Step 1: Get authorization code
    print("1. Getting authorization code...")
    auth_url = f"{BASE_URL}/oauth/authorize"
    params = {
        "response_type": "code",
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "scope": "read:profile read:cycles read:recovery read:workout offline",
        "state": "example_state",
    }

    # Note: In real usage, this would redirect to a callback URL
    # For this example, we'll follow the redirect and extract the code
    response = requests.get(auth_url, params=params, allow_redirects=False)
    redirect_location = response.headers["Location"]
    code = redirect_location.split("code=")[1].split("&")[0]
    print(f"   ✓ Authorization code: {code[:20]}...\n")

    # Step 2: Exchange code for tokens
    print("2. Exchanging code for access token...")
    token_url = f"{BASE_URL}/oauth/token"
    token_data = {
        "grant_type": "authorization_code",
        "code": code,
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "redirect_uri": REDIRECT_URI,
    }

    token_response = requests.post(token_url, data=token_data)
    tokens = token_response.json()
    access_token = tokens["access_token"]
    refresh_token = tokens["refresh_token"]
    user_id = tokens["user_id"]
    print(f"   ✓ Access token: {access_token[:30]}...")
    print(f"   ✓ User ID: {user_id}\n")

    # Step 3: Get user profile
    print("3. Getting user profile...")
    headers = {"Authorization": f"Bearer {access_token}"}
    profile_response = requests.get(f"{BASE_URL}/v1/user/profile/basic", headers=headers)
    profile = profile_response.json()
    print(f"   ✓ Name: {profile['first_name']} {profile['last_name']}")
    print(f"   ✓ Email: {profile['email']}\n")

    # Step 4: Get workout data
    print("4. Getting recent workouts...")
    workouts_response = requests.get(
        f"{BASE_URL}/v1/workout", headers=headers, params={"limit": 3}
    )
    workouts = workouts_response.json()
    print(f"   ✓ Found {len(workouts['records'])} workouts")
    for workout in workouts["records"][:2]:
        sport_id = workout["sport_id"]
        strain = workout["score"]["strain"]
        avg_hr = workout["score"]["average_heart_rate"]
        print(f"     - Sport ID {sport_id}: Strain {strain}, Avg HR {avg_hr} bpm")
    print()

    # Step 5: Get cycle data
    print("5. Getting physiological cycles...")
    cycles_response = requests.get(
        f"{BASE_URL}/v1/cycle", headers=headers, params={"limit": 2}
    )
    cycles = cycles_response.json()
    print(f"   ✓ Found {len(cycles['records'])} cycles")
    for cycle in cycles["records"][:1]:
        strain = cycle["score"]["strain"]
        avg_hr = cycle["score"]["average_heart_rate"]
        print(f"     - Strain {strain}, Avg HR {avg_hr} bpm")
    print()

    # Step 6: Get recovery data
    print("6. Getting recovery data...")
    recovery_response = requests.get(
        f"{BASE_URL}/v1/recovery", headers=headers, params={"limit": 2}
    )
    recoveries = recovery_response.json()
    print(f"   ✓ Found {len(recoveries['records'])} recovery records")
    for recovery in recoveries["records"][:1]:
        score = recovery["score"]["recovery_score"]
        rhr = recovery["score"]["resting_heart_rate"]
        hrv = recovery["score"]["hrv_rmssd_milli"]
        print(f"     - Recovery Score: {score}, RHR: {rhr} bpm, HRV: {hrv} ms")
    print()

    # Step 7: Refresh token
    print("7. Refreshing access token...")
    refresh_data = {
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
    }
    refresh_response = requests.post(token_url, data=refresh_data)
    new_tokens = refresh_response.json()
    print(f"   ✓ New access token: {new_tokens['access_token'][:30]}...\n")

    print("✅ All API calls successful!")


if __name__ == "__main__":
    try:
        main()
    except requests.exceptions.ConnectionError:
        print("❌ Error: Could not connect to WHOOP Mock Service")
        print("   Make sure the service is running on http://localhost:8001")
        print("   Run: cd whoop-mock-service && uv run uvicorn app.main:app --port 8001")
    except Exception as e:
        print(f"❌ Error: {e}")
