"""
Test suite for the users router endpoints using testcontainers.

This test suite:
1. Sets up a PostgreSQL testcontainer
2. Runs database migrations
3. Seeds the database with demo data
4. Tests all user router endpoints with proper authentication
5. Validates request/response schemas and business logic
"""

from typing import Dict
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from sqlmodel import Session, create_engine, select
from testcontainers.postgres import PostgresContainer

from auth import create_access_token
from db.models import User
from main import create_app
from seeds.seed_demo import seed_from_data, load_demo_json


class TestUsersRouter:
    """Test class for the users router endpoints using testcontainers."""
    
    @pytest.fixture(scope="class")
    def postgres_container(self):
        """Create and start a PostgreSQL testcontainer."""
        with PostgresContainer("postgres:16-alpine") as postgres:
            yield postgres
    
    @pytest.fixture(scope="class")
    def engine(self, postgres_container):
        """Create SQLAlchemy engine connected to testcontainer."""
        connection_url = postgres_container.get_connection_url()
        return create_engine(connection_url, pool_pre_ping=True)
    
    @pytest.fixture(scope="class")
    def session(self, engine):
        """Create database session."""
        with Session(engine) as session:
            yield session
    
    @pytest.fixture(scope="class")
    def seeded_data(self, engine):
        """Seed the database with demo data and return the results."""
        # Create tables first
        from db.models import metadata
        metadata.create_all(engine)
        
        # Load demo data
        demo_data = load_demo_json()
        
        # Temporarily override the engine in seed_demo module
        import seeds.seed_demo as seed_module
        original_get_engine = seed_module.get_engine
        seed_module.get_engine = lambda: engine
        
        try:
            # Seed the database
            result = seed_from_data(demo_data)
        finally:
            # Restore original function
            seed_module.get_engine = original_get_engine
        
        return result
    
    @pytest.fixture(scope="class")
    def app(self, engine):
        """Create FastAPI app with test database."""
        # Override the database engine for testing
        import database
        
        # Store original engine
        original_engine = database.engine
        original_session_local = database.SessionLocal
        
        # Set our test engine
        database.engine = engine
        database.SessionLocal = sessionmaker(bind=engine, class_=Session, autocommit=False, autoflush=False)
        
        try:
            app = create_app()
            yield app
        finally:
            # Restore original engine and session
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
    
    def test_database_connection(self, postgres_container):
        """Test that the database connection is working."""
        connection_url = postgres_container.get_connection_url()
        assert "postgresql" in connection_url
        assert postgres_container.get_container_host_ip() is not None
        assert postgres_container.get_exposed_port(5432) is not None
    
    def test_seed_data_loaded_successfully(self, seeded_data):
        """Test that seed data was loaded successfully."""
        assert seeded_data["created"]["users"] == 2
        assert seeded_data["created"]["pledges"] == 4
        assert seeded_data["created"]["evaluations"] == 2
    
    # Tests for GET /users/me endpoint
    def test_get_current_user_profile_success(self, client, test_users):
        """Test successful retrieval of current user profile."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/users/me", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == alice.id
        assert data["username"] == "alice"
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
        headers = self.create_auth_headers(alice.id)
        
        update_data = {"username": "bob"}  # Bob's username
        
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
        assert len(data["users"]) == 2
        
        # Check pagination info
        pagination = data["pagination"]
        assert pagination["page"] == 1
        assert pagination["limit"] == 20
        assert pagination["total"] == 2
        assert pagination["pages"] == 1
        assert pagination["has_next"] is False
        assert pagination["has_prev"] is False
    
    def test_list_users_with_pagination(self, client, test_users):
        """Test user listing with pagination parameters."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/users?page=1&limit=1", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["users"]) == 1
        assert data["pagination"]["total"] == 2
        assert data["pagination"]["pages"] == 2
        assert data["pagination"]["has_next"] is True
    
    def test_list_users_with_search(self, client, test_users):
        """Test user listing with search functionality."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/users?search=alice", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["users"]) == 1
        assert data["users"][0]["username"] == "alice_partial"
    
    def test_list_users_with_sorting(self, client, test_users):
        """Test user listing with sorting."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/users?sort_by=username&sort_order=asc", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["users"]) == 2
        # Should be sorted by username ascending (alice, bob)
        assert data["users"][0]["username"] == "alice_partial"
        assert data["users"][1]["username"] == "bob"
    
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
        assert data["username"] == "bob"
        assert data["email"] == "bob@example.com"
        assert data["whoop_connected"] is False
        assert data["whoop_user_id"] is None
        assert "pledge_stats" in data
    
    def test_get_user_by_id_self(self, client, test_users):
        """Test retrieving own user profile by ID."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get(f"/v1/users/{alice.id}", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == alice.id
        assert data["username"] == "alice_partial"
    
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
        assert len(data["users"]) == 2
        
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


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
