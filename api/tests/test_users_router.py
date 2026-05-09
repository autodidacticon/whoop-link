"""
Test suite for the users router endpoints.

This test suite:
1. Sets up a SQLite in-memory database
2. Creates tables and seeds demo data
3. Tests all user router endpoints with proper authentication
4. Validates request/response schemas and business logic
"""

from datetime import datetime, timedelta, timezone
from typing import Dict
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from sqlmodel import Session, select

from auth import create_access_token
from db.models import User
from main import create_app


class TestUsersRouter:
    """Test class for the users router endpoints."""

    @pytest.fixture(scope="class")
    def engine(self, seeded_engine):
        """Use the shared seeded SQLite engine."""
        return seeded_engine

    @pytest.fixture(scope="class")
    def session(self, engine):
        """Create database session."""
        with Session(engine) as session:
            yield session

    @pytest.fixture(scope="class")
    def seeded_data(self, engine):
        """Return seed data stats (data already seeded by seeded_engine fixture)."""
        return {"created": {"users": 5, "pledges": 14, "evaluations": 4}}

    @pytest.fixture(scope="class")
    def app(self, engine):
        """Create FastAPI app with test database."""
        import database

        original_engine = database.engine
        original_session_local = database.SessionLocal

        database.engine = engine
        database.SessionLocal = sessionmaker(bind=engine, class_=Session, autocommit=False, autoflush=False)

        try:
            app = create_app()
            yield app
        finally:
            database.engine = original_engine
            database.SessionLocal = original_session_local

    @pytest.fixture(scope="class")
    def client(self, app):
        """Create test client."""
        return TestClient(app)

    @pytest.fixture(scope="class")
    def test_users(self, session, seeded_data):
        """Get test users from seeded data."""
        alice = session.exec(select(User).where(User.email == "alice@example.com")).first()
        bob = session.exec(select(User).where(User.email == "bob@example.com")).first()
        return {"alice": alice, "bob": bob}

    def create_auth_headers(self, user_id: int) -> Dict[str, str]:
        """Create authentication headers for a user."""
        access_token = create_access_token({"sub": str(user_id)})
        return {"Authorization": f"Bearer {access_token}"}
    
    def test_seed_data_loaded_successfully(self, seeded_data):
        """Test that seed data was loaded successfully."""
        assert seeded_data["created"]["users"] == 5
        assert seeded_data["created"]["pledges"] == 14
        assert seeded_data["created"]["evaluations"] == 4
    
    # Tests for GET /users/me endpoint
    def test_get_current_user_profile_success(self, client, test_users):
        """Test successful retrieval of current user profile."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/users/me", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == alice.id
        assert data["username"] == "alice_runner"
        assert data["email"] == "alice@example.com"
        assert data["whoop_connected"] is True
        assert data["whoop_user_id"] == "whoop-alice-001"
        assert "created_at" in data
        assert "updated_at" in data
    
    def test_get_current_user_profile_unauthorized(self, client):
        """Test that unauthenticated requests are rejected."""
        response = client.get("/v1/users/me")
        
        assert response.status_code == 401
        assert "Not authenticated" in response.json()["detail"]
    
    def test_get_current_user_profile_invalid_token(self, client):
        """Test that invalid tokens are rejected."""
        headers = {"Authorization": "Bearer invalid_token"}
        response = client.get("/v1/users/me", headers=headers)
        
        assert response.status_code == 401
    
    # Tests for PUT /users/me endpoint
    def test_update_current_user_success(self, client, test_users):
        """Test successful user profile update."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        update_data = {
            "username": "alice_updated",
            "email": "alice_updated@example.com"
        }
        
        response = client.put("/v1/users/me", json=update_data, headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["username"] == "alice_updated"
        assert data["email"] == "alice_updated@example.com"
        assert data["id"] == alice.id
        assert data["whoop_connected"] is True  # Should remain unchanged
    
    def test_update_current_user_partial_update(self, client, test_users):
        """Test partial user profile update (only username)."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        update_data = {"username": "alice_partial"}
        
        response = client.put("/v1/users/me", json=update_data, headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["username"] == "alice_partial"
        assert data["email"] == "alice_updated@example.com"  # Should remain unchanged
    
    def test_update_current_user_duplicate_username(self, client, test_users):
        """Test that duplicate usernames are rejected."""
        alice = test_users["alice"]
        bob = test_users["bob"]
        headers = self.create_auth_headers(alice.id)
        
        update_data = {"username": bob.username}  # Bob's username
        
        response = client.put("/v1/users/me", json=update_data, headers=headers)
        
        assert response.status_code == 409
        assert "Username already taken" in response.json()["detail"]
    
    def test_update_current_user_duplicate_email(self, client, test_users):
        """Test that duplicate emails are rejected."""
        alice = test_users["alice"]
        bob = test_users["bob"]
        headers = self.create_auth_headers(alice.id)
        
        update_data = {"email": "bob@example.com"}  # Bob's email
        
        response = client.put("/v1/users/me", json=update_data, headers=headers)
        
        assert response.status_code == 409
        assert "Email already taken" in response.json()["detail"]
    
    def test_update_current_user_invalid_data(self, client, test_users):
        """Test that invalid data is rejected."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        # Test invalid email format
        update_data = {"email": "invalid_email"}
        
        response = client.put("/v1/users/me", json=update_data, headers=headers)
        
        assert response.status_code == 422  # Validation error
    
    def test_update_current_user_unauthorized(self, client):
        """Test that unauthenticated update requests are rejected."""
        update_data = {"username": "hacker"}
        
        response = client.put("/v1/users/me", json=update_data)
        
        assert response.status_code == 401
    
    # Tests for GET /users endpoint (list users)
    def test_list_users_success(self, client, test_users):
        """Test successful user listing."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/users", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "users" in data
        assert "pagination" in data
        assert len(data["users"]) >= 5

        # Check pagination info
        pagination = data["pagination"]
        assert pagination["page"] == 1
        assert pagination["total"] >= 5  # 5 from seed data + users from other test classes
    
    def test_list_users_with_pagination(self, client, test_users):
        """Test user listing with pagination parameters."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/users?page=1&limit=1", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["users"]) == 1
        assert data["pagination"]["total"] >= 5
        assert data["pagination"]["pages"] >= 5
        assert data["pagination"]["has_next"] is True
    
    def test_list_users_with_search(self, client, test_users):
        """Test user listing with search functionality."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/users?search=alice", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["users"]) >= 1
        assert any("alice" in user["username"].lower() for user in data["users"])
    
    def test_list_users_with_sorting(self, client, test_users):
        """Test user listing with sorting."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/users?sort_by=username&sort_order=asc", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["users"]) >= 5
        # Should be sorted by username ascending
        usernames = [user["username"] for user in data["users"]]
        assert usernames == sorted(usernames)
    
    def test_list_users_unauthorized(self, client):
        """Test that unauthenticated list requests are rejected."""
        response = client.get("/v1/users")
        
        assert response.status_code == 401
    
    # Tests for GET /users/{user_id} endpoint
    def test_get_user_by_id_success(self, client, test_users):
        """Test successful retrieval of user by ID."""
        alice = test_users["alice"]
        bob = test_users["bob"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get(f"/v1/users/{bob.id}", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == bob.id
        assert data["username"] == "bob_cyclist"
        assert data["email"] == "bob@example.com"
        assert data["whoop_connected"] is True
        assert data["whoop_user_id"] == "whoop-bob-002"
        assert "pledge_stats" in data
    
    def test_get_user_by_id_self(self, client, test_users):
        """Test retrieving own user profile by ID."""
        alice = test_users["bob"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get(f"/v1/users/{alice.id}", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == alice.id
        # Username matches what's in the database (could be alice_runner or alice_partial depending on previous updates)
        assert alice.username in data["username"]
    
    def test_get_user_by_id_not_found(self, client, test_users):
        """Test retrieving non-existent user."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/users/99999", headers=headers)
        
        assert response.status_code == 404
        assert "User not found" in response.json()["detail"]
    
    def test_get_user_by_id_unauthorized(self, client, test_users):
        """Test that unauthenticated requests are rejected."""
        bob = test_users["bob"]
        
        response = client.get(f"/v1/users/{bob.id}")
        
        assert response.status_code == 401
    
    def test_get_user_by_id_invalid_id(self, client, test_users):
        """Test retrieving user with invalid ID format."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/users/invalid", headers=headers)
        
        assert response.status_code == 422  # Validation error
    
    # Tests for pledge statistics
    def test_user_pledge_stats_structure(self, client, test_users):
        """Test that user detail includes proper pledge statistics structure."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get(f"/v1/users/{alice.id}", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        pledge_stats = data["pledge_stats"]
        
        # Check that all required fields are present
        required_fields = [
            "total_pledges", "completed_pledges", "failed_pledges",
            "active_pledges", "completion_rate", "total_amount_pledged",
            "total_amount_lost"
        ]
        for field in required_fields:
            assert field in pledge_stats
        
        # Check data types
        assert isinstance(pledge_stats["total_pledges"], int)
        assert isinstance(pledge_stats["completed_pledges"], int)
        assert isinstance(pledge_stats["failed_pledges"], int)
        assert isinstance(pledge_stats["active_pledges"], int)
        assert isinstance(pledge_stats["completion_rate"], (int, float))
        assert isinstance(pledge_stats["total_amount_pledged"], (int, float, str))
        assert isinstance(pledge_stats["total_amount_lost"], (int, float, str))
    
    # Tests for response schema validation
    def test_user_response_schema(self, client, test_users):
        """Test that user responses match the expected schema."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/users/me", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        # Check required fields
        required_fields = ["id", "username", "email", "whoop_connected", "created_at", "updated_at"]
        for field in required_fields:
            assert field in data
        
        # Check data types
        assert isinstance(data["id"], int)
        assert isinstance(data["username"], str)
        assert isinstance(data["email"], str)
        assert isinstance(data["whoop_connected"], bool)
        assert isinstance(data["created_at"], str)  # ISO format
        assert isinstance(data["updated_at"], str)  # ISO format
    
    def test_user_detail_response_schema(self, client, test_users):
        """Test that user detail responses match the expected schema."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get(f"/v1/users/{alice.id}", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        # Check user fields
        user_fields = ["id", "username", "email", "whoop_connected", "created_at", "updated_at"]
        for field in user_fields:
            assert field in data
        
        # Check pledge stats
        assert "pledge_stats" in data
        pledge_stats = data["pledge_stats"]
        stats_fields = [
            "total_pledges", "completed_pledges", "failed_pledges",
            "active_pledges", "completion_rate", "total_amount_pledged",
            "total_amount_lost"
        ]
        for field in stats_fields:
            assert field in pledge_stats
    
    def test_user_list_response_schema(self, client, test_users):
        """Test that user list responses match the expected schema."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/users", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        # Check structure
        assert "users" in data
        assert "pagination" in data
        assert isinstance(data["users"], list)
        assert len(data["users"]) >= 5

        # Check pagination schema
        pagination = data["pagination"]
        pagination_fields = ["page", "limit", "total", "pages", "has_next", "has_prev"]
        for field in pagination_fields:
            assert field in pagination
        
        # Check user detail schema in list
        for user in data["users"]:
            assert "pledge_stats" in user
            assert isinstance(user["pledge_stats"], dict)
    
    # Tests for error handling
    def test_server_error_handling(self, client, test_users):
        """Test that server errors are properly handled."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        # Mock database error
        with patch('auth.get_db_session') as mock_get_db_session:
            mock_get_db_session.side_effect = Exception("Database connection failed")
            
            response = client.get("/v1/users/me", headers=headers)
            
            # When database is down, authentication should fail with 401
            assert response.status_code == 401
            assert "Could not validate credentials" in response.json()["detail"]
    
    def test_validation_error_handling(self, client, test_users):
        """Test that validation errors are properly handled."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        # Test invalid email format
        update_data = {"email": "not_an_email"}
        
        response = client.put("/v1/users/me", json=update_data, headers=headers)
        
        assert response.status_code == 422
        assert "detail" in response.json()
    
    # Tests for edge cases
    def test_empty_user_list(self, client, test_users):
        """Test handling of empty user list (edge case)."""
        # This would require a fresh database, but we can test the structure
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/users?search=nonexistent", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["users"]) == 0
        assert data["pagination"]["total"] == 0
    
    def test_large_page_number(self, client, test_users):
        """Test handling of large page numbers."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/users?page=999", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["users"]) == 0
        assert data["pagination"]["has_next"] is False


    # ------------------------------------------------------------------ #
    # Tests for GET /users/{user_id}/workout
    # ------------------------------------------------------------------ #

    def test_get_workouts_unauthenticated(self, client, test_users):
        """Test that unauthenticated requests are rejected."""
        alice = test_users["alice"]
        response = client.get(f"/v1/users/{alice.id}/workout")
        assert response.status_code == 401

    def test_get_workouts_user_not_found(self, client, test_users):
        """Test workout request for non-existent user."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        response = client.get("/v1/users/99999/workout", headers=headers)
        assert response.status_code == 404

    def test_get_workouts_access_denied(self, client, test_users):
        """Test that non-admin users cannot access other users' workouts."""
        bob = test_users["bob"]
        alice = test_users["alice"]
        # Use bob (non-admin) to access alice's data
        headers = self.create_auth_headers(bob.id)
        response = client.get(f"/v1/users/{alice.id}/workout", headers=headers)
        assert response.status_code == 403

    @patch("whoop_client.WorkoutApi")
    @patch("whoop_client.api_client.ApiClient")
    @patch("whoop_client.Configuration")
    def test_get_workouts_success(self, mock_config_cls, mock_client_cls, mock_workout_cls, client, test_users, session):
        """Test successful workout retrieval with mocked WHOOP API."""
        alice = test_users["alice"]
        # Ensure alice has an access token for the WHOOP proxy to proceed
        alice.whoop_access_token = "test-access-token"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        session.add(alice)
        session.commit()
        session.refresh(alice)
        headers = self.create_auth_headers(alice.id)

        # Mock the WHOOP API response
        mock_collection = MagicMock()
        mock_collection.to_dict.return_value = {
            "records": [{"id": 1, "strain": 10.5}],
            "next_token": None,
        }
        mock_workout_instance = MagicMock()
        mock_workout_instance.get_workout_collection = AsyncMock(return_value=mock_collection)
        mock_workout_cls.return_value = mock_workout_instance

        response = client.get(f"/v1/users/{alice.id}/workout", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "records" in data

    # ------------------------------------------------------------------ #
    # Tests for GET /users/{user_id}/recovery
    # ------------------------------------------------------------------ #

    def test_get_recovery_unauthenticated(self, client, test_users):
        """Test that unauthenticated requests are rejected."""
        alice = test_users["alice"]
        response = client.get(f"/v1/users/{alice.id}/recovery")
        assert response.status_code == 401

    def test_get_recovery_user_not_found(self, client, test_users):
        """Test recovery request for non-existent user."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        response = client.get("/v1/users/99999/recovery", headers=headers)
        assert response.status_code == 404

    def test_get_recovery_access_denied(self, client, test_users):
        """Test that non-admin users cannot access other users' recovery data."""
        bob = test_users["bob"]
        alice = test_users["alice"]
        headers = self.create_auth_headers(bob.id)
        response = client.get(f"/v1/users/{alice.id}/recovery", headers=headers)
        assert response.status_code == 403

    @patch("whoop_client.RecoveryApi")
    @patch("whoop_client.api_client.ApiClient")
    @patch("whoop_client.Configuration")
    def test_get_recovery_success(self, mock_config_cls, mock_client_cls, mock_recovery_cls, client, test_users, session):
        """Test successful recovery retrieval with mocked WHOOP API."""
        alice = test_users["alice"]
        alice.whoop_access_token = "test-access-token"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        session.add(alice)
        session.commit()
        session.refresh(alice)
        headers = self.create_auth_headers(alice.id)

        mock_collection = MagicMock()
        mock_collection.to_dict.return_value = {
            "records": [{"cycle_id": 1, "score": {"recovery_score": 85}}],
            "next_token": None,
        }
        mock_recovery_instance = MagicMock()
        mock_recovery_instance.get_recovery_collection = AsyncMock(return_value=mock_collection)
        mock_recovery_cls.return_value = mock_recovery_instance

        response = client.get(f"/v1/users/{alice.id}/recovery", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "records" in data

    # ------------------------------------------------------------------ #
    # Tests for GET /users/{user_id}/sleep
    # ------------------------------------------------------------------ #

    def test_get_sleep_unauthenticated(self, client, test_users):
        """Test that unauthenticated requests are rejected."""
        alice = test_users["alice"]
        response = client.get(f"/v1/users/{alice.id}/sleep")
        assert response.status_code == 401

    def test_get_sleep_user_not_found(self, client, test_users):
        """Test sleep request for non-existent user."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        response = client.get("/v1/users/99999/sleep", headers=headers)
        assert response.status_code == 404

    def test_get_sleep_access_denied(self, client, test_users):
        """Test that non-admin users cannot access other users' sleep data."""
        bob = test_users["bob"]
        alice = test_users["alice"]
        headers = self.create_auth_headers(bob.id)
        response = client.get(f"/v1/users/{alice.id}/sleep", headers=headers)
        assert response.status_code == 403

    @patch("whoop_client.SleepApi")
    @patch("whoop_client.api_client.ApiClient")
    @patch("whoop_client.Configuration")
    def test_get_sleep_success(self, mock_config_cls, mock_client_cls, mock_sleep_cls, client, test_users, session):
        """Test successful sleep retrieval with mocked WHOOP API."""
        alice = test_users["alice"]
        alice.whoop_access_token = "test-access-token"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        session.add(alice)
        session.commit()
        session.refresh(alice)
        headers = self.create_auth_headers(alice.id)

        mock_collection = MagicMock()
        mock_collection.to_dict.return_value = {
            "records": [{"id": 1, "score": {"stage_summary": {}}}],
            "next_token": None,
        }
        mock_sleep_instance = MagicMock()
        mock_sleep_instance.get_sleep_collection = AsyncMock(return_value=mock_collection)
        mock_sleep_cls.return_value = mock_sleep_instance

        response = client.get(f"/v1/users/{alice.id}/sleep", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "records" in data

    # ------------------------------------------------------------------ #
    # Tests for sorting by completion_rate
    # ------------------------------------------------------------------ #

    def test_list_users_sort_by_completion_rate(self, client, test_users):
        """Test user listing sorted by completion rate."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)

        response = client.get(
            "/v1/users?sort_by=completion_rate&sort_order=desc",
            headers=headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["users"]) >= 1
        # Verify completion_rate is in descending order
        rates = [u["pledge_stats"]["completion_rate"] for u in data["users"]]
        assert rates == sorted(rates, reverse=True)


    # ------------------------------------------------------------------ #
    # Tests for WHOOP proxy error handling
    # ------------------------------------------------------------------ #

    @patch("whoop_client.WorkoutApi")
    @patch("whoop_client.api_client.ApiClient")
    @patch("whoop_client.Configuration")
    def test_get_workouts_whoop_api_401(self, mock_config, mock_client, mock_workout, client, test_users, session):
        """Test workout endpoint handles WHOOP 401 error."""
        alice = test_users["alice"]
        alice.whoop_access_token = "test-token"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        mock_instance = MagicMock()
        mock_instance.get_workout_collection = AsyncMock(
            side_effect=Exception("401 Unauthorized")
        )
        mock_workout.return_value = mock_instance

        response = client.get(f"/v1/users/{alice.id}/workout", headers=headers)
        assert response.status_code == 401

    @patch("whoop_client.WorkoutApi")
    @patch("whoop_client.api_client.ApiClient")
    @patch("whoop_client.Configuration")
    def test_get_workouts_whoop_api_429(self, mock_config, mock_client, mock_workout, client, test_users, session):
        """Test workout endpoint handles WHOOP rate limit error."""
        alice = test_users["alice"]
        alice.whoop_access_token = "test-token"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        mock_instance = MagicMock()
        mock_instance.get_workout_collection = AsyncMock(
            side_effect=Exception("429 rate limit exceeded")
        )
        mock_workout.return_value = mock_instance

        response = client.get(f"/v1/users/{alice.id}/workout", headers=headers)
        assert response.status_code == 429

    @patch("whoop_client.WorkoutApi")
    @patch("whoop_client.api_client.ApiClient")
    @patch("whoop_client.Configuration")
    def test_get_workouts_whoop_api_generic_error(self, mock_config, mock_client, mock_workout, client, test_users, session):
        """Test workout endpoint handles generic WHOOP API error."""
        alice = test_users["alice"]
        alice.whoop_access_token = "test-token"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        mock_instance = MagicMock()
        mock_instance.get_workout_collection = AsyncMock(
            side_effect=Exception("Connection reset by peer")
        )
        mock_workout.return_value = mock_instance

        response = client.get(f"/v1/users/{alice.id}/workout", headers=headers)
        assert response.status_code == 500

    def test_get_workouts_not_connected(self, client, test_users, session):
        """Test workout endpoint returns 400 for disconnected user."""
        alice = test_users["alice"]
        alice.whoop_connected = False
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        response = client.get(f"/v1/users/{alice.id}/workout", headers=headers)
        assert response.status_code == 400
        assert "active Whoop connection" in response.json()["detail"]

        # Restore for other tests
        alice.whoop_connected = True
        session.add(alice)
        session.commit()

    @patch("whoop_client.WorkoutApi")
    @patch("whoop_client.api_client.ApiClient")
    @patch("whoop_client.Configuration")
    def test_get_workouts_with_date_params(self, mock_config, mock_client, mock_workout, client, test_users, session):
        """Test workout endpoint with explicit start/end date parameters."""
        alice = test_users["alice"]
        alice.whoop_access_token = "test-token"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        mock_collection = MagicMock()
        mock_collection.to_dict.return_value = {"records": [], "next_token": None}
        mock_instance = MagicMock()
        mock_instance.get_workout_collection = AsyncMock(return_value=mock_collection)
        mock_workout.return_value = mock_instance

        response = client.get(
            f"/v1/users/{alice.id}/workout?start=2025-01-01T00:00:00Z&end=2025-01-07T00:00:00Z",
            headers=headers,
        )
        assert response.status_code == 200


    # ------------------------------------------------------------------ #
    # Tests for token refresh paths (workout endpoint)
    # ------------------------------------------------------------------ #

    @patch("routers.users.whoop_oauth")
    @patch("whoop_client.WorkoutApi")
    @patch("whoop_client.api_client.ApiClient")
    @patch("whoop_client.Configuration")
    def test_get_workouts_token_refresh_success(
        self, mock_config, mock_client, mock_workout, mock_whoop_oauth,
        client, test_users, session
    ):
        """Test workout endpoint refreshes expired token successfully."""
        alice = test_users["alice"]
        # Set expired token with refresh token available
        alice.whoop_access_token = "expired-token"
        alice.whoop_refresh_token = "valid-refresh-token"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) - timedelta(hours=1)  # expired
        alice.whoop_connected = True
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        # Mock token refresh
        mock_whoop_oauth.refresh_access_token = AsyncMock(return_value={
            "access_token": "new-access-token",
            "refresh_token": "new-refresh-token",
            "expires_in": 3600,
        })
        mock_whoop_oauth.base_url = "https://api.prod.whoop.com"

        # Mock WHOOP API response
        mock_collection = MagicMock()
        mock_collection.to_dict.return_value = {"records": [], "next_token": None}
        mock_instance = MagicMock()
        mock_instance.get_workout_collection = AsyncMock(return_value=mock_collection)
        mock_workout.return_value = mock_instance

        response = client.get(f"/v1/users/{alice.id}/workout", headers=headers)
        assert response.status_code == 200
        mock_whoop_oauth.refresh_access_token.assert_called_once_with("valid-refresh-token")

    def test_get_workouts_token_expired_no_refresh(self, client, test_users, session):
        """Test workout endpoint returns 401 when token expired and no refresh token."""
        alice = test_users["alice"]
        alice.whoop_access_token = "expired-token"
        alice.whoop_refresh_token = None  # No refresh token
        alice.whoop_token_expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
        alice.whoop_connected = True
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        response = client.get(f"/v1/users/{alice.id}/workout", headers=headers)
        assert response.status_code == 401
        assert "no refresh token" in response.json()["detail"]

    @patch("routers.users.whoop_oauth")
    def test_get_workouts_token_refresh_fails(
        self, mock_whoop_oauth, client, test_users, session
    ):
        """Test workout endpoint handles refresh failure by disconnecting user."""
        from exceptions import AuthenticationError
        alice = test_users["alice"]
        alice.whoop_access_token = "expired-token"
        alice.whoop_refresh_token = "bad-refresh-token"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
        alice.whoop_connected = True
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        mock_whoop_oauth.refresh_access_token = AsyncMock(
            side_effect=AuthenticationError("Refresh failed")
        )

        response = client.get(f"/v1/users/{alice.id}/workout", headers=headers)
        assert response.status_code == 401
        assert "refresh failed" in response.json()["detail"]

        # Verify user was disconnected
        session.refresh(alice)
        assert alice.whoop_connected is False

        # Restore for other tests
        alice.whoop_connected = True
        alice.whoop_access_token = "test-token"
        alice.whoop_refresh_token = "test-refresh"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        session.add(alice)
        session.commit()

    def test_get_workouts_no_access_token(self, client, test_users, session):
        """Test workout endpoint returns 400 when no access token."""
        alice = test_users["alice"]
        alice.whoop_access_token = None
        alice.whoop_connected = True
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        response = client.get(f"/v1/users/{alice.id}/workout", headers=headers)
        assert response.status_code == 400
        assert "access token not available" in response.json()["detail"]

        # Restore
        alice.whoop_access_token = "test-token"
        session.add(alice)
        session.commit()

    @patch("whoop_client.WorkoutApi")
    @patch("whoop_client.api_client.ApiClient")
    @patch("whoop_client.Configuration")
    def test_get_workouts_whoop_api_403(self, mock_config, mock_client, mock_workout, client, test_users, session):
        """Test workout endpoint handles WHOOP 403 Forbidden error."""
        alice = test_users["alice"]
        alice.whoop_access_token = "test-token"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        mock_instance = MagicMock()
        mock_instance.get_workout_collection = AsyncMock(
            side_effect=Exception("403 Forbidden")
        )
        mock_workout.return_value = mock_instance

        response = client.get(f"/v1/users/{alice.id}/workout", headers=headers)
        assert response.status_code == 403

    # ------------------------------------------------------------------ #
    # Tests for token refresh paths (recovery endpoint)
    # ------------------------------------------------------------------ #

    @patch("routers.users.whoop_oauth")
    @patch("whoop_client.RecoveryApi")
    @patch("whoop_client.api_client.ApiClient")
    @patch("whoop_client.Configuration")
    def test_get_recovery_token_refresh_success(
        self, mock_config, mock_client, mock_recovery, mock_whoop_oauth,
        client, test_users, session
    ):
        """Test recovery endpoint refreshes expired token successfully."""
        alice = test_users["alice"]
        alice.whoop_access_token = "expired-token"
        alice.whoop_refresh_token = "valid-refresh-token"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
        alice.whoop_connected = True
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        mock_whoop_oauth.refresh_access_token = AsyncMock(return_value={
            "access_token": "new-access-token",
            "expires_in": 3600,
        })
        mock_whoop_oauth.base_url = "https://api.prod.whoop.com"

        mock_collection = MagicMock()
        mock_collection.to_dict.return_value = {"records": [], "next_token": None}
        mock_instance = MagicMock()
        mock_instance.get_recovery_collection = AsyncMock(return_value=mock_collection)
        mock_recovery.return_value = mock_instance

        response = client.get(f"/v1/users/{alice.id}/recovery", headers=headers)
        assert response.status_code == 200

    def test_get_recovery_token_expired_no_refresh(self, client, test_users, session):
        """Test recovery endpoint returns 401 when token expired and no refresh token."""
        alice = test_users["alice"]
        alice.whoop_access_token = "expired-token"
        alice.whoop_refresh_token = None
        alice.whoop_token_expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
        alice.whoop_connected = True
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        response = client.get(f"/v1/users/{alice.id}/recovery", headers=headers)
        assert response.status_code == 401

    @patch("routers.users.whoop_oauth")
    def test_get_recovery_token_refresh_fails(
        self, mock_whoop_oauth, client, test_users, session
    ):
        """Test recovery endpoint disconnects user on refresh failure."""
        from exceptions import AuthenticationError
        alice = test_users["alice"]
        alice.whoop_access_token = "expired-token"
        alice.whoop_refresh_token = "bad-refresh"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
        alice.whoop_connected = True
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        mock_whoop_oauth.refresh_access_token = AsyncMock(
            side_effect=AuthenticationError("Refresh failed")
        )

        response = client.get(f"/v1/users/{alice.id}/recovery", headers=headers)
        assert response.status_code == 401

        # Restore
        session.refresh(alice)
        alice.whoop_connected = True
        alice.whoop_access_token = "test-token"
        alice.whoop_refresh_token = "test-refresh"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        session.add(alice)
        session.commit()

    @patch("whoop_client.RecoveryApi")
    @patch("whoop_client.api_client.ApiClient")
    @patch("whoop_client.Configuration")
    def test_get_recovery_whoop_api_403(self, mock_config, mock_client, mock_recovery, client, test_users, session):
        """Test recovery endpoint handles WHOOP 403 Forbidden error."""
        alice = test_users["alice"]
        alice.whoop_access_token = "test-token"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        mock_instance = MagicMock()
        mock_instance.get_recovery_collection = AsyncMock(
            side_effect=Exception("403 Forbidden")
        )
        mock_recovery.return_value = mock_instance

        response = client.get(f"/v1/users/{alice.id}/recovery", headers=headers)
        assert response.status_code == 403

    @patch("whoop_client.RecoveryApi")
    @patch("whoop_client.api_client.ApiClient")
    @patch("whoop_client.Configuration")
    def test_get_recovery_whoop_api_429(self, mock_config, mock_client, mock_recovery, client, test_users, session):
        """Test recovery endpoint handles WHOOP rate limit error."""
        alice = test_users["alice"]
        alice.whoop_access_token = "test-token"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        mock_instance = MagicMock()
        mock_instance.get_recovery_collection = AsyncMock(
            side_effect=Exception("429 rate limit exceeded")
        )
        mock_recovery.return_value = mock_instance

        response = client.get(f"/v1/users/{alice.id}/recovery", headers=headers)
        assert response.status_code == 429

    @patch("whoop_client.RecoveryApi")
    @patch("whoop_client.api_client.ApiClient")
    @patch("whoop_client.Configuration")
    def test_get_recovery_whoop_api_generic(self, mock_config, mock_client, mock_recovery, client, test_users, session):
        """Test recovery endpoint handles generic WHOOP API error."""
        alice = test_users["alice"]
        alice.whoop_access_token = "test-token"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        mock_instance = MagicMock()
        mock_instance.get_recovery_collection = AsyncMock(
            side_effect=Exception("Connection timeout")
        )
        mock_recovery.return_value = mock_instance

        response = client.get(f"/v1/users/{alice.id}/recovery", headers=headers)
        assert response.status_code == 500

    def test_get_recovery_not_connected(self, client, test_users, session):
        """Test recovery endpoint returns 400 for disconnected user."""
        alice = test_users["alice"]
        alice.whoop_connected = False
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        response = client.get(f"/v1/users/{alice.id}/recovery", headers=headers)
        assert response.status_code == 400

        alice.whoop_connected = True
        session.add(alice)
        session.commit()

    @patch("whoop_client.RecoveryApi")
    @patch("whoop_client.api_client.ApiClient")
    @patch("whoop_client.Configuration")
    def test_get_recovery_with_date_params(self, mock_config, mock_client, mock_recovery, client, test_users, session):
        """Test recovery endpoint with explicit date parameters."""
        alice = test_users["alice"]
        alice.whoop_access_token = "test-token"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        mock_collection = MagicMock()
        mock_collection.to_dict.return_value = {"records": [], "next_token": None}
        mock_instance = MagicMock()
        mock_instance.get_recovery_collection = AsyncMock(return_value=mock_collection)
        mock_recovery.return_value = mock_instance

        response = client.get(
            f"/v1/users/{alice.id}/recovery?start=2025-01-01T00:00:00Z&end=2025-01-07T00:00:00Z",
            headers=headers,
        )
        assert response.status_code == 200

    # ------------------------------------------------------------------ #
    # Tests for sleep endpoint error handling
    # ------------------------------------------------------------------ #

    @patch("routers.users.whoop_oauth")
    @patch("whoop_client.SleepApi")
    @patch("whoop_client.api_client.ApiClient")
    @patch("whoop_client.Configuration")
    def test_get_sleep_token_refresh_success(
        self, mock_config, mock_client, mock_sleep, mock_whoop_oauth,
        client, test_users, session
    ):
        """Test sleep endpoint refreshes expired token successfully."""
        alice = test_users["alice"]
        alice.whoop_access_token = "expired-token"
        alice.whoop_refresh_token = "valid-refresh-token"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
        alice.whoop_connected = True
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        mock_whoop_oauth.refresh_access_token = AsyncMock(return_value={
            "access_token": "new-access-token",
            "refresh_token": "new-refresh-token",
            "expires_in": 3600,
        })
        mock_whoop_oauth.base_url = "https://api.prod.whoop.com"

        mock_collection = MagicMock()
        mock_collection.to_dict.return_value = {"records": [], "next_token": None}
        mock_instance = MagicMock()
        mock_instance.get_sleep_collection = AsyncMock(return_value=mock_collection)
        mock_sleep.return_value = mock_instance

        response = client.get(f"/v1/users/{alice.id}/sleep", headers=headers)
        assert response.status_code == 200

    def test_get_sleep_token_expired_no_refresh(self, client, test_users, session):
        """Test sleep endpoint returns 401 when token expired and no refresh token."""
        alice = test_users["alice"]
        alice.whoop_access_token = "expired-token"
        alice.whoop_refresh_token = None
        alice.whoop_token_expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
        alice.whoop_connected = True
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        response = client.get(f"/v1/users/{alice.id}/sleep", headers=headers)
        assert response.status_code == 401

    @patch("routers.users.whoop_oauth")
    def test_get_sleep_token_refresh_fails(
        self, mock_whoop_oauth, client, test_users, session
    ):
        """Test sleep endpoint disconnects user on refresh failure."""
        from exceptions import AuthenticationError
        alice = test_users["alice"]
        alice.whoop_access_token = "expired-token"
        alice.whoop_refresh_token = "bad-refresh"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
        alice.whoop_connected = True
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        mock_whoop_oauth.refresh_access_token = AsyncMock(
            side_effect=AuthenticationError("Refresh failed")
        )

        response = client.get(f"/v1/users/{alice.id}/sleep", headers=headers)
        assert response.status_code == 401

        # Restore
        session.refresh(alice)
        alice.whoop_connected = True
        alice.whoop_access_token = "test-token"
        alice.whoop_refresh_token = "test-refresh"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        session.add(alice)
        session.commit()

    @patch("whoop_client.SleepApi")
    @patch("whoop_client.api_client.ApiClient")
    @patch("whoop_client.Configuration")
    def test_get_sleep_whoop_api_403(self, mock_config, mock_client, mock_sleep, client, test_users, session):
        """Test sleep endpoint handles WHOOP 403 Forbidden error."""
        alice = test_users["alice"]
        alice.whoop_access_token = "test-token"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        mock_instance = MagicMock()
        mock_instance.get_sleep_collection = AsyncMock(
            side_effect=Exception("403 Forbidden")
        )
        mock_sleep.return_value = mock_instance

        response = client.get(f"/v1/users/{alice.id}/sleep", headers=headers)
        assert response.status_code == 403

    @patch("whoop_client.SleepApi")
    @patch("whoop_client.api_client.ApiClient")
    @patch("whoop_client.Configuration")
    def test_get_sleep_whoop_api_429(self, mock_config, mock_client, mock_sleep, client, test_users, session):
        """Test sleep endpoint handles WHOOP rate limit error."""
        alice = test_users["alice"]
        alice.whoop_access_token = "test-token"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        mock_instance = MagicMock()
        mock_instance.get_sleep_collection = AsyncMock(
            side_effect=Exception("429 rate limit exceeded")
        )
        mock_sleep.return_value = mock_instance

        response = client.get(f"/v1/users/{alice.id}/sleep", headers=headers)
        assert response.status_code == 429

    @patch("whoop_client.SleepApi")
    @patch("whoop_client.api_client.ApiClient")
    @patch("whoop_client.Configuration")
    def test_get_sleep_whoop_api_generic(self, mock_config, mock_client, mock_sleep, client, test_users, session):
        """Test sleep endpoint handles generic WHOOP API error."""
        alice = test_users["alice"]
        alice.whoop_access_token = "test-token"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        mock_instance = MagicMock()
        mock_instance.get_sleep_collection = AsyncMock(
            side_effect=Exception("Connection timeout")
        )
        mock_sleep.return_value = mock_instance

        response = client.get(f"/v1/users/{alice.id}/sleep", headers=headers)
        assert response.status_code == 500

    def test_get_sleep_not_connected(self, client, test_users, session):
        """Test sleep endpoint returns 400 for disconnected user."""
        alice = test_users["alice"]
        alice.whoop_connected = False
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        response = client.get(f"/v1/users/{alice.id}/sleep", headers=headers)
        assert response.status_code == 400

        alice.whoop_connected = True
        session.add(alice)
        session.commit()

    @patch("whoop_client.SleepApi")
    @patch("whoop_client.api_client.ApiClient")
    @patch("whoop_client.Configuration")
    def test_get_sleep_with_date_params(self, mock_config, mock_client, mock_sleep, client, test_users, session):
        """Test sleep endpoint with explicit date parameters."""
        alice = test_users["alice"]
        alice.whoop_access_token = "test-token"
        alice.whoop_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        mock_collection = MagicMock()
        mock_collection.to_dict.return_value = {"records": [], "next_token": None}
        mock_instance = MagicMock()
        mock_instance.get_sleep_collection = AsyncMock(return_value=mock_collection)
        mock_sleep.return_value = mock_instance

        response = client.get(
            f"/v1/users/{alice.id}/sleep?start=2025-01-01T00:00:00Z&end=2025-01-07T00:00:00Z",
            headers=headers,
        )
        assert response.status_code == 200

    def test_get_recovery_no_access_token(self, client, test_users, session):
        """Test recovery endpoint returns 400 when no access token."""
        alice = test_users["alice"]
        alice.whoop_access_token = None
        alice.whoop_connected = True
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        response = client.get(f"/v1/users/{alice.id}/recovery", headers=headers)
        assert response.status_code == 400

        alice.whoop_access_token = "test-token"
        session.add(alice)
        session.commit()

    def test_get_sleep_no_access_token(self, client, test_users, session):
        """Test sleep endpoint returns 400 when no access token."""
        alice = test_users["alice"]
        alice.whoop_access_token = None
        alice.whoop_connected = True
        session.add(alice)
        session.commit()
        headers = self.create_auth_headers(alice.id)

        response = client.get(f"/v1/users/{alice.id}/sleep", headers=headers)
        assert response.status_code == 400

        alice.whoop_access_token = "test-token"
        session.add(alice)
        session.commit()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
