"""Tests for API endpoints."""

import pytest
from fastapi.testclient import TestClient

from app.auth import create_access_token
from app.main import app

client = TestClient(app)


@pytest.fixture
def access_token():
    """Create a valid access token for testing."""
    return create_access_token(user_id=12345, scope="read:profile read:cycles read:recovery read:workout")


def test_health_check():
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "whoop-mock-service"


def test_root_endpoint():
    """Test root endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "WHOOP Mock Service"
    assert "endpoints" in data


def test_user_profile(access_token):
    """Test user profile endpoint."""
    response = client.get(
        "/v1/user/profile/basic",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200
    data = response.json()
    assert "user_id" in data
    assert "email" in data
    assert "first_name" in data
    assert "last_name" in data


def test_user_profile_unauthorized():
    """Test user profile without authentication."""
    response = client.get("/v1/user/profile/basic")
    assert response.status_code == 403


def test_get_cycles(access_token):
    """Test cycles endpoint."""
    response = client.get(
        "/v1/cycle",
        headers={"Authorization": f"Bearer {access_token}"},
        params={"limit": 5},
    )

    assert response.status_code == 200
    data = response.json()
    assert "records" in data
    assert isinstance(data["records"], list)
    if data["records"]:
        cycle = data["records"][0]
        assert "id" in cycle
        assert "user_id" in cycle
        assert "start" in cycle
        assert "end" in cycle
        assert "score" in cycle


def test_get_recoveries(access_token):
    """Test recovery endpoint."""
    response = client.get(
        "/v1/recovery",
        headers={"Authorization": f"Bearer {access_token}"},
        params={"limit": 5},
    )

    assert response.status_code == 200
    data = response.json()
    assert "records" in data
    assert isinstance(data["records"], list)
    if data["records"]:
        recovery = data["records"][0]
        assert "cycle_id" in recovery
        assert "user_id" in recovery
        assert "score" in recovery


def test_get_workouts(access_token):
    """Test workout endpoint."""
    response = client.get(
        "/v1/workout",
        headers={"Authorization": f"Bearer {access_token}"},
        params={"limit": 5},
    )

    assert response.status_code == 200
    data = response.json()
    assert "records" in data
    assert isinstance(data["records"], list)
    if data["records"]:
        workout = data["records"][0]
        assert "id" in workout
        assert "user_id" in workout
        assert "start" in workout
        assert "end" in workout
        assert "sport_id" in workout
        assert "score" in workout


def test_workouts_unauthorized():
    """Test workout endpoint without authentication."""
    response = client.get("/v1/workout")
    assert response.status_code == 403
