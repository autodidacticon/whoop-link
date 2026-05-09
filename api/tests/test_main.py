"""
Tests for main.py: CustomJSONEncoder, create_app, root endpoint, health check.
These tests do NOT require testcontainers — they mock the database layer.
"""
import json
from datetime import datetime, date
from decimal import Decimal
from unittest.mock import patch, MagicMock, AsyncMock

import pytest
from fastapi.testclient import TestClient

from main import CustomJSONEncoder, create_app


class TestCustomJSONEncoder:
    """Tests for the CustomJSONEncoder class."""

    def test_encode_datetime(self):
        dt = datetime(2025, 6, 15, 12, 30, 45)
        result = json.dumps({"ts": dt}, cls=CustomJSONEncoder)
        assert "2025-06-15T12:30:45" in result

    def test_encode_date(self):
        d = date(2025, 6, 15)
        result = json.dumps({"d": d}, cls=CustomJSONEncoder)
        assert "2025-06-15" in result

    def test_encode_decimal(self):
        dec = Decimal("19.99")
        result = json.dumps({"price": dec}, cls=CustomJSONEncoder)
        parsed = json.loads(result)
        assert parsed["price"] == 19.99

    def test_encode_regular_types(self):
        result = json.dumps({"name": "test", "count": 42}, cls=CustomJSONEncoder)
        parsed = json.loads(result)
        assert parsed["name"] == "test"
        assert parsed["count"] == 42

    def test_encode_unsupported_type_raises(self):
        with pytest.raises(TypeError):
            json.dumps({"obj": object()}, cls=CustomJSONEncoder)


class TestCreateApp:
    """Tests for create_app() function."""

    def test_create_app_returns_fastapi_instance(self):
        app = create_app()
        assert app is not None
        assert app.title is not None

    def test_create_app_has_routes(self):
        app = create_app()
        route_paths = [r.path for r in app.routes]
        # Check that version-prefixed routes exist
        assert any("/v1/users" in p for p in route_paths)
        assert any("/v1/pledges" in p for p in route_paths)

    def test_create_app_has_exception_handlers(self):
        app = create_app()
        # Exception handlers are registered on the app
        assert len(app.exception_handlers) >= 2


class TestRootEndpoint:
    """Tests for the root endpoint."""

    @pytest.fixture
    def client(self):
        from main import app
        return TestClient(app)

    def test_root_returns_200(self, client):
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data

    def test_root_contains_api_name(self, client):
        response = client.get("/")
        data = response.json()
        assert "Pledge" in data["message"] or "pledge" in data["message"].lower()


class TestHealthCheck:
    """Tests for the health check endpoint."""

    @pytest.fixture
    def client(self):
        from main import app
        return TestClient(app)

    @patch("database.get_db_session")
    def test_health_check_healthy(self, mock_session):
        from main import app
        client = TestClient(app)

        mock_db = MagicMock()
        mock_session.return_value = mock_db

        response = client.get("/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert data["services"]["database"] == "up"

    @patch("database.get_db_session")
    def test_health_check_database_down(self, mock_session):
        from main import app
        client = TestClient(app)

        mock_session.side_effect = Exception("Connection refused")

        response = client.get("/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "unhealthy"
        assert "down" in data["services"]["database"]
