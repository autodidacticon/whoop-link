"""
Test suite for the pledges router endpoints using testcontainers.

This test suite:
1. Sets up a PostgreSQL testcontainer
2. Runs database migrations
3. Seeds the database with demo data
4. Tests all pledge router endpoints with proper authentication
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
from db.models import User, Pledge as PledgeModel, PledgeStatus, EvaluationCriterion
from main import create_app
from seeds.seed_demo import seed_from_data, load_demo_json


class TestPledgesRouter:
    """Test class for the pledges router endpoints using testcontainers."""
    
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
    
    @pytest.fixture(scope="class")
    def test_pledges(self, session, seeded_data):
        """Get test pledges from seeded data."""
        pledges = session.exec(select(PledgeModel)).all()
        return {f"pledge_{i+1}": pledge for i, pledge in enumerate(pledges)}
    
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
    
    # Tests for GET /pledges endpoint (list pledges)
    def test_list_pledges_success(self, client, test_users):
        """Test successful pledge listing."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/pledges", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "pledges" in data
        assert "pagination" in data
        # Alice has 2 pledges in seed data
        assert len(data["pledges"]) == 2
        
        # Check pagination info
        pagination = data["pagination"]
        assert pagination["page"] == 1
        assert pagination["limit"] == 20
        assert pagination["total"] == 2
        assert pagination["pages"] == 1
        assert pagination["has_next"] is False
        assert pagination["has_prev"] is False
    
    def test_list_pledges_with_pagination(self, client, test_users):
        """Test pledge listing with pagination parameters."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/pledges?page=1&limit=1", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["pledges"]) == 1
        assert data["pagination"]["total"] == 2
        assert data["pagination"]["pages"] == 2
        assert data["pagination"]["has_next"] is True
    
    def test_list_pledges_with_status_filter(self, client, test_users):
        """Test pledge listing with status filter."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/pledges?status=active", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        # Should have 1 active pledge (running distance)
        assert len(data["pledges"]) == 1
        assert data["pledges"][0]["status"] == "active"
    
    def test_list_pledges_with_evaluation_criterion_filter(self, client, test_users):
        """Test pledge listing with evaluation criterion filter."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/pledges?evaluation_criterion=running_distance", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["pledges"]) == 1
        assert data["pledges"][0]["evaluation_criterion"] == "running_distance"
    
    def test_list_pledges_with_sorting(self, client, test_users):
        """Test pledge listing with sorting."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/pledges?sort_by=amount&sort_order=asc", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["pledges"]) == 2
        # Should be sorted by amount ascending
        amounts = [pledge["amount"] for pledge in data["pledges"]]
        assert amounts == sorted(amounts)
    
    def test_list_pledges_unauthorized(self, client):
        """Test that unauthenticated list requests are rejected."""
        response = client.get("/v1/pledges")
        
        assert response.status_code == 401
    
    # Tests for POST /pledges endpoint (create pledge)
    def test_create_pledge_success(self, client, test_users):
        """Test successful pledge creation."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        pledge_data = {
            "amount": 75.00,
            "task_description": "Run 8km in 40 minutes",
            "evaluation_criterion": "running_distance",
            "target_value": 8.0,
            "target_unit": "km",
            "deadline": "2025-10-05T18:00:00Z"
        }
        
        response = client.post("/v1/pledges", json=pledge_data, headers=headers)
        
        if response.status_code != 201:
            print(f"Response status: {response.status_code}")
            print(f"Response body: {response.json()}")
        
        assert response.status_code == 201
        data = response.json()
        assert data["user_id"] == alice.id
        assert float(data["amount"]) == 75.00
        assert data["task_description"] == "Run 8km in 40 minutes"
        assert data["evaluation_criterion"] == "running_distance"
        assert data["status"] == "active"
        assert "id" in data
        assert "created_at" in data
        assert "updated_at" in data
    
    def test_create_pledge_invalid_deadline_too_soon(self, client, test_users):
        """Test pledge creation with deadline too soon."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        pledge_data = {
            "amount": 50.00,
            "task_description": "Run 5km",
            "evaluation_criterion": "running_distance",
            "target_value": 5.0,
            "target_unit": "km",
            "deadline": "2025-09-29T10:00:00Z"  # Too soon
        }
        
        response = client.post("/v1/pledges", json=pledge_data, headers=headers)
        
        assert response.status_code == 422
        # Pydantic validation errors return 422, not 400
    
    def test_create_pledge_invalid_deadline_too_far(self, client, test_users):
        """Test pledge creation with deadline too far."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        pledge_data = {
            "amount": 50.00,
            "task_description": "Run 5km",
            "evaluation_criterion": "running_distance",
            "target_value": 5.0,
            "target_unit": "km",
            "deadline": "2025-11-15T18:00:00Z"  # Too far
        }
        
        response = client.post("/v1/pledges", json=pledge_data, headers=headers)
        
        assert response.status_code == 422
        # Pydantic validation errors return 422, not 400
    
    def test_create_pledge_invalid_amount_zero(self, client, test_users):
        """Test pledge creation with zero amount."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        pledge_data = {
            "amount": 0.00,
            "task_description": "Run 5km",
            "evaluation_criterion": "running_distance",
            "target_value": 5.0,
            "target_unit": "km",
            "deadline": "2025-10-05T18:00:00Z"
        }
        
        response = client.post("/v1/pledges", json=pledge_data, headers=headers)
        
        assert response.status_code == 422
        # Pydantic validation errors return 422, not 400
    
    def test_create_pledge_invalid_amount_too_high(self, client, test_users):
        """Test pledge creation with amount too high."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        pledge_data = {
            "amount": 15000.00,
            "task_description": "Run 5km",
            "evaluation_criterion": "running_distance",
            "target_value": 5.0,
            "target_unit": "km",
            "deadline": "2025-10-05T18:00:00Z"
        }
        
        response = client.post("/v1/pledges", json=pledge_data, headers=headers)
        
        assert response.status_code == 422
        # Pydantic validation errors return 422, not 400
    
    def test_create_pledge_unauthorized(self, client):
        """Test that unauthenticated creation requests are rejected."""
        pledge_data = {
            "amount": 50.00,
            "task_description": "Run 5km",
            "evaluation_criterion": "running_distance",
            "target_value": 5.0,
            "target_unit": "km",
            "deadline": "2025-10-05T18:00:00Z"
        }
        
        response = client.post("/v1/pledges", json=pledge_data)
        
        assert response.status_code == 401
    
    def test_create_pledge_without_whoop_connection(self, client, test_users):
        """Test pledge creation without Whoop connection."""
        bob = test_users["bob"]  # Bob doesn't have Whoop connected
        headers = self.create_auth_headers(bob.id)
        
        pledge_data = {
            "amount": 50.00,
            "task_description": "Run 5km",
            "evaluation_criterion": "running_distance",
            "target_value": 5.0,
            "target_unit": "km",
            "deadline": "2025-10-05T18:00:00Z"
        }
        
        response = client.post("/v1/pledges", json=pledge_data, headers=headers)
        
        if response.status_code != 403:
            print(f"Response status: {response.status_code}")
            print(f"Response body: {response.json()}")
        
        assert response.status_code == 403
        response_data = response.json()
        assert "Whoop device connection required" in response_data["message"]
    
    # Tests for GET /pledges/{id} endpoint
    def test_get_pledge_by_id_success(self, client, test_users, test_pledges):
        """Test successful retrieval of pledge by ID."""
        alice = test_users["alice"]
        pledge = list(test_pledges.values())[0]  # Get first pledge
        headers = self.create_auth_headers(alice.id)
        
        response = client.get(f"/v1/pledges/{pledge.id}", headers=headers)
        
        if response.status_code != 200:
            print(f"Response status: {response.status_code}")
            print(f"Response body: {response.json()}")
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == pledge.id
        assert data["user_id"] == pledge.user_id
        assert float(data["amount"]) == float(pledge.amount)
        assert data["task_description"] == pledge.task
        assert data["evaluation_criterion"] == pledge.evaluation_criterion
        assert data["status"] == pledge.status
        assert "user" in data
        assert "evaluations" in data
        assert "whoop_data" in data
    
    def test_get_pledge_by_id_not_found(self, client, test_users):
        """Test retrieving non-existent pledge."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/pledges/99999", headers=headers)
        
        assert response.status_code == 404
        assert "Pledge not found" in response.json()["detail"]
    
    def test_get_pledge_by_id_unauthorized(self, client, test_users, test_pledges):
        """Test accessing another user's pledge."""
        alice = test_users["alice"]
        bob = test_users["bob"]
        # Get Bob's pledge but try to access as Alice
        bob_pledge = None
        for pledge in test_pledges.values():
            if pledge.user_id == bob.id:
                bob_pledge = pledge
                break
        
        headers = self.create_auth_headers(alice.id)
        
        response = client.get(f"/v1/pledges/{bob_pledge.id}", headers=headers)
        
        assert response.status_code == 403
        assert "Access denied" in response.json()["detail"]
    
    def test_get_pledge_by_id_unauthorized_no_auth(self, client, test_pledges):
        """Test that unauthenticated requests are rejected."""
        pledge = list(test_pledges.values())[0]
        
        response = client.get(f"/v1/pledges/{pledge.id}")
        
        assert response.status_code == 401
    
    # Tests for PUT /pledges/{id} endpoint (update pledge)
    def test_update_pledge_success(self, client, test_users, test_pledges):
        """Test successful pledge update."""
        alice = test_users["alice"]
        # Get Alice's active pledge
        alice_pledge = None
        for pledge in test_pledges.values():
            if pledge.user_id == alice.id and pledge.status == PledgeStatus.active:
                alice_pledge = pledge
                break
        
        headers = self.create_auth_headers(alice.id)
        
        update_data = {
            "task_description": "Run 12km in 60 minutes",
            "target_value": 12.0,
            "target_unit": "km",
            "deadline": "2025-10-05T18:00:00Z"
        }
        
        response = client.put(f"/v1/pledges/{alice_pledge.id}", json=update_data, headers=headers)
        
        if response.status_code != 200:
            print(f"Response status: {response.status_code}")
            print(f"Response body: {response.json()}")
        
        assert response.status_code == 200
        data = response.json()
        assert data["task_description"] == "Run 12km in 60 minutes"
        assert data["target_value"] == 12.0
        assert data["target_unit"] == "km"
        assert data["id"] == alice_pledge.id
    
    def test_update_pledge_not_found(self, client, test_users):
        """Test updating non-existent pledge."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        update_data = {"task_description": "Updated task"}
        
        response = client.put("/v1/pledges/99999", json=update_data, headers=headers)
        
        assert response.status_code == 404
        assert "Pledge not found" in response.json()["detail"]
    
    def test_update_pledge_unauthorized(self, client, test_users, test_pledges):
        """Test updating another user's pledge."""
        alice = test_users["alice"]
        bob = test_users["bob"]
        # Get Bob's pledge but try to update as Alice
        bob_pledge = None
        for pledge in test_pledges.values():
            if pledge.user_id == bob.id:
                bob_pledge = pledge
                break
        
        headers = self.create_auth_headers(alice.id)
        
        update_data = {"task_description": "Hacked task"}
        
        response = client.put(f"/v1/pledges/{bob_pledge.id}", json=update_data, headers=headers)
        
        assert response.status_code == 403
        assert "Access denied" in response.json()["detail"]
    
    def test_update_pledge_invalid_status(self, client, test_users, test_pledges):
        """Test updating a non-active pledge."""
        alice = test_users["alice"]
        # Get Alice's completed pledge
        completed_pledge = None
        for pledge in test_pledges.values():
            if pledge.user_id == alice.id and pledge.status == PledgeStatus.completed:
                completed_pledge = pledge
                break
        
        headers = self.create_auth_headers(alice.id)
        
        update_data = {"task_description": "Updated task"}
        
        response = client.put(f"/v1/pledges/{completed_pledge.id}", json=update_data, headers=headers)
        
        assert response.status_code == 400
        assert "Only active pledges can be updated" in response.json()["detail"]
    
    def test_update_pledge_invalid_deadline(self, client, test_users, test_pledges):
        """Test updating pledge with invalid deadline."""
        alice = test_users["alice"]
        # Get Alice's active pledge
        alice_pledge = None
        for pledge in test_pledges.values():
            if pledge.user_id == alice.id and pledge.status == PledgeStatus.active:
                alice_pledge = pledge
                break
        
        headers = self.create_auth_headers(alice.id)
        
        update_data = {
            "deadline": "2025-09-29T10:00:00Z"  # Too soon
        }
        
        response = client.put(f"/v1/pledges/{alice_pledge.id}", json=update_data, headers=headers)
        
        assert response.status_code == 400
        assert "Deadline must be at least 24 hours in the future" in response.json()["detail"]
    
    # Tests for DELETE /pledges/{id} endpoint (cancel pledge)
    def test_cancel_pledge_success(self, client, test_users, test_pledges):
        """Test successful pledge cancellation."""
        alice = test_users["alice"]
        # Get Alice's active pledge
        alice_pledge = None
        for pledge in test_pledges.values():
            if pledge.user_id == alice.id and pledge.status == PledgeStatus.active:
                alice_pledge = pledge
                break
        
        headers = self.create_auth_headers(alice.id)
        
        response = client.delete(f"/v1/pledges/{alice_pledge.id}", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "cancelled successfully" in data["message"]
    
    def test_cancel_pledge_not_found(self, client, test_users):
        """Test cancelling non-existent pledge."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.delete("/v1/pledges/99999", headers=headers)
        
        assert response.status_code == 404
        assert "Pledge not found" in response.json()["detail"]
    
    def test_cancel_pledge_unauthorized(self, client, test_users, test_pledges):
        """Test cancelling another user's pledge."""
        alice = test_users["alice"]
        bob = test_users["bob"]
        # Get Bob's pledge but try to cancel as Alice
        bob_pledge = None
        for pledge in test_pledges.values():
            if pledge.user_id == bob.id:
                bob_pledge = pledge
                break
        
        headers = self.create_auth_headers(alice.id)
        
        response = client.delete(f"/v1/pledges/{bob_pledge.id}", headers=headers)
        
        assert response.status_code == 403
        assert "Access denied" in response.json()["detail"]
    
    def test_cancel_pledge_invalid_status(self, client, test_users, test_pledges):
        """Test cancelling a non-active pledge."""
        alice = test_users["alice"]
        # Get Alice's completed pledge
        completed_pledge = None
        for pledge in test_pledges.values():
            if pledge.user_id == alice.id and pledge.status == PledgeStatus.completed:
                completed_pledge = pledge
                break
        
        headers = self.create_auth_headers(alice.id)
        
        response = client.delete(f"/v1/pledges/{completed_pledge.id}", headers=headers)
        
        assert response.status_code == 400
        assert "Only active pledges can be cancelled" in response.json()["detail"]
    
    def test_cancel_pledge_unauthorized_no_auth(self, client, test_pledges):
        """Test that unauthenticated cancellation requests are rejected."""
        pledge = list(test_pledges.values())[0]
        
        response = client.delete(f"/v1/pledges/{pledge.id}")
        
        assert response.status_code == 401
    
    # Tests for response schema validation
    def test_pledge_response_schema(self, client, test_users, test_pledges):
        """Test that pledge responses match the expected schema."""
        alice = test_users["alice"]
        pledge = list(test_pledges.values())[0]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get(f"/v1/pledges/{pledge.id}", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        # Check required fields
        required_fields = [
            "id", "user_id", "amount", "task_description", "evaluation_criterion",
            "target_value", "target_unit", "deadline", "status", "created_at", "updated_at"
        ]
        for field in required_fields:
            assert field in data
        
        # Check data types
        assert isinstance(data["id"], int)
        assert isinstance(data["user_id"], int)
        assert isinstance(data["amount"], (int, float, str))  # Can be string in JSON
        assert isinstance(data["task_description"], str)
        assert isinstance(data["evaluation_criterion"], str)
        assert isinstance(data["status"], str)
        assert isinstance(data["created_at"], str)
        assert isinstance(data["updated_at"], str)
    
    def test_pledge_list_response_schema(self, client, test_users):
        """Test that pledge list responses match the expected schema."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/pledges", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        # Check structure
        assert "pledges" in data
        assert "pagination" in data
        assert isinstance(data["pledges"], list)
        
        # Check pagination schema
        pagination = data["pagination"]
        pagination_fields = ["page", "limit", "total", "pages", "has_next", "has_prev"]
        for field in pagination_fields:
            assert field in pagination
        
        # Check pledge schema in list
        for pledge in data["pledges"]:
            assert "id" in pledge
            assert "user_id" in pledge
            assert "amount" in pledge
            assert "task_description" in pledge
            assert "status" in pledge
    
    # Tests for error handling
    def test_server_error_handling(self, client, test_users):
        """Test that server errors are properly handled."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        # Mock database error in the pledges router
        with patch('routers.pledges.get_db') as mock_get_db:
            mock_get_db.side_effect = Exception("Database connection failed")
            
            response = client.get("/v1/pledges", headers=headers)
            
            if response.status_code != 500:
                print(f"Response status: {response.status_code}")
                print(f"Response body: {response.json()}")
            
            # When database is down, should get 500 error
            assert response.status_code == 500
            assert "Database connection failed" in response.json()["detail"]
    
    def test_validation_error_handling(self, client, test_users):
        """Test that validation errors are properly handled."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        # Test invalid pledge data
        invalid_pledge_data = {
            "amount": -10.00,  # Invalid amount
            "task_description": "",  # Too short
            "evaluation_criterion": "invalid_criterion",  # Invalid enum
            "target_value": -5.0,  # Invalid target
            "target_unit": "",
            "deadline": "invalid_date"  # Invalid date
        }
        
        response = client.post("/v1/pledges", json=invalid_pledge_data, headers=headers)
        
        assert response.status_code == 422
        assert "detail" in response.json()
    
    # Tests for edge cases
    def test_empty_pledge_list(self, client, test_users):
        """Test handling of empty pledge list (edge case)."""
        # This would require a fresh database, but we can test the structure
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/pledges?status=expired", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["pledges"]) == 0
        assert data["pagination"]["total"] == 0
    
    def test_large_page_number(self, client, test_users):
        """Test handling of large page numbers."""
        alice = test_users["alice"]
        headers = self.create_auth_headers(alice.id)
        
        response = client.get("/v1/pledges?page=999", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["pledges"]) == 0
        assert data["pagination"]["has_next"] is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
